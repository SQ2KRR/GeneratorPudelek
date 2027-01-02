"""Nakłada faktury na siatkę gotowej części, zostawiając bryłę BREP nietkniętą.

Dlaczego siatka, a nie BREP: jedna ścianka z kilkuset komórkami w BREP
liczyła się od kilku do kilkudziesięciu sekund i nie dawała kształtów
swobodnych, a do druku i tak trafia siatka. Tutaj wymieniamy trójkąty
wskazanych płaskich ścian na relief o tych samych krawędziach, więc reszta
części pozostaje dokładna, a wynik jest szczelny z zasady budowy.
"""

import io
import struct
from dataclasses import dataclass, field

import FreeCAD as App
import Mesh
import MeshPart
import numpy as np
import Part

from ..rdzen import faktury, powierzchnie, relief
from .prymitywy import BLAD_JADRA, odetchnij
from enclosure_studio.jezyk import T

ODCHYLKA, KAT = 0.05, 0.2           # ta sama dokładność łuków co przy zwykłym eksporcie
DOKLADNOSC = {"szkic": 1.6, "normalna": 1.0, "wysoka": 0.7}
NAJMNIEJSZE_POLE = 60.0             # mm²; mniejsza płaska wyspa to środek litery, a nie pole między żebrami
ROZDZIELCZOSC = 1e-5                # mm; dokładność rozpoznawania tych samych wierzchołków


class BladReliefu(RuntimeError):
    pass


@dataclass
class SiatkaCzesci:
    """Trójkąty części w tablicach; `sciany` mówi, z której ściany bryły pochodzi trójkąt."""

    punkty: np.ndarray
    trojkaty: np.ndarray
    sciany: np.ndarray
    opisy: list = field(default_factory=list)      # po jednym słowniku na powierzchnię z fakturą

    def do_stl(self):
        """Binarny STL w pamięci."""
        wierzcholki = self.punkty[self.trojkaty]
        zapis = np.zeros(len(wierzcholki), dtype=[("normalna", "<f4", 3), ("w", "<f4", (3, 3)), ("atrybut", "<u2")])
        normalne = np.cross(wierzcholki[:, 1] - wierzcholki[:, 0], wierzcholki[:, 2] - wierzcholki[:, 0])
        zapis["normalna"] = normalne / np.maximum(np.linalg.norm(normalne, axis=1), 1e-12)[:, None]
        zapis["w"] = wierzcholki
        return b"Generator Pudelek".ljust(80, b" ") + struct.pack("<I", len(zapis)) + zapis.tobytes()

    def do_mesh(self):
        """Obiekt siatki FreeCAD.

        Idziemy przez STL w pamięci, bo Mesh.addFacets przy dużych siatkach
        zostawia niespójne sąsiedztwo trójkątów i potrafi zamknąć FreeCAD.
        """
        m = Mesh.Mesh()
        m.read(Stream=io.BytesIO(self.do_stl()), Format="STL")
        return m


def z_bryly(bryla):
    m = MeshPart.meshFromShape(Shape=bryla, LinearDeflection=ODCHYLKA, AngularDeflection=KAT, Relative=False, Segments=True)
    if m.countSegments() != len(bryla.Faces):
        raise BladReliefu(T("nie rozpoznano ścian części w siatce"))
    punkty, trojkaty = m.Topology
    sciany = np.empty(len(trojkaty), dtype=np.int64)
    for i in range(m.countSegments()):
        sciany[m.getSegment(i)] = i
    return SiatkaCzesci(np.array([(p.x, p.y, p.z) for p in punkty]), np.array(trojkaty, dtype=np.int64), sciany)


def _sciany_powierzchni(bryla, pow_, c):
    """Numery ścian leżących dokładnie na powierzchni zewnętrznej i zwróconych na zewnątrz."""
    n = App.Vector(*pow_.normalna)
    wynik = []
    for i, f in enumerate(bryla.Faces):
        if not isinstance(f.Surface, Part.Plane):
            continue
        b = f.BoundBox
        srodek = App.Vector((b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2)
        if abs(srodek.dot(n) - c) < 1e-4 and f.normalAt(0, 0).dot(n) > 0.999:
            wynik.append(i)
    return wynik


def _petle(siatka, wybrane, pow_, klasy):
    """Pętle brzegowe wskazanych trójkątów: (indeksy wierzchołków, zarys z klasami krawędzi).

    `klasy(punkty, zewnetrzna)` mówi, czego dotyczą odcinki pętli: okna, złącza, krawędzi…
    """
    uv = siatka.punkty @ np.array([pow_.w_prawo, pow_.w_gore], dtype=float).T
    petle = []
    for indeksy in relief.petle_z_krawedzi(relief.krawedzie_brzegu(siatka.trojkaty[wybrane])):
        punkty = uv[indeksy]
        petle.append((indeksy, punkty))
    # Pełne żebra dzielą ściankę na osobne pola, każde z własnym obrysem. Małe wyspy to wnętrza liter.
    zewnetrzne = {max(range(len(petle)), key=lambda i: _pole(petle[i][1]))}
    zewnetrzne |= {i for i, (_, punkty) in enumerate(petle) if _pole_ze_znakiem(punkty) > NAJMNIEJSZE_POLE}
    return [(indeksy, relief.Petla(punkty, klasy(punkty, i in zewnetrzne))) for i, (indeksy, punkty) in enumerate(petle)]


def _pole_ze_znakiem(p):
    """Dodatnie dla obrysu, ujemne dla otworu, bo trójkąty patrzą na zewnątrz części."""
    q = np.roll(p, -1, axis=0)
    return float(np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1])) / 2


def _pole(p):
    return abs(_pole_ze_znakiem(p))


# ------------------------------------------------------------------ pas między krawędzią a polem

def _klucze(uv):
    return np.round(uv / ROZDZIELCZOSC).astype(np.int64)


def _trianguluj(petle, uv):
    """Triangulacja obszaru między pętlami; wierzchołkami są wyłącznie punkty pętli.

    Korzystamy z jądra FreeCAD na płaskiej pomocniczej ścianie: ma szybką
    i odporną triangulację z więzami, której nie warto pisać od nowa.
    """
    druty = []
    for petla in petle:
        p = [App.Vector(*uv[i], 0.0) for i in petla]
        druty.append(Part.makePolygon(p + p[:1]))
    try:
        odetchnij()
        sciana = Part.makeFace(druty, "Part::FaceMakerBullseye")
        odetchnij()
        punkty, trojkaty = sciana.tessellate(1.0)
    except BLAD_JADRA as blad:
        raise BladReliefu(T("nie udało się wypełnić gładkiego pasa: {0}").format(blad)) from blad
    wszystkie = np.concatenate([np.asarray(p) for p in petle])
    mapa = {tuple(k): int(i) for k, i in zip(_klucze(uv[wszystkie]).tolist(), wszystkie)}
    p = np.array([(q.x, q.y) for q in punkty])
    try:
        nowe = np.array([_znajdz(mapa, k) for k in _klucze(p).tolist()], dtype=np.int64)
    except KeyError as blad:
        raise BladReliefu(T("triangulacja pasa dodała obcy wierzchołek")) from blad
    t = nowe[np.array(trojkaty, dtype=np.int64)]
    a, b, c = uv[t[:, 0]], uv[t[:, 1]], uv[t[:, 2]]
    pole = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    t[pole < 0] = t[pole < 0][:, ::-1]
    return t


def _znajdz(mapa, k):
    """Szuka wierzchołka także w sąsiednich oczkach zaokrąglenia, bo liczba mogła wypaść na granicy."""
    if tuple(k) in mapa:
        return mapa[tuple(k)]
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (k[0] + dx, k[1] + dy) in mapa:
                return mapa[k[0] + dx, k[1] + dy]
    raise KeyError(tuple(k))


# ------------------------------------------------------------------ jedna powierzchnia

def naloz(siatka, bryla, plan, nazwa, faktura, prostokat_napisu, dokladnosc=1.0, limit=600000):
    """Generator: zastępuje trójkąty powierzchni reliefem. Oddaje opisy kroków, na końcu zmienia `siatka`."""
    pow_, c = powierzchnie.dostepne(plan.projekt)[nazwa], powierzchnie.poziom(plan, nazwa)
    obrys, wyciecia = powierzchnie.zarys(plan, nazwa, prostokat_napisu)
    yield from naloz_na_plaszczyzne(
        siatka, bryla, pow_, c, nazwa, faktura, lambda punkty, zewnetrzna: powierzchnie.rozpoznaj(punkty, zewnetrzna, obrys, wyciecia),
        lambda zarysy: powierzchnie.przeszkody(plan, nazwa, zarysy, faktura["tabliczka"]), dokladnosc, limit)


def naloz_na_plaszczyzne(siatka, bryla, pow_, c, nazwa, faktura, klasy, przeszkody, dokladnosc=1.0, limit=600000):
    """Wspólne dla obudowy i próbek: `pow_` daje kierunki płaszczyzny, a `c` jej odległość od początku układu."""
    wybrane = np.isin(siatka.sciany, _sciany_powierzchni(bryla, pow_, c))
    if not wybrane.any():
        raise BladReliefu(T("nie ma płaskiej powierzchni pod fakturę"))
    petle = _petle(siatka, wybrane, pow_, klasy)
    zarysy = [z for _, z in petle]
    krok = _krok(zarysy, faktura, dokladnosc, limit)
    wezly = relief.siatka_dla(zarysy, krok)
    srodek = tuple((zarysy_min + zarysy_max) / 2 for zarysy_min, zarysy_max in zip(*_ramy(zarysy)))
    yield T("wzór: {0}").format(faktury.WZORY[faktura['wzor']].nazwa.lower())
    r = relief.policz(wezly, zarysy, przeszkody(zarysy), faktura, srodek)
    oczka = relief.oczka_pola(r)
    if not oczka.any():
        siatka.opisy.append({"powierzchnia": nazwa, "trojkaty": 0, "krok": krok, "udzial": 0.0})
        return
    yield T("łączenie z bryłą")
    _wymien(siatka, wybrane, petle, r, oczka, pow_, c)
    siatka.opisy.append({"powierzchnia": nazwa, "trojkaty": int(2 * oczka.sum()), "krok": krok,
                         "udzial": float(oczka.sum()) * krok * krok / max(sum(_pole_ze_znakiem(z.punkty) for z in zarysy), 1.0),
                         "najnizej": float(r.wysokosc.min()), "najwyzej": float(r.wysokosc.max())})


def _ramy(zarysy):
    p = np.vstack([z.punkty for z in zarysy])
    return p.min(axis=0), p.max(axis=0)


def _krok(zarysy, faktura, dokladnosc, limit):
    """Krok siatki wynika ze wzoru; gdy trójkątów byłoby za dużo, siatka się rozrzedza zamiast odmawiać."""
    krok = relief.krok_siatki(faktura, dokladnosc)
    (x0, y0), (x1, y1) = _ramy(zarysy)
    trojkaty = 2 * (x1 - x0) * (y1 - y0) / krok ** 2
    if trojkaty > limit:
        krok = min(krok * (trojkaty / limit) ** 0.5, relief.NAJWIEKSZY_KROK)
    return krok


def _wymien(siatka, wybrane, petle, r, oczka, pow_, c):
    pole = relief.trojkaty_pola(oczka, r.wysokosc)
    uzyte = np.unique(pole)
    x, y = r.siatka.x[uzyte % len(r.siatka.x)], r.siatka.y[uzyte // len(r.siatka.x)]
    h = r.wysokosc.ravel()[uzyte]
    osie = np.array([pow_.w_prawo, pow_.w_gore, pow_.normalna], dtype=float)
    nowe = np.stack([x, y, c + h], axis=1) @ osie
    numer = np.full(int(uzyte.max()) + 1, -1, dtype=np.int64)
    numer[uzyte] = np.arange(len(uzyte)) + len(siatka.punkty)
    pole = numer[pole]
    punkty = np.vstack([siatka.punkty, nowe])
    uv = punkty @ osie[:2].T
    brzeg = relief.petle_z_krawedzi(relief.krawedzie_brzegu(pole))
    pas = _trianguluj([i for i, _ in petle] + brzeg, uv)
    # Zapas numeru ściany: trójkąty reliefu należą do ściany, którą zastąpiły.
    sciana = int(siatka.sciany[wybrane][0])
    siatka.punkty = punkty
    siatka.trojkaty = np.vstack([siatka.trojkaty[~wybrane], pas, pole])
    siatka.sciany = np.concatenate([siatka.sciany[~wybrane], np.full(len(pas) + len(pole), sciana)])


# ------------------------------------------------------------------ cała część

def kroki_czesci(klucz, bryla, plan, uwagi, prostokat_napisu=None):
    """Generator dla jednej części; wynikiem (przez `return`) jest SiatkaCzesci albo None.

    Niepowodzenie na jednej powierzchni zostawia ją gładką i dopisuje uwagę,
    a pozostałe faktury powstają normalnie.
    """
    dostepne = powierzchnie.dostepne(plan.projekt)
    przypisane = {n: f for n, f in powierzchnie.przypisane(plan.projekt).items() if dostepne[n].czesc == klucz}
    if not przypisane:
        return None
    p = plan.p
    siatka = z_bryly(bryla)
    dokladnosc = DOKLADNOSC.get(p["dokladnosc_faktur"], 1.0)
    limity = _podzial_limitu(plan, przypisane, dokladnosc, p["limit_trojkatow"] * 1000)
    for nazwa, faktura in przypisane.items():
        opis = dostepne[nazwa].nazwa.lower()
        yield f"faktura: {opis}"
        gotowa, nowe = powierzchnie.dopasuj(plan, nazwa, faktura)
        uwagi += nowe
        if gotowa is None:
            continue
        kopia = SiatkaCzesci(siatka.punkty, siatka.trojkaty, siatka.sciany, list(siatka.opisy))
        try:
            for krok in naloz(kopia, bryla, plan, nazwa, gotowa, prostokat_napisu, dokladnosc, limity[nazwa]):
                yield f"faktura: {opis}, {krok}"
            if not relief.zamknieta(kopia.trojkaty):
                raise BladReliefu(T("siatka nie jest szczelna"))
        except (BladReliefu, ValueError) as blad:
            uwagi.append(("ostrzezenie", "", T("faktura „{0}” nie powstała ({1}); powierzchnia została gładka").format(dostepne[nazwa].nazwa, blad)))
            continue
        siatka = kopia
        if siatka.opisy[-1]["krok"] > faktura["podzialka"] / 4 + 1e-6:
            uwagi.append(("ostrzezenie", "", T("faktura „{0}”: limit trójkątów wymusił rzadką siatkę {1:.2f} mm przy podziałce {2:g} mm; zwiększ limit w sekcji „Siatka i druk”").format(dostepne[nazwa].nazwa, siatka.opisy[-1]['krok'], faktura['podzialka'])))
        if not siatka.opisy[-1]["trojkaty"]:
            uwagi.append(("ostrzezenie", "", T("faktura „{0}”: gładkie pasy zajmują całą powierzchnię; zwęź je").format(dostepne[nazwa].nazwa)))
    return siatka if any(o["trojkaty"] for o in siatka.opisy) else None


def _podzial_limitu(plan, przypisane, dokladnosc, limit):
    """Każda powierzchnia dostaje udział proporcjonalny do potrzeb, więc drobny wzór na dużym dnie nie traci na rzecz małych ścianek."""
    potrzeby = {}
    for nazwa, faktura in przypisane.items():
        (x0, y0), (x1, y1) = _ramy([powierzchnie.zarys(plan, nazwa)[0]])
        potrzeby[nazwa] = 2 * (x1 - x0) * (y1 - y0) / relief.krok_siatki(faktura, dokladnosc) ** 2
    razem = sum(potrzeby.values())
    return {n: max(limit * q / razem, 1000.0) for n, q in potrzeby.items()}


def dla_czesci(klucz, bryla, plan, uwagi, prostokat_napisu=None):
    """Wersja bez interfejsu: wykonuje wszystkie kroki od razu."""
    generator = kroki_czesci(klucz, bryla, plan, uwagi, prostokat_napisu)
    while True:
        try:
            next(generator)
        except StopIteration as koniec:
            return koniec.value

"""Gabaryty wnętrza i rozmieszczenie elementów pokrywy.

Wnętrze powstaje z obwiedni elementów. Jeżeli w narożach nie ma miejsca
na słupki śrub, ścianki odsuwają się — ale nigdy te, przy których stoi
złącze, bo wtedy wtyczka przestałaby sięgać do gniazda.
"""

import math
from dataclasses import dataclass, field, replace
from itertools import product

from . import akumulator, dioda, dlawik, ekran_dotykowy, gniazdo_anteny, klapka, kratka, krawedzie, oprawa, pancerz, sterowanie, styk, tabliczka, uszczelka_zlacza, uszczelki_otworow, wkrety
from .przestrzen import BOCZNE, pudlo_swiata, zderzenie
from .umieszczenie import ZARYS, umiesc_wszystkie
from enclosure_studio.jezyk import T

WTOPIENIE = 0.8
LUZ_SLUPKA = 0.4
KROK = 1.0
ZACZEP_DL, ZACZEP_GR, ZACZEP_WYS = 9.0, 2.2, 10.5
LISTWA_GR = 2.0          # listwa usztywniająca pod uszczelnianą pokrywą
LUZ_LISTWY = 0.3


@dataclass(frozen=True)
class Wnetrze:
    x0: float
    y0: float
    x1: float
    y1: float
    h: float
    sruby: tuple = ()        # środki słupków śrub pokrywy
    zaczepy: tuple = ()      # (x, y, ściana) zaczepów pokrywy na zatrzaski
    zajete: tuple = ()       # ścianki, których nie wolno odsuwać
    uwagi: tuple = field(default=(), compare=False)

    @property
    def granice(self):
        """Położenie wewnętrznych lic wzdłuż ich normalnych zewnętrznych."""
        return {"x-": -self.x0, "x+": self.x1, "y-": -self.y0, "y+": self.y1, "dno": 0.0, "pokrywa": self.h}

    @property
    def srodek(self):
        return (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2


# ------------------------------------------------------------------ wysokość

def wysokosc_wnetrza(projekt, umieszczone):
    """Najmniejsza wysokość, przy której elementy dna i pokrywy się nie spotykają.

    `umieszczone` są ustawione przy wysokości 0, więc elementy pokrywy mają ujemne z.
    """
    p = projekt["parametry"]
    # Wyświetlacz na wysokich słupkach wisi pod pokrywą tak samo jak przykręcony do niej, tylko liczony od innego poziomu.
    gorne = [(u, _poziom_okna(u) or 0.0) for u in umieszczone.values() if u.na_pokrywie or _poziom_okna(u) is not None]
    wiszace = {u.id for u, _ in gorne}
    dolne = [b for u in umieszczone.values() if u.id not in wiszace for b in u.wewnetrzne()]
    h = max([b.gora[2] + luz_nad_elementami(p) for b in dolne] + [0.0])
    for u, poziom in gorne:
        for g in u.wewnetrzne():
            h = max(h, poziom + 0.5 - g.dol[2])
            for d in dolne:
                luz = 0.0 if "przewody" in (d.rola, g.rola) else p["odstep_elementow"]
                if nad_soba(d, g):
                    h = max(h, poziom + d.gora[2] - g.dol[2] + luz)
    h = max([h] + [_nad_zlaczem(p, z) for u in umieszczone.values() for z in u.zlacza if z.otwarte and z.sciana in BOCZNE])
    minimum = p["min_dz"] - p["dno"] - p["pokrywa"]
    return max(math.ceil(h * 10 - 1e-6) / 10, minimum, _wysokosc_na_wkret(projekt), 5.0)


def _nad_zlaczem(p, z):
    """Otwór w ściance musi się zmieścić pod zakładką pokrywy, bo tam ścianka ma tylko połowę grubości."""
    if z.rodzaj == gniazdo_anteny.RODZAJ:
        szczelina = styk.rowek(p).wysokosc_po if p["uszczelnienie"] and p["uszczelka_przekroj"] == "plaski" else 0.0
        return z.punkt[2] + gniazdo_anteny.nad_osia(p, z, szczelina, 0.0 if styk.z_wpustem(p) else p["zakladka"] + 0.4)
    # Element obrócony w ściance ma w pionie szerokość zamiast wysokości.
    polowy = [k["srednica"] / 2 if "srednica" in k else abs(z.szerokosc[2]) * k["szer"] / 2 + abs(z.wysokosc[2]) * k["wys"] / 2
              for k in (z.gniazdo, z.wtyczka) if k]
    nad_osia = max(polowy) + p["zakladka"] + 0.8
    if uszczelka_zlacza.wystepuje(p, z):
        rowek = styk.rowek(p).glebokosc if p["uszczelnienie"] else 0.0
        listwa = 0.0 if styk.z_wpustem(p) else p["zakladka"] + p["luz_zakladki"]
        nad_osia = max(nad_osia, uszczelka_zlacza.miejsce_nad_osia(z, rowek, listwa))
    return z.punkt[2] + max(nad_osia, uszczelki_otworow.nad_osia(p, z, styk.rowek(p).glebokosc if p["uszczelnienie"] else 0.0))


def _wysokosc_na_wkret(projekt):
    """Najniższe wnętrze, w którym wkręt pokrywy schowa się w słupku i nie przebije dna."""
    p = projekt["parametry"]
    wkret = projekt["wkrety"].get(p["wkret_pokrywy"])
    if p["rodzaj_pokrywy"] != "wkrety" or not wkret:
        return 0.0
    pod_lbem = p["pokrywa"] - wkrety.zaglebienie_lba(wkret, p["pokrywa"])
    return wkrety.potrzebny_material(wkret, pod_lbem) - p["dno"]


def nad_soba(a, b):
    """Czy rzuty na podstawę zachodzą na siebie; bryłę górną zastępuje jej prostopadłościan, czyli z zapasem."""
    wysoka = 1e4
    slup = pudlo_swiata((b.dol[0], b.dol[1], -wysoka), (b.gora[0], b.gora[1], wysoka))
    return zderzenie(a, slup)


# ------------------------------------------------------------------ obrys

def luz_nad_elementami(p):
    """Wolne miejsce między elementami dna a pokrywą; listwa pod uszczelnianą pokrywą też go potrzebuje."""
    return max(p["luz_pokrywy"], p["zakladka"] + 0.2) if styk.z_listwa(p) else p["luz_pokrywy"]


def obrys_elementu(projekt, u, przy_brzegu=True):
    """[x0, y0, x1, y1] potrzebne elementowi: bryły z luzami, a przy złączu dokładnie do lica ścianki.

    `przy_brzegu` pozwala ramkom i gałkom wejść na pas nad ścianką; między sąsiadami liczy się ich pełna wielkość.

    Element pokrywy ma być ustawiony przy wysokości 0, czyli z ujemnym z.
    """
    p, g = projekt["parametry"], [math.inf, math.inf, -math.inf, -math.inf]
    # Gniazdo USB płytki z ekranem nie wychodzi przez panel radiostacji, tylko zajmuje za nim miejsce.
    for b in ([b for b in u.bryly if b.dol[2] < -0.5 or b.rola == "na_panelu"] if p.get("panel") else u.wewnetrzne()):
        przy_listwie = styk.z_listwa(p) and u.na_pokrywie and b.gora[2] > -p["zakladka"]
        m = LISTWA_GR + LUZ_LISTWY + 0.2 if przy_listwie else 0.0 if b.rola in ("przewody", ZARYS) else p["luz_plytki"]
        _rozszerz(g, b.dol[0] - m, b.dol[1] - m, b.gora[0] + m, b.gora[1] + m)
    for z in u.zlacza:
        if z.otwarte and z.sciana in BOCZNE:
            _dopasuj_do_zlacza(g, z, p["luz_plytki"])
            if z.rodzaj in ("dlawik", gniazdo_anteny.RODZAJ):
                _odsun_od_narozy(projekt, g, z)
    zapas = 1.0 + krawedzie.wymiar(p, "pokrywy") - p["sciana"] if przy_brzegu else 0.0
    for z in _sterowanie_pokrywy(u):
        # Z zewnątrz liczy się odstęp od krawędzi pokrywy, od środka luz między tulejką a ścianką korpusu.
        od_srodka = sterowanie.zasieg_od_srodka(z) + LUZ_LISTWY if sterowanie.zasieg_od_srodka(z) else 0.0
        # W zwykłym pudełku zostaje okrąg dookoła elementu, bo projekt z wcześniejszej wersji ma dać tę samą obudowę.
        a, b = (max(r + zapas, od_srodka) for r in (sterowanie.polowy(z) if p.get("panel") else (sterowanie.zasieg(z),) * 2))
        _rozszerz(g, z.punkt[0] - a, z.punkt[1] - b, z.punkt[0] + a, z.punkt[1] + b)
    for z in _anteny_pokrywy(u):
        r = gniazdo_anteny.promien_pola(z) + zapas
        _rozszerz(g, z.punkt[0] - r, z.punkt[1] - r, z.punkt[0] + r, z.punkt[1] + r)
    for z in (z for z in u.zlacza if z.rodzaj in (kratka.RODZAJ, tabliczka.RODZAJ) and z.sciana == "pokrywa" and z.otwarte):
        a, b = (kratka if z.rodzaj == kratka.RODZAJ else tabliczka).polowy(z)
        if abs(z.szerokosc[1]) > 0.5:
            a, b = b, a
        _rozszerz(g, z.punkt[0] - a, z.punkt[1] - b, z.punkt[0] + a, z.punkt[1] + b)
    for z, r in _uszczelki_pokrywy(p, u):
        _rozszerz(g, z.punkt[0] - r - zapas, z.punkt[1] - r - zapas, z.punkt[0] + r + zapas, z.punkt[1] + r + zapas)
    for x0, y0, x1, y1 in _ramki_szybek(projekt, u):
        # Ramka stoi na płaskiej części pokrywy, która sięga dalej niż wnętrze.
        d = styk.pas(p) - krawedzie.wymiar(p, "pokrywy") - 0.3 if przy_brzegu else 0.0
        _rozszerz(g, x0 + d, y0 + d, x1 - d, y1 - d)
    return g


def _odsun_od_narozy(projekt, g, z):
    """Kołnierz dławika albo anteny musi stać na prostej części ścianki, obok zaokrąglenia i słupa narożnego."""
    p, i = projekt["parametry"], 1 if z.sciana[0] == "x" else 0
    wkret, naroze = projekt["wkrety"].get(p["wkret_pokrywy"]), max(p["promien"] - p["sciana"], 0.0)
    if p["naroza"] == "pancerne" and p["polozenie_srub"] == "na_zewnatrz" and wkret:
        naroze = max(naroze, pancerz.zasieg_naroza(p, styk.pas(p), wkret))
    r = max(zasieg_kolnierza(p, z) + naroze + 0.5, _obok_sruby_naroznej(projekt, z))
    g[i], g[i + 2] = min(g[i], z.punkt[i] - r), max(g[i + 2], z.punkt[i] + r)


def _obok_sruby_naroznej(projekt, z):
    """Obudowa anteny jest szersza od jej kołnierza, a śruby na zewnątrz wystają dalej niż on, więc muszą stać obok niej."""
    p, wkret = projekt["parametry"], projekt["wkrety"].get(projekt["parametry"]["wkret_pokrywy"])
    if z.rodzaj != gniazdo_anteny.RODZAJ or p["rodzaj_pokrywy"] != "wkrety" or p["polozenie_srub"] != "na_zewnatrz" or not wkret:
        return 0.0
    pas = styk.pas(p)
    if p["naroza"] == "pancerne":
        w_glab = pancerz.promien_ucha(wkret) - pas
    else:
        r, ucho = max(p["promien"] - p["sciana"], 0.0) + pas, wkret["slupek"] / 2 + 0.5
        w_glab = r - pas - (r + ucho - 1.2) / math.sqrt(2) + ucho
    return gniazdo_anteny.pole_anteny(z) + w_glab


def zasieg_kolnierza(p, z):
    """Połowa ścianki, którą zajmuje kołnierz dławika ze skosami albo kołnierz anteny."""
    return gniazdo_anteny.gladkie_pole(z) if z.rodzaj == gniazdo_anteny.RODZAJ else dlawik.zasieg(p, styk.pas(p), z.panel)


def _anteny_pokrywy(u):
    return [z for z in u.zlacza if z.rodzaj == gniazdo_anteny.RODZAJ and z.sciana == "pokrywa" and z.otwarte]


def _uszczelki_pokrywy(p, u):
    """(złącze, promień) gniazd w pokrywie, których wnęka na uszczelkę musi ominąć brzeg z rowkiem."""
    for z in u.zlacza:
        if z.sciana != "pokrywa" or not z.otwarte:
            continue
        if uszczelka_zlacza.wystepuje(p, z):
            yield z, uszczelka_zlacza.dla_zlacza(z).zew / 2
        elif uszczelki_otworow.rodzaj(p, z) == "mankiet":
            yield z, max(uszczelki_otworow.zasieg_mankietu(z))
        elif klapka.wystepuje(p, z):
            yield z, klapka.zasieg()


def _ramki_szybek(projekt, u):
    """Prostokąty przykręcanych ramek nad oknami elementu."""
    p, wkret = projekt["parametry"], projekt["wkrety"].get(projekt["parametry"]["wkret_ramki"])
    if not oprawa.uzywana(p) or not wkret:
        return
    for z in u.zlacza:
        if z.rodzaj == "okno" and z.otwarte and z.sciana == "pokrywa" and not ekran_dotykowy.dotykowy(z):
            a, b = oprawa.polowy_w_swiecie(z, oprawa.policz(p, z, wkret, z.ustawienia.get("margines", p["okno_margines"]), 0.0))
            yield z.punkt[0] - a, z.punkt[1] - b, z.punkt[0] + a, z.punkt[1] + b


def _dopasuj_do_zlacza(g, z, luz):
    """Nakrętka gniazda panelowego przylega do ścianki, więc sam luz nie może jej odsunąć."""
    i, znak, s = (0, 2, 1, 3)[BOCZNE.index(z.sciana)], 1 if z.sciana[1] == "+" else -1, z.plaszczyzna()
    poza = (g[i] - s) * znak
    if poza < luz + 0.01:
        g[i] = s


def _obrys(projekt, umieszczone):
    g, zajete = [math.inf, math.inf, -math.inf, -math.inf], set()
    for u in umieszczone.values():
        _rozszerz(g, *obrys_elementu(projekt, u))
        if u.e["montaz"] in BOCZNE:
            zajete.add(u.e["montaz"])
        zajete |= {z.sciana for z in u.zlacza if z.otwarte and z.sciana in BOCZNE}
    return g, zajete


def _rozszerz(g, x0, y0, x1, y1):
    g[0], g[1], g[2], g[3] = min(g[0], x0), min(g[1], y0), max(g[2], x1), max(g[3], y1)


def policz(projekt, umieszczone=None, dodatkowe=(), podniesienie=0.0):
    """Zwraca wnętrze; `dodatkowe` to bryły mocowań, które słupki śrub mają omijać, `podniesienie` dodaje wysokości."""
    umieszczone = umieszczone or umiesc_wszystkie(projekt)
    if not umieszczone:
        return _puste(projekt["parametry"])
    h = wysokosc_wnetrza(projekt, umieszczone) + podniesienie
    g, zajete = _obrys(projekt, umieszczone)
    for b in dodatkowe:
        if b.rola == "ruchome":
            luz = projekt["parametry"]["luz_plytki"]
            _rozszerz(g, b.dol[0] - luz, b.dol[1] - luz, b.gora[0] + luz, b.gora[1] + luz)
    if projekt["parametry"].get("panel"):
        # Zero planszy jest środkiem panelu, więc jedno gniazdo może stać z boku, a panel się pod nim nie przesunie.
        x, y = max(-g[0], g[2]), max(-g[1], g[3])
        g = [-x, -y, x, y]
    akumulator.wysrodkuj(g, umieszczone)
    w = Wnetrze(*g, h, zajete=tuple(sorted(zajete)))
    p = projekt["parametry"]
    bryly = przeszkody(projekt, umieszczone, h, dodatkowe)
    if p["rodzaj_pokrywy"] == "wkrety" and p["polozenie_srub"] == "wewnatrz":
        return _z_miejscem(projekt, w, lambda x: _sruby(projekt, x, bryly), pas_sruby(projekt), "sruby", T("śruby pokrywy"), akumulator.symetria(umieszczone))
    if p["rodzaj_pokrywy"] == "zatrzaski":
        return _z_miejscem(projekt, w, lambda x: _zaczepy(x, bryly), ZACZEP_GR + 0.6, "zaczepy", T("zatrzaski pokrywy"), akumulator.symetria(umieszczone))
    return _do_minimum(projekt, w)


def _puste(p):
    """Bez elementów o wielkości decydują same wymiary narzucone, np. wspólne dla wszystkich szuflad szafki."""
    zadane = p["min_dx"] - 2 * p["sciana"], p["min_dy"] - 2 * p["sciana"], p["min_dz"] - p["dno"] - p["pokrywa"]
    dx, dy, h = (z if z > 5.0 else domyslny for z, domyslny in zip(zadane, (60.0, 40.0, 25.0)))
    if p.get("panel"):
        return Wnetrze(-dx / 2, -dy / 2, dx / 2, dy / 2, h)
    return Wnetrze(0, 0, dx, dy, h, uwagi=(("informacja", T("projekt nie ma jeszcze elementów")),))


def przeszkody(projekt, umieszczone, h, dodatkowe=()):
    """Bryły w wysokości docelowej; strefa anteny też jest przeszkodą, bo śruba to metal."""
    bryly = list(dodatkowe)
    for u in umieszczone.values():
        v = (0.0, 0.0, _uniesienie(u, h))
        bryly += [b.przesunieta(v) for b in u.wewnetrzne()]
        bryly += [b for b in u.strefy if b.rola == "antena"]
        bryly += [pudlo_swiata((x0, y0, 0.0), (x1, y1, h)) for x0, y0, x1, y1 in z_wierzchu_pokrywy(projekt, u)]
    return bryly


def _uniesienie(u, h):
    """O ile podniesie się element ustawiony przy wysokości 0, gdy wnętrze dostanie wysokość `h`."""
    poziom = _poziom_okna(u)
    return h if u.na_pokrywie else 0.0 if poziom is None else max(h - poziom, 0.0)


def _poziom_okna(u):
    """Wysokość okna elementu dna, który ma sięgać pokrywy; None dla pozostałych."""
    if u.na_pokrywie or not u.e["mocowanie"].get("dopasuj_okno"):
        return None
    return max((z.plaszczyzna() for z in u.zlacza if z.rodzaj == "okno" and z.sciana == "pokrywa" and z.otwarte), default=None)


def z_wierzchu_pokrywy(projekt, u):
    """Miejsce zajęte na pokrywie przez gałki, nakrętki, wnęki, tulejki i ramki szybek: (x0, y0, x1, y1)."""
    kola = [(z.punkt[0], z.punkt[1], max(sterowanie.zasieg(z), sterowanie.zasieg_od_srodka(z))) for z in _sterowanie_pokrywy(u)]
    kola += [(z.punkt[0], z.punkt[1], gniazdo_anteny.gladkie_pole(z)) for z in _anteny_pokrywy(u)]
    return [(x - r, y - r, x + r, y + r) for x, y, r in kola] + list(_ramki_szybek(projekt, u)) + list(dioda.zajete(u))


def _sterowanie_pokrywy(u):
    return [z for z in u.zlacza if z.rodzaj == "sterowanie" and z.sciana == "pokrywa" and z.otwarte]


def pas_sruby(projekt):
    r = srednica_slupka(projekt) / 2
    return _odsuniecie_naroza(projekt, r) + r + LUZ_SLUPKA


def srednica_slupka(projekt):
    wkret = projekt["wkrety"].get(projekt["parametry"]["wkret_pokrywy"])
    return wkret["slupek"] if wkret else 7.0


def _z_miejscem(projekt, w, szukaj, pas, pole, opis, symetria=None):
    """Odsuwa jak najmniejszą liczbę wolnych ścianek, aż znajdzie się miejsce; przy `symetria` obie ścianki tej osi jadą razem."""
    wolne = [s for s in BOCZNE if s not in w.zajete]
    warianty = [z for z in product((0.0, pas), repeat=len(wolne))]
    if symetria:
        para = [n for n, s in enumerate(wolne) if s[0] == "xy"[symetria[0]]]
        warianty = [z for z in warianty if len({z[n] for n in para}) < 2]
    propozycje = sorted((_do_minimum(projekt, _odsun(w, dict(zip(wolne, z)))) for z in warianty),
                        key=lambda v: ((v.x1 - v.x0) * (v.y1 - v.y0), v.x0, v.y0))
    for v in propozycje:
        miejsca = szukaj(v)
        if miejsca is not None:
            return replace(v, **{pole: tuple(miejsca)})
    return replace(w, uwagi=w.uwagi + (("blad", T("brak miejsca na {0}; odsuń elementy od naroży, wybierz śruby na zewnątrz albo inny rodzaj pokrywy").format(opis)),))


def _odsun(w, zmiany):
    return replace(w, x0=w.x0 - zmiany.get("x-", 0), x1=w.x1 + zmiany.get("x+", 0),
                   y0=w.y0 - zmiany.get("y-", 0), y1=w.y1 + zmiany.get("y+", 0))


# ------------------------------------------------------------------ śruby wewnątrz

def _sruby(projekt, w, zajete):
    r = srednica_slupka(projekt) / 2
    odsuniecie = _odsuniecie_naroza(projekt, r)

    def wolny(x, y):
        return not any(_kolo_dotyka(b, x, y, r + LUZ_SLUPKA) for b in zajete)

    naroza = {}
    for sx, sy in product((1, -1), repeat=2):
        x, y = (w.x0 if sx > 0 else w.x1) + sx * odsuniecie, (w.y0 if sy > 0 else w.y1) + sy * odsuniecie
        n = _szukaj_od_naroza(wolny, x, y, sx, sy, w)
        if n is None:
            return None
        naroza[sx, sy] = n
    _wyrownaj_pary(naroza, wolny, w, odsuniecie)
    punkty = [_polozenie(w, odsuniecie, sx, sy, *n) for (sx, sy), n in naroza.items()]
    return punkty + _sruby_posrednie(punkty, w, odsuniecie, projekt["parametry"]["rozstaw_srub"], wolny)


def _odsuniecie_naroza(projekt, r):
    """Przy dużym promieniu naroża słupek musi stać głębiej, inaczej łeb wkręta wyszedłby poza obrys."""
    p, wkret = projekt["parametry"], projekt["wkrety"].get(projekt["parametry"]["wkret_pokrywy"])
    r_wew = max(p["promien"] - p["sciana"], 0.0)
    brzeg = (wkret["srednica_lba"] if wkret else 6.0) / 2 + 1.1
    # Zagłębienie łba nie może wejść w fazę ani zaokrąglenie pokrywy, ale słupek ma pozostać zrośnięty ze ścianką.
    leb = (wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA if wkret else 3.0) + krawedzie.PRZY_LBIE
    przy_krawedzi = min(leb + krawedzie.wymiar(p, "pokrywy") - p["sciana"], r - 0.3)
    return max(r - WTOPIENIE, przy_krawedzi, r_wew - (p["promien"] - brzeg) / math.sqrt(2))


def _polozenie(w, odsuniecie, sx, sy, kierunek, k):
    x, y = (w.x0 if sx > 0 else w.x1) + sx * odsuniecie, (w.y0 if sy > 0 else w.y1) + sy * odsuniecie
    return (x + sx * k, y) if kierunek == "x" else (x, y + sy * k)


def _szukaj_od_naroza(wolny, x, y, sx, sy, w):
    """Najbliższe naroża wolne miejsce przy jednej z dwóch ścianek; (kierunek, przesunięcie)."""
    najdalej = 0.42 * max(w.x1 - w.x0, w.y1 - w.y0)
    k = 0.0
    while k <= najdalej:
        if k <= 0.42 * (w.x1 - w.x0) and wolny(x + sx * k, y):
            return "x", k
        if k <= 0.42 * (w.y1 - w.y0) and wolny(x, y + sy * k):
            return "y", k
        k += KROK
    return None


def _wyrownaj_pary(naroza, wolny, w, odsuniecie):
    """Ustawia śruby lewą i prawą symetrycznie, jeśli jest na to miejsce."""
    for sy in (1, -1):
        (kl, l), (kp, p) = naroza[1, sy], naroza[-1, sy]
        k = max(l, p)
        # Symetria nie jest warta śrub zbiegających się na środku pokrywy.
        za_blisko = (w.x1 - w.x0) - 2 * (odsuniecie + k) < 0.4 * (w.x1 - w.x0)
        if (kl == "y" and l) or (kp == "y" and p) or l == p or za_blisko:
            continue
        if all(wolny(*_polozenie(w, odsuniecie, sx, sy, "x", k)) for sx in (1, -1)):
            naroza[1, sy] = naroza[-1, sy] = ("x", k)


def _sruby_posrednie(punkty, w, odsuniecie, rozstaw, wolny):
    """Dokłada śruby przy ściankach, na których odstęp przekracza dopuszczalny rozstaw."""
    wynik = []
    for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)):
        p, q = punkty[a], punkty[b]
        ile = math.ceil(math.dist(p, q) / rozstaw - 1e-9) - 1
        for n in range(1, ile + 1):
            t = n / (ile + 1)
            punkt = _szukaj_wzdluz(p, q, t, wolny)
            if punkt:
                wynik.append(punkt)
    return wynik


def _szukaj_wzdluz(p, q, t, wolny):
    dl = math.dist(p, q)
    for k in range(0, int(dl * 0.2) + 1):
        for znak in (1, -1):
            s = t + znak * k / dl
            x, y = p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s
            if wolny(x, y):
                return x, y
    return None


def _kolo_dotyka(b, x, y, r):
    dx = max(b.dol[0] - x, x - b.gora[0], 0)
    dy = max(b.dol[1] - y, y - b.gora[1], 0)
    return dx * dx + dy * dy < r * r - 1e-6


# ------------------------------------------------------------------ zaczepy pokrywy

def _zaczepy(w, zajete):
    """Po dwa zaczepy na ściankach; pokrywę trzyma dopiero komplet na dwóch przeciwległych."""
    miejsca = {}
    for sciana in BOCZNE:
        pozioma = sciana in ("y-", "y+")
        a0, a1 = (w.x0, w.x1) if pozioma else (w.y0, w.y1)
        proby = [_miejsce_zaczepu(w, sciana, pozioma, a0 + t * (a1 - a0), a0, a1, zajete) for t in (0.25, 0.75)]
        miejsca[sciana] = [m for m in proby if m]
    komplet = any(len(miejsca[a]) == 2 and len(miejsca[b]) == 2 for a, b in (("x-", "x+"), ("y-", "y+")))
    return sum(miejsca.values(), []) if komplet else None


def _miejsce_zaczepu(w, sciana, pozioma, cel, a0, a1, zajete):
    d = ZACZEP_DL / 2
    for k in range(0, int(0.22 * (a1 - a0)) + 1):
        for znak in (1, -1):
            s = cel + znak * k
            if s - d < a0 + 1 or s + d > a1 - 1:
                continue
            lico = {"x-": w.x0, "x+": w.x1 - ZACZEP_GR, "y-": w.y0, "y+": w.y1 - ZACZEP_GR}[sciana]
            od = (s - d, lico) if pozioma else (lico, s - d)
            do = (s + d, lico + ZACZEP_GR) if pozioma else (lico + ZACZEP_GR, s + d)
            proba = pudlo_swiata((*od, w.h - ZACZEP_WYS), (*do, w.h))
            if not any(zderzenie(proba, b) for b in zajete):
                return (*((s, lico) if pozioma else (lico, s)), sciana)
    return None


# ------------------------------------------------------------------ wymiary narzucone

def _do_minimum(projekt, w):
    """Powiększa wnętrze do najmniejszych wymiarów zewnętrznych podanych przez użytkownika."""
    p = projekt["parametry"]
    braki = {"x": p["min_dx"] - (w.x1 - w.x0) - 2 * p["sciana"], "y": p["min_dy"] - (w.y1 - w.y0) - 2 * p["sciana"]}
    for os, brak in braki.items():
        if brak <= 1e-6:
            continue
        wolne = [s for s in (os + "-", os + "+") if s not in w.zajete]
        if not wolne:
            uwaga = ("ostrzezenie", T("nie można powiększyć wymiaru {0}, bo złącza są na obu ściankach").format(os.upper()))
            w = replace(w, uwagi=w.uwagi + (uwaga,))
            continue
        w = _odsun(w, {s: brak / len(wolne) for s in wolne})
    return w


def sciany_zderzenia(w, grubosc=50.0):
    """Ścianki jako bryły, do sprawdzenia, czy coś z nich nie wystaje."""
    x0, y0, x1, y1, h, g = w.x0, w.y0, w.x1, w.y1, w.h, grubosc
    return {
        "x-": pudlo_swiata((x0 - g, y0 - g, -g), (x0, y1 + g, h + g), T("ścianka lewa")),
        "x+": pudlo_swiata((x1, y0 - g, -g), (x1 + g, y1 + g, h + g), T("ścianka prawa")),
        "y-": pudlo_swiata((x0 - g, y0 - g, -g), (x1 + g, y0, h + g), T("ścianka przednia")),
        "y+": pudlo_swiata((x0 - g, y1, -g), (x1 + g, y1 + g, h + g), T("ścianka tylna")),
        "dno": pudlo_swiata((x0 - g, y0 - g, -g), (x1 + g, y1 + g, 0), "dno"),
        "pokrywa": pudlo_swiata((x0 - g, y0 - g, h), (x1 + g, y1 + g, h + g), "pokrywa"),
    }


def promien_wnetrza(p, w, umieszczone):
    """Promień wewnętrzny naroży zmniejszony tak, żeby ostre rogi płytek nie trafiały w zaokrąglenie."""
    r = max(p["promien"] - p["sciana"], 0.0)
    for u in umieszczone.values():
        for b in u.wewnetrzne():
            for a, c in product((b.dol[0] - w.x0, w.x1 - b.gora[0]), (b.dol[1] - w.y0, w.y1 - b.gora[1])):
                a, c = max(a, 0.0), max(c, 0.0)
                if a < r and c < r:
                    r = min(r, a + c + math.sqrt(2 * a * c))
    return r

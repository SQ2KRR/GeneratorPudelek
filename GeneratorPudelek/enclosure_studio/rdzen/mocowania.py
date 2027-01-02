"""Mocowania płytek: słupki, wsporniki, szyny, zatrzaski, dociski, półka i prowadnice pionowe.

Mocowanie opisujemy w układzie płytki, a wymiar w kierunku podłoża liczymy
od jej lica jako odległość `w`. Dzięki temu ten sam kod buduje słupki
na dnie, pokrywie i ściankach, także pod odwróconą płytką.
"""

import math
from dataclasses import dataclass, field, replace

from . import wkrety
from .ksztalty import DODAJ, OTWOR, PODCIECIE, pryzmat, pudlo, walec
from .przestrzen import SCIANY, Bryla, Uklad, iloczyn, wektorowy, zderzenie
from .wnetrze import BOCZNE
from enclosure_studio.jezyk import T

ZAGLEBIENIE = 0.4        # wtopienie w dno lub ściankę: suma brył nie zostawia zerowej szczeliny
GRUBOSC_ZACZEPU = 1.2
NAJWEZSZY_OGRANICZNIK = 2.0
ZACHODZENIE = 0.8
ZASIEG_WSPORNIKA = 10.0  # dalej od ścianki skos byłby wyższy niż słupek do dna
ROZSZERZENIE_SLUPA = 1.0  # słup wysoki na kilka centymetrów potrzebuje szerszej podstawy
MIN_SZCZELINA = 1.5      # węższej szczeliny przy ściance drukarka nie odwzoruje, więc ją zalewamy
LUZ_NAD_LBEM = 0.3
TULEJA = T("tuleja śruby")      # jest krótka i tylko ściskana, więc nie potrzebuje stopki
PROMIEN_TULEI, LUZ_LBA_W_DNIE = 4.0, 0.4      # tuleja pod metalowym słupkiem; łeb nie może wystawać z dna szuflady
LIMIT_ODKSZTALCENIA = {"PLA": 1.5, "PETG": 2.5, "ASA": 2.0, "ABS": 2.0}
PODPORY_WYSOKIE = ("wspornik", "ramka", T("słupek ramki"))     # to, co wisi pod wyświetlaczem nad innymi elementami
PRZY_POKRYWIE = ("wsporniki", "ramka", "przez_pokrywe")       # sposoby dla płytek zwróconych do pokrywy
NAZWY = {
    "slupki": T("Słupki pod otwory"), "wsporniki": T("Wsporniki w korpusie"), "ramka": T("Wyjmowana ramka"),
    "przez_pokrywe": T("Przez pokrywę, z listwą od tyłu"), "szyny": T("Szyny z ogranicznikiem"), "zatrzaski": T("Zatrzaski boczne"),
    "od_spodu": T("Śruby od spodu w metalowe słupki"), "dociski": T("Dociski krawędziowe"), "polka": T("Półka na słupkach"), "pionowe": T("Prowadnice pionowe"),
    "brak": T("Bez mocowania"),
}


@dataclass
class Mocowanie:
    ksztalty: list = field(default_factory=list)
    wkrety: list = field(default_factory=list)      # Wkret
    uwagi: list = field(default_factory=list)       # (poziom, treść)


@dataclass(frozen=True)
class Wkret:
    """Położenie wkręta w układzie płytki; `zwrot` wskazuje, w którą stronę się go wkręca."""

    x: float
    y: float
    z_lba: float
    zwrot: int
    polaczenie: wkrety.Polaczenie
    uklad: Uklad
    wlasciciel: str
    mocowana: float = 0.0       # grubość tego, co wkręt przyciska; 0 = płytka elementu

    def bryla_lba(self, zapas=0.2):
        r = self.polaczenie.wkret["srednica_lba"] / 2 + zapas
        z1 = self.z_lba - self.zwrot * self.polaczenie.wkret["wysokosc_lba"]
        return Bryla(T("łeb wkręta"), "wkret", (self.x - r, self.y - r, min(self.z_lba, z1)),
                     (self.x + r, self.y + r, max(self.z_lba, z1)), self.uklad, "walec", 2, "#3A3F46", self.wlasciciel)


class BladMocowania(ValueError):
    pass


class Rama:
    """Przelicza odległość od lica płytki w stronę podłoża na współrzędną z płytki."""

    def __init__(self, e, postac, uklad, granice, podstawa):
        self.e, self.postac, self.uklad, self.podstawa = e, postac, uklad, podstawa
        self.czesc = "pokrywa" if podstawa == "pokrywa" else "korpus"
        (_, _, self.z0), (self.dl, self.szer, self.z1) = postac.baza()
        self.grubosc = self.z1 - self.z0
        normalna = SCIANY[podstawa]
        lokalna = tuple(sum(uklad.obrot[k][i] * normalna[k] for k in range(3)) for i in range(3))
        self.zwrot = 1 if lokalna[2] > 0.99 else -1 if lokalna[2] < -0.99 else 0
        self.lico = self.z1 if self.zwrot > 0 else self.z0
        punkt = uklad.punkt((self.dl / 2, self.szer / 2, self.lico))
        self.odleglosc = granice[podstawa] - iloczyn(punkt, normalna)

    def wymagaj_plaskiej(self):
        if not self.zwrot:
            raise BladMocowania(T("płytka nie leży równolegle do powierzchni, do której jest mocowana"))

    def z(self, w):
        return self.lico + self.zwrot * w

    def slup(self, x, y, r, opis, do=None):
        return walec(self.czesc, DODAJ, x, y, r, self.z(0), self.z(self.odleglosc + ZAGLEBIENIE if do is None else do),
                     self.uklad, opis, self.e["id"])

    def otwor(self, x, y, r, glebokosc, opis=T("otwór pod wkręt")):
        return walec(self.czesc, OTWOR, x, y, r, self.z(-0.01), self.z(glebokosc), self.uklad, opis, self.e["id"])

    def blok(self, x0, y0, x1, y1, w0, w1, opis):
        return pudlo(self.czesc, DODAJ, x0, y0, x1, y1, self.z(w0), self.z(w1), self.uklad, opis, self.e["id"])

    def profil(self, punkty, od, do, wzdluz, opis):
        """Pryzmat o przekroju (pozycja, w), wyciągnięty wzdłuż osi y albo x płytki."""
        p = [(a, self.z(w)) for a, w in punkty]
        if wzdluz == "y":
            u = Uklad(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
            return pryzmat(self.czesc, DODAJ, p, -do, -od, self.uklad.zloz(u), opis, self.e["id"])
        u = Uklad(((0, 0, 1), (1, 0, 0), (0, 1, 0)))
        return pryzmat(self.czesc, DODAJ, p, od, do, self.uklad.zloz(u), opis, self.e["id"])


def dostepne(definicja, montaz):
    """Sposoby mocowania do wyboru; wsporniki ma każda płytka z otworami, która patrzy w pokrywę."""
    m = definicja["mocowanie"]
    lista = [k for k in m.get("mozliwe", NAZWY) if k not in PRZY_POKRYWIE]
    return [*PRZY_POKRYWIE, *lista] if montaz == "pokrywa" and definicja.get("otwory") else lista


def zbuduj(projekt, e, postac, uklad, granice, wkrety_dostepne):
    m = postac.mocowanie(e["mocowanie"])
    rodzaj = m["rodzaj"]
    if rodzaj == "brak":
        return Mocowanie()
    # Wsporniki wyrastają z korpusu, choć wysokość płytki liczy się od pokrywy.
    rama = Rama(e, postac, uklad, granice, "dno" if rodzaj in ("wsporniki", "ramka") else e["montaz"])
    if rama.odleglosc < 0.2 and rodzaj != "pionowe":
        raise BladMocowania(T("płytka dotyka powierzchni, do której jest mocowana; zwiększ odstęp"))
    kontekst = Kontekst(projekt["parametry"], m, rama, postac, wkrety_dostepne, granice)
    return BUDOWNICZY[rodzaj](kontekst)


@dataclass
class Kontekst:
    p: dict
    m: dict
    rama: Rama
    postac: object
    wkrety: dict
    granice: dict

    def wkret(self, domyslny="wkret_2x10"):
        return self.wkret_o_nazwie(self.m.get("wkret") or domyslny)

    def wkret_nog(self):
        """Półka i ramka trzymają się korpusu tym samym wkrętem co pokrywa, żeby nie mnożyć rodzajów."""
        return self.wkret_o_nazwie(self.p["wkret_pokrywy"])

    def wkret_o_nazwie(self, nazwa):
        if nazwa not in self.wkrety:
            raise BladMocowania(T("nieznany wkręt „{0}”").format(nazwa))
        return self.wkrety[nazwa]

    @property
    def podloze(self):
        return {"dno": self.p["dno"], "pokrywa": self.p["pokrywa"]}.get(self.rama.podstawa, self.p["sciana"])

    def liczba(self, klucz):
        return self.postac.liczba(self.m[klucz])


# ------------------------------------------------------------------ słupki

def _slupki(k):
    k.rama.wymagaj_plaskiej()
    otwory = k.postac.otwory()
    if not otwory:
        raise BladMocowania(T("płytka nie ma otworów, wybierz szyny, zatrzaski albo dociski"))
    wynik = Mocowanie()
    for x, y, srednica in otwory:
        _dodaj_slupek(k, wynik, x, y, srednica)
    _dodaj_podpory(k, wynik)
    return wynik


def _dodaj_slupek(k, wynik, x, y, srednica=None):
    r, wkret = k.rama, k.wkret()
    polaczenie = wkrety.dobierz(wkret, r.grubosc, r.odleglosc + k.podloze)
    promien = float(k.m.get("srednica") or wkret["slupek"]) / 2
    otwor = wkrety.srednica_otworu(wkret, k.p["kompensacja_otworow"]) / 2
    wynik.ksztalty += [r.slup(x, y, promien, T("słupek")), r.otwor(x, y, otwor, polaczenie.glebokosc)]
    wynik.wkrety.append(Wkret(x, y, r.z(-r.grubosc), r.zwrot, polaczenie, r.uklad, r.e["id"]))
    if not polaczenie.poprawne:
        wynik.uwagi.append(("blad", polaczenie.komunikat + _rada(k, polaczenie)))
    sprawdz_otwor_plytki(wynik, wkret, srednica)
    _omin_elementy(k, wynik, x, y, promien, otwor)


def _od_spodu(k):
    """Śruba idzie od spodu przez dno i tuleję w metalowy słupek dystansowy, który trzyma całą wieżę płytek.

    Tworzywo jest tu tylko ściskane, więc gwint się nie wyrabia, a łeb chowa się w dnie i nie ociera o szyny.
    """
    k.rama.wymagaj_plaskiej()
    r, wkret, wynik = k.rama, k.wkret("sruba_m3x10"), Mocowanie()
    dno = r.odleglosc + k.podloze
    pod_lbem = dno - wkret["wysokosc_lba"] - LUZ_LBA_W_DNIE
    w_slupku = wkret["dlugosc"] - pod_lbem - r.grubosc
    if pod_lbem < wkrety.MIN_POD_LBEM:
        wynik.uwagi.append(("blad", T("pod łbem śruby zostaje za mało tworzywa; zwiększ odstęp płytki")))
    if w_slupku < wkret["srednica"]:
        wynik.uwagi.append(("blad", T("śruba wchodzi w metalowy słupek tylko na {0:.1f} mm; zmniejsz odstęp płytki o {1:.1f} mm").format(w_slupku, wkret["srednica"] - w_slupku)))
    polaczenie = wkrety.Polaczenie(wkret, 0.0, w_slupku, 0.0)
    for x, y, srednica in k.postac.otwory():
        wynik.ksztalty += [
            r.slup(x, y, PROMIEN_TULEI, TULEJA), r.otwor(x, y, wkret["przelot"] / 2, dno + 1.0, T("otwór śruby")),
            walec(r.czesc, OTWOR, x, y, wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA, r.z(pod_lbem), r.z(dno + 1.0), r.uklad, T("zagłębienie łba"), r.e["id"])]
        wynik.wkrety.append(Wkret(x, y, r.z(pod_lbem), -r.zwrot, polaczenie, r.uklad, r.e["id"], pod_lbem + r.grubosc))
        _omin_elementy(k, wynik, x, y, PROMIEN_TULEI, wkret["przelot"] / 2)
    return wynik


def _rada(k, polaczenie):
    """Co zmienić w obudowie, żeby posiadany wkręt pasował."""
    if not polaczenie.brak:
        return ""
    if k.rama.podstawa == "pokrywa" and k.p.get("panel"):
        return T("; wybierz krótszy wkręt albo pogrub panel do {0:g} mm").format(math.ceil((k.p["pokrywa"] + polaczenie.brak) * 10 - 1e-6) / 10)
    if k.rama.podstawa == "pokrywa":
        return f"; wybierz „{NAZWY['wsporniki']}”"
    if k.rama.podstawa in BOCZNE:
        return T("; pogrub ściankę do {0:g} mm").format(grubosc_na_wkret(k.p, polaczenie))
    return T("; zwiększ odstęp płytki do {0:g} mm").format(math.ceil((k.rama.e['z'] + polaczenie.brak) * 10 - 1e-6) / 10)


def grubosc_na_wkret(p, polaczenie):
    """Ścianka, przy której wkręt płytki stojącej przy niej już jej nie przebije."""
    return math.ceil((p["sciana"] + polaczenie.brak) * 10 - 1e-6) / 10


def sprawdz_otwor_plytki(wynik, wkret, srednica):
    if not srednica:
        return
    if wkret["srednica"] > srednica - 0.2:
        wynik.uwagi.append(("ostrzezenie", T("wkręt Ø{0:g} nie przejdzie swobodnie przez otwór Ø{1:g}").format(wkret['srednica'], srednica)))
    if wkret["srednica_lba"] < srednica + 0.4:
        wynik.uwagi.append(("ostrzezenie", T("łeb wkręta Ø{0:g} może wpaść w otwór Ø{1:g}").format(wkret['srednica_lba'], srednica)))


def _omin_elementy(k, wynik, x, y, promien, otwor):
    """Podcina słupek przy elementach płytki, np. przy ramce szkła wyświetlacza."""
    r = k.rama
    slupek = r.slup(x, y, promien, "").bryla()
    for b in k.postac.bryly(r.uklad):
        if b.rola not in ("twarde", "przelotowe") or not zderzenie(slupek, b, 0.3):
            continue
        wynik.ksztalty.append(pudlo(r.czesc, PODCIECIE, b.od[0] - 0.3, b.od[1] - 0.3, b.do[0] + 0.3, b.do[1] + 0.3,
                                    b.od[2] - 0.3, b.do[2] + 0.3, r.uklad, T("podcięcie: {0}").format(b.nazwa), r.e["id"]))
        dx = max(b.od[0] - x, x - b.do[0], 0)
        dy = max(b.od[1] - y, y - b.do[1], 0)
        if (dx * dx + dy * dy) ** 0.5 - 0.3 < otwor + 0.8:
            wynik.uwagi.append(("blad", T("{0} jest za blisko otworu montażowego, słupek byłby za cienki").format(b.nazwa)))


def _dodaj_podpory(k, wynik):
    for x0, y0, x1, y1 in k.m.get("podpory", []):
        punkty = [k.postac.liczba(v) for v in (x0, y0, x1, y1)]
        wynik.ksztalty.append(k.rama.blok(*punkty, 0, k.rama.odleglosc + ZAGLEBIENIE, "podpora"))


# ------------------------------------------------------------------ wsporniki w korpusie

def _wsporniki(k):
    """Podparcie płytki zwróconej do pokrywy, zrośnięte z korpusem.

    Wkręt wchodzi od przodu płytki w głąb obudowy, więc mieści się na całą
    długość. Przy okazji pokrywa schodzi bez ciągnięcia za przewody.
    """
    if k.rama.e["montaz"] != "pokrywa":
        raise BladMocowania(T("wsporniki w korpusie są dla płytek mocowanych przy pokrywie; wybierz słupki"))
    k.rama.wymagaj_plaskiej()
    if not k.postac.otwory():
        raise BladMocowania(T("płytka nie ma otworów, wybierz dociski"))
    wynik = Mocowanie()
    for x, y, srednica in k.postac.otwory():
        _dodaj_wspornik(k, wynik, x, y, srednica)
    _sprawdz_miejsce_na_leb(k, wynik)
    return wynik


def _dodaj_wspornik(k, wynik, x, y, srednica):
    r, wkret = k.rama, k.wkret()
    _wspornik_pod_wkret(k, wynik, x, y, wkret, r.grubosc, 0.0)
    sprawdz_otwor_plytki(wynik, wkret, srednica)


def _wspornik_pod_wkret(k, wynik, x, y, wkret, grubosc, glebiej):
    """Wspornik, którego górna powierzchnia leży `glebiej` pod licem płytki; mocuje część grubości `grubosc`."""
    r = k.rama
    polaczenie = wkrety.dobierz(wkret, grubosc, r.odleglosc - glebiej + k.podloze)
    promien = float(wkret["slupek"]) / 2
    otwor = wkrety.srednica_otworu(wkret, k.p["kompensacja_otworow"]) / 2
    glebokosc = max(polaczenie.glebokosc, wkret.get("glebokosc_wkladki", 0.0) + 1.0 if wkret.get("glebokosc_wkladki") else 0.0)
    wynik.ksztalty += _bryly_wspornika(k, x, y, promien, glebokosc + wkrety.MIN_DNO, glebiej)
    wynik.ksztalty.append(walec(r.czesc, OTWOR, x, y, otwor, r.z(glebiej - 0.01), r.z(glebiej + glebokosc), r.uklad, T("otwór pod wkręt"), r.e["id"]))
    wynik.wkrety.append(Wkret(x, y, r.z(glebiej - grubosc), r.zwrot, polaczenie, r.uklad, r.e["id"], grubosc))
    if not polaczenie.poprawne:
        wynik.uwagi.append(("blad", polaczenie.komunikat))


def _bryly_wspornika(k, x, y, promien, wysokosc, glebiej=0.0):
    """Blok przy najbliższej ściance ze skosem 45° od spodu; z dala od ścianek słupek do dna."""
    r = k.rama
    srodek = r.uklad.punkt((x, y, r.z(glebiej)))
    odstepy = {s: k.granice[s] - iloczyn(srodek, SCIANY[s]) for s in BOCZNE}
    sciana = min(odstepy, key=odstepy.get)
    if odstepy[sciana] > ZASIEG_WSPORNIKA or not r.uklad.prosty:
        return [walec(r.czesc, DODAJ, x, y, promien, r.z(glebiej), r.z(r.odleglosc + ZAGLEBIENIE), r.uklad, "wspornik", r.e["id"], ROZSZERZENIE_SLUPA)]
    normalna = SCIANY[sciana]
    wzdluz = wektorowy(normalna, (0, 0, 1))
    uklad = Uklad(tuple((normalna[i], (0, 0, 1)[i], wzdluz[i]) for i in range(3)))
    od, do = _szerokosc_wspornika(odstepy, sciana, wzdluz, iloczyn(srodek, wzdluz), promien)
    tyl, gora = k.granice[sciana] + ZAGLEBIENIE, srodek[2]
    przod, spod = k.granice[sciana] - odstepy[sciana] - promien, gora - wysokosc
    blok = [(przod, spod), (tyl, spod), (tyl, gora), (przod, gora)]
    skos = [(przod, spod), (tyl, spod - (tyl - przod)), (tyl, spod)]
    do_dna = spod + ZAGLEBIENIE
    if tyl - przod > do_dna:
        # W niskiej obudowie skos kończy się na dnie. Bryła i tak byłaby przycięta, ale plansza pokazałaby go na zewnątrz.
        skos[1:2] = [(przod + do_dna, -ZAGLEBIENIE), (tyl, -ZAGLEBIENIE)]
    return [pryzmat(r.czesc, DODAJ, p, od, do, uklad, "wspornik", r.e["id"]) for p in (blok, skos)]


def _szerokosc_wspornika(odstepy, sciana, wzdluz, srodek, promien):
    """Przy narożu blok sięga drugiej ścianki, żeby nie zostawić szczeliny nie do wydrukowania."""
    od, do = srodek - promien, srodek + promien
    for s in BOCZNE:
        zwrot = iloczyn(SCIANY[s], wzdluz)
        if s == sciana or not zwrot or odstepy[s] - promien > MIN_SZCZELINA:
            continue
        koniec = srodek + zwrot * (odstepy[s] + ZAGLEBIENIE)
        od, do = min(od, koniec), max(do, koniec)
    return od, do


def _ramka(k):
    """Płytka jest przykręcona do ramki, a ramka do korpusu: wyświetlacz wyjmuje się razem z nią.

    Ramka to płyta pod elementami płytki, z wycięciem na przewody. Jej uszy
    wystają poza płytkę, więc wkręty ramki są dostępne bez zdejmowania wyświetlacza.
    """
    r = k.rama
    if r.e["montaz"] != "pokrywa":
        raise BladMocowania(T("ramka jest dla płytek zwróconych do pokrywy; na dnie służy do tego półka"))
    r.wymagaj_plaskiej()
    if not k.postac.otwory():
        raise BladMocowania(T("ramka wymaga płytki z otworami"))
    gr, czesc = 2.4, f"ramka_{r.e['id']}"
    odstep = max(_odstep_nad_polka(k, gr), _pod_plytka(k) + 0.6)
    noga = k.wkret_nog()
    margines = max(noga["slupek"], noga["srednica_lba"] + 1.6) + 0.6
    os = "y" if r.dl >= r.szer else "x"
    mx, my = (0.0, margines) if os == "y" else (margines, 0.0)
    wynik = Mocowanie()
    wynik.ksztalty.append(pudlo(czesc, DODAJ, -mx, -my, r.dl + mx, r.szer + my, r.z(odstep), r.z(odstep + gr), r.uklad, "ramka", r.e["id"], 2.0))
    _slupki_na_polce(k, wynik, czesc, odstep, gr, T("słupek ramki"))
    _okna_ramki(k, wynik, czesc, odstep, gr)
    for x, y in _uszy_ramki(r, mx, my, noga):
        wynik.ksztalty.append(walec(czesc, OTWOR, x, y, noga["przelot"] / 2, r.z(odstep - 0.1), r.z(odstep + gr + 0.1), r.uklad, "przelot", r.e["id"]))
        _wspornik_pod_wkret(k, wynik, x, y, noga, gr, odstep + gr)
    _sprawdz_miejsce_na_leb(k, wynik)
    return wynik


def _uszy_ramki(r, mx, my, wkret):
    """Uszy w narożach ramki: tam najbliżej do ścianki, więc zamiast słupa przez całą obudowę wystarcza krótki wspornik."""
    d = wkret["slupek"] / 2 + 0.3
    xs = (-mx / 2, r.dl + mx / 2) if mx else (d, r.dl - d)
    ys = (-my / 2, r.szer + my / 2) if my else (d, r.szer - d)
    return [(x, y) for x in xs for y in ys]


def _pod_plytka(k):
    """Jak głęboko sięgają elementy po tej stronie płytki, po której stoi mocowanie."""
    r = k.rama
    glebokosci = [max((v - r.lico) * r.zwrot for v in (b.od[2], b.do[2])) for b in k.postac.bryly(r.uklad) if b.rola == "twarde"]
    return max([0.0] + glebokosci)


def _okna_ramki(k, wynik, czesc, odstep, gr):
    """Wycięcie na przewody i odciążenie środka płyty; przy słupkach zostaje pełny materiał."""
    r = k.rama
    for b in k.postac.bryly(r.uklad):
        if b.rola == "przewody":
            wynik.ksztalty.append(pudlo(czesc, OTWOR, b.od[0] - 1.0, b.od[1] - 1.0, b.do[0] + 1.0, b.do[1] + 1.0,
                                        r.z(odstep - 0.1), r.z(odstep + gr + 0.1), r.uklad, T("okno na przewody"), r.e["id"], 1.0))
    if r.dl > 34 and r.szer > 26:
        wynik.ksztalty.append(pudlo(czesc, OTWOR, 12.0, 7.0, r.dl - 12.0, r.szer - 7.0, r.z(odstep - 0.1), r.z(odstep + gr + 0.1),
                                    r.uklad, T("odciążenie"), r.e["id"], 3.0))


def _przez_pokrywe(k):
    """Wkręt przechodzi od czoła przez pokrywę i płytkę, a trzyma się listwy dociskowej z tyłu.

    Tak długi wkręt pasuje do cienkiej pokrywy: łeb chowa się w zagłębieniu,
    a nadmiar długości przejmuje listwa, której grubość wynika z wkręta.
    """
    r, wkret, p = k.rama, k.wkret(), k.p
    if r.e["montaz"] != "pokrywa":
        raise BladMocowania(T("ten sposób jest dla płytek mocowanych do pokrywy"))
    r.wymagaj_plaskiej()
    otwory = k.postac.otwory()
    if len(otwory) < 2:
        raise BladMocowania(T("listwa dociskowa wymaga płytki z co najmniej dwoma otworami"))
    wgleb = wkrety.zaglebienie_lba(wkret, p["pokrywa"])
    mocowana = p["pokrywa"] - wgleb + r.odleglosc + r.grubosc
    grubosc = round(max(wkrety.potrzebny_material(wkret, mocowana), 4.0), 1)
    polaczenie = wkrety.dobierz(wkret, mocowana, grubosc + 0.05)
    wynik, szczyt = Mocowanie(), r.odleglosc + p["pokrywa"]
    if not polaczenie.poprawne:
        wynik.uwagi.append(("blad", polaczenie.komunikat))
    for x, y, srednica in otwory:
        wynik.ksztalty += [
            r.slup(x, y, wkret["slupek"] / 2, T("słupek")),
            walec("pokrywa", OTWOR, x, y, wkret["przelot"] / 2, r.z(-0.01), r.z(szczyt + 1), r.uklad, T("przelot śruby"), r.e["id"]),
            walec("pokrywa", OTWOR, x, y, wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA, r.z(szczyt - wgleb), r.z(szczyt + 1), r.uklad, T("zagłębienie łba"), r.e["id"])]
        wynik.wkrety.append(Wkret(x, y, r.z(szczyt - wgleb), -r.zwrot, polaczenie, r.uklad, r.e["id"], mocowana))
        sprawdz_otwor_plytki(wynik, wkret, srednica)
        _omin_elementy(k, wynik, x, y, wkret["slupek"] / 2, wkret["przelot"] / 2)
    _listwy_dociskowe(k, wynik, otwory, wkret, polaczenie, grubosc)
    if p["uszczelnienie"]:
        wynik.uwagi.append(("ostrzezenie", T("wkręty wyświetlacza przebijają pokrywę; w obudowie uszczelnianej wybierz wsporniki w korpusie")))
    return wynik


def _listwy_dociskowe(k, wynik, otwory, wkret, polaczenie, grubosc):
    """Dwie listwy wzdłuż dłuższego boku; nad elementami płytki przechodzą mostkiem."""
    r, czesc = k.rama, f"listwa_{k.rama.e['id']}"
    b = max(wkret["slupek"] / 2 + 0.5, 3.0)
    i = 1 if r.dl >= r.szer else 0
    for _, para in sorted(_rzedy(otwory, i).items()):
        a0, a1 = min(o[1 - i] for o in para), max(o[1 - i] for o in para)
        c = sum(o[i] for o in para) / len(para)
        # Listwa nie wystaje poza płytkę, dzięki czemu nie odsuwa jej od ścianki ze złączami.
        c0, c1 = max(c - b, 0.0), min(c + b, (r.dl, r.szer)[i])
        prost = (lambda u0, u1: (max(u0, 0.0), c0, min(u1, r.dl), c1)) if i == 1 else (lambda u0, u1: (c0, max(u0, 0.0), c1, min(u1, r.szer)))
        wystaje = _za_plytka(k, prost(a0 + b, a1 - b))
        spod = max(grubosc, wystaje + 0.4 + 2.4)
        for o in para:
            wynik.ksztalty.append(r.blok(*prost(o[1 - i] - b, o[1 - i] + b), -r.grubosc - spod, -r.grubosc, T("listwa dociskowa")))
        wynik.ksztalty.append(r.blok(*prost(a0, a1), -r.grubosc - spod, -r.grubosc - (wystaje + 0.4 if wystaje else 0.0), T("listwa dociskowa")))
        for x, y, _ in para:
            wynik.ksztalty.append(walec(czesc, OTWOR, x, y, wkrety.srednica_otworu(wkret, k.p["kompensacja_otworow"]) / 2,
                                        r.z(-r.grubosc + 0.01), r.z(-r.grubosc - polaczenie.glebokosc), r.uklad, T("otwór pod wkręt"), r.e["id"]))
    wynik.ksztalty = [replace(q, czesc=czesc) if q.opis == "listwa dociskowa" else q for q in wynik.ksztalty]


def _rzedy(otwory, i):
    """Otwory pogrupowane w rzędy o tej samej współrzędnej `i`."""
    rzedy = {}
    for o in otwory:
        klucz = next((q for q in rzedy if abs(q - o[i]) < 1.0), o[i])
        rzedy.setdefault(klucz, []).append(o)
    return rzedy


def _za_plytka(k, prost):
    """Wysokość elementów na odwrocie płytki w pasie zajętym przez listwę."""
    r, (x0, y0, x1, y1) = k.rama, prost
    tyl = r.z(-r.grubosc)
    wysokosci = [max((tyl - v) * r.zwrot for v in (b.od[2], b.do[2])) for b in k.postac.bryly(r.uklad)
                 if b.rola == "twarde" and b.od[0] < x1 and b.do[0] > x0 and b.od[1] < y1 and b.do[1] > y0]
    return max([0.0] + wysokosci)


def _sprawdz_miejsce_na_leb(k, wynik):
    r, leb = k.rama, k.wkret()["wysokosc_lba"]
    przod = r.uklad.punkt((0, 0, r.z(-r.grubosc)))[2]
    wolne = k.granice["pokrywa"] - przod
    if wolne < leb + LUZ_NAD_LBEM - 1e-6:
        wynik.uwagi.append(("blad", T("łeb wkręta ma {0:g} mm, a między płytką a pokrywą jest {1:.1f} mm; odsuń płytkę od pokrywy").format(leb, wolne)))


# ------------------------------------------------------------------ szyny i zatrzaski

def odksztalcenie(dlugosc, grubosc, ugiecie):
    """Odkształcenie u nasady belki wspornikowej, w procentach."""
    return 150.0 * grubosc * ugiecie / (dlugosc * dlugosc)


def _lozysko(k, wynik):
    """Dwie szyny podpierające płytkę i prowadnice boczne wspólne dla szyn i zatrzasków."""
    r = k.rama
    r.wymagaj_plaskiej()
    od, do = k.liczba("podparcie_od"), k.liczba("podparcie_do")
    bok, szer, luz = k.liczba("podparcie_od_boku"), k.liczba("podparcie_szer"), k.p["luz_plytki"]
    dol = r.odleglosc + ZAGLEBIENIE
    for y0, y1 in ((bok, bok + szer), (r.szer - bok - szer, r.szer - bok)):
        wynik.ksztalty.append(r.blok(od, y0, do, y1, 0, dol, "szyna"))
    dl = min(9.0, (do - od) / 3)
    for x0 in (od, do - dl):
        wynik.ksztalty.append(r.blok(x0, -luz - 1.6, x0 + dl, -luz, -r.grubosc - 0.4, dol, "prowadnica"))
        wynik.ksztalty.append(r.blok(x0, r.szer + luz, x0 + dl, r.szer + luz + 1.6, -r.grubosc - 0.4, dol, "prowadnica"))


def _zlacze_na_koncu(k, znak):
    """Czy na tym końcu płytki jest złącze z otwartym wyprowadzeniem — wtedy oporem jest ścianka."""
    for z in k.postac.definicja.get("zlacza", []):
        tryb = k.rama.e["zlacza"].get(z["id"], {}).get("tryb", "auto")
        if tryb != "brak" and z["os"][0] == znak:
            return True
    return False


def _strefy_ogranicznika(k, przod):
    """Strefy z biblioteki pomniejszone o gniazda wystające za ten koniec płytki, także zaślepione."""
    r = k.rama
    wystaje = [b for b in k.postac.bryly(r.uklad) if b.rola in ("twarde", "przelotowe") and (b.od[0] < -0.1 if przod else b.do[0] > r.dl + 0.1)]
    strefy = [(k.postac.liczba(a), k.postac.liczba(b)) for a, b in k.m["strefy_ogranicznika"]]
    for b in wystaje:
        strefy = [s for od, do in strefy for s in ((od, min(do, b.od[1] - 0.3)), (max(od, b.do[1] + 0.3), do))]
    return sorted({s for s in strefy if s[1] - s[0] >= NAJWEZSZY_OGRANICZNIK})


def _zaczep_koncowy(k, wynik, przod):
    r, luz = k.rama, k.p["luz_plytki"]
    wys = k.liczba("wys_zaczepu")
    x, kier = (-luz, -1) if przod else (r.dl + luz, 1)
    ugiecie = luz + k.m.get("zachodzenie", ZACHODZENIE)      # piny tuż przy krawędzi wymagają krótszego noska
    g = GRUBOSC_ZACZEPU
    punkty = [(x, r.odleglosc + ZAGLEBIENIE), (x + kier * g, r.odleglosc + ZAGLEBIENIE),
              (x + kier * g, -wys - 2.0), (x + kier * 0.3, -wys - 2.0),
              (x - kier * ugiecie, -wys - 0.5), (x - kier * ugiecie, -wys), (x, -wys)]
    for y0, y1 in _strefy_ogranicznika(k, przod):
        wynik.ksztalty.append(r.profil(punkty, y0, y1, "y", "zaczep"))
    _sprawdz_ugiecie(k, wynik, r.odleglosc + wys, ugiecie)


def _sprawdz_ugiecie(k, wynik, dlugosc, ugiecie):
    e = odksztalcenie(dlugosc, GRUBOSC_ZACZEPU, ugiecie)
    limit = LIMIT_ODKSZTALCENIA.get(k.p["material"], 2.0)
    if e > limit:
        wynik.uwagi.append(("ostrzezenie", T("zaczep odkształci się o {0:.1f}% (zalecane do {1:g}% dla {2}); podnieś płytkę, żeby zaczep był dłuższy").format(e, limit, k.p['material'])))


def _opor(k, wynik, przod):
    """Sztywny klocek zamiast zaczepu."""
    r, luz = k.rama, k.p["luz_plytki"]
    x0, x1 = (-luz - 1.6, -luz) if przod else (r.dl + luz, r.dl + luz + 1.6)
    for y0, y1 in _strefy_ogranicznika(k, przod):
        wynik.ksztalty.append(r.blok(x0, y0, x1, y1, -r.grubosc - 0.4, r.odleglosc + ZAGLEBIENIE, T("opór")))


def _szyny(k):
    """Płytkę wsuwa się pod kątem złączem w ściankę, a drugi koniec wciska pod zaczepy."""
    wynik = Mocowanie()
    _lozysko(k, wynik)
    przod, tyl = _zlacze_na_koncu(k, -1), _zlacze_na_koncu(k, 1)
    if not przod:
        _zaczep_koncowy(k, wynik, True)
    if not tyl:
        _zaczep_koncowy(k, wynik, False)
    if przod and tyl:
        wynik.uwagi.append(("ostrzezenie", T("złącza są po obu końcach płytki, nie ma miejsca na ogranicznik wysuwania")))
    return wynik


def _zatrzaski(k):
    wynik = Mocowanie()
    _lozysko(k, wynik)
    for przod, znak in ((True, -1), (False, 1)):
        if not _zlacze_na_koncu(k, znak):
            _opor(k, wynik, przod)
    r, luz, wys, g = k.rama, k.p["luz_plytki"], k.liczba("wys_zaczepu"), GRUBOSC_ZACZEPU
    x0, x1 = (k.postac.liczba(v) for v in k.m["strefa_zatrzaskow"])
    ugiecie = luz + ZACHODZENIE
    for y, kier in ((-luz, -1), (r.szer + luz, 1)):
        punkty = [(y, r.odleglosc + ZAGLEBIENIE), (y + kier * g, r.odleglosc + ZAGLEBIENIE), (y + kier * g, -wys - 2.0),
                  (y + kier * 0.3, -wys - 2.0), (y - kier * ugiecie, -wys - 0.5), (y - kier * ugiecie, -wys), (y, -wys)]
        wynik.ksztalty.append(r.profil(punkty, x0, x1, "x", "zatrzask"))
    _sprawdz_ugiecie(k, wynik, r.odleglosc + wys, ugiecie)
    wynik.uwagi.append(("informacja", T("zatrzaski muszą mieć ok. 1 mm miejsca na odgięcie na boki")))
    return wynik


# ------------------------------------------------------------------ dociski, półka, prowadnice pionowe

def _dociski(k):
    """Wkręty stoją obok krawędzi, a ich łby dociskają płytkę — dla płytek bez otworów."""
    k.rama.wymagaj_plaskiej()
    wynik, r, wkret = Mocowanie(), k.rama, k.wkret()
    bok = wkret["srednica"] / 2 + 0.4
    if wkret["srednica_lba"] / 2 < bok + 0.3:
        wynik.uwagi.append(("blad", T("łeb wkręta jest za mały, żeby docisnąć krawędź płytki")))
    for x in (0.18 * r.dl, 0.82 * r.dl):
        for y in (-bok, r.szer + bok):
            _dodaj_slupek(k, wynik, x, y)
    return wynik


def _polka(k):
    """Osobna półka na własnych słupkach: pozwala ustawić płytkę nad innym elementem."""
    r = k.rama
    r.wymagaj_plaskiej()
    if r.e["montaz"] != "dno":
        raise BladMocowania(T("półka może stać tylko na dnie"))
    if not k.postac.otwory():
        raise BladMocowania(T("półka wymaga płytki z otworami"))
    gr, margines = 2.4, 8.0
    odstep = _odstep_nad_polka(k, gr)
    potrzeba = odstep + gr + wkrety.potrzebny_material(k.wkret_nog(), gr) - k.p["dno"]
    if r.odleglosc < potrzeba - 1e-6:
        raise BladMocowania(T("na półkę potrzeba co najmniej {0:g} mm od dna").format(math.ceil(potrzeba * 10 - 1e-6) / 10))
    czesc = f"polka_{r.e['id']}"
    os = "y" if _zlacze_na_koncu(k, 1) or _zlacze_na_koncu(k, -1) else "x"
    mx, my = (0.0, margines) if os == "y" else (margines, 0.0)
    wynik = Mocowanie()
    plyta = pudlo(czesc, DODAJ, -mx, -my, r.dl + mx, r.szer + my, r.z(odstep), r.z(odstep + gr), r.uklad, T("półka"), r.e["id"], 1.5)
    wynik.ksztalty.append(plyta)
    _slupki_na_polce(k, wynik, czesc, odstep, gr)
    _nogi_polki(k, wynik, czesc, odstep, gr, mx, my)
    return wynik


def _odstep_nad_polka(k, gr):
    """Słupki na półce są tak wysokie, żeby wkręt płytki nie wyszedł pod spodem."""
    return max(4.0, math.ceil((wkrety.potrzebny_material(k.wkret(), k.rama.grubosc) - gr) * 10 - 1e-6) / 10)


def _slupki_na_polce(k, wynik, czesc, odstep, gr, opis=T("słupek")):
    r, wkret = k.rama, k.wkret()
    polaczenie = wkrety.dobierz(wkret, r.grubosc, odstep + gr)
    for x, y, _ in k.postac.otwory():
        wynik.ksztalty.append(walec(czesc, DODAJ, x, y, wkret["slupek"] / 2, r.z(0), r.z(odstep + 0.4), r.uklad, opis, r.e["id"]))
        wynik.ksztalty.append(walec(czesc, OTWOR, x, y, wkrety.srednica_otworu(wkret, k.p["kompensacja_otworow"]) / 2,
                                    r.z(-0.01), r.z(polaczenie.glebokosc), r.uklad, T("otwór pod wkręt"), r.e["id"]))
        wynik.wkrety.append(Wkret(x, y, r.z(-r.grubosc), r.zwrot, polaczenie, r.uklad, r.e["id"]))
    if not polaczenie.poprawne:
        wynik.uwagi.append(("blad", polaczenie.komunikat))


def _nogi_polki(k, wynik, czesc, odstep, gr, mx, my):
    r, wkret = k.rama, k.wkret_nog()
    noga = r.odleglosc - odstep - gr
    polaczenie = wkrety.dobierz(wkret, gr, noga + k.p["dno"])
    promien = wkret["slupek"] / 2
    xs = (-mx / 2, r.dl + mx / 2) if mx else (promien, r.dl - promien)
    ys = (-my / 2, r.szer + my / 2) if my else (promien, r.szer - promien)
    for x in xs:
        for y in ys:
            wynik.ksztalty.append(walec("korpus", DODAJ, x, y, promien, r.z(odstep + gr), r.z(r.odleglosc + ZAGLEBIENIE), r.uklad, T("noga półki"), r.e["id"]))
            wynik.ksztalty.append(walec("korpus", OTWOR, x, y, wkrety.srednica_otworu(wkret, k.p["kompensacja_otworow"]) / 2,
                                        r.z(odstep + gr - 0.01), r.z(odstep + gr + polaczenie.glebokosc), r.uklad, T("otwór pod wkręt"), r.e["id"]))
            wynik.ksztalty.append(walec(czesc, OTWOR, x, y, wkret["przelot"] / 2, r.z(odstep - 0.1), r.z(odstep + gr + 0.1), r.uklad, "przelot", r.e["id"]))
            wynik.wkrety.append(Wkret(x, y, r.z(odstep), r.zwrot, polaczenie, r.uklad, r.e["id"], gr))


def _pionowe(k):
    """Dwie prowadnice w kształcie litery U, w które wsuwa się dolną krawędź stojącej płytki."""
    r, e = k.rama, k.rama.e
    if e["montaz"] != "dno" or e["postawa"] not in ("na_dlugim_boku", "na_krotkim_boku", "na_drugim_krotkim_boku"):
        raise BladMocowania(T("prowadnice pionowe wymagają płytki stojącej na dnie"))
    wynik, luz = Mocowanie(), max(k.p["luz_plytki"], 0.15)
    na_dlugim = e["postawa"] == "na_dlugim_boku"
    dlugosc = r.dl if na_dlugim else r.szer
    # Na drugim krótkim boku na dnie stoi przeciwny koniec płytki, więc wysokość liczy się od niego.
    koniec = r.dl if e["postawa"] == "na_drugim_krotkim_boku" else None
    dol = -(r.uklad.punkt((koniec or 0.0, 0, 0))[2] + ZAGLEBIENIE)

    def blok(lewy, szer, gora, z0, z1):
        """Prowadnica przy lewym albo prawym brzegu płytki; węższa stoi bliżej brzegu."""
        a0 = szer / 12 if lewy else dlugosc - szer - szer / 12
        return _blok_pionowy(k, na_dlugim, koniec, a0, a0 + szer, dol, gora, z0, z1)

    z_tylu, z_przodu, tylko_dol = (r.z0 - luz - 2.0, r.z0 - luz), (r.z1 + luz, r.z1 + luz + 2.0), False
    for lewy in (True, False):
        tyl = _najwyzszy(k, r.szer if na_dlugim else r.dl, lambda szer, gora: blok(lewy, szer, gora, *z_tylu))
        przod = _najwyzszy(k, r.szer if na_dlugim else r.dl, lambda szer, gora: blok(lewy, szer, gora, *z_przodu))
        tylko_dol = tylko_dol or tyl is None
        wynik.ksztalty += [tyl or blok(lewy, 6.0, 3.0, *z_tylu), *([przod] if przod else []), blok(lewy, 6.0, 0.0, z_tylu[0], z_przodu[1])]
    if tylko_dol:
        wynik.uwagi.append(("informacja", T("ma z tyłu elementy, więc prowadnice trzymają tylko dolną krawędź; zabezpiecz płytkę kroplą kleju albo przykręć ją do czoła")))
    if k.p["rodzaj_pokrywy"] != "brak":
        wynik.uwagi.append(("informacja", T("górną krawędź stojącej płytki musi przytrzymać pokrywa lub drugi punkt podparcia")))
    return wynik


def _najwyzszy(k, wysokosc, blok):
    """W szufladzie płytki nie dociska pokrywa, więc prowadnica sięga tak wysoko, jak pozwalają elementy płytki.

    None znaczy, że nawet najniższa trafiłaby w element płytki. Od strony ekranu nic to nie szkodzi: przed wypadnięciem chroni ją czoło.
    """
    if k.p["rodzaj_pokrywy"] != "brak":
        return blok(6.0, 3.0)
    wlasne = [b for b in k.postac.bryly(k.rama.uklad) if b.rola in ("twarde", "przelotowe")]
    kandydaci = (blok(szer, gora) for gora in (0.7 * wysokosc, 0.55 * wysokosc, 0.4 * wysokosc, 0.25 * wysokosc, 3.0) for szer in (6.0, 4.6))
    return next((q for q in kandydaci if not any(zderzenie(q.bryla(), b, 0.3) for b in wlasne)), None)


def _blok_pionowy(k, na_dlugim, koniec, a0, a1, b0, b1, z0, z1):
    if koniec is not None:
        b0, b1 = koniec - b1, koniec - b0
    x0, y0, x1, y1 = (a0, b0, a1, b1) if na_dlugim else (b0, a0, b1, a1)
    return pudlo("korpus", DODAJ, x0, y0, x1, y1, z0, z1, k.rama.uklad, T("prowadnica pionowa"), k.rama.e["id"])


BUDOWNICZY = {"slupki": _slupki, "od_spodu": _od_spodu, "wsporniki": _wsporniki, "ramka": _ramka, "przez_pokrywe": _przez_pokrywe, "szyny": _szyny, "zatrzaski": _zatrzaski, "dociski": _dociski,
              "polka": _polka, "pionowe": _pionowe}

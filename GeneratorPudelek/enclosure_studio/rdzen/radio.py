"""Radiostacja: prostokątny profil z szynami, zamknięty z przodu i z tyłu przykręcanymi panelami.

Każda ścianka jest pokrywą własnego pudełka i liczy ją ten sam kod co zwykłe
obudowy. Dzięki temu panel ma od razu szybki, uszczelki, gałki, opisy i mocowania
ekranów. Dwa pudełka bez dna, złączone plecami, dają profil; płytki stoją
w nim na szufladach z `szuflada`, a szuflady trzymają oba panele.

Układ radiostacji: x w prawo, y od lica przedniego panelu od środka do tyłu,
z do góry; zero leży w lewym dolnym narożu wnętrza.
"""

import dataclasses
from dataclasses import dataclass, field

from . import dzielenie, pietra, radio_dodatki, radio_plecy, radio_tloczenia, radio_uchwyty, szuflada, wyprowadzenia
from .konstrukcja import ustal_wnetrze, zbuduj as zbuduj_pudelko
from .ksztalty import DODAJ, OTWOR, pudlo
from .mocowania import Mocowanie
from .przestrzen import BOCZNE, SWIAT, Uklad, sciana_dla_osi
from .szafka import PlanSzafki
from .umieszczenie import Umieszczony
from .wnetrze import Wnetrze
from enclosure_studio.jezyk import T

UCHO = T("ucho śruby")

# Obrót pudełka, którego pokrywą jest dana ścianka: oś z pudełka wychodzi na zewnątrz, a patrząc z zewnątrz x biegnie w prawo.
OBROTY = {
    "przod": ((1, 0, 0), (0, 0, -1), (0, 1, 0)), "tyl": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "gora": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "dol": ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "lewo": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)), "prawo": ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
}
NAJMNIEJSZE = 60.0, 36.0, 50.0       # wnętrze: szerokość, wysokość, głębokość
LUZ_KONCOW = 0.4                     # szuflada nie może rozpierać paneli
LUZ_SZYNY = 1.0                      # między szyną a głośnikiem na boku
NAJKROTSZA_SZYNA = 8.0               # krótszy kawałek niczego nie podeprze
SKORUPA, SZYNA, PLYTA_PANELU = radio_dodatki.SKORUPA, T("szyna profilu"), T("płyta panelu")
NA_PRZEWOD = 10.0                    # o tyle przewód między szufladami wychodzi za nie, zanim skręci
PUSTA = 40.0, 30.0


@dataclass
class Wymiary:
    """Położenia ścian; nazwy takie same jak w `szafka.Wymiary`, żeby szuflada i rysunek nie musiały znać różnicy."""

    p: dict
    szer: float = 0.0           # szuflady razem z bokami, bez skrzydeł
    gl: float = 0.0             # najdłuższa szuflada
    w: float = 0.0              # wnętrze profilu
    h: float = 0.0
    dl: float = 0.0
    x_szuflad: float = 0.0      # lewy bok szuflad
    lewo: float = 0.0           # jak głęboko w profil wchodzi to, co siedzi w lewej ściance
    prawo: float = 0.0
    spod: float = 0.0           # miejsce zajęte pod szufladami przez elementy spodu
    panele: dict = field(default_factory=dict)       # nazwa → Panel
    pietra: list = field(default_factory=list)
    sruby: list = field(default_factory=list)
    spoiny: tuple = ()          # x cięć profilu, gdy jest szerszy niż stół
    plecy: object = None        # akumulator ze skrzynką za pełną tylną ścianą

    wspolna, wpuszczane, przez_dna, boki_przewodow, radio = True, False, False, (), True

    @property
    def scianka(self):
        return self.p["sciana"]

    @property
    def czola(self):
        return self.p["radio_panel_przod"]

    @property
    def polka(self):
        return self.p["szafka_polka"]

    @property
    def luz(self):
        return self.p["szafka_luz_bok"]

    @property
    def skrzydlo(self):
        return self.p["szafka_listwa"]

    strefa = skrzydlo

    @property
    def przy_boku(self):
        """Pas od boku wnętrza zajęty przez szyny i skrzydła szuflad na całej długości profilu."""
        return self.skrzydlo + self.luz + szuflada.ZAKLAD + 0.2

    @property
    def r_wew(self):
        """Promień wewnętrznych naroży profilu."""
        return max((self.panele[nr].plan.r_wew for nr in self.konce if nr in self.panele), default=0.0)

    @property
    def wnetrze_x(self):
        return 0.0, self.w

    @property
    def obrys_x(self):
        return -self.scianka, self.w + self.scianka

    @property
    def ztop(self):
        return self.h

    @property
    def yt(self):
        return self.dl

    @property
    def yz(self):
        return radio_plecy.tyl(self) if self.plecy else self.dl + self.p["radio_panel_tyl"]

    @property
    def gr_tylu(self):
        return radio_plecy.gr_panelu(self.p) if self.plecy else self.p["radio_panel_tyl"]

    @property
    def konce(self):
        """Ścianki, którymi naprawdę kończy się profil; za pełną tylną ścianą panel tylny należy już do skrzynki."""
        return ("przod",) if self.plecy else tuple(pietra.KONCE)

    def szyb(self, _):
        return 0.0


@dataclass
class Panel:
    nazwa: str
    plan: object                # pudełko, którego pokrywą jest ta ścianka
    uklad: Uklad                # ze współrzędnych pudełka do radiostacji

    @property
    def nr(self):
        return self.nazwa

    @property
    def elementy(self):
        return self.plan.umieszczone


class PlanRadia(PlanSzafki):
    """Plan całej radiostacji; plany pojedynczych ścianek i szuflad są w `szafka.panele` i `szafka.pietra`."""

    wlasne = ()                 # kształty, które nie należą do żadnej ścianki ani szuflady: szyny, nóżki, podpórka

    @property
    def panele(self):
        return self.szafka.panele


    @property
    def obrys_przodu(self):
        """(x0, y0, z0, x1, y1, z1) samego profilu, bez nóżek i kabłąka."""
        w, s = self.szafka, self.szafka.scianka
        return -s, 0.0, -s, w.w + s, w.dl, w.h + s

    def na_przodzie(self):
        """[(czy okrągłe, (x0, z0, x1, z1), barwa)] okien, gałek i otworów widocznych na miniaturze."""
        wynik = []
        for k in self.ksztalty:
            galka = k.rodzaj == "galka"
            if galka or k.czesc == "pokrywa_przod" and k.dzialanie == OTWOR and na_wylot(self, "przod", k) and k.wlasciciel:
                b = k.bryla()
                wynik.append((k.rodzaj in ("walec", "galka"), (b.dol[0], b.dol[2], b.gora[0], b.gora[2]), "akcent" if galka else "wnetrze"))
        return wynik


def na_wylot(plan, nr, k):
    """Czy wycięcie przechodzi przez cały panel; zagłębienia łbów i rowki uszczelek zostają pełne."""
    b, wym = k.bryla(), plan.szafka
    od, do = (-wym.czola, 0.0) if nr == "przod" else (wym.yz - wym.gr_tylu, wym.yz)
    return b.dol[1] < od + 0.3 and b.gora[1] > do - 0.3


def zbuduj(projekt):
    wym = Wymiary(projekt["parametry"])
    _wielkosc(projekt, wym)
    plan = PlanRadia(projekt, Wnetrze(0.0, 0.0, wym.w, wym.dl, wym.h), {}, {}, pas=wym.scianka)
    plan.szafka = wym
    for panel in wym.panele.values():
        _wstaw_panel(plan, panel)
    for q in wym.pietra:
        _wstaw_szuflade(plan, q)
    plan.projekt = {**projekt, "przewody": _przewody(plan)}
    _skorupa(plan, wym)
    poczatek = len(plan.ksztalty)
    if wym.plecy:
        _wstaw_akumulator(plan, wym)
    _szyny(plan, wym)
    _zlacza_szuflad(plan, wym)
    radio_uchwyty.boki(plan, wym)
    radio_tloczenia.zbuduj(plan, wym, lambda nr: _pas_konca(wym.panele[nr].plan) if nr in wym.konce else 1.0)
    radio_dodatki.pola_na_czola(plan, wym)
    radio_dodatki.zbuduj(plan, wym)
    radio_uchwyty.zbuduj(plan, wym)
    dzielenie.zbuduj(plan, wym)
    plan.wlasne = plan.ksztalty[poczatek:]
    _uwagi(plan, wym)
    return plan


# ------------------------------------------------------------------ wielkość

def _wielkosc(projekt, wym):
    """Najpierw każda ścianka i szuflada osobno, potem wszystkie jeszcze raz we wspólnym profilu."""
    p, s = projekt["parametry"], projekt["parametry"]["sciana"]
    plecy = wym.plecy = radio_plecy.policz(projekt)
    naturalne = {nr: _naturalny(projekt, nr) for nr in pietra.PANELE}
    glebokosc = {nr: w.h if w else 0.0 for nr, w in naturalne.items()}
    wym.lewo, wym.prawo = glebokosc["lewo"], glebokosc["prawo"]
    szuflady = {nr: _naturalna_szuflada(projekt, nr) for nr in range(1, pietra.ile(projekt) + 1)}
    szer, wys = lambda w: w.x1 - w.x0 if w else 0.0, lambda w: w.y1 - w.y0 if w else 0.0
    wym.szer = max(d[0] for d in szuflady.values())
    obok = wym.szer + 2 * (wym.luz + wym.skrzydlo) + wym.lewo + wym.prawo
    # Szyny dochodzą do samych paneli, więc elementy panelu muszą się zmieścić między nimi.
    wym.w = max(obok, *(szer(naturalne[nr]) + 2 * _z_boku_panelu(p, wym, nr) for nr in wym.konce if naturalne[nr]), *(szer(naturalne[nr]) for nr in ("gora", "dol")), NAJMNIEJSZE[0], p["radio_szer"] - 2 * s,
                radio_plecy.zajete_na_szerokosc(plecy) + max(szer(naturalne["tyl"]) + 2 * (plecy.scianka - s), radio_plecy.NAJWEZSZA_SKRZYNKA - 2 * s) if plecy else 0.0)
    wym.szer += wym.w - obok
    wym.x_szuflad = wym.lewo + wym.skrzydlo + wym.luz
    wym.spod = glebokosc["dol"]
    pionowo = _pietra_w_pionie(projekt, wym, szuflady)
    wym.h = max(pionowo + glebokosc["gora"], *(wys(naturalne[nr]) for nr in ("przod", "tyl", "lewo", "prawo")), NAJMNIEJSZE[1], p["radio_wys"] - 2 * s, plecy.wysokosc - 2 * s if plecy else 0.0)
    for nr in wym.konce:
        wym.panele[nr] = _panel(projekt, wym, nr, glebokosc[nr], min_dx=wym.w + 2 * s, min_dy=wym.h + 2 * s)
    od_przodu = {q.nr: _za_panelem(wym, "przod", q) for q in wym.pietra}
    od_tylu = {q.nr: _za_panelem(wym, "tyl", q) for q in wym.pietra}
    potrzeba = max(od_przodu[nr] + szuflady[nr][1] + od_tylu[nr] for nr in szuflady) + 2 * LUZ_KONCOW
    wym.dl = max(potrzeba, sum(wym.panele[nr].plan.wnetrze.h for nr in wym.konce), *(_z_pasami_koncow(wym, miara(naturalne[nr])) for nr, miara in (("lewo", szer), ("prawo", szer), ("gora", wys), ("dol", wys)) if naturalne[nr]),
                 NAJMNIEJSZE[2], p["radio_gl"] - p["radio_panel_przod"] - (radio_plecy.SCIANA_TYLU + plecy.glebokosc if plecy else p["radio_panel_tyl"]))
    _scianki(projekt, wym, glebokosc)
    ciasno = _wchodza_na_siebie(wym)
    if ciasno:
        wym.dl += 2 * ciasno + 1.0      # element ścianki stoi pośrodku długości, więc od paneli odjeżdża tylko o połowę
        _scianki(projekt, wym, glebokosc)
    wym.pietra = [_szuflada(projekt, wym, q, od_przodu[q.nr], od_tylu[q.nr]) for q in wym.pietra]
    wym.gl = max(q.gl for q in wym.pietra)
    if dzielenie.wlaczone(p) and dzielenie.za_szeroka(wym):
        wym.spoiny = dzielenie.spoiny_profilu(wym, dzielenie.spoiny_przodu(wym) or ())


def wybrana_szerokosc_panelu(projekt, nr):
    """Miejsce na elementy panelu przy wielkości wpisanej przez użytkownika; 0, gdy szerokość ma wynikać z elementów."""
    p = projekt["parametry"]
    if not p["radio_szer"]:
        return 0.0
    wym = Wymiary(p)
    wym.lewo, wym.prawo = (w.h if w else 0.0 for w in (_naturalny(projekt, "lewo"), _naturalny(projekt, "prawo")))
    return p["radio_szer"] - 2 * p["sciana"] - 2 * _z_boku_panelu(p, wym, nr)


def miejsce_na_panelach(projekt):
    """{ścianka: (szerokość, wysokość)} na elementy, bez pasów z szynami i rączkami."""
    wym = zbuduj(projekt).szafka
    konce = {nr: (wym.w - 2 * _z_boku_panelu(projekt["parametry"], wym, nr), wym.h) for nr in wym.konce}
    if wym.plecy:
        x0, x1 = wym.plecy.skrzynka
        konce["tyl"] = x1 - x0 - 2 * wym.plecy.scianka, wym.h - 2 * (wym.plecy.scianka - wym.scianka)
    boki = {"gora": (wym.w, wym.dl), "dol": (wym.w, wym.dl), "lewo": (wym.dl, wym.h), "prawo": (wym.dl, wym.h)}
    return {**konce, **boki}


def _z_pasami_koncow(wym, dlugosc):
    """Przy panelach profil ma kołnierz uszczelki i uszy śrub. Głośnik albo pokrętło na boku staje między nimi, bo inaczej wycinałoby w nich dziury."""
    return dlugosc + 2 * max(_pas_konca(wym.panele[nr].plan) for nr in wym.konce)


def kolnierz(plan):
    """Długość zgrubienia profilu przy panelu, w którym siedzi uszczelka."""
    return 4.0 + 2 * (plan.pas - plan.p["sciana"]) if plan.p["uszczelnienie"] else 1.0


def _pas_konca(plan):
    if plan.p["naroza"] == "pancerne":
        return kolnierz(plan)      # słupy biegną przez całą długość, więc elementów i tak nie da się przed nimi postawić
    return max([kolnierz(plan)] + [plan.wnetrze.h - k.bryla().dol[2] + 0.5 for k in plan.ksztalty if k.czesc == "korpus" and k.opis == UCHO])


def _scianki(projekt, wym, glebokosc):
    _dopasuj_konce(projekt, wym)
    for nr in pietra.BOKI:
        a, b = (wym.w, wym.dl) if nr in ("gora", "dol") else (wym.dl, wym.h)
        grubosc = pietra.parametry(projekt, nr)["sciana"]
        wym.panele[nr] = _panel(projekt, wym, nr, glebokosc[nr], min_dx=a + 2 * grubosc, min_dy=b + 2 * grubosc)


def _wchodza_na_siebie(wym):
    """O ile głośnik albo wentylator na boku zachodzi wzdłuż radiostacji na elementy przodu i tyłu."""
    konce = {nr: _bryly_swiata(wym.panele[nr]) for nr in wym.konce}
    najwiecej = 0.0
    for nr in pietra.BOKI:
        for a in _bryly_swiata(wym.panele[nr]):
            for koniec, lista in konce.items():
                for b in (b for b in lista if all(a[0][i] < b[1][i] and b[0][i] < a[1][i] for i in range(3))):
                    najwiecej = max(najwiecej, b[1][1] - a[0][1] if koniec == "przod" else a[1][1] - b[0][1])
    return najwiecej


def _bryly_swiata(panel):
    naroza = [[panel.uklad.punkt(n) for n in b.naroza()] for u in panel.elementy.values() for b in u.wewnetrzne() if b.rola != "przewody"]
    return [([min(q[i] for q in n) for i in range(3)], [max(q[i] for q in n) for i in range(3)]) for n in naroza]


def _z_boku_panelu(p, wym, nr):
    """Szyny i skrzydła szuflad dochodzą do samych paneli, a na przednim stoją jeszcze rączki. Głośnik na boku odsuwa skrzydła od ścianki."""
    pas = wym.przy_boku + max(wym.lewo, wym.prawo)
    return max(pas, radio_uchwyty.szer_raczki(p) + 2.0) if nr == "przod" and p["radio_raczki"] != "brak" else pas


def _naturalny(projekt, nr):
    surowy = pietra.podprojekt(projekt, nr)
    return ustal_wnetrze(surowy)[0] if surowy["elementy"] else None


def _naturalna_szuflada(projekt, nr):
    """(szerokość z bokami, głębokość z bokami, wysokość wnętrza) szuflady dopasowanej do zawartości."""
    surowy = pietra.podprojekt(projekt, nr)
    s = surowy["parametry"]["sciana"]
    w = ustal_wnetrze(surowy)[0] if surowy["elementy"] else None
    dx, dy = (w.x1 - w.x0, w.y1 - w.y0) if w else PUSTA
    return dx + 2 * s, dy + 2 * s, w.h if w else 12.0


@dataclass
class _Miejsce:
    """Zakres wysokości szuflady, zanim powstanie jej plan."""

    nr: int
    z: float
    wys: float


def _pietra_w_pionie(projekt, wym, szuflady):
    z = wym.spod + (wym.polka if wym.spod else 0.0)
    for nr, (_, _, h) in szuflady.items():
        wys = pietra.ustawienie(projekt, nr, "pietro_dno_gr") + max(h, pietra.ustawienie(projekt, nr, "pietro_wys")) + wym.p["szafka_luz_pion"]
        wym.pietra.append(_Miejsce(nr, z, wys))
        z += wys + wym.polka
    return z - wym.polka


def _panel(projekt, wym, nr, h, **wymiary):
    """Pudełko o narzuconym obrysie; `h` to głębokość wnętrza od lica ścianki."""
    q = pietra.parametry(projekt, nr)
    surowy = pietra.podprojekt(projekt, nr, **wymiary, min_dz=q["dno"] + h + q["pokrywa"] if h else 0.0)
    return _ustaw(wym, nr, _na_glebokosc(surowy, h))


def _na_glebokosc(surowy, h):
    """Plan pudełka o głębokości co najmniej `h`; elementy wiszą na pokrywie, więc jadą razem z nią."""
    plan = zbuduj_pudelko(surowy)
    plan.uwagi = [u for u in plan.uwagi if u[0] != "informacja" or u[1]]
    return plan


def _ustaw(wym, nr, plan):
    w = plan.wnetrze
    if nr == "tyl" and wym.plecy:
        return Panel(nr, plan, radio_plecy.uklad_panelu(wym, w))
    poczatek = {"przod": (0.0, 0.0, 0.0), "tyl": (wym.w, wym.dl, 0.0), "gora": (0.0, 0.0, wym.h), "dol": (0.0, wym.dl, 0.0), "lewo": (0.0, wym.dl, 0.0), "prawo": (wym.w, 0.0, 0.0)}[nr]
    return Panel(nr, plan, Uklad(OBROTY[nr], poczatek).zloz(Uklad(przesuniecie=(-w.x0, -w.y0, -w.h))))


def _dopasuj_konce(projekt, wym):
    """Dwa pudełka mają razem wypełnić całą długość profilu: tylne zostaje najpłytsze, a przednie sięga do niego."""
    s = wym.scianka
    if wym.plecy:
        radio_plecy.ustaw(wym.plecy, wym)
        x0, x1 = wym.plecy.skrzynka
        wym.panele["tyl"] = _panel(projekt, wym, "tyl", radio_plecy.glebokosc_skrzynki(wym.plecy, wym.p), min_dx=x1 - x0, min_dy=wym.h + 2 * s)
        wym.panele["przod"] = _panel(projekt, wym, "przod", wym.dl, min_dx=wym.w + 2 * s, min_dy=wym.h + 2 * s)
        return
    tyl = wym.panele["tyl"]
    wym.panele["tyl"] = _ustaw(wym, "tyl", tyl.plan)
    wym.panele["przod"] = _panel(projekt, wym, "przod", wym.dl - tyl.plan.wnetrze.h, min_dx=wym.w + 2 * s, min_dy=wym.h + 2 * s)


def _za_panelem(wym, nr, q):
    """Ile miejsca przed szufladą zajmują elementy panelu na jej wysokości."""
    if nr == "tyl" and wym.plecy:
        return radio_plecy.ZAPAS_ZA_SCIANA
    panel, najdalej = wym.panele[nr], 0.0
    for u in panel.elementy.values():
        for b in u.wewnetrzne():
            n = [panel.uklad.punkt(a) for a in b.naroza()]
            if min(a[2] for a in n) < q.z + q.wys and max(a[2] for a in n) > q.z:
                glebokosc = [a[1] for a in n] if nr == "przod" else [wym.dl - a[1] for a in n]
                najdalej = max(najdalej, max(glebokosc))
    return najdalej + wym.p["radio_zapas"] if najdalej > 0.5 else 0.0


def _szuflada(projekt, wym, miejsce, od_przodu, od_tylu):
    """Płyta szuflady stoi między elementami obu paneli, a jej skrzydła biegną od panelu do panelu."""
    q0 = pietra.parametry(projekt, miejsce.nr)
    s, dno = q0["sciana"], q0["dno"]
    dl = wym.dl - 2 * LUZ_KONCOW - od_przodu - od_tylu
    plan = zbuduj_pudelko(pietra.podprojekt(projekt, miejsce.nr, min_dx=wym.szer, min_dy=dl, min_dz=dno + miejsce.wys - dno - wym.p["szafka_luz_pion"]))
    plan.uwagi = [u for u in plan.uwagi if u[0] != "informacja" or u[1]]
    w = plan.wnetrze
    q = szuflada.Pietro(projekt, miejsce.nr, plan, Uklad(przesuniecie=(w.x0 - s, w.y0, -dno)), w.x1 - w.x0 + 2 * s, w.y1 - w.y0 + s)
    q.z, q.wys = miejsce.z, dno + w.h + wym.p["szafka_luz_pion"]
    y = LUZ_KONCOW + od_przodu + s
    q.przesuniecie = tuple(a - b for a, b in zip((wym.x_szuflad, y, q.z), q.uklad.przesuniecie))
    if q.szer > wym.szer + 0.05 or q.gl + s > dl + 0.05:
        q.uwaga("blad", T("płytki nie mieszczą się na tej szufladzie; złącza na przeciwległych bokach wyznaczają ją za dużą"))
    szuflada.wykoncz_radiowa(q, wym, LUZ_KONCOW - y, wym.dl - LUZ_KONCOW - y)
    return q


# ------------------------------------------------------------------ złożenie

def w_ukladzie(u, v):
    """Kopia elementu przeniesiona ze współrzędnych ścianki do radiostacji."""
    nowy = object.__new__(Umieszczony)
    nowy.e, nowy.id, nowy.postac, nowy.uklad = u.e, u.id, u.postac, v.zloz(u.uklad)
    nowy.bryly = [_bryla(b, v) for b in u.bryly]
    nowy.strefy = [_bryla(b, v) for b in u.strefy]
    nowy.zlacza = [dataclasses.replace(z, punkt=v.punkt(z.punkt), os=v.wektor(z.os), szerokosc=v.wektor(z.szerokosc), wysokosc=v.wektor(z.wysokosc), sciana=sciana_dla_osi(v.wektor(z.os))) for z in u.zlacza]
    nowy.przylacza = {k: (n, v.punkt(p)) for k, (n, p) in u.przylacza.items()}
    return nowy


def _bryla(b, v):
    return dataclasses.replace(b, uklad=v.zloz(b.uklad), granice=None)


def czesc_panelu(nr, czesc):
    """Nazwa części pudełka w całej radiostacji; None oznacza, że w niej nie powstaje."""
    if nr in pietra.BOKI:
        return "korpus" if czesc == "pokrywa" else None if czesc == "korpus" else czesc
    return f"pokrywa_{nr}" if czesc == "pokrywa" else czesc


def _wstaw_panel(plan, panel):
    v = panel.uklad
    plan.umieszczone.update({i: w_ukladzie(u, v) for i, u in panel.elementy.items()})
    plan.mocowania.update(panel.plan.mocowania)
    for k in panel.plan.ksztalty:
        czesc = radio_plecy.SKRZYNKA if plan.szafka.plecy and panel.nazwa == "tyl" and k.czesc == "korpus" else czesc_panelu(panel.nazwa, k.czesc)
        if czesc and not radio_dodatki.pominac(plan, panel, k):
            plan.ksztalty.append(dataclasses.replace(k, czesc=czesc, uklad=v.zloz(k.uklad)))
    sruby = [panel.plan.polaczenie_pokrywy.wkret] * len(panel.plan.sruby) if panel.plan.polaczenie_pokrywy else []
    plan.szafka.sruby += sruby
    plan.wkrety_szuflady += sruby + panel.plan.wkrety_ramek


def _wstaw_akumulator(plan, wym):
    """Element stoi dokładnie tam, gdzie komora; w projekcie ma tylko stronę, a nie współrzędne."""
    from . import akumulator
    from .umieszczenie import umiesc
    radio_plecy.dodaj_do_planu(plan, wym)
    u = umiesc(plan.projekt, wym.plecy.element)
    nowy = w_ukladzie(u, wym.plecy.komora.uklad.zloz(akumulator.odwrotnosc(akumulator.uklad_szyny(u))))
    plan.umieszczone[u.id] = nowy
    plan.mocowania[u.id] = Mocowanie()


def panel_z_akumulatorem(plan):
    """Plan panelu tylnego razem z akumulatorem obok niego, do podglądu i edycji na planszy."""
    from .akumulator import odwrotnosc
    panel, ident = plan.szafka.panele["tyl"], plan.komora.element
    u = w_ukladzie(plan.umieszczone[ident], odwrotnosc(panel.uklad))
    return dataclasses.replace(panel.plan, umieszczone={**panel.plan.umieszczone, ident: u}, mocowania={**panel.plan.mocowania, ident: Mocowanie()})


def _wstaw_szuflade(plan, q):
    from .umieszczenie import kopia_przesunieta
    v = q.przesuniecie
    plan.umieszczone.update({i: kopia_przesunieta(u, *v) for i, u in q.plan.umieszczone.items()})
    plan.mocowania.update(q.plan.mocowania)
    plan.wkrety_szuflady += q.plan.wkrety_ramek
    plan.ksztalty += [dataclasses.replace(k, uklad=k.uklad.przesuniety(v), czesc=f"szuflada_{q.nr}" if k.czesc == "korpus" else k.czesc) for k in q.plan.ksztalty]


def _skorupa(plan, wym):
    """Sam zarys do rysunku i zderzeń; bryłę profilu tworzą korpusy obu pudełek."""
    s, (x0, x1) = wym.scianka, wym.obrys_x
    przod = SWIAT.zloz(szuflada.NA_CZOLE)
    plan.ksztalty.insert(0, pudlo("korpus", DODAJ, x0, -s, x1, wym.h + s, -wym.dl, 0.0, przod, SKORUPA, SKORUPA, r=pietra.naroze(wym.p)))
    plan.ksztalty.insert(1, pudlo("korpus", "podciecie", 0.0, 0.0, wym.w, wym.h, -wym.dl - 1.0, 1.0, przod, SKORUPA, SKORUPA))
    for nr, od, do in (("przod", 0.0, wym.czola), ("tyl", -wym.yz, -wym.yz + wym.gr_tylu)):
        if nr == "tyl" and wym.plecy:
            x0, x1 = wym.plecy.skrzynka
        plan.ksztalty.insert(2, pudlo(f"pokrywa_{nr}", DODAJ, x0, -s, x1, wym.h + s, od, do, przod, PLYTA_PANELU, r=pietra.naroze(wym.p)))


def _szyny(plan, wym):
    """Rowki wzdłuż całego profilu. W druku profil stoi na tylnym końcu, więc szyny nie potrzebują podpór."""
    t, przeszkody = 0.3, _na_drodze_szyn(wym)
    for q in wym.pietra:
        dol, gora = q.z, q.z + q.dno + wym.p["szafka_luz_pion"]
        for x0, x1 in ((-t, wym.x_szuflad - wym.luz), (wym.x_szuflad + wym.szer + wym.luz, wym.w + t)):
            for z in (dol - wym.polka, gora) if dol > 0.1 else (gora,):
                plan.ksztalty += [pudlo("korpus", DODAJ, x0, y0, x1, y1, z, z + wym.polka, SWIAT, SZYNA) for y0, y1 in _odcinki_szyny(wym, przeszkody, x0, x1, z)]


def _na_drodze_szyn(wym):
    """Gdy na boku siedzi głośnik, szyna sięga od ścianki aż do szuflady i trafia na niego, na jego pierścień i na elementy paneli."""
    if not (wym.lewo or wym.prawo):
        return []
    dodatki = [dataclasses.replace(k, uklad=panel.uklad.zloz(k.uklad)).bryla() for panel in (wym.panele["lewo"], wym.panele["prawo"])
               for k in panel.plan.ksztalty if k.dzialanie == DODAJ and k.czesc not in ("korpus", "pokrywa")]
    return [b for panel in wym.panele.values() for b in _bryly_swiata(panel)] + [(b.dol, b.gora) for b in dodatki]


def _odcinki_szyny(wym, przeszkody, x0, x1, z):
    """[(od, do)] wzdłuż profilu, z przerwami na to, co stoi szynie na drodze."""
    odcinki = [(0.0, wym.dl)]
    for od, do in przeszkody:
        if od[0] < x1 and do[0] > x0 and od[2] < z + wym.polka and do[2] > z:
            odcinki = [q for a, b in odcinki for q in ((a, min(b, od[1] - LUZ_SZYNY)), (max(a, do[1] + LUZ_SZYNY), b)) if q[1] - q[0] > NAJKROTSZA_SZYNA]
    return odcinki


def _zlacza_szuflad(plan, wym):
    """Otwarte złącze płytki, które patrzy w panel, dostaje w nim otwór na wtyczkę."""
    for q in wym.pietra:
        for z in q.plan.zlacza():
            if not z.otwarte or z.sciana not in BOCZNE:
                continue
            nr = {"y-": "przod", "y+": "tyl"}.get(z.sciana)
            od = wyprowadzenia.licowania(z, q.plan.wnetrze.granice, q.scianka)[1]
            panel = plan.szafka.panele.get(nr) if nr in wym.konce else None
            daleko = (q.przesuniecie[1] + q.uklad.przesuniecie[1] - q.scianka) if nr == "przod" else wym.dl - (q.przesuniecie[1] + q.uklad.przesuniecie[1] + q.gl)
            if panel is None or daleko > 3.0:
                plan.uwagi.append(("informacja", z.element, T("{0}: kończy się w środku radiostacji; na panel wyprowadź je gniazdem z biblioteki").format(z.nazwa)))
                continue
            k = wyprowadzenia.otwor_na_wtyczke(z, od - 0.5, od + 40.0)
            plan.ksztalty.append(dataclasses.replace(k, uklad=k.uklad.przesuniety(q.przesuniecie), czesc=f"pokrywa_{nr}"))


# ------------------------------------------------------------------ przewody

def _przewody(plan):
    """Trasy we współrzędnych radiostacji; między ścianką a szufladą przewód idzie za panelem."""
    projekt, wynik = plan.projekt, []
    gdzie = {e["id"]: pietra.pietro(projekt, e) for e in projekt["elementy"]}
    for k in projekt["przewody"]:
        a, b = gdzie.get(k["od"][0]), gdzie.get(k["do"][0])
        if a is None or b is None:
            continue
        punkty = [list(_do_radia(plan, a, o)) for o in k["punkty"]] if a == b else []
        wynik.append({**k, "punkty": punkty})
    return wynik


def _do_radia(plan, nr, punkt):
    if nr in pietra.PANELE:
        return plan.szafka.panele[nr].uklad.punkt(punkt)
    q = next(q for q in plan.szafka.pietra if q.nr == nr)
    return tuple(a + b for a, b in zip(punkt, q.przesuniecie))


# ------------------------------------------------------------------ uwagi

def _uwagi(plan, wym):
    for nr in wym.konce:
        for u in wym.panele[nr].elementy.values():
            if any(_w_szynach(wym, plan.umieszczone[u.id], q) for q in wym.pietra):
                plan.uwagi.append(("blad", u.id, T("{0}: zachodzi na szyny szuflad; odsuń go od boku panelu albo poszerz radiostację").format(u.e["nazwa"])))
    for a, b in _kolizje(plan):
        plan.uwagi.append(("blad", a.wlasciciel, T("{0} zachodzi na: {1}; przesuń jeden z nich albo powiększ radiostację").format(a.nazwa, b.nazwa)))


def _w_szynach(wym, u, q):
    """Czy element panelu wchodzi w skrzydło szuflady albo w szynę przy nim."""
    dol, gora = q.z - wym.polka, q.z + q.dno + wym.p["szafka_luz_pion"] + wym.polka
    for b in u.wewnetrzne():
        n = b.naroza()
        od, do = min(a[0] for a in n) + 0.05, max(a[0] for a in n) - 0.05
        bok = od < wym.lewo + wym.przy_boku and do > wym.lewo or do > wym.w - wym.prawo - wym.przy_boku and od < wym.w - wym.prawo
        if bok and min(a[2] for a in n) < gora and max(a[2] for a in n) > dol:
            return True
    return False


def _kolizje(plan):
    """Pary brył z różnych ścianek i szuflad, które na siebie zachodzą; wewnątrz jednej ścianki sprawdza to jej własny plan."""
    from .przestrzen import zderzenie
    grupy = {}
    for e in plan.projekt["elementy"]:
        grupy.setdefault(pietra.pietro(plan.projekt, e), []).append(plan.umieszczone[e["id"]])
    nazwy, wynik = list(grupy), []
    for i, a in enumerate(nazwy):
        for b in nazwy[i + 1:]:
            for u in grupy[a]:
                for v in grupy[b]:
                    para = next(((x, y) for x in u.sztywne() for y in v.sztywne() if x.rola != "przelotowe" and y.rola != "przelotowe" and zderzenie(x, y)), None)
                    if para:
                        wynik.append((dataclasses.replace(para[0], nazwa=u.e["nazwa"], wlasciciel=u.id), dataclasses.replace(para[1], nazwa=v.e["nazwa"])))
    return wynik

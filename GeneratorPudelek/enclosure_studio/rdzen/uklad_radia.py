"""Rozkładanie elementów po panelach radiostacji: ekran z lewej, duża gałka z prawej, złącza z tyłu, płytki na szufladach.

Zero planszy leży na środku panelu, a x i y biegną tak, jak widać panel
z zewnątrz. Program tylko proponuje układ; każdy element można potem przesunąć.
"""

import math

from . import akumulator, galka, pietra, projekt as pr, radio, uklad_pieter, uklad_rury, walidacja
from .konstrukcja import zbuduj
from .uklad_rury import na_szufladzie, ustaw_w_scianie
from .umieszczenie import umiesc
from .wnetrze import obrys_elementu
from enclosure_studio.jezyk import T

ODSTEP, MIEDZY_BLOKAMI, MIEDZY_ZLACZAMI = 3.0, 6.0, 10.0
DUZA_GALKA = 30.0
NA_SZUFLADE = 30.0            # tyle wysokości profilu zajmuje przeciętna szuflada z płytką
WKRETY = ("wkret_2x10", "wkret_2x6")     # od najmocniejszego; krótszy bierzemy, gdy dłuższy przebiłby panel
MOCOWANIA_PANELU = ("slupki", "dociski", "brak")
STROJENIE = ("enkoder_optyczny_38",)
SZER_TYLU = 110.0
SZER_SKRZYNKI = 75.0         # obok akumulatora zostaje zwykle tyle na złącza
PANEL_BEZ_USZCZELKI = 5.4
WENTYLATOR, GLOSNIK = "wentylator", "glosnik_okragly"
LUZNO_W_RZEDZIE, NAJLUZNIEJ_PIONOWO, NAJLUZNIEJ_POZIOMO = 12.0, 16.0, 45.0
PRZY_BRZEGU = 5.0           # luz między elementami a brzegiem panelu, po obu stronach razem
MIEDZY_WIEZAMI = 18.0       # mieści się tam palec, a w szerokiej obudowie grzbiet skręcający dwie połówki szuflady
DOCISK = 3.6                 # o tyle słupki docisków wystają poza płytkę
SZEROKIE = ("antena", "dlawik")
WIEZA = 1.5      # wyższy niż tyle razy swoja szerokość panel lepiej ułożyć w jednej kolumnie
UDZIALY_SZEROKOSCI = 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3      # próby zwężenia paneli, na których elementy stają w kilku rzędach


# ------------------------------------------------------------------ gdzie co stoi

def gdzie(definicja):
    """Ścianka, na której element ma sens, albo 1, gdy jego miejsce jest na szufladzie."""
    if definicja["id"] in akumulator.TYPY:
        return pietra.PLECY
    if definicja.get("panel_radia"):
        return definicja["panel_radia"]
    if any(z["rodzaj"] == "okno" for z in definicja.get("zlacza", [])):
        return "przod"
    if na_szufladzie(definicja):
        # Moduł z osią, czujnik ruchu i tym podobne muszą patrzeć na zewnątrz, choć są zwykłymi płytkami.
        return "przod" if definicja["mocowanie"].get("montaz") == "pokrywa" else 1
    return "przod" if definicja["kategoria"] == "Elementy sterujące" else "tyl"


def przenies(projekt, e, nr):
    """Stawia element na wskazanej ściance albo szufladzie razem z tym, co się przez to zmienia."""
    if e["typ"] in akumulator.TYPY:
        akumulator.na_plecy(projekt, e)      # akumulator ma w radiostacji tylko jedno miejsce
        return
    e["pietro"] = nr
    if nr in pietra.PANELE:
        _na_panel(projekt, e)
        return
    d = projekt["definicje"][e["typ"]]
    if e["montaz"] == "pokrywa":
        e.update(montaz="dno", postawa="lezy", kat=0, z=d["mocowanie"]["odstep"])
        rodzaj = d["mocowanie"]["rodzaj"]
        e["mocowanie"]["rodzaj"] = "slupki" if d.get("otwory") and rodzaj in ("wsporniki", "ramka") else rodzaj
    if d.get("zlacza") and not na_szufladzie(d):
        ustaw_w_scianie(e, d, "y-")


def _na_panel(projekt, e):
    d = projekt["definicje"][e["typ"]]
    if d.get("zlacza") and not na_szufladzie(d):
        ustaw_w_scianie(e, d, "pokrywa")
        zaproponuj_galke(projekt, e)
        return
    ekran = d["mocowanie"].get("montaz") == "pokrywa"
    e.update(montaz="pokrywa", postawa="lezy", z=d["mocowanie"]["odstep"] if ekran else 1.0)
    if {**d["mocowanie"], **e["mocowanie"]}["rodzaj"] in ("wsporniki", "ramka", "brak", "polka", "szyny", "zatrzaski", "pionowe"):
        e["mocowanie"]["rodzaj"] = "slupki" if d.get("otwory") else "dociski"
        rodzaje = MOCOWANIA_PANELU[0 if d.get("otwory") else 1:]
    else:
        rodzaje = ()
    if not e["blokady"].get("kat") and _okno_pionowe(projekt, e):
        e["kat"] = (e["kat"] + 90) % 360
    if not dobierz_wkret(projekt, e):
        _inne_mocowanie(projekt, e, rodzaje)


def _inne_mocowanie(projekt, e, rodzaje):
    """Przy małych wyświetlaczach szkło nie zostawia miejsca na słupki; wtedy płytkę łapią dociski, a w ostateczności klej."""
    for rodzaj in rodzaje:
        e["mocowanie"]["rodzaj"] = rodzaj
        if dobierz_wkret(projekt, e):
            return


def _okno_pionowe(projekt, e):
    """Ekran radiostacji leży szerzej niż wyżej."""
    z = next((z for z in umiesc(projekt, e).zlacza if z.rodzaj == "okno"), None)
    if z is None or "szer" not in z.gniazdo:
        return False
    szeroko = abs(z.szerokosc[0]) > 0.5
    return (z.gniazdo["szer"] < z.gniazdo["wys"]) == szeroko and z.gniazdo["szer"] != z.gniazdo["wys"]


def dobierz_wkret(projekt, e):
    """Najdłuższy wkręt, który nie przebije panelu na wylot; fałsz, gdy z tym mocowaniem nie pasuje żaden."""
    if e["mocowanie"].get("rodzaj") not in ("slupki", "dociski"):
        return True
    nr = pietra.pietro(projekt, e)
    for wkret in (w for w in WKRETY if w in projekt["wkrety"]):
        e["mocowanie"]["wkret"] = wkret
        panel = pietra.podprojekt(projekt, nr)
        plan = zbuduj({**panel, "elementy": [q for q in panel["elementy"] if q["id"] == e["id"]]})
        if e["id"] in plan.mocowania and not any(u.element == e["id"] for u in walidacja.sprawdz(plan).bledy):
            return True
    return False


def zaproponuj_galke(projekt, e, nazwa=None):
    """Element z osią dostaje gałkę z generatora; własnego wyboru użytkownika nie ruszamy."""
    d = projekt["definicje"][e["typ"]]
    if "galka_sr" not in d["wymiary"]:
        return
    z = d["zlacza"][0]["id"]
    if nazwa is None and "galka" in e["zlacza"].get(z, {}):
        return
    if nazwa is None:
        nazwa = "strojenie" if e["typ"] in STROJENIE else "strzalka" if e["typ"].startswith("przelacznik") else "radiowa"
    zaloz_galke(e, z, *galka.gotowa(nazwa))


def zaloz_galke(e, z, sr, wys, ust):
    """Wygląd gałki jest ustawieniem złącza, a jej wielkość wymiarem elementu, bo od niej zależy miejsce na panelu."""
    e["zlacza"].setdefault(z, {})["galka"] = ust
    e["wymiary"].update(galka_sr={"wartosc": sr, "zrodlo": "potwierdzone"}, galka_wys={"wartosc": wys, "zrodlo": "potwierdzone"})


def zmien_galke(projekt, e, **zmiany):
    """Zmienia wygląd gałki, a zostawia jej wielkość; prosta gałka staje się przy tym gałką z generatora."""
    z = projekt["definicje"][e["typ"]]["zlacza"][0]["id"]
    ustawienia = e["zlacza"].setdefault(z, {})
    ustawienia["galka"] = {**galka.pelne(ustawienia.get("galka") or {"krawedz": 0.8}), **zmiany}


# ------------------------------------------------------------------ rozkład na ściankach

def _prostokat(projekt, e):
    """Miejsce elementu na panelu razem z ramką szybki, gałką i mocowaniem."""
    nr = pietra.pietro(projekt, e)
    u = umiesc(projekt, e)
    x0, y0, x1, y1 = obrys_elementu(pietra.podprojekt(projekt, nr), u, przy_brzegu=False)
    if e["mocowanie"].get("rodzaj") == "dociski":
        x0, y0, x1, y1 = x0 - DOCISK, y0 - DOCISK, x1 + DOCISK, y1 + DOCISK
    if any(z.rodzaj in SZEROKIE for z in u.zlacza):
        # Podstawa anteny i nakrętka dławika są przed panelem szersze niż ich gniazda za nim.
        x0, x1, y0, y1 = (f(v, *(q[i] for b in u.bryly if b.rola != "przewody" for q in (b.dol, b.gora))) for f, v, i in ((min, x0, 0), (max, x1, 0), (min, y0, 1), (max, y1, 1)))
    return x0, y0, x1, y1


def _wymiar(projekt, e):
    x0, y0, x1, y1 = _prostokat(projekt, e)
    return x1 - x0, y1 - y0


class _Blok:
    """Prostokąt z rozłożonymi elementami; położenia liczy się od jego środka."""

    def __init__(self, miejsca=(), szer=0.0, wys=0.0):
        self.miejsca, self.szer, self.wys = list(miejsca), szer, wys

    @classmethod
    def element(cls, projekt, e):
        return cls([(e, 0.0, 0.0)], *_wymiar(projekt, e))

    @classmethod
    def obok(cls, bloki, odstep=ODSTEP):
        bloki = [b for b in bloki if b.miejsca]
        szer, x, miejsca = sum(b.szer for b in bloki) + odstep * max(len(bloki) - 1, 0), 0.0, []
        for b in bloki:
            miejsca += [(e, dx - szer / 2 + x + b.szer / 2, dy) for e, dx, dy in b.miejsca]
            x += b.szer + odstep
        return cls(miejsca, szer, max((b.wys for b in bloki), default=0.0))

    @classmethod
    def pod_soba(cls, bloki, odstep=ODSTEP):
        bloki = [b for b in bloki if b.miejsca]
        wys, y, miejsca = sum(b.wys for b in bloki) + odstep * max(len(bloki) - 1, 0), 0.0, []
        for b in bloki:
            miejsca += [(e, dx, dy + wys / 2 - y - b.wys / 2) for e, dx, dy in b.miejsca]
            y += b.wys + odstep
        return cls(miejsca, max((b.szer for b in bloki), default=0.0), wys)

    @classmethod
    def rzedy(cls, projekt, elementy, szer, odstep=ODSTEP, luzno=0.0, do=0.0):
        """Elementy w rzędach nie szerszych niż `szer`; ostatni rząd nie zostaje z jednym elementem, gdy da się podzielić równiej.

        `luzno` to największy odstęp, do jakiego rząd wolno rozsunąć, a `do` szerokość, której nie może przy tym przekroczyć (0 = `szer`).
        """
        bloki = [cls.element(projekt, e) for e in elementy]
        if not bloki:
            return cls()
        dlugosc = lambda rzad: sum(b.szer + odstep for b in rzad) - odstep
        w_rzedzie = math.ceil(len(bloki) / max(math.ceil(dlugosc(bloki) / max(szer, max(b.szer for b in bloki)) - 1e-6), 1))
        podziel = lambda ile: [bloki[k:k + ile] for k in range(0, len(bloki), ile)]
        # Elementy mają różne szerokości, więc podział po równo potrafi zostawić jeden rząd za długi.
        while w_rzedzie > 1 and max(map(dlugosc, podziel(w_rzedzie))) > szer + 1e-6:
            w_rzedzie -= 1
        rzedy = podziel(w_rzedzie)
        najszerszy = max(sum(b.szer for b in rzad) for rzad in rzedy)
        odstep_w_rzedzie = max(odstep, min(luzno, ((do or szer) - najszerszy) / max(w_rzedzie - 1, 1)))
        return cls.pod_soba([cls.obok(rzad, odstep_w_rzedzie) for rzad in rzedy], odstep)

    def ustaw(self, projekt):
        for e, x, y in self.miejsca:
            x0, y0, x1, y1 = _prostokat(projekt, e)
            e["x"], e["y"] = round(e["x"] + x - (x0 + x1) / 2, 1), round(e["y"] + y - (y0 + y1) / 2, 1)


def _srednica_galki(projekt, e):
    return umiesc(projekt, e).postac.liczba("galka_sr") if "galka_sr" in projekt["definicje"][e["typ"]]["wymiary"] else 0.0


class _Przod:
    """Elementy przedniego panelu podzielone na grupy, które mają stać razem."""

    def __init__(self, projekt, elementy, miejsce):
        self.projekt, self.miejsce, definicje = projekt, miejsce, projekt["definicje"]
        self.wybrana = radio.wybrana_szerokosc_panelu(projekt, "przod")
        self.ekrany = [e for e in elementy if any(z["rodzaj"] == "okno" for z in definicje[e["typ"]].get("zlacza", []))]
        galki = [e for e in elementy if e not in self.ekrany and (_srednica_galki(projekt, e) or e["typ"].startswith("pokretlo") or "enkoder" in e["typ"])]
        self.duze = [e for e in galki if max(_wymiar(projekt, e)) >= DUZA_GALKA]
        self.male, reszta = [e for e in galki if e not in self.duze], [e for e in elementy if e not in self.ekrany + galki]
        self.gniazda = [e for e in reszta if definicje[e["typ"]]["kategoria"] == "Złącza panelowe"]
        self.glosniki = [e for e in reszta if any(z["rodzaj"] == "glosnik" for z in definicje[e["typ"]].get("zlacza", []))]
        self.przyciski = [e for e in reszta if e not in self.gniazda + self.glosniki]

    def blok(self, grupa):
        return _Blok.obok([_Blok.element(self.projekt, e) for e in grupa])

    def rzedy(self, grupa, szer, sasiad=0.0):
        """Rząd rozsuwa się najwyżej do szerokości tego, co stoi nad nim, żeby kolumna nie urosła poza panel."""
        ciasny = _Blok.rzedy(self.projekt, grupa, szer)
        return _Blok.rzedy(self.projekt, grupa, szer, luzno=LUZNO_W_RZEDZIE, do=max(ciasny.szer, sasiad)) if self.miejsce else ciasny

    def pod_soba(self, bloki, najwiecej=NAJLUZNIEJ_PIONOWO):
        return _Blok.pod_soba(bloki, _rowny_odstep([q.wys for q in bloki], self.miejsce[1], ODSTEP, najwiecej) if self.miejsce else ODSTEP)

    def obok(self, bloki):
        return _Blok.obok(bloki, _rowny_odstep([q.szer for q in bloki], self.miejsce[0], MIEDZY_BLOKAMI, NAJLUZNIEJ_POZIOMO) if self.miejsce else MIEDZY_BLOKAMI)

    def obok_siebie(self):
        """Głośnik i ekran z lewej, duża gałka z prawej, a pod nimi drobniejsze elementy."""
        ekrany, duze = self.blok(self.ekrany), self.blok(self.duze)
        male = self.rzedy(self.male, max(duze.szer * 1.3, 75.0), duze.szer)
        # Bez ekranu nic nie wyznacza szerokości lewej strony, więc bierze ona całe wolne miejsce, zamiast rosnąć w górę.
        pod_ekranem = max(ekrany.szer, 70.0) if self.ekrany else max(self.wybrana - PRZY_BRZEGU - MIEDZY_BLOKAMI - max(duze.szer, male.szer) - self._szer_glosnikow(), SZER_TYLU - self._szer_glosnikow(), 40.0)
        return self.obok([self.pod_soba([_Blok.element(self.projekt, e) for e in self.glosniki]), self.pod_soba([ekrany, self.rzedy(self.przyciski, pod_ekranem, ekrany.szer), self.rzedy(self.gniazda, pod_ekranem, ekrany.szer)]),
                          self.pod_soba([duze, male])])

    def _szer_glosnikow(self):
        return max((_wymiar(self.projekt, e)[0] + MIEDZY_BLOKAMI for e in self.glosniki), default=0.0)

    def jedno_nad_drugim(self, szer):
        """Duży ekran na wąskim panelu: przyciski w kolumnie obok niego, a głośnik i gałki dopiero pod spodem."""
        ekrany, duze = self.blok(self.ekrany), self.blok(self.duze)
        kolumna, obok_galki = szer - ekrany.szer - MIEDZY_BLOKAMI, szer - duze.szer - MIEDZY_BLOKAMI - self._szer_glosnikow()
        z_boku = self.przyciski and kolumna >= max(_wymiar(self.projekt, e)[0] for e in self.przyciski)
        gora = [ekrany] + ([self.rzedy(self.przyciski, kolumna)] if z_boku else [])
        dol = [self.pod_soba([_Blok.element(self.projekt, e) for e in self.glosniki]), self.pod_soba([self.rzedy([] if z_boku else self.przyciski, obok_galki), self.rzedy(self.male, obok_galki), self.rzedy(self.gniazda, obok_galki)]), duze]
        return self.pod_soba([self.obok(gora), self.obok(dol)])

    def w_kolumnie(self, szer):
        """Bardzo wąski panel: wszystko pod sobą, a drobne elementy w rzędach na całą szerokość, żeby nie wyszła wieża."""
        glosniki, ekrany = [_Blok.element(self.projekt, e) for e in self.glosniki], self.blok(self.ekrany)
        szer = max(ekrany.szer, szer - PRZY_BRZEGU)
        return self.pod_soba([*glosniki, ekrany, self.rzedy(self.przyciski, szer), self.blok(self.duze), self.rzedy(self.male, szer), self.rzedy(self.gniazda, szer)])


def _przod(projekt, elementy, miejsce=None):
    """`miejsce` to (szerokość, wysokość) panelu, na którym odstępy mają się wyrównać; bez niego blok jest najmniejszy, jaki się da."""
    ciasny, luzny = _Przod(projekt, elementy, None), _Przod(projekt, elementy, miejsce)
    wybrana = ciasny.wybrana
    if not (wybrana and ciasny.ekrany and ciasny.duze and wybrana < ciasny.obok_siebie().szer + PRZY_BRZEGU):
        return luzny.obok_siebie()
    pietrami, kolumna = ciasny.jedno_nad_drugim(wybrana), ciasny.w_kolumnie(wybrana)
    if pietrami.wys > WIEZA * pietrami.szer and kolumna.wys < pietrami.wys and kolumna.szer <= max(pietrami.szer, wybrana):
        return luzny.w_kolumnie(wybrana)
    return luzny.jedno_nad_drugim(wybrana) if pietrami.szer < ciasny.obok_siebie().szer else luzny.obok_siebie()


def zgrabna_szerokosc(projekt):
    """Szerokość radiostacji, przy której oba panele zajmują najmniej miejsca: ani długa listwa, ani wieża."""
    p = projekt["parametry"]
    przod, tyl = ([e for e in pietra.elementy(projekt, nr) if not e["blokady"].get("pozycja")] for nr in pietra.KONCE)
    brzegi = 1000.0 - radio.wybrana_szerokosc_panelu({**projekt, "parametry": {**p, "radio_szer": 1000.0}}, "przod") + PRZY_BRZEGU

    def bloki(szer):
        z_przodu = _przod({**projekt, "parametry": {**p, "radio_szer": szer + brzegi + 0.5 if szer else 0.0}}, przod) if przod else _Blok()
        return z_przodu, _Blok.rzedy(projekt, tyl, szer or 1e3, MIEDZY_ZLACZAMI)

    def ocena(szer):
        para = bloki(szer)
        szer, wys = max(szer, *(b.szer for b in para)), max(b.wys for b in para)
        return szer * wys * max(1.2 * wys / max(szer, 1.0), 1.0)

    najszerzej, najwezej = max(b.szer for b in bloki(0.0)), max((_wymiar(projekt, e)[0] for e in przod + tyl), default=0.0)
    proby = [najszerzej] + [s for s in (najszerzej * k for k in UDZIALY_SZEROKOSCI) if s > najwezej]
    return min(proby, key=ocena) + brzegi if najszerzej else 0.0


def _rowny_odstep(dlugosci, miejsce, najmniej, najwiecej):
    """Tyle samo wolnego przy brzegach i między blokami, w rozsądnych granicach."""
    pelne = [d for d in dlugosci if d > 0]
    return min(max((miejsce - sum(pelne)) / (len(pelne) + 1), najmniej), najwiecej)


def _rodzaj_zlacza(e):
    """Anteny z lewej, zasilanie z prawej: tak przewód zasilania nie leży na wejściu odbiornika."""
    nazwa = e["typ"]
    if any(k in nazwa for k in ("so239", "gniazdo_n", "sma", "anten")):
        return 0
    return 2 if any(k in nazwa for k in ("xt60", "powerpole", "gniazdo_dc", "bezpiecznik")) else 1


def rozloz_panel(projekt, nr, miejsce=None):
    """Układa od nowa wszystko, co na tym panelu nie jest zablokowane; bez `miejsca` najciaśniej, jak się da."""
    ruchome = [e for e in pietra.elementy(projekt, nr) if not e["blokady"].get("pozycja")]
    if not ruchome:
        return
    if nr == "przod":
        blok = _przod(projekt, ruchome, miejsce)
    else:
        # Panel i tak ma szerokość przodu, więc złącza mogą stanąć luźno, a palce zmieszczą się między wtykami.
        przod = SZER_SKRZYNKI if pietra.z_plecami(projekt) else max([SZER_TYLU, radio.wybrana_szerokosc_panelu(projekt, nr) - PRZY_BRZEGU] + [2 * max(-q[0], q[2]) for q in (_prostokat(projekt, e) for e in pietra.elementy(projekt, "przod"))])
        blok = _Blok.rzedy(projekt, sorted(ruchome, key=_rodzaj_zlacza), miejsce[0] - PRZY_BRZEGU if miejsce else przod, MIEDZY_ZLACZAMI, NAJLUZNIEJ_POZIOMO if miejsce else 0.0)
    blok.ustaw(projekt)


def rozloz(projekt):
    """Rozdziela elementy między ścianki i szuflady, a potem układa każdą z nich.

    Element, który już stoi na ściance, na niej zostaje: głośnik postawiony z przodu ma być z przodu, a miejsce ma mu zrobić obudowa.
    """
    plytki = []
    for e in projekt["elementy"]:
        if e["blokady"].get("pozycja") and "pietro" in e:
            continue
        nr = e["pietro"] if e.get("pietro") in pietra.PANELE else gdzie(projekt["definicje"][e["typ"]])
        if nr in (*pietra.PANELE, pietra.PLECY):
            przenies(projekt, e, nr)
        else:
            przenies(projekt, e, e["pietro"] if e.get("pietro") not in (*pietra.PANELE, None) else 1)
            plytki.append(e)
    uloz(projekt, plytki)


def wyrownaj_panele(projekt, panele=pietra.KONCE):
    """Panel bywa większy, niż potrzebują jego elementy, bo rządzą nim szuflady albo wybrana wielkość; wtedy odstępy rosną równo."""
    if not projekt["elementy"]:
        return
    miejsca = radio.miejsce_na_panelach(projekt)
    for nr in panele:
        rozloz_panel(projekt, nr, miejsca[nr])


def po_zmianie(przed, projekt):
    """Dopóki nikt niczego nie przesunął, każda zmiana elementów albo wielkości układa radiostację od nowa.

    Pierwsze ręczne przesunięcie wyłącza układanie, bo program nie może psuć czyjegoś ustawienia.
    """
    p, stare = projekt["parametry"], przed["parametry"]
    if not (pietra.radiowa(projekt) and pietra.radiowa(przed) and p["radio_samouklad"]):
        return
    dawne, nowe = ({e["id"]: e for e in q["elementy"]} for q in (przed, projekt))
    if stare["radio_samouklad"] and any(_przesunieto(dawne[i], nowe[i]) for i in dawne.keys() & nowe.keys()):
        p["radio_samouklad"] = False
    elif p != stare or projekt["profil"] != przed["profil"] or przed["elementy"] != projekt["elementy"]:
        uloz(projekt, plytki=dawne.keys() != nowe.keys() or not stare["radio_samouklad"])


def _przesunieto(stary, nowy):
    """Ruch na tej samej ściance albo między szufladami; przeniesienie na inną ściankę to dopiero wybór miejsca."""
    bylo, jest = stary.get("pietro", 1), nowy.get("pietro", 1)
    if bylo == jest:
        return (stary["x"], stary["y"]) != (nowy["x"], nowy["y"])
    return not {bylo, jest} & set(pietra.PANELE)


def uloz(projekt, plytki=True):
    """Układa panele, nie zmieniając ścianek, na których stoją elementy; na prośbę dzieli też płytki między szuflady."""
    for nr in pietra.PANELE:
        rozloz_panel(projekt, nr)
    if plytki:
        rozloz_szuflady(projekt, [e for e in projekt["elementy"] if pietra.pietro(projekt, e) not in (*pietra.PANELE, pietra.PLECY) and not e["blokady"].get("pozycja")])
    wyrownaj_panele(projekt)


def rozloz_szuflady(projekt, plytki):
    """Tyle szuflad, ile mieści się w wysokości wyznaczonej przez panele; płytki po równo od najszerszej."""
    wysokosc = max((max(_prostokat(projekt, e)[3] for e in swoje) * 2 for nr in pietra.KONCE for swoje in [pietra.elementy(projekt, nr)] if swoje), default=0.0)
    projekt["parametry"]["szafka_pietra"] = min(max(round(wysokosc / NA_SZUFLADE), 1), max(len(plytki), 1), pietra.NAJWIECEJ)
    zajete = {nr: 0.0 for nr in range(1, pietra.ile(projekt) + 1)}
    for e in sorted(plytki, key=lambda e: -max(_wymiar_plytki(projekt, e))):
        e["pietro"] = min(zajete, key=lambda nr: (zajete[nr], nr))
        zajete[e["pietro"]] += max(_wymiar_plytki(projekt, e)) + ODSTEP
    for nr in zajete:
        uklad_pieter.ustaw_rzad(projekt, nr, "bez_zmian")


def na_jednej_szufladzie(projekt, kolejno):
    """Płytki od lewej do prawej pod podanym kątem. Wieże płytek są wyższe niż szuflada, więc wszystkie stoją na jednej płycie."""
    projekt["parametry"]["szafka_pietra"] = 1
    wolne = [e for e in projekt["elementy"] if pietra.pietro(projekt, e) not in (*pietra.PANELE, pietra.PLECY)]
    x = 0.0
    for typ, kat in kolejno:
        e = next(e for e in wolne if e["typ"] == typ)
        wolne.remove(e)
        e.update(pietro=1, kat=kat, x=0.0, y=0.0)
        (x0, x1), (y0, _) = uklad_pieter.granice(projekt, e)
        e["x"], e["y"] = round(x - x0, 3), round(-y0, 3)
        x += x1 - x0 + MIEDZY_WIEZAMI


def _wymiar_plytki(projekt, e):
    od, do = umiesc(projekt, {**e, "montaz": "dno"}).postac.baza()
    return do[0] - od[0], do[1] - od[1]


# ------------------------------------------------------------------ pojedyncze elementy

def dostaw(projekt, e, nr, cel=(0.0, 0.0)):
    """Nowy element staje w wolnym miejscu panelu najbliżej punktu `cel` albo za ostatnim na szufladzie."""
    przenies(projekt, e, nr)
    if e["typ"] in akumulator.TYPY:
        return
    if nr not in pietra.PANELE:
        uklad_pieter.dostaw(projekt, e)
        return
    inne = [_prostokat(projekt, q) for q in pietra.elementy(projekt, nr) if q is not e]
    wolne = radio.miejsce_na_panelach({**projekt, "elementy": [q for q in projekt["elementy"] if q is not e]})[nr]
    e["x"] = e["y"] = 0.0
    x0, y0, x1, y1 = _prostokat(projekt, e)
    szer, wys = x1 - x0 + ODSTEP, y1 - y0 + ODSTEP
    dx, dy = max([wolne[0] / 2, szer / 2, abs(cel[0]) + szer / 2] + [abs(v) for q in inne for v in (q[0], q[2])]), max([wolne[1] / 2, wys / 2, abs(cel[1]) + wys / 2] + [abs(v) for q in inne for v in (q[1], q[3])])
    miejsce = pietra.wolne_miejsce((-dx, -dy, dx, dy), szer, wys, inne, cel, 2.0)
    x, y = miejsce or (max((q[2] for q in inne), default=0.0) + szer / 2, 0.0)
    e["x"], e["y"] = round(x - (x0 + x1) / 2, 1), round(y - (y0 + y1) / 2, 1)
    if miejsce is None and not projekt["parametry"]["radio_samouklad"]:
        wysrodkuj_panel(projekt, nr)      # gdy układa program, i tak zaraz rozstawi wszystko od nowa


def wysrodkuj_panel(projekt, nr):
    """Zero panelu leży na jego środku, więc element dostawiony z jednej strony poszerzyłby go też z drugiej, gdzie nic nie stoi."""
    swoje = pietra.elementy(projekt, nr)
    if not swoje or any(e["blokady"].get("pozycja") for e in swoje):
        return
    pola = [_prostokat(projekt, e) for e in swoje]
    dx, dy = ((min(q[i] for q in pola) + max(q[i + 2] for q in pola)) / 2 for i in range(2))
    for e in swoje:
        e["x"], e["y"] = round(e["x"] - dx, 1), round(e["y"] - dy, 1)


def postaw(projekt, e, x, y):
    """Środek miejsca, które element zajmuje na panelu, trafia we wskazany punkt."""
    _Blok([(e, x, y)]).ustaw(projekt)


def ustaw_rozmiar(projekt, e, nazwa):
    """Rozmiar z biblioteki; element zachowuje przy tym swoją nazwę, bo samo „77 mm” na liście części nic nie mówi."""
    pr.ustaw_wariant(projekt, e["id"], nazwa)
    e["nazwa"] = projekt["definicje"][e["typ"]]["skrot"]


def przewiewna_kratka(e):
    """Promienie przepuszczają dużo więcej powietrza niż drobne otwory, a i tak nie wpuszczą palca."""
    e["zlacza"].setdefault("panel", {})["kratka"] = "promienie"


def uszczelnij(projekt, tak):
    """Uszczelki radiostacji bez zmiany reszty profilu."""
    p = projekt["parametry"]
    uklad_rury.uszczelnij(projekt, tak)
    if not tak:
        # Bez wpustu uszczelki wkręty ramki ekranu tracą podest, więc trzyma je sama grubość panelu.
        p["radio_panel_przod"] = max(p["radio_panel_przod"], PANEL_BEZ_USZCZELKI)


def wybierz_wentylacje(projekt, gdzie):
    """Szczelina i uszczelka wykluczają się, a wybór szczelin jest nowszy, więc to on wygrywa."""
    projekt["parametry"]["radio_wentylacja"] = gdzie
    if gdzie != "brak" and projekt["parametry"]["uszczelnienie"]:
        uszczelnij(projekt, False)


def ustaw_sztuki(projekt, definicja, sciana, ile, rozmiar):
    """Tyle sztuk elementu na ściance, ile wybrano z listy: wentylatory z tyłu albo głośnik na górze czy z przodu."""
    typ = definicja["id"]
    if typ == WENTYLATOR and ile and projekt["parametry"]["uszczelnienie"]:
        uszczelnij(projekt, False)
    moje = [e for e in projekt["elementy"] if e["typ"] == typ]
    pr.usun_elementy(projekt, [e["id"] for e in moje[ile:]])
    nowe = [pr.dodaj_element(projekt, definicja) for _ in range(ile - len(moje))]
    for e in moje[:ile] + nowe:
        ustaw_rozmiar(projekt, e, rozmiar)
        if typ == WENTYLATOR and e in nowe:
            przewiewna_kratka(e)
        if e in nowe or pietra.pietro(projekt, e) != sciana:
            dostaw(projekt, e, sciana)


# ------------------------------------------------------------------ zmiana kształtu obudowy

def wejdz(projekt):
    """Elementy z innej obudowy trafiają na panele i szuflady; projekt, który już był radiostacją, wraca do swojego podziału."""
    projekt["parametry"]["szafka_przod"] = "y-"      # w radiostacji przodem jest zawsze przedni panel
    if not any(e.get("pietro") in pietra.PANELE for e in projekt["elementy"]):
        for e in projekt["elementy"]:
            e.pop("pietro", None)
        rozloz(projekt)
        return
    for e in projekt["elementy"]:
        przenies(projekt, e, e["pietro"] if e.get("pietro") in pietra.PANELE else pietra.pietro(projekt, e))


def wyjdz(projekt):
    """W innych obudowach zostaje jedna pokrywa: przód trafia na nią, a złącza z tyłu na tylną ściankę."""
    for e in (e for e in projekt["elementy"] if e.get("pietro") == pietra.PLECY):
        e.pop("pietro")
        e["blokady"].pop("pozycja", None)
    for e in projekt["elementy"]:
        if e.get("pietro") in pietra.PANELE and e["pietro"] != "przod" and not na_szufladzie(projekt["definicje"][e["typ"]]) and projekt["definicje"][e["typ"]]["zlacza"][0]["rodzaj"] != "glosnik":
            ustaw_w_scianie(e, projekt["definicje"][e["typ"]], "y+")
            e["z"] = 14.0
    uklad_pieter.wyjdz(projekt)


def opis_miejsca(projekt, nr):
    return pietra.opis(projekt, nr) if nr not in pietra.PANELE else T("{0} radiostacji").format(pietra.PANELE[nr])

"""Pełny plan konstrukcyjny obudowy wyliczony z projektu.

Plan jest zwykłym opisem: gabaryty, śruby, mocowania i lista kształtów
dla każdej części do wydruku. Generator brył tylko go wykonuje.
"""

import math
from dataclasses import dataclass, field

from . import akumulator, dioda, dlawik, ekran_dotykowy, gniazdo_anteny, klapka, krawedzie, mocowania, na_wprost, oprawa, pancerz, pismo, przycisk, radiator, styk, tabliczka, uszczelka, uszczelka_zlacza, uszczelki_otworow, wkrety, wnetrze, wyprowadzenia
from .ksztalty import CZESC_OSI, DODAJ, OTWOR, otoczka, pryzmat, pudlo, walec
from .przestrzen import NAZWY_SCIAN, SCIANY, SWIAT, Uklad, pudlo_swiata, zderzenie
from .umieszczenie import umiesc_wszystkie
from .wnetrze import BOCZNE
from enclosure_studio.jezyk import T

GLEBOKOSC_ZACZEPU = 9.0
PROMIEN_KOLNIERZA_MIN = 1.0
OMIJA_RADIATOR = (T("ucho śruby"), T("ucho montażowe"), T("osłona złącza"), T("kołnierz złącza"), T("kołnierz dławika"), T("pole anteny"))
PRZEBIEGI = 5            # w praktyce wystarczają dwa lub trzy
LUZ_POD_WSPORNIKIEM = 0.3
BEZ_ZAKLADKI = ("wsuwana", "brak", "plyta")      # „brak” to szuflada otwarta od góry, a „plyta” to bok radiostacji zrośnięty z korpusem
NAJNIZEJ_UCHO = 18.5     # wysokość krótkiego ucha ze skosem dla wkręta długości 10 mm


@dataclass
class Plan:
    projekt: dict
    wnetrze: object
    umieszczone: dict
    mocowania: dict
    ksztalty: list = field(default_factory=list)
    uwagi: list = field(default_factory=list)       # (poziom, element lub "", treść)
    sruby: list = field(default_factory=list)       # środki śrub pokrywy
    polaczenie_pokrywy: object = None
    pas: float = 0.0                                # szerokość brzegu, na którym siada pokrywa
    srodek_napisu: tuple = (0.0, 0.0)
    oprawy: dict = field(default_factory=dict)      # element → Oprawa przykręcanej ramki szybki
    diody: list = field(default_factory=list)       # grupy świateł diod sygnalizacyjnych
    os_rowka: float = 0.0                           # odległość osi uszczelki od wnętrza
    r_wew: float = 0.0
    krawedz_dna: float = 0.0                        # rzeczywiste wymiary krawędzi po ograniczeniach
    krawedz_pokrywy: float = 0.0
    szczelina: float = 0.0                          # odstęp pokrywy od korpusu przy uszczelce płaskiej
    ocena_uszczelki: object = None
    napis_rury: object = None
    wkrety_szuflady: list = field(default_factory=list)      # wkręty łączące szufladę z dekielkiem
    luzem: dict = field(default_factory=dict)       # gałka bez osi → jej kształty; należą do projektu, ale nie do obudowy
    na_obudowie: set = field(default_factory=set)   # te z nich, które stoją na obudowie, a nie obok niej

    rura = None                                     # wymiary obudowy rurowej; None w prostokątnej
    komora = None                                   # komora akumulatora pod dnem; None bez akumulatora
    szafka = None                                   # wymiary szafki z szufladami; None w pozostałych obudowach

    @property
    def p(self):
        return self.projekt["parametry"]

    @property
    def wkrety_ramek(self):
        """Wkręty ramek, które dociskają szybki ekranów."""
        return [o.polaczenie.wkret for o in self.oprawy.values() for _ in o.wkrety]

    @property
    def obrys_zewnetrzny(self):
        w, s = self.wnetrze, max(self.pas, self.p["sciana"] + self.wysieg_scianki, self.p["sciana"] + self.p["radiator_wys"] if radiator.na_scianach(self.p) else 0.0)
        xs = [w.x0 - s, w.x1 + s] + [x + z * r for x, _, r in self._uszy_srub() for z in (-1, 1)]
        ys = [w.y0 - s, w.y1 + s] + [y + z * r for _, y, r in self._uszy_srub() for z in (-1, 1)]
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def wysieg_scianki(self):
        """O ile cokół i żebra wystają przed ściankę."""
        return styk.wysieg_scianki(self.p)

    @property
    def pod_dnem(self):
        """O ile komora akumulatora schodzi poniżej dna."""
        return self.komora.glebokosc if self.komora else 0.0

    @property
    def nad_pokrywa(self):
        """Ramka ekranu albo żebra radiatora są najwyższym punktem obudowy."""
        return max(self._ramka_nad_pokrywa(), self.p["radiator_wys"] if radiator.na_pokrywie(self.p) else 0.0)

    def _ramka_nad_pokrywa(self):
        if self.oprawy:
            return max(o.podest + o.wysokosc for o in self.oprawy.values())
        ma_ramke = self.p["ramka_okna"] and any(z.rodzaj == "okno" and z.otwarte and z.sciana == "pokrywa" for z in self.zlacza())
        return self.p["ramka_okna_wys"] if ma_ramke else 0.0

    def _uszy_srub(self):
        w = self.wnetrze
        if self.p["rodzaj_pokrywy"] != "wkrety" or self.p["polozenie_srub"] != "na_zewnatrz":
            return []
        if self.p["naroza"] == "pancerne" and self.sruby:
            r = pancerz.wysieg(self.polaczenie_pokrywy.wkret)
            return [(w.x0 - self.pas, w.y0 - self.pas, r), (w.x1 + self.pas, w.y1 + self.pas, r)]
        r = wnetrze.srednica_slupka(self.projekt) / 2 + 0.5
        return [(x, y, r) for x, y in self.sruby]

    @property
    def obrys_z_uszami(self):
        """Tyle miejsca zajmuje korpus na stole drukarki i na ścianie, razem z uszami do przykręcenia."""
        x0, y0, x1, y1 = self.obrys_zewnetrzny
        uszy = [k.bryla() for k in self.ksztalty if k.opis == "ucho montażowe"]
        return (min([x0] + [b.dol[0] for b in uszy]), min([y0] + [b.dol[1] for b in uszy]),
                max([x1] + [b.gora[0] for b in uszy]), max([y1] + [b.gora[1] for b in uszy]))

    @property
    def zakres_z(self):
        """Spód i wierzch obudowy, bez ramki ekranu."""
        return -self.p["dno"] - self.pod_dnem, self.wnetrze.h + self.p["pokrywa"]

    @property
    def wysokosc(self):
        return self.pod_dnem + self.p["dno"] + self.wnetrze.h + self.p["pokrywa"] + self.nad_pokrywa

    @property
    def gabaryty(self):
        x0, y0, x1, y1 = self.obrys_z_uszami
        return x1 - x0, y1 - y0, self.wysokosc

    @property
    def objetosc(self):
        """Uszy są płaskie, więc prostopadłościan opisany na nich zawyżałby objętość."""
        x0, y0, x1, y1 = self.obrys_zewnetrzny
        return (x1 - x0) * (y1 - y0) * self.wysokosc / 1000.0

    def czesci(self):
        """Nazwy części do wydruku poza korpusem, pokrywą, uszczelką i gałkami luzem."""
        wynik = []
        for k in self.ksztalty:
            if k.wlasciciel not in self.luzem and k.czesc not in ("korpus", "pokrywa", CZESC_OSI) and k.czesc not in wynik:
                wynik.append(k.czesc)
        return wynik

    def zlacza(self):
        return [z for u in self.umieszczone.values() for z in u.zlacza]


def zbuduj(projekt):
    """Liczy plan; błędy pojedynczych elementów trafiają do uwag, nie przerywają pracy."""
    plan = _zbuduj_obudowe(projekt)
    if projekt.get("galki"):
        from . import galki      # tutaj, bo gałka staje dopiero obok gotowej obudowy
        galki.dodaj_do_planu(plan)
    return plan


def _zbuduj_obudowe(projekt):
    if projekt["parametry"]["ksztalt"] == "rurowa":
        from . import rura      # tutaj, bo plan rury rozszerza klasę z tego modułu
        return rura.zbuduj(projekt)
    if projekt["parametry"]["ksztalt"] == "szufladowa":
        from . import szafka    # z tego samego powodu; sama szafka buduje tym modułem każdą szufladę
        return szafka.zbuduj(projekt)
    if projekt["parametry"]["ksztalt"] == "radiowa":
        from . import radio
        return radio.zbuduj(projekt)
    w, umieszczone, moc, uwagi = ustal_wnetrze(projekt)
    plan = Plan(projekt, w, umieszczone, moc, uwagi=uwagi + [(a, "", b) for a, b in w.uwagi])
    _brzeg(plan)
    for budowa in (_dodaj_mocowania, _krawedzie_podstawowe, _wyprowadzenia, _ramki_szybek, _pokrywa_na_wkrety, _pokrywa_na_zaczepy, _pokrywa_wsuwana,
                   _krawedzie, _dlawiki, _gniazda_anten, _przyciski, _diody, _napis, _wentylacja, _zebra, _oslony, _kolnierze_zlaczy, _uszy_montazowe, _radiator, _stopki_slupkow, akumulator.dodaj_do_planu, _ocen_uszczelke):
        if projekt["parametry"]["rodzaj_pokrywy"] == "brak" and budowa in (_ramki_szybek, _przyciski, _diody, _napis):
            continue      # szuflada nie ma pokrywy
        budowa(plan)
    return plan


def ustal_wnetrze(projekt):
    """Wnętrze i mocowania zależą od siebie nawzajem, więc liczymy je na przemian, aż przestaną się zmieniać."""
    wstepne, bryly, podniesienie = umiesc_wszystkie(projekt), [], 0.0
    for _ in range(PRZEBIEGI):
        w = wnetrze.policz(projekt, wstepne, bryly, podniesienie)
        umieszczone = umiesc_wszystkie(projekt, w.h)
        moc, uwagi = _mocowania(projekt, umieszczone, w)
        nowe, brak = _przeszkody_mocowan(moc), max(_brak_wysokosci(umieszczone, moc), _zaczepy_w_zakladce(projekt, moc, w))
        if nowe == bryly and not brak:
            break
        bryly, podniesienie = nowe, podniesienie + brak
    _zwolnij_droge_wtyczek(umieszczone, moc)
    return w, umieszczone, moc, uwagi


def _zwolnij_droge_wtyczek(umieszczone, moc):
    """Zaczep tuż obok gniazda nie wpuściłby do końca wtyczki idącej przez dławik. Ten koniec płytki trzymają pozostałe zaczepy."""
    for gniazdo, dlawik in na_wprost.pary([z for u in umieszczone.values() for z in u.zlacza]):
        if na_wprost.na_osi(gniazdo, dlawik):
            droga, m = na_wprost.droga_wtyczki(gniazdo), moc[gniazdo.element]
            m.ksztalty = [k for k in m.ksztalty if k.opis not in ("zaczep", "opór") or not zderzenie(k.bryla(), droga)]


def _brak_wysokosci(umieszczone, moc):
    """O ile podnieść pokrywę, żeby wsporniki zmieściły cały wkręt i minęły elementy stojące pod nimi."""
    braki = [wk.polaczenie.brak for i, m in moc.items() if umieszczone[i].na_pokrywie and umieszczone[i].w_korpusie for wk in m.wkrety]
    wsporniki = [k.bryla() for m in moc.values() for k in m.ksztalty if k.dzialanie == DODAJ and k.opis in mocowania.PODPORY_WYSOKIE]
    dolne = [b for u in umieszczone.values() if not u.na_pokrywie for b in u.sztywne()]
    # Ramka i listwa zakrywają też wiązki stojące na płytkach dna, a te nie mogą być zgniecione.
    wiazki = [b for u in umieszczone.values() if not u.na_pokrywie for b in u.wewnetrzne() if b.rola == "przewody"]
    plyty = [k.bryla() for m in moc.values() for k in m.ksztalty if k.dzialanie == DODAJ and k.opis in ("ramka", "listwa dociskowa")]
    braki += [d.gora[2] - w.dol[2] for w in plyty for d in wiazki if w.dol[2] > 0 and d.dol[2] < w.dol[2] and zderzenie(w, d)]
    # Wspornik sięgający dna podnosi się bez skutku: tu pomoże tylko przesunięcie elementu.
    braki += [d.gora[2] - w.dol[2] + LUZ_POD_WSPORNIKIEM for w in wsporniki for d in dolne
              if w.dol[2] > 0 and d.dol[2] < w.dol[2] and zderzenie(w, d, LUZ_POD_WSPORNIKIEM)]
    return math.ceil(max(braki, default=0.0) * 10 - 1e-6) / 10


def _zaczepy_w_zakladce(projekt, moc, w):
    """O ile podnieść pokrywę, żeby jej zakładka nie odcięła czubka zaczepu zrośniętego ze ścianką."""
    p = projekt["parametry"]
    if p["uszczelnienie"] or p["rodzaj_pokrywy"] in BEZ_ZAKLADKI:
        return 0.0
    przy_sciance = [b for m in moc.values() for k in m.ksztalty if k.czesc == "korpus" and k.opis == "zaczep" for b in [k.bryla()]
                    if b.dol[0] < w.x0 or b.dol[1] < w.y0 or b.gora[0] > w.x1 or b.gora[1] > w.y1]
    brak = max((b.gora[2] for b in przy_sciance), default=0.0) - (w.h - p["zakladka"])
    return math.ceil(brak * 10 - 1e-6) / 10 if przy_sciance and brak > 0 else 0.0


def _mocowania(projekt, umieszczone, w):
    wynik, uwagi = {}, []
    for ident, u in umieszczone.items():
        try:
            m = mocowania.zbuduj(projekt, u.e, u.postac, u.uklad, w.granice, projekt["wkrety"])
        except mocowania.BladMocowania as blad:
            m = mocowania.Mocowanie()
            uwagi.append(("blad", ident, str(blad)))
        wynik[ident] = m
        uwagi += [(poziom, ident, tresc) for poziom, tresc in m.uwagi]
    return wynik, uwagi


def _przeszkody_mocowan(moc):
    """Co z mocowań musi mieć luz: części sprężyste, stojące na pokrywie albo wkładane osobno.

    Sztywne szyny i prowadnice korpusu mogą zrosnąć się ze ścianką lub słupkiem, więc nie przeszkadzają.
    """
    wynik = []
    for m in moc.values():
        for k in m.ksztalty:
            if k.dzialanie == DODAJ and (k.czesc != "korpus" or k.opis in ("zaczep", "zatrzask")):
                wynik.append(k.bryla("ruchome" if k.czesc != "korpus" else "konstrukcja"))
        for wk in m.wkrety:
            wynik.append(wk.bryla_lba())
    return wynik


def _brzeg(plan):
    """Wymiary styku korpusu z pokrywą; przy uszczelce brzeg poszerza się na zewnątrz w kołnierz."""
    p = plan.p
    plan.r_wew = wnetrze.promien_wnetrza(p, plan.wnetrze, plan.umieszczone)
    plan.pas = p["sciana"]
    if not p["uszczelnienie"]:
        if p["sciana"] / 2 - p["luz_zakladki"] < 0.8 - 1e-6 and p["rodzaj_pokrywy"] not in BEZ_ZAKLADKI:
            plan.uwagi.append(("ostrzezenie", "", T("zakładka pokrywy jest cieńsza niż 0,8 mm; pogrub ściankę do co najmniej 2 mm")))
        return
    plan.pas, plan.os_rowka = styk.pas(p), styk.os_rowka(p)
    plan.szczelina = styk.rowek(p).wysokosc_po if p["uszczelka_przekroj"] == "plaski" else 0.0


def _krawedzie_podstawowe(plan):
    """Znane od początku, bo słupy śrub dostają te same fazy co ścianki."""
    plan.krawedz_dna, plan.krawedz_pokrywy = krawedzie.wymiar(plan.p, "dna"), krawedzie.wymiar(plan.p, "pokrywy")


def _krawedzie(plan):
    """Krawędzie poziome mieszczą się w grubości ścianek i omijają zagłębienia łbów wkrętów."""
    p = plan.p
    if p["rodzaj_pokrywy"] == "wkrety" and p["polozenie_srub"] == "wewnatrz" and plan.sruby and plan.polaczenie_pokrywy:
        r = plan.polaczenie_pokrywy.wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA + krawedzie.PRZY_LBIE
        plan.krawedz_pokrywy = max(min([plan.krawedz_pokrywy] + [_do_obrysu(plan, *s) - r for s in plan.sruby]), 0.0)
    for koniec, opis in (("dna", "podstawy"), ("pokrywy", "pokrywy")):
        zadany, jest = p[f"krawedz_{koniec}_wym"], getattr(plan, "krawedz_" + koniec)
        if p[f"krawedz_{koniec}"] != "brak" and jest < zadany - 0.05:
            plan.uwagi.append(("informacja", "", T("krawędź {0} ma {1:.1f} zamiast {2:.1f} mm, bo większa osłabiłaby naroże lub zahaczyła o łeb wkręta").format(opis, jest, zadany)))
    if p["krawedz_dna"] == "zaokraglenie" and plan.krawedz_dna > 1.5:
        plan.uwagi.append(("informacja", "", T("zaokrąglenie podstawy {0:.1f} mm drukuje się nad stołem z nawisem; faza wychodzi czyściej").format(plan.krawedz_dna)))


def _do_obrysu(plan, x, y):
    """Odległość punktu pokrywy od jej zewnętrznego obrysu, z uwzględnieniem zaokrąglonych naroży."""
    w, d = plan.wnetrze, plan.pas
    r = max(plan.r_wew + d, krawedzie.promien_zewnetrzny(plan.p) + d - plan.p["sciana"])
    ax, ay = min(x - w.x0, w.x1 - x) + d, min(y - w.y0, w.y1 - y) + d
    return r - math.hypot(r - ax, r - ay) if ax < r and ay < r else min(ax, ay)


def _dodaj_mocowania(plan):
    for m in plan.mocowania.values():
        plan.ksztalty += m.ksztalty


def _wyprowadzenia(plan):
    p, granice, zlacza = plan.p, plan.wnetrze.granice, plan.zlacza()
    for z in zlacza:
        ksztalty, uwagi = wyprowadzenia.otwory(p, z, granice, plan.projekt["wkrety"], zlacza)
        plan.ksztalty += ksztalty
        plan.uwagi += [(poziom, z.element, tresc) for poziom, tresc in uwagi]
        if not ksztalty:
            continue
        if z.rodzaj == "okno" and z.sciana == "pokrywa" and p["szybka"] and not oprawa.uzywana(p) and not ekran_dotykowy.dotykowy(z):
            plan.ksztalty += wyprowadzenia.szybka(p, z, granice)
        if z.tryb == "zatyczka" and z.sciana in BOCZNE:
            plan.ksztalty += wyprowadzenia.zatyczka(p, z, granice)
        if p["uszczelnienie"] and z.rodzaj != "okno":
            plan.uwagi.append(uwaga_szczelnosci(p, z, any(k.czesc.startswith(CZESCI_TPU) for k in ksztalty)))


def _ramki_szybek(plan):
    """Kieszeń z rowkiem w pokrywie, szybka i przykręcana ramka nad każdym oknem."""
    p = plan.p
    if not oprawa.uzywana(p):
        return
    wkret = plan.projekt["wkrety"].get(p["wkret_ramki"])
    if not wkret:
        plan.uwagi.append(("blad", "", T("wybierz wkręt ramki szybki")))
        return
    for z in plan.zlacza():
        if z.rodzaj != "okno" or not z.otwarte or z.sciana != "pokrywa" or ekran_dotykowy.dotykowy(z):
            continue
        wew, zew = wyprowadzenia.licowania(z, plan.wnetrze.granice, p["pokrywa"])
        o = oprawa.policz(p, z, wkret, wyprowadzenia.margines_okna(p, z), wew)
        if oprawa.nad_grzbietem(p, z, o, plan.wnetrze):
            o = oprawa.policz(p, z, wkret, o.margines, wew, True)
        u = wyprowadzenia.uklad_zlacza(z)
        plan.oprawy[z.element] = o
        plan.ksztalty += oprawa.w_pokrywie(o, z, wew, u) + oprawa.ramka(o, z, u, p["kompensacja_otworow"]) + [oprawa.szybka(o, z, u)]
        plan.uwagi += [(poziom, z.element, tresc) for poziom, tresc in oprawa.uwagi(p, z, o)]
        plan.uwagi += _ramka_na_pokrywie(plan, z, o)


def _ramka_na_pokrywie(plan, z, o):
    w, d = plan.wnetrze, plan.pas - plan.krawedz_pokrywy
    a, b = oprawa.polowy_w_swiecie(z, o)
    brak = max(w.x0 - d - z.punkt[0] + a, z.punkt[0] + a - w.x1 - d, w.y0 - d - z.punkt[1] + b, z.punkt[1] + b - w.y1 - d)
    if brak > 0.05:
        yield "blad", z.element, T("{0}: ramka szybki wystaje {1:.1f} mm poza pokrywę; odsuń wyświetlacz od ścianki").format(z.nazwa, brak)


CZESCI_TPU = ("uszczelka_zlacza", "zatyczka", "klapka")
SZCZELNOSC = {
    "mankiet": T("mankiet TPU obejmuje włożoną wtyczkę, a bez przewodu włóż zatyczkę. Samo gniazdo USB nie jest wodoszczelne"),
    "podkladka": T("uszczelka TPU leży pod korpusem elementu; sam przycisk, oś albo dźwignia uszczelniają tyle, ile podaje producent"),
    "ramka": T("uszczelka TPU leży pod kołnierzem elementu; sam element uszczelnia tyle, ile podaje producent"),
    "klapka": T("zamiast sztywnego przycisku jest klapka TPU bez szczeliny; sprawdź ją próbą wodną"),
    "korek": T("otwór zamyka korek TPU; włóż go z powrotem po każdym użyciu wkrętaka"),
}


def uwaga_szczelnosci(p, z, ma_uszczelke=False):
    if z.rodzaj == tabliczka.RODZAJ:
        return "informacja", z.element, T("{0}: gniazdo nie przechodzi przez ściankę, więc nie wpływa na szczelność").format(z.nazwa)
    if z.rodzaj == "glosnik":
        return "informacja", z.element, T("{0}: o ochronie przed wodą decyduje membrana za kratką").format(z.nazwa)
    rodzaj = uszczelki_otworow.rodzaj(p, z)
    if rodzaj and ma_uszczelke:
        return "informacja", z.element, f"{z.nazwa}: {SZCZELNOSC[rodzaj]}"
    if uszczelka_zlacza.wystepuje(p, z):
        return "informacja", z.element, T("{0}: szczelność zależy od pierścienia TPU na gwincie; sprawdź go próbą wodną").format(z.nazwa)
    if z.uszczelka and z.tryb == "auto":
        return "ostrzezenie", z.element, T("{0}: wokół gwintu zostaje szczelina; włącz „Uszczelki gniazd SMA” w zakładce Uszczelka").format(z.nazwa)
    if z.panelowe:
        return "informacja", z.element, T("{0}: szczelność zależy od uszczelki pod nakrętką").format(z.nazwa)
    if z.tryb == "zatyczka":
        return "informacja", z.element, T("{0}: zatyczka chroni tylko przy odłączonym przewodzie").format(z.nazwa)
    return "ostrzezenie", z.element, T("{0}: otwarte złącze nie jest szczelne; wybierz zatyczkę, złącze panelowe albo „bez otworu”").format(z.nazwa)


# ------------------------------------------------------------------ pokrywa na wkręty

def _pokrywa_na_wkrety(plan):
    p = plan.p
    if p["rodzaj_pokrywy"] != "wkrety":
        return
    wkret = plan.projekt["wkrety"].get(p["wkret_pokrywy"])
    if wkret is None:
        plan.uwagi.append(("blad", "", T("nieznany wkręt pokrywy „{0}”").format(p['wkret_pokrywy'])))
        return
    na_zewnatrz = p["polozenie_srub"] == "na_zewnatrz"
    pancerne = na_zewnatrz and p["naroza"] == "pancerne"
    if pancerne:
        plan.sruby = pancerz.sruby(plan, wkret, lambda *a: _sruby_miedzy_slupami(plan, wkret, *a))
        pancerz.slupy(plan, wkret)
    else:
        plan.sruby = _sruby_na_zewnatrz(plan) if na_zewnatrz else list(plan.wnetrze.sruby)
    wglebienie = wkrety.zaglebienie_lba(wkret, p["pokrywa"])
    slupek = plan.wnetrze.h - plan.szczelina + p["dno"]
    plan.polaczenie_pokrywy = pol = wkrety.dobierz(wkret, p["pokrywa"] - wglebienie + plan.szczelina, slupek)
    if not pol.poprawne:
        plan.uwagi.append(("blad", "", T("śruby pokrywy: {0}").format(pol.komunikat)))
    if na_zewnatrz and p["naroza"] == "kolnierz":
        _pelny_kolnierz(plan, pol)
    for x, y in plan.sruby:
        _slupek_pokrywy(plan, x, y, wkret, pol, wglebienie, na_zewnatrz)


def _pelny_kolnierz(plan, pol):
    """Zamiast osobnych uszu gładka rama dookoła, w której siedzą śruby: brzeg nie ma o co zaczepić, a panel wygląda jak w gotowym sprzęcie."""
    p, w, s = plan.p, plan.wnetrze, plan.p["sciana"]
    ru = wnetrze.srednica_slupka(plan.projekt) / 2 + 0.5
    d = max(max(w.x0 - x, x - w.x1, w.y0 - y, y - w.y1) for x, y in plan.sruby) + ru
    w_narozu = max(w.x0 - plan.sruby[0][0], 0.0)
    # Narożna śruba stoi na przekątnej, więc zbyt duże zaokrąglenie odsłoniłoby jej łeb.
    r = max(min((math.sqrt(2) * (d - w_narozu) - ru) / (math.sqrt(2) - 1), krawedzie.promien_zewnetrzny(p) + d - s), 1.0)
    brzeg, szczyt, wysieg, ucho = w.h - plan.szczelina, w.h + p["pokrywa"], d - s, T("ucho śruby")
    f = plan.krawedz_pokrywy
    rama = lambda czesc, o, z0, z1, promien, e=0.0: pudlo(czesc, DODAJ, w.x0 - o, w.y0 - o, w.x1 + o, w.y1 + o, z0, z1, SWIAT, ucho, r=max(promien, 0.5), rozszerzenie=e)
    plan.ksztalty.append(rama("pokrywa", d, w.h, szczyt - f, r))
    if f > 0.05:
        plan.ksztalty.append(rama("pokrywa", d - f, szczyt, szczyt - f, r - f, f))
    # Pod śrubą ma zostać tworzywo aż do końca otworu; niżej rama schodzi do ścianki skosem 45°.
    gr = max(pol.glebokosc + 2.0 - (ru - 1.0), GR_KOLNIERZA)
    plan.ksztalty += [rama("korpus", d, brzeg - gr, brzeg, r), rama("korpus", s, brzeg - gr - wysieg, brzeg - gr, r - wysieg, wysieg)]


GR_KOLNIERZA = 4.0           # prosta część pełnego kołnierza nad skosem


def _slupek_pokrywy(plan, x, y, wkret, pol, wglebienie, na_zewnatrz):
    p, h = plan.p, plan.wnetrze.h
    brzeg, szczyt = h - plan.szczelina, h + p["pokrywa"]
    r = wkret["slupek"] / 2
    if na_zewnatrz and p["naroza"] == "okragle":
        cx, cy, rc = _oparcie_ucha(plan, x, y)
        plan.ksztalty.append(otoczka("pokrywa", DODAJ, (x, y), r + 0.5, (cx, cy), rc, h, szczyt, SWIAT, T("ucho śruby")))
        plan.ksztalty += _ucho_korpusu(plan, (x, y), r + 0.5, (cx, cy), rc, brzeg, pol.glebokosc)
    elif not na_zewnatrz:
        plan.ksztalty.append(walec("korpus", DODAJ, x, y, r, -mocowania.ZAGLEBIENIE, brzeg, SWIAT, T("słupek pokrywy")))
    otwor = wkrety.srednica_otworu(wkret, p["kompensacja_otworow"]) / 2
    glebokosc = max(pol.glebokosc, wkret.get("glebokosc_wkladki", 0) + 1.0)
    plan.ksztalty += [
        walec("korpus", OTWOR, x, y, otwor, brzeg - glebokosc, brzeg + 0.01, SWIAT, T("otwór śruby pokrywy")),
        walec("pokrywa", OTWOR, x, y, wkret["przelot"] / 2, h - 5, szczyt + 1, SWIAT, T("przelot śruby")),
        walec("pokrywa", OTWOR, x, y, wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA, szczyt - wglebienie, szczyt + 1, SWIAT, T("zagłębienie łba")),
    ]


def _ucho_korpusu(plan, a, ra, b, rb, brzeg, glebokosc):
    """Krótkie ucho pod brzegiem, podparte skosem 45°; w bardzo niskiej obudowie słup do samego dna."""
    dol, wysieg = _dol_krotkiego_ucha(brzeg, glebokosc, a, ra, b, rb)
    if dol < -plan.p["dno"] + krawedzie.wymiar(plan.p, "dna"):
        return [otoczka("korpus", DODAJ, a, ra, b, rb, -plan.p["dno"], brzeg, SWIAT, T("ucho śruby"))]
    return [otoczka("korpus", DODAJ, a, ra, b, rb, dol + wysieg, brzeg, SWIAT, T("ucho śruby")),
            otoczka("korpus", DODAJ, a, ra, b, rb, dol, dol + wysieg, SWIAT, T("ucho śruby"), rozszerzenie=wysieg)]


def _dol_krotkiego_ucha(brzeg, glebokosc, a, ra, b, rb):
    wysieg = max(math.dist(a, b) - abs(rb - ra) - 0.3, 0.1)
    return brzeg - glebokosc - 2.0 - wysieg, wysieg


def _oparcie_ucha(plan, x, y):
    """Okrąg wewnątrz obrysu, do którego ucho dochodzi stycznie."""
    w, pas = plan.wnetrze, plan.pas
    r = max(plan.r_wew + pas, PROMIEN_KOLNIERZA_MIN)
    cx = min(max(x, w.x0 - pas + r), w.x1 + pas - r)
    cy = min(max(y, w.y0 - pas + r), w.y1 + pas - r)
    naroze = abs(cx - x) > 1e-6 and abs(cy - y) > 1e-6
    if naroze:
        return cx, cy, r
    # Ucho pośrednie: szerszy okrąg głębiej w brzegu daje łagodne przejście.
    r2 = wnetrze.srednica_slupka(plan.projekt) / 2 + 3.0
    if x < w.x0 or x > w.x1:
        return (w.x0 - pas + r2 if x < w.x0 else w.x1 + pas - r2), y, min(r2, pas + 0.0)
    return x, (w.y0 - pas + r2 if y < w.y0 else w.y1 + pas - r2), min(r2, pas + 0.0)


def _sruby_na_zewnatrz(plan):
    w, pas = plan.wnetrze, plan.pas
    ru = wnetrze.srednica_slupka(plan.projekt) / 2 + 0.5
    r = max(plan.r_wew + pas, PROMIEN_KOLNIERZA_MIN)
    d = (r + ru - 1.2) / math.sqrt(2)
    xs, ys = (w.x0 - pas + r, w.x1 + pas - r), (w.y0 - pas + r, w.y1 + pas - r)
    naroza = [(xs[0] - d, ys[0] - d), (xs[1] + d, ys[0] - d), (xs[0] - d, ys[1] + d), (xs[1] + d, ys[1] + d)]
    wynik = list(naroza)
    odsuniecie = pas + ru - 1.2
    boki = (("y-", naroza[0], naroza[1]), ("y+", naroza[2], naroza[3]), ("x-", naroza[0], naroza[2]), ("x+", naroza[1], naroza[3]))
    for sciana, a, b in boki:
        wynik += _sruby_boku(plan, sciana, a, b, odsuniecie, ru)
    return wynik


def _sruby_boku(plan, sciana, a, b, odsuniecie, ru):
    i = 0 if sciana[0] == "y" else 1
    lico = {"x-": plan.wnetrze.x0 - odsuniecie, "x+": plan.wnetrze.x1 + odsuniecie,
            "y-": plan.wnetrze.y0 - odsuniecie, "y+": plan.wnetrze.y1 + odsuniecie}[sciana]
    ile = math.ceil((b[i] - a[i]) / plan.p["rozstaw_srub"] - 1e-9) - 1
    polowa = max(ru, min(ru + 2.5, plan.pas)) + 1      # ucho rozszerza się przy ściance
    # Krótkie ucho mieści się nad niską wtyczką, więc omijamy tylko te sięgające pod brzeg.
    prog = plan.wnetrze.h - plan.szczelina - NAJNIZEJ_UCHO
    zakazane = [(o.dol[i] - polowa, o.gora[i] + polowa) for o in _wtyczki(plan, sciana) if o.gora[2] > prog]
    wynik = []
    for n in range(1, ile + 1):
        cel = a[i] + (b[i] - a[i]) * n / (ile + 1)
        s = _wolna_pozycja(cel, a[i] + 2 * ru, b[i] - 2 * ru, zakazane)
        if s is None:
            plan.uwagi.append(("ostrzezenie", "", T("ścianka {0}: złącza nie zostawiają miejsca na śrubę pośrednią").format(sciana)))
            continue
        wynik.append((s, lico) if i == 0 else (lico, s))
    return wynik


def _sruby_miedzy_slupami(plan, wkret, sciana, od, do):
    """Śruby pośrednie: słup sięga stołu, więc musi ominąć każde złącze, także niskie."""
    polowa = pancerz.polowa_slupa(plan, wkret)
    zakazane = [(a - polowa - 1, b + polowa + 1) for a, b in _zajete_przez_zlacza(plan, sciana, 1.0)]
    odstep, wynik = 2 * polowa, []
    ile = math.ceil((do - od) / plan.p["rozstaw_srub"] - 1e-9) - 1
    for n in range(1, ile + 1):
        s = _wolna_pozycja(od + (do - od) * n / (ile + 1), od + odstep, do - odstep, zakazane + [(a - odstep, a + odstep) for a in wynik])
        if s is None:
            plan.uwagi.append(("ostrzezenie", "", T("ścianka {0}: złącza nie zostawiają miejsca na śrubę pośrednią").format(NAZWY_SCIAN[sciana])))
        else:
            wynik.append(s)
    return wynik


def _zajete_przez_zlacza(plan, sciana, zapas, wystajace=True):
    """Odcinki ścianki, na których stoją wtyczki, dławiki i anteny; żebro jest niskie, więc przed całą anteną może stać."""
    i, wynik = 0 if sciana[0] == "y" else 1, []
    for z in plan.zlacza():
        if not z.otwarte or z.sciana != sciana:
            continue
        if z.rodzaj in ("dlawik", gniazdo_anteny.RODZAJ):
            r = gniazdo_anteny.pole_anteny(z) if wystajace and z.rodzaj == gniazdo_anteny.RODZAJ else wnetrze.zasieg_kolnierza(plan.p, z) + max(zapas - pancerz.PRZY_ZLACZU, 0.0) + 0.5
            wynik.append((z.punkt[i] - r, z.punkt[i] + r))
            continue
        b = wyprowadzenia.obwiednia_wtyczki(z)
        if b:
            wynik.append((b.dol[i] - zapas, b.gora[i] + zapas))
    return _scal(wynik)


def _scal(odcinki):
    wynik = []
    for od, do in sorted(odcinki):
        if wynik and od <= wynik[-1][1]:
            wynik[-1] = (wynik[-1][0], max(wynik[-1][1], do))
        else:
            wynik.append((od, do))
    return wynik


def _wtyczki(plan, sciana):
    bryly = [wyprowadzenia.obwiednia_wtyczki(z) for z in plan.zlacza() if z.otwarte and z.sciana == sciana]
    return [b for b in bryly if b]


def _wolna_pozycja(cel, od, do, zakazane):
    for k in range(0, 60):
        for znak in (1, -1):
            s = cel + znak * k
            if od <= s <= do and not any(a < s < b for a, b in zakazane):
                return s
    return None


# ------------------------------------------------------------------ zatrzaski i pokrywa wsuwana

def _pokrywa_na_zaczepy(plan):
    if plan.p["rodzaj_pokrywy"] != "zatrzaski":
        return
    w = plan.wnetrze
    if plan.p["uszczelnienie"]:
        plan.uwagi.append(("blad", "", T("uszczelka wymaga pokrywy na wkręty: zatrzaski nie utrzymają docisku")))
    for x, y, sciana in w.zaczepy:
        _zaczep_pokrywy(plan, x, y, sciana)
    e = mocowania.odksztalcenie(GLEBOKOSC_ZACZEPU, 1.2, 1.0)
    limit = mocowania.LIMIT_ODKSZTALCENIA.get(plan.p["material"], 2.0)
    if e > limit:
        plan.uwagi.append(("ostrzezenie", "", T("zaczepy pokrywy odkształcą się o {0:.1f}%, dla {1} zalecane do {2:g}%").format(e, plan.p['material'], limit)))


def _zaczep_pokrywy(plan, x, y, sciana):
    """Belka przy ściance z noskiem wchodzącym w kieszeń o ściętych krawędziach, żeby pokrywę dało się zdjąć."""
    h, d = plan.wnetrze.h, wnetrze.ZACZEP_DL / 2
    normalna = SCIANY[sciana]
    pozioma = sciana[0] == "y"
    s, lico = (x, _lico(plan, sciana)) if pozioma else (y, _lico(plan, sciana))
    # Oś x własnego układu biegnie od ścianki do środka, y w górę, z wzdłuż ścianki.
    do_srodka = tuple(-v for v in normalna)
    wzdluz = (normalna[1], -normalna[0], 0)
    wzdluz = tuple(v * _zwrot(do_srodka, wzdluz) for v in wzdluz)
    poczatek = (0, lico, 0) if pozioma else (lico, 0, 0)
    u = Uklad(tuple((do_srodka[i], (0, 0, 1)[i], wzdluz[i]) for i in range(3)), poczatek)
    sw = s * (wzdluz[0] if pozioma else wzdluz[1])
    dol = h - GLEBOKOSC_ZACZEPU
    belka = [(0.25, h + 0.4), (1.45, h + 0.4), (1.45, dol - 0.6), (0.6, dol - 0.6), (-0.75, dol + 0.6), (-0.75, dol + 1.0), (0.25, dol + 2.0)]
    kieszen = [(0.01, dol - 0.5), (-1.0, dol + 0.4), (-1.0, dol + 1.2), (0.01, dol + 2.3)]
    plan.ksztalty.append(pryzmat("pokrywa", DODAJ, belka, sw - d, sw + d, u, T("zaczep pokrywy")))
    plan.ksztalty.append(pryzmat("korpus", OTWOR, kieszen, sw - d - 0.3, sw + d + 0.3, u, T("gniazdo zaczepu")))


def _zwrot(a, w):
    """+1, jeśli układ (a, z, w) jest prawoskrętny."""
    return 1 if a[1] * w[0] - a[0] * w[1] > 0 else -1


def _lico(plan, sciana):
    w = plan.wnetrze
    return {"x-": w.x0, "x+": w.x1, "y-": w.y0, "y+": w.y1}[sciana]


def _pokrywa_wsuwana(plan):
    if plan.p["rodzaj_pokrywy"] != "wsuwana":
        return
    if plan.p["uszczelnienie"]:
        plan.uwagi.append(("blad", "", T("pokrywy wsuwanej nie da się uszczelnić uszczelką obwodową")))
    for u in plan.umieszczone.values():
        if u.na_pokrywie and not u.w_korpusie:
            plan.uwagi.append(("blad", u.id, T("elementu przykręconego do pokrywy nie da się wsunąć ponad ścianką; wybierz pokrywę na wkręty albo wsporniki w korpusie")))
    if plan.p["sciana"] < 2.0:
        plan.uwagi.append(("blad", "", T("pokrywa wsuwana wymaga ścianki co najmniej 2 mm")))


# ------------------------------------------------------------------ wentylacja, żebra, osłony, uszy

def _wentylacja(plan):
    p = plan.p
    if p["wentylacja"] == "brak":
        return
    if p["uszczelnienie"]:
        plan.uwagi.append(("ostrzezenie", "", T("szczeliny wentylacyjne przekreślają szczelność obudowy")))
    if p["wentylacja"] in ("sciany", "sciany_i_pokrywa"):
        for sciana in BOCZNE:
            if sciana not in plan.wnetrze.zajete:
                _szczeliny_scianki(plan, sciana)
    if p["wentylacja"] in ("pokrywa", "sciany_i_pokrywa"):
        _szczeliny_pokrywy(plan)


def _przeszkody_scianki(plan, sciana, i, zapas):
    """Zakresy wzdłuż ścianki zajęte przez słupki pokrywy i mocowania stojące tuż przy niej."""
    lico, wynik = _lico(plan, sciana), []
    r = wnetrze.srednica_slupka(plan.projekt) / 2
    for s in plan.sruby:
        if abs(s[1 - i] - lico) < r + plan.pas + 2:
            wynik.append((s[i] - r - zapas, s[i] + r + zapas))
    for x, y, bok in plan.wnetrze.zaczepy:
        if bok == sciana:
            a = (x, y)[i]
            wynik.append((a - wnetrze.ZACZEP_DL / 2 - zapas, a + wnetrze.ZACZEP_DL / 2 + zapas))
    return wynik


def pozycje(od, do, krok, zakazane, polowa):
    ile = int((do - od) / krok + 1e-9)
    start = (od + do) / 2 - ile * krok / 2
    pozycje = [start + n * krok for n in range(ile + 1)]
    return [s for s in pozycje if not any(a - polowa < s < b + polowa for a, b in zakazane)]


def _szczeliny_scianki(plan, sciana):
    p, w = plan.p, plan.wnetrze
    i = 0 if sciana[0] == "y" else 1
    a0, a1 = (w.x0, w.x1) if i == 0 else (w.y0, w.y1)
    dl = min(p["szczelina_dl"], w.h - 9)
    if dl < 3:
        return
    zs = (w.h - 1) / 2
    lico, znak = _lico(plan, sciana), SCIANY[sciana][1 - i]
    zakazane = _przeszkody_scianki(plan, sciana, i, 1.0)
    margines = plan.r_wew + 4
    for s in pozycje(a0 + margines, a1 - margines, p["szczelina_szer"] + p["szczelina_odstep"], zakazane, p["szczelina_szer"] / 2):
        od, do = sorted((lico - znak, lico + znak * (p["sciana"] + 4)))
        osie = ((0, 1, 0), (0, 0, 1), (1, 0, 0)) if i == 1 else ((0, 0, 1), (1, 0, 0), (0, 1, 0))
        u = Uklad(tuple(tuple(osie[k][n] for k in range(3)) for n in range(3)))
        b = p["szczelina_szer"] / 2
        prost = (s - b, zs - dl / 2, s + b, zs + dl / 2) if i == 1 else (zs - dl / 2, s - b, zs + dl / 2, s + b)
        plan.ksztalty.append(pudlo("korpus", OTWOR, *prost, od, do, u, "szczelina", r=b * 0.98))


def _szczeliny_pokrywy(plan):
    p, w = plan.p, plan.wnetrze
    b, dl = p["szczelina_szer"] / 2, p["szczelina_dl"]
    zajete = [k.bryla() for k in plan.ksztalty if k.czesc == "pokrywa"]
    zajete += [b2 for u in plan.umieszczone.values() if u.na_pokrywie for b2 in u.bryly]
    zajete.append(prostokat_napisu(plan))
    for y in pozycje(w.y0 + 5, w.y1 - 5, p["szczelina_szer"] + p["szczelina_odstep"], [], b):
        for x in pozycje(w.x0 + 5 + dl / 2, w.x1 - 5 - dl / 2, dl + 4, [], 0):
            if any(z and z.dol[0] < x + dl / 2 + 2 and z.gora[0] > x - dl / 2 - 2 and z.dol[1] < y + b + 2 and z.gora[1] > y - b - 2 for z in zajete):
                continue
            plan.ksztalty.append(pudlo("pokrywa", OTWOR, x - dl / 2, y - b, x + dl / 2, y + b, w.h - 5, w.h + p["pokrywa"] + 1,
                                       SWIAT, "szczelina", r=b * 0.98))


def _przyciski(plan):
    plan.uwagi += przycisk.kontrola(plan)
    plan.uwagi += klapka.kontrola(plan, pismo.przeszkody)


def _diody(plan):
    plan.diody = dioda.grupy(plan)
    plan.ksztalty += [k for g in plan.diody for k in dioda.ksztalty(plan, g)]
    plan.uwagi += dioda.kontrola(plan)
    znaki, uwagi = dioda.znaki(plan)
    plan.ksztalty += znaki
    plan.uwagi += uwagi


def _napis(plan):
    p, (cx, cy) = plan.p, plan.wnetrze.srodek
    plan.srodek_napisu = pismo.najlepszy_srodek(plan) if p["napis_auto"] and p["napis"].strip() else (cx + p["napis_x"], cy + p["napis_y"])
    b = prostokat_napisu(plan)
    if b and any(b.dol[0] < x1 and b.gora[0] > x0 and b.dol[1] < y1 and b.gora[1] > y0 for x0, y0, x1, y1 in pismo.przeszkody(plan)):
        plan.uwagi.append(("ostrzezenie", "", T("napis wchodzi na okno, śrubę albo otwór pokrywy; przesuń go lub zmniejsz litery")))
    miejsce = plan.wnetrze.x1 - plan.wnetrze.x0 + 2 * (plan.pas - plan.krawedz_pokrywy) - 2.0
    if b and b.gora[0] - b.dol[0] > miejsce:
        plan.uwagi.append(("ostrzezenie", "", T("napis jest szerszy od pokrywy; zmniejsz litery do {0:.1f} mm albo skróć tekst").format(p['napis_wys'] * miejsce / (b.gora[0] - b.dol[0]) - 0.05)))


def prostokat_napisu(plan):
    """Obrys napisu na pokrywie z tabeli szerokości znaków; same litery zna dopiero generator."""
    p = plan.p
    if plan.rura:
        return plan.napis_rury.bryla("napis") if plan.napis_rury else None
    if not p["napis"].strip():
        return None
    cx, cy = plan.srodek_napisu
    szer, dol, gora = pismo.obrys(p["napis"], p["napis_wys"], p["napis_czcionka"])
    linia, z = cy - p["napis_wys"] / 2, plan.wnetrze.h + p["pokrywa"]
    return pudlo_swiata((cx - szer / 2, linia + dol, z - p["napis_gleb"]), (cx + szer / 2, linia + gora, z), "napis", "napis")


def _dlawiki(plan):
    """Gwintowane otwory z kołnierzem i tuleją; kołnierz licuje z brzegiem pokrywy."""
    p, brzeg = plan.p, plan.wnetrze.h - plan.szczelina
    for z in plan.zlacza():
        if z.rodzaj != "dlawik" or not z.otwarte:
            continue
        if z.sciana == "pokrywa" and p.get("panel"):
            _dlawik_w_panelu(plan, z)
            continue
        if z.sciana not in BOCZNE:
            plan.uwagi.append(("blad", z.element, T("{0}: dławik musi patrzeć w ściankę boczną").format(z.nazwa)))
            continue
        wew, _ = wyprowadzenia.licowania(z, plan.wnetrze.granice, p["sciana"])
        ksztalty, uwagi = dlawik.ksztalty(p, plan.pas, z, wew, wyprowadzenia.uklad_zlacza(z))
        plan.ksztalty += ksztalty
        plan.uwagi += [(poziom, z.element, tresc) for poziom, tresc in uwagi]
        if p["uszczelnienie"]:
            plan.uwagi.append(("informacja", z.element, T("{0}: szczelność zależy od podkładki pod kołnierzem i od średnicy przewodu").format(z.nazwa)))
        za_wysoko = dlawik.zmiesci_sie(p, plan.pas, z, brzeg)
        if za_wysoko:
            plan.uwagi.append(("blad", z.element, T("{0}: kołnierz sięga {1:.1f} mm nad styk z pokrywą; opuść dławik albo wybierz mniejszy").format(z.nazwa, za_wysoko)))
        plan.uwagi += _na_prostej_sciance(plan, z, dlawik.promien_czola(z.panel), T("dławik"))


def _dlawik_w_panelu(plan, z):
    """Panel radiostacji jest płaski, więc dławik wkręca się w niego bez kołnierza, a gwint przedłuża tuleja od środka."""
    p = {**plan.p, "sciana": plan.p["pokrywa"], "plaski_przod": True}
    wew, _ = wyprowadzenia.licowania(z, plan.wnetrze.granice, p["sciana"])
    ksztalty, uwagi = dlawik.ksztalty(p, p["sciana"], z, wew, wyprowadzenia.uklad_zlacza(z), "pokrywa")
    plan.ksztalty += ksztalty
    plan.uwagi += [(poziom, z.element, tresc) for poziom, tresc in uwagi]
    if p["uszczelnienie"]:
        plan.uwagi.append(("informacja", z.element, T("{0}: szczelność zależy od podkładki pod kołnierzem i od średnicy przewodu").format(z.nazwa)))


def _gniazda_anten(plan):
    """Mufy anten w ściankach i w pokrywie razem z uszczelkami ich kołnierzy."""
    p, brzeg = plan.p, plan.wnetrze.h - plan.szczelina
    for z in plan.zlacza():
        if z.rodzaj != gniazdo_anteny.RODZAJ or not z.otwarte:
            continue
        if z.sciana not in (*BOCZNE, "pokrywa"):
            plan.uwagi.append(("blad", z.element, T("{0}: antena musi wychodzić ścianką boczną albo pokrywą").format(z.nazwa)))
            continue
        czesc = "pokrywa" if z.sciana == "pokrywa" else "korpus"
        wew, _ = wyprowadzenia.licowania(z, plan.wnetrze.granice, p["pokrywa"] if czesc == "pokrywa" else p["sciana"])
        plan.ksztalty += gniazdo_anteny.ksztalty(p, z, wew, czesc, plan.krawedz_dna)
        if p["uszczelnienie"]:
            plan.ksztalty += gniazdo_anteny.uszczelka(z, wew)
            plan.uwagi.append(("informacja", z.element, T("{0}: szczelność daje uszczelka w kołnierzu anteny dociśnięta do gładkiego pola, a nie gwint").format(z.nazwa)))
        if czesc == "korpus":
            plan.uwagi += [(poziom, z.element, tresc) for poziom, tresc in gniazdo_anteny.uwagi(p, z, brzeg)]
            plan.uwagi += _na_prostej_sciance(plan, z, gniazdo_anteny.gladkie_pole(z), T("antenę"))
        elif p["rodzaj_pokrywy"] == "wsuwana":
            plan.uwagi.append(("blad", z.element, T("{0}: pokrywy z anteną nie da się wsunąć; wybierz pokrywę na wkręty").format(z.nazwa)))


def _na_prostej_sciance(plan, z, r, co):
    i = 0 if z.sciana[0] == "y" else 1
    od, do = _prosta_czesc(plan, z.sciana)
    if z.punkt[i] - r < od - 0.05 or z.punkt[i] + r > do + 0.05:
        yield "blad", z.element, T("{0}: kołnierz wchodzi na zaokrąglone naroże; przesuń {1} w stronę środka ścianki").format(z.nazwa, co)


def _zebra(plan):
    p, w = plan.p, plan.wnetrze
    if not p["zebra"] or radiator.na_scianach(p):
        return      # żebra radiatora zajmują całą ściankę
    if p["zebra_pelne"]:
        pancerne = p["naroza"] == "pancerne" and plan.sruby and p["polozenie_srub"] == "na_zewnatrz"
        pancerz.zebra(plan, {s: _zajete_przez_zlacza(plan, s, pancerz.PRZY_ZLACZU, wystajace=False) for s in BOCZNE}, plan.polaczenie_pokrywy.wkret if pancerne else None)
        return
    gora = w.h - 1.5 - (plan.pas - p["sciana"]) * 1.5 - (4 if p["uszczelnienie"] else 0)
    b = p["zebro_szer"] / 2
    for sciana in BOCZNE:
        i = 0 if sciana[0] == "y" else 1
        a0, a1 = (w.x0, w.x1) if i == 0 else (w.y0, w.y1)
        zakazane = [(o.dol[i] - 6, o.gora[i] + 6) for o in _wtyczki(plan, sciana)]
        if p["polozenie_srub"] == "na_zewnatrz":
            zakazane += _przeszkody_scianki(plan, sciana, i, 3.0)
        margines = 14.0 if p["narozniki_tpu"] else plan.r_wew + 2
        lico, znak = _lico(plan, sciana), SCIANY[sciana][1 - i]
        n0, n1 = sorted((lico + znak * (p["sciana"] - 0.4), lico + znak * (p["sciana"] + p["zebro_wys"])))
        for s in pozycje(a0 + margines, a1 - margines, p["zebro_rozstaw"], zakazane, b):
            prost = (s - b, n0, s + b, n1) if i == 0 else (n0, s - b, n1, s + b)
            plan.ksztalty.append(pudlo("korpus", DODAJ, *prost, -p["dno"] + plan.krawedz_dna, gora, SWIAT, T("żebro")))


def _radiator(plan):
    """Na końcu, bo żebra mają ominąć wszystko, co już stoi na ściankach i na pokrywie."""
    p = plan.p
    if radiator.na_scianach(p):
        radiator.scianki(plan, {s: _zajete_radiatorem(plan, s) for s in BOCZNE})
    if radiator.na_pokrywie(p):
        radiator.pokrywa(plan, prostokat_napisu(plan))
    if p["radiator"] != radiator.BRAK and p["radiator_wys"] > 6 * p["radiator_gr"]:
        plan.uwagi.append(("ostrzezenie", "", T("żebra radiatora są wysokie i cienkie, więc łatwo się wyłamią; pogrub je do {0:.1f} mm albo obniż").format(p["radiator_wys"] / 6)))


def _zajete_radiatorem(plan, sciana):
    i = 0 if sciana[0] == "y" else 1
    wynik = _zajete_przez_zlacza(plan, sciana, radiator.PRZY_WTYCZCE)
    # Gniazdo bez opisanej wtyczki też potrzebuje wolnego miejsca przed otworem.
    wynik += [(z.punkt[i] - r, z.punkt[i] + r) for z in plan.zlacza() if z.otwarte and z.sciana == sciana
              for r in [z.gniazdo.get("szer", z.gniazdo.get("srednica", 0.0)) / 2 + radiator.PRZY_WTYCZCE]]
    lico = _lico(plan, sciana) + SCIANY[sciana][1 - i] * plan.p["sciana"]
    # Gładki kołnierz biegnie dookoła całej obudowy. Żebra mają w niego wchodzić, a nie znikać na całej długości ścianki.
    przeszkody = [o for o in OMIJA_RADIATOR if plan.p["naroza"] != "kolnierz" or o != T("ucho śruby")]
    for k in plan.ksztalty:
        b = k.bryla()
        if k.czesc == "korpus" and k.opis in przeszkody and b.dol[1 - i] - 0.5 < lico + SCIANY[sciana][1 - i] < b.gora[1 - i] + 0.5:
            wynik.append((b.dol[i] - 1.0, b.gora[i] + 1.0))
    return wynik


def _oslony(plan):
    if not plan.p["oslony_zlaczy"]:
        return
    grupy = {}
    for z in plan.zlacza():
        if z.otwarte and z.sciana in BOCZNE and z.rodzaj not in ("przepust", "sterowanie", "dlawik", gniazdo_anteny.RODZAJ):
            grupy.setdefault((z.sciana, z.element), []).append(z)
    for zlacza in grupy.values():
        plan.ksztalty += wyprowadzenia.oslony_grupy(plan.p, zlacza, plan.wnetrze.granice, -plan.p["dno"] + plan.krawedz_dna, _prosta_czesc(plan, zlacza[0].sciana))


def _kolnierze_zlaczy(plan):
    """Pogrubienie ścianki na zewnątrz wokół złączy płytek: tam kieszeń wtyczki zostawia najcieńszą przegrodę."""
    p = plan.p
    if not p["kolnierze_zlaczy"]:
        return
    grupy = {}
    for z in plan.zlacza():
        if z.otwarte and z.sciana in BOCZNE and not z.panelowe:
            grupy.setdefault((z.sciana, z.element), []).append(z)
    for (sciana, _), zlacza in grupy.items():
        plan.ksztalty += wyprowadzenia.kolnierz_grupy(p, zlacza, plan.wnetrze.granice, -p["dno"] + plan.krawedz_dna, _gora_scianki(plan), _prosta_czesc(plan, sciana))


def _prosta_czesc(plan, sciana):
    """Zakres ścianki między zaokrąglonymi narożami."""
    w, r = plan.wnetrze, plan.p["promien"] - plan.p["sciana"]
    a0, a1 = (w.x0, w.x1) if sciana[0] == "y" else (w.y0, w.y1)
    return a0 + r, a1 - r


def _gora_scianki(plan):
    """Do tej wysokości ścianka boczna jest płaska: wyżej zaczyna się styk z pokrywą albo kołnierz uszczelki."""
    p = plan.p
    return plan.wnetrze.h - plan.szczelina - (4.0 + plan.pas - p["sciana"] if p["uszczelnienie"] else p["krawedz_styku"])


def _stopki_slupkow(plan):
    """Stożek u nasady każdego słupka stojącego na dnie: słupek pęka zwykle właśnie w tym miejscu."""
    p = plan.p
    if not p["stopki_slupkow"]:
        return
    for k in list(plan.ksztalty):
        if k.czesc != "korpus" or k.dzialanie != DODAJ or k.rodzaj != "walec" or k.opis == mocowania.TULEJA or k.bryla().dol[2] > 0:
            continue
        x, y, r = k.dane
        x, y, _ = k.uklad.punkt((x, y, 0))
        plan.ksztalty.append(walec("korpus", DODAJ, x, y, r, p["stopka_wym"], -0.2, SWIAT, "stopka", k.wlasciciel, p["stopka_wym"]))


def _uszy_montazowe(plan):
    p, w = plan.p, plan.wnetrze
    if p["uszy"] == "brak":
        return
    pary = [("y-", "y+"), ("x-", "x+")]
    para = next((q for q in pary if not set(q) & set(w.zajete)), pary[0])
    if p["naroza"] == "pancerne":
        _lapy(plan, para)
        return
    szer, dl, gr = 6.0 + p["ucho_otwor"] / 2, p["ucho_otwor"] + 9.0, max(p["dno"], 3.0)
    for sciana in para:
        i = 0 if sciana[0] == "y" else 1
        a0, a1 = (w.x0, w.x1) if i == 0 else (w.y0, w.y1)
        pozycje = [(a0 + a1) / 2] if p["uszy"] == "2" else [a0 + 0.2 * (a1 - a0), a1 - 0.2 * (a1 - a0)]
        zewn, znak = _lico(plan, sciana) + SCIANY[sciana][1 - i] * p["sciana"], SCIANY[sciana][1 - i]
        # Zwykłe uszy zostają na miejscu, żeby starsze projekty dawały tę samą bryłę; mówimy tylko, że wkrętak nie dojdzie.
        if any(a < s < b for s in pozycje for a, b in _zajete_przez_zlacza(plan, sciana, p["ucho_otwor"])):
            plan.uwagi.append(("ostrzezenie", "", T("ścianka {0}: ucho do przykręcenia wypada pod złączem i wkrętak do niego nie dojdzie").format(NAZWY_SCIAN[sciana])))
        for s in pozycje:
            _ucho(plan, i, s, zewn, znak, szer, dl, gr)


def _lapy(plan, para):
    """Łapy w stylu terenowym wychodzą zza cokołu i słupów, więc są od nich dłuższe."""
    p, w = plan.p, plan.wnetrze
    r, gr = p["ucho_otwor"] / 2, max(p["dno"], 4.0)
    slup = pancerz.wysieg(plan.polaczenie_pokrywy.wkret) + plan.pas - p["sciana"] if plan.sruby else plan.wysieg_scianki
    for sciana in para:
        i, znak = (0, SCIANY[sciana][1]) if sciana[0] == "y" else (1, SCIANY[sciana][0])
        a0, a1 = (w.x0, w.x1) if i == 0 else (w.y0, w.y1)
        # Nad łapą musi zostać miejsce na wkrętak, więc nie może stać pod wtyczką ani dławikiem.
        polowa, zajete = r + 5.0, _zajete_przez_zlacza(plan, sciana, r + 5.0 + 1.0)
        for a in [(a0 + a1) / 2] if p["uszy"] == "2" else [a0 + 0.22 * (a1 - a0), a1 - 0.22 * (a1 - a0)]:
            s = _wolna_pozycja(a, a0 + polowa, a1 - polowa, zajete)
            if s is None:
                plan.uwagi.append(("ostrzezenie", "", T("ścianka {0}: złącza nie zostawiają miejsca na łapę do przykręcenia").format(NAZWY_SCIAN[sciana])))
                continue
            zajete = zajete + [(s - 2 * polowa - 1, s + 2 * polowa + 1)]
            plan.ksztalty += pancerz.ucho_montazowe(plan, i == 0, s, _lico(plan, sciana) + znak * p["sciana"], znak, slup + 2 * r + 7.0, polowa, gr)


def _ucho(plan, i, s, lico, znak, szer, dl, gr):
    p = plan.p
    srodek = (s, lico + znak * dl / 2 + znak * 1.0)
    oparcie = (s, lico - znak * 1.0)
    if i == 1:
        srodek, oparcie = srodek[::-1], oparcie[::-1]
    z0 = -p["dno"]
    plan.ksztalty.append(otoczka("korpus", DODAJ, srodek, szer * 0.75, oparcie, szer, z0, z0 + gr, SWIAT, T("ucho montażowe")))
    plan.ksztalty.append(walec("korpus", OTWOR, *srodek, p["ucho_otwor"] / 2, z0 - 1, z0 + gr + 1, SWIAT, T("otwór ucha")))
    if abs(srodek[1 - i] - lico) < p["ucho_otwor"] / 2 + 2:
        plan.uwagi.append(("ostrzezenie", "", T("otwór ucha montażowego jest za blisko ścianki")))


# ------------------------------------------------------------------ uszczelka

def os_uszczelki(plan):
    """(x0, y0, x1, y1, r) osi uszczelki."""
    w = plan.wnetrze
    c = plan.os_rowka
    return w.x0 - c, w.y0 - c, w.x1 + c, w.y1 + c, plan.r_wew + c


def _ocen_uszczelke(plan):
    p = plan.p
    if not p["uszczelnienie"]:
        return
    if p["rodzaj_pokrywy"] == "wkrety" and p["polozenie_srub"] == "wewnatrz" and not p.get("podkladki_pod_lbami"):
        plan.uwagi.append(("blad", "", T("śruby stoją wewnątrz obwodu uszczelki i przebijają strefę suchą; ustaw śruby na zewnątrz")))
    x0, y0, x1, y1, r = os_uszczelki(plan)
    rozstaw = najwiekszy_rozstaw(plan.sruby)
    wkret = plan.projekt["wkrety"].get(p["wkret_pokrywy"], {"srednica": 3.0})
    plan.ocena_uszczelki = o = uszczelka.ocen(p, x1 - x0, y1 - y0, r, len(plan.sruby), rozstaw, wkret["srednica"], plan.pas + 4)
    plan.uwagi += [(poziom, "", tresc) for poziom, tresc in o.uwagi]


def najwiekszy_rozstaw(sruby):
    """Największy odstęp sąsiednich śrub liczony po obwodzie."""
    if len(sruby) < 2:
        return 0.0
    cx, cy = sum(s[0] for s in sruby) / len(sruby), sum(s[1] for s in sruby) / len(sruby)
    kolejne = sorted(sruby, key=lambda s: math.atan2(s[1] - cy, s[0] - cx))
    return max(math.dist(a, b) for a, b in zip(kolejne, kolejne[1:] + kolejne[:1]))

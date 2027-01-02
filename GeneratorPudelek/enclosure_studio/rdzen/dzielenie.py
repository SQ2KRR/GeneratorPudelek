"""Radiostacja szersza niż stół drukarki: gdzie ją przeciąć i czym potem skręcić.

Liczba kawałków wynika z pola druku wybranej drukarki.

Profil i szuflada dostają przy spoinie grzbiet ze śrubami M3×10 w poprzek.
Panele i uszczelki klei się na skos 45°, który drukuje się bez podpór, a klej
ma na nim więcej miejsca niż na prostym styku. Spoiny panelu i profilu
mijają się, więc panel spina profil, a profil panel.
"""

import math
from dataclasses import dataclass

from . import drukarka, pietra, wkrety
from .ksztalty import DODAJ, OTWOR, pudlo, walec
from .przestrzen import SWIAT, Uklad
from enclosure_studio.jezyk import T

KOLNIERZ = 11.5                    # tyle wystaje z boku kołnierz ze śrubami
SRUBA = "sruba_m3x10"
POD_LBEM, ZA_SPOINA = 3.5, 8.0     # tworzywo pod łbem i grubość strony, w której siedzi gwint
GNIAZDO, WYS = 3.0, 9.0            # głębokość gniazda łba i wysokość grzbietu
ZA_CIECIE = 0.3                    # przelot kończy się tuż za spoiną: dno otworu leżące dokładnie na niej psuło siatkę po cięciu
ROZSTAW, OD_KONCA = 45.0, 24.0
DOJSCIE = 28.0                     # bez żeber po stronie łbów, żeby wszedł krótszy koniec klucza imbusowego
ODSTEP_SPOIN = 16.0                # tyle spoina profilu omija śruby i spoiny paneli
OPIS, OPIS_SRUBY = T("grzbiet spoiny"), T("śruba spoiny")
W_POPRZEK = Uklad(((0, 0, 1), (1, 0, 0), (0, 1, 0)))      # rysunek (y, z) ciągnięty wzdłuż x


@dataclass(frozen=True)
class Ciecie:
    """Płaszczyzna cięcia we współrzędnych radiostacji; część zostaje po obu jej stronach."""

    punkt: tuple
    normalna: tuple


def wlaczone(p):
    return p["ksztalt"] == "radiowa" and p["radio_podzial"]


def _stol(wym):
    return drukarka.pole(wym.p).dluzszy


def _szerokosc(wym):
    return wym.w + 2 * (wym.scianka + KOLNIERZ)


def za_szeroka(wym):
    return _szerokosc(wym) > _stol(wym)


def _rowne_miejsca(wym):
    """[(środek, o ile wolno odjechać)] spoin, które dzielą całą szerokość na równe kawałki nie większe niż stół."""
    ile = math.ceil(_szerokosc(wym) / _stol(wym) - 1e-9)
    kawalek = _szerokosc(wym) / ile
    # Przy trzech kawałkach środkowy traci z obu stron, więc każdej spoinie zostaje połowa zapasu.
    zapas = (_stol(wym) - kawalek) / (1 if ile == 2 else 2)
    return [(kawalek * i - wym.scianka - KOLNIERZ, zapas) for i in range(1, ile)]


def spoiny_profilu(wym, spoiny_paneli):
    """Najbliżej równego podziału, ale z dala od śrub panelu przedniego i od jego spoin."""
    panel = wym.panele["przod"]
    zajete = [panel.uklad.punkt((x, y, 0.0))[0] for x, y in panel.plan.sruby] + list(spoiny_paneli)
    wynik = []
    for srodek, zapas in _rowne_miejsca(wym):
        proby = [srodek + znak * k for k in range(0, int(min(zapas, 59)) + 1) for znak in (1, -1)]
        wynik.append(max(proby, key=lambda x: (min(min(abs(x - q) for q in zajete), ODSTEP_SPOIN), -abs(x - srodek))))
    return tuple(wynik)


def spoiny_przodu(wym):
    """Między elementami panelu, tak żeby każdy kawałek zmieścił się na stole."""
    od, do = -wym.scianka - 11.5, wym.w + wym.scianka + 11.5
    # Spoina idzie skosem w głąb i w lewo, więc wysoki słupek po jej lewej stronie musi stać o swoją długość dalej.
    pola = _pola_elementow(wym.panele["przod"], skos=True)
    wolne = [(a, b) for a, b in _przerwy(pola, od, do) if b - a > 0.8]
    wynik, poczatek, stol = [], od, _stol(wym)
    while do - poczatek > stol:
        # Najdalsza przerwa, przy której bieżący kawałek jeszcze mieści się na stole, ale reszta też ma szansę.
        pasuja = [(a + b) / 2 for a, b in wolne if poczatek + 30.0 < (a + b) / 2 <= poczatek + stol - 3.0]
        if not pasuja:
            return None
        ostatnie = [x for x in pasuja if do - x <= stol - 3.0]
        poczatek = min(ostatnie) if ostatnie else max(pasuja)
        wynik.append(poczatek)
    return wynik


def _pola_elementow(panel, skos=False):
    """[(od, do)] w poprzek radiostacji: słupki, wieńce i otwory elementów. Sama płytka wisi za panelem, więc spoina może biec pod jej brzegiem."""
    wynik, lico = [], panel.plan.wnetrze.h + panel.plan.p["pokrywa"]
    for ident in panel.elementy:
        bryly = [k.bryla() for k in panel.plan.ksztalty if k.wlasciciel == ident and k.czesc == "pokrywa"]
        # Powietrze przed licem, które tylko usuwa żebra, nie jest częścią panelu i spoinie nie przeszkadza.
        x = [panel.uklad.punkt(n) for b in bryly if b.dol[2] < lico - 0.01 for n in b.naroza()]
        if x:
            wynik.append((min(q[0] for q in x), max(q[0] + (max(q[1], 0.0) if skos else 0.0) for q in x)))
    return sorted(wynik)


def _przerwy(pola, od, do):
    koniec = od
    for a, b in pola:
        if a > koniec:
            yield koniec, a
        koniec = max(koniec, b)
    yield koniec, do


def bez_zebra(wym, srodek, na_gorze):
    """Czy żebro na górze stałoby na grzbiecie albo na drodze klucza."""
    return na_gorze and any(x - POD_LBEM - GNIAZDO - DOJSCIE < srodek < x + ZA_SPOINA + 2.0 for x in wym.spoiny)


def zbuduj(plan, wym):
    """Grzbiety, śruby i płaszczyzny cięć; bez podziału nie robi nic."""
    plan.ciecia = {}
    if not wlaczone(plan.p) or not za_szeroka(wym):
        return
    przod = spoiny_przodu(wym) or []      # bez wolnego pasa panel zostaje w całości, a ostrzega o tym moduł drukarki
    for x in wym.spoiny:
        _grzbiet_profilu(plan, wym, x)
    plan.ciecia["korpus"] = [_w_poprzek(x) for x in wym.spoiny]
    for x in przod:
        plan.ciecia.setdefault("pokrywa_przod", []).append(Ciecie((x, -wym.czola / 2, 0.0), (1.0, 1.0, 0.0)))
    if not wym.plecy:
        plan.ciecia["pokrywa_tyl"] = [Ciecie((x, wym.yz - wym.gr_tylu / 2, 0.0), (1.0, -1.0, 0.0)) for x in _spoiny_tylu(wym)]
        plan.ciecia["uszczelka_tyl"] = [Ciecie((x, wym.dl, 0.0), (1.0, 1.0, 0.0)) for x, _ in _rowne_miejsca(wym)]
    plan.ciecia["uszczelka_przod"] = [Ciecie((x, 0.0, 0.0), (1.0, 1.0, 0.0)) for x, _ in _rowne_miejsca(wym)]
    for q in wym.pietra:
        _szuflada(plan, wym, q)
    _rekojesc_palaka(plan, wym)


def _w_poprzek(x):
    return Ciecie((x, 0.0, 0.0), (1.0, 0.0, 0.0))


def _rekojesc_palaka(plan, wym):
    """Obie połówki rękojeści ściska pręt gwintowany, który i tak przez nią przechodzi, więc wystarczy prosty styk."""
    zakres = [v for k in plan.ksztalty if k.czesc == "chwyt_palaka" and k.dzialanie == DODAJ for v in (k.bryla().dol[0], k.bryla().gora[0])]
    if not zakres:
        return
    od, do = min(zakres), max(zakres)
    ile = math.ceil((do - od) / drukarka.pole(plan.p).przekatna)
    if ile > 1:
        plan.ciecia["chwyt_palaka"] = [_w_poprzek(od + (do - od) * i / ile) for i in range(1, ile)]


def _spoiny_tylu(wym):
    pola = _pola_elementow(wym.panele["tyl"])
    panel = wym.panele["tyl"]
    sruby = [panel.uklad.punkt((x, y, 0.0))[0] for x, y in panel.plan.sruby]
    srodki = [x for a, b in _przerwy(pola, 0.0, wym.w) for x in ((a + b) / 2, a + 4.0, b - 4.0) if b - a > 7.0]
    wynik = []
    for srodek, zapas in _rowne_miejsca(wym):
        dobre = [x for x in srodki if abs(x - srodek) < zapas and min(abs(x - s) for s in sruby) > 8.0]
        wynik.append(min(dobre or [srodek], key=lambda x: (min(abs(x - s) for s in wym.spoiny) < ODSTEP_SPOIN, abs(x - srodek))))
    return wynik


def _grzbiet_profilu(plan, wym, x):
    """Biegnie przez całą długość profilu, więc w druku jest pionowy i nie potrzebuje podpór."""
    s, h, lewo = wym.scianka, wym.h, POD_LBEM + GNIAZDO
    for z0, z1, os in ((h + s - 0.4, h + s + WYS, h + s + WYS / 2), (-s - WYS, -s + 0.4, -s - WYS / 2)):
        plan.ksztalty.append(pudlo("korpus", DODAJ, x - lewo, 0.0, x + ZA_SPOINA, wym.dl, z0, z1, SWIAT, OPIS))
        for y in _rowno(OD_KONCA, wym.dl - OD_KONCA):
            plan.ksztalty += _sruba(plan, x, y, os, SWIAT)


def _szuflada(plan, wym, q):
    """Spoina szuflady omija płytki, a grzbiet stoi na jej dnie. Dwa kawałki starczają, dopóki stół ma choć połowę jej szerokości."""
    if q.szer + 2 * wym.skrzydlo <= _stol(wym):
        return
    wkret = plan.projekt["wkrety"][SRUBA]
    pola = sorted((b[0][0], b[1][0]) for u in q.plan.umieszczone.values() for bryly in ([q.lokalnie(b) for b in u.bryly],) for b in bryly)
    lewo, prawo = POD_LBEM + GNIAZDO + 1.0, ZA_SPOINA + 1.0
    najdalej = _stol(wym) - wym.skrzydlo
    wolne = [(a + lewo, b - prawo) for a, b in _przerwy(_scal(pola), q.scianka, q.szer - q.scianka) if b - a > lewo + prawo]
    mozliwe = [(max(a, q.szer - najdalej), min(b, najdalej)) for a, b in wolne]
    mozliwe = [(a, b) for a, b in mozliwe if a <= b]
    if not mozliwe:
        plan.uwagi.append(("ostrzezenie", "", T("{0}: nie ma na niej wolnego pasa na spoinę; drukuj ją na większym stole").format(pietra.opis(plan.projekt, q.nr))))
        return
    x = min((min(max(q.szer / 2, a), b) for a, b in mozliwe), key=lambda v: abs(v - q.szer / 2))
    wys = max(WYS, wkret["srednica_lba"] + 2.0)
    q.pudlo(DODAJ, x - lewo + 1.0, 0.0, q.dno - 0.3, x + prawo - 1.0, q.gl - q.scianka, q.dno + wys, OPIS)
    for y in _rowno(12.0, q.gl - 12.0):
        q.dodaj(*_sruba(plan, x, y, q.dno + wys / 2, q.uklad))
    srodek = [a + b for a, b in zip(q.uklad.punkt((x, 0.0, 0.0)), q.przesuniecie)]
    plan.ciecia[f"szuflada_{q.nr}"] = [Ciecie(tuple(srodek), (1.0, 0.0, 0.0)), *_odciete_listwy(wym, q, max(x, q.szer - x) + wym.skrzydlo)]


def _odciete_listwy(wym, q, szer):
    """Skrzydła szuflady sięgają od panelu do panelu. Na krótkim stole ich końce zostają osobnymi listwami, które i tak tylko trzymają odstęp."""
    if drukarka.pole(wym.p).miesci(szer, wym.dl, 0.0):
        return []
    poczatek = [a + b for a, b in zip(q.uklad.punkt((0.0, 0.0, 0.0)), q.przesuniecie)]
    return [Ciecie((poczatek[0], poczatek[1] + y, poczatek[2]), (0.0, 1.0, 0.0)) for y in (-ZA_CIECIE, q.gl + ZA_CIECIE)]


def _scal(pola):
    wynik = []
    for a, b in pola:
        if wynik and a <= wynik[-1][1]:
            wynik[-1] = wynik[-1][0], max(wynik[-1][1], b)
        else:
            wynik.append((a, b))
    return wynik


def _rowno(od, do):
    ile = max(round((do - od) / ROZSTAW), 1)
    return [od + (do - od) * k / ile for k in range(ile + 1)]


def _sruba(plan, x, y, z, uklad):
    """Łeb chowa się z lewej, a gwint formuje się w prawej połowie."""
    wkret, luz = plan.projekt["wkrety"][SRUBA], plan.p["kompensacja_otworow"]
    plan.wkrety_szuflady.append(wkret)
    u, koniec = uklad.zloz(W_POPRZEK), x + wkret["dlugosc"] - POD_LBEM + wkrety.ZAPAS_CZUBKA
    return [walec("korpus", OTWOR, y, z, wkrety.srednica_otworu(wkret, luz) / 2, x - 0.5, koniec, u, OPIS_SRUBY),
            walec("korpus", OTWOR, y, z, wkret["przelot"] / 2, x - POD_LBEM - 1.0, x + ZA_CIECIE, u, OPIS_SRUBY),
            walec("korpus", OTWOR, y, z, wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA, x - POD_LBEM - GNIAZDO - 1.0, x - POD_LBEM, u, OPIS_SRUBY)]


def kroki(plan):
    """[(tytuł, opis)] sklejania i skręcania, które trzeba zrobić przed całą resztą montażu."""
    if not getattr(plan, "ciecia", None):
        return []
    wynik = [(T("Skręć i sklej profil z dwóch połówek"), T("Przyłóż połówki na sucho i sprawdź, czy krawędzie się schodzą. Posmaruj styk klejem do tego tworzywa, skręć śrubami M3×10 w obu grzbietach i zostaw na płaskim stole do wyschnięcia.")),
             (T("Sklej panel z kawałków"), T("Styki są ścięte na skos. Połóż kawałki licem na płaskiej szybie przez folię, posmaruj skosy klejem i dociśnij z boków. Do profilu przykręć panel dopiero po wyschnięciu."))]
    if any(k.startswith("szuflada") for k in plan.ciecia):
        wynik.append((T("Skręć szufladę z dwóch połówek"), T("Śrubami M3×10 w grzbiecie na jej dnie.")))
    if any(len({c.normalna for c in ciecia}) > 1 for k, ciecia in plan.ciecia.items() if k.startswith("szuflada")):
        wynik.append((T("Dołóż listwy szuflady"), T("Krótkie listwy wsuń w prowadnice profilu przed szufladą i za nią. Opierają się o panele i nie pozwalają jej się przesuwać.")))
    if any(k.startswith("uszczelka") for k in plan.ciecia):
        wynik.append((T("Sklej końce uszczelki"), T("Klejem do TPU albo cyjanoakrylem, na skosie. Spoinę ułóż na prostym odcinku, z dala od naroża.")))
    return wynik

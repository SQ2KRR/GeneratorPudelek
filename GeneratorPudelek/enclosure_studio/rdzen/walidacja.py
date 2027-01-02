"""Kontrola projektu: braki, zderzenia, przewody, dostęp do śrub i ścieżka montażu."""

import math
import re
from dataclasses import dataclass, replace
from itertools import combinations

from . import biblioteka, dekielek, drukarka, montaz, na_wprost, pietra, przewody, radiator, rura_boki, sterowanie, styk, uszczelka_zlacza, uzytecznosc, wyprowadzenia, zasilanie
from .ksztalty import DODAJ, NA_ZEWNATRZ, OS
from .umieszczenie import ZARYS
from .przestrzen import NAZWY_SCIAN, iloczyn, obejmij, pudlo_swiata, suma, zderzenie
from .wnetrze import BOCZNE, LISTWA_GR, LUZ_LISTWY, nad_soba, sciany_zderzenia
from enclosure_studio.jezyk import T, znak

BLAD, OSTRZEZENIE, INFORMACJA = "blad", "ostrzezenie", "informacja"
NAJDALEJ_DO_NAKRETKI = 80.0      # tak głęboko w wąskiej rurze da się jeszcze pracować palcami
KOLEJNOSC = {BLAD: 0, OSTRZEZENIE: 1, INFORMACJA: 2}


@dataclass(frozen=True)
class Uwaga:
    poziom: str
    element: str      # identyfikator elementu albo ""
    tresc: str
    kod: str = ""


def do_pokazania(tresc):
    """Znak dziesiętny języka sesji i wielka litera na początku; kody obliczeń nie muszą o tym pamiętać."""
    tresc = re.sub(r"(?<=\d)\.(?=\d)", znak(), tresc)
    return tresc[:1].upper() + tresc[1:]


class Raport:
    def __init__(self, uwagi):
        # Trzy takie same potencjometry dają tę samą informację; wystarczy ją przeczytać raz. Błędy i ostrzeżenia zostają przy swoich elementach.
        jedyne = {}
        for u in (replace(u, tresc=do_pokazania(u.tresc)) for u in uwagi):
            jedyne.setdefault((u.poziom, u.tresc) if u.poziom == INFORMACJA else u, u)
        self.uwagi = sorted(jedyne.values(), key=lambda u: KOLEJNOSC[u.poziom])

    def _z(self, poziom):
        return [u for u in self.uwagi if u.poziom == poziom]

    @property
    def bledy(self):
        return self._z(BLAD)

    @property
    def ostrzezenia(self):
        return self._z(OSTRZEZENIE)

    @property
    def niepotwierdzone(self):
        return [u for u in self.uwagi if u.kod == "niepotwierdzony"]

    @property
    def mozna_wykonac(self):
        """Eksport próbny: geometria pełna i bez zderzeń, wymiary mogą być szacunkiem."""
        return not self.bledy

    @property
    def mozna_zakonczyc(self):
        """Eksport końcowy wymaga jeszcze potwierdzenia wymiarów wpływających na pasowanie."""
        return self.mozna_wykonac and not self.niepotwierdzone


def braki(projekt):
    """Elementy bez kompletu wymiarów: nie da się ich nawet ustawić."""
    wynik = []
    for e in projekt["elementy"]:
        d = projekt["definicje"][e["typ"]]
        for nazwa in biblioteka.brakujace(d, e["wymiary"]):
            opis = d["wymiary"][nazwa]["opis"]
            wynik.append(Uwaga(BLAD, e["id"], T("{0}: brak wymiaru „{1}”").format(e['nazwa'], opis), "brak"))
    return wynik


def _sprawdz_szafke(plan):
    """Każda szuflada przechodzi zwykłą kontrolę pudełka, a szafka dokłada to, co widać dopiero w całości."""
    uwagi = [Uwaga(poziom, ident, tresc) for poziom, ident, tresc in plan.uwagi]
    for q in plan.szafka.pietra:
        uwagi += [replace(u, tresc=T("Szuflada {0}: {1}").format(q.nr, u.tresc)) for u in sprawdz(q.plan).uwagi]
    for q in plan.szafka.panele.values() if plan.szafka.radio else ():
        uwagi += [replace(u, tresc=f"{pietra.PANELE[q.nazwa]}: {u.tresc}") for u in sprawdz(q.plan).uwagi]
    if plan.szafka.radio:
        uwagi += [Uwaga(poziom, "", tresc) for poziom, tresc in drukarka.uwagi(plan)]
    return Raport(uwagi + list(_gabaryty(plan)) + list((_faktury if plan.szafka.radio else _bez_faktur)(plan)))


def sprawdz(plan):
    if plan.szafka:
        return _sprawdz_szafke(plan)
    uwagi = [Uwaga(poziom, ident, _z_nazwa(plan, ident, tresc)) for poziom, ident, tresc in plan.uwagi]
    for kontrola in _KONTROLE_RURY if plan.rura else (_niepotwierdzone, _zakresy, _zderzenia_elementow, _galki_obok_siebie, _przed_panelem, _przy_sciankach, _mocowania_z_elementami, _wkrety,
                     _strefy_anten, _przewody, _montaz, _wkladanie, _kolejnosc, _wtyczki, _uzytecznosc, _przez_dlawik, _zasilanie, _gabaryty, _faktury, _radiator):
        uwagi += kontrola(plan)
    return Raport(uwagi)


def _w_rurze(plan):
    """Rogi elementów muszą się mieścić w kole, a nie w prostokącie opisanym na nim."""
    rura = plan.rura
    for u in plan.umieszczone.values():
        if any(z.panelowe for z in u.zlacza):
            continue
        for b in u.wewnetrzne():
            wystaje = max(math.hypot(y - rura.y, z - rura.z) for y in (b.dol[1], b.gora[1]) for z in (b.dol[2], b.gora[2])) - rura.r
            koncami = max(rura.x0 - b.dol[0], b.gora[0] - rura.x1)
            if wystaje > 0.05 or koncami > 0.05:
                miekka = b.rola == "przewody"
                czesc = T("ściankę rury") if wystaje > 0.05 else "dekielek"
                yield Uwaga(OSTRZEZENIE if miekka else BLAD, u.id, T("{0}: {1} wchodzi w {2} o {3:.1f} mm").format(u.e['nazwa'], b.nazwa, czesc, max(wystaje, koncami)), "sciana")
                break


def _elementy_boku(plan):
    """Przycisk na boku wchodzi do środka rury, więc szuflada może się wsunąć tylko przed jego założeniem."""
    for q in plan.rura.pola:
        if q.element and plan.p["rura_wnetrze"] != "pusta" and rura_boki.zaslania(plan, plan.umieszczone[q.element]):
            yield Uwaga(INFORMACJA, q.element, T("{0}: załóż po wsunięciu elektroniki, a zdejmij przed jej wyjęciem, bo stoi na jej drodze").format(plan.umieszczone[q.element].e['nazwa']), "montaz")
        blizej = min(q.x - plan.rura.x0, plan.rura.x1 - q.x) if q.element else 0.0
        if blizej > NAJDALEJ_DO_NAKRETKI:
            yield Uwaga(OSTRZEZENIE, q.element, T("{0}: jest {1:.0f} mm od końca rury i trudno będzie dokręcić od środka nakrętkę; przesuń go bliżej dekielka").format(plan.umieszczone[q.element].e['nazwa'], blizej), "montaz")


def _z_nazwa(plan, ident, tresc):
    if not ident:
        return tresc
    nazwa = plan.umieszczone[ident].e["nazwa"]
    return tresc if tresc.lower().startswith(nazwa.lower()) else f"{nazwa}: {tresc}"


def _niepotwierdzone(plan):
    for u in plan.umieszczone.values():
        d = u.postac.definicja
        for nazwa in biblioteka.niepewne(d, u.e["wymiary"], u.e["zlacza"]):
            w = d["wymiary"][nazwa]
            zrodlo = biblioteka.ZRODLA[biblioteka.zrodlo_wymiaru(d, u.e["wymiary"], nazwa)]
            yield Uwaga(OSTRZEZENIE, u.id, T("{0}: „{1}” = {2:g} mm to {3}; zmierz i potwierdź").format(u.e['nazwa'], w['opis'], u.postac.w[nazwa], zrodlo), "niepotwierdzony")


def _zakresy(plan):
    """Wymiary, poza którymi drukowana część podzespołu przestaje pasować."""
    for u in plan.umieszczone.values():
        for nazwa, w in u.postac.definicja["wymiary"].items():
            od, do = w.get("zakres", (-math.inf, math.inf))
            if not od <= u.postac.w[nazwa] <= do:
                yield Uwaga(BLAD, u.id, T("{0}: „{1}” = {2:g} mm, a może być od {3:g} do {4:g} mm").format(u.e['nazwa'], w['opis'], u.postac.w[nazwa], od, do), "zakres")


def _polaczone_przez_dlawik(plan):
    """{(płytka, dławik)} z osiami na wprost: tam przewód dławika ma wchodzić w gniazdo, więc to nie zderzenie."""
    return {(g.element, d.element) for g, d in na_wprost.pary(plan.zlacza()) if na_wprost.na_osi(g, d)}


def _zderzenia_elementow(plan):
    odstep, polaczone = plan.p["odstep_elementow"], _polaczone_przez_dlawik(plan)
    for a, b in combinations(plan.umieszczone.values(), 2):
        sztywne = _pierwsze_zderzenie(a.sztywne(), b.sztywne(), 0.0)
        if sztywne:
            yield Uwaga(BLAD, a.id, T("zderzenie: {0} ({1}) i {2} ({3})").format(a.e['nazwa'], sztywne[0].nazwa, b.e['nazwa'], sztywne[1].nazwa), "zderzenie")
            continue
        razem = (a.id, b.id) in polaczone or (b.id, a.id) in polaczone
        przewody_ = None if razem else _pierwsze_zderzenie(a.wewnetrzne(), b.wewnetrzne(), 0.0)
        if przewody_:
            miekkie = all(x.rola == "przewody" for x in przewody_)
            poziom = INFORMACJA if miekkie else OSTRZEZENIE
            yield Uwaga(poziom, a.id, T("przewody: {0} ({1}) zachodzą na {2} ({3})").format(a.e['nazwa'], przewody_[0].nazwa, b.e['nazwa'], przewody_[1].nazwa), "przewody")
        elif _pierwsze_zderzenie(a.sztywne(), b.sztywne(), odstep):
            yield Uwaga(INFORMACJA, a.id, T("{0} i {1} są bliżej niż {2:g} mm").format(a.e['nazwa'], b.e['nazwa'], odstep))


def _galki_obok_siebie(plan):
    """Duża gałka zahacza o oś albo gałkę sąsiada, choć same korpusy za ścianką mają dość miejsca."""
    osie = [(k, max([k.dane[2]] + [abs(g.granice_lokalne()[0][0]) for g in plan.ksztalty if g.wlasciciel == k.wlasciciel and g.dzialanie == DODAJ and g.czesc.startswith(("galka_", "opona_", "kolnierz_galki_"))])) for k in plan.ksztalty if k.dzialanie == OS]
    for (a, ra), (b, rb) in combinations(osie, 2):
        kierunek = a.uklad.wektor((0, 0, 1))
        if iloczyn(kierunek, b.uklad.wektor((0, 0, 1))) < 0.99:
            continue
        brak = ra + rb - math.dist(a.uklad.przesuniecie, b.uklad.przesuniecie)
        if brak > 0.05:
            nazwy = [plan.umieszczone[k.wlasciciel].e["nazwa"] for k in (a, b)]
            yield Uwaga(BLAD, a.wlasciciel, T("{0} i {1}: gałka jednego zahacza o drugi; rozsuń je o {2:.0f} mm albo weź mniejszą gałkę").format(*nazwy, math.ceil(brak + 1.0)), "zderzenie")


def _przed_panelem(plan):
    """Czoło miernika albo klawiatura leży na zewnątrz, więc kontrola wnętrza nie zobaczy, że zasłania sąsiada."""
    for u in plan.umieszczone.values():
        for b in (b for b in u.bryly if b.rola == "na_panelu"):
            for v in (v for v in plan.umieszczone.values() if v.id != u.id):
                if any(c.rola == "na_panelu" and zderzenie(b, c) for c in v.bryly) and u.id > v.id or any(_zaslania(b, z) for z in v.zlacza if z.otwarte and z.sciana == "pokrywa" and z.rodzaj == "sterowanie"):
                    yield Uwaga(BLAD, u.id, T("{0} ({1}) zachodzi na {2}; rozsuń je na panelu").format(u.e['nazwa'], b.nazwa, v.e['nazwa']), "zderzenie")


def _zaslania(b, z):
    """Czy koło gałki albo prostokąt gniazda wchodzi pod płaską część leżącą na panelu."""
    a = sterowanie.polowy(z)
    if "srednica" in z.gniazdo and abs(a[0] - a[1]) < 0.1:
        najblizej = [min(max(z.punkt[i], b.dol[i]), b.gora[i]) for i in range(2)]
        return math.dist(najblizej, z.punkt[:2]) < a[0] - 0.2
    return all(z.punkt[i] - a[i] < b.gora[i] - 0.2 and z.punkt[i] + a[i] > b.dol[i] + 0.2 for i in range(2))


def _pierwsze_zderzenie(a, b, luz):
    return next(((x, y) for x in a for y in b if zderzenie(x, y, luz)), None)


def _przy_sciankach(plan):
    """Obwiednia nie może wchodzić w ścianki ani być dociskana pokrywą."""
    for u in plan.umieszczone.values():
        for nazwa, sciana in sciany_zderzenia(plan.wnetrze).items():
            trafiona = next((b for b in u.wewnetrzne() if b.rola != ZARYS and zderzenie(b, sciana)), None)
            if not trafiona:
                continue
            miekka = trafiona.rola == "przewody"
            opis = T("przewody są ściskane przez") if miekka else T("{0} wchodzi w").format(trafiona.nazwa)
            czesc = {"dno": T("dno"), "pokrywa": T("pokrywę")}.get(nazwa) or T("ściankę {0}").format(NAZWY_SCIAN[nazwa])
            yield Uwaga(BLAD, u.id, f"{u.e['nazwa']}: {opis} {czesc}", "sciana")
        if styk.z_listwa(plan.p):
            yield from _przy_listwie(plan, u)
        if plan.p["pachwiny_dna"]:
            yield from _przy_pachwinie(plan, u)


def _przy_pachwinie(plan, u):
    """Pachwina jest skosem 45°, więc element niski musi stać dalej od ścianki niż wysoki."""
    w = plan.wnetrze
    for b in u.wewnetrzne():
        do_scianki = min(b.dol[0] - w.x0, b.dol[1] - w.y0, w.x1 - b.gora[0], w.y1 - b.gora[1])
        if b.rola not in ("przewody", "rezerwa", ZARYS) and b.dol[2] + do_scianki < plan.p["pachwina_wym"] - 0.05:
            yield Uwaga(BLAD, u.id, T("{0}: {1} zahacza o pachwinę przy dnie; zmniejsz ją albo podnieś element").format(u.e['nazwa'], b.nazwa), "mocowanie")
            return


def _przy_listwie(plan, u):
    w, m = plan.wnetrze, LISTWA_GR + LUZ_LISTWY
    for b in u.wewnetrzne():
        if b.gora[2] <= w.h - plan.p["zakladka"]:
            continue
        if b.dol[0] < w.x0 + m or b.dol[1] < w.y0 + m or b.gora[0] > w.x1 - m or b.gora[1] > w.y1 - m:
            yield Uwaga(BLAD, u.id, T("{0}: {1} zderza się z listwą usztywniającą pokrywę").format(u.e['nazwa'], b.nazwa), "listwa")
            return


def _mocowania_z_elementami(plan):
    bryly = [b for u in plan.umieszczone.values() for b in u.wewnetrzne() if b.rola != ZARYS]
    konstrukcja = [k for k in plan.ksztalty if k.dzialanie == DODAJ
                   and k.opis not in (*NA_ZEWNATRZ, *dekielek.NA_KONCACH, *POZA_KONTROLA_RURY, "szybka", "ramka szybki", "uszczelka szybki", "korek", "kołnierz zatyczki", "podkładka dławika", *NA_MIARE_GLOSNIKA) and not k.czesc.startswith("uszczelka_")]
    widziane, polaczone = set(), _polaczone_przez_dlawik(plan)
    for k in konstrukcja:
        kb = k.bryla().powiekszona(-0.05)
        for b in bryly:
            klucz = (k.opis, k.wlasciciel, b.wlasciciel)
            if klucz in widziane or not zderzenie(kb, b) or _we_wcieciu(plan, k, b) or _zamierzone(k, b) or _obok_walca(k, b) or b.rola == "przewody" and (k.wlasciciel, b.wlasciciel) in polaczone:
                continue
            widziane.add(klucz)
            miekkie = b.rola == "przewody"
            zdarzenie = T("zahaczają o część") if miekkie else T("zderza się z częścią")
            yield Uwaga(OSTRZEZENIE if miekkie else BLAD, b.wlasciciel,
                        f"{plan.umieszczone[b.wlasciciel].e['nazwa']}: {b.nazwa} {zdarzenie} „{k.opis}”", "mocowanie")


# Wieniec i pierścień są okrągłe i obejmują głośnik, a ich prostopadłościany zawsze by na niego zachodziły; zderzenia pilnuje kontrola brył.
NA_MIARE_GLOSNIKA = (T("wieniec głośnika"), T("słupek głośnika"), T("pierścień głośnika"))
# Skosy szyn sprawdza osobna kontrola wsuwania, bo ich prostopadłościan jest dwa razy większy od samego trójkąta.
POZA_KONTROLA_RURY = (T("pole na boku"), T("skos szyny"), "uchwyt", T("podstawa uchwytu"))


def _we_wcieciu(plan, k, b):
    """Szuflada ma wycięcie na tył złącza dekielka, a sam prostopadłościan szuflady o nim nie wie."""
    if k.opis != "szuflada" or not plan.rura or not plan.rura.szuflada:
        return False
    q = plan.rura.szuflada
    od, do = max(b.dol[0], q.x0), min(b.gora[0], q.x1)
    return any(x0 <= od and do <= x1 and y0 <= b.dol[1] and b.gora[1] <= y1 for x0, y0, x1, y1 in q.wciecia)


def _obok_walca(k, b):
    """Pudło otaczające okrągły słupek ma rogi, których sam słupek nie ma."""
    os = k.uklad.wektor((0, 0, 1))
    if k.rodzaj != "walec" or abs(os[2]) < 0.99 or b.ksztalt != "pudlo" or not b.uklad.prosty:
        return False
    x, y, r = k.dane
    x, y, _ = k.uklad.punkt((x, y, 0))
    dx, dy = max(b.dol[0] - x, x - b.gora[0], 0), max(b.dol[1] - y, y - b.gora[1], 0)
    return math.hypot(dx, dy) >= r + k.rozszerzenie - 0.05


# Część opisów kształtów jest tłumaczona, a część nie, więc liczą się obie postacie.
WLASNE_NA_STYK = {uszczelka_zlacza.OPIS_WNEKI, *(q for opis in ("zaczep", "zatrzask", "słupek", "prowadnica pionowa", "światłowód", "tulejka", "tuleja dławika", "mufa anteny", "podpora mufy", "tabliczka", "tuleja śruby") for q in (opis, T(opis)))}


def _zamierzone(k, b):
    """Zaczep celowo zachodzi nad płytkę, a słupek podcięty przy ramce jej nie dotyka."""
    if b.rola == "rezerwa" and k.opis == "stopka":
        return True      # tuleja dławika i stopka słupka zrastają się w jeden korpus, a gwint i tak wycina się na końcu
    if b.rola == "rezerwa" and k.opis == "chwyt szuflady":
        return True      # mufa anteny i kostka szuflady to ta sama część dekielka
    if k.wlasciciel != b.wlasciciel:
        return False
    if b.rola == "przewody":
        return k.opis in ("ramka", "półka", "zaczep", "zatrzask")      # własne przewody wychodzą przez okno w ramce i leżą pod płytką, a nosek zaczepu nad nią
    return k.opis in WLASNE_NA_STYK


def _wsporniki(plan):
    """Tylko to, co zrośnięte z korpusem: ramkę wkłada się na końcu, więc pod nią niczego nie zasłania."""
    return [k.bryla() for k in plan.ksztalty if k.dzialanie == DODAJ and k.opis == "wspornik"]


def _wkrety(plan):
    wsporniki = _wsporniki(plan)
    for ident, m in plan.mocowania.items():
        u = plan.umieszczone[ident]
        obce = [b for v in plan.umieszczone.values() if v.id != ident and v.w_korpusie == u.w_korpusie for b in v.sztywne()]
        for w in m.wkrety:
            leb = w.bryla_lba()
            kolizja = next((b for b in u.sztywne() if b.rola != "plytka" and zderzenie(leb, b)), None)
            if kolizja:
                yield Uwaga(BLAD, ident, T("{0}: łeb wkręta zderza się z elementem „{1}”").format(u.e['nazwa'], kolizja.nazwa), "leb")
            if any(b.wlasciciel != ident and zderzenie(montaz.droga_wkretaka(w), b) for b in wsporniki):
                yield Uwaga(BLAD, ident, T("{0}: wspornik zasłania wkręt; przesuń płytkę").format(u.e['nazwa']), "dostep")
            dostep = next((b for b in obce if zderzenie(montaz.droga_wkretaka(w), b)), None)
            if dostep:
                nazwa = plan.umieszczone[dostep.wlasciciel].e["nazwa"]
                yield Uwaga(INFORMACJA, ident, T("{0}: przykręć przed {1}, bo potem nie ma dojścia do wkręta").format(u.e['nazwa'], nazwa), "dostep")


def _strefy_anten(plan):
    metal = [b for u in plan.umieszczone.values() for b in u.sztywne()]
    for u in plan.umieszczone.values():
        for strefa in u.strefy:
            blisko = next((b for b in metal if b.wlasciciel != u.id and zderzenie(strefa, b)), None)
            if blisko:
                nazwa = plan.umieszczone[blisko.wlasciciel].e["nazwa"]
                yield Uwaga(OSTRZEZENIE, u.id, T("{0}: {1} jest w strefie anteny WiFi").format(u.e['nazwa'], nazwa), "antena")


def _przewody(plan):
    bryly = [b for u in plan.umieszczone.values() for b in u.sztywne()]
    for p in plan.projekt["przewody"]:
        punkty = przewody.trasa(p, plan.umieszczone)
        if punkty is None:
            yield Uwaga(OSTRZEZENIE, "", T("{0}: przewód nie ma już obu końców").format(p['nazwa']), "przewody")
            continue
        for poziom, tresc in przewody.ocen(p, punkty)[1]:
            yield Uwaga(poziom, "", tresc, "przewody")
        trafione = przewody.kolizje(p, punkty, bryly)
        if trafione:
            yield Uwaga(OSTRZEZENIE, "", T("{0}: trasa przecina {1}").format(p['nazwa'], ', '.join(trafione[:3])), "przewody")
        yield from _przewod_w_srodku(plan, p, punkty)


def _przewod_w_srodku(plan, p, punkty):
    w, r = plan.wnetrze, p["srednica"] / 2
    if plan.rura:
        q = plan.rura
        if any(math.hypot(y - q.y, z - q.z) > q.r - r or not q.x0 + r <= x <= q.x1 - r for x, y, z in punkty[1:-1]):
            yield Uwaga(OSTRZEZENIE, "", T("{0}: trasa wychodzi poza wnętrze rury").format(p['nazwa']), "przewody")
        return
    for x, y, z in punkty[1:-1]:
        if not (w.x0 + r <= x <= w.x1 - r and w.y0 + r <= y <= w.y1 - r and r <= z <= w.h - r):
            yield Uwaga(OSTRZEZENIE, "", T("{0}: trasa wychodzi poza wnętrze lub jest ściskana pokrywą").format(p['nazwa']), "przewody")
            return


def _montaz(plan):
    """Złącze wystające przez okrągły otwór trzeba wsunąć, więc za płytką musi być miejsce na cofnięcie."""
    w = plan.wnetrze
    for u in plan.umieszczone.values():
        for z in u.zlacza:
            if not z.otwarte or z.sciana not in BOCZNE or z.rodzaj.startswith("usb") or z.panelowe:
                continue
            wysuniecie = -z.sciana_od_czola
            if wysuniecie < 0.5:
                continue
            yield from _cofniecie(plan, u, z, wysuniecie, w)


def _cofniecie(plan, u, z, wysuniecie, w):
    v = tuple(-wysuniecie * o for o in z.os)
    droga = _przeciagnij(obejmij(u.sztywne()), v)
    sciana = {"x-": "x+", "x+": "x-", "y-": "y+", "y+": "y-"}[z.sciana]
    if zderzenie(droga, sciany_zderzenia(w)[sciana]):
        yield Uwaga(BLAD, u.id, T("{0}: brak {1:.0f} mm miejsca za płytką, żeby wsunąć {2} w otwór").format(u.e['nazwa'], wysuniecie, z.nazwa), "montaz")
        return
    if any(k.opis == "słupek pokrywy" and k.dzialanie == DODAJ and zderzenie(droga, k.bryla()) for k in plan.ksztalty):
        yield Uwaga(BLAD, u.id, T("{0}: słupek pokrywy przeszkadza przy wsuwaniu {1} w otwór").format(u.e['nazwa'], z.nazwa), "montaz")
    for inny in plan.umieszczone.values():
        if inny.id != u.id and any(zderzenie(droga, b) for b in inny.sztywne()):
            yield Uwaga(INFORMACJA, u.id, T("{0}: zamontuj przed {1}, bo płytkę trzeba cofnąć o {2:.0f} mm").format(u.e['nazwa'], inny.e['nazwa'], wysuniecie), "montaz")


def _wkladanie(plan):
    """Płytki dna wkłada się z góry; gdy wystaje nad nie wspornik, trzeba je wsunąć spod niego z boku."""
    wsporniki = _wsporniki(plan)
    for u in plan.umieszczone.values():
        if u.na_pokrywie or any(z.panelowe for z in u.zlacza) or not _pod_wspornikiem(u.sztywne(), wsporniki):
            continue
        droga = _przesuniecie_wkladania(plan, u, wsporniki)
        if droga:
            yield Uwaga(INFORMACJA, u.id, T("{0}: wkładaj odsunięty o ok. {1} mm i dosuń na miejsce, bo nad nim jest wspornik").format(u.e['nazwa'], droga), "montaz")
        else:
            yield Uwaga(OSTRZEZENIE, u.id, T("{0}: wsporniki zasłaniają drogę wkładania z góry; przesuń płytkę").format(u.e['nazwa']), "montaz")


def _kolejnosc(plan):
    """Pętla oznacza, że każdy z elementów zasłania drogę innemu, więc nie ma od czego zacząć."""
    zaplatane = montaz.kolejnosc(plan)[1]
    if zaplatane:
        nazwy = ", ".join(plan.umieszczone[i].e["nazwa"] for i in zaplatane)
        yield Uwaga(BLAD, zaplatane[0], T("nie da się zmontować: {0} zasłaniają się nawzajem; rozsuń je").format(nazwy), "montaz")


def _pod_wspornikiem(bryly, wsporniki):
    return any(nad_soba(b, w) for b in bryly for w in wsporniki)


def _przesuniecie_wkladania(plan, u, wsporniki):
    """Najmniejsze przesunięcie, przy którym płytka mija wsporniki i mieści się we wnętrzu; None, gdy go nie ma."""
    sciany = [b for n, b in sciany_zderzenia(plan.wnetrze).items() if n in BOCZNE]
    osie = [z.os for z in u.zlacza if z.otwarte and z.sciana in BOCZNE]
    boki = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
    # Złącze siedzi w ściance, więc płytkę najpierw się od niej odsuwa, a dopiero potem przestawia w bok.
    cofniecie = suma((0, 0, 0), osie[0], -1.0) if osie else (0, 0, 0)
    kierunki = [k for k in boki if not osie or iloczyn(k, osie[0]) <= 0]
    for mm in range(1, 41):
        for k in sorted(kierunki, key=lambda k: -iloczyn(k, cofniecie)):
            wzdluz = k == tuple(round(v) for v in cofniecie)
            bryly = [b.przesunieta(suma(tuple(mm * x for x in k), cofniecie, 0.0 if wzdluz else 1.0)) for b in u.sztywne()]
            if not _pod_wspornikiem(bryly, wsporniki) and not _pierwsze_zderzenie(bryly, sciany, 0.0):
                return mm
    return None


def _przeciagnij(granice, v):
    od, do = granice
    return pudlo_swiata(tuple(min(od[i], od[i] + v[i]) for i in range(3)), tuple(max(do[i], do[i] + v[i]) for i in range(3)))


def _wtyczki(plan):
    """Czy sąsiednie wtyczki i osłony nie wchodzą sobie w drogę."""
    otwarte = [(z, wyprowadzenia.obwiednia_wtyczki(z)) for z in plan.zlacza() if z.otwarte and z.sciana in BOCZNE and z.wtyczka]
    for (za, a), (zb, b) in combinations(otwarte, 2):
        if zderzenie(a, b):
            rozstaw = math.dist(za.punkt, zb.punkt)
            yield Uwaga(INFORMACJA, za.element, T("{0} i {1}: obie wtyczki wejdą naraz, jeśli każda ma najwyżej {2:.1f} mm szerokości (w projekcie {3:g} mm)").format(za.nazwa, zb.nazwa, rozstaw, za.wtyczka.get('szer', za.wtyczka.get('srednica'))), "wtyczki")
    for z, b in otwarte if not plan.rura else ():
        dol = b.dol[2] + plan.p["dno"]
        if iloczyn(z.os, (0, 0, 1)) == 0 and dol < 0 and z.rodzaj != "antena" and plan.p["rodzaj_pokrywy"] != "brak":
            yield Uwaga(INFORMACJA, z.element, T("{0}: wtyczka wystaje {1:.1f} mm poniżej dna obudowy").format(z.nazwa, -dol), "wtyczki")


def _uzytecznosc(plan):
    """Do raportu trafia tylko to, co przeszkadza; pełną listę ocen pokazuje zakładka „Kontrola”."""
    return [Uwaga(o.poziom, o.element, f"{o.tytul}: {o.opis}", "uzytecznosc") for o in uzytecznosc.ocen(plan) if o.poziom != uzytecznosc.GOTOWE]


def _przez_dlawik(plan):
    """Wtyczka przełożona przez dławik jest sztywna, więc gniazdo musi leżeć na jego osi."""
    for gniazdo, dlawik in na_wprost.pary(plan.zlacza()):
        if not na_wprost.na_osi(gniazdo, dlawik):
            nazwy = [plan.umieszczone[z.element].e["nazwa"] for z in (gniazdo, dlawik)]
            yield Uwaga(OSTRZEZENIE, gniazdo.element, T("{0}: {1} jest {2} dławika {3}, więc wtyczka wejdzie skosem; użyj „Na wprost dławika” w zakładce Element").format(nazwy[0], gniazdo.nazwa, na_wprost.opis_odchylki(gniazdo, dlawik), nazwy[1]), "dlawik")


def _zasilanie(plan):
    return [Uwaga(*u, "zasilanie") for u in zasilanie.uwagi(plan)]


def _faktury(plan):
    """Czy drukarka odwzoruje wzór i czy pokrywa z fakturą ma sensowne ułożenie na stole."""
    if not plan.projekt.get("faktury"):
        return
    try:
        from . import faktury, powierzchnie
    except ImportError:
        return      # brak numpy zgłasza już generator
    dysza, przypisane = plan.p["dysza"], powierzchnie.przypisane(plan.projekt)
    for nazwa, f in przypisane.items():
        wzor, opis = faktury.WZORY[f["wzor"]], powierzchnie.dostepne(plan.projekt)[nazwa].nazwa
        potrzeba = math.ceil(dysza / wzor.szczegol * 10 - 1e-6) / 10
        if f["podzialka"] < potrzeba - 1e-6:
            yield Uwaga(OSTRZEZENIE, "", T("faktura „{0}”: przy podziałce {1:g} mm najdrobniejszy szczegół ma {2:.2f} mm; dla dyszy {3:g} mm daj co najmniej {4:g} mm").format(opis, f['podzialka'], f['podzialka'] * wzor.szczegol, dysza, potrzeba), "faktura")
    if "dno" in przypisane and przypisane["dno"]["kierunek"] == "wypukla":
        yield Uwaga(OSTRZEZENIE, "", T("wypukła faktura dna leży na stole drukarki i ogranicza przyczepność; wybierz wklęsłą"), "faktura")
    if "pokrywa" in przypisane and plan.p["orientacja_pokrywy"] == "licem_w_dol" and not plan.szafka:
        yield Uwaga(OSTRZEZENIE, "", T("faktura pokrywy drukowanej licem na stole straci szczegóły; ustaw druk na krawędzi"), "faktura")


def _radiator(plan):
    if radiator.na_pokrywie(plan.p) and plan.p["orientacja_pokrywy"] == "licem_w_dol":
        yield Uwaga(OSTRZEZENIE, "", T("pokrywa z żebrami radiatora nie położy się licem na stole; ustaw druk na krawędzi"), "radiator")
    if radiator.na_scianach(plan.p) and plan.p["narozniki_tpu"]:
        yield Uwaga(OSTRZEZENIE, "", T("żebra radiatora wystają przed nakładki TPU na narożach, więc nakładki nie ochronią ścianek"), "radiator")
    if plan.p["radiator"] == "pokrywa" and plan.p["rodzaj_pokrywy"] == "wsuwana":
        yield Uwaga(OSTRZEZENIE, "", T("wsuwana pokrywa nie może mieć żeber radiatora; wybierz pokrywę na wkręty albo żebra na ściankach"), "radiator")


def _gabaryty(plan):
    p = plan.p
    for wymiar, nazwa in zip(plan.gabaryty, "xyz"):
        granica = p[f"max_d{nazwa}"]
        if granica and wymiar > granica + 0.05:
            yield Uwaga(BLAD, "", T("wymiar {0} = {1:.1f} mm przekracza zadane {2:g} mm").format(nazwa.upper(), wymiar, granica), "gabaryt")


def _bez_faktur(plan):
    """Relief powstaje na ściankach pudełka i na profilu radiostacji; rura i szafka nie mają takich powierzchni."""
    if plan.projekt.get("faktury"):
        yield Uwaga(INFORMACJA, "", T("faktury działają na pudełku i na radiostacji, więc ta obudowa zostaje gładka; wybrane wzory wrócą po zmianie kształtu"), "faktura")


_KONTROLE_RURY = (_niepotwierdzone, _zakresy, _zderzenia_elementow, _galki_obok_siebie, _w_rurze, _mocowania_z_elementami, _wkrety, _strefy_anten, _przewody,
                  _elementy_boku, _wtyczki, _uzytecznosc, _przez_dlawik, _zasilanie, _gabaryty, _bez_faktur)

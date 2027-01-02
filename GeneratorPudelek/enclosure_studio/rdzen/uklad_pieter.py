"""Rozkładanie płytek po piętrach szafki i ustawianie ich na jednym piętrze w rzędzie.

Szuflada otwiera się od czoła, więc dobrym miejscem na gniazda jest czoło albo
tył z szybem na przewody. Program ustawia płytki właśnie tak, a potem każdą
można przesunąć ręcznie jak w zwykłym pudełku.
"""

import math

from . import pietra
from .konstrukcja import ustal_wnetrze, zbuduj
from .mocowania import PRZY_POKRYWIE, grubosc_na_wkret
from .szafka import BOKI_DROG
from .umieszczenie import W_POKRYWIE, dosun_do_sciany, kat_dla_sciany, umiesc
from .uklad_rury import na_szufladzie, ustaw_w_scianie
from enclosure_studio.jezyk import T

SPOSOBY = {"po_jednej": T("Po jednej w szufladzie"), "po_rowno": T("Po równo w szufladach")}
KIERUNKI = {"przod": T("Do przodu"), "szyb": T("Do przewodów"), "bez_zmian": T("Zostaw jak są")}
ODSTEP = 3.0
LUZ_SCIANKI = 0.3
NAD_DNEM_EKRANU = 1.0
NAD_DNEM = 6.0               # oś pokrętła albo dławika nie może leżeć przy samym dnie


# ------------------------------------------------------------------ podział na piętra

def rozloz(projekt, sposob="po_jednej", kierunek="przod"):
    """Dzieli płytki między piętra i na każdym ustawia je w rzędzie. Zablokowane zostają tam, gdzie są."""
    ruchome = [e for e in projekt["elementy"] if not e["blokady"].get("pozycja")]
    plytki = [e for e in ruchome if na_szufladzie(projekt["definicje"][e["typ"]])]
    if sposob == "po_jednej":
        projekt["parametry"]["szafka_pietra"] = min(max(len(plytki), 1), pietra.NAJWIECEJ)
    zajete = {nr: sum(_szerokosc(projekt, e) for e in pietra.elementy(projekt, nr) if e not in ruchome) for nr in range(1, pietra.ile(projekt) + 1)}
    # Od najszerszej: małe moduły wypełniają potem miejsce, które zostało obok dużych.
    for e in plytki if sposob == "po_jednej" else sorted(plytki, key=lambda e: -_szerokosc(projekt, e)):
        e["pietro"] = min(zajete, key=lambda nr: (zajete[nr], nr))
        zajete[e["pietro"]] += _szerokosc(projekt, e) + ODSTEP
    for e in ruchome:
        if e not in plytki:
            e["pietro"] = 1
    for nr in zajete:
        ustaw_rzad(projekt, nr, kierunek)


def _szerokosc(projekt, e):
    od, do = umiesc(projekt, {**e, "montaz": "dno"}).postac.baza()
    return max(do[0] - od[0], do[1] - od[1])


# ------------------------------------------------------------------ jedno piętro

def ustaw_rzad(projekt, nr, kierunek="przod"):
    """Elementy jeden obok drugiego wzdłuż czoła, złączami w wybraną stronę; przy szybie z boku płytki stają jedna za drugą."""
    ruchome, bok = [], _bok_zlaczy(projekt, kierunek)
    for e in pietra.elementy(projekt, nr):
        if not e["blokady"].get("pozycja"):
            dostosuj(projekt, e)
            skieruj(projekt, e, kierunek)
            ruchome.append(e)
    stale = [granice(projekt, e) for e in pietra.elementy(projekt, nr) if e not in ruchome]
    z_boku = [e for e in ruchome if bok[0] == "x" and _strona(projekt, e) == bok]
    kursor = max([g[0][1] + ODSTEP for g in stale], default=0.0)
    for e in ruchome:
        if e not in z_boku:
            kursor = _na_kursor(projekt, e, kursor)
    if bok == "y+":
        _wyrownaj(projekt, [e for e in ruchome if _strona(projekt, e) == bok], pietra.elementy(projekt, nr), bok)
    if z_boku:
        w_glab = max([granice(projekt, e)[1][1] + ODSTEP for e in pietra.elementy(projekt, nr) if e not in z_boku], default=0.0)
        for e in z_boku:
            w_glab = _na_kursor(projekt, e, w_glab, 1)
        _wyrownaj(projekt, z_boku, pietra.elementy(projekt, nr), bok)
    dobierz_czolo(projekt, nr)


def _bok_zlaczy(projekt, kierunek):
    """Lokalny bok szuflady, do którego mają patrzeć złącza płytek."""
    boki = [b for b in BOKI_DROG[projekt["parametry"]["szafka_przewody"]] if b != "y-"]
    return boki[0] if kierunek == "szyb" and boki else "y-"


def _strona(projekt, e):
    z = _wyjscie(projekt, e)
    sciana = next((q.sciana for q in umiesc(projekt, _bez_pokrywy(e)).zlacza if z and q.ident == z["id"]), None)
    return pietra.sciana_lokalna(projekt, sciana) if sciana in pietra.LOKALNE else None


def _wyrownaj(projekt, elementy, wszystkie, bok):
    """Dosuwa złącza do wspólnej ścianki, wyznaczonej przez to, co sięga najdalej w jej stronę."""
    os, strona = (0, 1)["xy".index(bok[0])], 1 if bok[1] == "+" else 0
    skrajne = [granice(projekt, e)[os][strona] + (LUZ_SCIANKI if strona else -LUZ_SCIANKI) for e in wszystkie]
    cel = (max if strona else min)(skrajne)
    lokalny = (cel, 0.0, 0.0) if os == 0 else (0.0, cel, 0.0)
    v = pietra.obrot(projekt).wektor(lokalny)
    for e in elementy:
        sciana = pietra.sciana_swiata(projekt, bok)
        dosun_do_sciany(projekt, e["id"], _wyjscie(projekt, e)["id"], v["xy".index(sciana[0])])


def dostaw(projekt, e):
    """Nowy element staje za ostatnim na piętrze, złączem do czoła."""
    nr = pietra.pietro(projekt, e)
    inne = [q for q in pietra.elementy(projekt, nr) if q is not e]
    dostosuj(projekt, e)
    skieruj(projekt, e, "przod", _lico(projekt, nr, inne))
    if inne:
        _na_kursor(projekt, e, max(_zakres(projekt, q)[1] for q in inne) + ODSTEP)
    dobierz_czolo(projekt, nr)


def _lico(projekt, nr, elementy):
    """Współrzędna wewnętrznego lica czoła, które wyznaczyły już stojące elementy."""
    if not elementy:
        return 0.0
    w, przod = ustal_wnetrze({**pietra.podprojekt(projekt, nr), "elementy": elementy})[0], projekt["parametry"]["szafka_przod"]
    return {"y-": w.y0, "y+": w.y1, "x-": w.x0, "x+": w.x1}[przod]


def dostosuj(projekt, e):
    """W szufladzie nie ma pokrywy: wyświetlacz, czujnik, pokrętło i gniazdo panelowe przechodzą na czoło, a płytka na dno."""
    d, przod = projekt["definicje"][e["typ"]], projekt["parametry"]["szafka_przod"]
    okno = next((z for rodzaj in W_POKRYWIE for z in d.get("zlacza", []) if z["rodzaj"] == rodzaj), None)
    if not na_szufladzie(d):
        if e["montaz"] == "pokrywa" or d["zlacza"][0]["rodzaj"] == "sterowanie":
            ustaw_w_scianie(e, d, przod)
        e["z"] = max(e["z"], NAD_DNEM)
        return
    if e["montaz"] != "pokrywa":
        return
    m = {**d["mocowanie"], **e["mocowanie"]}
    if okno is None:
        _odepnij_od_pokrywy(d, e)
        e.update(montaz="dno", postawa="lezy", z=d["mocowanie"]["odstep"])
        return
    if okno["rodzaj"] == "okno":
        # W prowadnicach ekran stoi tuż za czołem bez wkrętów, więc czoło może być cienkie.
        e["mocowanie"]["rodzaj"] = "pionowe"
    elif m["rodzaj"] in PRZY_POKRYWIE:
        postaw_ekran(d, e, okno["id"], przod)
        return
    e.update(montaz="dno", postawa="na_dlugim_boku", kat=kat_dla_sciany(d, okno["id"], przod, "na_dlugim_boku"), z=NAD_DNEM_EKRANU)
    _podnies(projekt, e)


def _podnies(projekt, e):
    """Gniazda na dolnej krawędzi stojącej płytki nie mogą wbić się w dno."""
    u = umiesc(projekt, e)
    najnizej = min([b.dol[2] for b in u.sztywne()] + [z.plaszczyzna() for z in u.zlacza if z.sciana == "dno"])
    e["z"] = round(e["z"] + max(NAD_DNEM_EKRANU - najnizej, 0.0), 1)


def postaw_ekran(definicja, e, okno, sciana):
    """Ustawia wyświetlacz pionowo, ekranem do ścianki, i przykręca go do niej."""
    _odepnij_od_pokrywy(definicja, e)
    e.update(montaz=sciana, postawa="na_dlugim_boku", kat=kat_dla_sciany(definicja, okno, sciana, "na_dlugim_boku"), z=NAD_DNEM_EKRANU)


def _odepnij_od_pokrywy(definicja, e):
    """Wsporniki i ramka sięgają pokrywy, więc poza nią zastępują je zwykłe słupki. Stojąca płytka z otworami też ich potrzebuje, bo by się przewróciła."""
    rodzaj = {**definicja["mocowanie"], **e["mocowanie"]}["rodzaj"]
    if definicja.get("otwory") and rodzaj in (*PRZY_POKRYWIE, "brak"):
        e["mocowanie"]["rodzaj"] = "slupki"
    elif rodzaj in PRZY_POKRYWIE:
        e["mocowanie"]["rodzaj"] = "dociski"


def _stoi(e):
    """Wyświetlacz albo czujnik stojący za czołem: jego ustawienie wyznacza okno, a nie gniazda na krawędzi płytki."""
    return e["montaz"] in pietra.LOKALNE or e["postawa"] == "na_dlugim_boku"


def _wyjscie(projekt, e):
    """Złącze, które decyduje o ustawieniu elementu: okno na czole, gniazdo panelowe albo pierwsze otwarte złącze płytki."""
    d = projekt["definicje"][e["typ"]]
    otwarte = [z for z in d.get("zlacza", []) if e["zlacza"].get(z["id"], {}).get("tryb", pietra.tryb_domyslny(projekt, e, z)) not in ("brak", "wewnatrz")]
    if _stoi(e):
        return next((z for rodzaj in W_POKRYWIE for z in otwarte if z["rodzaj"] == rodzaj), None)
    return next((z for z in otwarte if z["rodzaj"] not in W_POKRYWIE), None)


def skieruj(projekt, e, kierunek, lico=0.0):
    """Obraca złącze do czoła albo do szybu i dosuwa element do tej ścianki."""
    z, na_scianie = _wyjscie(projekt, e), _stoi(e)
    sciana = projekt["parametry"]["szafka_przod"] if na_scianie or not na_szufladzie(projekt["definicje"][e["typ"]]) else pietra.sciana_swiata(projekt, _bok_zlaczy(projekt, kierunek))
    if z is None:
        _do_czola(projekt, e, lico)
        return
    if kierunek != "bez_zmian" and not na_scianie and not e["blokady"].get("kat"):
        kat = kat_dla_sciany(projekt["definicje"][e["typ"]], z["id"], sciana, e["postawa"])
        e["kat"] = e["kat"] if kat is None else kat
    jest = next(q.sciana for q in umiesc(projekt, _bez_pokrywy(e)).zlacza if q.ident == z["id"])
    if jest == projekt["parametry"]["szafka_przod"]:
        dosun_do_sciany(projekt, e["id"], z["id"], lico)
    else:
        _do_czola(projekt, e, lico)


def _bez_pokrywy(e):
    return e if e["montaz"] != "pokrywa" else {**e, "montaz": "dno"}


def granice(projekt, e):
    """Zakres elementu w układzie szafki, razem z miejscem na przewody."""
    v, u = pietra.obrot(projekt), umiesc(projekt, _bez_pokrywy(e))
    # W radiostacji gniazda płytek nie przechodzą przez żadną ściankę, więc zajmują miejsce na szufladzie jak reszta płytki.
    bryly = u.bryly if projekt["parametry"]["ksztalt"] == "radiowa" else u.wewnetrzne() or u.bryly      # tabliczka leży cała na zewnątrz
    naroza = [v.odwrotnie(n) for b in bryly for n in b.naroza()]
    return [(min(n[i] for n in naroza), max(n[i] for n in naroza)) for i in range(2)]


def _zakres(projekt, e):
    return granice(projekt, e)[0]


def _przesun(projekt, e, dx, dy):
    v = pietra.obrot(projekt).wektor((dx, dy, 0.0))
    e["x"], e["y"] = round(e["x"] + v[0], 3), round(e["y"] + v[1], 3)


def _na_kursor(projekt, e, kursor, os=0):
    """Stawia element brzegiem na kursorze, wzdłuż czoła albo w głąb, i zwraca następne wolne miejsce."""
    od, do = granice(projekt, e)[os]
    _przesun(projekt, e, *((kursor - od, 0.0) if os == 0 else (0.0, kursor - od)))
    return kursor + do - od + ODSTEP


def _do_czola(projekt, e, lico):
    """Element bez złącza na czole staje tuż za nim, z luzem płytki."""
    zwrot = -1.0 if projekt["parametry"]["szafka_przod"][1] == "+" else 1.0
    _przesun(projekt, e, 0.0, zwrot * lico + projekt["parametry"]["luz_plytki"] - granice(projekt, e)[1][0])


def dobierz_czolo(projekt, nr):
    """Wyświetlacz przykręca się do czoła od środka, więc musi ono być tak grube, żeby wkręt go nie przebił."""
    na_czole = {e["id"] for e in pietra.elementy(projekt, nr) if e["montaz"] in pietra.LOKALNE}
    if not na_czole:
        return
    plan = zbuduj(pietra.podprojekt(projekt, nr))
    potrzeba = max((grubosc_na_wkret(plan.p, w.polaczenie) for i in na_czole for w in plan.mocowania[i].wkrety), default=0.0)
    if potrzeba > plan.p["sciana"] + 0.05:
        pietra.ustaw(projekt, "pietro_scianka", min(potrzeba, 5.0), nr)


# ------------------------------------------------------------------ zmiana kształtu obudowy

def wejdz(projekt):
    """Płytki z pudełka albo z rury trafiają po jednej na piętro; projekt, który już był szafką, wraca do swojego podziału."""
    for e in projekt["elementy"]:
        if e["montaz"] == "spod":
            e["montaz"] = "dno"
    if projekt["elementy"] and not any("pietro" in e for e in projekt["elementy"]):
        rozloz(projekt)
        return
    for e in projekt["elementy"]:
        dostosuj(projekt, e)


def wyjdz(projekt):
    """Szuflady mają wspólne współrzędne, więc bez rozsunięcia płytki leżałyby w pudełku jedna w drugiej."""
    kursor = None
    for nr in range(1, pietra.ile(projekt) + 1):
        swoje = pietra.elementy(projekt, nr)
        if not swoje:
            continue
        od, do = min(_zakres(projekt, e)[0] for e in swoje), max(_zakres(projekt, e)[1] for e in swoje)
        krok = 0.0 if kursor is None else math.ceil(kursor - od)
        for e in swoje:
            _przesun(projekt, e, krok, 0.0)
        kursor = do + krok + ODSTEP

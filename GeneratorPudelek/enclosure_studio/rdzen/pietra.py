"""Piętra obudowy z szufladami i panele radiostacji: co stoi na którym i jakie ma ustawienia.

Każde ustawienie szuflady ma wartość wspólną dla całej szafki, a pojedyncze
piętro może mieć własną. Dzięki temu dziesięć szuflad ustawia się tak samo
szybko jak jedną, a mimo to każda może być inna.
"""

import math

from .przestrzen import Uklad, obrot_z, sciana_dla_osi
from enclosure_studio.jezyk import T

NAJWIECEJ = 10
KSZTALTY = ("szufladowa", "radiowa")       # obudowy złożone z kilku pudełek, z których każde edytuje się osobno
# Ścianka radiostacji jest pokrywą własnego pudełka, więc umie wszystko co ona: szybki, uszczelki, gałki i mocowanie ekranów.
KONCE = {"przod": T("Przód"), "tyl": T("Tył")}
BOKI = {"gora": T("Góra"), "dol": T("Spód"), "lewo": T("Lewy bok"), "prawo": T("Prawy bok")}
PANELE = {**KONCE, **BOKI}
PLECY = "plecy"              # akumulator na tylnej ścianie radiostacji; to nie jest ścianka, którą się edytuje
SCIANA_TYLU, DNO_SKRZYNKI = 3.6, 3.0
# Skrzynka obok akumulatora nie ma szuflad, więc śruby panelu chowają się w niej, a z zewnątrz zostaje równa ścianka.
SKRZYNKA_TYLNA = {"polozenie_srub": "wewnatrz", "naroza": "okragle", "zebra": False, "radiator": "brak", "dno": DNO_SKRZYNKI, "styk_pokrywy": "wpust", "podkladki_pod_lbami": True}
PANEL_SKRZYNKI = 3.4         # grubszego panelu śruba M3×10 nie chwyciłaby w słupku wystarczająco głęboko
KATY_PRZODU = {"y-": 0, "x+": 90, "y+": 180, "x-": 270}
LOKALNE = {"x-": (-1, 0, 0), "x+": (1, 0, 0), "y-": (0, -1, 0), "y+": (0, 1, 0)}
# Szuflada to pudełko otwarte od góry. Wszystko, co opisuje pokrywę i wygląd zwykłej obudowy, należy w szafce do jej korpusu.
BEZ_POKRYWY = {
    "ksztalt": "prostokatna", "rodzaj_pokrywy": "brak", "pokrywa": 0.0, "zakladka": 0.0, "promien": 0.8, "krawedz_dna": "brak", "krawedz_pokrywy": "brak",
    "uszczelnienie": False, "uszczelki_zlaczy": False, "uszczelki_otworow": False, "uszczelki_pokrywy": False, "szybka": False, "wentylacja": "brak",
    "zebra": False, "radiator": "brak", "naroza": "okragle", "cokol": False, "ramka_okna": False, "oslony_zlaczy": False, "narozniki_tpu": False, "uszy": "brak", "napis": "",
    **{f"{granica}_d{os}": 0.0 for granica in ("min", "max") for os in "xyz"},
}


# Wspólna pokrywa leży w druku licem na stole, więc nic nie może z niej wystawać; dławik dostaje za to dłuższą tuleję od środka.
PLASKI_PRZOD = {"plaski_przod": True, "kolnierze_zlaczy": False}


# Szyny i skrzydła szuflad dochodzą do samych paneli, więc pod panelem nie może wisieć zakładka ani listwa.
PANEL_RADIA = {
    "ramka_okna": False, "polozenie_srub": "na_zewnatrz",      # słupki w środku stałyby na drodze szuflad
    "ksztalt": "prostokatna", "wentylacja": "brak", "uszy": "brak", "cokol": False, "narozniki_tpu": False, "oslony_zlaczy": False, "kolnierze_zlaczy": False, "pachwiny_dna": False,
    "stopki_slupkow": False, "panel": True, "krawedz_dna": "brak", "rodzaj_pokrywy": "wkrety", "zakladka": 0.0, **{f"{granica}_d{os}": 0.0 for granica in ("min", "max") for os in "xyz"},
}
# Bok profilu to „pokrywa” zrośnięta z korpusem: bez śrub, zakładki i uszczelki obwodowej, ale z uszczelkami złączy.
BOK_RADIA = {"rodzaj_pokrywy": "plyta", "uszczelnienie": False, "zakladka": 0.0, "zebra": False, "radiator": "brak", "naroza": "okragle", "ramka_okna": False,
             "promien": 0.8, "krawedz_pokrywy": "brak", "krawedz_styku": 0.0, "napis": "", "sciana": 1.2}


ROZSTAW_SZCZELNY = 60.0
NAROZE_WEW = 3.0             # skrzydła szuflad leżą w narożach profilu, więc większe zaokrąglenie wnętrza zabrałoby im oparcie
WLASNE_TRYBY = ("okno", "dostep", "sterowanie", "dlawik", "antena", "glosnik", "tabliczka", "dioda", "regulacja")      # te rodzaje złączy nie znają trybu „w środku”


def radiowa(projekt):
    return projekt["parametry"]["ksztalt"] == "radiowa"


def ile(projekt):
    return min(max(int(projekt["parametry"]["szafka_pietra"]), 1), NAJWIECEJ)


def pietro(projekt, e):
    """Numer piętra elementu. Po zmniejszeniu liczby pięter element zjeżdża na najwyższe, a po zwiększeniu wraca na swoje."""
    nr = e.get("pietro", 1)
    if nr == PLECY:
        return nr if radiowa(projekt) else 1
    if nr in PANELE:
        return nr if radiowa(projekt) else 1
    return min(max(int(nr), 1), ile(projekt))


def elementy(projekt, nr):
    return [e for e in projekt["elementy"] if pietro(projekt, e) == nr]


def z_plecami(projekt):
    """Czy radiostacja ma z tyłu akumulator, a obok niego skrzynkę."""
    return radiowa(projekt) and any(e.get("pietro") == PLECY for e in projekt["elementy"])


# ------------------------------------------------------------------ ustawienia piętra

def ustawienie(projekt, nr, nazwa):
    return projekt.get("pietra", {}).get(str(nr), {}).get(nazwa, projekt["parametry"][nazwa])


def ma_wlasne(projekt, nr, nazwa):
    return nazwa in projekt.get("pietra", {}).get(str(nr), {})


def ustaw(projekt, nazwa, wartosc, nr=None):
    """Bez numeru zmienia wszystkie piętra, więc usuwa też ich własne wartości tego ustawienia."""
    if nr is not None:
        projekt.setdefault("pietra", {}).setdefault(str(nr), {})[nazwa] = wartosc
        return
    projekt["parametry"][nazwa] = wartosc
    for wlasne in projekt.get("pietra", {}).values():
        wlasne.pop(nazwa, None)


def przywroc_wspolne(projekt, nr):
    """Kasuje własne ustawienia piętra; nazwa zostaje, bo opisuje zawartość, a nie wygląd."""
    wlasne = projekt.get("pietra", {}).get(str(nr), {})
    projekt.setdefault("pietra", {})[str(nr)] = {k: v for k, v in wlasne.items() if k == "nazwa"}


def nazwa(projekt, nr):
    return projekt.get("pietra", {}).get(str(nr), {}).get("nazwa", "").strip()


def opis(projekt, nr):
    if nr in PANELE:
        return PANELE[nr]
    wlasna = nazwa(projekt, nr)
    return T("Szuflada {0}").format(nr) + (f" ({wlasna})" if wlasna else "")


# ------------------------------------------------------------------ kierunki

def obrot(projekt):
    """Obraca układ szafki, w którym przód patrzy w −Y, do wybranej strony otwierania."""
    return Uklad(obrot_z(KATY_PRZODU[projekt["parametry"]["szafka_przod"]]))


def sciana_swiata(projekt, lokalna):
    return sciana_dla_osi(obrot(projekt).wektor(LOKALNE[lokalna]))


def sciana_lokalna(projekt, sciana):
    return next(k for k in LOKALNE if sciana_swiata(projekt, k) == sciana)


def w_poprzek(projekt):
    """Czy szerokość szuflady biegnie wzdłuż osi Y projektu."""
    return KATY_PRZODU[projekt["parametry"]["szafka_przod"]] % 180 == 90


# ------------------------------------------------------------------ szuflada jako zwykłe pudełko

def parametry(projekt, nr):
    """Parametry pudełka, którym jest szuflada. Wspólna pokrywa ma jedną grubość, więc decyduje najgrubsza potrzebna."""
    p, radio = projekt["parametry"], radiowa(projekt)
    if nr in PANELE:
        q = _panel(p, nr)
        return skrzynka_tylna(q) if nr == "tyl" and z_plecami(projekt) else q
    if nr == PLECY:
        return {**p, "dno": SCIANA_TYLU}
    wspolna = p["szafka_czola"] == "wspolna" and not radio
    sciana = max(ustawienie(projekt, n, "pietro_scianka") for n in (range(1, ile(projekt) + 1) if wspolna else (nr,)))
    return {**p, **BEZ_POKRYWY, "sciana": sciana, "dno": ustawienie(projekt, nr, "pietro_dno_gr"), **(PLASKI_PRZOD if wspolna else {})}


def skrzynka_tylna(q):
    """Ścianka skrzynki ma od razu grubość brzegu z uszczelką, bo kołnierz wystawałby poza akumulator."""
    from . import styk      # styk zna parametry pudełka, a pietra tylko je rozdziela
    q = {**q, **SKRZYNKA_TYLNA, "pokrywa": min(q["pokrywa"], PANEL_SKRZYNKI)}
    if q["uszczelnienie"]:
        q["rozstaw_srub"] = min(q["rozstaw_srub"], 32.0)      # cienki panel ugina się nad uszczelką
    return {**q, "sciana": styk.pas(q)}


def naroze(p):
    """Zewnętrzny promień profilu radiostacji: najwyżej taki, przy którym w samym narożu zostaje 0,8 grubości ścianki."""
    return min(p["promien"], NAROZE_WEW + 1.45 * p["sciana"])


def _panel(p, nr):
    if nr in KONCE:
        # Żebra radiatora na panelu mają sens tylko z tyłu: z przodu są gałki i ekran.
        radiator = {"pokrywa": "brak", "sciany_i_pokrywa": "sciany"}.get(p["radiator"], p["radiator"]) if nr == "przod" else p["radiator"]
        # Panel jest dłuższy niż zwykła pokrywa, a uszczelka działa tylko wtedy, gdy nie ugnie się między śrubami.
        rozstaw = min(p["rozstaw_srub"], ROZSTAW_SZCZELNY) if p["uszczelnienie"] else p["rozstaw_srub"]
        return {**p, "radiator": radiator, "rozstaw_srub": rozstaw, "promien": min(p["promien"], p["sciana"] + NAROZE_WEW), "promien_zewn": naroze(p), **PANEL_RADIA, "pokrywa": p[f"radio_panel_{nr}"], "styk_pokrywy": "plaski" if nr == "tyl" else "wpust", "napis": p["napis"] if nr == "przod" else ""}
    return {**p, **PANEL_RADIA, **BOK_RADIA, "pokrywa": p["sciana"]}


def podprojekt(projekt, nr, **narzucone):
    """Szuflada jest pudełkiem bez pokrywy, więc mocowania, otwory i kontrolę liczy ten sam kod co w każdej obudowie.

    Elementy i przewody są tymi samymi słownikami co w projekcie: trasa poprowadzona na piętrze od razu w nim zostaje.
    """
    p = {**parametry(projekt, nr), **narzucone}
    swoje = [_na_panelu(projekt, e) for e in elementy(projekt, nr)] if nr in PANELE else [_bez_pokrywy(e) for e in elementy(projekt, nr)]
    if radiowa(projekt):
        swoje = [_bez_otworow(projekt, e) for e in swoje]
    identy = {e["id"] for e in swoje}
    przewody = [q for q in projekt["przewody"] if q["od"][0] in identy and q["do"][0] in identy]
    return {**projekt, "parametry": p, "elementy": swoje, "przewody": przewody, "faktury": {}, "galki": []}      # gałka luzem stoi obok całej obudowy, a nie w jednej szufladzie


def _na_panelu(projekt, e):
    """Panel nie ma pod sobą korpusu, z którego mogłyby wyrosnąć wsporniki, więc ekran trzymają słupki na samym panelu."""
    rodzaj = e["mocowanie"].get("rodzaj", projekt["definicje"][e["typ"]]["mocowanie"]["rodzaj"])
    if rodzaj not in ("wsporniki", "ramka"):
        return e
    return {**e, "mocowanie": {**e["mocowanie"], "rodzaj": "slupki"}}


def _bez_pokrywy(e):
    if e["montaz"] != "pokrywa" and not e["mocowanie"].get("dopasuj_okno"):
        return e
    return {**e, "montaz": "dno" if e["montaz"] == "pokrywa" else e["montaz"], "mocowanie": {**e["mocowanie"], "dopasuj_okno": False}}


def bez_wyjscia(projekt, e, z):
    """Gniazdo USB płytki z ekranem patrzy w bok, a za panelem radiostacji nie ma już ścianki, przez którą mogłoby wyjść."""
    return radiowa(projekt) and pietro(projekt, e) in PANELE and z["rodzaj"] not in WLASNE_TRYBY and not z.get("panelowe")


def tryb_domyslny(projekt, e, z):
    """Tryb złącza, którego użytkownik nie ruszał. W radiostacji gniazda są na panelach, więc złącze płytki dostaje otwór dopiero na wyraźne życzenie."""
    if radiowa(projekt) and pietro(projekt, e) not in PANELE and z["rodzaj"] not in WLASNE_TRYBY:
        return "brak"
    return z.get("domyslnie", "auto")


def _bez_otworow(projekt, e):
    zlacza = {z["id"]: {"tryb": tryb_domyslny(projekt, e, z), **e["zlacza"].get(z["id"], {}), **({"tryb": "brak"} if bez_wyjscia(projekt, e, z) else {})} for z in projekt["definicje"][e["typ"]].get("zlacza", [])}
    return {**e, "zlacza": {**e["zlacza"], **zlacza}}


def miedzy_pietrami(projekt):
    """Przewody, których końce leżą w różnych szufladach."""
    gdzie = {e["id"]: pietro(projekt, e) for e in projekt["elementy"]}
    return [q for q in projekt["przewody"] if len({gdzie.get(q["od"][0]), gdzie.get(q["do"][0])} - {None}) == 2]


# ------------------------------------------------------------------ szukanie wolnego miejsca

def wolne_miejsce(obszar, szer, wys, zajete, cel, krok=1.0):
    """Środek prostokąta najbliższy punktu `cel`, który mieści się w obszarze i nie zachodzi na zajęte; None, gdy go nie ma."""
    x0, y0, x1, y1 = obszar
    xs, ys = _pozycje(x0 + szer / 2, x1 - szer / 2, cel[0], krok), _pozycje(y0 + wys / 2, y1 - wys / 2, cel[1], krok)
    for x, y in sorted(((x, y) for x in xs for y in ys), key=lambda q: math.dist(q, cel)):
        if not any(x - szer / 2 < b[2] and x + szer / 2 > b[0] and y - wys / 2 < b[3] and y + wys / 2 > b[1] for b in zajete):
            return x, y
    return None


def _pozycje(od, do, cel, krok):
    """Siatka zaczepiona w punkcie docelowym, żeby bez przeszkód wypadło dokładnie on."""
    if do < od - 1e-6:
        return []
    srodek = min(max(cel, od), do)
    wstecz, naprzod = int((srodek - od) / krok + 1e-6), int((do - srodek) / krok + 1e-6)
    return [srodek + n * krok for n in range(-wstecz, naprzod + 1)]

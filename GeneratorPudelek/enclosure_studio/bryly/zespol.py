"""Składa wszystkie części obudowy i sprawdza je na prawdziwych bryłach."""

from dataclasses import dataclass, field

import FreeCAD as App
import numpy as np
import Part

from ..rdzen import konstrukcja, pietra, walidacja, wyprowadzenia
from . import akumulator, elementy, koszyk, obudowa, radio, radio_plecy, rura, szafka, uszczelki
from .prymitywy import polozenie, utrwal_polozenie
from enclosure_studio.jezyk import T

NAZWY = {"korpus": T("Korpus"), "pokrywa": T("Pokrywa"), "uszczelka": T("Uszczelka TPU"), "narozniki": T("Narożniki TPU"),
         "komora_aku": T("Komora akumulatora"), "kaseta_aku": T("Kaseta styków akumulatora"), "klamra_aku": T("Klamra wsuwek"), "uszczelka_aku_kasety": T("Uszczelka kasety TPU"), "uszczelka_aku_okna": T("Uszczelka okna przewodów TPU"),
         "skrzynka_tylna": T("Skrzynka tylna"), "uszczelka_skrzynki": T("Uszczelka skrzynki tylnej TPU"),
         "szuflada": T("Szuflada"), "dekielek_lewy": T("Dekielek lewy"), "dekielek_prawy": T("Dekielek prawy"), "nakretka_lewa": T("Nakrętka dekielka lewego"),
         "nakretka_prawa": T("Nakrętka dekielka prawego"), "uszczelka_lewa": T("Uszczelka dekielka lewego TPU"), "uszczelka_prawa": T("Uszczelka dekielka prawego TPU"),
         "tyl_szafki": T("Tylna ścianka obudowy"), "pokrywa_szafki": T("Pokrywa"), "uchwyt_lewy": T("Uchwyt na ścianę 1"), "uchwyt_prawy": T("Uchwyt na ścianę 2"),
         "pokrywa_przod": T("Panel przedni"), "pokrywa_tyl": T("Panel tylny"), "uszczelka_przod": T("Uszczelka TPU panelu przedniego"), "uszczelka_tyl": T("Uszczelka TPU panelu tylnego"),
         "nozki": T("Nóżki TPU"), "podpora": T("Składana podpórka"), "kablak": T("Kabłąk"), "palak": T("Pałąk z rękojeścią"), "chwyt_palaka": T("Rękojeść pałąka"), "rekojesc": T("Rączka na górze"), "owijka": T("Owijka rączki TPU"), "uszczelka_raczek": T("Podkładki TPU pod rączki")}
NUMEROWANE = {"raczka": T("Rączka {0}"), "ramie_palaka": T("Ramię pałąka {0}"), "pokretlo": T("Pokrętło śruby {0}")}
PREFIKSY = {"oprawa": T("Ramka szybki"), "polka": T("Półka"), "ramka": T("Ramka"), "listwa": T("Listwy dociskowe"), "tabliczka": T("Tabliczka z logo"), "zatyczka": T("Zatyczka TPU"), "klapka": T("Klapka przycisku TPU"), "galka": T("Gałka"), "swiatlowod": T("Światłowód"), "popychacz": T("Przycisk"), "pierscien": T("Pierścień"),
            "szybka": T("Szybka"), "uszczelka_szybki": T("Uszczelka szybki TPU"), "uszczelka_ekranu": T("Uszczelka ekranu TPU"), "uszczelka_zlacza": T("Uszczelka złącza TPU"), "podkladka": T("Podkładka dławika TPU"),
            "wkladka": T("Wkładka okienka"), "koszyk": T("Podstawa"), "obejma": T("Obejma"), "sanki": T("Sanki"), "dystans": T("Wkładka do szyn"), "tulejki": T("Tulejki"), "glosnik": T("Pierścień głośnika"), "uszczelka_glosnika": T("Uszczelka głośnika TPU"), "opona": T("Opona gałki TPU"), "korbka": T("Korbka gałki"), "wskaznik": T("Wskaźnik gałki"),
            "kolnierz_galki": T("Obejma pod gałką"), "ramka_glosnika": T("Oprawa kratki"), "swiecace_luki": T("Świecące łuki"), "swiecacy_znak": T("Świecący znak gałki")}
SZUFLADOWE = {"szuflada": T("Szuflada {0}"), "uchwyt": T("Gałka szuflady {0}")}
ELASTYCZNE = ("uszczelka", "narozniki", "zatyczka", "klapka", "podkladka", "nozki", "opona", "owijka")
DOPUSZCZALNE_PRZENIKANIE = 0.02   # mm³: szum numeryczny brył stykających się licem


@dataclass
class Zespol:
    plan: object
    czesci: dict = field(default_factory=dict)      # klucz → bryła
    raport: object = None
    faktury: dict = field(default_factory=dict)     # klucz → SiatkaCzesci części z fakturą
    kontrola: list = field(default_factory=list)    # (opis, objętość, czy dobrze)
    na_stole: list = field(default_factory=list)    # (nazwa pliku, granice) części z ostatniego eksportu


def rodzaj_czesci(prefiks):
    """Najdłuższy znany początek klucza: „uszczelka_zlacza_usb” to uszczelka złącza, a „kolnierz_galki” to jedno słowo z podkreśleniem."""
    return max((k for k in PREFIKSY if prefiks == k or prefiks.startswith(k + "_")), key=len, default=prefiks.partition("_")[0])


def nazwa_czesci(klucz, projekt=None):
    if klucz == "korpus" and projekt:
        return {"rurowa": T("Rura"), "radiowa": T("Profil")}.get(projekt["parametry"]["ksztalt"], NAZWY[klucz])
    if klucz in NAZWY:
        return NAZWY[klucz]
    prefiks, _, ident = klucz.rpartition("_")
    if prefiks == "raczka" and projekt and projekt["parametry"]["radio_raczki"] == "oslony":
        return T("Osłona panelu {0}").format(ident)
    if prefiks in NUMEROWANE:
        return NUMEROWANE[prefiks].format(ident)
    if prefiks in SZUFLADOWE:
        wlasna = pietra.nazwa(projekt, ident) if projekt else ""
        return SZUFLADOWE[prefiks].format(ident) + (f" {wlasna}" if wlasna else "")
    # Za rodzajem stoi oznaczenie złącza: „uszczelka_zlacza_usb_com” to uszczelka złącza USB COM.
    rodzaj = rodzaj_czesci(prefiks)
    nazwa = f"{PREFIKSY.get(rodzaj, rodzaj)} {prefiks[len(rodzaj):].replace('_', ' ').strip().upper()}".strip()
    if projekt is None:
        return f"{nazwa} {ident}"
    element = next((e for e in (*projekt["elementy"], *projekt.get("galki", ())) if e["id"] == ident), None)
    if element and "typ" in element and len(projekt["definicje"][element["typ"]].get("zlacza", [])) == 1:
        nazwa = PREFIKSY.get(rodzaj, rodzaj)      # przy jedynym złączu jego oznaczenie nic nie wnosi
    return f"{nazwa} – {element['nazwa'] if element else ident}"


def material(klucz):
    return "TPU" if klucz.startswith(ELASTYCZNE) else "przezroczysty" if klucz.startswith(("szybka", "swiatlowod", "wkladka", "swiecac")) else "sztywny"


def kroki(projekt, zespol):
    """Generator: po każdej części oddaje (ułamek, opis), więc interfejs może odświeżyć pasek i przerwać."""
    plan = zespol.plan = konstrukcja.zbuduj(projekt)
    if plan.luzem and projekt.get("bez_obudowy"):
        yield from _kroki_samych_galek(plan, zespol)
        return
    if plan.rura or plan.szafka:
        yield from (_kroki_rury if plan.rura else _kroki_radia if plan.szafka.radio else _kroki_szafki)(plan, zespol)
        return
    uwagi, czesci = [], zespol.czesci
    yield 0.05, "korpus"
    czesci["korpus"] = obudowa.korpus(plan, uwagi)
    yield 0.40, "pokrywa"
    czesci["pokrywa"] = obudowa.pokrywa(plan, uwagi)
    yield 0.65, T("części dodatkowe")
    for nazwa, s in _dodatkowe(plan):
        czesci[nazwa] = s
        yield 0.65, nazwa_czesci(nazwa, plan.projekt).lower()
    p = plan.p
    if p["narozniki_tpu"] and p["polozenie_srub"] == "wewnatrz" and p["rodzaj_pokrywy"] != "wsuwana":
        czesci["narozniki"] = obudowa.narozniki_tpu(plan, czesci["korpus"], czesci["pokrywa"])
    czesci.update(galki_luzem(plan))
    yield 0.78, T("kontrola zderzeń brył")
    yield from _kontrola_krokami(plan, zespol, czesci, 0.78, 0.85)
    yield from _faktury(plan, zespol, uwagi)
    yield 0.98, "raport"
    plan.uwagi += uwagi + _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _kroki_samych_galek(plan, zespol):
    """Ktoś chciał samą gałkę, więc nie dostaje do niej pustego pudełka."""
    uwagi = []
    yield 0.10, T("opony gałek")
    zespol.czesci.update(galki_luzem(plan))
    yield from _opony_ze_wzorem(plan, zespol, uwagi)
    plan.uwagi += uwagi
    zespol.raport = walidacja.Raport([walidacja.Uwaga(*u) for u in plan.uwagi if u[2].startswith(tuple(g["nazwa"] for g in plan.projekt["galki"])) or u in uwagi])
    yield 1.0, "gotowe"


def galki_luzem(plan):
    """Części gałek, które nie siedzą na żadnej osi; zawsze osobne, nigdy zrośnięte z obudową ani ze sobą."""
    if not plan.luzem:
        return {}
    from . import galka
    return galka.czesci([k for ksztalty in plan.luzem.values() for k in ksztalty])


def przestaw_galki(zespol, plan):
    """Ten sam zespół z gałkami luzem w miejscach z nowego planu."""
    czesci, siatki = dict(zespol.czesci), dict(zespol.faktury)
    for ident, ksztalty in plan.luzem.items():
        ruch = polozenie(ksztalty[0].uklad).multiply(polozenie(zespol.plan.luzem[ident][0].uklad).inverse())
        for klucz in {k.czesc for k in ksztalty}:
            s = czesci[klucz].copy()
            s.Placement = ruch.multiply(s.Placement)
            czesci[klucz] = utrwal_polozenie(s)
            if klucz in siatki:
                w = siatki[klucz]
                punkty = np.array([list(ruch.multVec(App.Vector(*map(float, q)))) for q in w.punkty])
                siatki[klucz] = type(w)(punkty, w.trojkaty, w.sciany, w.opisy)
    return Zespol(plan, czesci, zespol.raport, siatki, zespol.kontrola)


def _kroki_rury(plan, zespol):
    uwagi, czesci, nazwy = [], zespol.czesci, plan.czesci()
    yield 0.05, "rura"
    czesci["korpus"] = rura.korpus(plan, uwagi)
    for i, nazwa in enumerate(nazwy):
        yield 0.35 + 0.35 * i / len(nazwy), nazwa_czesci(nazwa, plan.projekt).lower()
        czesci[nazwa] = rura.czesc(plan, nazwa)
    _koszyki(plan, czesci)
    czesci.update(galki_luzem(plan))
    yield 0.75, T("kontrola zderzeń brył")
    yield from _kontrola_krokami(plan, zespol, rura.bez_zwojow(plan, czesci), 0.75, 0.85)
    yield from _opony_ze_wzorem(plan, zespol, uwagi)
    yield 0.98, "raport"
    plan.uwagi += uwagi + _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _kroki_szafki(plan, zespol):
    czesci, ile = zespol.czesci, len(plan.szafka.pietra)
    yield 0.02, "korpus"
    czesci["korpus"] = szafka.czesc(plan, "korpus")
    for i, q in enumerate(plan.szafka.pietra):
        nazwa = f"szuflada_{q.nr}"
        yield 0.15 + 0.65 * i / ile, nazwa_czesci(nazwa, plan.projekt).lower()
        czesci[nazwa] = szafka.szuflada(plan, q)
        for n in q.plan.czesci():
            yield 0.15 + 0.65 * i / ile, nazwa_czesci(n, plan.projekt).lower()
            czesci[n] = szafka.czesc_szuflady(q, n)
    if plan.szafka.wspolna:
        czesci["pokrywa_szafki"] = szafka.pokrywa(plan)
    if "tyl_szafki" in plan.czesci():
        czesci["tyl_szafki"] = szafka.czesc(plan, "tyl_szafki")
    _koszyki(plan, czesci)
    czesci.update(galki_luzem(plan))
    yield 0.82, T("kontrola zderzeń brył")
    yield from _kontrola_krokami(plan, zespol, czesci, 0.82, 0.85)
    uwagi = []
    yield from _opony_ze_wzorem(plan, zespol, uwagi)
    yield 0.98, "raport"
    plan.uwagi += uwagi + _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _kroki_radia(plan, zespol):
    """Ścianki powstają jako pokrywy swoich pudełek i dopiero gotowe trafiają na profil."""
    uwagi, czesci, wym = [], zespol.czesci, plan.szafka
    yield 0.02, "korpus"
    czesci["korpus"] = radio.korpus(plan, uwagi)
    for i, (nr, panel) in enumerate(wym.panele.items()):
        yield 0.35 + 0.06 * i, pietra.opis(plan.projekt, nr).lower()
        for nazwa, s in _czesci_panelu(plan, panel, uwagi):
            czesci[nazwa] = s
            yield 0.35 + 0.06 * i, nazwa_czesci(nazwa, plan.projekt).lower()
    for i, q in enumerate(wym.pietra):
        nazwa = f"szuflada_{q.nr}"
        yield 0.70 + 0.1 * i / len(wym.pietra), nazwa_czesci(nazwa, plan.projekt).lower()
        czesci[nazwa] = szafka.szuflada(plan, q)
        for n in q.plan.czesci():
            yield 0.70 + 0.1 * i / len(wym.pietra), nazwa_czesci(n, plan.projekt).lower()
            czesci[n] = szafka.czesc_szuflady(q, n)
    for nazwa in radio.osobne(plan):
        yield 0.80, nazwa_czesci(nazwa, plan.projekt).lower()
        czesci[nazwa] = szafka.czesc(plan, nazwa)
    _koszyki(plan, czesci, uwagi=uwagi)
    czesci.update(galki_luzem(plan))
    yield 0.82, T("kontrola zderzeń brył")
    yield from _kontrola_krokami(plan, zespol, czesci, 0.82, 0.85)
    yield from _faktury(plan, zespol, uwagi)
    yield 0.98, "raport"
    plan.uwagi += uwagi + _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _czesci_panelu(plan, panel, uwagi, wybrane=lambda nazwa: True):
    """Generator par (nazwa, bryła): pokrywa pudełka z tym, co do niej należy, we współrzędnych radiostacji."""
    nr = panel.nazwa
    if nr in pietra.KONCE and wybrane("pokrywa"):
        yield f"pokrywa_{nr}", radio.pokrywa(plan, panel, uwagi)
    for n, s in _dodatkowe(panel.plan, wybrane):
        yield f"uszczelka_{nr}" if n == "uszczelka" else n, radio.na_miejsce(s, panel.uklad)


def _przenikania(zespol):
    return [("blad", "", T("{0}: części przenikają się o {1:.2f} mm³").format(opis, v)) for opis, v, dobrze in zespol.kontrola if not dobrze]


def _faktury(plan, zespol, uwagi):
    """Relief na siatkach części; bryły BREP pozostają gładkie i parametryczne."""
    yield from _opony_ze_wzorem(plan, zespol, uwagi)
    if not plan.projekt.get("faktury"):
        return
    try:
        from . import relief_siatka
    except ImportError:
        uwagi.append(("ostrzezenie", "", T("faktury wymagają biblioteki numpy, której nie ma w tym FreeCAD; powierzchnie zostały gładkie")))
        return
    napis = None if plan.szafka else konstrukcja.prostokat_napisu(plan)
    for i, klucz in enumerate(k for k in ("korpus", "pokrywa") if k in zespol.czesci):
        generator = relief_siatka.kroki_czesci(klucz, zespol.czesci[klucz], plan, uwagi, napis)
        siatka = None
        while True:
            try:
                yield 0.86 + 0.06 * i, next(generator)
            except StopIteration as koniec:
                siatka = koniec.value
                break
        if siatka is not None:
            zespol.faktury[klucz] = siatka


def _opony_ze_wzorem(plan, zespol, uwagi):
    """Skóra albo plaster miodu na gumie gałki powstaje od razu jako siatka."""
    if not any(k.rodzaj == "opona_galki" for k in plan.ksztalty):
        return
    yield 0.85, T("opony gałek")
    try:
        from . import galka
        zespol.faktury.update(galka.siatki(plan.ksztalty))
    except ImportError:
        uwagi.append(("ostrzezenie", "", T("wzór na oponie gałki wymaga biblioteki numpy, której nie ma w tym FreeCAD; opona została gładka")))


def _dodatkowe(plan, wybrane=lambda nazwa: True):
    """Generator par (nazwa, bryła), żeby między jedną częścią a drugą okno mogło się odświeżyć."""
    p = plan.p
    if p["uszczelnienie"]:
        yield "uszczelka", uszczelki.obwodowa(plan, konstrukcja.os_uszczelki(plan))
    for z in (z for z in plan.zlacza() if z.rodzaj == "okno" and z.element in plan.oprawy):
        yield f"uszczelka_szybki_{z.element}", uszczelki.szybki(plan.oprawy[z.element], wyprowadzenia.uklad_zlacza(z))
    for nazwa in filter(wybrane, plan.czesci()):
        yield nazwa, obudowa.czesc_dodatkowa(plan, nazwa)
    koszyki = {}
    _koszyki(plan, koszyki, wybrane)
    yield from koszyki.items()


def _koszyki(plan, czesci, wybrane=lambda nazwa: True, uwagi=None):
    if plan.komora:
        czesci.update(akumulator.czesci(plan, [] if uwagi is None else uwagi, wybrane))
    if plan.szafka and plan.komora:
        czesci.update(radio_plecy.czesci(plan, [] if uwagi is None else uwagi, wybrane))
    for u in plan.umieszczone.values():
        if u.postac.definicja.get("wydruk", {}).get("rodzaj") == "koszyk_18650" and wybrane(f"koszyk_{u.id}"):
            czesci.update(koszyk.czesci(u))


def zbuduj(projekt):
    z = Zespol(None)
    for _ in kroki(projekt, z):
        pass
    return z


def tylko_tpu(projekt):
    """Uszczelki, podkładki i zatyczki bez budowania korpusu: wynik jest po sekundzie, a nie po minucie.

    Nakładek na naroża tu nie ma, bo są odlewem gotowego korpusu.
    """
    z = Zespol(konstrukcja.zbuduj(projekt))
    z.czesci.update({n: s for n, s in galki_luzem(z.plan).items() if material(n) == "TPU"})
    if z.plan.luzem and projekt.get("bez_obudowy"):
        return z
    if z.plan.rura:
        z.czesci.update({n: rura.czesc(z.plan, n) for n in z.plan.czesci() if material(n) == "TPU"})
        return z
    if z.plan.szafka and z.plan.szafka.radio:
        for panel in z.plan.szafka.panele.values():
            z.czesci.update(_czesci_panelu(z.plan, panel, [], lambda nazwa: material(nazwa) == "TPU"))
        z.czesci.update({n: szafka.czesc(z.plan, n) for n in radio.osobne(z.plan) if material(n) == "TPU"})
        _koszyki(z.plan, z.czesci, lambda nazwa: material(nazwa) == "TPU")
        return z
    if z.plan.szafka:
        z.czesci.update({n: szafka.czesc_szuflady(q, n) for q in z.plan.szafka.pietra for n in q.plan.czesci() if material(n) == "TPU"})
        return z
    z.czesci.update(_dodatkowe(z.plan, lambda nazwa: material(nazwa) == "TPU"))
    return z


# ------------------------------------------------------------------ kontrola na bryłach

def _kontrola_krokami(plan, zespol, czesci, od, do):
    """Par jest kilkaset i razem trwają kilkadziesiąt sekund; bez przerw system uznałby FreeCAD za zawieszony i zaproponował jego zamknięcie."""
    pary = _pary(plan, czesci)
    zespol.kontrola = []
    for i, (opis, a, b) in enumerate(pary, 1):
        zespol.kontrola.append(_para(opis, a, b))
        yield od + (do - od) * i / len(pary), T("kontrola zderzeń brył: {0} z {1}").format(i, len(pary))


def kontrola(plan, czesci):
    """Wspólna objętość części między sobą i z podzespołami; elastyczne pomijamy, bo z założenia są ściśnięte."""
    return [_para(*q) for q in _pary(plan, czesci)]


def _pary(plan, czesci):
    sztywne = {k: _Bryla(s) for k, s in czesci.items() if material(k) != "TPU"}
    wynik = [(nazwa_czesci(a, plan.projekt) + T(" i ") + nazwa_czesci(b, plan.projekt), sztywne[a], sztywne[b])
             for i, a in enumerate(sztywne) for b in list(sztywne)[i + 1:] if not _skrecone(plan, a, b)]
    for u in plan.umieszczone.values():
        model = [_Bryla(s) for s in elementy.model(u)[0]]
        for klucz, s in sztywne.items():
            if klucz in (f"galka_{u.id}", f"swiatlowod_{u.id}", f"wskaznik_{u.id}", f"swiecacy_znak_{u.id}"):
                continue      # gałka jest wciśnięta na oś, a światłowód sam jest tym elementem
            wynik.append((nazwa_czesci(klucz, plan.projekt) + T(" i ") + u.e['nazwa'], s, model))
    return wynik


def _skrecone(plan, a, b):
    """Rura i to, co się na nią nakręca: zwoje celowo na siebie zachodzą, a ich luz sprawdzają testy na siatkach."""
    if not plan.rura or "korpus" not in (a, b):
        return False
    nakrecane = {f"nakretka_{s}" for s in ("lewa", "prawa")} | {f"dekielek_{d.nazwa}" for d in plan.rura.dekielki.values() if d.rodzaj == "wkrecany"}
    return bool({a, b} & nakrecane)


NAJWIECEJ_DOKLADNYCH = 60      # przy tylu bliskich ścianach bryły i tak się przeplatają


class _Bryla:
    """Kształt z zapamiętanymi granicami ścian: moletka ma ich tysiące, a pyta się o nie przy każdej parze."""

    def __init__(self, ksztalt):
        self.ksztalt, self.granice, self.sciany = ksztalt, ksztalt.BoundBox, ksztalt.Faces
        zakresy = [(b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax) for b in (s.BoundBox for s in self.sciany)]
        self.od, self.do = np.array(zakresy).reshape(-1, 6)[:, :3], np.array(zakresy).reshape(-1, 6)[:, 3:]
        self._pudlo = None

    @property
    def pudlo(self):
        """Granice jako bryła, minimalnie powiększone, żeby styk też się liczył."""
        if self._pudlo is None:
            b = self.granice
            self._pudlo = Part.makeBox(b.XLength + 0.02, b.YLength + 0.02, b.ZLength + 0.02, App.Vector(b.XMin - 0.01, b.YMin - 0.01, b.ZMin - 0.01))
        return self._pudlo

    def siega(self, inna):
        """Fałsz tylko wtedy, gdy na pewno nie ma tu styku: żadna ściana nie wchodzi w granice drugiej bryły, a one leżą na zewnątrz."""
        b = inna.granice
        w_zasiegu = np.all((self.od <= (b.XMax, b.YMax, b.ZMax)) & (self.do >= (b.XMin, b.YMin, b.ZMin)), axis=1)
        # Skośny pałąk ma ścianę w kształcie U, której granice obejmują cały panel; odrzuca ją dopiero jej płaszczyzna.
        bliskie = [s for s in (self.sciany[i] for i in np.flatnonzero(w_zasiegu)) if not _plaska(s) or b.isCutPlane(s.Surface.Position, s.Surface.Axis)]
        # Czoło profilu to ramka: jej płaszczyzna przecina wszystko na panelu, choć sama ściana biegnie tylko po brzegu. Dokładna odległość jest tańsza niż część wspólna brył.
        if len(bliskie) > NAJWIECEJ_DOKLADNYCH or any(s.distToShape(inna.pudlo)[0] < 1e-3 for s in bliskie):
            return True
        return self._otacza(b.Center + App.Vector(*OBOK_SRODKA))

    def _otacza(self, punkt):
        """Półprosta z punktu we wnętrzu przebija ściany nieparzystą liczbę razy. Pytamy o to tylko ściany na jej drodze; jądro przy moletce liczyłoby sekundę."""
        p = np.array(punkt)
        w_cieniu = (self.od <= p) & (self.do >= p)
        drogi = [np.all(np.delete(w_cieniu, os, axis=1), axis=1) for os in range(3)]
        if not all((d & (self.od[:, os] <= p[os])).any() and (d & (self.do[:, os] >= p[os])).any() for os, d in enumerate(drogi)):
            return False
        os = min(range(3), key=lambda i: drogi[i].sum())
        na_drodze = [self.sciany[i] for i in np.flatnonzero(drogi[os] & (self.do[:, os] >= p[os]))]
        if not all(_plaska(s) for s in na_drodze):
            return self.ksztalt.isInside(punkt, 1e-6, True)
        koniec = App.Vector(punkt)
        koniec[os] = self.do[:, os].max() + 1.0
        promien = Part.makeLine(punkt, koniec)
        return sum(s.distToShape(promien)[0] < 1e-7 for s in na_drodze) % 2 == 1


OBOK_SRODKA = 0.0137, 0.0071, 0.0193      # środek bryły lubi leżeć na osi symetrii, a tam półprosta trafiałaby w krawędzie ścian


def _plaska(s):
    return s.Surface.TypeId == "Part::GeomPlane"


def _para(opis, a, b):
    lista = b if isinstance(b, list) else [b]
    bliskie = [s for s in lista if a.granice.intersect(s.granice) and a.siega(s) and s.siega(a)]
    objetosc = sum(a.ksztalt.common(s.ksztalt).Volume for s in bliskie)
    return opis, objetosc, objetosc < DOPUSZCZALNE_PRZENIKANIE

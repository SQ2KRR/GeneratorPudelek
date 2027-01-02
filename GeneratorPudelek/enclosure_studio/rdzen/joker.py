"""Wzmocniona obudowa do transceivera Joker SDR konstrukcji SP9DK i SP9LVZ: wybory użytkownika i zestawy z nich złożone.

Wymiary wspólne z oryginałem to okna i otwory ekranów 7 i 1,9 cala oraz płytki
132,588 × 83,312 mm. Reszta jest własną propozycją do przymiarki.
"""

from dataclasses import dataclass, replace

from . import akumulator, joker_maly, tabliczka
from .radio_zestaw import PRZOD, SZCZELNA, ZEBRA, Gotowa
from enclosure_studio.jezyk import T

GRUPA = "joker"


@dataclass(frozen=True)
class Ekran:
    """Wyświetlacz i to, co narzuca przodowi radia."""

    nazwa: str
    typ: str
    szer: float                 # miejsce na panelu razem z sąsiednimi przyciskami
    wys: float                  # profilu
    ile: int = 1
    wariant: str = ""            # odmiana płytki z biblioteki
    z_przyciskami: bool = False  # ekran bez dotyku ma obok siebie przyciski

    @property
    def dotykowy(self):
        return not self.z_przyciskami and self.ile == 1


EKRANY = {
    "7": Ekran(T("7 cali"), "joker_lcd_7", 181.0, 124.0),
    "5": Ekran(T("5 cali"), "joker_lcd_5", 133.5, 104.0),
    "4_3": Ekran(T("4,3 cala"), "joker_lcd_43", 120.0, 104.0),
    "1_9": Ekran(T("1,9 cala, płytka LILYGO"), "joker_lcd_19", 155.0, 104.0, 1, "LILYGO", True),
    "1_9_wroom": Ekran(T("1,9 cala, płytka z modułem WROOM"), "joker_lcd_19", 155.0, 104.0, 1, "WROOM", True),
    "1_14": Ekran(T("1,14 cala, tylko do własnego programu"), "joker_lcd_114", 155.0, 104.0, 1, "", True),
    "2x1_9": Ekran(T("Dwa ekrany 1,9 cala naraz, propozycja"), "joker_lcd_19", 183.0, 104.0, 2, "LILYGO"),
}
EKRAN = {k: e.nazwa for k, e in EKRANY.items()}
GLOSNIK = {"przod": T("Z lewej strony ekranu, 77 mm"), "duzy": T("Z lewej strony ekranu, 102 mm"), "gora": T("Na górze"), "brak": T("Bez głośnika")}
ZEWNETRZNE = "zewnetrzne"
ZASILANIE = {ZEWNETRZNE: T("Zewnętrzne 13,8 V"), **{k: " ".join(v[1:][::-1]) for k, v in akumulator.RODZAJE.items()}}
SCIANKI = {"zebra": T("Żebra jak w radiatorze"), "molet_rombowy": T("Molet rombowy"), "kostka_terenowa": T("Kostka terenowa"), "plaster_miodu": T("Plaster miodu"), "gladka": T("Gładkie")}
OCHRONA = {"raczki": T("Moletowane rączki"), "oslony": T("Osłony po bokach ekranu"), "brak": T("Gładki przód")}
UCHWYT = {"palak": T("Obracany pałąk"), "brak": T("Bez uchwytu")}
PRZYCISKI = {9: T("Dziewięć, jak na nowszym panelu autorów"), 6: T("Sześć, jak w pierwszej wersji")}
WIELKOSC = {"pelny": T("Pełny, na duże płytki"), "mini": T("Mini, na dwie małe płytki"), "mikro": T("Mikro, na dwie małe płytki")}
PLYTEK = {4: "4 (2 + 2)", 5: "5 (3 + 2)", 6: "6 (3 + 3)", 7: "7 (4 + 3)", 8: "8 (4 + 4)"}
DYSTANSE = {25: "25 mm", 30: "30 mm"}

SMA_DO_TYLU = 90             # przewody w.cz. wychodzą z płytek w stronę gniazd antenowych
WYS_Z_TABLICZKA = 120.0      # dopiero wyżej pod głośnikiem zostaje miejsce na tabliczkę, a pod gałką na gniazda jedno pod drugim
SZER_WASKA = 229.0           # z kołnierzem panelu 252 mm, czyli jeden kawałek na stole 256 mm
GALKA, GALKA_WASKA, OD_EKRANU = 40.0, 36.0, 10.0      # gałka zachodzi nad brzeg modułu, bo za panelem obok niego mieści się sam enkoder
PRZY_BOKU, PRZY_RACZCE, ODSTEP = 8.5, 21.0, 5.0      # od ścianki profilu do pierwszego elementu i między elementami; w tym pasie mieści się skośna spoina panelu
GLOSNIKI = {"przod": ("77 mm", 88.0), "duzy": ("102 mm", 115.0)}      # rozmiar z biblioteki i szerokość miejsca razem z wieńcem
WYS_PELNA = 124.0           # najniższy profil, w którym mieści się głośnik 102 mm; tyle samo potrzebuje krótki panel tylny obok akumulatora
PRZYCISK, ROZSTAW_PRZYCISKOW = "przycisk_chwilowy_m12", 21.0      # rozstaw z panelu autorów
WSPOLNE = {**SZCZELNA, "radio_podpora": "nozki", "naroza": "kolnierz", "radio_podzial": True, "pietro_dno_gr": 3.0, "pietro_bok_wys": 6.0, "radio_zapas": 6.0, "radio_masa": 4.0}


@dataclass(frozen=True)
class Wybor:
    """Wszystko, o co pyta okno Jokera; każdą z tych rzeczy można potem zmienić także w zwykłym panelu."""

    glosnik: str = "przod"
    zasilanie: str = ZEWNETRZNE
    scianki: str = "zebra"
    ochrona: str = "raczki"
    uchwyt: str = "palak"
    plytek: int = 6
    dystans: int = 25
    ekran: str = "7"
    napis: str = tabliczka.DOMYSLNY_TEKST
    barwy: str = "grafit"
    przyciski: int = 9
    wielkosc: str = "pelny"

    @property
    def szeroka(self):
        """Głośnik obok ekranu robi z radia długą, płaską konsolę; bez niego zostaje jednoczęściowy profil."""
        return self.glosnik in GLOSNIKI

    @property
    def wys(self):
        # Przy akumulatorze zostaje z tyłu krótki panel bez kołnierza z jednej strony; niski i nierówno przykręcony uginałby się pod uszczelką.
        z_akumulatorem = self.zasilanie != ZEWNETRZNE and (not self.szeroka or not EKRANY[self.ekran].dotykowy)
        return max(EKRANY[self.ekran].wys, WYS_PELNA if self.glosnik == "duzy" or z_akumulatorem else 0.0)

    @property
    def niska(self):
        return self.wys < WYS_Z_TABLICZKA


def stosy(plytek):
    """Dwie kolumny jak w oryginale; pierwsza dostaje płytkę więcej, gdy liczba jest nieparzysta."""
    return [(plytek + 1) // 2, plytek // 2]


def zestaw(w, nazwa="Joker SDR", opis="", glebokosc=0.0):
    """Zamienia wybory w gotową radiostację, taką samą jak pozostałe na liście."""
    if w.wielkosc != "pelny":
        return joker_maly.zestaw(w, GRUPA, nazwa, opis)
    w = _dopasuj(w)
    ekran = EKRANY[w.ekran]
    elementy, warianty, galki, miejsca = {ekran.typ: ekran.ile}, {ekran.typ: ekran.wariant} if ekran.wariant else {}, {}, {}
    for ile in stosy(w.plytek):
        typ = f"joker_stos_{ile}"
        elementy[typ] = elementy.get(typ, 0) + 1
        warianty[typ] = DYSTANSE[w.dystans]
    _przod(w, elementy, warianty, galki, miejsca)
    _tyl(w, elementy, warianty, miejsca)
    return Gotowa(
        GRUPA, nazwa, opis, (szerokosc(w), w.wys, glebokosc), elementy, galki, warianty,
        {**(PRZOD if w.szeroka else {}), "gniazdo_mikrofonowe_8": "przod", "jack_35_panel": "przod", "tabliczka_logo": "przod" if _tabliczka_z_przodu(w) else "gora"}, _parametry(w), "uszczelniana",
        "gladka" if w.scianki == "zebra" else w.scianki, {"kratka": "siatka", "oprawa": "pierscien"}, {}, miejsca, (w.zasilanie, "x-") if w.zasilanie != ZEWNETRZNE else (),
        tuple((f"joker_stos_{ile}", SMA_DO_TYLU) for ile in stosy(w.plytek)), {"tabliczka_logo": {"tekst": w.napis}})


def _dopasuj(w):
    """Na wąskim przodzie obok ekranu i gałki nie ma już szerokości na rączki ani osłony."""
    return replace(w, ochrona="brak") if not w.szeroka else w


def _tabliczka_z_przodu(w):
    """Pod głośnikiem 77 mm w wysokim przodzie albo nad przyciskami, gdy ekran jest mały."""
    return EKRANY[w.ekran].z_przyciskami or w.glosnik == "przod" and not w.niska


def _brzeg(w):
    return PRZY_BOKU if w.ochrona == "brak" else PRZY_RACZCE


def szerokosc(w):
    """Profil z zewnątrz: tyle, ile zajmują obok siebie głośnik, ekran i gałka."""
    if not w.szeroka:
        return SZER_WASKA
    return 2 * (_brzeg(w) + WSPOLNE["sciana"]) + GLOSNIKI[w.glosnik][1] + EKRANY[w.ekran].szer + OD_EKRANU + GALKA / 2 + ODSTEP


def _parametry(w):
    p = {**WSPOLNE, "barwy": w.barwy, "radio_uchwyt": w.uchwyt, "radio_boki": "m8" if w.uchwyt == "palak" else "brak", "radio_raczki": {"raczki": "moletowane"}.get(w.ochrona, w.ochrona)}
    if w.scianki == "zebra":
        p.update(ZEBRA)
    if w.zasilanie != ZEWNETRZNE:
        p.update(radio_podpora="klejone", aku_styl="rowki", rozstaw_srub=26.0)      # tylna para nóżek stoi wtedy pod akumulatorem i skrzynką
    return p


def _przod(w, elementy, warianty, galki, miejsca):
    """Wszystko w jednym rzędzie: głośnik, ekran i gałka, a pod gałką gniazda. Dzięki temu radio jest płaskie."""
    elementy.update(enkoder_ec11=1, tabliczka_logo=1, jack_35_panel=2, gniazdo_mikrofonowe_8=1)
    sr, ekran = GALKA if w.szeroka else GALKA_WASKA, EKRANY[w.ekran]
    galki["enkoder_ec11"] = ("teren", sr, 20.0, {"obejma": "brak", "obciaznik": False})
    prawy = (szerokosc(w) / 2 - WSPOLNE["sciana"] - _brzeg(w)) if w.szeroka else min(106.0, (ekran.szer + OD_EKRANU + sr) / 2)
    galka = prawy - sr / 2
    srodek = galka - OD_EKRANU - ekran.szer / 2
    _pod_galka(w, galka, miejsca)
    _ekrany(w, srodek, elementy, warianty, miejsca)
    if w.glosnik != "brak":
        elementy["glosnik_okragly"], warianty["glosnik_okragly"] = 1, GLOSNIKI[w.glosnik][0] if w.szeroka else "77 mm"
    if not w.szeroka:
        miejsca["glosnik_okragly"] = ((0.0, 0.0),)
    glosnik = srodek - ekran.szer / 2 - ODSTEP - GLOSNIKI[w.glosnik][1] / 2 if w.szeroka else 0.0
    if w.szeroka:
        miejsca["glosnik_okragly"] = ((glosnik, 12.0 if w.glosnik == "przod" and not w.niska else 0.0),)
    if ekran.z_przyciskami:
        return
    z_przodu = _tabliczka_z_przodu(w)
    warianty["tabliczka_logo"] = "70 × 18 mm" if z_przodu else "90 × 24 mm"
    miejsca["tabliczka_logo"] = ((glosnik, -44.0 if z_przodu else -70.0 if w.szeroka else -80.0),)


def _pod_galka(w, x, miejsca):
    """W niskim przodzie gniazda słuchawek stoją obok siebie, a nie jedno pod drugim."""
    if w.niska:
        miejsca.update(enkoder_ec11=((x, 22.0),), jack_35_panel=((x - 4.5, -11.0), (x + 12.5, -11.0)), gniazdo_mikrofonowe_8=((x, -33.0),))
    else:
        miejsca.update(enkoder_ec11=((x, 29.0),), jack_35_panel=((x, -4.0), (x, -19.0)), gniazdo_mikrofonowe_8=((x, -42.0),))


def _ekrany(w, x, elementy, warianty, miejsca):
    """Duży ekran dotykowy zastępuje przyciski; przy małym stoją obok, jak u autorów, a przy dwóch małych w rzędzie pod spodem."""
    ekran = EKRANY[w.ekran]
    if ekran.z_przyciskami:
        bok, krok = x + ekran.szer / 2 - 45.0, ROZSTAW_PRZYCISKOW
        kolumna = x - ekran.szer / 2 + krok + 8.5
        elementy[PRZYCISK], warianty["tabliczka_logo"] = w.przyciski, "50 × 16 mm"
        rzedy, gora = w.przyciski // 3, 7.0 if w.przyciski == 9 else 0.0
        miejsca.update({ekran.typ: ((bok, 0.0),), PRZYCISK: tuple((kolumna + i * krok, gora - j * krok) for j in range(rzedy) for i in (-1, 0, 1)), "tabliczka_logo": ((kolumna, 32.0),)})
    elif ekran.ile == 2:
        elementy[PRZYCISK] = 8
        miejsca.update({ekran.typ: ((x - 46.5, 15.0), (x + 46.5, 15.0)), PRZYCISK: tuple((x + (i - 3.5) * ROZSTAW_PRZYCISKOW, -32.0) for i in range(8))})
    else:
        miejsca[ekran.typ] = ((x, 0.0),)


# Skrzynka obok akumulatora ma w szerokim radiu ok. 180 mm, a w wąskim 80 mm, więc gniazda stoją inaczej.
OBOK_AKUMULATORA = {"so239_kolnierz": ((-60.0, 24.0),), "gniazdo_gwintowane": ((-28.0, 24.0),), "usb_przelotowe_22": ((6.0, 24.0),), "radiator_aluminiowy": ((46.0, 0.0),), "zacisk_masy_m5": ((-60.0, -28.0),)}
OBOK_AKUMULATORA_WASKO = {"radiator_aluminiowy": ((-3.0, 23.0),), "so239_kolnierz": ((-19.0, -15.0),), "usb_przelotowe_22": ((11.0, -15.0),), "zacisk_masy_m5": ((-3.0, -38.0),)}


def _tyl(w, elementy, warianty, miejsca):
    """Antena i radiator PA z tyłu; przy akumulatorze zostaje na nie wąska skrzynka."""
    elementy.update(so239_kolnierz=1, gniazdo_gwintowane=1, usb_przelotowe_22=1, radiator_aluminiowy=1, zacisk_masy_m5=1)
    warianty["gniazdo_gwintowane"] = "BNC"
    if w.zasilanie == ZEWNETRZNE:
        elementy.update(xt60e_panel=1, bezpiecznik_5x20=1)
        warianty["radiator_aluminiowy"] = "80 × 60 mm"
        # Gniazdo USB jest najgłębsze, więc stoi ponad wieżami płytek; inaczej cała obudowa byłaby głębsza.
        rzad = 26.0 if w.niska else 36.0
        miejsca.update(so239_kolnierz=((-86.0, rzad),), gniazdo_gwintowane=((-52.0, rzad),), usb_przelotowe_22=((-14.0, rzad),), radiator_aluminiowy=((57.0, 8.0 if w.niska else 18.0),),
                       zacisk_masy_m5=((-86.0, -rzad),), xt60e_panel=((-52.0, -rzad),), bezpiecznik_5x20=((-14.0, -rzad),))
    else:
        warianty["radiator_aluminiowy"] = "40 × 40 mm"
        miejsca.update(OBOK_AKUMULATORA if w.szeroka else OBOK_AKUMULATORA_WASKO)
        if not w.szeroka:
            del elementy["gniazdo_gwintowane"], warianty["gniazdo_gwintowane"]      # drugie gniazdo antenowe wypchnęłoby śruby panelu z ich miejsc


WYBORY = {
    "joker_terenowy": Wybor(),
    "joker_duzy": Wybor("duzy", scianki="molet_rombowy", ochrona="brak", barwy="fioletowy"),
    "joker_akumulator": Wybor(zasilanie="pap204a1", scianki="kostka_terenowa", ochrona="oslony", barwy="oliwkowy"),
    "joker_waski": Wybor("gora", ochrona="brak", barwy="piaskowy"),
    "joker_5": Wybor(ekran="5", scianki="molet_rombowy", barwy="czarny"),
    "joker_43": Wybor(ekran="4_3", scianki="plaster_miodu", ochrona="oslony", barwy="piaskowy"),
    "joker_klasyczny": Wybor(ekran="1_9", ochrona="brak", barwy="fioletowy"),
    "joker_114": Wybor(ekran="1_14", scianki="kostka_terenowa", przyciski=6, barwy="oliwkowy"),
    "joker_mini": Wybor(ekran="1_9", ochrona="brak", barwy="grafit", przyciski=6, wielkosc="mini"),
    "joker_mikro": Wybor("brak", ekran="1_9", scianki="molet_rombowy", ochrona="brak", uchwyt="brak", barwy="fioletowy", przyciski=6, wielkosc="mikro"),
}
OPISY = {
    "joker_terenowy": (T("Joker terenowy"), T("Płaski i szeroki: głośnik 77 mm, ekran 7 cali i gałka w jednym rzędzie między moletowanymi rączkami. Żebra na ściankach, z boku pałąk."), 250.0),
    "joker_duzy": (T("Joker z dużym głośnikiem"), T("Głośnik 102 mm z lewej strony ekranu, gładki przód, molet na ściankach i obracany pałąk."), 250.0),
    "joker_akumulator": (T("Joker z akumulatorem"), T("Parkside Performance 4 Ah schowany w tylnym narożu. Po jego zdjęciu elektronika zostaje za pełną ścianą."), 300.0),
    "joker_waski": (T("Joker wąski"), T("Profil i panele w jednym kawałku na stole 256 mm. Głośnik 77 mm i tabliczka na górze, z przodu ekran i gałka."), 250.0),
    "joker_5": (T("Joker 5 cali"), T("Niższy i węższy, z ekranem 5 cali. Moletowane rączki z przodu, molet na ściankach i obracany pałąk."), 250.0),
    "joker_43": (T("Joker 4,3 cala"), T("Najmniejszy z dotykowych: ekran 4,3 cala między osłonami, plaster miodu na ściankach i obracany pałąk."), 250.0),
    "joker_klasyczny": (T("Joker klasyczny 1,9 cala"), T("Pierwsza wersja Jokera: mały ekran, dziewięć przycisków i enkoder, jak na panelu autorów. Obok głośnik 77 mm, na ściankach żebra."), 250.0),
    "joker_114": (T("Joker 1,14 cala"), T("Najmniejszy ekran i sześć przycisków, między moletowanymi rączkami. Program autorów obsługuje tylko 1,9 cala, więc ten zestaw jest do własnego oprogramowania."), 250.0),
    "joker_mini": (T("Joker Mini"), T("Na dwie małe płytki: głośnik 50 mm, sześć przycisków, ekran 1,9 cala i gałka. Profil i panele w jednym kawałku."), 150.0),
    "joker_mikro": (T("Joker Mikro"), T("Kieszonkowy, na dwie małe płytki: trzy przyciski, ekran 1,9 cala i gałka. Bez głośnika i bez uchwytu."), 125.0),
}
GOTOWE = {k: zestaw(w, *OPISY[k]) for k, w in WYBORY.items()}

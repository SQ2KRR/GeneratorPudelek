"""Otwory w ściankach dla złączy, okna wyświetlaczy, zatyczki i osłony.

Otwór wynika z położenia złącza, nie z osobnych współrzędnych: przesunięcie
płytki zawsze przesuwa też jej wyprowadzenie.
"""

from . import akumulator, dioda, ekran_dotykowy, gniazdo_anteny, klapka, kratka, oprawa, pancerz, przycisk, sterowanie, tabliczka, uszczelka_zlacza, uszczelki_otworow
from .ksztalty import DODAJ, OTWOR, pryzmat, pudlo, walec
from .przestrzen import BOCZNE, SCIANY, Uklad, iloczyn, uklad_osi, wektorowy
from enclosure_studio.jezyk import T

LUZ_OTWORU = 0.3
LUZ_WTYCZKI = 0.3
MIN_PRZEGRODA = 0.8
FAZA_OTWORU = 0.6
WYJSCIE = 12.0     # zapas cięcia na zewnątrz: przechodzi też przez żebra i kołnierz
TRYBY = {
    "auto": T("Otwór dopasowany"), "przelot": T("Otwór na całą wtyczkę"),
    "zatyczka": T("Otwór z zatyczką TPU"), "wewnatrz": T("Wtyczka w środku obudowy"), "przycisk": T("Drukowany przycisk"), "brak": T("Bez otworu"),
    "przeswit": T("Prześwit przez cienką pokrywę"), "swiatlowod": T("Światłowód"), "okienko": T("Okienko"),
}
TRYBY_RODZAJU = {"okno": ("auto", "brak"), "dostep": ("auto", "przycisk", "brak"), "sterowanie": ("auto", "brak"), "dlawik": ("auto", "brak"), "antena": ("auto", "brak"), "glosnik": ("auto", "brak"), "tabliczka": ("auto", "brak"),
                "dioda": ("brak", "przeswit", "swiatlowod", "okienko", "auto")}


def tryby(rodzaj, z_wtyczka=True):
    """Sposoby wyprowadzenia, które mają sens dla danego rodzaju złącza."""
    dozwolone = TRYBY_RODZAJU.get(rodzaj, ("auto", "przelot", "zatyczka", "wewnatrz", "brak") if z_wtyczka else ("auto", "brak"))
    return {k: TRYBY[k] for k in dozwolone}


def _profil(czesc, dzialanie, ksztalt, luz, z0, z1, uklad, opis, wlasciciel, rozszerzenie=0.0):
    if ksztalt["ksztalt"] == "okrag":
        return walec(czesc, dzialanie, 0, 0, ksztalt["srednica"] / 2 + luz, z0, z1, uklad, opis, wlasciciel, rozszerzenie)
    s, w = ksztalt["szer"] / 2 + luz, ksztalt["wys"] / 2 + luz
    r = min(ksztalt.get("r", 0) + luz, s, w)
    return pudlo(czesc, dzialanie, -s, -w, s, w, z0, z1, uklad, opis, wlasciciel, r, rozszerzenie)


def uklad_zlacza(z):
    return uklad_osi(z.punkt, z.szerokosc, z.wysokosc, z.os)


def licowania(z, granice, grubosc):
    """Położenie wewnętrznego i zewnętrznego lica ścianki, liczone wzdłuż osi złącza od jego czoła."""
    wewnatrz = granice[z.sciana] - iloczyn(z.punkt, SCIANY[z.sciana])
    return wewnatrz, wewnatrz + grubosc


def otwory(p, z, granice, wkrety=None, zlacza=()):
    """Kształty wycinane dla jednego złącza oraz uwagi (poziom, treść). `zlacza` to wszystkie złącza obudowy: sąsiedni mankiet może się nie zmieścić."""
    if not z.otwarte or z.sciana == "pokrywa" and p["rodzaj_pokrywy"] == "brak":
        return [], []      # nad szufladą nie ma pokrywy, w której dałoby się coś wyciąć
    if z.sciana is None:
        return [], [("blad", T("{0}: złącze nie jest skierowane prostopadle do ścianki").format(z.nazwa))]
    if z.rodzaj == akumulator.RODZAJ:
        return [], []      # okno na przewody i śruby komory leżą w dnie, a wycina je plan
    if z.rodzaj == "okno":
        return _okno(p, z, granice)
    if dioda.wystepuje(z):
        return [], []      # sąsiednie diody mają wspólną tulejkę, więc buduje ją plan
    if z.rodzaj == "dostep":
        return _dostep(p, z, granice, wkrety, zlacza)
    if z.rodzaj in ("dlawik", gniazdo_anteny.RODZAJ):
        # Kołnierz dławika i pole anteny zależą od brzegu pokrywy, więc buduje je plan; tu sprawdzamy samo położenie.
        return [], _uwagi_polozenia(z, licowania(z, granice, p["sciana"])[0])
    if z.rodzaj == kratka.RODZAJ:
        czesc, grubosc = _czesc_i_grubosc(p, z)
        return kratka.otwory(p, z, *licowania(z, granice, grubosc), czesc, uklad_zlacza(z), wkrety)
    if z.rodzaj == tabliczka.RODZAJ:
        czesc, grubosc = _czesc_i_grubosc(p, z)
        return tabliczka.otwory(z, *licowania(z, granice, grubosc), czesc, uklad_zlacza(z))
    if z.rodzaj == "sterowanie":
        czesc, grubosc = _czesc_i_grubosc(p, z)
        return _sterowanie(p, z, *licowania(z, granice, grubosc), czesc, uklad_zlacza(z))
    return _zlacze(p, z, granice, zlacza)


def otwor_na_wtyczke(z, od, do):
    """Przejście na całą wtyczkę przez następną ściankę, np. bok szafki, w której siedzi szuflada."""
    return _profil("korpus", OTWOR, z.wtyczka or z.gniazdo, 2 * LUZ_WTYCZKI, od, do, uklad_zlacza(z), T("{0}: przelot").format(z.nazwa), z.element)


def _sterowanie(p, z, wew, zew, czesc, u):
    """Otwór elementu sterującego i uszczelka pod jego korpusem albo kołnierzem."""
    ksztalty, uwagi = sterowanie.otwory(p, z, wew, zew, czesc, u, _profil)
    rodzaj = uszczelki_otworow.rodzaj(p, z)
    if rodzaj == "podkladka":
        wneka = sum(abs(k.z1 - k.z0) - 1.0 for k in ksztalty if k.opis == f"{z.nazwa}: wnęka")
        nowe, dodatkowe = uszczelki_otworow.podkladka(z, wew, zew - wew, wneka, czesc, u, _profil)
        return ksztalty + nowe, uwagi + dodatkowe
    return ksztalty + (uszczelki_otworow.ramka(z, zew, czesc, u, _profil) if rodzaj == "ramka" else []), uwagi


def _czesc_i_grubosc(p, z):
    return {"pokrywa": "pokrywa"}.get(z.sciana, "korpus"), {"pokrywa": p["pokrywa"], "dno": p["dno"]}.get(z.sciana, p["sciana"])


def _zlacze(p, z, granice, zlacza):
    czesc, grubosc = _czesc_i_grubosc(p, z)
    wew, zew = licowania(z, granice, grubosc)
    u, uwagi = uklad_zlacza(z), _uwagi_polozenia(z, wew)
    luz = LUZ_OTWORU + p["kompensacja_otworow"] / 2
    mankiet = uszczelki_otworow.rodzaj(p, z) == "mankiet"
    przeszkoda = uszczelki_otworow.przeszkoda_mankietu(p, z, zlacza) if mankiet else ""
    if przeszkoda:
        uwagi.append(("ostrzezenie", f"{z.nazwa}: {przeszkoda}"))
    if z.tryb == "przelot" and z.wtyczka:
        if mankiet and not przeszkoda:
            return uszczelki_otworow.mankiet(p, z, wew, zew, u, _profil), uwagi
        return [_profil(czesc, OTWOR, z.wtyczka, LUZ_WTYCZKI, wew - 1, zew + WYJSCIE, u, T("{0}: przelot").format(z.nazwa), z.element)], uwagi
    ksztalty = [_profil(czesc, OTWOR, z.gniazdo, luz, wew - 1, zew + WYJSCIE, u, T("{0}: gniazdo").format(z.nazwa), z.element)]
    if uszczelki_otworow.rodzaj(p, z) == "korek":
        return ksztalty + uszczelki_otworow.korek(z, wew, zew, luz, u, _profil), uwagi
    if uszczelka_zlacza.wystepuje(p, z):
        return _z_pierscieniem(z, ksztalty, uwagi, wew, zew, u)
    if not z.wtyczka or z.wtyk_od_czola >= zew - 0.05:
        return ksztalty, uwagi
    przegroda = z.wtyk_od_czola - wew
    if przegroda < MIN_PRZEGRODA - 1e-6:
        uwagi.append(("ostrzezenie", T("{0}: zostaje tylko {1:.1f} mm ścianki wokół gniazda").format(z.nazwa, max(przegroda, 0))))
    if mankiet and not przeszkoda:
        return ksztalty + uszczelki_otworow.mankiet(p, z, wew, zew, u, _profil), uwagi
    ksztalty.append(_profil(czesc, OTWOR, z.wtyczka, LUZ_WTYCZKI, max(z.wtyk_od_czola, wew - 1), zew + WYJSCIE, u,
                            T("{0}: kieszeń wtyczki").format(z.nazwa), z.element))
    return ksztalty, uwagi


def _z_pierscieniem(z, ksztalty, uwagi, wew, zew, u):
    """Od środka wnęka na pierścień TPU, od zewnątrz kieszeń nakrętki; przegroda między nimi przenosi docisk."""
    q = uszczelka_zlacza.dla_zlacza(z)
    ksztalty += uszczelka_zlacza.ksztalty(z, q, wew, u)
    kieszen = z.wtyk_od_czola + LUZ_WTYCZKI - uszczelka_zlacza.LUZ_NAKRETKI if z.wtyczka else zew
    if kieszen < zew - 0.05:
        ksztalty.append(_profil("pokrywa" if z.sciana == "pokrywa" else "korpus", OTWOR, z.wtyczka, LUZ_WTYCZKI, kieszen, zew + WYJSCIE, u, T("{0}: kieszeń wtyczki").format(z.nazwa), z.element))
    przegroda = min(kieszen, zew) - uszczelka_zlacza.dno_wneki(z, q)
    uwagi += uszczelka_zlacza.za_gruba(z, q, przegroda, MIN_PRZEGRODA)
    uwagi += [(poziom, f"{z.nazwa}: {tresc}") for poziom, tresc in uszczelka_zlacza.uwagi(q, z.uszczelka["gwint"])]
    return ksztalty, uwagi


def _dostep(p, z, granice, wkrety=None, zlacza=()):
    """Mały otwór w pokrywie nad przyciskiem, na cienki wkrętak lub spinacz; w ściance i w czole szuflady zwykły otwór, np. na czujnik."""
    if z.sciana in BOCZNE:
        wew, zew = licowania(z, granice, p["sciana"])
        return [_profil("korpus", OTWOR, z.gniazdo, p["kompensacja_otworow"] / 2, wew - 1, zew + WYJSCIE, uklad_zlacza(z), T("{0}: otwór").format(z.nazwa), z.element)], []
    if z.sciana != "pokrywa":
        return [], [("blad", T("{0}: przycisk nie jest zwrócony do pokrywy").format(z.nazwa))]
    wew, zew = licowania(z, granice, p["pokrywa"])
    u = uklad_zlacza(z)
    if z.tryb == "przycisk":
        miejsce = min(abs(z.punkt["xy".index(s[0])] - granice[s] * SCIANY[s]["xy".index(s[0])]) for s in ("x-", "x+", "y-", "y+"))
        if klapka.wystepuje(p, z):
            return klapka.ksztalty(p, z, zlacza, wew, zew, u, miejsce)
        return przycisk.ksztalty(p, z, wew, zew, u, miejsce, wkrety)
    otwor = [_profil("pokrywa", OTWOR, z.gniazdo, p["kompensacja_otworow"] / 2, wew - 5, zew + 1, u, z.nazwa, z.element),
             _profil("pokrywa", OTWOR, z.gniazdo, 0.0, zew - FAZA_OTWORU, zew + 0.001, u, f"faza: {z.nazwa}", z.element, FAZA_OTWORU)]
    korek = uszczelki_otworow.korek(z, wew, zew, p["kompensacja_otworow"] / 2, u, _profil) if uszczelki_otworow.rodzaj(p, z) == "korek" else []
    return otwor + korek, []


def _uwagi_polozenia(z, wew):
    cofniecie = wew - z.sciana_od_czola
    if cofniecie > 0.25:
        rada = T("podnieś element o {0:.1f} mm").format(cofniecie) if z.sciana == "pokrywa" else T("użyj „Dosuń do ścianki”")
        return [("ostrzezenie", T("{0}: złącze jest cofnięte o {1:.1f} mm od właściwego położenia; {2}").format(z.nazwa, cofniecie, rada))]
    if cofniecie < -0.05:
        return [("blad", T("{0}: złącze wchodzi w ściankę o {1:.1f} mm za głęboko").format(z.nazwa, -cofniecie))]
    return []


def _okno_w_sciance(p, z, granice):
    """Okno w ściance bocznej albo w czole szuflady: samo wycięcie ze skosem, bez szybki, bo na cienkiej ściance nie ma dla niej miejsca."""
    wew, zew = licowania(z, granice, p["sciana"])
    u, m, faza = uklad_zlacza(z), margines_okna(p, z), min(p["sciana"] * 0.5, 1.2)
    ksztalty = [_profil("korpus", OTWOR, z.gniazdo, m, wew - 0.5, zew + WYJSCIE, u, T("{0}: okno").format(z.nazwa), z.element),
                _profil("korpus", OTWOR, z.gniazdo, m, zew - faza, zew + 0.001, u, T("faza okna"), z.element, faza)]
    return ksztalty, _uwagi_polozenia(z, wew)


def _okno(p, z, granice):
    if z.sciana in BOCZNE:
        return _okno_w_sciance(p, z, granice)
    if z.sciana != "pokrywa":
        return [], [("blad", T("{0}: wyświetlacz musi patrzeć w pokrywę albo w ściankę").format(z.nazwa))]
    wew, zew = licowania(z, granice, p["pokrywa"])
    uwagi = []
    if wew < z.sciana_od_czola - 0.05:
        uwagi.append(("blad", T("{0}: szkło jest {1:.1f} mm od pokrywy, potrzeba {2:.1f} mm; szkła nie wolno dociskać").format(z.nazwa, max(wew, 0), z.sciana_od_czola)))
    u, m = uklad_zlacza(z), margines_okna(p, z)
    if z.szklo and (z.gniazdo["szer"] + 2 * m > z.szklo["szer"] + 0.01 or z.gniazdo["wys"] + 2 * m > z.szklo["wys"] + 0.01):
        uwagi.append(("ostrzezenie", T("{0}: okno {1:.1f} × {2:.1f} mm jest większe od szkła {3:.1f} × {4:.1f} mm; zmniejsz margines okna przy tym wyświetlaczu").format(z.nazwa, z.gniazdo['szer'] + 2 * m, z.gniazdo['wys'] + 2 * m, z.szklo['szer'], z.szklo['wys'])))
    if ekran_dotykowy.dotykowy(z):
        ksztalty, dodatkowe = ekran_dotykowy.otwory(p, z, m, wew, zew, u)
        return ksztalty, uwagi + dodatkowe
    if oprawa.uzywana(p):
        return [], uwagi      # kieszeń i ramka zależą od rowka pod pokrywą, więc buduje je plan
    ramka = p["ramka_okna_wys"] if p["ramka_okna"] else 0.0
    ksztalty = [_profil("pokrywa", OTWOR, z.gniazdo, m, wew - 0.5, zew + ramka + 1, u, z.nazwa, z.element)]
    if ramka:
        brzeg = m + (p["szybka_zakladka"] if p["szybka"] else 0.0)
        otwor = z.gniazdo["szer"] / 2 + brzeg, z.gniazdo["wys"] / 2 + brzeg, z.gniazdo.get("r", 0.0) + brzeg
        ksztalty += pancerz.ramka_okna(p, z, otwor, zew, u)
    if p["szybka"]:
        gleb = glebokosc_szybki(p)
        if p["pokrywa"] - gleb < 1.0:
            uwagi.append(("blad", T("{0}: pod szybką zostaje {1:.1f} mm pokrywy; pogrub pokrywę").format(z.nazwa, p['pokrywa'] - gleb)))
        ksztalty.append(_profil("pokrywa", OTWOR, z.gniazdo, m + p["szybka_zakladka"], zew - gleb, zew + ramka + 1, u, T("gniazdo szybki"), z.element))
        return ksztalty, uwagi
    faza = min(p["pokrywa"] * 0.6, 1.8, p["ramka_okna_szer"] - 1.2 if ramka else 9.0)
    ksztalty.append(_profil("pokrywa", OTWOR, z.gniazdo, m, zew + ramka - faza, zew + ramka + 0.001, u, T("faza okna"), z.element, faza))
    return ksztalty, uwagi


def margines_okna(p, z):
    """Margines wpisany przy wyświetlaczu, potem z biblioteki, a na końcu wspólny dla projektu."""
    return z.ustawienia.get("margines", p["okno_margines"])


def glebokosc_szybki(p):
    """Szybka licuje z pokrywą, gdy jej uszczelka jest ściśnięta o piątą część."""
    return p["szybka_gr"] + 0.8 * p["szybka_uszczelka"]


def szybka(p, z, granice):
    """Szybka i jej uszczelka ramkowa: (część, kształt) w położeniu zmontowanym."""
    _, zew = licowania(z, granice, p["pokrywa"])
    u, m = uklad_zlacza(z), margines_okna(p, z)
    brzeg = m + p["szybka_zakladka"] - 0.2
    dol = zew - glebokosc_szybki(p)
    return [_profil(f"szybka_{z.element}", DODAJ, z.gniazdo, brzeg, dol + 0.8 * p["szybka_uszczelka"], zew, u, "szybka", z.element),
            _profil(f"uszczelka_szybki_{z.element}", DODAJ, z.gniazdo, brzeg - 0.1, dol, dol + 0.8 * p["szybka_uszczelka"], u, T("uszczelka szybki"), z.element),
            _profil(f"uszczelka_szybki_{z.element}", OTWOR, z.gniazdo, m + 0.3, dol - 1, zew + 1, u, T("światło okna"), z.element)]


def zatyczka(p, z, granice):
    """Zatyczka TPU wypełniająca kieszeń wtyczki, z kołnierzem i uchwytem."""
    wew, zew = licowania(z, granice, p["sciana"])
    u, czesc = uklad_zlacza(z), f"zatyczka_{z.element}"
    dno = max(z.wtyk_od_czola, wew + 0.2)
    wtyczka = z.wtyczka or z.gniazdo
    return [_profil(czesc, DODAJ, wtyczka, LUZ_WTYCZKI - 0.05, dno, zew + 0.2, u, "korek", z.element),
            _profil(czesc, DODAJ, wtyczka, LUZ_WTYCZKI + 1.8, zew, zew + 1.6, u, T("kołnierz zatyczki"), z.element)]


def oslony_grupy(p, zlacza, granice, dol, plaska):
    """Dwa boczne wsporniki osłaniające wtyczki przy jednej ściance; bez dachu, więc bez podpór w druku.

    `plaska` to zakres prostej części ścianki. Wspornik za nią wisiałby obok zaokrąglonego naroża, więc odpada.
    """
    sciana = zlacza[0].sciana
    os = SCIANY[sciana]
    i = 0 if os[0] else 1
    b = 1 - i
    polowy = [(z.wtyczka or z.gniazdo) for z in zlacza]
    szer = [k.get("szer", k.get("srednica")) / 2 for k in polowy]
    wys = [k.get("wys", k.get("srednica")) / 2 for k in polowy]
    od = min(z.punkt[b] - s for z, s in zip(zlacza, szer)) - 2.5
    do = max(z.punkt[b] + s for z, s in zip(zlacza, szer)) + 2.5
    szczyt = max(z.punkt[2] + w for z, w in zip(zlacza, wys)) + 2 + p["oslona_wys"]
    miejsca = [a for a in (od - 2.4, do) if a >= plaska[0] - 0.01 and a + 2.4 <= plaska[1] + 0.01]
    lico = granice[sciana] + p["sciana"] - 0.4
    h = p["oslona_wys"] + 0.4
    punkty = [(lico, dol), (lico + h, dol), (lico + h, szczyt - h), (lico, szczyt)]
    # Pryzmat rysujemy w płaszczyźnie (normalna ścianki, z) i wyciągamy wzdłuż ścianki.
    wzdluz = (0, 1, 0) if i == 0 else (1, 0, 0)
    u = uklad_osi((0, 0, 0), os, (0, 0, 1), wzdluz)
    if iloczyn(tuple(u.obrot[k][0] for k in range(3)), os) < 0:
        u = Uklad(tuple((os[k], (0, 0, 1)[k], -wzdluz[k]) for k in range(3)))
        miejsca = [-a - 2.4 for a in miejsca]
    return [pryzmat("korpus", DODAJ, punkty, a, a + 2.4, u, T("osłona złącza")) for a in miejsca]


def kolnierz_grupy(p, zlacza, granice, dol, gora, plaska, margines=2.5):
    """Jeden kołnierz wokół sąsiednich złączy, ścięty na brzegach, przycięty do płaskiej części ścianki."""
    z0 = zlacza[0]
    osie = Uklad(tuple((z0.szerokosc[i], z0.wysokosc[i], z0.os[i]) for i in range(3)))
    os_z = 1 if abs(z0.wysokosc[2]) > 0.5 else 0
    pola = []
    for z in zlacza:
        k = z.wtyczka or z.gniazdo
        s, w = k.get("szer", k.get("srednica")) / 2 + margines, k.get("wys", k.get("srednica")) / 2 + margines
        a, b = iloczyn(z.punkt, z0.szerokosc), iloczyn(z.punkt, z0.wysokosc)
        pola.append([a - s, b - w, a + s, b + w])
    x0, y0, x1, y1 = min(q[0] for q in pola), min(q[1] for q in pola), max(q[2] for q in pola), max(q[3] for q in pola)
    brzegi = sorted(iloczyn(z0.szerokosc if os_z else z0.wysokosc, (a, a, 0)) for a in plaska)
    if os_z:
        x0, x1 = max(x0, brzegi[0]), min(x1, brzegi[1])
        y0, y1 = max(y0, dol + p["kolnierz_wys"]), min(y1, gora - 0.5)
    else:
        y0, y1 = max(y0, brzegi[0]), min(y1, brzegi[1])
    if x1 - x0 < 3 or y1 - y0 < 3:
        return []
    if iloczyn(wektorowy(z0.szerokosc, z0.wysokosc), z0.os) < 0:
        # Układ złącza bywa lewoskrętny; wtedy odwracamy kierunek szerokości.
        osie, x0, x1 = Uklad(tuple((-z0.szerokosc[i], z0.wysokosc[i], z0.os[i]) for i in range(3))), -x1, -x0
    lico, wys = granice[z0.sciana] + p["sciana"], p["kolnierz_wys"]
    skos = min(wys * 0.8, (y1 - y0) / 4)
    return [pudlo("korpus", DODAJ, x0 + skos, y0 + skos, x1 - skos, y1 - skos, lico + wys, lico - 0.3, osie, T("kołnierz złącza"), r=2.0, rozszerzenie=skos)]


def obwiednia_wtyczki(z):
    """Miejsce potrzebne na wtyczkę i początek przewodu na zewnątrz obudowy."""
    if not z.wtyczka:
        return None
    ksztalt = dict(z.wtyczka)
    return _profil("", DODAJ, ksztalt, 0.0, max(z.wtyk_od_czola, 0), z.wtyk_od_czola + ksztalt["dlugosc"],
                   uklad_zlacza(z), f"wtyczka: {z.nazwa}", z.element).bryla("serwis")

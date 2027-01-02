"""Tabliczka na logo: osobna płytka wklejana we wgłębienie ścianki.

Wgłębienie nie przechodzi na wylot, więc tabliczka nie psuje szczelności.
Litery i ramka są wypukłe: wystarczy zmienić filament na ostatnie warstwy,
żeby wyszły w drugim kolorze, także bez podajnika.
"""

from . import pismo
from .ksztalty import DODAJ, OTWOR, Ksztalt, obrecz, pudlo
from enclosure_studio.jezyk import T

RODZAJ, CZESC = "tabliczka", "tabliczka"
DOMYSLNY_TEKST = "JOKER SDR"
WGLEBIENIE, POD_SPODEM = 1.6, 1.6        # głębokość gniazda i tyle ścianki, ile musi pod nim zostać
LUZ, WYPUKLOSC, ZATOPIENIE = 0.2, 0.8, 0.2
RAMKA, OD_BRZEGU, OD_RAMKI = 1.2, 1.0, 1.6
POLE = 2.0                               # gładki pas wokół tabliczki, na którym nie ma żeber ani wzoru
NAJMNIEJSZE_LITERY = 4.0                 # niższe gubi dysza 0,4 mm
OPIS, OPIS_GNIAZDA = T("tabliczka"), T("gniazdo tabliczki")


def polowy(z):
    """(pół szerokości, pół wysokości) miejsca, które tabliczka zajmuje na ściance."""
    return z.gniazdo["szer"] / 2 + POLE, z.gniazdo["wys"] / 2 + POLE


def tekst(z):
    return z.ustawienia.get("tekst", "").strip()


def wysokosc_liter(napis, szer, wys):
    """Największe litery, które mieszczą się w ramce."""
    brzeg = 2 * (OD_BRZEGU + RAMKA + OD_RAMKI)
    szerokosc_1, dol, gora = pismo.obrys(napis, 1.0)
    return min((szer - brzeg) / szerokosc_1, (wys - brzeg) / (gora - min(dol, 0.0)))


def otwory(z, wew, zew, czesc, u):
    """Gniazdo w ściance o grubości zew − wew, sama tabliczka i uwagi (poziom, treść)."""
    a, b, r, e = z.gniazdo["szer"] / 2, z.gniazdo["wys"] / 2, z.gniazdo["r"], z.element
    dno = zew - min(WGLEBIENIE, zew - wew - POD_SPODEM)
    if dno > zew - 0.6:
        return [], [("blad", T("ścianka jest za cienka na gniazdo tabliczki; daj jej co najmniej {0:g} mm").format(POD_SPODEM + 0.6))]
    lico, nazwa = zew + z.panel["wystaje"], f"{CZESC}_{e}"
    ksztalty = [
        pudlo(czesc, OTWOR, -a - POLE, -b - POLE, a + POLE, b + POLE, zew, zew + 15.0, u, OPIS_GNIAZDA, e, rozszerzenie=15.0),
        pudlo(czesc, OTWOR, -a - LUZ, -b - LUZ, a + LUZ, b + LUZ, dno, zew + 1.0, u, OPIS_GNIAZDA, e, r=r + LUZ),
        pudlo(nazwa, DODAJ, -a, -b, a, b, dno, lico, u, OPIS, e, r=r),
        obrecz(nazwa, DODAJ, -a + OD_BRZEGU, -b + OD_BRZEGU, a - OD_BRZEGU, b - OD_BRZEGU, max(r - OD_BRZEGU, 0.5), RAMKA, lico - ZATOPIENIE, lico + WYPUKLOSC, u, OPIS, e),
    ]
    napis = tekst(z)
    if not napis:
        return ksztalty, []
    wys = wysokosc_liter(napis, 2 * a, 2 * b)
    ksztalty.append(Ksztalt(nazwa, DODAJ, "tekst", (0.0, 0.0, pismo.obrys(napis, wys)[0], wys, napis), lico - ZATOPIENIE, lico + WYPUKLOSC, u, OPIS, e))
    uwagi = [("ostrzezenie", T("litery na tabliczce mają tylko {0:.1f} mm; skróć tekst albo weź większą tabliczkę").format(wys))] if wys < NAJMNIEJSZE_LITERY else []
    return ksztalty, uwagi

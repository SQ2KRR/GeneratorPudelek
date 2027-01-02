"""Okno ekranu dotykowego: uszczelka TPU leży wprost na szkle, a brzeg okna jest ścięty.

Szybka z ramką odcięłaby palec od warstwy dotykowej, więc takie ekrany jej nie
dostają. Szkła nie ściska śruba, tylko uszczelka: płytka opiera się na
słupkach, które wyznaczają stałą szczelinę między szkłem a panelem.
"""

from .ksztalty import DODAJ, OTWOR, obrecz, pudlo
from enclosure_studio.jezyk import T

CZESC = "uszczelka_ekranu"
SZER, WGLEBIENIE, SCISK = 2.4, 1.0, 0.2       # przekrój uszczelki, głębokość wnęki i nominalny ścisk
PRZY_BRZEGU_SZKLA, LUZ = 0.5, 0.2
SCIECIE, ZOSTAJE = 3.0, 1.2                   # skos brzegu okna i prosty brzeg pod nim
OPIS, OPIS_WNEKI = T("uszczelka ekranu"), T("wnęka uszczelki")


def dotykowy(z):
    """Właściwość wyświetlacza z biblioteki; przy elemencie można mimo to poprosić o szybkę."""
    return z.rodzaj == "okno" and bool((z.szklo or {}).get("dotyk")) and not z.ustawienia.get("szybka_na_dotyku")


def otwory(p, z, margines, wew, zew, u):
    """Kształty i uwagi (poziom, treść) dla okna w pokrywie o grubości zew − wew."""
    a, b, e = z.gniazdo["szer"] / 2 + margines, z.gniazdo["wys"] / 2 + margines, z.element
    r, skos = z.gniazdo.get("r", 0.0) + margines, min(SCIECIE, zew - wew - ZOSTAJE)
    ksztalty = [pudlo("pokrywa", OTWOR, -a, -b, a, b, wew - 0.5, zew + 1.0, u, z.nazwa, e, r=r),
                pudlo("pokrywa", OTWOR, -a, -b, a, b, zew - skos, zew + 0.001, u, T("faza okna"), e, r=r, rozszerzenie=skos)]
    if not p["uszczelnienie"]:
        return ksztalty, []
    na_szkle = min(z.szklo["szer"] / 2 - a, z.szklo["wys"] / 2 - b) - PRZY_BRZEGU_SZKLA
    if na_szkle < SZER - 0.01:
        return ksztalty, [("ostrzezenie", T("{0}: szkło wystaje poza okno tylko o {1:.1f} mm i nie zmieści się na nim uszczelka; okno nie będzie szczelne").format(z.nazwa, na_szkle + PRZY_BRZEGU_SZKLA))]
    dno, wys = wew + WGLEBIENIE, (wew + WGLEBIENIE) / (1.0 - SCISK)
    ksztalty += [pudlo("pokrywa", OTWOR, -a - SZER - LUZ, -b - SZER - LUZ, a + SZER + LUZ, b + SZER + LUZ, wew - 0.5, dno, u, OPIS_WNEKI, e, r=r + SZER + LUZ),
                 obrecz(f"{CZESC}_{e}", DODAJ, -a - SZER, -b - SZER, a + SZER, b + SZER, r + SZER, SZER, dno - wys, dno, u, OPIS, e)]
    return ksztalty, [("informacja", T("{0}: ekran dotykowy zostaje bez szybki, a uszczelka TPU leży na brzegu szkła; sprawdź dotyk przy samych krawędziach okna").format(z.nazwa))]

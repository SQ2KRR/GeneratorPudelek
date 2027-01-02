"""Barwy części w widoku 3D: gotowe zestawy, żeby przed drukiem zobaczyć obudowę w swoich kolorach filamentu."""

from .radio_uchwyty import PALAKI
from enclosure_studio.jezyk import T

ZWYKLA = "grafit"
# Składowe 0–1 w tej samej kolejności, w jakiej podaje je FreeCAD.
BARWY = {
    "korpus": (0.24, 0.27, 0.31), "pokrywa": (0.33, 0.37, 0.42), "polka": (0.55, 0.50, 0.40),
    "szybka": (0.62, 0.80, 0.93), "oprawa": (0.24, 0.27, 0.31), "podkladka": (0.64, 0.79, 0.28), "popychacz": (0.86, 0.45, 0.20), "pierscien": (0.55, 0.50, 0.40), "uszczelka": (0.64, 0.79, 0.28), "uszczelka_ekranu": (0.10, 0.10, 0.11), "szuflada": (0.40, 0.45, 0.51), "uchwyt": (0.94, 0.54, 0.14), "tyl": (0.33, 0.37, 0.42), "narozniki": (0.64, 0.79, 0.28), "zatyczka": (0.64, 0.79, 0.28), "klapka": (0.64, 0.79, 0.28),
    "wkladka": (0.62, 0.80, 0.93), "swiatlowod": (0.86, 0.91, 0.95), "koszyk": (0.80, 0.82, 0.85), "obejma": (0.94, 0.54, 0.14),
    "nozki": (0.64, 0.79, 0.28), "podpora": (0.40, 0.45, 0.51), "kablak": (0.40, 0.45, 0.51), "raczka": (0.24, 0.27, 0.31), **{k: (0.24, 0.27, 0.31) for k in PALAKI}, "rekojesc": (0.24, 0.27, 0.31), "owijka": (0.45, 0.25, 0.15),
    "pokretlo": (0.94, 0.54, 0.14), "opona": (0.23, 0.25, 0.27), "korbka": (0.80, 0.82, 0.85), "wskaznik": (0.94, 0.54, 0.14), "glosnik": (0.55, 0.50, 0.40), "tabliczka": (0.94, 0.54, 0.14),
    "galka": (0.94, 0.54, 0.14), "kolnierz_galki": (0.20, 0.22, 0.25), "swiecace_luki": (0.35, 0.68, 0.98), "swiecacy_znak": (0.35, 0.68, 0.98), "ramka_glosnika": (0.20, 0.22, 0.25),
}
CZARNY, GRAFIT, STAL, BIALY = (0.13, 0.14, 0.16), (0.20, 0.22, 0.25), (0.62, 0.65, 0.69), (0.90, 0.91, 0.92)
FIOLET = (0.45, 0.20, 0.62)      # barwa laminatu płytek Jokera


def _uchwyty(barwa):
    return {k: barwa for k in ("raczka", *PALAKI, "rekojesc", "kablak", "podpora")}


# Zestaw → (nazwa, zmiany względem BARWY).
PALETY = {
    ZWYKLA: (T("Grafit i pomarańcz"), {}),
    "czarny": (T("Czarny"), {"korpus": CZARNY, "pokrywa": (0.17, 0.18, 0.20), "oprawa": CZARNY, "galka": (0.24, 0.25, 0.28), "opona": (0.10, 0.10, 0.11), "pokretlo": GRAFIT, "nozki": CZARNY, "ramka_glosnika": CZARNY, "wskaznik": BIALY, **_uchwyty(CZARNY)}),
    "oliwkowy": (T("Oliwkowy"), {"korpus": (0.32, 0.36, 0.24), "pokrywa": (0.36, 0.40, 0.27), "oprawa": GRAFIT, "galka": CZARNY, "opona": (0.10, 0.10, 0.11), "pokretlo": CZARNY, "nozki": CZARNY, "kolnierz_galki": (0.72, 0.66, 0.50), "ramka_glosnika": (0.30, 0.29, 0.27), "wskaznik": BIALY,
                                 **_uchwyty(CZARNY), **{k: (0.32, 0.36, 0.24) for k in (*PALAKI, "rekojesc")}}),
    "niebieski": (T("Niebieski z czarnym"), {"korpus": CZARNY, "pokrywa": (0.18, 0.31, 0.62), "oprawa": BIALY, "galka": CZARNY, "opona": (0.10, 0.10, 0.11), "pokretlo": CZARNY, "nozki": CZARNY, "kolnierz_galki": (0.14, 0.24, 0.50), "ramka_glosnika": CZARNY, "wskaznik": BIALY, **_uchwyty(CZARNY)}),
    "fioletowy": (T("Czarny z fioletem"), {"korpus": CZARNY, "pokrywa": (0.17, 0.18, 0.20), "oprawa": CZARNY, "galka": (0.24, 0.25, 0.28), "opona": (0.10, 0.10, 0.11), "pokretlo": FIOLET, "nozki": CZARNY, "ramka_glosnika": FIOLET, "tabliczka": FIOLET, "wskaznik": BIALY, **_uchwyty(CZARNY), "owijka": FIOLET}),
    "piaskowy": (T("Piaskowy"), {"korpus": (0.68, 0.60, 0.45), "pokrywa": (0.74, 0.66, 0.51), "oprawa": (0.36, 0.32, 0.25), "galka": (0.28, 0.25, 0.20), "pokretlo": (0.28, 0.25, 0.20), "nozki": (0.28, 0.25, 0.20), **_uchwyty((0.36, 0.32, 0.25))}),
    "szary": (T("Jasnoszary"), {"korpus": STAL, "pokrywa": (0.76, 0.78, 0.81), "oprawa": GRAFIT, "galka": GRAFIT, "pokretlo": GRAFIT, "nozki": GRAFIT, **_uchwyty(GRAFIT)}),
}


def nazwy():
    return {k: v[0] for k, v in PALETY.items()}


def barwa(klucz, paleta=ZWYKLA, inna="pokrywa"):
    """Barwa rodzaju części w wybranym zestawie; nieznana część wygląda jak pokrywa."""
    klucz = "korpus" if klucz in ("komora_aku", "skrzynka_tylna") else klucz      # komora przedłuża ścianki obudowy, więc ma ich barwę
    rodzaj = max((k for k in BARWY if klucz.startswith(k)), key=len, default=inna)
    return PALETY.get(paleta, PALETY[ZWYKLA])[1].get(rodzaj, BARWY[rodzaj])

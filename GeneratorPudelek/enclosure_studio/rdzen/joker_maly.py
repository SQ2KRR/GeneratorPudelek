"""Małe obudowy do Jokera Mini i Mikro, czyli odmian na dwóch małych płytkach.

Autorzy podają tylko gabaryt Mikro, 50 × 120 × 120 mm. Płytki są więc założeniem:
po wpisaniu ich prawdziwych wymiarów profil sam urośnie albo się skurczy.
"""

from dataclasses import dataclass

from .radio_zestaw import SZCZELNA, ZEBRA, Gotowa

EKRAN, PLYTKI, PRZYCISK = "joker_mini_ekran", "joker_mini_plytki", "przycisk_metal_m8"
ODMIANY = {"1_9": "LILYGO 1,9″", "1_9_wroom": "WROOM 1,9″", "1_14": "T-Display 1,14″"}      # duże ekrany nie mieszczą się na tym przodzie
WTYKI_DO_TYLU, WTYKI_W_BOK = 90, 0      # w Mikro płytki leżą w poprzek, bo liczy się głębokość


@dataclass(frozen=True)
class Przod:
    """Rozmieszczenie na panelu; x i y od jego środka."""

    wielkosc: tuple             # szerokość, wysokość i głębokość profilu
    ekran: float
    galka: float
    sr_galki: float
    przyciski: tuple
    glosnik: tuple = ()
    tabliczka: str = "50 × 16 mm"


MINI = Przod((229.0, 78.0, 169.0), 38.0, 90.0, 32.0, tuple((x, y) for y in (17.0, 0.0, -17.0) for x in (-24.0, -8.0)), ((-68.0, 0.0),), "70 × 18 mm")
MIKRO = Przod((130.0, 62.0, 141.0), -5.0, 41.0, 26.0, tuple((-49.0, y) for y in (16.0, 0.0, -16.0)))
TYL_MINI = {"so239_kolnierz": ((-80.0, 12.0),), "gniazdo_gwintowane": ((-46.0, 12.0),), "gniazdo_dc_m11": ((-46.0, -16.0),), "jack_35_panel": ((-20.0, 12.0), (-20.0, -12.0)), "radiator_aluminiowy": ((40.0, 0.0),)}
TYL_MIKRO = {"gniazdo_gwintowane": ((-40.0, 0.0),), "gniazdo_dc_m11": ((-12.0, 0.0),), "jack_35_panel": ((14.0, 0.0), (36.0, 0.0))}


def ekran(w):
    """Z ekranów dużego Jokera zostają te, które mieszczą się na małym przodzie."""
    return ODMIANY.get(w.ekran, ODMIANY["1_9"])


def zestaw(w, grupa, nazwa, opis):
    mini = w.wielkosc == "mini"
    q, tyl = (MINI, TYL_MINI) if mini else (MIKRO, TYL_MIKRO)
    z_glosnikiem = bool(q.glosnik) and w.glosnik != "brak"
    miejsca = {EKRAN: ((q.ekran, 0.0),), "enkoder_ec11": ((q.galka, 0.0),), PRZYCISK: q.przyciski, "tabliczka_logo": ((0.0, 0.0),), **tyl}
    elementy = {EKRAN: 1, PLYTKI: 1, "enkoder_ec11": 1, "tabliczka_logo": 1, PRZYCISK: len(q.przyciski), **{typ: len(punkty) for typ, punkty in tyl.items()}}
    warianty = {EKRAN: ekran(w), "gniazdo_gwintowane": "BNC", "tabliczka_logo": q.tabliczka}
    sciany = {"jack_35_panel": "tyl", "tabliczka_logo": "gora"}
    if mini:
        warianty["radiator_aluminiowy"] = "50 × 50 mm"
    if z_glosnikiem:
        elementy["glosnik_okragly"], miejsca["glosnik_okragly"] = 1, q.glosnik
        warianty["glosnik_okragly"], sciany["glosnik_okragly"] = "50 mm", "przod"
    return Gotowa(
        grupa, nazwa, opis, q.wielkosc, elementy, {"enkoder_ec11": ("teren" if mini else "mala_opona", q.sr_galki, 16.0, {"obejma": "brak", "obciaznik": False})}, warianty, sciany, _parametry(w, mini), "uszczelniana",
        "gladka" if w.scianki == "zebra" else w.scianki, {"kratka": "siatka", "oprawa": "pierscien"}, {}, miejsca, (), ((PLYTKI, WTYKI_DO_TYLU if mini else WTYKI_W_BOK),), {"tabliczka_logo": {"tekst": w.napis}})


def _parametry(w, mini):
    palak = mini and w.uchwyt == "palak"      # Mikro waży tyle, co telefon, więc uchwyt byłby większy od radia
    p = {**SZCZELNA, "radio_podpora": "nozki", "radio_raczki": "brak", "radio_uchwyt": "palak" if palak else "brak", "radio_boki": "m5" if palak else "brak", "radio_palak_sr": 22.0,
         "barwy": w.barwy, "pietro_dno_gr": 3.0, "pietro_bok_wys": 6.0, "radio_zapas": 4.0, "radio_masa": 1.5, "radio_podzial": True}
    if w.scianki == "zebra":
        p.update(ZEBRA, radiator_wys=4.0)
    return p

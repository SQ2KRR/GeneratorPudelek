"""Pole druku: co mieści się na drukarce użytkownika i na ile kawałków dzielą się części."""

import math
from dataclasses import dataclass

from enclosure_studio.jezyk import T

OD_BRZEGU = 2.0              # tyle zostaje z każdej strony stołu
WLASNA, ZWYKLA = "wlasna", "stol_256"
# Wymiary z kart producentów, w mm: szerokość, głębokość, wysokość druku.
DRUKARKI = {
    ZWYKLA: (T("Bambu Lab X1, P1, P2S, A1 (stół 256 mm)"), 256.0, 256.0, 256.0),
    "bambu_x2d": (T("Bambu Lab X2D, jedna dysza"), 256.0, 256.0, 260.0),
    "bambu_x2d_dwie": (T("Bambu Lab X2D, dwie dysze"), 235.5, 256.0, 256.0),
    "bambu_h2d": (T("Bambu Lab H2D, jedna dysza"), 325.0, 320.0, 325.0),
    "bambu_h2s": ("Bambu Lab H2S", 340.0, 320.0, 340.0),
    "stol_180": (T("Bambu Lab A1 mini, Prusa MINI+ (stół 180 mm)"), 180.0, 180.0, 180.0),
    "prusa_mk4": ("Prusa MK4S", 250.0, 210.0, 220.0),
    "prusa_core_one": ("Prusa CORE One", 250.0, 220.0, 270.0),
    "stol_220": (T("Creality Ender-3 V3, K1 (stół 220 mm)"), 220.0, 220.0, 250.0),
    "creality_k1_max": ("Creality K1 Max", 300.0, 300.0, 300.0),
    "creality_k2_plus": ("Creality K2 Plus", 350.0, 350.0, 350.0),
}
NAZWY = {**{k: v[0] for k, v in DRUKARKI.items()}, WLASNA: T("Inna, wpisz wymiary")}
PARAMETRY = ("drukarka", "drukarka_x", "drukarka_y", "drukarka_z")
KAWALKI = ("korpus", "pokrywa_przod", "pokrywa_tyl", "szuflada_1", "chwyt_palaka")      # o tych częściach mówi krótki opis podziału


@dataclass(frozen=True)
class Pole:
    """Miejsce na jedną część, już bez zapasu od brzegów stołu."""

    x: float
    y: float
    z: float

    @property
    def dluzszy(self):
        return max(self.x, self.y)

    @property
    def przekatna(self):
        """Najdłuższy pręt położony ukosem; odjęta jest grubość rękojeści pałąka."""
        return math.hypot(self.x, self.y) - 29.0

    def miesci(self, x, y, z):
        """Część może stać na stole pod dowolnym kątem."""
        return z <= self.z + 0.01 and any(x * c + y * s <= self.x + 0.01 and x * s + y * c <= self.y + 0.01 for c, s in _KATY)


_KATY = [(math.cos(math.radians(k)), math.sin(math.radians(k))) for k in range(91)]


def pole(p):
    _, x, y, z = DRUKARKI.get(p["drukarka"], ("", p["drukarka_x"], p["drukarka_y"], p["drukarka_z"]))
    return Pole(x - 2 * OD_BRZEGU, y - 2 * OD_BRZEGU, z)


def nazwa(p):
    """Własna drukarka przedstawia się wymiarami."""
    if p["drukarka"] in DRUKARKI:
        return DRUKARKI[p["drukarka"]][0]
    return f"{p['drukarka_x']:g} × {p['drukarka_y']:g} × {p['drukarka_z']:g} mm"


def ile_kawalkow(plan, klucz):
    return len(getattr(plan, "ciecia", {}).get(klucz, ())) + 1


def opis_podzialu(plan):
    """Jedno zdanie do okna i panelu: na ile kawałków idzie każda z dużych części."""
    nazwy = {"korpus": T("profil"), "pokrywa_przod": T("panel przedni"), "pokrywa_tyl": T("panel tylny"), "szuflada_1": T("szuflada"), "chwyt_palaka": T("rękojeść pałąka")}
    podzielone = [f"{nazwy[k]} ×{ile_kawalkow(plan, k)}" for k in KAWALKI if ile_kawalkow(plan, k) > 1]
    if not podzielone:
        return T("{0}: nic nie trzeba dzielić.").format(nazwa(plan.p))
    return T("{0}: program podzieli części na kawałki ({1}).").format(nazwa(plan.p), ", ".join(podzielone))


def uwagi(plan):
    """Ostrzega przed tym, czego samo dzielenie na szerokość nie załatwi."""
    wym, miejsce = plan.szafka, pole(plan.p)
    # Kto nie prosił o dzielenie, ten świadomie bierze dużą radiostację na duży stół.
    poziom = "ostrzezenie" if plan.p["radio_podzial"] else "informacja"
    if wym.dl > miejsce.z:
        yield poziom, T("profil stoi w druku na {0:.0f} mm, a {1} drukuje do {2:.0f} mm; weź krótszą obudowę albo wyższą drukarkę").format(wym.dl, nazwa(plan.p), miejsce.z)
    if "korpus" in plan.ciecia and "pokrywa_przod" not in plan.ciecia:
        yield poziom, T("na przednim panelu nie ma wolnego pasa na spoinę, a w całości nie mieści się on na stole {0}; weź mniejszy ekran, rozsuń elementy albo wybierz większą drukarkę").format(nazwa(plan.p))
    wysokosc = wym.h + 2 * wym.scianka
    if wysokosc > min(miejsce.x, miejsce.y):
        yield poziom, T("przód ma {0:.0f} mm wysokości i nie mieści się na stole {1}").format(wysokosc, nazwa(plan.p))

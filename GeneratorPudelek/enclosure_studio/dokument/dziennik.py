"""Ślad przeliczania na dysku: gdy FreeCAD zniknie w połowie, zostaje nazwa kroku i powód.

Po zwykłym zakończeniu pliku nie ma. Zostaje tylko wtedy, gdy program nie dożył końca,
a wtedy panel mówi o tym przy następnym uruchomieniu.
"""

import faulthandler
import os
import re
import time

import FreeCAD as App

from .. import WERSJA
from .srodowisko import katalog_danych


def plik():
    return os.path.join(katalog_danych(), "przeliczanie.txt")


class Dziennik:
    def __enter__(self):
        os.makedirs(katalog_danych(), exist_ok=True)
        self.plik, self.poczatek = open(plik(), "w", encoding="utf-8", buffering=1), time.monotonic()
        self.plik.write(f"{_odcisk(os.getpid())}\nGenerator Pudełek {WERSJA}, FreeCAD {'.'.join(App.Version()[:3])}\n")
        # Cudzego pośrednika (np. uruchomionego zmienną środowiskową) nie ruszamy.
        self.wlasny = not faulthandler.is_enabled()
        if self.wlasny:
            faulthandler.enable(self.plik)
        return self

    def krok(self, opis):
        self.plik.write(f"{time.monotonic() - self.poczatek:.0f} s, {_pamiec()}: {opis}\n")

    def __exit__(self, *_):
        if self.wlasny:
            faulthandler.disable()
        self.plik.close()
        os.remove(plik())


def _pamiec():
    """Ile pamięci zajmuje FreeCAD i ile jej zostało; tylko Linux pokazuje to bez dodatkowych bibliotek."""
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            zajete = next(w for w in f if w.startswith("VmRSS")).split()[1]
        with open("/proc/meminfo", encoding="utf-8") as f:
            wolne = next(w for w in f if w.startswith("MemAvailable")).split()[1]
    except (OSError, StopIteration):
        return "-"
    return f"{int(zajete) // 1024} MB, {int(wolne) // 1024} MB"


def przerwany():
    """Treść śladu po przeliczaniu, które się nie skończyło, albo „”. Działający obok drugi FreeCAD to nie awaria."""
    try:
        with open(plik(), encoding="utf-8", errors="replace") as f:
            numer, _, tresc = f.read().partition("\n")
    except OSError:
        return ""
    return "" if _zyje(numer) else "\n".join(_bez_powtorzen(tresc.strip().splitlines()))


def _bez_powtorzen(wiersze):
    """Z kilkuset kroków „1 z 455”, „2 z 455” zostaje ostatni."""
    wzory = [re.sub(r"\d+", "", w) for w in wiersze]
    return [w for w, wzor, nastepny in zip(wiersze, wzory, [*wzory[1:], None]) if wzor != nastepny or not wzor]


def _odcisk(numer):
    """Numer procesu z chwilą startu. Sam numer nie wystarcza: we Flatpaku FreeCAD za każdym razem dostaje ten sam."""
    try:
        with open(f"/proc/{numer}/stat", encoding="utf-8") as f:
            return f"{numer} {f.read().rpartition(')')[2].split()[19]}"
    except (OSError, IndexError):
        return f"{numer} -"


def _zyje(odcisk):
    numer, _, start = odcisk.partition(" ")
    return start not in ("", "-") and numer != str(os.getpid()) and _odcisk(numer) == odcisk


def zapomnij():
    if os.path.isfile(plik()):
        os.remove(plik())

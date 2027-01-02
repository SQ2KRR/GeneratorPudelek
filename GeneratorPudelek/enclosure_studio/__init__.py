"""Generator Pudełek — obudowy elektroniki do druku 3D w FreeCAD."""

import os

WERSJA = "11.5"
NAZWA = "Generator Pudełek"        # pakiet zachował dawną nazwę, bo zapisują ją w sobie pliki FCStd z wersji 1.0 i starszych
KATALOG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sciezka(*czesci):
    """Ścieżka wewnątrz dodatku, niezależna od sposobu instalacji FreeCAD."""
    return os.path.join(KATALOG, *czesci)

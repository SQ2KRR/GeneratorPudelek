"""Wybór drukarki: gotowa lista albo własne wymiary stołu i wysokości."""

from ..dokument import srodowisko
from ..rdzen import drukarka, projekt as pr
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Lista, PoleParametru, pion
from .qt import QtWidgets, Signal
from enclosure_studio.jezyk import T


class PoleDrukarki(QtWidgets.QWidget):
    """`zmieniono` niesie komplet czterech parametrów; wybór od razu zostaje na następne projekty."""

    zmieniono = Signal(dict)

    def __init__(self, styl, parametry):
        super().__init__()
        self.lista = Lista(drukarka.NAZWY, parametry["drukarka"], podp("drukarka"), T("Drukarka"))
        self.lista.wybrano.connect(lambda _: self._zmieniono())
        self.wymiary = {n: PoleParametru(styl, *pr.OPISY[n], parametry[n], podp("drukarka_wymiar"), False) for n in drukarka.PARAMETRY[1:]}
        for w in self.wymiary.values():
            w.zmieniono.connect(lambda *_: self._zmieniono())
        self.setLayout(pion(self.lista, *self.wymiary.values(), odstep=4))
        self.ustaw(parametry)

    def ustaw(self, parametry):
        self.lista.ustaw(parametry["drukarka"])
        for n, w in self.wymiary.items():
            w.ustaw(parametry[n])
            w.setVisible(parametry["drukarka"] == drukarka.WLASNA)

    def _zmieniono(self):
        nowe = {"drukarka": self.lista.currentData(), **{n: w.pole.value() for n, w in self.wymiary.items()}}
        self.ustaw(nowe)
        srodowisko.zapamietaj_drukarke(nowe)
        self.zmieniono.emit(nowe)

"""Lista gotowych radiostacji z obrazkami: jedno kliknięcie daje obudowę z wyposażeniem."""

from ..rdzen import faktury, pietra, powierzchnie, radio_gotowe
from ..rdzen.podpowiedzi import tekst as podp
from .galeria import Galeria, na_tle, obrazek
from .kontrolki import Lista, dymek, etykieta, guzik, pion, poziom, przewijana
from .qt import QtWidgets
from enclosure_studio.jezyk import T

OBRAZ = 216, 162
TLO_ZDJECIA = "#98A1AD"      # w ciemnym wyglądzie; na jasnym kafelku obudowy widać i bez niego
KOLUMNY = 4


def zdjecie_radia(klucz, styl, rozmiar=OBRAZ):
    obraz = obrazek("radiostacje", klucz, *rozmiar)
    return obraz if styl.nazwa == "jasny" else na_tle(obraz, TLO_ZDJECIA)


class OknoRadiostacji(QtWidgets.QDialog):
    def __init__(self, sesja, styl, rodzic):
        super().__init__(rodzic)
        self.wybrana, self.galerie = None, {}
        self.setWindowTitle(T("Gotowe radiostacje"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(980, 640)
        t = pion(etykieta(T("Wybierz wielkość i styl. Na planszy zmienisz potem każdy element, gałkę i wymiar."), "drugi", True), odstep=8)
        for grupa, nazwa in radio_gotowe.GRUPY.items():
            t.addWidget(etykieta(nazwa, "tytul"))
            g = self.galerie[grupa] = Galeria({k: (zdjecie_radia(k, styl), q.nazwa, q.opis, self._dopisek(k, q)) for k, q in radio_gotowe.GOTOWE.items() if q.grupa == grupa}, KOLUMNY)
            g.wybrano.connect(lambda k, n=grupa: self._wybrano(n, k))
            g.zatwierdzono.connect(lambda _: self.accept())
            t.addWidget(g)
        t.addStretch(1)
        self.opis = etykieta(T("Kliknij obrazek, żeby zobaczyć opis. Dwuklik od razu otwiera."), "drugi", True)
        self.zostaw = dymek(QtWidgets.QCheckBox(T("Zostaw moje elementy, zmień tylko wielkość i wygląd")), podp("radio_zostaw_elementy"))
        self.zostaw.setVisible(bool(sesja.projekt["elementy"]))
        self.zostaw.setChecked(pietra.radiowa(sesja.projekt))
        self.scianki = Lista({radio_gotowe.JAK_W_ZESTAWIE: T("Ścianki jak na obrazku"), powierzchnie.GLADKA: T("Gładkie ścianki"), radio_gotowe.Z_ZEBRAMI: T("Żebra jak w radiatorze"),
                              **{k: T("Wzór: {0}").format(w.nazwa) for k, w in faktury.WZORY.items()}}, radio_gotowe.JAK_W_ZESTAWIE, podp("radio_scianki"), T("Wygląd ścianek"))
        self.scianki.setMinimumWidth(230)
        self.otworz = guzik(T("Otwórz na planszy"), self.accept, "glowny", podp("radio_gotowa_otworz"))
        self.otworz.setEnabled(False)
        self.setLayout(pion(przewijana(t), self.opis, poziom(self.zostaw, self.scianki, None, guzik(T("Anuluj"), self.reject, podpowiedz=podp("anuluj")), self.otworz), odstep=10, margines=14))
        self.layout().setStretch(0, 1)

    @staticmethod
    def _dopisek(klucz, q):
        """Wymiary i stół, na którym się zmieści; to pierwsze pytanie przy wyborze wielkości."""
        rozmiar = " × ".join(f"{v:.0f}" for v in q.wielkosc) + " mm"
        if radio_gotowe.na_zwykly_stol(klucz):
            return rozmiar
        return (T("{0}, w kawałkach") if q.parametry.get("radio_podzial") else T("{0}, stół 350 mm")).format(rozmiar)

    def _wybrano(self, grupa, klucz):
        self.wybrana = klucz
        for nazwa, g in self.galerie.items():
            if nazwa != grupa:
                g.ustaw(None)
        q = radio_gotowe.GOTOWE[klucz]
        self.opis.setText(f"{q.nazwa}: {q.opis}")
        self.otworz.setEnabled(True)

    @property
    def wyposazenie(self):
        return not (self.zostaw.isVisibleTo(self) and self.zostaw.isChecked())

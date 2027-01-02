"""Obudowa do Joker SDR: gotowe zestawy z obrazkami i wybory, które je zmieniają."""

from dataclasses import replace

from ..rdzen import drukarka, joker, joker_maly, konstrukcja, palety, radio_gotowe, walidacja
from ..rdzen.podpowiedzi import tekst as podp
from .galeria import Galeria
from .kontrolki import Komunikat, Lista, dymek, etykieta, guzik, oproznij, pion, poziom, przewijana
from .okno_radiostacji import zdjecie_radia
from .pole_drukarki import PoleDrukarki
from .qt import QtCore, QtWidgets
from enclosure_studio.jezyk import T

PIERWSZY = "joker_terenowy"
LICZBY = ("plytek", "dystans", "przyciski")      # lista oddaje klucze jako tekst
TYLKO_PELNY = ("zasilanie", "ochrona", "plytek", "dystans")      # Mini i Mikro mają to ustalone z góry
ZWLOKA = 350                 # ms; przeliczamy dopiero, gdy użytkownik przestanie zmieniać
POLA = (("wielkosc", T("Wielkość"), joker.WIELKOSC), ("ekran", T("Ekran"), joker.EKRAN), ("przyciski", T("Przyciski"), joker.PRZYCISKI), ("zasilanie", T("Zasilanie"), joker.ZASILANIE), ("glosnik", T("Głośnik"), joker.GLOSNIK), ("scianki", T("Ścianki"), joker.SCIANKI), ("ochrona", T("Ochrona przodu"), joker.OCHRONA),
        ("uchwyt", T("Uchwyt"), joker.UCHWYT), ("plytek", T("Duże płytki"), joker.PLYTEK), ("dystans", T("Słupki między płytkami"), joker.DYSTANSE), ("barwy", T("Kolory w podglądzie"), palety.nazwy()))


class OknoJokera(QtWidgets.QDialog):
    def __init__(self, sesja, styl, rodzic):
        super().__init__(rodzic)
        self.sesja, self.styl, self.projekt = sesja, styl, None
        self.setWindowTitle(T("Obudowa do Joker SDR"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(1230, 700)
        zestawy = {k: g for k, g in radio_gotowe.GOTOWE.items() if g.grupa == joker.GRUPA}
        self.galeria = Galeria({k: (zdjecie_radia(k, styl), g.nazwa, g.opis, " × ".join(f"{v:.0f}" for v in g.wielkosc) + " mm") for k, g in zestawy.items()}, 5)
        self.galeria.wybrano.connect(self._zestaw)
        self.listy = {pole: Lista({str(k): v for k, v in wartosci.items()}, None, podp("joker_" + pole), opis) for pole, opis, wartosci in POLA}
        for lista in self.listy.values():
            lista.wybrano.connect(lambda _: self._zmieniono())
        self.napis = dymek(QtWidgets.QLineEdit(), podp("joker_napis"))
        self.napis.setMaxLength(14)
        self.napis.setPlaceholderText(T("Puste pole zostawia gładką tabliczkę na własne logo"))
        self.napis.textEdited.connect(lambda _: self._zmieniono())
        self.drukarka = PoleDrukarki(styl, sesja.nowy_projekt()["parametry"])
        self.drukarka.zmieniono.connect(lambda _: self._zmieniono())
        self.wynik = QtWidgets.QVBoxLayout()
        self.zegar = QtCore.QTimer(self, singleShot=True, interval=ZWLOKA)
        self.zegar.timeout.connect(self._przelicz)
        self.otworz = guzik(T("Otwórz na planszy"), self.accept, "glowny", podp("joker_otworz"))
        t = pion(etykieta(T("Ekran od 1,9 do 7 cali i dwie wieże dużych płytek, jak w projekcie SP9DK i SP9LVZ. Wybierz zestaw, a pod spodem zmień, co chcesz."), "drugi", True), self.galeria, self._formularz(), self.wynik, odstep=10)
        t.addStretch(1)
        self.setLayout(pion(przewijana(t), poziom(None, guzik(T("Anuluj"), self.reject, podpowiedz=podp("anuluj")), self.otworz), odstep=10, margines=14))
        self.layout().setStretch(0, 1)
        self.galeria.ustaw(PIERWSZY)
        self._zestaw(PIERWSZY)

    def _formularz(self):
        siatka = QtWidgets.QGridLayout()
        siatka.setHorizontalSpacing(12)
        for i, (pole, opis, _) in enumerate(POLA):
            siatka.addWidget(etykieta(opis), i // 2, 2 * (i % 2))
            siatka.addWidget(self.listy[pole], i // 2, 2 * (i % 2) + 1)
        ostatni = (len(POLA) + 1) // 2
        siatka.addWidget(etykieta(T("Napis na tabliczce")), ostatni, 0)
        siatka.addWidget(self.napis, ostatni, 1, 1, 3)
        siatka.addWidget(etykieta(T("Twoja drukarka")), ostatni + 1, 0, QtCore.Qt.AlignTop)
        siatka.addWidget(self.drukarka, ostatni + 1, 1, 1, 3)
        for kolumna in (1, 3):
            siatka.setColumnStretch(kolumna, 1)
        return siatka

    def _zestaw(self, klucz):
        """Obrazek ustawia wszystkie listy; napis użytkownika zostaje."""
        w = joker.WYBORY[klucz]
        for pole, lista in self.listy.items():
            lista.ustaw(str(getattr(w, pole)))
        if not self.napis.text():
            self.napis.setText(w.napis)
        self._przelicz()

    def wybor(self):
        wartosci = {pole: lista.currentData() for pole, lista in self.listy.items()}
        return joker.Wybor(**{k: int(v) if k in LICZBY else v for k, v in wartosci.items()}, napis=self.napis.text().strip())

    def _dostepne(self, w):
        """Lista, która w tej odmianie niczego nie zmienia, jest wyszarzona, a nie udaje wyboru."""
        ekran = joker.EKRANY[w.ekran]
        for pole in TYLKO_PELNY:
            self.listy[pole].setEnabled(w.wielkosc == "pelny")
        self.listy["przyciski"].setEnabled(w.wielkosc == "pelny" and ekran.z_przyciskami)
        self.listy["uchwyt"].setEnabled(w.wielkosc != "mikro")
        self.listy["glosnik"].setEnabled(w.wielkosc != "mikro")

    def _zmieniono(self):
        self.galeria.ustaw(next((k for k, w in joker.WYBORY.items() if replace(w, napis=self.wybor().napis) == self.wybor()), None))
        self.otworz.setEnabled(False)
        self.zegar.start()

    def _przelicz(self):
        """Od razu powstaje cały projekt, więc wymiary i uwagi są prawdziwe, a nie szacowane."""
        w = self.wybor()
        self._dostepne(w)
        self.projekt = radio_gotowe.joker_z_wyboru(w, self.sesja.biblioteka, self.sesja.nowy_projekt())
        plan = konstrukcja.zbuduj(self.projekt)
        oproznij(self.wynik)
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", T("Szerokość × głębokość × wysokość z uchwytem i nóżkami: {0:.0f} × {1:.0f} × {2:.0f} mm.").format(*plan.gabaryty) + " " + drukarka.opis_podzialu(plan)))
        # Ekran, słupki i wysokości elementów autorzy podają tylko częściowo; bez pomiaru nie wolno tego drukować na gotowo.
        self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie", T("Przed wydrukiem zmierz swój ekran, wysokość wież płytek i wtyki SMA. Program przypomni o tym przy eksporcie.")))
        if w.ekran == "1_14":
            self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie", T("Program autorów Jokera nie obsługuje ekranu 1,14 cala. Wybierz go tylko do własnego oprogramowania.")))
        if w.wielkosc != "pelny":
            self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie", T("Autorzy nie podają wymiarów płytek Mini i Mikro, więc tu są założone. Wpisz swoje w zakładce „Element”, a obudowa się dopasuje.")))
            if w.ekran not in joker_maly.ODMIANY:
                self.wynik.addWidget(Komunikat(self.styl, "informacja", T("Ten ekran nie mieści się na małym przodzie. Pokazuję obudowę z ekranem 1,9 cala.")))
        if w.wielkosc == "pelny" and not w.szeroka and w.ochrona != "brak":
            self.wynik.addWidget(Komunikat(self.styl, "informacja", T("Na rączki i osłony jest miejsce tylko w szerokiej wersji, z głośnikiem obok ekranu. Ten przód zostaje gładki.")))
        for poziom_, tresc in drukarka.uwagi(plan):
            self.wynik.addWidget(Komunikat(self.styl, poziom_, tresc[:1].upper() + tresc[1:] + "."))
        for u in walidacja.sprawdz(plan).bledy:
            self.wynik.addWidget(Komunikat(self.styl, "blad", u.tresc))
        self.otworz.setEnabled(True)

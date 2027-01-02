"""Panel po prawej: nagłówek, szukanie, tryb prosty albo zakładki zaawansowane i stale widoczne przyciski na dole."""

import os

from .. import NAZWA, WERSJA, sciezka
from ..dokument import dziennik, srodowisko, szablony, zapis
from ..rdzen.podpowiedzi import tekst as podp
from . import widok_3d
from .kontrolki import Komunikat, Wybor, dymek, guzik, linia, menu, oproznij, pion, poziom, wlacz_dymki, wskaz
from .panel_elementu import PanelElementu
from .panel_faktury import PanelFaktury
from .panel_obudowy import ZALEZNE, PanelObudowy, PanelUszczelki
from .panel_prosty import PanelProsty, zapisz_tpu_do_katalogu
from .panel_raportu import PanelRaportu
from .panel_ukladu import PanelUkladu
from .qt import Qt, QtCore, QtGui, QtWidgets
from .styl import ikona_studia
from .wyszukiwarka import Wyszukiwarka, spis
from enclosure_studio.jezyk import T
from enclosure_studio.panel_wspolny import OpisOpcji, PrzelacznikTrybu
from enclosure_studio.wyglad import Naglowek

CO_ILE_SPRAWDZAC_WERSJE = 20000      # ms; instalacja nowej wersji trwa dłużej


class PanelBoczny(QtWidgets.QWidget):
    STRONY = {"element": T("Element"), "obudowa": T("Obudowa"), "faktura": T("Faktura"), "uklad": T("Układ"), "uszczelka": T("Uszczelka"), "kontrola": T("Kontrola")}

    def __init__(self, studio):
        super().__init__()
        self.studio, sesja, styl = studio, studio.sesja, studio.styl
        self.setObjectName("Panel")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(styl.arkusz())
        self.setMinimumWidth(372)
        self.liczy, self.przerwane, self.biezaca, self.tryb = False, False, "element", "prosty"
        self.faktury, self.uszczelki = PanelFaktury(sesja, styl), PanelUszczelki(sesja, styl, studio.uszczelka, studio.pierscienie)
        self.strony = QtWidgets.QStackedWidget()
        obudowa = PanelObudowy(sesja, styl)
        for strona in (PanelElementu(sesja, styl), obudowa, self.faktury, PanelUkladu(sesja, styl), self.uszczelki, PanelRaportu(sesja, styl)):
            self.strony.addWidget(strona)
        self.prosty = PanelProsty(sesja, styl)
        self.prosty.przejdz.connect(self.pokaz_strone)
        self.prosty.zapisz_tpu.connect(self.zapisz_tpu)
        self.prosty.krok_po_kroku.connect(studio.krok_po_kroku)
        for strona in (self.prosty, obudowa):
            strona.gotowe_akumulatory.connect(studio.gotowe_akumulatory)
        self.zakladki = Wybor(self.STRONY, "element", 3)
        for klucz, g in self.zakladki.przyciski.items():
            g.setStyleSheet("padding: 5px 2px;")
            dymek(g, podp(f"zakladka_{klucz}"))
        self.zakladki.wybrano.connect(self.pokaz_strone)
        self.widoczne = QtWidgets.QStackedWidget()
        self.widoczne.addWidget(self.prosty)
        self.widoczne.addWidget(self.strony)
        uklad = pion(self._naglowek(), self.zakladki, self.widoczne, linia(), self._widok(), linia(), self._stopka(), odstep=8)
        uklad.setContentsMargins(10, 8, 10, 10)
        uklad.setStretch(2, 1)
        srodek = QtWidgets.QWidget()
        srodek.setLayout(uklad)
        calosc = pion(self.pasek_tytulu, srodek, odstep=0)
        calosc.setStretch(1, 1)
        self.setLayout(calosc)
        for sygnal in (sesja.zmieniono, sesja.zastosowano):
            sygnal.connect(self._odswiez)
        self._odswiez()
        self.zegar_wersji = QtCore.QTimer(self, interval=CO_ILE_SPRAWDZAC_WERSJE, timeout=self.sprawdz_wersje)
        self.zegar_wersji.start()

    # ---- tryb i strony

    def ustaw_tryb(self, tryb):
        self.tryb = tryb
        srodowisko.zapisz_tryb_panelu(tryb)
        self.wybor_trybu.setChecked(tryb == "zaawansowany")
        self.zakladki.setVisible(tryb == "zaawansowany")
        self.widoczne.setCurrentWidget(self.strony if tryb == "zaawansowany" else self.prosty)
        self.studio.podglad_faktur.ustaw(tryb == "zaawansowany" and self.biezaca == "faktura")

    def pokaz_strone(self, klucz):
        """Zakładki należą do trybu zaawansowanego, więc otwarcie jednej z nich go włącza."""
        self.biezaca = klucz if klucz in self.STRONY else "element"
        self.zakladki.ustaw(self.biezaca)
        self.strony.setCurrentIndex(list(self.STRONY).index(self.biezaca))
        self.ustaw_tryb("zaawansowany")

    def pokaz_wydruki(self):
        self.pokaz_strone("kontrola")
        strona = self.strony.currentWidget()
        strona.wydruki.pokaz(True)
        QtCore.QTimer.singleShot(0, lambda: wskaz(strona.findChild(QtWidgets.QScrollArea), strona.wydruki))

    def pokaz_znalezione(self, trafienie):
        """Otwiera zakładkę i sekcję z wynikiem szukania. Pole ukryte, bo zależy od wyłączonej opcji, zastępuje jej przełącznik."""
        if trafienie.akcja:
            trafienie.akcja()
            return
        self.pokaz_strone(trafienie.strona)
        strona, cel = self.strony.currentWidget(), trafienie.widzet
        trafienie.sekcja.pokaz(True)
        if not cel.isVisibleTo(trafienie.sekcja.srodek):
            nazwa = next((n for n, w in getattr(strona, "pola", {}).items() if w is cel), None)
            wlacznik = ZALEZNE.get(nazwa, (None,))[0]
            cel = next((w for zbior in ("pstryczki", "wybory") for n, w in getattr(strona, zbior, {}).items() if n == wlacznik), trafienie.sekcja.naglowek)
            self.komunikat("informacja", T("„{0}” pojawi się po włączeniu podświetlonej opcji.").format(trafienie.nazwa))
        obszar = strona.findChild(QtWidgets.QScrollArea)
        QtCore.QTimer.singleShot(60, self, lambda: wskaz(obszar, cel))

    def _spis_ustawien(self):
        strony = {k: (nazwa, self.strony.widget(i)) for i, (k, nazwa) in enumerate(self.STRONY.items())}
        return spis(strony, [p for p in self.studio.narzedzia() if p and not isinstance(p[2], list)])

    # ---- nagłówek

    def _naglowek(self):
        self.pasek_tytulu = Naglowek(NAZWA, T("Obudowy do druku 3D · {0}").format(WERSJA), sciezka("zasoby", "ikony", "obudowa.svg"))
        self.pasek_tytulu.ustaw_menu(self._menu())
        self.pasek_tytulu.przelaczono_dymki.connect(self._przelacz_dymki)
        wlacz_dymki(self.pasek_tytulu.dymki.isChecked())
        self.nazwa = dymek(QtWidgets.QLineEdit(self.studio.sesja.projekt["nazwa"]), podp("nazwa_projektu"))
        self.nazwa.editingFinished.connect(self._zmien_nazwe)
        self.wyszukiwarka = Wyszukiwarka(self._spis_ustawien)
        self.wyszukiwarka.wybrano.connect(self.pokaz_znalezione)
        # Przełącznik wspólny dla dodatków SQ2KRR; oba przyciski mają ten sam opis, bo mówi on o różnicy między trybami.
        self.wybor_trybu = PrzelacznikTrybu(self.tryb == "zaawansowany", podp("tryb_panelu"), podp("tryb_panelu"))
        self.wybor_trybu.toggled.connect(lambda zaawansowany: self.ustaw_tryb("zaawansowany" if zaawansowany else "prosty"))
        self.ogloszenia = pion(odstep=6)
        p = QtWidgets.QWidget()
        p.setLayout(pion(self.nazwa, self.ogloszenia, self._skroty(), self.wybor_trybu, self.wyszukiwarka, odstep=8))
        return p

    def _skroty(self):
        """Najczęstsze początki pracy stoją na wierzchu; w menu nikt ich nie znajdował."""
        w = QtWidgets.QWidget()
        przyciski = [guzik(nazwa, akcja, podpowiedz=podp(klucz)) for nazwa, akcja, klucz in (
            (T("Gotowe radiostacje"), self.studio.gotowe_radiostacje, "gotowe_radiostacje"), (T("Joker SDR"), self.studio.joker, "joker"), (T("Z akumulatorem"), self.studio.gotowe_akumulatory, "gotowe_akumulatory"), (T("Gałki i pokrętła"), self.studio.galki, "generator_galek"))]
        for g, plik in zip(przyciski, ("radiostacja.svg", "joker.svg", "akumulator.svg", "galka.svg")):
            g.setIcon(QtGui.QIcon(ikona_studia(20, plik)))
            g.setIconSize(QtCore.QSize(20, 20))
            g.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        w.setLayout(pion(poziom(*przyciski[:2], odstep=6), poziom(*przyciski[2:], odstep=6), odstep=6))      # cztery w jednym rzędzie ucinały nazwy
        return w

    def _przelacz_dymki(self, tak):
        srodowisko.ustawienia().SetBool("Dymki", tak)
        wlacz_dymki(tak)
        if not tak:
            dymek(self.dymki, podp("dymki"))
        self.komunikat("informacja", T("Podpowiedzi są włączone.") if tak else T("Podpowiedzi są wyłączone. Włączysz je przyciskiem „?” w nagłówku."))

    def _menu(self):
        s = self.studio
        self.ostatnie = QtWidgets.QMenu(T("Ostatnie projekty"), self)
        self.ostatnie.setToolTipsVisible(True)
        self.gotowe = QtWidgets.QMenu(T("Gotowe projekty"), self)
        self.gotowe.setToolTipsVisible(True)
        m = menu(self, [
            (T("Nowa obudowa"), T("Zaczyna pusty projekt. Obudowa w otwartym dokumencie zostaje bez zmian, a poprzedni projekt wróci po Ctrl+Z."), s.nowy_projekt),
            (T("Obudowa krok po kroku…"), T("Kilka pytań o płytki, złącza i miejsce pracy, a potem automatyczny układ. Najłatwiejszy początek."), s.krok_po_kroku), None,
            (T("Otwórz projekt JSON…"), T("Wczytuje projekt zapisany w przenośnym pliku."), s.otworz_json),
            (T("Zapisz projekt JSON…"), T("Zapisuje projekt do pliku, który otworzysz na innym komputerze."), s.zapisz_json),
            (T("Zapisz jako szablon…"), T("Projekt pojawi się wśród gotowych projektów."), s.zapisz_szablon),
            (T("Zapisz parametry jako domyślne"), T("Następne nowe obudowy zaczną od obecnych ścianek, luzów i śrub."), self._zapisz_domyslne), None,
            (T("Narzędzia"), "", s.narzedzia()),
            *([None, (T("Instrukcja (PDF)"), T("Pierwsza obudowa krok po kroku i opis każdej zakładki."), s.instrukcja)] if srodowisko.instrukcja() else [])])
        pozycja = lambda nazwa: next(a for a in m.actions() if a.text() == nazwa)
        m.insertMenu(m.actions()[2], self.gotowe)
        m.insertMenu(pozycja(T("Zapisz projekt JSON…")), self.ostatnie)
        m.aboutToShow.connect(self._pokaz_ostatnie)
        m.aboutToShow.connect(self._pokaz_gotowe)
        return m

    def _pokaz_gotowe(self):
        """Lista powstaje przy otwieraniu menu, więc świeżo zapisany szablon jest na niej od razu."""
        self.gotowe.clear()
        for q in szablony.lista():
            a = self.gotowe.addAction(q.nazwa.replace("&", "&&"))
            a.setToolTip(q.opis or T("Otwiera gotowy projekt"))
            a.triggered.connect(lambda *_, k=q.klucz: self.studio.otworz_szablon(k))
        self.gotowe.setEnabled(not self.gotowe.isEmpty())

    def _pokaz_ostatnie(self):
        """Eksport nazywa pliki tak samo, więc odróżnia je dopiero katalog."""
        self.ostatnie.clear()
        for plik in srodowisko.ostatnie_projekty():
            katalog, nazwa = os.path.split(plik)
            a = self.ostatnie.addAction(f"{nazwa}   ({os.path.basename(katalog)})".replace("&", "&&"))
            a.setToolTip(plik)
            a.triggered.connect(lambda *_, p=plik: self.studio.wczytaj_json(p))
        self.ostatnie.setEnabled(not self.ostatnie.isEmpty())

    def _zapisz_domyslne(self):
        srodowisko.zapisz_domyslne_parametry(self.studio.sesja.projekt["parametry"])
        self.komunikat("gotowe", T("Nowe obudowy zaczną od tych parametrów. Otwarte projekty się nie zmienią."))

    def kopia_bryl(self):
        dane = zapis.znajdz_projekt(self.studio.sesja.doc)
        if dane is None:
            self.komunikat("ostrzezenie", T("Najpierw przelicz obudowę."))
            return
        zapis.niezalezna_kopia(dane)
        self.komunikat("gotowe", T("Dodano kopię brył bez związku z projektem."))

    def zapisz_tpu(self):
        zapisz_tpu_do_katalogu(self, self.uszczelki)

    def _zmien_nazwe(self):
        if self.nazwa.text().strip() and self.nazwa.text() != self.studio.sesja.projekt["nazwa"]:
            self.studio.sesja.zmien(lambda p: p.update(nazwa=self.nazwa.text().strip()))

    # ---- ogłoszenia: rzeczy, których nie wolno przeoczyć

    def sprawdz_wersje(self):
        """Po instalacji nowej wersji FreeCAD dalej używa starej, wczytanej do pamięci; trzeba go uruchomić ponownie."""
        nowa = srodowisko.nowsza_wersja_na_dysku()
        if nowa:
            self.zegar_wersji.stop()
            self.oglos("ostrzezenie", T("Zainstalowano wersję {0}, a działa jeszcze {1}. Zapisz pracę i uruchom FreeCAD ponownie.").format(nowa, WERSJA))
        return nowa

    def zaproponuj_odzyskanie(self, nazwa):
        self.oglos("informacja", T("Projekt „{0}” nie został zapisany.").format(nazwa), (T("Przywróć"), T("Wczytuje projekt taki, jaki był przed zamknięciem programu."), self.studio.odzyskaj),
                   (T("Usuń"), T("Usuwa kopię niezapisanego projektu."), srodowisko.zapomnij_niezapisany))

    def opowiedz_o_przerwaniu(self, slad, jest_projekt):
        """`slad` to treść dziennika; do okna trafia tylko ostatni krok, a całość kopiuje przycisk."""
        kroki = [w for w in slad.splitlines() if " s, " in w and ": " in w]
        krok = kroki[-1].split(": ", 1)[1] if kroki else "-"
        przywroc = ((T("Przywróć"), T("Wczytuje projekt taki, jaki był przed zamknięciem programu."), self.studio.odzyskaj),
                    (T("Przywróć bez wzorów"), T("Ten sam projekt z gładkimi ściankami. Liczy się szybciej i zajmuje mniej pamięci."), self.studio.odzyskaj_bez_wzorow)) if jest_projekt else ()
        self.oglos("ostrzezenie", T("Poprzednim razem FreeCAD zamknął się w trakcie przeliczania. Ostatni krok: {0}.").format(krok), *przywroc,
                   (T("Kopiuj opis"), T("Kopiuje przebieg przeliczania do schowka. Wklej go w zgłoszeniu, a łatwiej będzie znaleźć przyczynę."), lambda: QtWidgets.QApplication.clipboard().setText(slad)))
        dziennik.zapomnij()

    def oglos(self, poziom_, tresc, *przyciski):
        oproznij(self.ogloszenia)
        self.ogloszenia.addWidget(Komunikat(self.studio.styl, poziom_, tresc))
        if przyciski:
            zamknij = lambda akcja: (oproznij(self.ogloszenia), akcja())
            self.ogloszenia.addLayout(poziom(*(guzik(nazwa, lambda a=akcja: zamknij(a), podpowiedz=podpowiedz) for nazwa, podpowiedz, akcja in przyciski), None))

    # ---- widok

    def _widok(self):
        """Stale widoczny: po przeliczeniu brył jednym kliknięciem widać wnętrze albo rozłożoną obudowę."""
        self.widok = Wybor(widok_3d.TRYBY, widok_3d.PLANSZA, 3, podpowiedz=podp("widok_bryl"), opis=T("Widok obudowy"))
        self.widok.wybrano.connect(self.studio.wybierz_widok)
        self.rysunek = guzik(T("Rysunek…"), self.studio.rysunek_zlozeniowy, podpowiedz=podp("rysunek_zlozeniowy"))
        self.rysunek.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.widok.layout().addWidget(self.rysunek, 1, 2)
        for g in (*self.widok.przyciski.values(), self.rysunek):
            g.setStyleSheet("padding: 4px 2px;")
        self.suwak = dymek(QtWidgets.QSlider(Qt.Horizontal), podp("suwak_widoku"))
        self.suwak.setRange(0, 100)
        self.suwak.valueChanged.connect(lambda v: self.studio.suwak_3d(v / 100))
        self.suwak.setVisible(False)
        w = QtWidgets.QWidget()
        w.setLayout(pion(self.widok, self.suwak, odstep=6))
        return w

    def odswiez_widok(self):
        tryb = self.studio.biezacy_widok
        self.widok.ustaw(tryb)
        self.suwak.setVisible(tryb in widok_3d.Z_SUWAKIEM)
        if tryb in widok_3d.Z_SUWAKIEM:
            self.suwak.blockSignals(True)
            self.suwak.setValue(int(100 * self.studio.widok_3d.suwak[tryb]))
            self.suwak.blockSignals(False)

    # ---- stopka

    def _stopka(self):
        self.wiadomosc = pion()
        self.pasek = QtWidgets.QProgressBar()
        self.pasek.setVisible(False)
        self.przywroc = guzik(T("Anuluj zmiany"), self.studio.sesja.przywroc_zastosowany, podpowiedz=podp("anuluj_zmiany"))
        self.eksport = guzik(T("Eksport…"), self.studio.eksportuj, podpowiedz=podp("eksport"))
        self.przelicz = guzik(T("Przelicz bryły"), self._glowny, "glowny", podp("przelicz"))
        self.dokumentacja = guzik(T("Dokumentacja…"), self.studio.dokumentacja, podpowiedz=podp("dokumentacja"))
        p = QtWidgets.QWidget()
        # Jak w pozostałych dodatkach: opis opcji, stan, główny przycisk na całą szerokość, spokojne pod nim.
        p.setLayout(pion(OpisOpcji(self), self.wiadomosc, self.pasek, self.przelicz, poziom(self.przywroc, self.eksport, self.dokumentacja), odstep=8))
        return p

    def _odswiez(self):
        if self.liczy:
            return
        s = self.studio.sesja
        self.przelicz.setEnabled(not s.braki)
        self.przelicz.setText(T("Przelicz bryły") if s.niezastosowane else T("Bryły aktualne"))
        self.przywroc.setEnabled(s.zastosowany is not None and s.niezastosowane)
        bledy = len(s.raport.bledy)
        self.zakladki.przyciski["kontrola"].setText(T("Kontrola {0}").format(bledy) if bledy else T("Kontrola"))
        if not self.nazwa.hasFocus():
            self.nazwa.setText(s.projekt["nazwa"])

    def komunikat(self, poziom_, tresc, *przyciski):
        oproznij(self.wiadomosc)
        self.wiadomosc.addWidget(Komunikat(self.studio.styl, poziom_, tresc))
        if przyciski:
            self.wiadomosc.addLayout(poziom(*przyciski, None))

    def pokaz_bledy(self, bledy):
        """Sama liczba błędów nic nie mówi: pierwszy z nich widać od razu, a przycisk prowadzi do reszty."""
        self.komunikat("blad", T("Obudowa przeliczona, błędy: {0}. Pierwszy: {1}.").format(len(bledy), bledy[0].tresc.rstrip(".")),
                       guzik(T("Pokaż wszystkie"), lambda: self.pokaz_strone("kontrola"), podpowiedz=podp("pokaz_bledy")))

    def zajety(self, tak):
        """Na czas obliczeń edycja jest wyłączona, a główny przycisk służy do przerwania."""
        self.liczy, self.przerwane = tak, False
        self.pasek.setVisible(tak)
        for w in (self.eksport, self.dokumentacja, self.przywroc, self.strony, self.prosty, self.nazwa, self.studio.okno):
            w.setEnabled(not tak)
        self.przelicz.setEnabled(True)
        if tak:
            self.przelicz.setText(T("Przerwij"))
        else:
            self._odswiez()

    def przerwij(self):
        self.przerwane = True

    def _glowny(self):
        self.przerwij() if self.liczy else self.studio.zastosuj()

    def pokaz_postep(self, ulamek, opis):
        self.pasek.setValue(int(100 * ulamek))
        self.pasek.setFormat(T(opis))

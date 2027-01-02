"""Edytor: karta z planszą obok widoku 3D, panel po prawej i polecenia wspólne dla obu.

Edytor nie potrzebuje dokumentu. Powstaje on dopiero przy pierwszym przeliczeniu
brył, więc samo wejście do środowiska niczego nikomu nie dokłada do pliku.
"""

import copy
import os
from contextlib import contextmanager

import FreeCAD as App
import FreeCADGui as Gui

from .. import NAZWA, sciezka
from ..bryly import prymitywy
from ..dokument import dziennik, eksport, obiekty, srodowisko, szablony, zapis
from ..rdzen import aku_gotowe, biblioteka as bib, galki, projekt as pr, radio_gotowe
from ..rdzen.podpowiedzi import tekst as podp
from . import okna
from .biblioteka_panel import OknoWymiarow
from .. import wyglad
from .kontrolki import wlacz_dymki
from .okno_galki import OknoGalki
from .okno_pierscieni import OknoPierscieni
from .okno_pierwsza import OknoPierwszej
from .okno_planszy import OknoPlanszy
from .okno_poprawek import OknoPoprawek
from .okno_akumulatorow import OknoAkumulatorow
from .okno_jokera import OknoJokera
from .okno_radiostacji import OknoRadiostacji
from .okno_uszczelki import OknoUszczelki
from .panel_boczny import PanelBoczny
from .panel_faktury import PasekPodgladu
from .powierzchnie import przekaz
from .przesuwanie_3d import PrzesuwanieGalek
from .qt import Qt, QtCore, QtGui, QtWidgets
from .sesja import Sesja
from .styl import Styl
from .widok_3d import PLANSZA, ZLOZONA, Widok3D
from .widok_freecad import WIDOKI as POLECENIA_WIDOKU, KostkaWidokow, WidokFreeCAD
from enclosure_studio.jezyk import T

FILTR_PROJEKTU = T("Projekt Generatora Pudełek (*.json)")
SRODOWISKO = "EnclosureStudioWorkbench"
RAMKA_OKNA = 12
CISZA_PRZED_ZACHOWANIEM = 1500      # ms bez zmian, po których niezapisany projekt trafia na dysk
CO_ILE_ODSWIEZAC = 150           # ms między odświeżeniami okna w trakcie jednego kroku
_studio = None


# ------------------------------------------------------------------ otwieranie

def otworz(doc=None, projekt=None):
    """Pokazuje edytor. Obudowa z dokumentu otwiera się sama; bez niej jest pusta plansza."""
    doc = doc or _biezacy_dokument()
    s = biezace()
    if s is None or projekt is not None:
        return _nowe(doc, projekt)
    if s.sesja.doc == doc or doc is None:
        s.pokaz()
    elif s.sesja.niezastosowane and not s.sesja.pusta:
        s.pokaz()
        s.zapytaj_o_dokument(doc)
    else:
        return _nowe(doc, None)
    return s


def _nowe(doc, projekt):
    global _studio
    if biezace():
        _studio.zamknij()
    _studio = Studio(doc, projekt)
    _studio.pokaz()
    return _studio


def _biezacy_dokument():
    """Dokument z próbnikami jest pomocniczy: obudowa nie ma w nim czego szukać."""
    doc = App.ActiveDocument
    return doc if doc is not None and doc.Label != okna.DOKUMENT_PROBNIKOW else None


def otworz_szablon(klucz):
    s = biezace() or otworz()
    s.otworz_szablon(klucz)
    return s


def otworz_instrukcje():
    """Otwiera instrukcję PDF w programie, którego użytkownik używa do takich plików."""
    plik = sciezka("dokumentacja", "INSTRUKCJA.pdf")
    if not QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(plik)):
        QtWidgets.QMessageBox.information(Gui.getMainWindow(), NAZWA, T("Nie udało się otworzyć instrukcji. Plik jest tutaj:\n{0}").format(plik))


def biezace():
    return _studio if _studio is not None and _studio.zyje() else None


def opuszczono_srodowisko():
    """Przy pracy w innym środowisku panel zostaje tylko obok planszy, a widok 3D odzyskuje całą szerokość."""
    if biezace():
        _studio.pokaz_dok(w_srodowisku=False)


@contextmanager
def _odswieza_okno():
    """W środku długiego kroku okno się tylko przerysowuje. Kliknięcia czekają do końca kroku, bo zmieniłyby projekt w trakcie liczenia."""
    zegar = QtCore.QElapsedTimer()
    zegar.start()

    def odswiez():
        if zegar.elapsed() > CO_ILE_ODSWIEZAC:
            QtWidgets.QApplication.processEvents(QtCore.QEventLoop.ExcludeUserInputEvents)
            zegar.restart()

    prymitywy.oddech[0] = odswiez
    try:
        yield
    finally:
        prymitywy.oddech[0] = prymitywy._nic


# ------------------------------------------------------------------ edytor

class Studio(QtCore.QObject):
    def __init__(self, doc=None, projekt=None):
        super().__init__(Gui.getMainWindow())
        self.styl = Styl()
        wyglad.zmiana().zmieniono.connect(self._po_zmianie_wygladu)
        wlacz_dymki(srodowisko.ustawienia().GetBool("Dymki", True))
        self.sesja, self.widok_3d = Sesja(doc, projekt), Widok3D()
        self._zapisany = copy.deepcopy(self.sesja.projekt)      # stan, którego utrata nic nie kosztuje
        self._otwarte, self._schowane, self._widok_przed_zapisem = False, False, ZLOZONA
        self.przesuwanie, self._w_3d = PrzesuwanieGalek(self), False
        self._dodaj_plansze()
        self._dodaj_panel()
        self._otwarte = True
        self._uwazaj_na_zadania()
        self.obszar.installEventFilter(self)
        self.obszar.subWindowActivated.connect(self._zmieniono_karte)
        App.addDocumentObserver(self)
        self.sesja.wskazano_zlacze.connect(self._wskazano_zlacze)
        self.zegar_kopii = QtCore.QTimer(self, singleShot=True, interval=CISZA_PRZED_ZACHOWANIEM, timeout=self._zachowaj)
        self.sesja.zmieniono.connect(self.zegar_kopii.start)
        self.sesja.zmieniono.connect(self._przemaluj)
        self.sesja.zastosowano.connect(self._zastosowano)
        self.panel.sprawdz_wersje() or self._powiedz_o_przerwaniu() or self._zaproponuj_odzyskanie()

    def _przemaluj(self):
        """Kolor to tylko wygląd, więc widać go w 3D od razu, bez przeliczania brył."""
        paleta, poprzednia = self.sesja.projekt["parametry"]["barwy"], getattr(self, "_paleta", None)
        self._paleta = paleta
        dane = zapis.znajdz_projekt(App.ActiveDocument) if poprzednia not in (None, paleta) else None
        if dane:
            obiekty.przemaluj(zapis.czesci(dane) + zapis.faktury(dane), paleta)

    def _dodaj_plansze(self):
        """Karta powstaje przez FreeCAD, a nie wprost w Qt, bo tylko taka dostaje polecenia lupy, kostki i zapisu."""
        okno_glowne = Gui.getMainWindow()
        self.obszar = okno_glowne.findChild(QtWidgets.QMdiArea)
        self.okno = OknoPlanszy(self)
        self.widok = WidokFreeCAD(self.okno, self._obsluga())
        okno_glowne.addWindow(self.widok)
        self.podokno = next(w for w in self.obszar.subWindowList() if w.widget() and w.widget().isAncestorOf(self.okno))
        self.podokno.setWindowTitle(NAZWA)
        self.podokno.setAttribute(Qt.WA_DeleteOnClose)
        self.podokno.installEventFilter(self)
        self.kostka = KostkaWidokow(self.widok, self._plansza_aktywna, self)

    def _dodaj_panel(self):
        okno_glowne = Gui.getMainWindow()
        self.dok = QtWidgets.QDockWidget(NAZWA, okno_glowne)
        self.dok.setObjectName("EnclosureStudioPanel")
        self.panel = PanelBoczny(self)
        self.dok.setWidget(self.panel)
        stan = srodowisko.stan_okna()
        self.podglad_faktur = PasekPodgladu(self.okno, self.panel.faktury)
        tryb = srodowisko.tryb_panelu()
        self.panel.pokaz_strone(stan.get("zakladka", "element"))
        self.panel.ustaw_tryb(tryb)

    def _obsluga(self):
        """Polecenia FreeCAD, które plansza wykonuje sama: {nazwa: (czy dostępne, akcja)}."""
        zawsze, s = lambda: True, self.sesja
        do_zapisu = lambda: not s.pusta and not s.braki
        return {
            "ViewFit": (zawsze, lambda: self.okno.plansza.dopasuj()),
            "ViewSelection": (zawsze, lambda: self.okno.plansza.dopasuj_zaznaczenie()),
            **{p: (zawsze, lambda w=w: self.okno.pokaz_widok(w)) for p, w in POLECENIA_WIDOKU.items()},
            "Undo": (lambda: s.historia.mozna_cofnac, s.cofnij),
            "Redo": (lambda: s.historia.mozna_ponowic, s.ponow),
            "Save": (do_zapisu, lambda: self.zapisz_dokument("Save")),
            "SaveAs": (do_zapisu, lambda: self.zapisz_dokument("SaveAs")),
        }

    # ---- okna FreeCAD wokół planszy

    def _uwazaj_na_zadania(self):
        self.zadania = Gui.getMainWindow().findChild(QtWidgets.QDockWidget, "Tasks")
        self._pojemniki = [q for q in Gui.getMainWindow().findChildren(QtWidgets.QTabWidget) if q.objectName().startswith("Overlay")]
        if self.zadania:
            self.zadania.installEventFilter(self)

    def _plansza_aktywna(self):
        return self._otwarte and self.obszar.activeSubWindow() is self.podokno

    def _zmieniono_karte(self, *_):
        """Pływający panel zadań zasłaniałby planszę, więc znika z nią na wierzchu i wraca przy widoku 3D."""
        if not self._otwarte:
            return
        self.kostka.wlacz()
        self.przesuwanie.podepnij(self._okno_3d())
        self.panel.odswiez_widok()
        self.pokaz_dok(Gui.activeWorkbench().name() == SRODOWISKO)
        if not self.zadania:
            return
        if self._plansza_aktywna():
            self._schowaj_zadania()
        elif self._schowane:
            self._pokaz_zadania()

    def pokaz_dok(self, w_srodowisku):
        if w_srodowisku or self._plansza_aktywna():
            wyglad.pokaz_dok(self.dok)
        else:
            self.dok.hide()

    def _schowaj_zadania(self):
        if not self._plansza_aktywna():
            return
        nakladka = self._nakladka_zadan()
        if self.zadania.isVisible() or (nakladka and nakladka.isVisible()):
            self._schowane = True
            self.zadania.hide()
            if nakladka:
                nakladka.hide()

    def _pokaz_zadania(self):
        self._schowane = False
        nakladka = self._nakladka_zadan()
        if nakladka:
            nakladka.show()
        self.zadania.show()

    def _nakladka_zadan(self):
        """Przezroczysty pojemnik FreeCAD, w którym leży panel zadań; sam panel schowany zostawia po sobie pasek tytułu.

        Gdy użytkownik trzyma w pojemniku także inne panele, nie ruszamy go.
        """
        # parentWidget() unieważniłby w PySide uchwyt panelu, więc szukamy od góry.
        w = next((q for q in self._pojemniki if q.isAncestorOf(self.zadania)), None)
        inne = [d for d in w.findChildren(QtWidgets.QDockWidget) if d.objectName() != "Tasks" and d.isVisible()] if w else []
        return None if inne else w

    def eventFilter(self, obiekt, zdarzenie):
        if not self._otwarte:
            return False
        if obiekt is self.podokno:
            if zdarzenie.type() == QtCore.QEvent.Close:
                self._zamknieto()
        elif obiekt is self.obszar:
            if zdarzenie.type() == QtCore.QEvent.Resize:
                QtCore.QTimer.singleShot(0, self._zmiesc)
        elif zdarzenie.type() == QtCore.QEvent.Show:
            QtCore.QTimer.singleShot(0, self._schowaj_zadania)
        return False

    def _zmiesc(self):
        if self._otwarte:
            self.okno.zmiesc_biblioteke(self.obszar.viewport().width())
            if self.podokno.isMaximized() and self.podokno.width() > self.obszar.viewport().width():
                # Zmaksymalizowane okno nie zmniejsza się samo, gdy zmaleje jego najmniejszy rozmiar.
                self.podokno.showNormal()
                self.podokno.showMaximized()

    # ---- życie edytora

    def zyje(self):
        return self._otwarte

    def pokaz(self):
        self._zmiesc()
        self.obszar.setActiveSubWindow(self.podokno)
        self.podokno.showMaximized()
        wyglad.pokaz_dok(self.dok)
        self.okno.plansza.setFocus()
        # Karta planszy staje się aktywna jeszcze przed podpięciem sygnałów, więc panel zadań trzeba schować także tutaj.
        self._zmieniono_karte()

    def zamknij(self):
        if self._otwarte:
            self.podokno.close()

    def _zamknieto(self):
        self._zachowaj()
        if self.sesja.doc is not None and self.sesja.doc.Name in App.listDocuments():
            self.widok_3d.pokaz(self.sesja.doc, self.sesja.calosc, ZLOZONA)
        self._otwarte = False
        self.kostka.odepnij()
        self.obszar.removeEventFilter(self)
        self.panel.przerwij()
        srodowisko.zapisz_stan_okna(self._stan_okna())
        App.removeDocumentObserver(self)
        self.obszar.subWindowActivated.disconnect(self._zmieniono_karte)
        if self.zadania:
            self.zadania.removeEventFilter(self)
            if self._schowane:
                self._pokaz_zadania()
        Gui.getMainWindow().removeDockWidget(self.dok)
        self.dok.deleteLater()

    def _stan_okna(self):
        """Wybory, które mają wrócić przy następnym otwarciu: karta, warstwy, siatka i tryb rysunku."""
        plansza = self.okno.plansza
        return {"zakladka": self.panel.biezaca, "warstwy": plansza.warstwy, "siatka": plansza.siatka,
                "przyciaganie": plansza.przyciaganie, "tryb": plansza.tryb}

    # ---- dokumenty

    def slotStartSaveDocument(self, doc, _plik):
        """Przezroczysta skorupa i schowane przewody to tylko widok, więc nie mogą trafić do pliku."""
        if doc == self.sesja.doc:
            self._widok_przed_zapisem = self.widok_3d.tryb
            self.widok_3d.pokaz(doc, self.sesja.calosc, ZLOZONA)

    def slotFinishSaveDocument(self, doc, _plik):
        if doc == self.sesja.doc and self._widok_przed_zapisem != ZLOZONA:
            self.widok_3d.pokaz(doc, self.sesja.calosc, self._widok_przed_zapisem)

    def slotDeletedDocument(self, doc):
        if doc == self.sesja.doc:
            # Zmiana karty przychodzi jeszcze przed zamknięciem edytora, a wtedy dokumentu już nie ma.
            self.sesja.doc = None
            QtCore.QTimer.singleShot(0, self.zamknij)

    def slotCreatedDocument(self, doc):
        """Plik otwarty przy pustej planszy pokazuje swoją obudowę od razu, bez ponownego wchodzenia do środowiska.

        O końcu wczytywania FreeCAD dodatków nie zawiadamia, więc sprawdzamy dokument, gdy przestanie się wczytywać.
        """
        if self.sesja.pusta and Gui.activeWorkbench().name() == SRODOWISKO:
            QtCore.QTimer.singleShot(0, lambda: self._przejmij(doc.Name))

    def _przejmij(self, nazwa):
        doc = App.listDocuments().get(nazwa)
        if doc is None or not self._otwarte or not self.sesja.pusta:
            return
        if doc.Restoring:
            QtCore.QTimer.singleShot(200, lambda: self._przejmij(nazwa))
        elif zapis.znajdz_projekt(doc):
            _nowe(doc, None)

    def zapytaj_o_dokument(self, doc):
        if zapis.znajdz_projekt(doc):
            self.panel.oglos("informacja", T("W dokumencie „{0}” jest inna obudowa. Bieżący projekt ma nieprzeliczone zmiany.").format(doc.Label),
                             (T("Otwórz tamtą"), T("Zamyka bieżący projekt i otwiera obudowę z aktywnego dokumentu."), lambda: _nowe(doc, None)),
                             (T("Zostań tutaj"), T("Zostawia bieżący projekt na planszy."), lambda: None))

    def zapisz_dokument(self, polecenie):
        """Zwykły zapis FreeCAD: najpierw bryły, żeby w pliku było to samo, co na planszy, potem jego własne okno zapisu."""
        if self.sesja.niezastosowane and not self.zastosuj():
            return
        widok = self._okno_3d()
        if widok is None:
            return
        self.obszar.setActiveSubWindow(widok)
        Gui.SendMsgToActiveView(polecenie)
        self.pokaz()

    # ---- niezapisany projekt

    def _zachowaj(self):
        """Dopóki nie ma dokumentu, FreeCAD nie zapyta o zapis i nie zrobi kopii, więc robi ją edytor."""
        if self.sesja.doc is None and (self.sesja.projekt["elementy"] or self.sesja.projekt["galki"]) and self.sesja.projekt != self._zapisany:
            srodowisko.zachowaj_niezapisany(pr.do_json(self.sesja.projekt))

    def _zapisano(self):
        self._zapisany = copy.deepcopy(self.sesja.projekt)
        srodowisko.zapomnij_niezapisany()

    def _zastosowano(self):
        self._zapisano()
        self.nalozenie_3d()
        # Nowy dokument sam wychodzi na wierzch, a użytkownik pracuje dalej na planszy.
        if not self._plansza_aktywna() and not self._w_3d:
            self.obszar.setActiveSubWindow(self.podokno)

    def _powiedz_o_przerwaniu(self):
        """FreeCAD zniknął w trakcie liczenia: pokazujemy, na czym, i dajemy projekt z powrotem."""
        slad = dziennik.przerwany()
        if slad:
            self.panel.opowiedz_o_przerwaniu(slad, bool(srodowisko.niezapisany()))
        return bool(slad)

    def odzyskaj_bez_wzorow(self):
        """Wzory ścianek to najcięższa część modelu; bez nich projekt liczy się na słabszym komputerze."""
        self._zacznij({**pr.z_json(srodowisko.niezapisany()), "faktury": {}})

    def _zaproponuj_odzyskanie(self):
        tekst = srodowisko.niezapisany()
        if not tekst or not self.sesja.pusta:
            return
        try:
            self.panel.zaproponuj_odzyskanie(pr.z_json(tekst)["nazwa"])
        except pr.BladProjektu:
            srodowisko.zapomnij_niezapisany()

    def odzyskaj(self):
        self._zacznij(pr.z_json(srodowisko.niezapisany()))

    # ---- projekty

    def _zacznij(self, projekt, osobny=True):
        """Podmienia projekt na planszy. `osobny` zostawia dotychczasową obudowę w jej dokumencie bez zmian."""
        if osobny:
            self.sesja.odlacz_dokument()
        self.sesja.podmien(projekt)
        self.okno.plansza.dopasuj()

    def nowy_projekt(self):
        self._zacznij(self.sesja.nowy_projekt())
        self.panel.komunikat("gotowe", T("Pusta plansza. Przeciągnij na nią podzespół z biblioteki."))

    def krok_po_kroku(self):
        okno = OknoPierwszej(self.sesja, self.styl, self.panel)
        zgoda = okno.exec()
        self.okno.biblioteka.odswiez()      # w kreatorze mógł powstać nowy podzespół ze zdjęcia
        if not zgoda or okno.projekt is None:
            return
        self._zacznij(okno.projekt)
        self.panel.ustaw_tryb("prosty")
        self.panel.komunikat("gotowe", T("Obudowa jest na planszy. Popraw, co chcesz, a potem naciśnij „Przelicz bryły”."))

    def gotowe_radiostacje(self):
        okno = OknoRadiostacji(self.sesja, self.styl, self.panel)
        if okno.exec() and okno.wybrana:
            self.wstaw_radiostacje(okno.wybrana, okno.wyposazenie, okno.scianki.currentData())

    def joker(self):
        okno = OknoJokera(self.sesja, self.styl, self.panel)
        if not okno.exec() or okno.projekt is None:
            return
        self._zacznij(okno.projekt)
        self.okno.pokaz_scianke("przod")
        self.panel.komunikat("gotowe", T("Obudowa do Jokera jest na planszy. Naciśnij „Przelicz bryły”, a potem „Widok 3D”."))

    def gotowe_akumulatory(self):
        okno = OknoAkumulatorow(self.sesja, self.styl, self.panel)
        if okno.exec() and okno.wybrana:
            (self.wstaw_radiostacje if okno.radiostacja else self.wstaw_z_akumulatorem)(okno.wybrana)

    def wstaw_z_akumulatorem(self, klucz):
        self._zacznij(aku_gotowe.nowa(klucz, self.sesja.biblioteka, self.sesja.nowy_projekt()))
        self.panel.komunikat("gotowe", T("Obudowa „{0}” jest na planszy. Naciśnij „Przelicz bryły”, a potem „Widok 3D”.").format(aku_gotowe.GOTOWE[klucz].nazwa))

    def wstaw_radiostacje(self, klucz, wyposazenie=True, scianki=radio_gotowe.JAK_W_ZESTAWIE):
        """Z wyposażeniem powstaje nowy projekt, a bez niego bieżący dostaje tylko wielkość i wygląd."""
        biblioteka, nazwa = self.sesja.biblioteka, radio_gotowe.GOTOWE[klucz].nazwa
        if wyposazenie:
            self._zacznij(radio_gotowe.nowa(klucz, biblioteka, self.sesja.nowy_projekt(), scianki))
        else:
            self.sesja.zmien(lambda p: radio_gotowe.zastosuj(p, klucz, biblioteka, False, scianki), uklada=True)
        self.okno.pokaz_scianke("przod")
        self.panel.komunikat("gotowe", T("Radiostacja „{0}” jest na planszy. Naciśnij „Przelicz bryły”, a potem „Widok 3D”.").format(nazwa))

    def nowy_podzespol(self):
        self.okno.biblioteka.nowy_ze_zdjecia()

    def otworz_szablon(self, klucz):
        self._zacznij(szablony.wczytaj(klucz))
        self._zapisano()
        self.panel.komunikat("gotowe", T("Otwarto: {0}. Naciśnij „Przelicz bryły”, żeby zbudować części.").format(self.sesja.projekt['nazwa']))

    def zapisz_json(self):
        start = os.path.join(srodowisko.katalog_projektow(), eksport.nazwa_pliku(self.sesja.projekt["nazwa"]) + ".json")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self.panel, T("Zapisz projekt"), start, FILTR_PROJEKTU)
        if plik:
            self.zapisz_json_w(plik if plik.endswith(".json") else plik + ".json")

    def zapisz_json_w(self, plik):
        try:
            eksport.zapisz_projekt(self.sesja.projekt, plik)
        except OSError as blad:
            self._ostrzez(T("Nie zapisano projektu"), f"{plik}\n\n{blad}")
            return
        srodowisko.zapamietaj_projekt(plik)
        self._zapisano()
        self.panel.komunikat("gotowe", T("Zapisano: {0}").format(plik))

    def zapisz_szablon(self):
        nazwa, tak = QtWidgets.QInputDialog.getText(self.panel, T("Zapisz jako szablon"), T("Nazwa szablonu:"), text=self.sesja.projekt["nazwa"])
        if tak and nazwa.strip():
            szablony.zapisz(self.sesja.projekt, nazwa.strip())
            self.panel.komunikat("gotowe", T("Szablon „{0}” jest już w „Menu”, w gotowych projektach.").format(nazwa.strip()))

    def otworz_json(self):
        plik, _ = QtWidgets.QFileDialog.getOpenFileName(self.panel, T("Otwórz projekt"), srodowisko.katalog_projektow(), FILTR_PROJEKTU)
        if plik:
            self.wczytaj_json(plik)

    def wczytaj_json(self, plik):
        """Odmowę pokazuje osobne okno: komunikat na dole panelu ginął poza ekranem i wyglądało to, jakby nic się nie stało."""
        try:
            projekt = eksport.wczytaj_projekt(plik)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as blad:
            powod = str(blad) if isinstance(blad, (OSError, ValueError)) else T("plik jest uszkodzony albo niekompletny")
            self._ostrzez(T("Nie otwarto projektu"), f"{os.path.basename(plik)}\n\n{powod[:1].upper()}{powod[1:]}.")
            return
        # Ta sama nazwa oznacza nowszą wersję tej samej obudowy, więc zostaje w jej dokumencie.
        poprawione = pr.popraw_zakresy(projekt)
        self._zacznij(projekt, osobny=projekt["nazwa"] != (self.sesja.zastosowany or projekt)["nazwa"])
        srodowisko.zapamietaj_projekt(plik)
        self._zapisano()
        if poprawione:
            self.panel.komunikat("ostrzezenie", T("Otwarto: {0}. Wartości spoza bezpiecznego zakresu zmieniono na najbliższe dozwolone: {1}.").format(projekt['nazwa'], '; '.join(poprawione)))
        else:
            self.panel.komunikat("gotowe", T("Otwarto: {0}. Naciśnij „Przelicz bryły”, żeby zbudować części.").format(projekt['nazwa']))

    def _ostrzez(self, tytul, tresc):
        QtWidgets.QMessageBox.warning(self.panel, tytul, tresc)

    # ---- bryły

    def zastosuj(self):
        """Buduje bryły z paskiem postępu; błąd albo przerwanie zostawia dokument i projekt w edytorze bez zmian."""
        if self.panel.liczy:
            return False
        self.panel.zajety(True)
        try:
            # Projekt ma przetrwać nawet wtedy, gdy liczenie zamknie cały program.
            self._zachowaj()
            with dziennik.Dziennik() as slad, _odswieza_okno():
                for ulamek, opis in self.sesja.kroki_zastosowania():
                    slad.krok(opis)
                    self.panel.pokaz_postep(ulamek, opis)
                    QtWidgets.QApplication.processEvents()
                    if self.panel.przerwane:
                        if self.zyje():
                            self.panel.komunikat("ostrzezenie", T("Przerwano. W dokumencie została poprzednia wersja obudowy."))
                        return False
        except Exception as blad:  # noqa: BLE001 — każdy błąd geometrii ma trafić do użytkownika, nie zamknąć edytor
            App.Console.PrintError(f"{NAZWA}: {type(blad).__name__}: {blad}\n")
            self.panel.komunikat("blad", T("Nie przeliczono obudowy: {0}. Poprzednia wersja w dokumencie została bez zmian.").format(blad))
            return False
        finally:
            if self.zyje():
                self.panel.zajety(False)
        if not self.zyje():
            return False
        bledy = self.sesja.raport.bledy
        self.panel.pokaz_bledy(bledy) if bledy else self.panel.komunikat("gotowe", T("Obudowa przeliczona."))
        return True

    def bryly_do_przekroju(self):
        """Aktualny zespół brył; gdy projekt się zmienił, liczy go bez faktur i bez ruszania dokumentu."""
        s = self.sesja
        if s.zespol is not None and not s.niezastosowane:
            return s.zespol
        if s.braki or self.panel.liczy:
            return None
        self.panel.zajety(True)
        try:
            for ulamek, opis in s.kroki_podgladu():
                self.panel.pokaz_postep(ulamek, T("przekrój: {0}").format(opis))
                QtWidgets.QApplication.processEvents()
                if self.panel.przerwane:
                    return None
        except Exception as blad:  # noqa: BLE001 — przekrój jest tylko podglądem, więc błąd kończy się komunikatem
            self.panel.komunikat("blad", T("Nie policzono przekroju: {0}").format(blad))
            return None
        finally:
            if self.zyje():
                self.panel.zajety(False)
        return s.zespol_podgladu

    # ---- widok 3D

    def _okno_3d(self):
        doc = self.sesja.doc
        return next((w for w in self.obszar.subWindowList() if w is not self.podokno and doc.Label in w.windowTitle()), None) if doc else None

    def _ustaw_3d(self):
        if self.sesja.doc is not None:
            widok = Gui.getDocument(self.sesja.doc.Name).ActiveView
            widok.viewIsometric()
            widok.fitAll()

    def pokaz_3d(self, tryb=None):
        """Karta 3D w wybranym trybie; bez niego w tym, w którym była ostatnio."""
        if self.sesja.niezastosowane and not self.zastosuj():
            self.panel.odswiez_widok()
            return False
        widok = self._okno_3d()
        if widok:
            self.obszar.setActiveSubWindow(widok)
            widok.showMaximized()
            self.przesuwanie.podepnij(widok)
        self.nalozenie_3d(tryb)
        self._ustaw_3d()
        self.panel.odswiez_widok()
        return widok is not None

    def odswiez_model(self, przed, co=None):
        """Po przeciągnięciu gałki na modelu: samo przestawienie jest natychmiastowe, a założenie na oś przelicza bryły, bo zmienia się otwór gałki."""
        self._w_3d = True
        try:
            gotowe = self.sesja.przesun_w_dokumencie(przed) or self.zastosuj()
        finally:
            self._w_3d = False
        if gotowe and not self.sesja.raport.bledy:
            self.panel.komunikat("gotowe", co or T("Gałka przestawiona. Zbliż ją do osi enkodera albo potencjometru, a sama na nią wskoczy."))
        self.panel.odswiez_widok()

    def nalozenie_3d(self, tryb=None):
        """Obudowa otwarta z pliku nie ma jeszcze brył w pamięci, ale do ułożenia widoku wystarczy jej plan."""
        self.widok_3d.pokaz(self.sesja.doc, None if self.sesja.niezastosowane else self.sesja.calosc, tryb)

    def wybierz_widok(self, tryb):
        """Przełącznik w panelu: plansza albo jeden ze sposobów oglądania brył."""
        if tryb == PLANSZA:
            self.obszar.setActiveSubWindow(self.podokno)
            self.panel.odswiez_widok()
        else:
            self.pokaz_3d(tryb)

    def suwak_3d(self, ulamek):
        if self.widok_3d.tryb in self.widok_3d.suwak:
            self.widok_3d.suwak[self.widok_3d.tryb] = ulamek
            self.nalozenie_3d()

    @property
    def biezacy_widok(self):
        return PLANSZA if self._plansza_aktywna() or self._okno_3d() is None else self.widok_3d.tryb

    def rysunek_zlozeniowy(self):
        from .okno_rysunku import OknoRysunku      # rysunek jest potrzebny na końcu pracy, a edytor ma się otwierać szybko
        if self.pokaz_3d(ZLOZONA):
            QtWidgets.QApplication.processEvents()
            OknoRysunku(self, Gui.getMainWindow()).exec()
            self._ustaw_3d()

    def obok_siebie(self):
        """Plansza po lewej, widok 3D po prawej; bibliotekę chowamy, żeby plansza miała miejsce."""
        if self._okno_3d() is None and not self.zastosuj():
            return
        widok = self._okno_3d()
        self.okno.przelacznik_biblioteki.setChecked(False)
        r = self.obszar.viewport().rect()
        # Paski planszy mają stałą szerokość; gdyby dostały mniej, przyciski zaszłyby na siebie.
        polowa = min(max(r.width() * 6 // 10, self.okno.minimumSizeHint().width() + RAMKA_OKNA), r.width() * 3 // 4)
        for w, x, szer in ((widok, polowa, r.width() - polowa), (self.podokno, 0, polowa)):
            w.showNormal()
            w.setGeometry(x, 0, szer, r.height())
        # Dopiero po ułożeniu okien znane są ich rozmiary, więc dopasowanie widoków czeka.
        QtCore.QTimer.singleShot(50, self._ustaw_3d)
        QtCore.QTimer.singleShot(50, self.okno.plansza.dopasuj)

    # ---- narzędzia

    def komora_bateryjna(self):
        from .okno_komory import otworz
        otworz()

    def narzedzia(self):
        """Wszystko, co dawniej było ikonami na pasku: (nazwa, podpowiedź, akcja)."""
        return [
            (T("Gotowe radiostacje…"), podp("gotowe_radiostacje"), self.gotowe_radiostacje),
            (T("Obudowa do Joker SDR…"), podp("joker"), self.joker),
            (T("Gotowe obudowy z akumulatorem…"), podp("gotowe_akumulatory"), self.gotowe_akumulatory),
            (T("Generator gałek…"), podp("generator_galek"), self.galki),
            (T("Rysunek złożeniowy…"), podp("rysunek_zlozeniowy"), self.rysunek_zlozeniowy),
            (T("Komora bateryjna…"), T("1–3 ogniwa 18650, 26650 lub AA, korek i styki."), self.komora_bateryjna),
            (T("Uszczelka z wymiarów albo szkicu…"), T("Uszczelka TPU na dowolny wymiar: prostokątna, okrągła albo wzdłuż zaznaczonego szkicu."), self.uszczelka),
            (T("Uszczelka złącza na wymiar…"), T("Pierścień albo ramka z TPU do złącza panelowego: okrągła, prostokątna lub owalna."), self.pierscienie),
            (T("Zapisz części z TPU…"), T("Zapisuje same uszczelki tej obudowy, każdą w osobnym pliku 3MF, bez liczenia reszty brył."), self.zapisz_tpu), None,
            (T("Próbniki i próbki faktur…"), T("Małe wydruki do sprawdzenia luzów, otworów, zatrzasków, uszczelek i faktur, zanim wydrukujesz całą obudowę."), self.probniki),
            (T("Poprawki z wydruku…"), T("Coś wyszło za ciasno albo za luźno? Podaj zmierzony wymiar albo ocenę, a program poprawi właściwy luz i zapisze go w profilu drukarki."), self.poprawki),
            (T("Wydrukowane części"), T("Otwiera listę wydrukowanych części. Po zmianie projektu widać na niej, które trzeba wydrukować ponownie."), self.wydruki),
            (T("Faktury powierzchni"), T("Otwiera zakładkę z wzorami powierzchni."), lambda: self.panel.pokaz_strone("faktura")), None,
            (T("Kopia do Wzorów Powierzchni"), T("Przekazuje do Wzorów Powierzchni kopię części zaznaczonej w drzewie modelu."), przekaz),
            (T("Niezależna kopia brył"), T("Dodaje do dokumentu kopię części bez związku z projektem, do dalszej obróbki w FreeCAD."), lambda: self.panel.kopia_bryl()), None,
            (T("Eksport…"), T("Zapisuje części do STEP, STL, 3MF i DXF."), self.eksportuj),
        ]

    def instrukcja(self):
        otworz_instrukcje()

    def eksportuj(self):
        if self.sesja.niezastosowane and not self.zastosuj():
            return
        if self.sesja.zespol is None and not self.zastosuj():
            return
        okna.OknoEksportu(self.sesja, self.styl, self.panel).exec()

    def dokumentacja(self):
        """Dokument we wspólnym układzie dodatków: z brył, które są w dokumencie, więc najpierw przeliczamy niezastosowane zmiany."""
        if (self.sesja.niezastosowane or self.sesja.zespol is None) and not self.zastosuj():
            return
        from enclosure_studio import dokumentacja_wspolna
        from .dokumentacja_obudowy import dokument
        # Rysunek na arkuszu z 7.0 zostaje osobnym dokumentem do warsztatu; stąd też da się go otworzyć, żeby nie szukać dwóch miejsc.
        arkusz = (T("Rysunek złożeniowy na arkuszu (PDF)…"), podp("rysunek_zlozeniowy"), self.rysunek_zlozeniowy)
        dokumentacja_wspolna.pokaz(dokument(self.sesja), self.panel, (arkusz,))

    def probniki(self):
        zespol = self.sesja.zespol if not self.sesja.niezastosowane else None
        okna.OknoProbnikow(self.sesja.projekt, zespol, self.styl, self.panel).exec()

    def poprawki(self):
        OknoPoprawek(self.sesja, self.styl, Gui.getMainWindow()).exec()

    def wydruki(self):
        self.panel.pokaz_wydruki()

    def zapisz_tpu(self):
        self.panel.zapisz_tpu()

    def uszczelka(self):
        OknoUszczelki(self.styl, Gui.getMainWindow()).exec()

    def galki(self):
        """Gałka z generatora trafia na planszę: luzem obok obudowy albo od razu na wybraną oś."""
        s = self.sesja
        osie = {k.wlasciciel: (s.element(k.wlasciciel)["nazwa"], galki.osadzenie(s.calosc, k.wlasciciel)) for k in galki.osie(s.calosc)} if s.calosc else {}
        okno = OknoGalki(self.styl, Gui.getMainWindow(), miejsca=osie, na=next((i for i in s.zaznaczenie if i in osie), None))
        if okno.exec():
            self.postaw_galke(okno.sr, okno.wys, okno.ust, okno.os_wybrana, okno.element)

    def postaw_galke(self, sr, wys, ust, os_, element=None):
        ident = self.sesja.dodaj_galke(sr, wys, ust, os_)
        co = self.sesja.zaloz_galke(ident, element) if element else T("Gałka stoi na planszy. Przeciągnij ją na enkoder albo potencjometr, a sama trafi na oś.")
        self.wybierz_widok(PLANSZA)
        self.okno.plansza.dopasuj()
        self.panel.komunikat("gotowe", co)

    def pierscienie(self):
        OknoPierscieni(self.styl, Gui.getMainWindow()).exec()

    def _po_zmianie_wygladu(self):
        if not self._otwarte:
            return
        self.styl.odswiez()
        self.okno.setStyleSheet(self.styl.arkusz())
        self.panel.setStyleSheet(self.styl.arkusz())
        self.sesja.zmieniono.emit()
        self.sesja.zaznaczono.emit()

    # ---- plansza i biblioteka

    def dodaj_element(self, typ, x=None, y=None):
        """Dodaje podzespół; brakujące wymiary trzeba podać, zanim trafi na planszę."""
        definicja, wymiary = self.sesja.biblioteka.podzespoly[typ], None
        if bib.brakujace(definicja):
            pytanie = OknoWymiarow(definicja, self.panel)
            pytanie.setStyleSheet(self.styl.arkusz())
            if not pytanie.exec():
                return
            wymiary = pytanie.zmienione()
        if x is not None:
            x, y = round(x, 1), round(y, 1)
        self.sesja.dodaj(typ, x, y, wymiary)
        self.okno.biblioteka.uzyto(typ)

    def _wskazano_zlacze(self, *_):
        """W trybie prostym złącze podświetla sama lista płytek; w zaawansowanym otwieramy jego zakładkę."""
        if self.panel.tryb == "zaawansowany" and self.panel.biezaca not in ("element", "faktura"):
            self.panel.pokaz_strone("element")

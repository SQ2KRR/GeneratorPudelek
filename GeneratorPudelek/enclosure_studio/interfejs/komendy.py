"""Polecenia FreeCAD w górnym menu „Generator Pudełek”. Paska nie ma: wszystkie funkcje są w głównym oknie."""

import FreeCAD as App
import FreeCADGui as Gui

from .. import NAZWA, sciezka
from ..dokument import srodowisko, szablony
from ..rdzen.projekt import BladProjektu
from enclosure_studio.jezyk import T


def _studio():
    try:
        from . import studio
    except ImportError as blad:
        if "numpy" not in str(blad):
            raise
        from .qt import QtWidgets
        QtWidgets.QMessageBox.critical(Gui.getMainWindow(), NAZWA, T("Dodatek potrzebuje biblioteki numpy. W Linux Mint i Ubuntu zainstaluj pakiet python3-numpy."))
        raise
    return studio


class Polecenie:
    """Polecenie z opisem i ikoną; `akcja` dostaje się leniwie, żeby start FreeCAD był szybki."""

    def __init__(self, tekst, opis, ikona, akcja, wymaga_dokumentu=False):
        self.tekst, self.opis, self.ikona, self.akcja, self.wymaga = tekst, opis, ikona, akcja, wymaga_dokumentu

    def GetResources(self):
        return {"MenuText": self.tekst, "ToolTip": self.opis, "Pixmap": sciezka("zasoby", "ikony", self.ikona + ".svg")}

    def Activated(self):
        """Plik FCStd z nowszej wersji dodatku też bywa odrzucany; wyjątek trafiłby tylko do okna raportu FreeCAD."""
        try:
            self.akcja()
        except BladProjektu as blad:
            from .qt import QtWidgets
            QtWidgets.QMessageBox.warning(Gui.getMainWindow(), T("Nie otwarto projektu"), T("Projekt w tym dokumencie: {0}.").format(blad))

    def IsActive(self):
        return not self.wymaga or App.ActiveDocument is not None


def _polecenia_szablonow():
    """Osobne polecenie dla każdego szablonu znalezionego przy starcie; bez szablonów menu jest po prostu krótsze."""
    return {f"ES_Szablon_{s.klucz}": Polecenie(s.nazwa, s.opis or T("Otwiera gotowy projekt"), "szablon", lambda k=s.klucz: _studio().otworz_szablon(k))
            for s in szablony.lista()}


def _w_studiu(metoda):
    def akcja():
        s = _studio()
        getattr(s.biezace() or s.otworz(), metoda)()
    return akcja


def _powierzchnie():
    from .powierzchnie import przekaz
    przekaz()


def _faktura():
    s = _studio()
    (s.biezace() or s.otworz()).panel.pokaz_strone("faktura")


def _komora():
    from .okno_komory import otworz
    otworz()


POLECENIA = {
    "ES_Komora": Polecenie(T("Komora bateryjna…"), T("Komora na 1–3 ogniwa, korek gwintowany lub bagnetowy"), "obudowa", _komora),
    "ES_Studio": Polecenie(T("Otwórz edytor"), T("Wraca do planszy z obudową"), "obudowa", lambda: _studio().otworz()),
    "ES_Nowa": Polecenie(T("Nowa obudowa"), T("Zaczyna pusty projekt; obudowa w otwartym dokumencie zostaje bez zmian"), "obudowa", _w_studiu("nowy_projekt")),
    "ES_Kreator": Polecenie(T("Obudowa krok po kroku"), T("Kilka pytań o płytki, złącza i miejsce pracy, a potem automatyczny układ"), "obudowa", _w_studiu("krok_po_kroku")),
    "ES_Radiostacje": Polecenie(T("Gotowe radiostacje…"), T("Lista z obrazkami: od przenośnej po największą, z głośnikiem, wentylatorami i wyposażeniem"), "radiostacja", _w_studiu("gotowe_radiostacje")),
    "ES_Joker": Polecenie(T("Obudowa do Joker SDR…"), T("Wzmocniona obudowa polskiego transceivera z ekranem od 1,9 do 7 cali: głośnik z przodu albo na górze, żebra albo molet, z akumulatorem albo bez"), "joker", _w_studiu("joker")),
    "ES_Akumulatory": Polecenie(T("Gotowe obudowy z akumulatorem…"), T("Sterownik, zasilacz i obudowa terenowa z akumulatorem DeWalt albo Parkside na plecach"), "akumulator", _w_studiu("gotowe_akumulatory")),
    "ES_Galki": Polecenie(T("Generator gałek…"), T("Gałki i pokrętła na dowolną oś, także z oponą TPU i wybranym bieżnikiem"), "galka", _w_studiu("galki")),
    "ES_Podzespol": Polecenie(T("Nowy podzespół ze zdjęcia"), T("Zdjęcie płytki i kilka wymiarów zamiast pisania pliku"), "wczytaj", _w_studiu("nowy_podzespol")),
    "ES_Faktura": Polecenie(T("Faktury powierzchni"), T("Wzory z gładkimi obramowaniami, z podglądem na planszy"), "faktura", _faktura),
    "ES_Surface": Polecenie(T("Kopia do Wzorów Powierzchni"), T("Przekazuje kopię zaznaczonej części do fakturowania"), "kopia", _powierzchnie, True),
    "ES_Uszczelka": Polecenie(T("Uszczelka z wymiarów albo szkicu"), T("Uszczelka TPU z wymiarów albo z zaznaczonego szkicu"), "uszczelka", _w_studiu("uszczelka")),
    "ES_Pierscien": Polecenie(T("Uszczelka złącza na wymiar"), T("Pierścień albo ramka z TPU: okrągła, prostokątna lub owalna"), "pierscien", _w_studiu("pierscienie")),
    "ES_Probniki": Polecenie(T("Próbniki i próbki faktur"), T("Małe wydruki do sprawdzenia luzów, otworów, zatrzasków, uszczelek i faktur"), "probnik", _w_studiu("probniki")),
    "ES_Eksport": Polecenie(T("Eksport"), T("Zapisuje części do STEP, STL, 3MF i DXF"), "eksport", _w_studiu("eksportuj")),
    "ES_Rysunek": Polecenie(T("Rysunek złożeniowy…"), T("Widok rozłożony z numerami, lista części, rzuty z wymiarami i kolejność montażu w PDF"), "rysunek", _w_studiu("rysunek_zlozeniowy")),
    "ES_OtworzJSON": Polecenie(T("Otwórz projekt JSON"), T("Wczytuje przenośny projekt obudowy"), "wczytaj", _w_studiu("otworz_json")),
    "ES_ZapiszJSON": Polecenie(T("Zapisz projekt JSON"), T("Zapisuje przenośny projekt obudowy"), "zapisz", _w_studiu("zapisz_json")),
    "ES_Instrukcja": Polecenie(T("Instrukcja (PDF)"), T("Otwiera instrukcję: pierwsza obudowa krok po kroku i opis każdej zakładki"), "instrukcja", lambda: _studio().otworz_instrukcje()),
}
_MENU = ["ES_Studio", "ES_Nowa", "ES_Kreator", "ES_Radiostacje", "ES_Joker", "ES_Akumulatory", "ES_Galki", "Separator", "ES_Podzespol", "ES_Komora", "ES_Uszczelka", "ES_Pierscien", "ES_Probniki", "ES_Faktura", "ES_Surface", "Separator", "ES_OtworzJSON", "ES_ZapiszJSON", "ES_Rysunek", "ES_Eksport", "Separator", "ES_Instrukcja"]
PRZED_SZABLONAMI = _MENU.index("Separator") + 1


def wejdz():
    """Wejście do środowiska od razu pokazuje edytor, z tą samą ochroną przed plikiem z nowszej wersji co w menu."""
    POLECENIA["ES_Studio"].Activated()


def wyjdz():
    _studio().opuszczono_srodowisko()


def menu():
    z_szablonow, polecenia = list(_polecenia_szablonow()), _MENU if srodowisko.instrukcja() else _MENU[:_MENU.index("ES_Instrukcja") - 1]
    return polecenia[:PRZED_SZABLONAMI] + z_szablonow + (["Separator"] if z_szablonow else []) + polecenia[PRZED_SZABLONAMI:]


def zarejestruj():
    for nazwa, polecenie in {**POLECENIA, **_polecenia_szablonow()}.items():
        Gui.addCommand(nazwa, polecenie)

"""Obiekty dokumentu FreeCAD: projekt, części do druku i podgląd podzespołów.

Źródłem prawdy jest projekt zapisany jako tekst w jednym obiekcie; każda
część odczytuje z niego swoją bryłę. Zmiana ścianki we właściwościach
przelicza więc całą obudowę tak samo jak zmiana w edytorze.
"""

import hashlib
import json

import FreeCAD as App
import Mesh
import Part

from .. import WERSJA, sciezka
from ..rdzen import projekt as pr
from ..rdzen import przewody
from ..rdzen.palety import ZWYKLA, barwa
from ..bryly import elementy, zespol
from enclosure_studio.jezyk import T

GRUPA = "EnclosureStudio"
# Właściwości widoczne w panelu danych: nazwa → parametr projektu.
WLASCIWOSCI = {
    "Scianka": "sciana", "Dno": "dno", "Pokrywa": "pokrywa", "PromienNarozy": "promien", "KrawedzPodstawy": "krawedz_dna_wym",
    "KrawedzPokrywy": "krawedz_pokrywy_wym",
    "LuzPlytki": "luz_plytki", "LuzPodPokrywa": "luz_pokrywy", "RozstawSrub": "rozstaw_srub",
    "UszczelkaSzerokosc": "uszczelka_szer", "UszczelkaWysokosc": "uszczelka_wys",
}
_pamiec = {}


def _odcisk(tekst):
    return hashlib.sha1(tekst.encode("utf-8"), usedforsecurity=False).hexdigest()


def zespol_dla(tekst):
    """Części obudowy z krótką pamięcią: przeliczenie dokumentu pyta o ten sam projekt wiele razy."""
    klucz = _odcisk(tekst)
    if klucz not in _pamiec:
        zapamietaj(tekst, zespol.zbuduj(pr.z_json(tekst)))
    return _pamiec[klucz]


def zapamietaj(tekst, gotowy):
    while len(_pamiec) > 2:
        _pamiec.pop(next(iter(_pamiec)))
    _pamiec[_odcisk(tekst)] = gotowy


class _Bezstanowy:
    """Obiekty nie trzymają stanu w Pythonie; wszystko jest we właściwościach dokumentu."""

    def dumps(self):
        return None

    def loads(self, _stan):
        return None


# ------------------------------------------------------------------ projekt

class ProjektObudowy(_Bezstanowy):
    def __init__(self, obj):
        obj.Proxy = self
        obj.addProperty("App::PropertyString", "Projekt", GRUPA, T("Pełny opis obudowy (JSON); edytuj go w Generatorze Pudełek"))
        obj.addProperty("App::PropertyString", "WersjaDodatku", GRUPA, T("Wersja dodatku, która zapisała projekt"))
        obj.setEditorMode("Projekt", 2)
        obj.setEditorMode("WersjaDodatku", 1)
        uzupelnij_wlasciwosci(obj)

    def onChanged(self, obj, nazwa):
        if nazwa not in WLASCIWOSCI or "Restore" in obj.State or not getattr(obj, "Projekt", ""):
            return
        projekt = pr.z_json(obj.Projekt)
        wartosc, przycieto = pr.ogranicz_parametr(WLASCIWOSCI[nazwa], getattr(obj, nazwa).Value)
        if abs(projekt["parametry"][WLASCIWOSCI[nazwa]] - wartosc) < 1e-9:
            return
        projekt["parametry"][WLASCIWOSCI[nazwa]] = wartosc
        obj.Projekt = pr.do_json(projekt)
        if przycieto:
            App.Console.PrintWarning(T("Generator Pudełek: {0} ograniczono do {1:g} mm\n").format(pr.OPISY[WLASCIWOSCI[nazwa]][0], wartosc))
            setattr(obj, nazwa, wartosc)

    def execute(self, obj):
        pass


def uzupelnij_wlasciwosci(obj):
    """Dodaje właściwości nieznane starszej wersji dodatku i usuwa te, które straciły znaczenie."""
    for nazwa, parametr in WLASCIWOSCI.items():
        if nazwa not in obj.PropertiesList:
            obj.addProperty("App::PropertyLength", nazwa, T("Obudowa"), pr.OPISY[parametr][0])
    if "FazaKrawedzi" in obj.PropertiesList:
        obj.removeProperty("FazaKrawedzi")


def wpisz_projekt(obj, projekt):
    """Zapisuje projekt i odświeża właściwości; najpierw tekst, żeby onChanged nie widziało różnic."""
    uzupelnij_wlasciwosci(obj)
    obj.Projekt = pr.do_json(projekt)
    obj.WersjaDodatku = WERSJA
    obj.Label = T("Obudowa: {0}").format(projekt['nazwa'])
    for nazwa, parametr in WLASCIWOSCI.items():
        if abs(getattr(obj, nazwa).Value - projekt["parametry"][parametr]) > 1e-9:
            setattr(obj, nazwa, projekt["parametry"][parametr])


# ------------------------------------------------------------------ części i podgląd

class CzescObudowy(_Bezstanowy):
    def __init__(self, obj, dane, klucz):
        obj.Proxy = self
        obj.addProperty("App::PropertyLink", "Zrodlo", GRUPA, T("Projekt obudowy"))
        obj.addProperty("App::PropertyString", "Klucz", GRUPA, T("Rola części w obudowie"))
        obj.Zrodlo, obj.Klucz = dane, klucz
        for nazwa in ("Zrodlo", "Klucz"):
            obj.setEditorMode(nazwa, 1)

    def execute(self, obj):
        gotowy = zespol_dla(obj.Zrodlo.Projekt)
        if obj.Klucz not in gotowy.czesci:
            raise ValueError(T("projekt nie zawiera już części „{0}”; zastosuj zmiany w Generatorze Pudełek").format(obj.Label))
        obj.Shape = gotowy.czesci[obj.Klucz]


class FakturaCzesci(_Bezstanowy):
    """Siatka części z fakturą, liczona z tego samego projektu co gładka bryła."""

    def __init__(self, obj, dane, klucz):
        obj.Proxy = self
        obj.addProperty("App::PropertyLink", "Zrodlo", GRUPA, T("Projekt obudowy"))
        obj.addProperty("App::PropertyString", "Klucz", GRUPA, T("Rola części w obudowie"))
        obj.Zrodlo, obj.Klucz = dane, klucz
        for nazwa in ("Zrodlo", "Klucz"):
            obj.setEditorMode(nazwa, 1)

    def execute(self, obj):
        siatka = zespol_dla(obj.Zrodlo.Projekt).faktury.get(obj.Klucz)
        obj.Mesh = siatka.do_mesh() if siatka else Mesh.Mesh()


class PodgladElementu(_Bezstanowy):
    """Uproszczony model podzespołu; służy do oglądania, nie do druku."""

    def __init__(self, obj, dane, ident):
        obj.Proxy = self
        obj.addProperty("App::PropertyLink", "Zrodlo", GRUPA, T("Projekt obudowy"))
        obj.addProperty("App::PropertyString", "Klucz", GRUPA, T("Identyfikator elementu w projekcie"))
        obj.Zrodlo, obj.Klucz = dane, ident
        for nazwa in ("Zrodlo", "Klucz"):
            obj.setEditorMode(nazwa, 1)

    def execute(self, obj):
        plan = zespol_dla(obj.Zrodlo.Projekt).plan
        if obj.Klucz.startswith("p"):
            obj.Shape = _bryla_przewodu(plan, obj.Klucz)
            return
        bryly, _ = elementy.model(plan.umieszczone[obj.Klucz])
        obj.Shape = Part.makeCompound(bryly)


def _bryla_przewodu(plan, ident):
    p = next(q for q in plan.projekt["przewody"] if q["id"] == ident)
    punkty = przewody.trasa(p, plan.umieszczone)
    return elementy.przewod(p, punkty) if punkty else Part.Shape()


# ------------------------------------------------------------------ wygląd w drzewie i w 3D

class WidokStudia(_Bezstanowy):
    """Wspólny widok: ikona i otwieranie edytora podwójnym kliknięciem."""

    IKONA = "obudowa.svg"

    def __init__(self, vobj):
        vobj.Proxy = self

    def attach(self, vobj):
        self.obiekt = vobj.Object

    def getIcon(self):
        return sciezka("zasoby", "ikony", self.IKONA)

    def doubleClicked(self, vobj):
        from ..interfejs import studio
        studio.otworz(vobj.Object.Document)
        return True

    def onDelete(self, _vobj, _pod):
        return True


class WidokCzesci(WidokStudia):
    IKONA = "czesc.svg"

    def getDisplayModes(self, _vobj):
        return []

    def getDefaultDisplayMode(self):
        return "Flat Lines"

    def setDisplayMode(self, tryb):
        return tryb


class WidokFaktury(WidokStudia):
    IKONA = "faktura.svg"


def wybrana_paleta(dane):
    return json.loads(dane.Projekt)["parametry"].get("barwy", ZWYKLA) if dane.Projekt else ZWYKLA


def przemaluj(czesci, paleta):
    """Nowy zestaw barw na istniejących częściach. Bez jego zmiany nikt ich nie rusza, bo kolor mógł ustawić użytkownik."""
    for o in czesci if App.GuiUp else ():
        o.ViewObject.ShapeColor = barwa(o.Klucz, paleta, "korpus")


def ubierz_czesc(obj):
    if not App.GuiUp:
        return
    v = obj.ViewObject
    WidokCzesci(v)
    v.ShapeColor = barwa(obj.Klucz, wybrana_paleta(obj.Zrodlo), "korpus")
    v.LineColor = (0.08, 0.09, 0.10)
    v.LineWidth = 1.0
    # Tysiące krawędzi moletki zlałyby się w czarną plamę.
    v.DisplayMode = "Shaded" if obj.Klucz.startswith(("palak", "chwyt_palaka", "raczka")) else "Flat Lines"
    if obj.Klucz.startswith("szybka"):
        v.Transparency = 60


def ubierz_fakture(obj):
    if not App.GuiUp:
        return
    v = obj.ViewObject
    WidokFaktury(v)
    v.ShapeColor = barwa(obj.Klucz, wybrana_paleta(obj.Zrodlo))
    v.DisplayMode = "Shaded"


def pokoloruj_element(obj):
    """Nadaje ścianom modelu barwy z biblioteki; kolejność ścian odpowiada kolejności brył."""
    if not App.GuiUp:
        return
    v = obj.ViewObject
    if obj.Klucz.startswith("p"):
        v.ShapeColor = (0.76, 0.25, 0.22)
        return
    bryly, barwy = elementy.model(zespol_dla(obj.Zrodlo.Projekt).plan.umieszczone[obj.Klucz])
    # Czwarta składowa znaczy co innego w różnych wersjach FreeCAD, więc bierzemy ją z bieżącej barwy.
    krycie = v.ShapeColor[3]
    kolory = kolory_scian(bryly, barwy, krycie)
    # Pusta lista kolorów zamyka FreeCAD z Flatpaka bez ostrzeżenia, a element bez własnej bryły (np. tabliczka na logo) właśnie taką by dał.
    if not kolory or len(kolory) != len(obj.Shape.Faces):
        return
    v.DisplayMode = "Flat Lines"
    v.LineWidth = 1.0
    v.DiffuseColor = kolory


def kolory_scian(bryly, barwy, krycie):
    """Po jednym kolorze na każdą ścianę, także gdy jedna pozycja modelu składa się z kilku brył."""
    return [(*_rgb(b), krycie) for s, b in zip(bryly, barwy) for _ in s.Faces]


def _rgb(szesnastkowo):
    return tuple(int(szesnastkowo[i:i + 2], 16) / 255 for i in (1, 3, 5))

"""Wprowadzanie projektu do dokumentu: jedna transakcja albo żadna zmiana."""

import FreeCAD as App

from ..bryly import zespol as zs
from ..rdzen import projekt as pr
from . import obiekty
from enclosure_studio.jezyk import T

NAZWA_GRUPY, NAZWA_PODGLADU = T("Obudowa"), "Podzespoly"


def znajdz_projekt(doc):
    """Obiekt projektu w dokumencie albo None."""
    if doc is None:
        return None
    return next((o for o in doc.Objects if isinstance(getattr(o, "Proxy", None), obiekty.ProjektObudowy)), None)


def wczytaj(doc):
    obj = znajdz_projekt(doc)
    return pr.z_json(obj.Projekt) if obj else None


def czesci(dane):
    return [o for o in dane.Document.Objects if isinstance(getattr(o, "Proxy", None), obiekty.CzescObudowy) and o.Zrodlo == dane]


def faktury(dane):
    return [o for o in dane.Document.Objects if isinstance(getattr(o, "Proxy", None), obiekty.FakturaCzesci) and o.Zrodlo == dane]


def podglady(dane):
    return [o for o in dane.Document.Objects if isinstance(getattr(o, "Proxy", None), obiekty.PodgladElementu) and o.Zrodlo == dane]


def zastosuj(doc, projekt, gotowy=None):
    """Liczy bryły przed otwarciem transakcji, więc błąd geometrii nie rusza dokumentu."""
    tekst = pr.do_json(projekt)
    gotowy = gotowy or zs.zbuduj(projekt)
    obiekty.zapamietaj(tekst, gotowy)
    doc.openTransaction(T("Generator Pudełek: przelicz obudowę"))
    try:
        dane = znajdz_projekt(doc) or _nowy_projekt(doc)
        paleta = obiekty.wybrana_paleta(dane)
        obiekty.wpisz_projekt(dane, projekt)
        nowe = _uzgodnij_czesci(dane, gotowy) + _uzgodnij_podglady(dane, projekt)
        _uzgodnij_faktury(dane, gotowy)
        for o in czesci(dane) + faktury(dane) + podglady(dane):
            o.touch()
        doc.recompute()
        _sprawdz_przeliczenie(dane)
        for o in nowe:
            _ubierz(o)
        _nazwij(dane, projekt)
        for o in podglady(dane):
            obiekty.pokoloruj_element(o)
        if obiekty.wybrana_paleta(dane) != paleta:
            obiekty.przemaluj(czesci(dane) + faktury(dane), projekt["parametry"]["barwy"])
    except Exception:
        doc.abortTransaction()
        doc.recompute()
        raise
    doc.commitTransaction()
    return dane, gotowy


def zapisz_wydruki(doc, projekt, gotowy):
    """Oznaczenie wydrukowanych części nie zmienia kształtu, więc bryły zostają, a dokument zapamiętuje sam wpis."""
    dane = znajdz_projekt(doc)
    if dane is None:
        return
    obiekty.zapamietaj(pr.do_json(projekt), gotowy)
    doc.openTransaction(T("Generator Pudełek: wydrukowane części"))
    obiekty.wpisz_projekt(dane, projekt)
    doc.recompute()
    doc.commitTransaction()


def _nowy_projekt(doc):
    grupa = doc.addObject("App::DocumentObjectGroup", NAZWA_GRUPY)
    dane = doc.addObject("App::FeaturePython", "ProjektObudowy")
    obiekty.ProjektObudowy(dane)
    if App.GuiUp:
        obiekty.WidokStudia(dane.ViewObject)
    grupa.addObject(dane)
    return dane


def _grupa(dane):
    return next((g for g in dane.InList if g.TypeId == "App::DocumentObjectGroup"), None)


def _uzgodnij_czesci(dane, gotowy):
    """Dodaje brakujące i usuwa zbędne części — wyłącznie własne, nigdy obiekty użytkownika."""
    doc, istniejace = dane.Document, {o.Klucz: o for o in czesci(dane)}
    for klucz, o in istniejace.items():
        if klucz not in gotowy.czesci:
            doc.removeObject(o.Name)
    nowe = []
    for klucz in gotowy.czesci:
        o = istniejace.get(klucz)
        if o is None:
            o = doc.addObject("Part::FeaturePython", "Czesc_" + klucz)
            obiekty.CzescObudowy(o, dane, klucz)
            grupa = _grupa(dane)
            if grupa:
                grupa.addObject(o)
            nowe.append(o)
    return nowe


def _uzgodnij_faktury(dane, gotowy):
    """Część z fakturą jest osobną siatką obok gładkiej bryły; w widoku 3D zawsze widać tylko jedną z nich."""
    doc, istniejace = dane.Document, {o.Klucz: o for o in faktury(dane)}
    for klucz, o in istniejace.items():
        if klucz not in gotowy.faktury:
            doc.removeObject(o.Name)
    for klucz in gotowy.faktury:
        o = istniejace.get(klucz)
        if o is None:
            o = doc.addObject("Mesh::FeaturePython", "Faktura_" + klucz)
            obiekty.FakturaCzesci(o, dane, klucz)
            obiekty.ubierz_fakture(o)
            grupa = _grupa(dane)
            if grupa:
                grupa.addObject(o)
    for o in czesci(dane):
        z_faktura = o.Klucz in gotowy.faktury
        if z_faktura or o.Klucz in istniejace:
            o.Visibility = not z_faktura


def _nazwy_podgladow(projekt):
    return {**{e["id"]: e["nazwa"] for e in projekt["elementy"]}, **{p["id"]: T("Przewód: {0}").format(p["nazwa"]) for p in projekt["przewody"]}}


def _nazwij(dane, projekt):
    """Na samym końcu: ubieranie obiektu w FreeCAD 1.1 zapamiętuje jego etykietę drugi raz i następna taka sama część dostałaby dopisek „001”."""
    podpisy, ile = _nazwy_podgladow(projekt), {}
    for o in czesci(dane) + faktury(dane) + podglady(dane):
        nazwa = podpisy.get(o.Klucz) or zs.nazwa_czesci(o.Klucz, projekt) + (T(" z fakturą") if isinstance(o.Proxy, obiekty.FakturaCzesci) else "")
        ile[nazwa] = ile.get(nazwa, 0) + 1
        if nazwa[-1:].isdigit() and ile[nazwa] > 1:
            nazwa += f" {ile[nazwa]}"      # FreeCAD sam podniósłby ostatnią liczbę i z drugiego gniazda „Jack 3,5” zrobił „Jack 3,001”
        if o.Label != nazwa and not (o.Label.startswith(nazwa) and o.Label[len(nazwa):].isdigit()):      # trzy takie same potencjometry FreeCAD numeruje sam
            o.Label = nazwa


def _uzgodnij_podglady(dane, projekt):
    doc, istniejace = dane.Document, {o.Klucz: o for o in podglady(dane)}
    potrzebne = _nazwy_podgladow(projekt)
    for klucz, o in istniejace.items():
        if klucz not in potrzebne:
            doc.removeObject(o.Name)
    grupa, nowe = _grupa_podgladu(dane), []
    for klucz in potrzebne:
        o = istniejace.get(klucz)
        if o is None:
            o = doc.addObject("Part::FeaturePython", "Podglad_" + klucz)
            obiekty.PodgladElementu(o, dane, klucz)
            grupa.addObject(o)
            nowe.append(o)
    return nowe


def _grupa_podgladu(dane):
    istniejaca = next((g for o in podglady(dane) for g in o.InList if g.TypeId == "App::DocumentObjectGroup"), None)
    if istniejaca:
        return istniejaca
    grupa = dane.Document.addObject("App::DocumentObjectGroup", NAZWA_PODGLADU)
    grupa.Label = T("Podzespoły (podgląd)")
    nadrzedna = _grupa(dane)
    if nadrzedna:
        nadrzedna.addObject(grupa)
    return grupa


def _sprawdz_przeliczenie(dane):
    for o in czesci(dane):
        if "Invalid" in o.State or o.Shape.isNull() or not o.Shape.isValid():
            raise RuntimeError(T("nie udało się przeliczyć części: {0}").format(zs.nazwa_czesci(o.Klucz)))
    for o in faktury(dane):
        if "Invalid" in o.State or not o.Mesh.CountFacets:
            raise RuntimeError(T("nie udało się przeliczyć faktury: {0}").format(zs.nazwa_czesci(o.Klucz)))


def _ubierz(o):
    if not App.GuiUp:
        return
    if isinstance(o.Proxy, obiekty.CzescObudowy):
        obiekty.ubierz_czesc(o)
    else:
        obiekty.WidokCzesci(o.ViewObject)


def niezalezna_kopia(dane):
    """Zwykłe bryły bez związku z projektem — do dalszej ręcznej obróbki."""
    doc = dane.Document
    doc.openTransaction(T("Generator Pudełek: niezależna kopia"))
    grupa = doc.addObject("App::DocumentObjectGroup", "KopiaObudowy")
    grupa.Label = T("Kopia niezależna")
    for o in czesci(dane):
        k = doc.addObject("Part::Feature", "Kopia_" + o.Klucz)
        k.Shape, k.Label = o.Shape.copy(), o.Label + " (kopia)"
        grupa.addObject(k)
    doc.commitTransaction()
    doc.recompute()
    return grupa

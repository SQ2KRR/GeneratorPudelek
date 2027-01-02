"""Zamiana opisu kształtów na bryły BREP."""

import math

import FreeCAD as App
import Part

from ..rdzen.ksztalty import GALKI, DODAJ, OTWOR, PODCIECIE, odsun_wielokat
from . import napisy
from enclosure_studio.jezyk import T

W = App.Vector


class BladBryly(RuntimeError):
    pass


# Jądro geometrii zgłasza kilka klas wyjątków zależnie od wersji FreeCAD; wszystkie dziedziczą po tej.
BLAD_JADRA = RuntimeError


def polozenie(uklad):
    m = App.Matrix()
    (m.A11, m.A12, m.A13), (m.A21, m.A22, m.A23), (m.A31, m.A32, m.A33) = uklad.obrot
    m.A14, m.A24, m.A34 = uklad.przesuniecie
    return App.Placement(m)


def drut_prostokata(x0, y0, x1, y1, r, z=0.0):
    """Zamknięty prostokąt z zaokrąglonymi narożami; zawsze 8 krawędzi albo 4 przy promieniu zero."""
    r = min(r, (x1 - x0) / 2 - 1e-4, (y1 - y0) / 2 - 1e-4)
    if r < 0.01:
        p = [W(x0, y0, z), W(x1, y0, z), W(x1, y1, z), W(x0, y1, z)]
        return Part.makePolygon(p + p[:1])
    k = r * (1 - math.sqrt(0.5))
    e = [Part.makeLine(W(x0 + r, y0, z), W(x1 - r, y0, z)), _luk(W(x1 - r, y0, z), W(x1 - k, y0 + k, z), W(x1, y0 + r, z)),
         Part.makeLine(W(x1, y0 + r, z), W(x1, y1 - r, z)), _luk(W(x1, y1 - r, z), W(x1 - k, y1 - k, z), W(x1 - r, y1, z)),
         Part.makeLine(W(x1 - r, y1, z), W(x0 + r, y1, z)), _luk(W(x0 + r, y1, z), W(x0 + k, y1 - k, z), W(x0, y1 - r, z)),
         Part.makeLine(W(x0, y1 - r, z), W(x0, y0 + r, z)), _luk(W(x0, y0 + r, z), W(x0 + k, y0 + k, z), W(x0 + r, y0, z))]
    return Part.Wire(e)


def _luk(a, b, c):
    return Part.Arc(a, b, c).toShape()


def slup_prostokata(x0, y0, x1, y1, r, z0, z1):
    return Part.Face(drut_prostokata(x0, y0, x1, y1, r, z0)).extrude(W(0, 0, z1 - z0))


def otoczka_okregow(xa, ya, ra, xb, yb, rb, z0, z1, cofniecie=0.0):
    """Bryła o rzucie będącym otoczką dwóch okręgów (ucho śruby styczne do obrysu)."""
    d = math.hypot(xb - xa, yb - ya)
    if d <= abs(ra - rb) + 1e-6:
        x, y, r = (xa, ya, ra) if ra > rb else (xb, yb, rb)
        return Part.makeCylinder(r, z1 - z0, W(x, y, z0))
    pelna = Part.Face(_drut_otoczki(xa, ya, ra, xb, yb, rb, d, z1)).extrude(W(0, 0, z0 - z1))
    return pelna.cut(_klin_ucha(xa, ya, ra, (xb - xa) / d, (yb - ya) / d, max(ra, rb) + 5.0, z0, z1, cofniecie)) if cofniecie else pelna


def _klin_ucha(x, y, r, ux, uy, bok, z0, z1, cofniecie):
    """Materiał pod skosem ucha.

    Skos jest jedną płaszczyzną, a nie powierzchnią rozpiętą między dwoma
    zarysami: tamta miała zdegenerowane łuki, na których siatka STL przecinała
    się sama ze sobą.
    """
    k, e = (z1 - z0) / cofniecie, 2.0

    def p(s, z):
        return W(x + ux * (s - r) + uy * bok, y + uy * (s - r) - ux * bok, z)
    profil = [p(-e, z1 + e * k), p(cofniecie + e, z0 - e * k), p(-e, z0 - e * k)]
    return Part.Face(Part.makePolygon(profil + profil[:1])).extrude(W(-2 * bok * uy, 2 * bok * ux, 0))


def _drut_otoczki(xa, ya, ra, xb, yb, rb, d, z):
    os, odchyl = math.atan2(yb - ya, xb - xa), math.acos((ra - rb) / d)

    def p(x, y, r, kat):
        return W(x + r * math.cos(kat), y + r * math.sin(kat), z)

    a1, a2, b1, b2 = p(xa, ya, ra, os + odchyl), p(xa, ya, ra, os - odchyl), p(xb, yb, rb, os + odchyl), p(xb, yb, rb, os - odchyl)
    return Part.Wire([Part.makeLine(a2, b2), _luk(b2, p(xb, yb, rb, os), b1), Part.makeLine(b1, a1),
                      _luk(a1, p(xa, ya, ra, os + math.pi), a2)])


def bryla(k):
    """BREP pojedynczego kształtu, ustawiony w układzie obudowy."""
    odetchnij()
    z0, z1, na_koncu = min(k.z0, k.z1), max(k.z0, k.z1), k.z1 >= k.z0
    if k.rodzaj == "walec":
        s = _walec(*k.dane, z0, z1, k.rozszerzenie, na_koncu)
    elif k.rodzaj == "pudlo":
        s = _pudlo(*k.dane, z0, z1, k.rozszerzenie, na_koncu)
    elif k.rodzaj == "otoczka":
        s = otoczka_okregow(*k.dane, z0, z1, k.rozszerzenie)
    elif k.rodzaj == "obrecz":
        x0, y0, x1, y1, r, g = k.dane
        s = slup_prostokata(x0, y0, x1, y1, r, z0, z1).cut(slup_prostokata(x0 + g, y0 + g, x1 - g, y1 - g, max(r - g, 0.0), z0 - 1, z1 + 1))
    elif k.rodzaj == "kopula":
        s = _kopula(*k.dane, z0, z1)
    elif k.rodzaj == "moletka":
        from . import moletka     # ten moduł też korzysta z prymitywów
        s = moletka.zbuduj(k.dane, z0, z1)
    elif k.rodzaj in GALKI:
        from . import galka, obejma, opona      # moduły gałek same korzystają z prymitywów
        s = {"galka": galka.zbuduj, "wskaznik_galki": galka.wskaznik, "opona_galki": opona.zbuduj, "swiecacy_znak": galka.swiecacy_znak,
             "obejma": obejma.pierscien, "swiecace_luki": obejma.luki, "rowek_obejmy": obejma.rowek}[k.rodzaj](k.dane[0])
    else:
        s = _graniastoslup(k.dane, z0, z1, k.rozszerzenie, na_koncu)
    s.Placement = polozenie(k.uklad)
    return s


def _kopula(x, y, r, z0, z1):
    h = z1 - z0
    promien = (r * r + h * h) / (2 * h)
    srodek, kat = z1 - promien, math.acos((promien - h) / promien)
    luk = _luk(W(r, 0, z0), W(promien * math.sin(kat / 2), 0, srodek + promien * math.cos(kat / 2)), W(0, 0, z1))
    zarys = Part.Wire([luk, Part.makeLine(W(0, 0, z1), W(0, 0, z0)), Part.makeLine(W(0, 0, z0), W(r, 0, z0))])
    s = Part.Face(zarys).revolve(W(), W(0, 0, 1), 360)
    s.translate(W(x, y, 0))
    return s


def _graniastoslup(punkty, z0, z1, e, na_koncu):
    if not e:
        dol = [W(x, y, z0) for x, y in punkty]
        return Part.Face(Part.makePolygon(dol + dol[:1])).extrude(W(0, 0, z1 - z0))
    szerszy = odsun_wielokat(list(punkty), e)
    zarysy = ((punkty, z0), (szerszy, z1)) if na_koncu else ((szerszy, z0), (punkty, z1))
    druty = [[W(x, y, z) for x, y in zarys] for zarys, z in zarysy]
    return Part.makeLoft([Part.makePolygon(d + d[:1]) for d in druty], True, True)


def _walec(x, y, r, z0, z1, e, na_koncu):
    if not e:
        return Part.makeCylinder(r, z1 - z0, W(x, y, z0))
    promienie = (r, r + e) if na_koncu else (r + e, r)
    return Part.makeCone(*promienie, z1 - z0, W(x, y, z0))


def _pudlo(x0, y0, x1, y1, r, z0, z1, e, na_koncu):
    if not e:
        return slup_prostokata(x0, y0, x1, y1, r, z0, z1)
    e0, e1 = (0, e) if na_koncu else (e, 0)
    # Promień rośnie razem z obrysem, więc faza ma wszędzie ten sam kąt.
    druty = [drut_prostokata(x0 - d, y0 - d, x1 + d, y1 + d, max(r, 0.05) + d, z) for d, z in ((e0, z0), (e1, z1))]
    return Part.makeLoft(druty, True)


def polacz(ksztalty):
    ksztalty = [s for s in ksztalty if s and not s.isNull()]
    if not ksztalty:
        return None
    odetchnij()
    return ksztalty[0] if len(ksztalty) == 1 else ksztalty[0].multiFuse(ksztalty[1:])


def grupy(ksztalty):
    """Łączy kształty dodawane, wycinając podcięcia tylko z grupy tego samego elementu."""
    wynik = []
    for wlasciciel in dict.fromkeys(k.wlasciciel for k in ksztalty):
        odetchnij()
        dodane = [s for k in ksztalty if k.wlasciciel == wlasciciel and k.dzialanie == DODAJ for s in (_litery(k) if k.rodzaj == "tekst" else [bryla(k)])]
        podciecia = [bryla(k) for k in ksztalty if k.wlasciciel == wlasciciel and k.dzialanie == PODCIECIE]
        if podciecia:
            dodane = [_wytnij_slupki(polacz(dodane), podciecia)]
        wynik += dodane
    return wynik


def _wytnij_slupki(calosc, podciecia):
    return calosc.cut(podciecia)


def otwory(ksztalty):
    return [s for k in ksztalty if k.dzialanie == OTWOR for s in (_litery(k) if k.rodzaj == "tekst" else [bryla(k)])]


def _litery(k):
    x, y, _, wys, tekst = k.dane
    s = napisy.bryla_napisu(tekst, wys, x, y, k.z0, k.z1)
    if s is None:
        return []
    s.Placement = polozenie(k.uklad).multiply(s.Placement)
    return list(s.Solids)


def _nic():
    pass


oddech = [_nic]      # edytor wstawia tu odświeżanie okna; testy i makra liczą bez niego


def odetchnij():
    """Wołane między długimi działaniami jądra, żeby system nie uznał FreeCAD za zawieszony."""
    oddech[0]()


def oczysc(s, nazwa):
    """Usuwa zbędne podziały ścian i pilnuje, żeby wynik był poprawną, dodatnią bryłą."""
    odetchnij()
    try:
        s = s.removeSplitter()
    except BLAD_JADRA:
        pass  # Scalanie ścian jest kosmetyką; bryła pozostaje poprawna bez niego.
    if s.isNull() or not s.Solids:
        raise BladBryly(T("{0}: nie powstała żadna bryła").format(nazwa))
    odetchnij()
    poprawna = s.isValid()      # przy moletce jedno sprawdzenie trwa ponad sekundę, więc nie pytamy dwa razy
    if not poprawna:
        s = s.copy()
        s.fix(1e-4, 1e-4, 1e-3)
        poprawna = s.isValid()
    odetchnij()
    if not poprawna or s.Volume <= 0:
        raise BladBryly(T("{0}: bryła jest niepoprawna").format(nazwa))
    return utrwal_polozenie(s.Solids[0] if len(s.Solids) == 1 else s)


def utrwal_polozenie(s):
    """Przenosi położenie bryły do jej geometrii.

    Obiekt dokumentu narzuca bryle własne położenie, więc bez tego część
    złożona z jednego obróconego kształtu wróciłaby do początku układu.
    """
    if s.Placement.isIdentity():
        return s
    m, wynik = s.Placement.toMatrix(), s.copy()
    wynik.Placement = App.Placement()
    wynik.transformShape(m, True)
    if not wynik.Placement.isIdentity():
        wynik = Part.makeCompound([wynik])
    return wynik


def granice(bryla):
    """Prawdziwe gabaryty bryły.

    `Shape.BoundBox` przy gwincie obejmuje też punkty sterujące powierzchni śrubowych, które leżą
    kilka milimetrów poza bryłą. Część położona według niego wisiałaby nad stołem drukarki.
    """
    return bryla.optimalBoundingBox(False, False)

"""Bryła moletowanego wałka złożona wprost z trójkątów; wycinanie śrubowych rowków trwałoby kilkadziesiąt razy dłużej."""

import Part

from ..rdzen import moletka
from .prymitywy import W, odetchnij


def zbuduj(dane, z0, z1):
    r, dookola, wzdluz, glebokosc, plaski = dane
    siatka = [[W(*q) for q in rzad] for rzad in moletka.wezly(r, dookola, wzdluz, glebokosc, plaski, z0, z1)]
    sciany = []
    for a, b, c in moletka.trojkaty(dookola, wzdluz):
        punkty = [siatka[i][j] for i, j in (a, b, c)]
        # Na płaskim spodzie sąsiednie węzły mogą wypaść na jednej prostej.
        if (punkty[1] - punkty[0]).cross(punkty[2] - punkty[0]).Length > 1e-6:
            sciany.append(Part.Face(Part.makePolygon(punkty + punkty[:1])))
    for rzad in (siatka[0], siatka[-1]):
        sciany.append(Part.Face(Part.makePolygon(rzad + rzad[:1])))
    odetchnij()
    powloka = Part.makeShell(sciany)
    odetchnij()
    powloka.sewShape()
    odetchnij()
    s = Part.makeSolid(powloka)
    if s.Volume < 0:
        s.reverse()
    return s

"""Tnie gotowe części na kawałki, które mieszczą się na stole drukarki.

Model pokazuje obudowę złożoną, więc części zostają w nim całe; dzielą się
dopiero przy zapisie do druku.
"""

import numpy as np
import Part

from .prymitywy import W, granice, oczysc

ZAPAS = 5.0


def kawalki(plan, klucz, bryla):
    """Lista brył od lewej; część bez cięć wraca jako jedyna."""
    wynik = [bryla]
    for ciecie in getattr(plan, "ciecia", {}).get(klucz, ()):
        wynik = [s for stara in wynik for s in _przetnij(stara, ciecie)]
    return sorted(wynik, key=lambda s: granice(s).Center.x)


def _przetnij(bryla, ciecie):
    """Dwa klocki po obu stronach płaszczyzny; część, która leży po jednej stronie, zostaje cała."""
    b = granice(bryla)
    bok = 2 * b.DiagonalLength + ZAPAS
    punkt, normalna = W(*ciecie.punkt), W(*ciecie.normalna).normalize()
    rzut = b.Center - normalna * (b.Center - punkt).dot(normalna)      # środek klocka ma trafić w część, a nie obok niej
    strony = []
    for n in (normalna * -1, normalna):
        klocek = Part.makeBox(bok, bok, bok, W(-bok / 2, -bok / 2, 0))
        klocek.Placement = _wzdluz(n, rzut)
        s = bryla.common(klocek)
        if s.Volume > 1.0:
            strony.append(oczysc(s, "kawałek"))
    return strony


def _wzdluz(normalna, punkt):
    import FreeCAD as App
    return App.Placement(punkt, App.Rotation(W(0, 0, 1), normalna))


def obok_siebie(bryla, stol):
    """Cztery nóżki leżą w modelu w rogach obudowy; na stole mają stać w zwartej grupie."""
    b = granice(bryla)
    if len(bryla.Solids) < 2 or max(b.XLength, b.YLength) <= stol:
        return bryla
    bok = int(np.ceil(np.sqrt(len(bryla.Solids))))
    krok_x, krok_y = (max(getattr(granice(s), os) for s in bryla.Solids) + ZAPAS for os in ("XLength", "YLength"))
    wynik = []
    for i, s in enumerate(bryla.Solids):
        c, s = granice(s), s.copy()
        s.translate(W((i % bok) * krok_x - c.Center.x, (i // bok) * krok_y - c.Center.y, 0))
        wynik.append(s)
    return Part.makeCompound(wynik)


# ------------------------------------------------------------------ siatka ze wzorem

def kawalki_siatki(plan, klucz, siatka):
    """To samo dla siatki z reliefem; przekrój zamyka się nowymi trójkątami."""
    wynik = [siatka]
    for ciecie in getattr(plan, "ciecia", {}).get(klucz, ()):
        wynik = [s for stara in wynik for s in (_strona_siatki(stara, ciecie, -1.0), _strona_siatki(stara, ciecie, 1.0))]
    return sorted(wynik, key=lambda s: s.punkty[:, 0].mean())


def _strona_siatki(siatka, ciecie, znak):
    n = np.array(ciecie.normalna) / np.linalg.norm(ciecie.normalna) * znak
    punkty = siatka.punkty
    d = (punkty - np.array(ciecie.punkt)) @ n
    d = np.where(np.abs(d) < 1e-7, 1e-7, d)      # wierzchołek dokładnie na cięciu dałby trójkąt bez pola
    nad = d[siatka.trojkaty] > 0
    ile = nad.sum(axis=1)
    cale = siatka.trojkaty[ile == 3]
    nowe, numery, trojkaty, brzegi = [], {}, [], []

    def na_cieciu(a, b):
        """Punkt na krawędzi liczymy raz, więc sąsiednie trójkąty nie rozchodzą się o ułamek mikrona."""
        para = (min(a, b), max(a, b))
        if para not in numery:
            i, j = para
            t = d[i] / (d[i] - d[j])
            numery[para] = len(punkty) + len(nowe)
            nowe.append(punkty[i] + t * (punkty[j] - punkty[i]))
        return numery[para]

    for t, strony in zip(siatka.trojkaty[(ile == 1) | (ile == 2)], nad[(ile == 1) | (ile == 2)]):
        sam = int(np.flatnonzero(strony if strony.sum() == 1 else ~strony)[0])
        a, b, c = (int(t[(sam + k) % 3]) for k in range(3))
        ab, ac = na_cieciu(a, b), na_cieciu(a, c)
        if strony.sum() == 1:
            trojkaty.append((a, ab, ac))
            brzegi.append((ac, ab))
        else:
            trojkaty += [(ab, b, c), (ab, c, ac)]
            brzegi.append((ab, ac))
    wszystkie = np.vstack([punkty, np.array(nowe)]) if nowe else punkty
    zamkniecie = _wypelnij(wszystkie, brzegi, n)
    razem = np.vstack([cale] + [np.array(q, dtype=cale.dtype) for q in (trojkaty, zamkniecie) if len(q)])
    uzyte, odwrotne = np.unique(razem, return_inverse=True)
    return type(siatka)(wszystkie[uzyte], odwrotne.reshape(-1, 3), np.zeros(len(razem), dtype=int), siatka.opisy)


def _wypelnij(punkty, brzegi, n):
    """Trójkąty przekroju rozpięte dokładnie na punktach jego brzegu."""
    nastepny = dict(brzegi)
    petle = []
    while nastepny:
        poczatek, biezacy = next(iter(nastepny.items()))
        petla = [poczatek]
        del nastepny[poczatek]
        while biezacy != poczatek:
            petla.append(biezacy)
            biezacy = nastepny.pop(biezacy)
        petle.append(petla)
    druty = [Part.makePolygon([W(*punkty[i]) for i in petla + petla[:1]]) for petla in petle if len(petla) > 2]
    lica = Part.makeFace(druty, "Part::FaceMakerBullseye")
    indeksy = np.array([i for petla in petle for i in petla])
    wynik = []
    for lico in lica.Faces:
        v, f = lico.tessellate(0.5)
        do = [int(indeksy[np.argmin(((punkty[indeksy] - np.array(tuple(q))) ** 2).sum(axis=1))]) for q in v]
        for t in f:
            a, b, c = (do[i] for i in t)
            if len({a, b, c}) < 3:
                continue
            w_przod = np.cross(punkty[b] - punkty[a], punkty[c] - punkty[a]) @ n < 0      # przekrój patrzy na zewnątrz kawałka
            wynik.append((a, b, c) if w_przod else (a, c, b))
    return wynik

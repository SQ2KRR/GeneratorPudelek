"""Relief na płaskiej powierzchni: pasy ochronne, ramki i wysokości na siatce węzłów.

Moduł nie zna FreeCAD. Dostaje zarysy powierzchni jako łamane w milimetrach,
więc ten sam rachunek rysuje podgląd na planszy i buduje siatkę do druku.
Granicą faktury jest zawsze odległość od rzeczywistej krawędzi, dlatego
obramowanie podąża za każdym kształtem otworu, także nieregularnym.
"""

import math
from dataclasses import dataclass, field

import numpy as np

from . import faktury
from enclosure_studio.jezyk import T

GLADKO_PRZY_KRAWEDZI = 0.8    # tuż przy krawędzi powierzchnia zostaje nietknięta: tu siatka łączy się z bryłą
NAJWIEKSZY_KROK = 0.4         # przekątna oczka musi być krótsza niż pas nietknięty
DALEKO = 1e3


@dataclass
class Petla:
    """Zamknięta łamana; `klasy` mówią, czego dotyczy każdy odcinek (krawędź, okno, złącze…)."""

    punkty: np.ndarray
    klasy: list


@dataclass(frozen=True)
class Przeszkoda:
    """Okrągłe pole gładkie, którego nie widać w zarysie, np. pod nakrętką złącza."""

    x: float
    y: float
    promien: float
    klasa: str


@dataclass(frozen=True)
class Tabliczka:
    """Prostokątne pole gładkie o zaokrąglonych rogach, np. pod całym napisem zamiast wokół każdej litery."""

    x0: float
    y0: float
    x1: float
    y1: float
    klasa: str


@dataclass(frozen=True)
class Ramy:
    """Prostokąt, poza którym nie ma faktury, choć ściana sięga dalej, np. na ucha śrub."""

    x0: float
    y0: float
    x1: float
    y1: float
    klasa: str


@dataclass
class Siatka:
    x: np.ndarray
    y: np.ndarray
    krok: float

    @property
    def oczka(self):
        return (len(self.x) - 1) * (len(self.y) - 1)


@dataclass
class Relief:
    siatka: Siatka
    wysokosc: np.ndarray          # mm, [wiersz y][kolumna x]; dodatnia na zewnątrz
    strefa: np.ndarray            # węzły, w których relief może być różny od zera
    do_granicy: np.ndarray        # odległość od początku faktury, dodatnia w środku pola
    uwagi: list = field(default_factory=list)


def siatka_dla(petle, krok):
    """Węzły co `krok` obejmujące zarys; środek zarysu wypada w węźle, więc układ jest symetryczny."""
    punkty = np.vstack([p.punkty for p in petle])
    (x0, y0), (x1, y1) = punkty.min(axis=0), punkty.max(axis=0)

    def os(a, b):
        n = int(math.ceil((b - a) / 2 / krok)) + 1
        return (a + b) / 2 + krok * np.arange(-n, n + 1)
    return Siatka(os(x0, x1), os(y0, y1), krok)


def _odcinki(petle):
    for p in petle:
        nastepne = np.roll(p.punkty, -1, axis=0)
        yield from zip(p.punkty, nastepne, p.klasy)


def wewnatrz(siatka, petle):
    """Które węzły leżą wewnątrz zarysu; reguła parzystości obsługuje otwory i wyspy w otworach."""
    zmiany = np.zeros((len(siatka.y), len(siatka.x) + 1), dtype=np.int32)
    for a, b, _ in _odcinki(petle):
        (xa, ya), (xb, yb) = (a, b) if a[1] < b[1] else (b, a)
        j0, j1 = np.searchsorted(siatka.y, (ya, yb))
        if j0 == j1:
            continue
        przeciecia = xa + (xb - xa) * (siatka.y[j0:j1] - ya) / (yb - ya)
        zmiany[j0:j1, 0] += 1
        np.add.at(zmiany, (np.arange(j0, j1), np.searchsorted(siatka.x, przeciecia)), -1)
    return (np.cumsum(zmiany, axis=1)[:, :-1] % 2).astype(bool)


def odleglosci(siatka, petle, zasieg):
    """Odległość każdego węzła od krawędzi każdej klasy; dalej niż `zasieg` wystarczy wiedzieć, że daleko."""
    wynik = {}
    for a, b, klasa in _odcinki(petle):
        pole = wynik.setdefault(klasa, np.full((len(siatka.y), len(siatka.x)), DALEKO))
        i0, i1 = np.searchsorted(siatka.x, (min(a[0], b[0]) - zasieg, max(a[0], b[0]) + zasieg))
        j0, j1 = np.searchsorted(siatka.y, (min(a[1], b[1]) - zasieg, max(a[1], b[1]) + zasieg))
        if i0 == i1 or j0 == j1:
            continue
        x, y = siatka.x[None, i0:i1] - a[0], siatka.y[j0:j1, None] - a[1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip((x * dx + y * dy) / max(dx * dx + dy * dy, 1e-18), 0.0, 1.0)
        okno = pole[j0:j1, i0:i1]
        np.minimum(okno, np.hypot(x - t * dx, y - t * dy), out=okno)
    return wynik


# ------------------------------------------------------------------ wysokości

def krok_siatki(faktura, dokladnosc=1.0):
    wzor = faktury.WZORY[faktura["wzor"]]
    return min(max(faktura["podzialka"] / wzor.probki * dokladnosc, 0.08), NAJWIEKSZY_KROK)


def szerokosc_ramki(faktura):
    return faktura["ramka_szer"] if faktura["ramka"] != "plaska" else 0.0


def pas(faktura, klasa):
    """Szerokość gładkiego obramowania; ramka z reliefem musi się w nim zmieścić razem z polem łączenia."""
    zadany = faktura["pasy"].get(klasa, faktura["pasy"]["krawedzie"])
    return max(zadany, GLADKO_PRZY_KRAWEDZI + szerokosc_ramki(faktura))


def _do_granicy(siatka, petle, przeszkody, faktura, zasieg, wyciecia=()):
    wszystkie = [*petle, *wyciecia]
    pasy = {k: pas(faktura, k) for p in wszystkie for k in p.klasy}
    wynik = np.full((len(siatka.y), len(siatka.x)), DALEKO)
    for klasa, d in odleglosci(siatka, wszystkie, max(pasy.values()) + zasieg).items():
        np.minimum(wynik, d - pasy[klasa], out=wynik)
    for q in przeszkody:
        np.minimum(wynik, _do_przeszkody(siatka, q) - pas(faktura, q.klasa), out=wynik)
    w_srodku = wewnatrz(siatka, petle)
    for w in wyciecia:
        w_srodku &= ~wewnatrz(siatka, [w])
    return np.where(w_srodku, wynik, -DALEKO)


def _do_przeszkody(siatka, q):
    x, y = siatka.x[None, :], siatka.y[:, None]
    if isinstance(q, Przeszkoda):
        return np.hypot(x - q.x, y - q.y) - q.promien
    if isinstance(q, Ramy):
        return np.minimum(np.minimum(x - q.x0, q.x1 - x), np.minimum(y - q.y0, q.y1 - y))
    dx, dy = np.maximum(q.x0 - x, x - q.x1), np.maximum(q.y0 - y, y - q.y1)
    return np.hypot(np.maximum(dx, 0.0), np.maximum(dy, 0.0)) + np.minimum(np.maximum(dx, dy), 0.0)


def _bez_przewezen(e, polowa, krok, zasieg):
    """Usuwa z pola miejsca węższe niż dwie `polowy`: paski obok okna i skrawki w narożach za śrubami.

    `e` jest odległością od granicy pola, więc pole bez przewężeń to suma kół
    o promieniu co najmniej `polowa`. Punkt leży w kole o środku y na głębokości
    e(y) − |x − y|, a nowa odległość to największa z tych głębokości. Dzięki temu
    ramka i zakończenie wzoru idą po nowej granicy bez uskoków.
    """
    rdzen = e >= polowa
    if not rdzen.any():
        return np.full(e.shape, -DALEKO)
    n = int(math.ceil((polowa + zasieg) / krok)) + 2
    szer = e.shape[1]
    kolumny = np.arange(szer)
    lewy = np.maximum.accumulate(np.where(rdzen, kolumny, -1), axis=1)
    prawy = np.minimum.accumulate(np.where(rdzen, kolumny, szer)[:, ::-1], axis=1)[:, ::-1]
    do_lewego, do_prawego = np.where(lewy < 0, 9 * n, kolumny - lewy), np.where(prawy >= szer, 9 * n, prawy - kolumny)
    najblizszy = np.clip(np.where(do_lewego <= do_prawego, lewy, prawy), 0, szer - 1)
    glebokosc = np.take_along_axis(e, najblizszy, axis=1)
    poziomo = np.minimum(np.minimum(do_lewego, do_prawego), 9 * n).astype(float) ** 2
    nowa = np.full(e.shape, -DALEKO)
    for dy in range(-min(n, len(e) - 1), min(n, len(e) - 1) + 1):
        cel, skad = slice(max(dy, 0), len(e) + min(dy, 0)), slice(max(-dy, 0), len(e) - max(dy, 0))
        np.maximum(nowa[cel], glebokosc[skad] - krok * np.sqrt(poziomo[skad] + dy * dy), out=nowa[cel])
    # Różnice mniejsze od kroku to tylko zaokrąglenie siatki: tam zostaje dokładna odległość.
    udzial = np.where(rdzen, 0.0, np.clip(2.0 * (e - nowa) / krok - 0.5, 0.0, 1.0))
    return e + (np.maximum(nowa, -DALEKO) - e) * udzial


def _tylko_cale(siatka, faktura, e, x, y, pole):
    """Zostawia komórki, które w całości mieszczą się w polu faktury; niepełne znikają bez śladu."""
    sx, sy = faktury.srodki_komorek(faktura["wzor"], x, y, faktura)
    promien = faktury.promien_komorki(faktura["wzor"], faktura["podzialka"])
    i = np.clip(np.round((sx - siatka.x[0]) / siatka.krok).astype(int), 0, len(siatka.x) - 1)
    j = np.clip(np.round((sy - siatka.y[0]) / siatka.krok).astype(int), 0, len(siatka.y) - 1)
    cale = e[j, i] >= promien - siatka.krok
    if faktura["najwezej"]:
        cale = _bez_osieroconych(faktura, sx, sy, cale)
    return np.where(cale, pole, 1.0 if faktura["kierunek"] == "wklesla" else 0.0)


def _bez_osieroconych(faktura, sx, sy, cale):
    """Usuwa pojedyncze pola i samotne rzędy, np. przy uchach śrub i obok napisu: zostają tylko pola z pełnej kępy sąsiadów."""
    if not cale.any():
        return cale
    wektory, kepy = faktury.sasiedztwo(faktura["wzor"], faktura["podzialka"])
    a, b = np.round(np.linalg.solve(np.array(wektory).T, np.stack([sx, sy]))).astype(int)
    a, b = a - a.min() + 1, b - b.min() + 1
    pola = np.zeros((a.max() + 3, b.max() + 3), dtype=bool)
    pola[a[cale], b[cale]] = True
    zostaja = np.zeros_like(pola)
    for kepa in kepy:
        pelne = np.logical_and.reduce([np.roll(pola, (-i, -j), (0, 1)) for i, j in kepa])
        for i, j in kepa:
            zostaja |= np.roll(pelne, (i, j), (0, 1))
    return zostaja[a, b]


def _zakoncz(faktura, e, h, krok):
    """Dochodzi do zera na granicy pola: ścięciem 45° albo łagodnym wygaszeniem."""
    if faktura["zakonczenie"] == "lagodne":
        return h * faktury.glad(e / max(1.2 * faktura["podzialka"], 3 * krok))
    skos = np.maximum(e, 0.0) * min(1.0, faktura["glebokosc"] / (1.5 * krok))
    return np.sign(h) * np.minimum(np.abs(h), skos)


def _ramka(faktura, e, krok):
    """Pas o stałej wysokości tuż przed fakturą, z bokami ściętymi pod kątem 45°."""
    szer, wys = szerokosc_ramki(faktura), faktura["ramka_wys"]
    if not szer:
        return 0.0
    bok = min(max(wys, 1.5 * krok), szer / 2)
    znak = 1.0 if faktura["ramka"] == "wypukla" else -1.0
    return znak * wys * np.clip(np.minimum(e + szer, -e) / bok, 0.0, 1.0)


def policz(siatka, petle, przeszkody, faktura, srodek=(0.0, 0.0), wyciecia=()):
    """Wysokości reliefu we wszystkich węzłach; poza polem i ramką dokładne zero.

    `petle` to zarys czytany regułą parzystości, `wyciecia` to otwory, które mogą na siebie zachodzić.
    """
    zasieg = max(faktury.promien_komorki("molet_rombowy", faktura["podzialka"]), 1.3 * faktura["podzialka"]) + 1.0
    ramka = szerokosc_ramki(faktura)
    e = _do_granicy(siatka, petle, przeszkody, faktura, zasieg, wyciecia)
    e = _bez_przewezen(e, max(faktura["najwezej"] / 2, 0.6 * faktura["podzialka"]), siatka.krok, ramka)
    strefa = e > -ramka if ramka else e > 0
    x, y = np.meshgrid(siatka.x, siatka.y)
    pole, w_polu = np.zeros(e.shape), strefa & (e > 0)
    if w_polu.any():
        lx, ly = x[w_polu] - srodek[0], y[w_polu] - srodek[1]
        pole[w_polu] = faktury.wysokosci(faktura["wzor"], lx, ly, faktura)
        if faktura["zakonczenie"] == "cale_komorki" and faktury.WZORY[faktura["wzor"]].komorkowy:
            przesunieta = Siatka(siatka.x - srodek[0], siatka.y - srodek[1], siatka.krok)
            pole[w_polu] = _tylko_cale(przesunieta, faktura, e, lx, ly, pole[w_polu])
    h = faktura["glebokosc"] * (pole if faktura["kierunek"] == "wypukla" else pole - 1.0)
    h = np.where(w_polu, _zakoncz(faktura, e, h, siatka.krok), _ramka(faktura, e, siatka.krok))
    return Relief(siatka, np.where(strefa, h, 0.0), strefa, e)


# ------------------------------------------------------------------ triangulacja pola

def oczka_pola(relief):
    """Oczka siatki należące do reliefu: każde, którego choć jeden węzeł leży w strefie, bez styków samym narożem."""
    s = relief.strefa
    oczka = s[:-1, :-1] | s[1:, :-1] | s[:-1, 1:] | s[1:, 1:]
    for _ in range(50):
        a, b, c, d = oczka[:-1, :-1], oczka[:-1, 1:], oczka[1:, :-1], oczka[1:, 1:]
        styk1, styk2 = a & d & ~b & ~c, b & c & ~a & ~d
        if not styk1.any() and not styk2.any():
            return oczka
        # Dwa oczka stykające się narożem dałyby wierzchołek wspólny dla dwóch obrysów, więc dokładamy sąsiednie.
        dodatki = np.zeros(oczka.shape, dtype=bool)
        dodatki[:-1, 1:] |= styk1
        dodatki[:-1, :-1] |= styk2
        oczka = oczka | dodatki
    raise ValueError(T("nie udało się wyznaczyć brzegu pola faktury"))


def trojkaty_pola(oczka, wysokosc):
    """Trójkąty wszystkich oczek; przekątna biegnie wzdłuż grzbietu, dzięki czemu krawędzie wzoru są ostre."""
    j, i = np.nonzero(oczka)
    n = oczka.shape[1] + 1
    a, b, c, d = j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i
    z = wysokosc.ravel()
    wzdluz_ac = np.abs(z[a] - z[c]) <= np.abs(z[b] - z[d])
    pierwsze = np.where(wzdluz_ac[:, None], np.stack([a, b, c], 1), np.stack([a, b, d], 1))
    drugie = np.where(wzdluz_ac[:, None], np.stack([a, c, d], 1), np.stack([b, c, d], 1))
    return np.vstack([pierwsze, drugie])


def krawedzie_brzegu(trojkaty):
    """Skierowane krawędzie bez pary, czyli brzeg siatki; [[od, do], …]."""
    k = np.vstack([trojkaty[:, [0, 1]], trojkaty[:, [1, 2]], trojkaty[:, [2, 0]]]).astype(np.int64)
    n = int(k.max()) + 1 if len(k) else 1
    klucz, odwrotny = k[:, 0] * n + k[:, 1], k[:, 1] * n + k[:, 0]
    return k[~_zawarte(klucz, np.sort(odwrotny))]


def _zawarte(szukane, posortowane):
    """To, co `np.isin`, tylko kilka razy szybciej przy milionie kluczy."""
    if not len(posortowane):
        return np.zeros(len(szukane), dtype=bool)
    return posortowane[np.minimum(np.searchsorted(posortowane, szukane), len(posortowane) - 1)] == szukane


def petle_z_krawedzi(krawedzie):
    """Łączy skierowane krawędzie w zamknięte pętle indeksów."""
    nastepny = dict(krawedzie.tolist())
    if len(nastepny) != len(krawedzie):
        raise ValueError(T("brzeg powierzchni styka się sam ze sobą"))
    wynik = []
    while nastepny:
        poczatek, dalej = nastepny.popitem()
        petla = [poczatek]
        while dalej != poczatek:
            petla.append(dalej)
            dalej = nastepny.pop(dalej)
        wynik.append(petla)
    return wynik


def zamknieta(trojkaty):
    """Czy siatka jest szczelna: każda krawędź ma dokładnie jedną parę o przeciwnym kierunku."""
    k = np.vstack([trojkaty[:, [0, 1]], trojkaty[:, [1, 2]], trojkaty[:, [2, 0]]]).astype(np.int64)
    n = int(k.max()) + 1
    klucz, odwrotny = k[:, 0] * n + k[:, 1], k[:, 1] * n + k[:, 0]
    klucz = np.sort(klucz)      # `np.unique` w nowym numpy liczyło to samo kilka sekund
    return bool((klucz[1:] != klucz[:-1]).all()) and np.array_equal(klucz, np.sort(odwrotny))

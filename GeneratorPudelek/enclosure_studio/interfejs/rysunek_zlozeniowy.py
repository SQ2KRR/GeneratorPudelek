"""Rysunek złożeniowy: widok rozłożony z numerami i listą części, rzuty z wymiarami, a na końcu zakupy i kolejność montażu.

Arkusz rysuje się w milimetrach papieru, więc ten sam kod daje podgląd na
ekranie i plik PDF.
"""

import datetime
from dataclasses import dataclass, field

import FreeCAD as App
import FreeCADGui as Gui

from .. import NAZWA, WERSJA
from ..bryly import zespol as zs
from ..dokument import zapis
from ..rdzen import biblioteka as bib, montaz, odnosniki
from .kontrolki import pl, z_przecinkami
from .qt import Qt, QtCore, QtGui
from .widok_3d import ROZLOZONA, WNETRZE, ZLOZONA
from .zdjecia_3d import Aparat, skala
from enclosure_studio.jezyk import T

FORMATY = {"A3": (420.0, 297.0), "A4": (297.0, 210.0)}
BRZEG, TABLICZKA = 8.0, 14.0
CZERN, SZARY, LINIA, AKCENT = "#1B1E23", "#5B636E", "#B3BAC4", "#5E8C12"
GESTOSC = 9                  # pikseli na mm papieru, czyli ok. 230 dpi


@dataclass
class Dane:
    """Wszystko, co trafi na papier; zdjęcia robi się raz, a rysuje w podglądzie i w pliku."""

    projekt: dict
    plan: object
    pozycje: list
    rozlozony: object = None
    numery: dict = field(default_factory=dict)      # {klucz: (strona, x kółka, koniec linii)} w ułamkach obrazu
    rzuty: dict = field(default_factory=dict)
    wnetrze: object = None
    skala: float = 1.0
    wymiary: tuple = ()                             # całości razem z gałkami i gniazdami


def _pole_rozlozone(format_):
    szer, wys = FORMATY[format_]
    lista = szer * 0.29
    # Górny rząd kółek stoi już pod tytułem arkusza, więc żadne na niego nie zajdzie.
    return QtCore.QRectF(BRZEG + 3, BRZEG + 18, szer - 2 * BRZEG - lista - 8, wys - 2 * BRZEG - TABLICZKA - 32), lista


def zbierz(studio, format_="A3"):
    """Robi zdjęcia w widoku 3D i przywraca go potem do poprzedniego trybu."""
    doc, plan, projekt = studio.sesja.doc, studio.sesja.calosc, studio.sesja.zastosowany
    widok = Gui.getDocument(doc.Name).ActiveView
    material = {"TPU": "TPU", "przezroczysty": T("przezroczysty"), "sztywny": projekt["parametry"]["material"]}
    czesci = [(k, zs.nazwa_czesci(k, projekt), material[zs.material(k)]) for k in (o.Klucz for o in zapis.czesci(zapis.znajdz_projekt(doc)))]
    elementy = [(e["id"], _nazwa_elementu(projekt, e), T("kupić")) for e in projekt["elementy"] if not _drukowany(projekt["definicje"][e["typ"]])]
    dane = Dane(projekt, plan, odnosniki.pozycje(czesci + elementy))
    tryb, suwak = studio.widok_3d.tryb, dict(studio.widok_3d.suwak)
    studio.widok_3d.suwak[ROZLOZONA] = 1.0
    zaznaczone = Gui.Selection.getSelection()
    Gui.Selection.clearSelection()
    try:
        with Aparat(widok) as aparat:
            _zdjecie_rozlozone(studio, doc, dane, aparat, format_)
            _rzuty(studio, doc, dane, aparat, format_)
    finally:
        studio.widok_3d.suwak = suwak
        studio.widok_3d.pokaz(doc, plan, tryb)
        for o in zaznaczone:
            Gui.Selection.addSelection(o)
    return dane


def _drukowany(definicja):
    """Tabliczka z logo jest już na liście jako część do druku, więc nie ma jej co kupować."""
    return all(b.get("drukowana") or b["rola"] == "rezerwa" for b in definicja["bryly"])


def _nazwa_elementu(projekt, e):
    """Pełna nazwa z biblioteki, a przy elemencie w kilku rozmiarach także ten wybrany."""
    d = projekt["definicje"][e["typ"]]
    return f"{d['nazwa']}, {bib.wariant(d, e)['nazwa']}" if d.get("warianty") else d["nazwa"]


def _zdjecie_rozlozone(studio, doc, dane, aparat, format_):
    w = studio.widok_3d
    w.pokaz(doc, dane.plan, ROZLOZONA)
    obiekty = w.obiekty(doc)
    granice, ruch = w.granice(obiekty), w.przesuniecia(dane.plan, obiekty)
    przesuniete = {k: tuple(tuple(a + b for a, b in zip(naroze, ruch[k])) for naroze in q) for k, q in granice.items()}
    pole, _ = _pole_rozlozone(format_)
    dane.rozlozony = z = aparat.zrob("izo", list(przesuniete.values()), int(pole.width() * GESTOSC), int(pole.height() * GESTOSC))
    aparat.zaslony = _zaslony(obiekty, przesuniete)
    zasiegi = {}
    for q in dane.pozycje:
        klucz = q.klucze[0]
        if klucz not in ruch:
            continue
        # Oś y obrazu biegnie w dół, a rozmieszczenie liczy od dołu.
        punkty = sorted(((v.Point + App.Vector(*ruch[klucz]) for v in obiekty[klucz][0].Shape.Vertexes)), key=lambda p: z.punkt(p)[1])
        if punkty:
            zasiegi[klucz] = tuple((u, 1.0 - v) for u, v in (z.punkt(p) for p in aparat.widoczne_konce(punkty, z)))
    dane.numery = odnosniki.rozmiesc(zasiegi, 1.0, 1.0, 9.0 / pole.width())


def _zaslony(obiekty, pudla):
    """Widoczne części w miejscach po rozłożeniu; siatki wzorów na końcu, bo promień liczy się na nich najdłużej."""
    widoczne = [(o.isDerivedFrom("Mesh::Feature"), pudla[k], o.ViewObject.RootNode) for k, lista in obiekty.items() if k in pudla for o in lista if o.ViewObject.Visibility]
    return [q[1:] for q in sorted(widoczne, key=lambda q: q[0])]


def _rzuty(studio, doc, dane, aparat, format_):
    """Trzy rzuty w jednej podziałce i widok z przezroczystą skorupą w wolnym rogu."""
    w = studio.widok_3d
    w.pokaz(doc, dane.plan, ZLOZONA)
    granice = w.granice(w.obiekty(doc))
    pudla = list(granice.values())
    od, do = (tuple(f(q[n][i] for q in pudla) for i in range(3)) for n, f in ((0, min), (1, max)))
    dx, dy, dz = dane.wymiary = tuple(b - a for a, b in zip(od, do))
    szer, wys = FORMATY[format_]
    miejsce_x, miejsce_y = szer - 2 * BRZEG - 60, wys - 2 * BRZEG - TABLICZKA - 62
    dane.skala = skala(max((dx + dy) / miejsce_x, (dz + dy) / miejsce_y))
    for nazwa, (a, b) in {"przod": (dx, dz), "prawo": (dy, dz), "gora": (dx, dy)}.items():
        pw, ph = (a + 4) / dane.skala, (b + 4) / dane.skala
        dane.rzuty[nazwa] = aparat.zrob(nazwa, pudla, int(pw * GESTOSC), int(ph * GESTOSC), b + 4), a, b
    w.pokaz(doc, dane.plan, WNETRZE)
    dane.wnetrze = aparat.zrob("izo", pudla, int(miejsce_x / 2 * GESTOSC), int(miejsce_y / 2 * GESTOSC))


# ------------------------------------------------------------------ papier

class Papier:
    """Malarz pracujący w milimetrach; pismo ma wysokość podaną w mm."""

    def __init__(self, malarz, format_, prostokat):
        self.p, (self.szer, self.wys) = malarz, FORMATY[format_]
        malarz.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.SmoothPixmapTransform | QtGui.QPainter.TextAntialiasing)
        malarz.setViewport(prostokat)
        malarz.setWindow(0, 0, int(self.szer * 100), int(self.wys * 100))

    @staticmethod
    def _r(x, y, szer, wys):
        return QtCore.QRectF(x * 100, y * 100, szer * 100, wys * 100)

    def pismo(self, mm, grube=False):
        f = QtGui.QFont("IBM Plex Sans")
        f.setPixelSize(int(mm * 100))
        f.setWeight(QtGui.QFont.DemiBold if grube else QtGui.QFont.Normal)
        self.p.setFont(f)

    def pioro(self, barwa, mm):
        self.p.setPen(QtGui.QPen(QtGui.QColor(barwa), mm * 100))

    def tekst(self, x, y, szer, wys, tresc, mm=3.0, grube=False, barwa=CZERN, wyrownanie=Qt.AlignLeft | Qt.AlignVCenter):
        self.pismo(mm, grube)
        self.p.setPen(QtGui.QColor(barwa))
        self.p.drawText(self._r(x, y, szer, wys), wyrownanie, tresc)

    def wysokosc_tekstu(self, szer, tresc, mm, grube=False):
        self.pismo(mm, grube)
        return self.p.boundingRect(self._r(0, 0, szer, 1000), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, tresc).height() / 100

    def linia(self, x0, y0, x1, y1, barwa=LINIA, mm=0.2):
        self.pioro(barwa, mm)
        self.p.drawLine(QtCore.QPointF(x0 * 100, y0 * 100), QtCore.QPointF(x1 * 100, y1 * 100))

    def ramka(self, x, y, szer, wys, barwa=CZERN, mm=0.35):
        self.pioro(barwa, mm)
        self.p.setBrush(Qt.NoBrush)
        self.p.drawRect(self._r(x, y, szer, wys))

    def obraz(self, x, y, szer, wys, obraz):
        self.p.drawImage(self._r(x, y, szer, wys), obraz)

    def kolko(self, x, y, r, tresc):
        self.pioro(CZERN, 0.25)
        self.p.setBrush(QtGui.QColor("white"))
        self.p.drawEllipse(self._r(x - r, y - r, 2 * r, 2 * r))
        self.tekst(x - r, y - r, 2 * r, 2 * r, tresc, r * 0.95, True, wyrownanie=Qt.AlignCenter)

    def kropka(self, x, y, r=0.5):
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(QtGui.QColor(CZERN))
        self.p.drawEllipse(self._r(x - r, y - r, 2 * r, 2 * r))

    def wymiar(self, x0, y0, x1, y1, tresc):
        """Linia wymiarowa ze strzałkami i liczbą nad nią; pionowa ma liczbę obróconą."""
        self.linia(x0, y0, x1, y1, CZERN, 0.18)
        pion = abs(x1 - x0) < 0.01
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(QtGui.QColor(CZERN))
        for (x, y), zwrot in (((x0, y0), 1), ((x1, y1), -1)):
            grot = [(0, 0), (2.6 * zwrot, 0.55), (2.6 * zwrot, -0.55)]
            self.p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF((x + (b if pion else a)) * 100, (y + (a if pion else b)) * 100) for a, b in grot]))
        self.p.save()
        self.p.translate((x0 + x1) * 50, (y0 + y1) * 50)
        if pion:
            self.p.rotate(-90)
        self.tekst(-30, -4.6, 60, 4.2, tresc, 3.0, wyrownanie=Qt.AlignCenter)
        self.p.restore()


def strony(dane, format_, wybrane=("rozlozony", "rzuty", "montaz")):
    """[funkcja(papier)] kolejnych arkuszy; opis montażu dzieli się na tyle, ile trzeba."""
    wynik = [lambda q: _arkusz_rozlozony(q, dane, format_)] if "rozlozony" in wybrane else []
    wynik += [lambda q: _arkusz_rzutow(q, dane)] if "rzuty" in wybrane else []
    wynik += [lambda q, a=akapity: _arkusz_montazu(q, a) for akapity in _podziel(_opis_montazu(dane), format_)] if "montaz" in wybrane else []
    return wynik


def rysuj(malarz, prostokat, dane, format_, nr, arkusze):
    papier = Papier(malarz, format_, prostokat)
    malarz.fillRect(malarz.window(), QtGui.QColor("white"))
    papier.ramka(BRZEG, BRZEG, papier.szer - 2 * BRZEG, papier.wys - 2 * BRZEG)
    arkusze[nr](papier)
    _tabliczka(papier, dane, nr + 1, len(arkusze))


def _tabliczka(q, dane, nr, ile):
    y, szer = q.wys - BRZEG - TABLICZKA, q.szer - 2 * BRZEG
    q.linia(BRZEG, y, BRZEG + szer, y, CZERN, 0.35)
    kolumny = ((T("Nazwa"), dane.projekt["nazwa"], 0.40), (T("Wymiary całości"), " × ".join(pl(v) for v in dane.wymiary) + " mm", 0.24),
               (T("Data"), datetime.date.today().isoformat(), 0.12), (T("Program"), f"{NAZWA} {WERSJA}", 0.16), (T("Arkusz"), f"{nr} / {ile}", 0.08))
    x = BRZEG
    for opis, tresc, udzial in kolumny:
        q.tekst(x + 2, y + 1, szer * udzial - 3, 4.5, opis, 2.3, barwa=SZARY)
        q.tekst(x + 2, y + 5.5, szer * udzial - 3, 7, tresc, 3.8 if q.szer > 300 else 3.0, True)
        x += szer * udzial
        if udzial != kolumny[-1][2]:
            q.linia(x, y, x, y + TABLICZKA, CZERN, 0.2)


def _tytul(q, tresc):
    q.tekst(BRZEG + 4, BRZEG + 2, 200, 9, tresc, 5.0, True)


# ------------------------------------------------------------------ arkusze

def _arkusz_rozlozony(q, dane, format_):
    _tytul(q, T("Rysunek złożeniowy"))
    pole, lista = _pole_rozlozone(format_)
    x0, y0, szer, wys = pole.x(), pole.y(), pole.width(), pole.height()
    q.obraz(x0, y0, szer, wys, dane.rozlozony.obraz)
    numery, r = {q_.klucze[0]: q_.numer for q_ in dane.pozycje}, 3.2 if format_ == "A3" else 2.4
    for klucz, (strona, x, (kx, ky)) in dane.numery.items():
        gora = strona == odnosniki.PRZY_GORZE
        px, py, cx, cy = x0 + x * szer, y0 - r if gora else y0 + wys + r, x0 + kx * szer, y0 + (1.0 - ky) * wys
        q.linia(px, py, cx, cy, SZARY, 0.18)
        q.kropka(cx, cy)
        q.kolko(px, py, r, str(numery[klucz]))
    _lista_czesci(q, dane.pozycje, q.szer - BRZEG - lista, BRZEG, lista, q.wys - 2 * BRZEG - TABLICZKA)


def _lista_czesci(q, pozycje, x, y, szer, wys):
    q.linia(x, y, x, y + wys, CZERN, 0.35)
    wiersz = min(6.2, (wys - 8) / max(len(pozycje), 1))
    pismo = min(2.9, wiersz * 0.52)
    kolumny = ((T("Nr"), 0.09), (T("Szt."), 0.09), (T("Nazwa"), 0.60), (T("Materiał"), 0.22))
    a = x
    for opis, udzial in kolumny:
        q.tekst(a + 1.2, y + 1, szer * udzial - 1.5, 6, opis, 2.6, True, SZARY)
        a += szer * udzial
    q.linia(x, y + 7.5, x + szer, y + 7.5, CZERN, 0.25)
    for i, poz in enumerate(pozycje):
        a, gora = x, y + 7.8 + i * wiersz
        for tresc, (_, udzial) in zip((str(poz.numer), str(poz.ile), poz.nazwa, poz.material), kolumny):
            q.pismo(pismo)
            miejsce = szer * udzial - 1.8
            q.tekst(a + 1.2, gora, miejsce, wiersz, q.p.fontMetrics().elidedText(tresc, Qt.ElideRight, int(miejsce * 100)), pismo)
            a += szer * udzial
        q.linia(x, gora + wiersz, x + szer, gora + wiersz, LINIA, 0.1)


def _arkusz_rzutow(q, dane):
    _tytul(q, T("Rzuty i wnętrze"))
    q.tekst(q.szer - BRZEG - 64, BRZEG + 2, 60, 9, z_przecinkami(T("Podziałka 1:{0:g}").format(dane.skala)), 4.0, wyrownanie=Qt.AlignRight | Qt.AlignVCenter)
    (przod, dx, dz), (prawo, dy, _), (gora, _, _) = (dane.rzuty[n] for n in ("przod", "prawo", "gora"))
    m, x0, y0 = 1.0 / dane.skala, BRZEG + 18, BRZEG + 22
    for zdjecie, x, y, a, b in ((przod, x0, y0, dx, dz), (prawo, x0 + dx * m + 26, y0, dy, dz), (gora, x0, y0 + dz * m + 24, dx, dy)):
        q.obraz(x - 2 * m, y - 2 * m, (a + 4) * m, (b + 4) * m, zdjecie.obraz)
    q.wymiar(x0, y0 + dz * m + 7, x0 + dx * m, y0 + dz * m + 7, pl(dx))
    q.wymiar(x0 - 6, y0, x0 - 6, y0 + dz * m, pl(dz))
    q.wymiar(x0 + dx * m + 26, y0 + dz * m + 7, x0 + (dx + dy) * m + 26, y0 + dz * m + 7, pl(dy))
    q.wymiar(x0 - 6, y0 + dz * m + 24, x0 - 6, y0 + (dz + dy) * m + 24, pl(dy))
    for opis, x, y, szer in ((T("Przód"), x0, y0 - 9, dx), (T("Prawy bok"), x0 + dx * m + 26, y0 - 9, dy), (T("Góra"), x0, y0 + dz * m + 15, dx)):
        q.tekst(x, y, max(szer * m, 30), 5, opis, 3.0, barwa=SZARY)
    x, y = x0 + dx * m + 18, y0 + dz * m + 16
    szer, wys = q.szer - BRZEG - 4 - x, q.wys - BRZEG - TABLICZKA - 3 - y
    o = dane.wnetrze.obraz
    m = min(szer / o.width(), wys / o.height())
    q.obraz(x + (szer - o.width() * m) / 2, y + (wys - o.height() * m) / 2, o.width() * m, o.height() * m, o)
    q.tekst(x + 4, y, 60, 5, T("Wnętrze"), 3.0, barwa=SZARY)


def _opis_montazu(dane):
    """[(treść, wielkość pisma, grube, odstęp przed)] jednym ciągiem: najpierw zakupy, potem kroki."""
    akapity = [(T("Do kupienia"), 4.2, True, 0.0)]
    akapity += [(f"{ile} × {nazwa} ({rodzaj})", 3.1, False, 0.6) for nazwa, (ile, rodzaj) in montaz.lista_wkretow(dane.plan).items()]
    akapity += [(z_przecinkami(f"{ile} × {opis}"), 3.1, False, 0.6) for ile, opis in montaz.lista_innych(dane.plan)]
    akapity.append((T("Kolejność montażu"), 4.2, True, 5.0))
    for i, k in enumerate(montaz.kroki(dane.plan), 1):
        akapity.append((f"{i}. {k.tytul}", 3.1, True, 1.6))
        if k.opis:
            akapity.append((k.opis, 2.8, False, 0.3))
    return akapity


def _uklad_kolumn(format_):
    szer, wys = FORMATY[format_]
    ile = 3 if szer > 300 else 2
    return ile, (szer - 2 * BRZEG - 8 - 6 * (ile - 1)) / ile, BRZEG + 14, wys - 2 * BRZEG - TABLICZKA - 18


def _podziel(akapity, format_):
    """[[(kolumna, y, wysokość, akapit)]] kolejnych arkuszy."""
    ile, szer, y0, wys = _uklad_kolumn(format_)
    obraz = QtGui.QImage(10, 10, QtGui.QImage.Format_ARGB32)
    malarz = QtGui.QPainter(obraz)
    papier = Papier(malarz, format_, QtCore.QRect(0, 0, int(FORMATY[format_][0] * 4), int(FORMATY[format_][1] * 4)))
    arkusze, kolumna, y = [[]], 0, 0.0
    for i, (tresc, mm, grube, przed) in enumerate(akapity):
        h = papier.wysokosc_tekstu(szer, tresc, mm, grube) + 0.6
        # Tytuł kroku nie zostaje sam na dole kolumny, z opisem w następnej.
        razem = h + (akapity[i + 1][3] + papier.wysokosc_tekstu(szer, akapity[i + 1][0], akapity[i + 1][1]) + 0.6 if grube and i + 1 < len(akapity) else 0.0)
        if y and y + przed + razem > wys:
            kolumna, y, przed = kolumna + 1, 0.0, 0.0
            if kolumna == ile:
                arkusze.append([])
                kolumna = 0
        y += przed if y else 0.0
        arkusze[-1].append((kolumna, y0 + y, h, (tresc, mm, grube)))
        y += h
    malarz.end()
    return arkusze


def _arkusz_montazu(q, wpisy):
    _tytul(q, T("Zakupy i montaż"))
    ile, szer, _, _ = _uklad_kolumn("A3" if q.szer > 300 else "A4")
    for kolumna, y, h, (tresc, mm, grube) in wpisy:
        q.tekst(BRZEG + 4 + kolumna * (szer + 6), y, szer, h, tresc, mm, grube, wyrownanie=Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap)


# ------------------------------------------------------------------ plik

def zapisz_pdf(dane, format_, wybrane, plik):
    arkusze = strony(dane, format_, wybrane)
    pdf = QtGui.QPdfWriter(plik)
    pdf.setTitle(dane.projekt["nazwa"])
    pdf.setCreator(f"{NAZWA} {WERSJA}")
    pdf.setResolution(300)
    pdf.setPageLayout(QtGui.QPageLayout(QtGui.QPageSize(getattr(QtGui.QPageSize, format_)), QtGui.QPageLayout.Landscape, QtCore.QMarginsF(0, 0, 0, 0)))
    malarz = QtGui.QPainter()
    if not malarz.begin(pdf):
        raise OSError(T("nie udało się zapisać pliku {0}").format(plik))
    try:
        for nr in range(len(arkusze)):
            if nr:
                pdf.newPage()
            rysuj(malarz, QtCore.QRect(0, 0, pdf.width(), pdf.height()), dane, format_, nr, arkusze)
    finally:
        malarz.end()
    return plik


def podglad(dane, format_, wybrane, nr, szer):
    """Obraz jednego arkusza o podanej szerokości w pikselach."""
    arkusze = strony(dane, format_, wybrane)
    a, b = FORMATY[format_]
    obraz = QtGui.QImage(szer, int(szer * b / a), QtGui.QImage.Format_RGB32)
    malarz = QtGui.QPainter(obraz)
    rysuj(malarz, obraz.rect(), dane, format_, min(nr, len(arkusze) - 1), arkusze)
    malarz.end()
    return obraz

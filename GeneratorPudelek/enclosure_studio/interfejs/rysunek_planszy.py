"""Rysunek planszy: siatka, obudowa, elementy, przewody, wymiary i szkic przestrzenny.

Rysunek powstaje w całości z planu konstrukcji, więc słupki, otwory i ścianki
na planszy to te same kształty, z których generator zrobi bryły.
"""

import math

from ..dokument.srodowisko import sciezka_zdjecia
from ..rdzen import biblioteka as bib, pietra
from ..rdzen import przewody as prz
from ..rdzen import wyprowadzenia
from ..rdzen.konstrukcja import prostokat_napisu
from ..rdzen.krawedzie import promien_zewnetrzny
from ..rdzen.ksztalty import DODAJ, GALKI, NA_ZEWNATRZ, OTWOR, odsun_wielokat
from ..rdzen.przestrzen import iloczyn, otoczka
from .kontrolki import ladna_podzialka, pl
from .qt import Qt, QtCore, QtGui, QtWidgets
from .rysunek_galek import RysunekGalek
from .rysunek_radia import RysunekRadia
from .rysunek_rury import WNETRZE, RysunekRury
from .rysunek_szafki import RysunekSzafki
from .widoki import RZUTY, izometria
from enclosure_studio.jezyk import T

P, PF = QtCore.QPointF, QtGui.QPolygonF
LINIAL = 24
WARSTWY = {
    "przewody": (T("Przewody"), True), "serwis": (T("Wtyczki"), True), "strefy": (T("Strefy anten"), True),
    "uszczelki": (T("Uszczelki złączy"), True), "mocowania": (T("Mocowania"), True), "wymiary": (T("Wymiary"), True), "galki": (T("Gałki"), True), "pokrywa": (T("Pokrywa"), False),
}
# W widoku z góry widać w nich dno, wkładkę albo pręt, a nie elektronikę; światła diod rysują się osobno.
NIEPRZELOTOWE = (T("gniazdo szybki"), T("rowek uszczelki szybki"), T("otwór wkręta ramki"), T("komora światła"), T("gniazdo wkładki"), "okienko", T("otwór światłowodu"), T("gniazdo głowy"), T("zwężenie"), "znak")
OTWORY_SZUFLADY = (T("przepust na przewody"), T("wycięcie na palec"), T("otwór na palec"), T("otwór gałki"))
SWIATLO, GUMA = "#FFD24A", "#E08A3C"


class RysunekPlanszy(RysunekRury, RysunekSzafki, RysunekRadia, RysunekGalek, QtWidgets.QWidget):
    """Wyświetla stan sesji; gesty i klawiaturę dodaje klasa Plansza."""

    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl = sesja, styl
        self.rzut, self.nazwa_rzutu, self.tryb = RZUTY["gora"], "gora", "rysunek"
        self.kat_izo = [-35.0, 35.0]
        self.skala, self.srodek = 5.0, [0.0, 0.0]
        self.warstwy = {k: v[1] for k, v in WARSTWY.items()}
        self.gest, self.prowadnice, self.duch, self.mysz = None, [], None, None
        self.dopasuj_po_pokazaniu = True
        self.lico, self.przekroj = False, None      # podgląd faktur i przekrój brył
        self._obrazy, self._podglad_faktur, self._widziane = {}, None, []
        self.setMinimumSize(320, 260)

    # ================================================================ układ ekranu

    def ustaw_widok(self, nazwa):
        self.nazwa_rzutu = nazwa
        self.rzut = izometria(*self.kat_izo) if nazwa == "izo" else RZUTY[nazwa]
        self.dopasuj()

    def na_ekran(self, u, v):
        return P(self.width() / 2 + (u - self.srodek[0]) * self.skala, self.height() / 2 - (v - self.srodek[1]) * self.skala)

    def z_ekranu(self, q):
        return self.srodek[0] + (q.x() - self.width() / 2) / self.skala, self.srodek[1] - (q.y() - self.height() / 2) / self.skala

    def rzutuj(self, p):
        return self.na_ekran(*self.rzut.punkt(p))

    def _naroza_obudowy(self):
        plan = self.sesja.plan_planszy
        x0, y0, x1, y1 = plan.obrys_z_uszami if plan else (-50, -40, 50, 40)
        z0, z1 = plan.zakres_z if plan else (0, 30)
        return [] if self.bez_obudowy else [self.rzut.punkt((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]

    def pilnuj_widoku(self):
        """Obudowa, która urosła poza ekran, sama się na nim mieści; kto przybliżył szczegół, ten zostaje przy nim."""
        naroza = self._naroza_obudowy()
        if self.gest or naroza == self._widziane:
            return
        pole = QtCore.QRectF(self.rect()).adjusted(LINIAL, LINIAL, 0, -LINIAL)      # u góry leży linijka, a na dole wymiar
        bylo_cale = all(pole.contains(self.na_ekran(*n)) for n in self._widziane)
        self._widziane = naroza
        if bylo_cale and not all(pole.contains(self.na_ekran(*n)) for n in naroza):
            self.dopasuj()

    def dopasuj(self):
        self._widziane = self._naroza_obudowy()
        naroza = list(self._widziane)
        naroza += [self.rzut.punkt(n) for ksztalty in self.galki_luzem().values() for k in ksztalty if k.dzialanie == DODAJ for n in k.bryla().naroza()]
        us, vs = [n[0] for n in naroza], [n[1] for n in naroza]
        self.srodek = [(min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2]
        szer, wys = max(max(us) - min(us), 20) + 44, max(max(vs) - min(vs), 20) + 34
        self.skala = max(0.5, min((self.width() - LINIAL) / szer, (self.height() - LINIAL) / wys, 30))
        self.update()

    @property
    def bez_obudowy(self):
        """Projekt samej gałki: pudełko pojawi się dopiero z pierwszym podzespołem."""
        return bool(self.sesja.projekt.get("bez_obudowy") and self.sesja.projekt["galki"])

    def dopasuj_do(self, bryly):
        """Przybliża wskazane bryły, zostawiając wokół nich połowę ich rozmiaru."""
        punkty = [self.rzut.punkt(n) for b in bryly for n in b.naroza()]
        if not punkty:
            return
        us, vs = [q[0] for q in punkty], [q[1] for q in punkty]
        self.srodek = [(min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2]
        szer, wys = max(max(us) - min(us), 8) * 1.5, max(max(vs) - min(vs), 8) * 1.5
        self.skala = max(0.5, min((self.width() - LINIAL) / szer, (self.height() - LINIAL) / wys, 60))
        self.dopasuj_po_pokazaniu = False
        self.update()

    def resizeEvent(self, zdarzenie):
        if self.dopasuj_po_pokazaniu:
            self.dopasuj()
        super().resizeEvent(zdarzenie)

    # ================================================================ rysowanie

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        try:
            self._rysuj(p)
        finally:
            p.end()      # niezamknięty malarz po wyjątku zamyka cały FreeCAD

    def _rysuj(self, p):
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), self.styl["powierzchnia"])
        plan = self.sesja.plan_planszy
        if plan is None:
            self._tekst_srodkowy(p, T("Uzupełnij brakujące wymiary elementów, żeby zobaczyć obudowę."))
            return
        if self.nazwa_rzutu == "izo":
            self._rysuj_izometrie(p, plan)
            return
        self._rysuj_siatke(p)
        if self.bez_obudowy:
            self._rysuj_galki_luzem(p)
            self._rysuj_linialy(p)
            return
        if self.przekroj and self.przekroj.zespol:
            self._rysuj_przekroj(p)
            return
        if plan.szafka:
            (self._rysuj_radio if plan.szafka.radio else self._rysuj_szafke)(p, plan)
            self._rysuj_galki_luzem(p)
            self._rysuj_linialy(p)
            return
        self._rysuj_obudowe(p, plan)
        self._rysuj_konstrukcje(p, plan)
        self._rysuj_warstwowo(p, plan)
        if self.lico and plan.rura:
            self._rysuj_rure_z_zewnatrz(p, plan)
        elif self.lico:
            self._rysuj_lico(p, plan)
        self._rysuj_galki(p, plan)
        self._rysuj_dodatki(p, plan)
        self._rysuj_galki_luzem(p)
        self._rysuj_linialy(p)
        if not plan.umieszczone:
            self._tekst_w_obudowie(p, plan, T("Ta ścianka jest pusta. Przeciągnij na nią gniazdo, pokrętło albo ekran z biblioteki.") if self.sesja.pietro in pietra.PANELE and self.sesja.radiowa else T("Ta szuflada jest pusta. Przeciągnij do niej podzespół z biblioteki.") if self.sesja.pietrowa else T("Przeciągnij podzespół z biblioteki albo kliknij go dwukrotnie."))

    def _rysuj_przekroj(self, p):
        if not self.przekroj.gotowy(self.rzut):
            QtCore.QTimer.singleShot(0, self._policz_przekroj)
        self.przekroj.rysuj(p, self.rzut, self.na_ekran, self.styl)
        if self.warstwy["wymiary"]:
            self._rysuj_wymiary(p, self.przekroj.zespol.plan)
        self._rysuj_linialy(p)

    def _policz_przekroj(self):
        if self.przekroj and self.przekroj.zespol and self.rzut.osie:
            self.przekroj.kontury(self.rzut)
            self.update()

    def _rysuj_lico(self, p, plan):
        """Obudowa widziana z zewnątrz, z reliefem oświetlonym tak jak w miniaturach."""
        from . import podglad_faktury as pf      # wymaga numpy, a bez faktur plansza ma działać i tak
        nazwa = pf.WIDOKI.get(self.nazwa_rzutu)
        if nazwa is None:
            return
        self._podglad_faktur = self._podglad_faktur or pf.PodgladFaktur()
        obraz, (x0, y0, x1, y1) = self._podglad_faktur.lico(plan, nazwa, self.styl.lico)
        if self.rzut.osie == (0, 1):
            self._rysuj_pokrywe(p, plan, dolem=nazwa == "dno")
        else:
            self._rysuj_dobudowki(p, plan, False)
            self._rysuj_bok(p, plan)
        if nazwa == "dno":
            # Widok od dołu jest obrócony o pół obrotu względem układu tej powierzchni.
            obraz, x0, y0, x1, y1 = obraz.mirrored(True, True), -x1, -y1, -x0, -y0
        p.drawImage(QtCore.QRectF(self.na_ekran(x0, y1), self.na_ekran(x1, y0)), obraz)
        if self.rzut.osie != (0, 1):
            self._rysuj_dobudowki(p, plan, True)
            p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
            p.setBrush(self.styl["zaglebienie"])
            for punkty in self._podglad_faktur.otwory(nazwa):
                p.drawPolygon(PF([self.na_ekran(u, v) for u, v in punkty]))
        elif nazwa == "pokrywa":
            self._rysuj_faze_okna(p, plan)
            self._rysuj_ramke_szybki(p, plan)

    def _rysuj_faze_okna(self, p, plan):
        """Skos wokół okna to materiał pokrywy: bez niego wyglądałoby, że widać przez niego płytkę wyświetlacza."""
        for k in plan.ksztalty:
            if k.opis != "faza okna":
                continue
            z, d = self._sciezka_ksztaltu(k).boundingRect(), k.rozszerzenie * self.skala
            w = z.adjusted(d, d, -d, -d)
            boki = ((z.topLeft(), z.topRight(), w.topRight(), w.topLeft(), 150), (z.topLeft(), w.topLeft(), w.bottomLeft(), z.bottomLeft(), 128),
                    (z.topRight(), z.bottomRight(), w.bottomRight(), w.topRight(), 100), (z.bottomLeft(), w.bottomLeft(), w.bottomRight(), z.bottomRight(), 88))
            p.setPen(Qt.NoPen)
            for a, b, c, e, ciemniej in boki:
                p.setBrush(self.styl.lico.darker(ciemniej))
                p.drawPolygon(PF([a, b, c, e]))
            p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
            p.setBrush(Qt.NoBrush)
            p.drawRect(w)

    def _rysuj_bok(self, p, plan):
        """Ścianka z zaokrąglonymi narożami i krawędzią pokrywy; cień na łukach pokazuje, gdzie kończy się płaszczyzna."""
        w, pas, i = plan.wnetrze, plan.p["sciana"], self.rzut.osie[0]
        r = max(plan.r_wew + pas, plan.p["promien"]) * self.skala
        cokol = ((pas + plan.wysieg_scianki, -plan.p["dno"], -plan.p["dno"] + plan.p["cokol_wys"]),) if plan.p["cokol"] else ()
        for d, z0, z1 in ((pas, -plan.p["dno"], w.h - plan.szczelina), *cokol, (plan.pas, w.h, w.h + plan.p["pokrywa"])):
            a = [((w.x0 - d, 0, z) if i == 0 else (0, w.y0 - d, z)) for z in (z0, z1)]
            b = [((w.x1 + d, 0, z) if i == 0 else (0, w.y1 + d, z)) for z in (z0, z1)]
            pole = QtCore.QRectF(self.rzutuj(a[0]), self.rzutuj(b[1])).normalized()
            cien = QtGui.QLinearGradient(pole.topLeft(), pole.topRight())
            t = min(r / max(pole.width(), 1), 0.5)
            jasna, ciemna = self.styl.lico, self.styl.lico.darker(175)
            for polozenie, barwa in ((0, ciemna), (t, jasna), (1 - t, jasna), (1, ciemna)):
                cien.setColorAt(polozenie, barwa)
            p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
            p.setBrush(QtGui.QBrush(cien))
            p.drawRect(pole)

    def _tekst_srodkowy(self, p, tekst):
        p.setPen(self.styl["tekst_drugi"])
        p.setFont(self.styl.pismo(11))
        p.drawText(self.rect().adjusted(40, 40, -40, -40), int(Qt.AlignCenter | Qt.TextWordWrap), tekst)

    def _tekst_w_obudowie(self, p, plan, tekst):
        """Zaproszenie mieści się w pustym wnętrzu, a gdy jest na nie za ciasne, staje pod obudową."""
        x0, y0, x1, y1 = plan.obrys_z_uszami
        z0, z1 = plan.zakres_z
        ramka = self._wielokat([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]).boundingRect()
        grubosc = (plan.p["sciana"] + 2.0) * self.skala + 6
        pole = ramka.adjusted(grubosc, grubosc, -grubosc, -grubosc)
        p.setFont(self.styl.pismo(11))
        potrzeba = p.boundingRect(pole, int(Qt.AlignCenter | Qt.TextWordWrap), tekst)
        if pole.width() < 120 or not pole.adjusted(-1, -1, 1, 1).contains(potrzeba):
            pole = QtCore.QRectF(LINIAL + 20, ramka.bottom() + 44, self.width() - LINIAL - 40, 60)
        p.setPen(self.styl["tekst_drugi"])
        p.drawText(pole, int(Qt.AlignCenter | Qt.TextWordWrap), tekst)

    def _rysuj_siatke(self, p):
        krok = ladna_podzialka(max(self.width(), 1) / self.skala, max(self.width(), 1) / 14)
        u0, v1 = self.z_ekranu(P(0, 0))
        u1, v0 = self.z_ekranu(P(self.width(), self.height()))
        for a0, a1, pionowe in ((u0, u1, True), (v0, v1, False)):
            for n in range(math.floor(a0 / krok), math.ceil(a1 / krok) + 1):
                p.setPen(QtGui.QPen(self.styl["siatka_gruba" if n % 5 == 0 else "siatka"], 1))
                q = self.na_ekran(n * krok, n * krok)
                p.drawLine(P(q.x(), 0), P(q.x(), self.height())) if pionowe else p.drawLine(P(0, q.y()), P(self.width(), q.y()))

    def _wielokat(self, naroza):
        return PF([self.na_ekran(u, v) for u, v in otoczka([self.rzut.punkt(n) for n in naroza])])

    def _wielokat_bryly(self, b):
        return self._wielokat(b.naroza())

    def _sciezka_prostokata(self, od, do, r):
        a, b = self.rzutuj(od), self.rzutuj(do)
        s = QtGui.QPainterPath()
        prom = r * self.skala if self.rzut.osie == (0, 1) else 0
        s.addRoundedRect(QtCore.QRectF(a, b).normalized(), prom, prom)
        return s

    def _rysuj_obudowe(self, p, plan):
        if plan.rura:
            self._rysuj_rure(p, plan)
            return
        w, pas, par = plan.wnetrze, plan.pas, plan.p
        z0, z1 = -par["dno"], w.h + par["pokrywa"]
        zewn = self._sciezka_prostokata((w.x0 - pas, w.y0 - pas, z0), (w.x1 + pas, w.y1 + pas, z1), promien_zewnetrzny(par) + pas - par["sciana"])
        wewn = self._sciezka_prostokata((w.x0, w.y0, 0), (w.x1, w.y1, w.h), plan.r_wew)
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1.2))
        p.setBrush(self.styl["scianka"])
        for k in plan.ksztalty:
            if self._dobudowka(k):
                p.drawPath(self._sciezka_ksztaltu(k))
        p.drawPath(zewn.subtracted(wewn))
        p.fillPath(wewn, self.styl["wnetrze"])
        if self.rzut.osie != (0, 1):
            self._linia_pokrywy(p, plan)

    @staticmethod
    def _dobudowka(k):
        """Kształt wystający poza prosty obrys obudowy: słup, żebro, kołnierz dławika, ramka szybki."""
        return k.dzialanie == DODAJ and (k.opis in NA_ZEWNATRZ or k.opis == "ramka szybki")

    def _rysuj_dobudowki(self, p, plan, blizsze):
        """Dobudówki z przodu (`blizsze`) albo zza oglądanej ścianki; w widoku z góry te na wierzchu pokrywy."""
        lico = self.rzut.glebokosc(self._punkt_lica(plan))
        swoje = [k for k in plan.ksztalty if self._dobudowka(k)]
        przod = {k: max(self.rzut.glebokosc(n) for n in k.bryla().naroza()) for k in swoje}
        for k in sorted((k for k in swoje if (przod[k] > lico + 0.05) == blizsze), key=przod.get):
            p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
            p.setBrush(self.styl.lico.darker(100 if k.rozszerzenie else 108))
            p.drawPath(self._sciezka_ksztaltu(k))

    def _punkt_lica(self, plan):
        """Punkt na powierzchni obudowy zwróconej do widza."""
        w, p, os = plan.wnetrze, plan.p, self.rzut.ku_widzowi
        i = max(range(3), key=lambda n: abs(os[n]))
        kraj = ((w.x0 - p["sciana"], w.x1 + p["sciana"]), (w.y0 - p["sciana"], w.y1 + p["sciana"]), (-p["dno"], w.h + p["pokrywa"]))[i]
        return tuple(kraj[os[i] > 0] if n == i else 0.0 for n in range(3))

    def _rysuj_ramke_szybki(self, p, plan):
        """Ramka zasłania brzeg szybki, więc jej światło wycinamy z zarysu zamiast malować po ekranie."""
        for e in plan.oprawy:
            czesc = [k for k in plan.ksztalty if k.czesc == f"oprawa_{e}"]
            zarys = QtGui.QPainterPath()
            for k in czesc:
                if k.dzialanie == DODAJ:
                    zarys = zarys.united(self._sciezka_ksztaltu(k))
            for k in czesc:
                if k.opis == "światło ramki":
                    zarys = zarys.subtracted(self._sciezka_ksztaltu(k))
            p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
            p.setBrush(self.styl.lico.darker(125))
            p.drawPath(zarys)
            p.setBrush(self.styl.lico.darker(190))
            for k in czesc:
                if k.opis == "zagłębienie łba":
                    p.drawPath(self._sciezka_ksztaltu(k))

    def _linia_pokrywy(self, p, plan):
        w, pas = plan.wnetrze, plan.pas
        p.setPen(QtGui.QPen(self.styl["akcent"], 1, Qt.DashLine))
        i = self.rzut.osie[0]
        a, b = (((w.x0 - pas, 0, w.h), (w.x1 + pas, 0, w.h)) if i == 0 else ((0, w.y0 - pas, w.h), (0, w.y1 + pas, w.h)))
        p.drawLine(self.rzutuj(a), self.rzutuj(b))

    def _sciezka_ksztaltu(self, k):
        """Dokładny zarys kształtu oglądanego wzdłuż jego osi, w innych widokach zarys prostopadłościanu."""
        s = QtGui.QPainterPath()
        os = k.uklad.wektor((0, 0, 1))
        wzdluz = abs(iloczyn(os, self.rzut.ku_widzowi)) > 0.99
        if wzdluz and k.rodzaj in GALKI:
            s.addEllipse(self.rzutuj(k.uklad.punkt((0, 0, 0))), k.dane[0].r * self.skala, k.dane[0].r * self.skala)
            return s
        if wzdluz and k.rodzaj in ("walec", "kopula"):
            x, y, r = k.dane
            s.addEllipse(self.rzutuj(k.uklad.punkt((x, y, 0))), r * self.skala, r * self.skala)
        elif wzdluz and k.rodzaj == "pryzmat":
            zarys = odsun_wielokat(list(k.dane), k.rozszerzenie) if k.rozszerzenie > 0 else k.dane
            # Zarys bywa wklęsły, jak rączka na górze, więc rysujemy go wprost, a nie jego otoczkę.
            s.addPolygon(PF([self.rzutuj(k.uklad.punkt((x, y, 0))) for x, y in zarys]))
        elif wzdluz and k.rodzaj == "pudlo" and k.dane[4] > 0.5 and max(abs(v) for v in k.uklad.wektor((1, 0, 0))) > 0.99:
            x0, y0, x1, y1, r = k.dane
            r += max(k.rozszerzenie, 0.0)
            pole = QtCore.QRectF(self.rzutuj(k.uklad.punkt((x0 - max(k.rozszerzenie, 0.0), y0 - max(k.rozszerzenie, 0.0), 0))), self.rzutuj(k.uklad.punkt((x1 + max(k.rozszerzenie, 0.0), y1 + max(k.rozszerzenie, 0.0), 0)))).normalized()
            s.addRoundedRect(pole, r * self.skala, r * self.skala)
        elif wzdluz and k.rodzaj == "otoczka":
            xa, ya, ra, xb, yb, rb = k.dane
            pkt = [(x + r * math.cos(t * math.pi / 18), y + r * math.sin(t * math.pi / 18)) for x, y, r in ((xa, ya, ra), (xb, yb, rb)) for t in range(36)]
            s.addPolygon(self._wielokat([k.uklad.punkt((x, y, 0)) for x, y in pkt]))
        else:
            s.addPolygon(self._wielokat_bryly(k.bryla()))
        s.closeSubpath()
        return s

    def _rysuj_konstrukcje(self, p, plan):
        if plan.rura:
            if self.warstwy["mocowania"]:
                self._rysuj_wnetrze_rury(p, plan)
            self._rysuj_otwory_rury(p, plan)
            return
        if self.warstwy["mocowania"]:
            for k in plan.ksztalty:
                if k.dzialanie == DODAJ and k.czesc == "korpus" and k.opis not in NA_ZEWNATRZ:
                    p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
                    p.setBrush(self.styl.polprzezroczysta("scianka", 190))
                    p.drawPath(self._sciezka_ksztaltu(k))
        p.setBrush(self.styl["powierzchnia"])
        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
        for k in plan.ksztalty:
            if k.dzialanie == OTWOR and k.czesc == "korpus" and k.opis in ("otwór śruby pokrywy", "otwór ucha"):
                p.drawPath(self._sciezka_ksztaltu(k))
        self._rysuj_otwory_scianek(p, plan)

    def _rysuj_otwory_scianek(self, p, plan):
        """Wycięcia w ściankach przycięte do grubości ścianki, żeby było widać, gdzie przechodzą."""
        w, pas = plan.wnetrze, plan.pas
        zewn = self._sciezka_prostokata((w.x0 - pas, w.y0 - pas, -plan.p["dno"]), (w.x1 + pas, w.y1 + pas, w.h + plan.p["pokrywa"]), 0)
        wewn = self._sciezka_prostokata((w.x0, w.y0, 0), (w.x1, w.y1, w.h), 0)
        p.setPen(QtGui.QPen(self.styl["akcent"], 1))
        p.setBrush(self.styl["powierzchnia"])
        for k in plan.ksztalty:
            if k.dzialanie != OTWOR or k.czesc != "korpus" or (": " not in k.opis and k.opis not in ("szczelina", *OTWORY_SZUFLADY)):
                continue
            os = k.uklad.wektor((0, 0, 1))
            zwrot = iloczyn(os, self.rzut.ku_widzowi)
            if zwrot < -0.99:
                continue        # otwór w ściance po drugiej stronie, niewidoczny z tej strony
            czolowo = zwrot > 0.99
            s = self._sciezka_ksztaltu(k)
            p.drawPath(s if czolowo else s.intersected(zewn.subtracted(wewn)))

    def _od_najdalszego(self, plan):
        return sorted(plan.umieszczone.values(), key=lambda u: max(self.rzut.glebokosc(n) for b in u.sztywne() for n in b.naroza()))

    def _rysuj_warstwowo(self, p, plan):
        """Elementy i przewody od najdalszych do najbliższych, więc wyświetlacz zasłania to, co pod nim."""
        kolejka = [(max(self.rzut.glebokosc(n) for b in u.sztywne() for n in b.naroza()), self._rysuj_element, u) for u in plan.umieszczone.values()]
        for q in plan.projekt["przewody"] if not self.lico else ():
            punkty = prz.trasa(q, plan.umieszczone)
            if punkty:
                glebokosc = sum(self.rzut.glebokosc(a) for a in punkty) / len(punkty)
                kolejka.append((glebokosc, lambda p_, a: self._rysuj_przewod(p_, *a), (q, punkty)))
        # Zaznaczony element idzie na wierzch, żeby było widać, co się przesuwa pod wyświetlaczem.
        zaznaczone = self.sesja.zaznaczenie
        for _, rysuj, co in sorted(kolejka, key=lambda x: (getattr(x[2], "id", None) in zaznaczone, x[0])):
            rysuj(p, co)

    # ---------------------------------------------------------------- element

    def _rysuj_element(self, p, u):
        zaznaczony = u.id in self.sesja.zaznaczenie
        p.save()
        if self.rzut.osie == (0, 1) and u.na_pokrywie and self.nazwa_rzutu == "gora" and not zaznaczony and not self.lico:
            p.setOpacity(0.82)
        if self.warstwy["przewody"] and not self.lico:
            self._rysuj_obwiednie(p, u)
        widoczne = [b for b in u.sztywne() if b.rola != "rezerwa"] or [b for b in u.bryly if b.rola == "na_panelu"]      # tabliczka leży cała przed ścianką
        kolejnosc = sorted(widoczne, key=lambda b: max(self.rzut.glebokosc(n) for n in b.naroza()))
        plytka, zdjecie = u.bryly[0], self._zdjecie(u) if self.tryb == "zdjecie" else None
        for b in kolejnosc:
            self._rysuj_bryle(p, b, b is plytka, zdjecie is not None)
            if b is plytka and zdjecie:
                self._rysuj_zdjecie(p, u, *zdjecie)
        self._rysuj_otwory_plytki(p, u)
        p.restore()
        self._rysuj_ramke(p, u, zaznaczony)

    def _rysuj_bryle(self, p, b, plytka, pod_zdjeciem):
        if b.rola == "rezerwa":
            return      # to miejsce zajmuje obudowa, a jej kształty rysują się osobno
        barwa = QtGui.QColor(b.barwa)
        if self.tryb == "bryla":
            p.setPen(QtGui.QPen(barwa.darker(170), 1))
            p.setBrush(barwa)
        elif pod_zdjeciem and not plytka:
            if b.rola != "przelotowe":
                return
            p.setPen(Qt.NoPen)
            p.setBrush(barwa)
        else:
            jasna = barwa.lightness() < 90 and self.styl.nazwa == "ciemny"
            p.setPen(QtGui.QPen(self.styl["tekst_drugi"] if plytka or jasna else barwa, 1.4 if plytka else 1))
            wypelnienie = QtGui.QColor(barwa)
            wypelnienie.setAlpha(255 if self.lico else 200 if plytka else 90)
            p.setBrush(wypelnienie)
        if b.ksztalt == "walec" and abs(iloczyn(self.rzut.ku_widzowi, b.uklad.wektor(_os(b.os)))) > 0.99:
            srodek = tuple((b.dol[i] + b.gora[i]) / 2 for i in range(3))
            r = min(v for i, v in enumerate(b.wymiary) if i != b.os) / 2 * self.skala
            p.drawEllipse(self.rzutuj(srodek), r, r)
        else:
            p.drawPolygon(self._wielokat_bryly(b))

    def _obraz(self, plik):
        if plik not in self._obrazy:
            self._obrazy[plik] = QtGui.QPixmap(sciezka_zdjecia(plik))
        return self._obrazy[plik]

    def _zdjecie(self, u):
        """(obraz, nakładka) strony płytki zwróconej do widza; None, gdy nie ma takiego zdjęcia."""
        zwrot = iloczyn(u.uklad.wektor((0, 0, 1)), self.rzut.ku_widzowi)
        if abs(zwrot) < 0.99:
            return None
        nakladka = u.postac.definicja.get("nakladki", {}).get("gora" if zwrot > 0 else "dol")
        obraz = self._obraz(nakladka["plik"]) if nakladka else None
        return (obraz, nakladka) if obraz is not None and not obraz.isNull() else None

    def _rysuj_zdjecie(self, p, u, obraz, nakladka):
        """Nakłada wyprostowane zdjęcie na obrys płytki, razem z jej obrotem."""
        (x0, y0), (x1, y1) = nakladka["od"], nakladka["do"]
        cel = PF([self.rzutuj(u.uklad.punkt((x, y, 0))) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))])
        s, w = obraz.width(), obraz.height()
        zrodlo = PF([P(0, 0), P(s, 0), P(s, w), P(0, w)])
        wynik = QtGui.QTransform.quadToQuad(zrodlo, cel)
        t = wynik[1] if isinstance(wynik, tuple) else wynik
        if t is None:
            return
        p.save()
        p.setTransform(t, True)
        p.drawPixmap(0, 0, obraz)
        p.restore()

    def _rysuj_otwory_plytki(self, p, u):
        if abs(iloczyn(u.uklad.wektor((0, 0, 1)), self.rzut.ku_widzowi)) < 0.99 or (self.tryb == "zdjecie" and self._zdjecie(u)):
            return
        p.setPen(QtGui.QPen(self.styl["tekst"], 1))
        p.setBrush(self.styl["powierzchnia"])
        for x, y, d in u.postac.otwory():
            p.drawEllipse(self.rzutuj(u.uklad.punkt((x, y, 0))), d / 2 * self.skala, d / 2 * self.skala)

    def _rysuj_obwiednie(self, p, u):
        for b in u.bryly:
            if b.rola == "przewody":
                p.setPen(QtGui.QPen(self.styl.polprzezroczysta("uwaga", 150), 1, Qt.DotLine))
                p.setBrush(self.styl.polprzezroczysta("uwaga", 26))
                p.drawPolygon(self._wielokat_bryly(b))

    def _rysuj_ramke(self, p, u, zaznaczony):
        poziom = self._poziom_uwag(u.id)
        obrys = self._sylwetka(u)
        if poziom == "blad":
            p.setPen(QtGui.QPen(self.styl["blad"], 2))
            p.setBrush(self.styl.polprzezroczysta("blad", 40))
            p.drawPath(obrys)
        if zaznaczony:
            p.setPen(QtGui.QPen(self.styl["akcent"], 2))
            p.setBrush(Qt.NoBrush)
            p.drawPath(obrys)
        self._podpis_elementu(p, u, obrys.boundingRect(), zaznaczony)

    def _sylwetka(self, u):
        """Suma rzutów wszystkich sztywnych brył, czyli prawdziwy zarys elementu."""
        calosc = QtGui.QPainterPath()
        for b in u.sztywne():
            s = QtGui.QPainterPath()
            s.addPolygon(self._wielokat_bryly(b))
            s.closeSubpath()
            calosc = calosc.united(s)
        return calosc.simplified()

    def _podpis_elementu(self, p, u, ramka, zaznaczony):
        if ramka.width() < 40 or self.lico:
            return
        tekst = u.e["nazwa"] + (T(" · blokada") if any(u.e["blokady"].values()) else "")
        p.setFont(self.styl.pismo(8.5, grube=True))
        m = p.fontMetrics()
        pole = QtCore.QRectF(ramka.left() + 4, ramka.top() + 4, m.horizontalAdvance(tekst) + 10, m.height() + 3)
        p.setPen(Qt.NoPen)
        p.setBrush(self.styl["akcent"] if zaznaczony else self.styl.polprzezroczysta("powierzchnia", 215))
        p.drawRoundedRect(pole, 3, 3)
        p.setPen(self.styl["na_akcencie" if zaznaczony else "tekst"])
        p.drawText(pole, int(Qt.AlignCenter), tekst)

    def _poziom_uwag(self, ident):
        poziomy = {x.poziom for x in self.sesja.raport.uwagi if x.element == ident and x.kod != "niepotwierdzony"}
        return next((q for q in ("blad", "ostrzezenie") if q in poziomy), "")

    # ---------------------------------------------------------------- warstwy

    def _rysuj_dodatki(self, p, plan):
        if self.lico:
            self._rysuj_swiatla(p, plan)
            self._rysuj_napis(p, plan)
            if self.warstwy["wymiary"]:
                self._rysuj_wymiary(p, plan)
            return
        if self.warstwy["pokrywa"] and plan.rura:
            self._rysuj_rure_z_zewnatrz(p, plan)
        elif self.warstwy["pokrywa"] and self.rzut.osie == (0, 1):
            self._rysuj_pokrywe(p, plan)
        if self.warstwy["strefy"]:
            self._rysuj_strefy(p, plan)
        if self.warstwy["uszczelki"]:
            self._rysuj_uszczelki(p, plan)
        if self.warstwy["serwis"]:
            self._rysuj_wtyczki(p, plan)
        self._rysuj_uchwyty_przewodu(p, plan)
        self._rysuj_swiatla(p, plan)
        self._rysuj_napis(p, plan)
        if self.warstwy["wymiary"]:
            self._rysuj_wymiary(p, plan)
        self._rysuj_gest(p)

    def _rysuj_pokrywe(self, p, plan, dolem=False):
        w, pas, czesc = plan.wnetrze, plan.p["sciana"] if dolem else plan.pas, "korpus" if dolem else "pokrywa"
        s = self._sciezka_prostokata((w.x0 - pas, w.y0 - pas, 0), (w.x1 + pas, w.y1 + pas, 0), promien_zewnetrzny(plan.p) + pas - plan.p["sciana"])
        for k in plan.ksztalty:
            # Same trzony: faza ma ten sam zarys, a suma dwóch pokrywających się ścieżek potrafi w Qt zgubić fragment.
            if k.czesc == czesc and k.opis == "ucho śruby" and not k.rozszerzenie:
                s = s.united(self._sciezka_ksztaltu(k)).simplified()
        for k in plan.ksztalty:
            if k.czesc == czesc and k.dzialanie == OTWOR and k.opis.split(": ")[0] not in NIEPRZELOTOWE and (not dolem or k.opis == "otwór ucha"):
                s = s.subtracted(self._sciezka_ksztaltu(k))
        p.setPen(QtGui.QPen(self.styl["tekst"], 1.4))
        p.setBrush(self.styl.polprzezroczysta("scianka", 225))
        p.drawPath(s)

    def _rysuj_swiatla(self, p, plan):
        """Plamy światła i znaki diod na wierzchu pokrywy."""
        if self.nazwa_rzutu != "gora":
            return
        z = plan.wnetrze.h + plan.p["pokrywa"]
        for g in plan.diody:
            x0, y0, x1, y1 = g.obrys
            p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
            p.setBrush(self.styl.lico.darker(130) if g.tryb != "przeswit" else Qt.NoBrush)
            p.drawPath(self._sciezka_prostokata((x0, y0, z), (x1, y1, z), min(x1 - x0, y1 - y0) / 2))
            p.setPen(Qt.NoPen)
            p.setBrush(QtGui.QColor(SWIATLO))
            for a, b, c, d in g.komory:
                p.drawPolygon(self._wielokat([g.uklad.punkt((x, y, 0)) for x, y in ((a, b), (c, b), (c, d), (a, d))]))
        for k in (k for k in plan.ksztalty if k.opis.startswith("znak: ")):
            if k.rodzaj == "tekst":
                self._rysuj_tekst(p, self._wielokat_bryly(k.bryla()).boundingRect(), k.dane[4], k.dane[3], self.styl["tekst_drugi"])
                continue
            pusty = k.rodzaj == "obrecz"      # ramka baterii: zarys grubą kreską zamiast pełnego prostokąta
            p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 0.7 * self.skala) if pusty else Qt.NoPen)
            p.setBrush(Qt.NoBrush if pusty else self.styl["tekst_drugi"])
            p.drawPath(self._sciezka_ksztaltu(k))

    def _rysuj_tekst(self, p, ramka, tekst, wysokosc, barwa, czcionka="plex"):
        f = QtGui.QFont("Saira Stencil One") if czcionka == "szablonowa" else self.styl.pismo(9, grube=True)
        f.setPixelSize(max(4, int(wysokosc * self.skala / 0.7)))
        p.setFont(f)
        p.setPen(barwa)
        p.drawText(ramka.adjusted(-200, -200, 200, 200), int(Qt.AlignCenter), tekst)

    def _rysuj_strefy(self, p, plan):
        for u in plan.umieszczone.values():
            for b in u.strefy:
                p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1, Qt.DashLine))
                p.setBrush(QtGui.QBrush(self.styl.polprzezroczysta("tekst_trzeci", 70), Qt.BDiagPattern))
                p.drawPolygon(self._wielokat_bryly(b))

    def _rysuj_uszczelki(self, p, plan):
        """Części z TPU przy złączach: widać, gdzie leżą, i można je kliknąć, żeby zmienić ich wymiary."""
        barwa = QtGui.QColor(GUMA)
        p.setPen(QtGui.QPen(barwa, 1.2))
        barwa.setAlpha(110)
        p.setBrush(barwa)
        for k in plan.ksztalty:
            if k.dzialanie == DODAJ and k.czesc.startswith(("uszczelka_zlacza", "zatyczka", "klapka", "podkladka")):
                p.drawPolygon(self._wielokat_bryly(k.bryla()))

    def _rysuj_wtyczki(self, p, plan):
        for z in plan.zlacza():
            b = wyprowadzenia.obwiednia_wtyczki(z) if z.otwarte and z.sciana else None
            if b:
                p.setPen(QtGui.QPen(self.styl["akcent"], 1, Qt.DashLine))
                p.setBrush(self.styl.polprzezroczysta("akcent", 22))
                p.drawPolygon(self._wielokat_bryly(b))

    def _rysuj_przewod(self, p, q, punkty):
        zaznaczony = q["id"] in self.sesja.zaznaczenie
        s = QtGui.QPainterPath(self.rzutuj(punkty[0]))
        for a in punkty[1:]:
            s.lineTo(self.rzutuj(a))
        szerokosc = max(q["srednica"] * self.skala, 2)
        for barwa, szer in ((self.styl["akcent"] if zaznaczony else QtGui.QColor("#7A2B26"), szerokosc + (4 if zaznaczony else 2)), (QtGui.QColor("#C9544C"), szerokosc)):
            p.setOpacity(1.0 if zaznaczony else 0.75)
            p.strokePath(s, QtGui.QPen(barwa, szer, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setOpacity(1.0)

    def _rysuj_uchwyty_przewodu(self, p, plan):
        punkty = [a for q in plan.projekt["przewody"] if q["id"] in self.sesja.zaznaczenie for a in q["punkty"]]
        p.setPen(QtGui.QPen(self.styl["akcent"], 2))
        p.setBrush(self.styl["powierzchnia"])
        for a in punkty:
            p.drawEllipse(self.rzutuj(a), 5, 5)

    def _rysuj_napis(self, p, plan):
        b = prostokat_napisu(plan)
        if not b or self.nazwa_rzutu != "gora":
            return
        ramka = self._wielokat_bryly(b).boundingRect()
        zaznaczony = "napis" in self.sesja.zaznaczenie
        p.setPen(QtGui.QPen(self.styl["akcent"] if zaznaczony else self.styl["tekst_trzeci"], 1, Qt.DotLine))
        p.setBrush(Qt.NoBrush)
        p.drawRect(ramka)
        self._rysuj_tekst(p, ramka, plan.p["napis"].strip(), plan.p["napis_wys"], self.styl["akcent"] if zaznaczony else self.styl["tekst_drugi"], plan.p["napis_czcionka"])

    def _rysuj_wymiary(self, p, plan):
        x0, y0, x1, y1 = plan.obrys_z_uszami
        z0, z1 = plan.zakres_z
        z1 += plan.nad_pokrywa
        rogi = [self.rzut.punkt((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        us, vs = [q[0] for q in rogi], [q[1] for q in rogi]
        r = QtCore.QRectF(self.na_ekran(min(us), max(vs)), self.na_ekran(max(us), min(vs)))
        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
        p.setFont(self.styl.pismo(8.5, liczby=True))
        dol, lewo = r.bottom() + 20, r.left() - 20
        for a, b, wartosc, pionowy in ((P(r.left(), dol), P(r.right(), dol), max(us) - min(us), False), (P(lewo, r.bottom()), P(lewo, r.top()), max(vs) - min(vs), True)):
            self._linia_wymiarowa(p, a, b, pl(wartosc), pionowy)

    def _linia_wymiarowa(self, p, a, b, tekst, pionowy):
        p.drawLine(a, b)
        for q in (a, b):
            p.drawLine(q + (P(-4, 0) if pionowy else P(0, -4)), q + (P(4, 0) if pionowy else P(0, 4)))
        p.save()
        p.translate((a + b) / 2)
        if pionowy:
            p.rotate(-90)
        pole = QtCore.QRectF(-30, -17, 60, 15)
        p.drawText(pole, int(Qt.AlignCenter), tekst)
        p.restore()

    def _rysuj_gest(self, p):
        p.setPen(QtGui.QPen(self.styl["akcent"], 1, Qt.DashDotLine))
        for pionowa, a in self.prowadnice:
            q = self.na_ekran(a, a)
            p.drawLine(P(q.x(), 0), P(q.x(), self.height())) if pionowa else p.drawLine(P(0, q.y()), P(self.width(), q.y()))
        if self.gest and self.gest["rodzaj"] == "ramka":
            p.setBrush(self.styl.polprzezroczysta("akcent", 30))
            p.drawRect(QtCore.QRectF(self.gest["od"], self.gest["do"]).normalized())
        if self.duch:
            self._rysuj_ducha(p)

    def _rysuj_ducha(self, p):
        """Obrys elementu przeciąganego z biblioteki."""
        definicja, q = self.duch
        if bib.brakujace(definicja):
            return
        od, do = bib.Postac(definicja).baza()
        s, w = (do[0] - od[0]) * self.skala, (do[1] - od[1]) * self.skala
        p.setPen(QtGui.QPen(self.styl["akcent"], 2, Qt.DashLine))
        p.setBrush(self.styl.polprzezroczysta("akcent", 40))
        p.drawRect(QtCore.QRectF(q.x() - s / 2, q.y() - w / 2, s, w))

    def _rysuj_linialy(self, p):
        p.fillRect(0, 0, self.width(), LINIAL, self.styl["tlo"])
        p.fillRect(0, 0, LINIAL, self.height(), self.styl["tlo"])
        p.setFont(self.styl.pismo(7.5, liczby=True))
        krok = ladna_podzialka(self.width() / self.skala, self.width() / 60)
        u0, v1 = self.z_ekranu(P(LINIAL, LINIAL))
        u1, v0 = self.z_ekranu(P(self.width(), self.height()))
        znak_u = 1 if sum(self.rzut.prawo) > 0 else -1
        znak_v = 1 if sum(self.rzut.gora) > 0 else -1
        for n in range(math.ceil(u0 / krok * 5), math.floor(u1 / krok * 5) + 1):
            self._dzialka(p, n, krok, znak_u, False)
        for n in range(math.ceil(v0 / krok * 5), math.floor(v1 / krok * 5) + 1):
            self._dzialka(p, n, krok, znak_v, True)
        p.fillRect(0, 0, LINIAL, LINIAL, self.styl["tlo"])
        if self.mysz:
            p.setPen(QtGui.QPen(self.styl["akcent"], 1))
            p.drawLine(P(self.mysz.x(), 0), P(self.mysz.x(), LINIAL))
            p.drawLine(P(0, self.mysz.y()), P(LINIAL, self.mysz.y()))

    def _dzialka(self, p, n, krok, znak, pionowa):
        a, glowna = n * krok / 5, n % 5 == 0
        q = self.na_ekran(a, a)
        dl = 10 if glowna else 5
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci" if glowna else "skala"], 1))
        if pionowa:
            p.drawLine(P(LINIAL - dl, q.y()), P(LINIAL, q.y()))
        else:
            p.drawLine(P(q.x(), LINIAL - dl), P(q.x(), LINIAL))
        if not glowna:
            return
        tekst = f"{znak * a:g}"
        p.save()
        if pionowa:
            p.translate(9, q.y())
            p.rotate(-90)
            p.drawText(QtCore.QRectF(-20, -8, 40, 14), int(Qt.AlignCenter), tekst)
        else:
            p.drawText(QtCore.QRectF(q.x() - 20, 0, 40, 14), int(Qt.AlignCenter), tekst)
        p.restore()

    # ---------------------------------------------------------------- szkic 3D

    def _rysuj_izometrie(self, p, plan):
        """Szybki szkic przestrzenny z prostopadłościanów; dokładne bryły pokazuje widok 3D FreeCAD."""
        if plan.szafka:
            self._rysuj_szafke_izo(p, plan)
            self._podpis_izometrii(p)
            return
        w, par = plan.wnetrze, plan.p
        sciany = []
        for u in plan.umieszczone.values():
            for b in u.sztywne():
                sciany += self._sciany_bryly(b, QtGui.QColor(b.barwa), 255)
        if self.warstwy["mocowania"]:
            for k in plan.ksztalty:
                if k.dzialanie == DODAJ and (k.czesc.startswith(WNETRZE) if plan.rura else k.czesc == "korpus"):
                    sciany += self._sciany_bryly(k.bryla(), self.styl["scianka"], 255)
        for q in plan.projekt["przewody"]:
            punkty = prz.trasa(q, plan.umieszczone)
            for b in prz.bryly_trasy(q, punkty) if punkty else []:
                sciany += self._sciany_bryly(b, QtGui.QColor("#D9534A"), 255)
        if plan.rura:
            self._rysuj_sciany(p, sciany)
            self._rysuj_rure_izo(p, plan)
            self._podpis_izometrii(p)
            return
        s = plan.pas
        krawedz = [(w.x0 - s, w.y0 - s), (w.x1 + s, w.y0 - s), (w.x1 + s, w.y1 + s), (w.x0 - s, w.y1 + s)]
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
        p.setBrush(self.styl.polprzezroczysta("scianka", 120))
        p.drawPolygon(PF([self.rzutuj((x, y, -par["dno"])) for x, y in krawedz]))
        self._rysuj_sciany(p, sciany)
        p.setBrush(self.styl.polprzezroczysta("scianka", 28))
        p.setPen(QtGui.QPen(self.styl["akcent"], 1.2))
        for (xa, ya), (xb, yb) in zip(krawedz, krawedz[1:] + krawedz[:1]):
            p.drawPolygon(PF([self.rzutuj(q) for q in ((xa, ya, -par["dno"]), (xb, yb, -par["dno"]), (xb, yb, w.h), (xa, ya, w.h))]))
        self._podpis_izometrii(p)

    @staticmethod
    def _rysuj_sciany(p, sciany):
        for _, wielokat, barwa in sorted(sciany, key=lambda x: x[0]):
            p.setPen(QtGui.QPen(barwa.darker(150), 1))
            p.setBrush(barwa)
            p.drawPolygon(wielokat)

    def _podpis_izometrii(self, p):
        p.setPen(self.styl["tekst_drugi"])
        p.setFont(self.styl.pismo(8.5))
        p.drawText(QtCore.QRectF(12, self.height() - 26, self.width() - 24, 18), int(Qt.AlignLeft), T("Przeciągnij, aby obrócić. Dokładne bryły: „Widok 3D”."))

    def _sciany_bryly(self, b, barwa, alfa):
        """Ściany zwrócone do widza: (głębokość, wielokąt, barwa) ze światłem zależnym od kierunku."""
        n, wynik = b.naroza(), []
        for ids, normalna in ((((0, 1, 3, 2), (-1, 0, 0))), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)),
                              ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))):
            nw = b.uklad.wektor(normalna)
            zwrot = iloczyn(nw, self.rzut.ku_widzowi)
            if zwrot <= 0.01:
                continue
            c = QtGui.QColor(barwa).lighter(int(75 + 25 * zwrot + 35 * max(nw[2], 0)))
            c.setAlpha(alfa)
            pkt = [n[i] for i in ids]
            wynik.append((sum(self.rzut.glebokosc(q) for q in pkt) / 4, PF([self.rzutuj(q) for q in pkt]), c))
        return wynik


def _os(i):
    return tuple(1 if n == i else 0 for n in range(3))

"""Kreator pierwszej obudowy: pięć pytań, automatyczny układ i lista próbników przed pierwszym wydrukiem."""

import time

from ..bryly.probniki import RODZAJE as PROBNIKI
from ..dokument import srodowisko
from ..rdzen import biblioteka as bib
from ..rdzen import faktury, kreator, powierzchnie as pw, projekt as pr, radio_dodatki, radio_gotowe, radio_uchwyty, szafka, uklad_auto, walidacja, konstrukcja
from ..rdzen.podpowiedzi import tekst as podp
from .biblioteka_panel import OknoWymiarow, miniatura
from .kontrolki import Karta, Komunikat, Lista, Wybor, dymek, etykieta, guzik, oproznij, pion, pl, poziom, przewijana
from .okna import wstaw_probnik
from .panel_diod import wiersz
from .panel_obudowy import MATERIALY
from .okno_radiostacji import OknoRadiostacji
from .panel_ukladu import MiniaturaUkladu
from .qt import Qt, QtCore, QtWidgets
from enclosure_studio.jezyk import T

KROKI = (T("Kształt i miejsce"), T("Co będzie w środku"), T("Co wychodzi na zewnątrz"), T("Wygląd"), T("Układ"), T("Przed pierwszym wydrukiem"))
KATEGORIE_RADIA = ("Wyświetlacze", "Elementy sterujące", "Złącza panelowe", "Mikrokontrolery", "Moduły", "Łączność", "Zasilanie", "GNSS / RTK", "Czujniki", "Własne")
KATEGORIE = ("Mikrokontrolery", "GNSS / RTK", "Wyświetlacze", "Czujniki", "Łączność", "Moduły", "Zasilanie", "Własne", "Elementy sterujące")
PORCJA = 0.05                # s liczenia między odświeżeniami okna
ILE_NAJWYZEJ = 9
OPISY_KSZTALTOW = {
    "prostokatna": T("Zwykła obudowa z pokrywą na wkręty."),
    "rurowa": T("Rura ma w środku szufladę na płytki i zakręcane dekielki. Dobra na maszt i pod antenę."),
    "radiowa": T("Profil z szynami na szuflady, z przodu ekran i pokrętła, z tyłu anteny i zasilanie. Obudowa do własnego TRX-a, odbiornika albo wzmacniacza."),
    "szufladowa": T("Jedna obudowa, a w niej do dziesięciu szuflad z płytkami, jedna nad drugą. Całość zamyka pokrywa z przodu, a wyświetlacze i złącza wychodzą przez nią."),
}


class Licznik(Karta):
    """Podzespół z przyciskami − i +, bo kilka takich samych płytek to zwykły przypadek."""

    def __init__(self, d, mapa, ile, zmieniono):
        self.ile, self._zmieniono = ile, zmieniono
        obraz = QtWidgets.QLabel()
        obraz.setPixmap(mapa)
        obraz.setFixedWidth(80)
        self.podpis = etykieta("", "liczba")
        self.podpis.setFixedWidth(22)
        self.podpis.setAlignment(Qt.AlignCenter)
        self.mniej, self.wiecej = guzik("−", lambda: self._zmien(-1), podpowiedz=podp("kreator_mniej")), guzik("+", lambda: self._zmien(1), podpowiedz=podp("kreator_wiecej"))
        for g in (self.mniej, self.wiecej):
            g.setFixedWidth(34)
        opis = pion(etykieta(d["nazwa"], zawijaj=True), etykieta(d["opis"], "trzeci", True), odstep=1)
        uklad = poziom(obraz, opis, self.mniej, self.podpis, self.wiecej, odstep=8)
        uklad.setStretch(1, 1)
        super().__init__(uklad, 6)
        self._pokaz()

    def _zmien(self, o):
        self.ile = min(max(self.ile + o, 0), ILE_NAJWYZEJ)
        self._pokaz()
        self._zmieniono(self.ile)

    def _pokaz(self):
        self.podpis.setText(str(self.ile))
        self.mniej.setEnabled(self.ile > 0)
        self.wiecej.setEnabled(self.ile < ILE_NAJWYZEJ)
        self.zaznacz(self.ile > 0)


class OknoPierwszej(QtWidgets.QDialog):
    def __init__(self, sesja, styl, rodzic):
        super().__init__(rodzic)
        self.sesja, self.styl, self.o, self.numer = sesja, styl, kreator.Odpowiedzi(), 0
        self.projekt, self.wynik, self.szukanie, self.wybrana, self.zle = None, None, None, 0, ""
        self.setWindowTitle(T("Pierwsza obudowa krok po kroku"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(720, 600)
        self.tytul, self.postep = etykieta("", "tytul"), etykieta("", "drugi")
        self.srodek = pion(odstep=10)
        self.wstecz = guzik(T("Wstecz"), lambda: self.pokaz(self.numer - 1), podpowiedz=podp("kreator_wstecz"))
        self.dalej = guzik(T("Dalej"), self._dalej, "glowny", podp("kreator_dalej"))
        self.setLayout(pion(poziom(self.tytul, None, self.postep), przewijana(self.srodek), poziom(guzik(T("Anuluj"), self.reject, podpowiedz=podp("kreator_anuluj")), None, self.wstecz, self.dalej), odstep=10, margines=14))
        self.zegar = QtCore.QTimer(self, interval=0, timeout=self._porcja)
        self.pokaz(0)

    # ---- przechodzenie między krokami

    def pokaz(self, numer):
        self.numer = min(max(numer, 0), len(KROKI) - 1)
        self.zegar.stop()
        self.tytul.setText(KROKI[self.numer])
        self.postep.setText(T("Krok {0} z {1}").format(self.numer + 1, len(KROKI)))
        self.wstecz.setEnabled(self.numer > 0)
        self.dalej.setText(T("Otwórz na planszy") if self.numer == len(KROKI) - 1 else T("Dalej"))
        self._odswiez()

    def _odswiez(self):
        oproznij(self.srodek)
        (self._ksztalt, self._zawartosc, self._wyjscia, self._wyglad, self._uklad, self._druk)[self.numer]()
        self.srodek.addStretch(1)
        self._sprawdz()

    def _sprawdz(self):
        """Dalej wolno iść dopiero wtedy, gdy jest z czym; powód widać w dymku przycisku."""
        gotowe = {1: any(self.o.elementy.values()), 4: self.projekt is not None and self.szukanie is None}.get(self.numer, True)
        self.dalej.setEnabled(gotowe)
        dymek(self.dalej, podp("kreator_dalej") if gotowe else podp("kreator_czekaj"))

    def _dalej(self):
        if self.numer == 1 and not self._uzupelnij_braki():
            return
        if self.numer == len(KROKI) - 1:
            self.accept()
            return
        self.pokaz(self.numer + 1)

    def _uzupelnij_braki(self):
        for typ in [t for t, ile in self.o.elementy.items() if ile]:
            d = self.sesja.biblioteka.podzespoly[typ]
            if not bib.brakujace(d, self.o.wymiary.get(typ)):
                continue
            pytanie = OknoWymiarow(d, self)
            if not pytanie.exec():
                return False
            self.o.wymiary[typ] = pytanie.zmienione()
        return True

    def _ustaw(self, pole, v, odswiez=False):
        setattr(self.o, pole, v)
        if odswiez:
            self._odswiez()

    def _pytanie(self, tresc, opcje, pole, podpowiedz, kolumny=2, odswiez=False):
        w = Wybor(opcje, getattr(self.o, pole), kolumny, podpowiedz=podp(podpowiedz), opis=tresc)
        w.wybrano.connect(lambda v: self._ustaw(pole, v, odswiez))
        self.srodek.addWidget(etykieta(tresc, "drugi"))
        self.srodek.addWidget(w)
        return w

    # ---- kroki

    def _ksztalt(self):
        self.srodek.addWidget(etykieta(T("Odpowiedz na kilka pytań. Program sam dobierze ścianki, śruby i uszczelki, a wszystko zmienisz potem na planszy."), "drugi", True))
        nazwa = dymek(QtWidgets.QLineEdit(self.o.nazwa), podp("nazwa_projektu"))
        nazwa.textChanged.connect(lambda t: self._ustaw("nazwa", t))
        self.srodek.addLayout(wiersz(T("Nazwa obudowy"), nazwa, "nazwa_projektu"))
        self._pytanie(T("Jaki kształt?"), kreator.KSZTALTY, "ksztalt", "ksztalt", odswiez=True)
        self.srodek.addWidget(etykieta(OPISY_KSZTALTOW[self.o.ksztalt], "trzeci", True))
        if self.o.ksztalt == "szufladowa":
            self.o.warunki = "dom"      # szafki nie da się uszczelnić, więc o pracę na dworze nie pytamy
            self._pytanie(T("Którędy pójdą przewody między szufladami?"), szafka.DROGI, "droga", "szafka_przewody", 3)
            return
        if self.o.ksztalt == "radiowa":
            self.srodek.addWidget(guzik(T("Wybierz gotową radiostację z listy…"), self._gotowa_radiostacja, "glowny", podp("gotowe_radiostacje")))
            self.srodek.addWidget(etykieta(T("Albo odpowiedz na pytania i złóż własną:"), "drugi"))
            self._pytanie(T("Co ma być pod spodem?"), radio_dodatki.PODPORY, "podpora", "radio_podpora")
            self._pytanie(T("Za co będziesz ją nosić?"), radio_uchwyty.W_LISCIE, "uchwyt", "radio_uchwyt", 1)
            self._pytanie(T("Rączki z przodu, jak w szafie rack?"), radio_uchwyty.RACZKI, "raczki", "radio_raczki", 3)
            self._pytanie(T("Otwory z gwintem na bokach?"), radio_dodatki.BOKI, "boki", "radio_boki", 5)
        self._pytanie(T("Gdzie będzie pracować?"), {k: v[0] for k, v in kreator.WARUNKI.items()}, "warunki", "kreator_warunki", 3, odswiez=True)
        self.srodek.addWidget(etykieta(kreator.WARUNKI[self.o.warunki][1] + ("" if self.o.warunki == "dom" else T(" Szczelność sprawdź próbą wodną, zanim zostawisz elektronikę na deszczu.")), "trzeci", True))

    def _gotowa_radiostacja(self):
        """Gotowa ma już układ i wyposażenie, więc reszta pytań jest niepotrzebna."""
        okno = OknoRadiostacji(self.sesja, self.styl, self)
        okno.zostaw.setVisible(False)
        if okno.exec() and okno.wybrana:
            self.projekt = radio_gotowe.nowa(okno.wybrana, self.sesja.biblioteka, self.sesja.nowy_projekt(), okno.scianki.currentData())
            self.accept()

    def _zawartosc(self):
        self.srodek.addWidget(etykieta(T("Wybierz płytki i inne elementy. Plusem dodasz więcej sztuk."), "drugi", True))
        if self.o.ksztalt == "radiowa":
            self.srodek.addWidget(guzik(T("Wstaw przykładowy zestaw TRX"), self._przyklad_trx, podpowiedz=podp("kreator_trx")))
        znane = KATEGORIE_RADIA if self.o.ksztalt == "radiowa" else KATEGORIE
        kategorie = self.sesja.biblioteka.kategorie()
        for kategoria in sorted(kategorie, key=lambda k: znane.index(k) if k in znane else len(znane)):
            podzespoly = [d for d in kategorie[kategoria] if d["kategoria"] in znane and d["id"] != "plytka_wlasna"]
            if not podzespoly:
                continue
            self.srodek.addWidget(etykieta(T(kategoria), "drugi"))
            for d in podzespoly:
                mapa = miniatura(d, self.styl).scaled(76, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.srodek.addWidget(Licznik(d, mapa, self.o.elementy.get(d["id"], 0), lambda ile, t=d["id"]: self._ile(t, ile)))
        self.srodek.addWidget(etykieta(T("Nie ma tu Twojej płytki? Zrób ją ze zdjęcia, wystarczy kilka wymiarów."), "drugi", True))
        self.srodek.addWidget(guzik(T("Nowy podzespół ze zdjęcia…"), self._ze_zdjecia, podpowiedz=podp("nowy_ze_zdjecia")))

    def _przyklad_trx(self):
        self.o.elementy = dict(kreator.PRZYKLAD_TRX)
        self._odswiez()

    def _ile(self, typ, ile):
        self.o.elementy[typ] = ile
        self._sprawdz()

    def _ze_zdjecia(self):
        from .okno_karty import OknoKarty
        okno = OknoKarty(self.sesja.biblioteka, self.styl, self)
        if okno.exec() and okno.zapisany:
            self.o.elementy[okno.zapisany["id"]] = 1
            self._odswiez()

    def _wyjscia(self):
        if self.o.ksztalt == "radiowa":
            self.srodek.addWidget(etykieta(T("Gniazda antenowe, zasilanie i głośnik wybrałeś krok wcześniej. Trafią na tył i na górę, a ekran i pokrętła na przód. Każdy element przeniesiesz potem na inną ściankę."), "drugi", True))
            return
        b, sma = self.sesja.biblioteka, kreator.ma(self.sesja.biblioteka, self.o, kreator.jest_sma)
        if kreator.ma(b, self.o, kreator.jest_usb):
            self._pytanie(T("Gniazdo USB płytki"), kreator.USB, "usb", "kreator_usb")
        anteny = {k: v for k, v in kreator.ANTENA.items() if sma or k != "plytka"}
        if self.o.antena not in anteny:
            self.o.antena = "brak"
        self._pytanie(T("Antena"), anteny, "antena", "kreator_antena")
        self._pytanie(T("Przewód wchodzący do środka, np. zasilanie"), kreator.PRZEWOD, "przewod", "kreator_przewod")
        for warunek, pole, tresc in ((kreator.jest_przycisk, "przyciski", T("Przyciski płytki (BOOT, RST) dostępne bez otwierania")), (kreator.jest_dioda, "diody", T("Diody płytki widoczne przez pokrywę"))):
            if kreator.ma(b, self.o, warunek) and self.o.ksztalt == "prostokatna":
                c = dymek(QtWidgets.QCheckBox(tresc), podp(f"kreator_{pole}"))
                c.setChecked(getattr(self.o, pole))
                c.toggled.connect(lambda v, n=pole: self._ustaw(n, bool(v)))
                self.srodek.addWidget(c)

    def _wyglad(self):
        if self.o.ksztalt != "szufladowa":      # czoła szuflad mają własne numery i nazwy
            napis = dymek(QtWidgets.QLineEdit(self.o.napis), podp("napis"))
            napis.setPlaceholderText(T("Zostaw puste, jeśli nie chcesz napisu"))
            napis.textChanged.connect(lambda t: self._ustaw("napis", t))
            self.srodek.addLayout(wiersz(T("Napis"), napis, "napis"))
        if self.o.ksztalt == "prostokatna":
            wzor = Lista({pw.GLADKA: T("Gładkie"), **{k: w.nazwa for k, w in faktury.WZORY.items()}}, self.o.faktura)
            wzor.wybrano.connect(lambda v: self._ustaw("faktura", v))
            self.srodek.addLayout(wiersz(T("Ścianki"), wzor, "prosty_faktura"))
        material = Lista(MATERIALY, self.o.material)
        material.wybrano.connect(lambda v: self._ustaw("material", v))
        self.srodek.addLayout(wiersz(T("Materiał obudowy"), material, "material"))
        self.srodek.addWidget(etykieta(T("Na słońcu i w samochodzie PLA mięknie. Na dwór lepszy jest PETG, a najlepiej słońce znosi ASA."), "trzeci", True))

    # ---- układ

    def _uklad(self):
        self.pasek = QtWidgets.QProgressBar()
        self.srodek.addWidget(self.pasek)
        self.opis_ukladu = pion(odstep=8)
        self.srodek.addLayout(self.opis_ukladu)
        self.projekt, self.wybrana, self.zle = None, 0, ""
        surowy = kreator.zbuduj(self.o, self.sesja.biblioteka, {k: v for k, v in srodowisko.domyslne_parametry().items() if k in pr.PARAMETRY})
        self.wynik = uklad_auto.Wynik()
        if self.o.ksztalt != "prostokatna":
            self._gotowe(surowy)
            return
        self.surowy, self.szukanie = surowy, kreator.szukanie(surowy, self.wynik)
        self.zegar.start()

    def _porcja(self):
        """Liczy krótkimi porcjami, żeby okno odpowiadało i dało się wrócić do poprzedniego kroku."""
        koniec = time.monotonic() + PORCJA
        try:
            while time.monotonic() < koniec:
                krok = next(self.szukanie)
                self.pasek.setValue(int(100 * krok.ulamek))
        except StopIteration:
            self._gotowe(self.wynik.propozycje[0].projekt if self.wynik.propozycje else None)
        except (uklad_auto.BrakRozwiazania, ValueError) as blad:
            self.zle = str(blad)
            self._gotowe(None)

    def _gotowe(self, projekt):
        self.zegar.stop()
        self.szukanie = None
        self.pasek.setVisible(False)
        self._przyjmij(projekt)
        self._sprawdz()

    def _przyjmij(self, projekt):
        """Wybrana propozycja razem ze zmianami parametrów, których wymaga, np. śrubami przeniesionymi na zewnątrz."""
        self.projekt = projekt
        oproznij(self.opis_ukladu)
        if projekt is None:
            self.opis_ukladu.addWidget(Komunikat(self.styl, "blad", T("Program nie znalazł układu: {0}. Wróć i zmień wybór.").format(self.zle or T('elementy się nie mieszczą'))))
            return
        if self.wynik.propozycje:
            projekt["parametry"].update(self.wynik.propozycje[self.wybrana].zmiany)
        plan = konstrukcja.zbuduj(projekt)
        raport = walidacja.sprawdz(plan)
        rysunek = MiniaturaUkladu(plan, self.styl)
        rysunek.setFixedSize(300, 220)
        prawa = pion(etykieta(" × ".join(pl(v) for v in plan.gabaryty) + " mm", "liczba"), etykieta(T("Płytki i złącza: {0}").format(len(projekt['elementy'])), "drugi"), odstep=6)
        if raport.bledy:
            prawa.addWidget(Komunikat(self.styl, "blad", T("Do poprawienia na planszy: {0}. {1}.").format(len(raport.bledy), raport.bledy[0].tresc)))
        else:
            wazne = [u for u in raport.ostrzezenia if u.kod != "niepotwierdzony"]
            prawa.addWidget(Komunikat(self.styl, "ostrzezenie" if wazne else "gotowe", T("Bez błędów, uwagi: {0}. Zobaczysz je w zakładce Kontrola.").format(len(wazne)) if wazne else T("Wszystko się mieści, bez błędów.")))
        if len(self.wynik.propozycje) > 1:
            prawa.addWidget(guzik(T("Pokaż inny układ ({0} z {1})").format(self.wybrana + 1, len(self.wynik.propozycje)), self._inny, podpowiedz=podp("kreator_inny")))
        prawa.addStretch(1)
        self.opis_ukladu.addLayout(poziom(rysunek, prawa, odstep=12))

    def _inny(self):
        self.wybrana = (self.wybrana + 1) % len(self.wynik.propozycje)
        self._przyjmij(self.wynik.propozycje[self.wybrana].projekt)

    # ---- druk

    def _druk(self):
        self.srodek.addWidget(etykieta(T("Każda drukarka robi otwory trochę inaczej. Kilka małych próbników zajmie mniej czasu niż źle wydrukowana obudowa."), "drugi", True))
        self.stan_probnikow = pion(odstep=4)
        for rodzaj, po_co in kreator.probniki(self.projekt):
            g = guzik(T("Dodaj próbnik"), lambda r=rodzaj: self._probnik(r), podpowiedz=podp("probnik"))
            uklad = poziom(pion(etykieta(PROBNIKI[rodzaj], zawijaj=True), etykieta(po_co, "trzeci", True), odstep=1), g)
            uklad.setStretch(0, 1)
            self.srodek.addWidget(Karta(uklad, 8))
        self.srodek.addLayout(self.stan_probnikow)
        self.srodek.addWidget(etykieta(T("Gdy coś wyjdzie za ciasno albo za luźno, otwórz Narzędzia, a w nich „Poprawki z wydruku”. Potem na planszy naciśnij „Przelicz bryły” i „Eksport”."), "drugi", True))

    def _probnik(self, rodzaj):
        oproznij(self.stan_probnikow)
        try:
            wstaw_probnik(rodzaj, self.projekt)
        except (RuntimeError, ValueError) as blad:
            self.stan_probnikow.addWidget(Komunikat(self.styl, "blad", str(blad)))
            return
        self.stan_probnikow.addWidget(Komunikat(self.styl, "gotowe", T("Dodano do dokumentu „Próbniki”: {0}.").format(PROBNIKI[rodzaj])))

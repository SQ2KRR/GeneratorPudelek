"""Ustawienia radiostacji, wspólne dla trybu prostego i zaawansowanego."""

from ..rdzen import biblioteka as bib, drukarka, pietra, radio_dodatki, radio_tloczenia, radio_uchwyty, szuflada, uklad_radia
from ..rdzen.podpowiedzi import NAZWY, tekst as podp
from .kontrolki import Komunikat, Lista, Sekcja, etykieta, guzik, oproznij, pion, pl, poziom
from .panel_diod import wiersz
from .panel_szafki import UstawieniaSzuflad, wybor_liczby
from .pole_drukarki import PoleDrukarki
from .qt import QtWidgets
from enclosure_studio.jezyk import T

NAROZA = {"okragle": T("Uszy śrub"), "kolnierz": T("Pełny kołnierz"), "pancerne": T("Słupy śrub")}
ILE_OTWOROW = {"1": T("Jeden na bok"), "2": T("Dwa na bok")}
Z_NOZKAMI = ("skladana", "nozki", "klejone")


def _pasek(*wiersze):
    """Wiersze w jednym widżecie, żeby dało się je razem schować."""
    w = QtWidgets.QWidget()
    w.setLayout(pion(*wiersze, odstep=6))
    return w


def _ile_otworow(strona):
    w = Lista(ILE_OTWOROW, str(strona.p["radio_boki_ile"]), podp("radio_boki_ile"), T("Liczba otworów na boku"))
    w.wybrano.connect(lambda v: strona.sesja.zmien(lambda p: p["parametry"].update(radio_boki_ile=int(v))))
    return w


def _z_uchwytem(strona, nazwa, opcje):
    """Uchwyt i otwory zależą od siebie: pałąk bez śrub nie ma się na czym trzymać."""
    w = Lista(opcje, strona.p[nazwa], podp(nazwa), NAZWY.get(nazwa, ""))
    w.wybrano.connect(lambda v: strona.sesja.zmien(lambda p: radio_uchwyty.wybierz(p["parametry"], nazwa, v)))
    strona.wybory[nazwa] = w
    return w


def rozklad(sesja):
    yield guzik(T("Rozłóż wszystko od nowa"), lambda: sesja.rozloz_radio(), podpowiedz=podp("rozloz_radio"))
    yield guzik(T("Ułóż tylko tę ściankę"), lambda: sesja.rozloz_radio(sesja.pietro) if sesja.pietro in pietra.PANELE else sesja.ustaw_pietro_w_rzedzie("bez_zmian"), podpowiedz=podp("rozloz_panel"))


class Sztuki(QtWidgets.QWidget):
    """Dwie listy w jednym wierszu: ile albo gdzie, a obok rozmiar z biblioteki."""

    def __init__(self, strona, typ, opcje, klucz, opis, zmiana, stan):
        super().__init__()
        self.sesja, self.typ, self.stan, self._zmiana = strona.sesja, typ, stan, zmiana
        definicja = self.sesja.biblioteka.podzespoly[typ]
        self.wybor = Lista(opcje, None, podp(klucz), opis)
        self.rozmiar = Lista({w["nazwa"]: w["nazwa"] for w in definicja["warianty"]}, definicja["wariant"], podp(f"{klucz}_rozmiar"), T("Rozmiar"))
        for w in (self.wybor, self.rozmiar):
            w.wybrano.connect(lambda _: self._zmien())
        self.setLayout(poziom(self.wybor, self.rozmiar, odstep=6))

    def _zmien(self):
        sciana, ile = self._zmiana(self.wybor.currentData())
        self.sesja.ustaw_sztuki(self.typ, sciana, ile, self.rozmiar.currentData())

    def odswiez(self):
        moje = [e for e in self.sesja.projekt["elementy"] if e["typ"] == self.typ]
        self.wybor.ustaw(self.stan(self.sesja.projekt, moje))
        self.rozmiar.setEnabled(bool(moje))
        if moje:
            self.rozmiar.ustaw(bib.wariant(self.sesja.projekt["definicje"][self.typ], moje[0])["nazwa"])


GLOSNIK_GDZIE = {"brak": T("Brak"), "gora": T("Na górze"), "przod": T("Z przodu"), "inny": T("Gdzie indziej")}
WENTYLATORY = {"0": T("Brak"), "1": T("Jeden"), "2": T("Dwa"), "3": T("Trzy"), "4": T("Cztery")}


def _glosnik(strona):
    gdzie = lambda projekt, moje: "brak" if not moje else pietra.pietro(projekt, moje[0]) if pietra.pietro(projekt, moje[0]) in GLOSNIK_GDZIE else "inny"
    return Sztuki(strona, uklad_radia.GLOSNIK, GLOSNIK_GDZIE, "radio_glosnik", T("Głośnik"), lambda v: ("gora" if v in ("brak", "inny") else v, 0 if v == "brak" else 1), gdzie)


def _wentylatory(strona):
    return Sztuki(strona, uklad_radia.WENTYLATOR, WENTYLATORY, "radio_wentylatory", T("Wentylatory z tyłu"), lambda v: ("tyl", int(v)), lambda _, moje: str(min(len(moje), 4)))


def _szczeliny(strona):
    w = strona.wybory["radio_wentylacja"] = Lista(radio_dodatki.WENTYLACJA, strona.p["radio_wentylacja"], podp("radio_wentylacja"), T("Szczeliny"))
    w.wybrano.connect(lambda v: strona.sesja.zmien(lambda p: uklad_radia.wybierz_wentylacje(p, v)))
    return w


class UstawieniaRadia(QtWidgets.QWidget):
    """Najważniejsze wybory: na czym stoi, co ma po bokach i ile szuflad mieści w środku."""

    def __init__(self, strona, pelne):
        super().__init__()
        self.strona, self.sesja, self.pelne = strona, strona.sesja, pelne
        self.liczba, self.wynik, self.ile = wybor_liczby(strona), pion(odstep=4), _ile_otworow(strona)
        self.drukarka = PoleDrukarki(strona.styl, strona.p)
        self.drukarka.zmieniono.connect(lambda nowe: self.sesja.zmien(lambda p: p["parametry"].update(nowe)))
        uklad = pion(etykieta(T("Przód to ekran i pokrętła, tył to anteny i zasilanie. Ścianki wybierasz nad planszą."), "trzeci", True),
                     etykieta(T("Szuflady w środku"), "drugi"), self.liczba, strona.pstryczek("radio_samouklad", T("Układaj wszystko sam po każdej zmianie")), wiersz(T("Twoja drukarka"), self.drukarka, "drukarka"), strona.pstryczek("radio_podzial", T("Dziel szeroką obudowę na kawałki")), *rozklad(self.sesja),
                     wiersz(T("Pod spodem"), strona.lista("radio_podpora", radio_dodatki.PODPORY), "radio_podpora"),
                     wiersz(T("Uchwyt do noszenia"), _z_uchwytem(strona, "radio_uchwyt", radio_uchwyty.W_LISCIE), "radio_uchwyt"), odstep=6)
        self.przy_palaku = _pasek(wiersz(T("Pokaż pałąk"), strona.lista("radio_palak_pozycja", radio_uchwyty.POZYCJE), "radio_palak_pozycja"))
        self.przy_dwoch = _pasek(wiersz(T("Ile otworów"), self.ile, "radio_boki_ile"))
        self.przy_otworach = _pasek(wiersz(T("Gwint"), strona.lista("radio_boki_sposob", radio_dodatki.SPOSOBY), "radio_boki_sposob"), self.przy_dwoch)
        self.glosnik, self.wentylatory = _glosnik(strona), _wentylatory(strona)
        uklad.addWidget(_pasek(wiersz(T("Głośnik"), self.glosnik, "radio_glosnik"), wiersz(T("Wentylatory 12 V z tyłu"), self.wentylatory, "radio_wentylatory"),
                               *(() if pelne else (wiersz(T("Szczeliny"), _szczeliny(strona), "radio_wentylacja"),))))
        self.przewiew = Komunikat(strona.styl, "informacja", T("Ta radiostacja nie jest szczelna, bo przechodzi przez nią powietrze."))
        uklad.addWidget(self.przewiew)
        self.przy_tloczeniach = _pasek(wiersz(T("Gdzie"), strona.lista("radio_tloczenia_gdzie", radio_tloczenia.GDZIE), "radio_tloczenia_gdzie"))
        for w in (self.przy_palaku, _pasek(wiersz(T("Tłoczenia ścianek"), strona.lista("radio_tloczenia", radio_tloczenia.RODZAJE), "radio_tloczenia"), self.przy_tloczeniach,
                                           *(() if pelne else (wiersz(T("Brzeg paneli"), strona.lista("naroza", NAROZA), "naroza"),)),
                                           wiersz(T("Przed panelem"), strona.lista("radio_raczki", radio_uchwyty.RACZKI), "radio_raczki"),
                                           wiersz(T("Otwory na bokach"), _z_uchwytem(strona, "radio_boki", radio_dodatki.BOKI), "radio_boki")), self.przy_otworach):
            uklad.addWidget(w)
        uklad.addLayout(self.wynik)
        self.setLayout(uklad)

    def odswiez(self):
        p = self.strona.p
        self.setVisible(self.sesja.radiowa)
        self.liczba.ustaw(str(pietra.ile(self.sesja.projekt)))
        self.ile.ustaw(str(p["radio_boki_ile"]))
        self.drukarka.ustaw(p)
        self.glosnik.odswiez()
        self.wentylatory.odswiez()
        self.przewiew.setVisible(not p["uszczelnienie"] and (p["radio_wentylacja"] != "brak" or self.wentylatory.wybor.currentData() != "0"))
        self.przy_otworach.setVisible(p["radio_boki"] != "brak")
        uchwyty = self.strona.wybory["radio_uchwyt"]
        if uchwyty.findData(p["radio_uchwyt"]) < 0:
            uchwyty.addItem(radio_uchwyty.UCHWYTY[p["radio_uchwyt"]], p["radio_uchwyt"])      # starszy projekt pokazuje swoją rączkę na górze
        uchwyty.ustaw(p["radio_uchwyt"])
        self.przy_palaku.setVisible(p["radio_uchwyt"] == "palak")
        self.przy_dwoch.setVisible(p["radio_uchwyt"] != "palak")
        self.przy_tloczeniach.setVisible(p["radio_tloczenia"] != "brak")
        oproznij(self.wynik)
        calosc = self.sesja.calosc
        if calosc and calosc.szafka and calosc.szafka.radio:
            w = calosc.szafka
            self.wynik.addWidget(Komunikat(self.strona.styl, "informacja", T("Radiostacja {0} mm. Wnętrze profilu ma {1} × {2} × {3} mm.").format(" × ".join(pl(v) for v in calosc.gabaryty), pl(w.w), pl(w.h), pl(w.dl)) + (" " + drukarka.opis_podzialu(calosc) if p["radio_podzial"] else "")))


class SekcjeRadia:
    """Dokładne ustawienia dla trybu zaawansowanego."""

    def __init__(self, strona):
        self.strona = strona
        self.szuflady = s = UstawieniaSzuflad(strona, True)
        self.pret = _pasek(wiersz(T("Stal w rękojeści"), strona.lista("radio_palak_pret", radio_uchwyty.PRETY), "radio_palak_pret"))
        self.budowa = _pasek(wiersz(T("Druk pałąka"), strona.lista("radio_palak_budowa", radio_uchwyty.BUDOWY_PALAKA), "radio_palak_budowa"))
        self.sekcje = [
            Sekcja(T("Panele i miejsce za nimi")).dodaj(strona.pole("radio_panel_przod"), strona.pole("radio_panel_tyl"), strona.pole("radio_zapas")),
            Sekcja(T("Nóżki i podpórka")).dodaj(strona.pole("radio_podpora_kat"), strona.pole("radio_nozka_wys"), strona.pole("radio_nozka_sr")),
            Sekcja(T("Uchwyty do noszenia")).dodaj(
                strona.pole("radio_masa"), strona.pole("radio_palak_sr"), strona.pole("radio_palak_gr"), strona.pole("radio_luz_zebow"),
                self.pret, self.budowa, strona.pole("radio_raczki_sr"), strona.pole("radio_raczki_wysieg")),
            Sekcja(T("Położenie otworów na bokach")).dodaj(strona.pole("radio_boki_rozstaw"), strona.pole("radio_boki_od_przodu", suwak=False), strona.pole("radio_boki_wys", suwak=False)),
            Sekcja(T("Tłoczenia ścianek")).dodaj(strona.pole("radio_tloczenia_szer"), strona.pole("radio_tloczenia_wys")),
            Sekcja(T("Szuflady radiostacji"), False).dodaj(
                s.zakres, s.opis_nazwy, s.nazwa, s.pole("pietro_wys", suwak=False), s.pole("pietro_bok_wys", suwak=False), s.pole("pietro_scianka"), s.pole("pietro_dno_gr"),
                etykieta(T("Dno"), "drugi"), s.wybor("pietro_dno", szuflada.DNA), s.wspolne),
        ]

    def odswiez(self):
        p, widac = self.strona.p, self.strona.sesja.radiowa
        for s in self.sekcje:
            s.setVisible(widac)
        self.sekcje[1].setVisible(widac and p["radio_podpora"] in Z_NOZKAMI)
        palak, raczki = p["radio_uchwyt"] == "palak", p["radio_raczki"] != "brak"
        self.sekcje[2].setVisible(widac and (palak or raczki))
        self.sekcje[3].setVisible(widac and p["radio_boki"] != "brak")
        self.sekcje[4].setVisible(widac and p["radio_tloczenia"] != "brak")
        self.pret.setVisible(palak)
        self.budowa.setVisible(palak)
        for pole, potrzebne in (("radio_masa", palak), ("radio_palak_sr", palak), ("radio_palak_gr", palak), ("radio_luz_zebow", palak), ("radio_raczki_sr", raczki and p["radio_raczki"] != "oslony"), ("radio_raczki_wysieg", raczki)):
            self.strona.pola[pole].setVisible(potrzebne)
        if widac and self.strona.sesja.pietro not in pietra.PANELE:
            self.szuflady.odswiez()
        self.szuflady.zakres.setVisible(self.strona.sesja.pietro not in pietra.PANELE)
        self.strona.pola["radio_podpora_kat"].setVisible(p["radio_podpora"] == "skladana")
        self.strona.pola["radio_nozka_wys"].setVisible(p["radio_podpora"] != "klejone")
        self.strona.pola["radio_boki_rozstaw"].setVisible(p["radio_boki_ile"] == 2 and not palak)


def ulozenie(sesja):
    """Strona „Układ” dla radiostacji."""
    return Sekcja(T("Układ radiostacji")).dodaj(
        etykieta(T("Ekran staje z lewej, duża gałka z prawej, a małe pokrętła pod nią. Złącza trafiają na tył, głośnik na górę, a płytki na szuflady."), "drugi", True), *rozklad(sesja),
        etykieta(T("Zablokowane elementy zostają na miejscu. Położenie zmienisz też myszą: zero planszy to środek ścianki."), "trzeci", True))

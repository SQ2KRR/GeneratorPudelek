"""Zakładka „Element”: położenie, montaż, złącza, blokady i wymiary zaznaczonego podzespołu."""

import os

from ..dokument import eksport, srodowisko
from ..rdzen import biblioteka as bib
from ..rdzen import bieznik, galka, galki, gniazdo_anteny, klapka, kratka, mocowania, na_wprost, obejma, pietra, projekt as pr, przewody, przycisk, uklad_pieter, tabliczka, uklad_radia, uszczelka_zlacza, uszczelki_otworow, zasilanie, zlacze_studio
from ..rdzen.podpowiedzi import tekst as podp
from ..rdzen.rura_wnetrze import NIEDOSTEPNE
from ..rdzen.przestrzen import NAZWY_POSTAW, NAZWY_SCIAN
from ..rdzen.wnetrze import BOCZNE
from ..rdzen.wkrety import do_wyboru
from ..rdzen.wyprowadzenia import tryby
from .panel_diod import SekcjaDiod, wiersz
from . import panel_galki
from .kontrolki import Karta, Komunikat, Liczba, Lista, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, poziom, przewijana, wielka, wskaz
from .panel_rury import na_osi, wiersze_montazu
from .qt import QtCore, QtWidgets
from enclosure_studio.jezyk import T, znak

PROSTA_GALKA, WLASNA_GALKA, BEZ_GALKI, BEZ_GUMY = "prosta", "wlasna", "bez", "brak"
NIE_NA_PANELU = ("wsporniki", "ramka", "polka", "szyny", "zatrzaski", "pionowe")      # te wyrastają z korpusu, którego pod panelem radiostacji nie ma
FILTR_ZLACZA = T("Złącze anteny (*.json)")
MONTAZ = {"dno": T("na dnie"), "pokrywa": T("na pokrywie"), "x-": T("na lewej ściance"), "x+": T("na prawej ściance"),
          "y-": T("na przedniej ściance"), "y+": T("na tylnej ściance")}
NAZWY_TRYBOW = {"okno": {"auto": T("Okno na ekran"), "brak": T("Bez okna")}, "dostep": {"auto": T("Otwór na wkrętak"), "przycisk": T("Drukowany przycisk"), "brak": T("Bez otworu")}}
TRYBY_CZUJNIKA = {"auto": T("Otwór na czujnik"), "brak": T("Bez otworu")}
TRYBY_BOCZNE = {"dlawik": {"auto": T("Gwintowany otwór"), "brak": T("Bez otworu")}, "regulacja": {"auto": T("Otwór na wkrętak"), "brak": T("Bez otworu")}}
PRZEZNACZENIA = {"dlawik_pg": T("Przewód: dławik PG"), "dlawik_m": T("Przewód: dławik metryczny"), "gniazdo_anteny_g12": T("Wyjście antenowe (G 1/2)"), "sma_panelowe": T("Gniazdo SMA"), "gniazdo_gwintowane": T("Gniazdo na nakrętkę (N, BNC, GX, M)")}
MIEJSCA_STEROWANIA = {"pokrywa": T("w pokrywie"), "y-": T("w przedniej ściance"), "y+": T("w tylnej ściance"), "x-": T("w lewej ściance"), "x+": T("w prawej ściance")}
NA_SCIANIE_SZUFLADY = {"y-": T("na czole"), "y+": T("na tylnym boku szuflady"), "x-": T("na lewym boku szuflady"), "x+": T("na prawym boku szuflady")}
W_SCIANIE_SZUFLADY = {"y-": T("w czole"), "y+": T("z tyłu szuflady"), "x-": T("w lewym boku szuflady"), "x+": T("w prawym boku szuflady")}
MIEJSCA_W_RURZE = {"x-": T("w lewym dekielku"), "x+": T("w prawym dekielku"), "pokrywa": T("na boku, z góry"), "y-": T("na boku, z przodu"), "y+": T("na boku, z tyłu")}
BLOKADY = {"pozycja": T("Położenie"), "kat": T("Obrót"), "wysokosc": T("Wysokość"), "zlacza": T("Ścianki złączy")}
WYROWNANIA = (("lewo", T("Lewe")), ("srodek_x", T("Oś X")), ("prawo", T("Prawe")), ("dol", T("Dolne")), ("srodek_y", T("Oś Y")), ("gora", T("Górne")))


def _strony_szuflady(sesja, opisy):
    """Nazwy boków szuflady przypisane do ścianek projektu; czoło jest zawsze pierwsze, bo tam złącza są najwygodniejsze."""
    return {pietra.sciana_swiata(sesja.projekt, bok): opis for bok, opis in opisy.items()}


def wybor_pietra(sesja, nr):
    lista = Lista({**(pietra.PANELE if sesja.radiowa else {}), **{str(n): pietra.opis(sesja.projekt, n) for n in range(1, pietra.ile(sesja.projekt) + 1)}}, str(nr))
    lista.wybrano.connect(lambda v: v != str(nr) and sesja.przenies_na_pietro(v if v in pietra.PANELE else int(v)))
    return wiersz(T("Ścianka albo szuflada") if sesja.radiowa else T("Szuflada nr"), lista, "pietro_elementu")


def wybor_wyprowadzenia(sesja, e, z):
    """Lista sposobów wyprowadzenia złącza `z` (opis z biblioteki); zmiana od razu trafia do projektu."""
    opcje = TRYBY_CZUJNIKA if z.get("sygnal") == "czujnik" else NAZWY_TRYBOW.get(z["rodzaj"]) or TRYBY_BOCZNE.get(z["rodzaj"]) or tryby(z["rodzaj"], bool(z.get("wtyczka")))
    lista = Lista(opcje, e["zlacza"].get(z["id"], {}).get("tryb", pietra.tryb_domyslny(sesja.projekt, e, z)))
    lista.wybrano.connect(lambda v: sesja.zmien(lambda _: e["zlacza"].setdefault(z["id"], {}).update(tryb=v)))
    return lista


def wybor_scianki(sesja, e, z, biezaca):
    opcje = {b: NAZWY_SCIAN[b] for b in BOCZNE}
    if sesja.rurowa:
        # Złącze płytki wychodzi tylko przez dekielek, a dławik może też stanąć na boku.
        opcje = {b: MIEJSCA_W_RURZE[b] for b in (BOCZNE if z.get("panelowe") else ("x-", "x+"))}
    elif sesja.pietrowa:
        opcje = _strony_szuflady(sesja, W_SCIANIE_SZUFLADY)
    lista = Lista(opcje, biezaca)
    lista.setEnabled(not (e["blokady"].get("kat") or e["blokady"].get("zlacza")))
    lista.wybrano.connect(lambda v: sesja.ustaw_sciane_zlacza(e["id"], z["id"], v))
    return lista


def wybor_miejsca(sesja, e, z):
    """Pokrętło, przycisk albo antena siedzi w pokrywie lub w ściance; jeden wybór zmienia i montaż, i ułożenie."""
    if sesja.radiowa:
        return _wybor_panelu(sesja, e)
    opcje = MIEJSCA_W_RURZE if sesja.rurowa else _strony_szuflady(sesja, W_SCIANIE_SZUFLADY) if sesja.szufladowa else MIEJSCA_STEROWANIA
    miejsce = Lista(opcje, z.sciana if z else "pokrywa")
    miejsce.setEnabled(not e["blokady"].get("pozycja"))
    miejsce.wybrano.connect(lambda v: sesja.przenies_sterowanie(e["id"], v))
    return miejsce


def _wybor_panelu(sesja, e):
    """W radiostacji gniazdo i pokrętło stoją na jednej ze ścianek; szuflada nie ma dla nich czoła."""
    nr = pietra.pietro(sesja.projekt, e)
    lista = Lista(pietra.PANELE, nr if nr in pietra.PANELE else "przod")
    lista.setEnabled(not e["blokady"].get("pozycja"))
    lista.wybrano.connect(lambda v: (sesja.zaznacz([e["id"]]), sesja.przenies_na_pietro(v)))
    return lista


def wiersze_uszczelki(sesja, e, z):
    """Uszczelka TPU w kształcie złącza; wybory trafiają do ustawień tego jednego złącza."""
    rodzaj = uszczelki_otworow.rodzaj(sesja.projekt["parametry"], z)
    if not rodzaj and not uszczelki_otworow.wylaczona(z):
        return

    def zmien(**nowe):
        sesja.zmien(lambda _: e["zlacza"].setdefault(z.ident, {}).setdefault("uszczelka", {}).update(nowe))

    wybor = Lista({"auto": uszczelki_otworow.RODZAJE.get(rodzaj, T("Dopasowana do złącza")), "brak": T("Bez uszczelki")}, "auto" if rodzaj else "brak")
    wybor.wybrano.connect(lambda v: zmien(rodzaj=v))
    yield wiersz(T("Uszczelka"), wybor, "uszczelka_zlacza")
    if rodzaj == "mankiet":
        ksztalt = Lista(uszczelki_otworow.KSZTALTY, z.ustawienia.get("uszczelka", {}).get("ksztalt", "dopasowany"))
        ksztalt.wybrano.connect(lambda v: zmien(ksztalt=v))
        yield wiersz(T("Kształt"), ksztalt, "uszczelka_ksztalt")
    domyslne = {"mankiet": uszczelki_otworow.GR_MANKIETU, "podkladka": uszczelki_otworow.GR_PODKLADKI, "ramka": uszczelki_otworow.GR_RAMKI}
    if rodzaj in domyslne:
        opis, klucz = (T("Grubość ścianki"), "uszczelka_scianka") if rodzaj == "mankiet" else (T("Grubość"), "uszczelka_grubosc")
        yield _liczba_uszczelki(z, zmien, "gr", opis, domyslne[rodzaj], klucz)
    if rodzaj in ("mankiet", "podkladka"):
        yield _liczba_uszczelki(z, zmien, "obcisk", T("Obcisk"), uszczelki_otworow.OBCISK, "uszczelka_obcisk")


def _liczba_uszczelki(z, zmien, pole, opis, domyslna, podpowiedz):
    liczba = Liczba(*uszczelki_otworow.ZAKRESY[pole], uszczelki_otworow.ustawienie(z, pole, domyslna), krok=0.05)
    liczba.valueChanged.connect(lambda v: zmien(**{pole: v}))
    return wiersz(opis, liczba, podpowiedz)


class PanelElementu(QtWidgets.QWidget):
    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl = sesja, styl
        self.tresc = pion(odstep=8)
        self.setLayout(pion(przewijana(self.tresc)))
        self.pozycje, self.pokazany, self.osobne_diody, self.zlacza = {}, None, set(), {}
        sesja.zmieniono.connect(self.odswiez)
        sesja.zaznaczono.connect(self.zbuduj)
        sesja.wskazano_zlacze.connect(self.pokaz_zlacze)
        self.zbuduj()

    def odswiez(self):
        """W trakcie przeciągania zmieniają się tylko liczby, więc nie przebudowujemy całej strony."""
        klucz = self._klucz()
        if klucz != self.pokazany:
            self.zbuduj()
            return
        zaznaczone = self.sesja.zaznaczone_elementy
        if len(zaznaczone) == 1:
            for pole, liczba in self.pozycje.items():
                if not liczba.hasFocus():
                    liczba.ustaw_cicho(zaznaczone[0][pole])

    def _klucz(self):
        """Wszystko poza położeniem: zmiana tych pól wymaga przebudowania strony."""
        zaznaczone = self.sesja.zaznaczone_elementy
        definicje = self.sesja.projekt["definicje"]
        stan = [str({k: v for k, v in e.items() if k not in ("x", "y", "z", "kat")}) + str(definicje[e["typ"]]) for e in zaznaczone]
        szafka = (pietra.ile(self.sesja.projekt), str(self.sesja.projekt["pietra"])) if self.sesja.pietrowa else None
        return (tuple(self.sesja.zaznaczenie), tuple(stan), len(self.sesja.projekt["elementy"]), str(self.sesja.projekt["przewody"]), str(self.sesja.projekt["galki"]), self.sesja.projekt["bez_obudowy"], szafka, self.sesja.projekt["parametry"]["ksztalt"])

    def zbuduj(self):
        self.pokazany, self.pozycje, self.zlacza = self._klucz(), {}, {}
        oproznij(self.tresc)
        zaznaczone = self.sesja.zaznaczone_elementy
        przewod = next((p for p in self.sesja.projekt["przewody"] if p["id"] in self.sesja.zaznaczenie), None)
        if len(zaznaczone) == 1:
            self._jeden(zaznaczone[0])
        elif zaznaczone:
            self._wiele(zaznaczone)
        elif przewod:
            self._przewod(przewod)
        elif self.sesja.zaznaczona_galka:
            self.tresc.addWidget(panel_galki.sekcja(self.sesja, self.styl, self.sesja.zaznaczona_galka))
        else:
            self._nic()
        self.tresc.addStretch(1)

    # ---- brak zaznaczenia i kilka elementów

    def _nic(self):
        self.tresc.addWidget(etykieta(T("Kliknij element na planszy, żeby zmienić jego położenie, mocowanie i wymiary."), "drugi", True))
        for e in self.sesja.projekt["elementy"]:
            k = Karta(pion(etykieta(e["nazwa"]), etykieta(self.sesja.projekt["definicje"][e["typ"]]["nazwa"], "trzeci", True), odstep=0))
            dymek(k, podp("zaznacz_na_planszy"))
            k.klik.connect(lambda i=e["id"]: self.sesja.zaznacz([i]))
            self.tresc.addWidget(k)
        for g in self.sesja.projekt["galki"]:
            k = Karta(pion(etykieta(T("Gałka {0}").format(g["nazwa"])), etykieta(panel_galki.opis(g), "trzeci", True), odstep=0))
            dymek(k, podp("zaznacz_na_planszy"))
            k.klik.connect(lambda i=g["id"]: self.sesja.zaznacz([i]))
            self.tresc.addWidget(k)
        s = Sekcja(T("Przewody"))
        for p in self.sesja.projekt["przewody"]:
            k = Karta(pion(etykieta(p["nazwa"])))
            dymek(k, podp("zaznacz_na_planszy"))
            k.klik.connect(lambda i=p["id"]: self.sesja.zaznacz([i]))
            s.dodaj(k)
        s.dodaj(etykieta(T("Zaznacz dwa elementy, żeby połączyć je przewodem."), "trzeci", True))
        self.tresc.addWidget(s)

    def _wiele(self, zaznaczone):
        self.tresc.addWidget(etykieta(T("Zaznaczono: {0}").format(len(zaznaczone)), "tytul"))
        siatka = QtWidgets.QGridLayout()
        siatka.setSpacing(4)
        for i, (sposob, opis) in enumerate(WYROWNANIA):
            siatka.addWidget(guzik(opis, lambda s=sposob: self.sesja.wyrownaj(s), podpowiedz=podp(f"wyrownaj_{sposob}")), i // 3, i % 3)
        self.tresc.addWidget(Sekcja(T("Wyrównaj")).dodaj(siatka))
        if len(zaznaczone) == 2:
            self.tresc.addWidget(guzik(T("Połącz przewodem"), lambda: self._polacz(zaznaczone), podpowiedz=podp("polacz_przewodem")))
        self.tresc.addWidget(guzik(T("Usuń zaznaczone"), self.sesja.usun_zaznaczone, podpowiedz=podp("usun")))

    def _polacz(self, para):
        konce = []
        for e in para:
            przylacza = self.sesja.projekt["definicje"][e["typ"]].get("przylacza", [])
            if not przylacza:
                self.tresc.insertWidget(1, Komunikat(self.styl, "ostrzezenie", T("{0} nie ma w bibliotece punktu przyłączenia przewodów.").format(e['nazwa'])))
                return
            konce.append([e["id"], przylacza[0]["id"]])
        nowy = {}
        nazwa = f"{para[0]['nazwa']} – {para[1]['nazwa']}"
        self.sesja.zmien(lambda p: nowy.update(przewody.nowy(p, *konce, nazwa=nazwa)))
        self.sesja.zaznacz([nowy["id"]])

    # ---- przewód

    def _przewod(self, p):
        nazwa = dymek(QtWidgets.QLineEdit(p["nazwa"]), podp("nazwa_przewodu"))
        nazwa.editingFinished.connect(lambda: self.sesja.zmien(lambda _: p.update(nazwa=nazwa.text())))
        self.tresc.addWidget(nazwa)
        # W złożonej szafce przewód między piętrami ma już trasę przez szyb i zapas na wysunięcie szuflady.
        calosc = self.sesja.calosc
        trasa = next((q for q in calosc.projekt["przewody"] if q["id"] == p["id"]), p) if calosc else p
        punkty = przewody.trasa(trasa, calosc.umieszczone) if calosc else None
        if punkty:
            dlugosc, _ = przewody.ocen(trasa, punkty)
            self.tresc.addWidget(etykieta(T("Długość do odcięcia: {0:.0f} mm (z zapasem {1:g} mm)").format(dlugosc, round(trasa['zapas'])), "drugi", True))
        for klucz, opis, od, do in (("srednica", T("Średnica wiązki"), 0.5, 15), ("promien", T("Promień gięcia"), 1, 60), ("zapas", T("Zapas montażowy"), 0, 100)):
            liczba = Liczba(od, do, p[klucz])
            liczba.valueChanged.connect(lambda v, k=klucz: self.sesja.zmien(lambda _: p.update({k: v})))
            self.tresc.addLayout(wiersz(opis, liczba, f"przewod_{klucz}"))
        for koniec, opis in (("od", T("Początek")), ("do", T("Koniec"))):
            self._wybor_przylacza(p, koniec, opis)
        self._punkty_przewodu(p)
        self.tresc.addWidget(guzik(T("Usuń przewód"), self.sesja.usun_zaznaczone, podpowiedz=podp("usun")))

    def _wybor_przylacza(self, p, koniec, opis):
        e = self.sesja.element(p[koniec][0])
        if not e:
            return
        opcje = {q["id"]: q["nazwa"] for q in self.sesja.projekt["definicje"][e["typ"]].get("przylacza", [])}
        lista = Lista(opcje, p[koniec][1])
        lista.wybrano.connect(lambda v: self.sesja.zmien(lambda _: p[koniec].__setitem__(1, v)))
        self.tresc.addLayout(wiersz(f"{opis}: {e['nazwa']}", lista, "przewod_koniec"))

    def _punkty_przewodu(self, p):
        s = Sekcja(T("Trasa"))
        auto = QtWidgets.QCheckBox(T("Prowadź automatycznie"))
        auto.setChecked(bool(p.get("auto")))
        dymek(auto, podp("trasa_auto"))
        auto.clicked.connect(lambda v: self.sesja.zmien(lambda _: p.update(auto=bool(v))))
        s.dodaj(auto, etykieta(T("Kliknij przewód dwukrotnie, żeby dodać punkt, i przeciągnij go w dowolnym widoku. Trasa staje się wtedy ręczna."), "trzeci", True))
        for i, punkt in enumerate(p["punkty"]):
            pola = [Liczba(-500, 500, punkt[n], "", 1, 1.0) for n in range(3)]
            for n, pole in enumerate(pola):
                pole.setMinimumWidth(58)
                dymek(pole, podp("punkt_trasy"))
                pole.valueChanged.connect(lambda v, a=i, b=n: self.sesja.zmien(lambda _: (p.update(auto=False), p["punkty"][a].__setitem__(b, v))))
            s.dodaj(poziom(*pola, guzik(T("Usuń"), lambda a=i: self.sesja.zmien(lambda _: (p.update(auto=False), p["punkty"].pop(a))), "lekki", podp("usun_punkt")), odstep=4))
        self.tresc.addWidget(s)

    # ---- jeden element

    def _jeden(self, e):
        d = self.sesja.projekt["definicje"][e["typ"]]
        nazwa = dymek(QtWidgets.QLineEdit(e["nazwa"]), podp("nazwa_elementu"))
        nazwa.editingFinished.connect(lambda: nazwa.text() != e["nazwa"] and self.sesja.zmien(lambda _: e.update(nazwa=nazwa.text() or d["skrot"])))
        self.tresc.addWidget(nazwa)
        self._wymiana(e, d)
        self._przeznaczenie(e)
        self._wariant(e, d)
        self._napiecie(e, d)
        self._polozenie(e)
        if pietra.pietro(self.sesja.projekt, e) == pietra.PLECY:
            pass      # akumulator nie ma ani innego miejsca, ani złącza do ustawienia
        elif any(z["rodzaj"] in ("sterowanie", gniazdo_anteny.RODZAJ) for z in d.get("zlacza", [])):
            self._sterowanie(e)
        else:
            if any(z.get("panelowe") and z["rodzaj"] != "dlawik" for z in d.get("zlacza", [])):
                self._miejsce(e)
            else:
                self._montaz(e, d)
            diody = [z for z in d.get("zlacza", []) if z.get("sygnal") == "dioda"]
            if len(d.get("zlacza", [])) > len(diody):
                self._zlacza(e, [z for z in d["zlacza"] if z not in diody])
            if diody:
                self.tresc.addWidget(SekcjaDiod(self.sesja, self.styl, e, diody, self.osobne_diody, self.zbuduj))
        self._galka(e, d)
        self._kratka(e, d)
        self._tabliczka(e, d)
        if self.sesja.pietrowa:
            self._do_innej_szuflady(e)
        self._wymiary(e, d)
        if d.get("uwagi"):
            s = Sekcja(T("Uwagi o podzespole"), False)
            for u in d["uwagi"]:
                s.dodaj(Komunikat(self.styl, "informacja", u))
            self.tresc.addWidget(s)
        self.tresc.addLayout(poziom(guzik(T("Powiel"), self.sesja.powiel, podpowiedz=podp("powiel")), guzik(T("Usuń"), self.sesja.usun_zaznaczone, podpowiedz=podp("usun"))))

    def _do_innej_szuflady(self, e):
        """Na planszy widać jedną szufladę, więc drugi koniec przewodu wybiera się z listy."""
        projekt = self.sesja.projekt
        inne = {q["id"]: f"{pietra.PANELE.get(pietra.pietro(projekt, q), pietra.pietro(projekt, q))}: {q['nazwa']}" for q in projekt["elementy"]
                if pietra.pietro(projekt, q) != pietra.pietro(projekt, e) and projekt["definicje"][q["typ"]].get("przylacza")}
        if not inne or not projekt["definicje"][e["typ"]].get("przylacza"):
            return
        lista = Lista(inne)
        self.tresc.addWidget(Sekcja(T("Przewód do innej szuflady"), False).dodaj(
            wiersz(T("Drugi koniec"), lista, "przewod_do_szuflady"), guzik(T("Połącz przewodem"), lambda: self._polacz([e, self.sesja.element(lista.currentData())]), podpowiedz=podp("przewod_do_szuflady"))))

    def _wymiana(self, e, d):
        zamienniki = {q["id"]: q["nazwa"] for q in self.sesja.biblioteka.podzespoly.values()
                      if q["kategoria"] == d["kategoria"] and self.sesja.biblioteka.na_liscie(q)}
        zamienniki.setdefault(d["id"], d["nazwa"])
        lista = Lista(zamienniki, d["id"], podp("wymiana"), T("Podzespół"))
        lista.wybrano.connect(lambda typ: typ != d["id"] and self.sesja.zmien(lambda p: pr.wymien_typ(p, e["id"], self.sesja.biblioteka.podzespoly[typ])))
        self.tresc.addWidget(lista)
        nowszy = self.sesja.biblioteka.podzespoly.get(d["id"])
        if nowszy and pr.jest_nowszy_opis(self.sesja.projekt, nowszy):
            self.tresc.addWidget(guzik(T("Odśwież z biblioteki"), lambda: self.sesja.zmien(lambda p: pr.odswiez_opis(p, nowszy)),
                                       podpowiedz=podp("odswiez_opis")))

    def _przeznaczenie(self, e):
        """Przepust w ściance można przeznaczyć na przewód albo na antenę bez usuwania i dodawania elementu."""
        if e["typ"] not in PRZEZNACZENIA:
            return
        lista = Lista(PRZEZNACZENIA, e["typ"])
        lista.wybrano.connect(lambda typ: typ != e["typ"] and self.sesja.przeznacz_przepust(e["id"], typ))
        self.tresc.addLayout(wiersz(T("Przeznaczenie"), lista, "przeznaczenie"))

    def _wariant(self, e, d):
        if not d.get("warianty"):
            return
        nazwa, biezacy = d.get("warianty_nazwa", T("Rozmiar")), bib.wariant(d, e)
        lista = Lista({w["nazwa"]: w["nazwa"] for w in d["warianty"]}, biezacy["nazwa"], podp("element_wariant"))
        lista.wybrano.connect(lambda n: self.sesja.zmien(lambda p: pr.ustaw_wariant(p, e["id"], n)))
        self.tresc.addLayout(wiersz(nazwa, lista, "element_wariant"))
        if biezacy.get("ochrona") is False:
            ochrona = QtWidgets.QCheckBox(T("Mam osobną płytkę ochronną"))
            dymek(ochrona, podp("osobna_ochrona"))
            ochrona.setChecked(bool(e.get("osobna_ochrona")))
            ochrona.clicked.connect(lambda v: self.sesja.zmien(lambda _: e.update(osobna_ochrona=bool(v))))
            self.tresc.addWidget(ochrona)

    def _napiecie(self, e, d):
        n = d.get("napiecie")
        if not n:
            return
        wybrane, zmien = zasilanie.napiecie(e, d), lambda v: self.sesja.zmien(lambda _: e.update(napiecie=float(v)))
        if "zakres" in n:
            pole = Liczba(*n["zakres"], wybrane, "V", 1, 0.5)
            pole.valueChanged.connect(zmien)
        else:
            pole = Lista({f"{v:g}": f"{v:g} V" for v, _ in n["nastawy"]}, f"{wybrane:g}")
            pole.setEnabled(len(n["nastawy"]) > 1)
            pole.wybrano.connect(zmien)
        self.tresc.addLayout(wiersz(T("Napięcie"), pole, "napiecie"))
        self.tresc.addWidget(etykieta(zasilanie.jak_ustawic(e, d), "trzeci", True))

    def _polozenie(self, e):
        s = Sekcja(T("Położenie"))
        if pietra.pietro(self.sesja.projekt, e) == pietra.PLECY:
            s.dodaj(etykieta(T("Akumulator ma w radiostacji stałe miejsce w tylnym narożu. Stronę zmienisz w ustawieniach obudowy, w kroku „Akumulator z tyłu”."), "trzeci", True))
            self.tresc.addWidget(s)
            return
        if self.sesja.pietrowa:
            s.dodaj(wybor_pietra(self.sesja, pietra.pietro(self.sesja.projekt, e)))
        opis_z = T("Od panelu") if pietra.pietro(self.sesja.projekt, e) in pietra.PANELE and self.sesja.radiowa else T("Od szuflady") if self.sesja.rurowa else T("Od pokrywy") if e["montaz"] == "pokrywa" else T("Od dna")
        for pole, opis, blokada in (("x", T("X środka"), "pozycja"), ("y", T("Y środka"), "pozycja"), ("z", opis_z, "wysokosc"), ("kat", T("Obrót"), "kat")):
            stopnie = pole == "kat"
            liczba = Liczba(-360 if stopnie else -500, 360 if stopnie else 500, e[pole], "°" if stopnie else "mm", 1 if stopnie else 2, 90 if stopnie else 1.0)
            liczba.setEnabled(not e["blokady"].get(blokada))
            liczba.valueChanged.connect(lambda v, k=pole: self.sesja.zmien(lambda _: e.update({k: v})))
            self.pozycje[pole] = liczba
            s.dodaj(wiersz(opis, liczba, f"polozenie_{pole}"))
        s.dodaj(poziom(guzik(T("Obróć −90°"), lambda: self.sesja.obroc(-90), podpowiedz=podp("obroc")), guzik(T("Obróć +90°"), lambda: self.sesja.obroc(90), podpowiedz=podp("obroc"))))
        siatka = QtWidgets.QGridLayout()
        for i, (klucz, opis) in enumerate(BLOKADY.items()):
            c = dymek(QtWidgets.QCheckBox(opis), podp(f"blokada_{klucz}"))
            c.setChecked(bool(e["blokady"].get(klucz)))
            c.toggled.connect(lambda v, k=klucz: self.sesja.zmien(lambda _: e["blokady"].update({k: v})))
            siatka.addWidget(c, i // 2, i % 2)
        s.dodaj(etykieta(T("Zablokuj"), "drugi"), siatka)
        self.tresc.addWidget(s)

    def _miejsce(self, e):
        """Gniazdo SMA, N albo GX siedzi w ściance, w pokrywie albo w dekielku rury."""
        z = self.sesja.plan.umieszczone[e["id"]].zlacza[0] if self.sesja.plan else None
        s = Sekcja(T("Umieszczenie")).dodaj(wiersz(T("Miejsce"), wybor_miejsca(self.sesja, e, z), "miejsce_sterowania"))
        if z and self.sesja.rurowa and z.sciana in ("x-", "x+"):
            s.dodaj(na_osi(self.sesja, e))
        self.tresc.addWidget(s)

    def _sterowanie(self, e):
        z = self.sesja.plan.umieszczone[e["id"]].zlacza[0] if self.sesja.plan else None
        s = Sekcja(T("Umieszczenie")).dodaj(wiersz(T("Miejsce"), wybor_miejsca(self.sesja, e, z), "miejsce_sterowania"))
        if z and self.sesja.rurowa and z.sciana in ("x-", "x+"):
            s.dodaj(na_osi(self.sesja, e))
        elif z and z.sciana in BOCZNE and not self.sesja.rurowa and not self.sesja.radiowa:
            s.dodaj(guzik(T("Dosuń do ścianki"), lambda: self.sesja.dosun_do_sciany(e["id"], z.ident), podpowiedz=podp("dosun_do_scianki")))
        if z and z.rodzaj == gniazdo_anteny.RODZAJ:
            s.dodaj(etykieta(T("Przewód anteny podłącz do płytki dopiero po wkręceniu anteny: obraca się razem z nią. Przy złączu SMA płytki wybierz „Wtyczka w środku obudowy”."), "trzeci", True))
        else:
            s.dodaj(etykieta(T("Otwór i wnękę zmienisz w sekcji „Wymiary”. Wymiary z biblioteki to założenia, zmierz swój element."), "trzeci", True))
        if z and z.rodzaj == gniazdo_anteny.RODZAJ:
            s.dodaj(poziom(guzik(T("Wczytaj z dodatku do anten…"), lambda: self._wczytaj_zlacze(e), podpowiedz=podp("wczytaj_zlacze_anteny")),
                           guzik(T("Zapisz dla dodatku do anten…"), lambda: self._zapisz_zlacze(e), podpowiedz=podp("zapisz_zlacze_anteny"))))
        self.tresc.addWidget(s)
        uszczelka = list(wiersze_uszczelki(self.sesja, e, z)) if z else []
        if uszczelka:
            self.zlacza[z.ident] = u = Sekcja(T("Uszczelka TPU")).dodaj(*uszczelka)
            self.tresc.addWidget(u)

    def _zapisz_zlacze(self, e):
        start = os.path.join(srodowisko.katalog_projektow(), eksport.nazwa_pliku("zlacze anteny") + ".json")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz złącze anteny"), start, FILTR_ZLACZA)
        if plik:
            self.zapisz_zlacze_w(e, plik)

    def zapisz_zlacze_w(self, e, plik):
        try:
            z = zlacze_studio.z_gniazda(self.sesja.projekt["parametry"], self.sesja.plan.umieszczone[e["id"]].postac.w)
            with open(plik, "w", encoding="utf-8") as f:
                f.write(zlacze_studio.do_json(z) + "\n")
        except (OSError, zlacze_studio.BladDefinicji) as blad:
            QtWidgets.QMessageBox.warning(self, T("Nie zapisano złącza"), str(blad))

    def _wczytaj_zlacze(self, e):
        plik, _ = QtWidgets.QFileDialog.getOpenFileName(self, T("Wczytaj złącze anteny"), srodowisko.katalog_projektow(), FILTR_ZLACZA)
        if plik:
            self.wczytaj_zlacze_z(e, plik)

    def wczytaj_zlacze_z(self, e, plik):
        try:
            with open(plik, encoding="utf-8") as f:
                z = zlacze_studio.z_json(f.read())
        except (OSError, UnicodeDecodeError, zlacze_studio.BladDefinicji) as blad:
            QtWidgets.QMessageBox.warning(self, T("Nie wczytano złącza"), str(blad))
            return
        uwagi = []
        self.sesja.zmien(lambda p: uwagi.extend(zlacze_studio.wpisz(p, e["id"], z)))
        if uwagi:
            QtWidgets.QMessageBox.information(self, T("Złącze anteny"), "\n".join(q[:1].upper() + q[1:] + "." for q in uwagi))

    def _montaz(self, e, d):
        s, m = Sekcja(T("Mocowanie")), {**d["mocowanie"], **e["mocowanie"]}
        if self.sesja.rurowa:
            self._montaz_w_rurze(s, e, d, m)
            return
        if self.sesja.radiowa:
            self._montaz_w_radiu(s, e, d, m)
            return
        montaz = Lista({"dno": MONTAZ["dno"], **_strony_szuflady(self.sesja, NA_SCIANIE_SZUFLADY)} if self.sesja.szufladowa else MONTAZ, e["montaz"])
        montaz.wybrano.connect(lambda v: self._zmien_montaz(e, v))
        postawa = Lista(NAZWY_POSTAW, e["postawa"])
        postawa.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e.update(postawa=v)))
        rodzaj = Lista({k: mocowania.NAZWY[k] for k in mocowania.dostepne(d, e["montaz"])}, m["rodzaj"])
        rodzaj.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(rodzaj=v)))
        s.dodaj(wiersz(T("Montaż"), montaz, "montaz"), wiersz(T("Ułożenie"), postawa, "postawa"), wiersz(T("Sposób"), rodzaj, "sposob"))
        if m["rodzaj"] in ("slupki", "wsporniki", "dociski", "polka", "ramka", "przez_pokrywe"):
            wkret = Lista(do_wyboru(self.sesja.projekt["wkrety"], m.get("wkret")), m.get("wkret"))
            wkret.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(wkret=v)))
            s.dodaj(wiersz(T("Wkręt"), wkret, "wkret"), *self._opis_wkretow(e))
        if any(z.get("rodzaj") == "okno" for z in d.get("zlacza", [])) and not self.sesja.pietrowa:
            dopasuj = dymek(QtWidgets.QCheckBox(T("Dopasuj słupki dna do okna pokrywy")), podp("dopasuj_okno"))
            dopasuj.setChecked(bool(e["mocowanie"].get("dopasuj_okno")))
            dopasuj.setEnabled(e["montaz"] == "dno")
            dopasuj.toggled.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(dopasuj_okno=v)))
            s.dodaj(dopasuj)
        self.tresc.addWidget(s)

    def _montaz_w_radiu(self, s, e, d, m):
        """Miejsce wybiera się w sekcji położenia; tutaj zostaje tylko sposób mocowania do panelu albo szuflady."""
        na_panelu = pietra.pietro(self.sesja.projekt, e) in pietra.PANELE
        dostepne = {k: mocowania.NAZWY[k] for k in mocowania.dostepne(d, "pokrywa" if na_panelu else "dno") if k not in (NIE_NA_PANELU if na_panelu else ())}
        rodzaj = Lista(dostepne, m["rodzaj"] if m["rodzaj"] in dostepne else next(iter(dostepne)))
        rodzaj.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(rodzaj=v)))
        s.dodaj(wiersz(T("Sposób"), rodzaj, "sposob"))
        if m["rodzaj"] in ("slupki", "dociski", "polka", "przez_pokrywe", "wsporniki", "ramka"):
            wkret = Lista(do_wyboru(self.sesja.projekt["wkrety"], m.get("wkret")), m.get("wkret"))
            wkret.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(wkret=v)))
            s.dodaj(wiersz(T("Wkręt"), wkret, "wkret"), *self._opis_wkretow(e))
        self.tresc.addWidget(s)

    def _galka(self, e, d):
        """Gałkę dostaje każdy element z osią, w każdym kształcie obudowy."""
        if "galka_sr" not in d["wymiary"]:
            return
        z = d["zlacza"][0]["id"]
        ust = e["zlacza"].get(z, {}).get("galka")
        w = self.sesja.plan.umieszczone[e["id"]].postac.w if self.sesja.plan and e["id"] in self.sesja.plan.umieszczone else {}
        jaka = next((k for k in galka.GOTOWE if ust and galka.gotowa(k) == (w.get("galka_sr"), w.get("galka_wys"), galka.pelne(ust))), BEZ_GALKI if not w.get("galka_sr", 1.0) else WLASNA_GALKA if ust else PROSTA_GALKA)
        lista = Lista({PROSTA_GALKA: T("Prosta"), BEZ_GALKI: T("Bez gałki"), **{k: v[0] for k, v in galka.GOTOWE.items()}, **({WLASNA_GALKA: T("Własna")} if jaka == WLASNA_GALKA else {})}, jaka)
        lista.wybrano.connect(lambda v: self._wybierz_galke(e, z, v))
        s = Sekcja(T("Gałka")).dodaj(wiersz(T("Wzór"), lista, "galka_gotowe"))
        if jaka != BEZ_GALKI:
            s.dodaj(*self._szybkie_zmiany_galki(e, galka.pelne(ust)))
        zdejmij = guzik(T("Zdejmij"), lambda: self.sesja.zdejmij_galke(e["id"]), podpowiedz=podp("zdejmij_galke"))
        zdejmij.setEnabled(jaka != BEZ_GALKI and self.sesja.calosc is not None)
        self.tresc.addWidget(s.dodaj(poziom(guzik(T("Zaprojektuj gałkę…"), lambda: self._projektuj_galke(e, z), podpowiedz=podp("zaprojektuj_galke")), zdejmij)))

    def _kratka(self, e, d):
        """Otwory przed głośnikiem albo wentylatorem i ozdobny pierścień wokół nich."""
        z = next((q["id"] for q in d.get("zlacza", []) if q["rodzaj"] == kratka.RODZAJ), None)
        if z is None:
            return
        ust = e["zlacza"].get(z, {})
        zmien = lambda **zmiany: self.sesja.zmien(lambda _: e["zlacza"].setdefault(z, {}).update(zmiany))
        wzor = Lista(kratka.WZORY, ust.get("kratka", kratka.ZWYKLA))
        wzor.wybrano.connect(lambda v: zmien(kratka=v))
        oprawa = Lista(kratka.OPRAWY, ust.get("oprawa", "brak"))
        oprawa.wybrano.connect(lambda v: zmien(oprawa=v))
        self.tresc.addWidget(Sekcja(T("Kratka")).dodaj(wiersz(T("Otwory"), wzor, "kratka_wzor"), wiersz(T("Oprawa"), oprawa, "kratka_oprawa")))

    def _tabliczka(self, e, d):
        """Tekst na tabliczce z logo; jej rozmiar wybiera się z listy odmian elementu."""
        z = next((q["id"] for q in d.get("zlacza", []) if q["rodzaj"] == tabliczka.RODZAJ), None)
        if z is None:
            return
        pole = dymek(QtWidgets.QLineEdit(e["zlacza"].get(z, {}).get("tekst", "")), podp("tabliczka_tekst"))
        pole.editingFinished.connect(lambda: self.sesja.zmien(lambda _: e["zlacza"].setdefault(z, {}).update(tekst=pole.text().strip())) if pole.text().strip() != e["zlacza"].get(z, {}).get("tekst", "") else None)
        self.tresc.addWidget(Sekcja(T("Tabliczka")).dodaj(wiersz(T("Napis"), pole, "tabliczka_tekst")))

    def _szybkie_zmiany_galki(self, e, u):
        """Guma, obejma i światło bez otwierania generatora; gałka zachowuje swoją wielkość."""
        zmien = lambda **zmiany: self.sesja.zmien(lambda p: uklad_radia.zmien_galke(p, e, **zmiany))
        if u["ksztalt"] in galka.Z_OPONA:
            guma = Lista({BEZ_GUMY: T("Bez gumy"), **bieznik.NAZWY}, u["bieznik"] if u["opona"] else BEZ_GUMY)
            guma.wybrano.connect(lambda v: zmien(opona=False) if v == BEZ_GUMY else zmien(**galka.z_opona(v, max(u["opona_gr"], galka.najciensza_opona(v)))))
            yield wiersz(T("Guma TPU"), guma, "galka_opona")
        if u["opona"]:
            opis, jednostka, od, do = galka.OPISY["opona_gr"]
            grubosc = Liczba(od, do, u["opona_gr"], jednostka)
            grubosc.valueChanged.connect(lambda v: zmien(opona_gr=v))
            yield wiersz(opis, grubosc, "galka_opona_gr")
        pod_galka = Lista(obejma.RODZAJE, u["obejma"])
        pod_galka.wybrano.connect(lambda v: zmien(obejma=v, **dict(zip(("obejma_szer", "obejma_wys"), obejma.WIELKOSCI.get(v, ())))))
        yield wiersz(T("Obejma pod gałką"), pod_galka, "galka_obejma")
        swiatlo = Lista(galka.SWIATLA, u["swiatlo"])
        swiatlo.wybrano.connect(lambda v: zmien(swiatlo=v))
        yield wiersz(T("Podświetlenie"), swiatlo, "galka_swiatlo")

    def _wybierz_galke(self, e, z, wzor):
        if wzor == PROSTA_GALKA:
            self.sesja.zmien(lambda p: galki.prosta(p, e))
        elif wzor == BEZ_GALKI:
            self.sesja.zmien(lambda p: galki.zdejmij_z(p, e))
        elif wzor != WLASNA_GALKA:
            self.sesja.zmien(lambda p: uklad_radia.zaproponuj_galke(p, e, wzor))

    def _projektuj_galke(self, e, z):
        from .okno_galki import OknoGalki      # okno wczytuje podgląd brył, a panel elementu ma się otwierać szybko
        plan = self.sesja.plan
        if not plan:
            return
        u = plan.umieszczone[e["id"]]
        zlacze = next(q for q in u.zlacza if q.ident == z)
        okno = OknoGalki(self.styl, self, zlacze.ustawienia.get("galka"), u.postac.w["galka_sr"] or None, u.postac.w["galka_wys"], galki.osadzenie(plan, e["id"]), e["nazwa"])
        if okno.exec():
            self.sesja.zmien(lambda _: uklad_radia.zaloz_galke(e, z, okno.sr, okno.wys, okno.ust))

    def _montaz_w_rurze(self, s, e, d, m):
        if all(z.get("panelowe") for z in d.get("zlacza", [])) and d.get("zlacza"):
            s.dodaj(na_osi(self.sesja, e))
            self.tresc.addWidget(s)
            return
        s.dodaj(*wiersze_montazu(self.sesja, e, d, Lista))
        dozwolone = [k for k in mocowania.dostepne(d, "dno") if k not in NIEDOSTEPNE]
        rodzaj = Lista({k: mocowania.NAZWY[k] for k in dozwolone}, m["rodzaj"] if m["rodzaj"] in dozwolone else dozwolone[0])
        rodzaj.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(rodzaj=v)))
        s.dodaj(wiersz(T("Sposób"), rodzaj, "sposob"))
        if m["rodzaj"] in ("slupki", "dociski", "polka"):
            wkret = Lista(do_wyboru(self.sesja.projekt["wkrety"], m.get("wkret")), m.get("wkret"))
            wkret.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(wkret=v)))
            s.dodaj(wiersz(T("Wkręt"), wkret, "wkret"), *self._opis_wkretow(e))
        self.tresc.addWidget(s)

    def _zmien_montaz(self, e, montaz):
        d = self.sesja.projekt["definicje"][e["typ"]]
        okno = next((z["id"] for z in d.get("zlacza", []) if z["rodzaj"] == "okno"), None)
        if okno and montaz in BOCZNE:
            # Ekran ma patrzeć przez ściankę, więc razem z montażem zmienia się ułożenie i położenie.
            self.sesja.zmien(lambda _: uklad_pieter.postaw_ekran(d, e, okno, montaz), ostatecznie=False)
            self.sesja.dosun_do_sciany(e["id"], okno)
            return
        def zmiana(_):
            e["montaz"] = montaz
            if montaz != "pokrywa" and {**self.sesja.projekt["definicje"][e["typ"]]["mocowanie"], **e["mocowanie"]}["rodzaj"] in mocowania.PRZY_POKRYWIE:
                e["mocowanie"]["rodzaj"] = "slupki"
        self.sesja.zmien(zmiana)

    def _opis_wkretow(self, e):
        m = self.sesja.plan.mocowania[e["id"]] if self.sesja.plan else None
        if not m or not m.wkrety:
            return []
        w = m.wkrety[0].polaczenie
        tekst = T("zazębienie {0:.1f} mm, otwór Ø{1:.1f} na {2:.1f} mm").format(w.zazebienie, w.wkret['otwor'], w.glebokosc)
        return [etykieta(tekst.replace(".", znak()), "trzeci", True)]

    def _zlacza(self, e, zlacza):
        s = Sekcja(T("Złącza"))
        plan = self.sesja.plan
        ustawione = {z.ident: z for z in plan.umieszczone[e["id"]].zlacza} if plan else {}
        sciany = {k: z.sciana for k, z in ustawione.items()}
        for z in (z for z in zlacza if not pietra.bez_wyjscia(self.sesja.projekt, e, z)):
            tryb = wybor_wyprowadzenia(self.sesja, e, z)
            self.zlacza[z["id"]] = naglowek = etykieta(wielka(z["nazwa"]))
            s.dodaj(naglowek, wiersz(T("Wyprowadzenie"), tryb, "wyprowadzenie"))
            if z["rodzaj"] == "okno" and tryb.currentData() != "brak":
                self._margines_okna(s, e, z)
            if tryb.currentData() == "przycisk" and not (z["id"] in ustawione and klapka.wystepuje(self.sesja.projekt["parametry"], ustawione[z["id"]])):
                self._przycisk(s, e, z)      # klapka TPU nie ma główki ani regulacji, więc tych ustawień wtedy nie widać
            if z["id"] in ustawione:
                s.dodaj(*wiersze_uszczelki(self.sesja, e, ustawione[z["id"]]))
            if z["id"] in ustawione:
                self._pierscien(s, e, ustawione[z["id"]])
            if z["rodzaj"] in NAZWY_TRYBOW or z.get("panelowe") and z["rodzaj"] != "dlawik":
                continue
            sciana = wybor_scianki(self.sesja, e, z, sciany.get(z["id"]))
            dosun = guzik(T("Dosuń do ścianki"), lambda k=z["id"]: self.sesja.dosun_do_sciany(e["id"], k), podpowiedz=podp("dosun_do_scianki"))
            dosun.setEnabled(sciany.get(z["id"]) in BOCZNE and not e["blokady"].get("pozycja"))
            dosun.setVisible(not (self.sesja.rurowa and z.get("panelowe")))
            s.dodaj(wiersz(T("Ścianka"), sciana, "sciana_zlacza"), dosun)
            if z["id"] in ustawione:
                self._na_wprost(s, e, ustawione[z["id"]])
        self.tresc.addWidget(s)

    def _na_wprost(self, s, e, z):
        """Przy gnieździe, które patrzy w dławik: wtyczka przejdzie prosto tylko wtedy, gdy osie się zgadzają."""
        dlawik = na_wprost.dlawik_dla(z, self.sesja.plan.zlacza())
        if not dlawik:
            return
        opis = na_wprost.opis_odchylki(z, dlawik)
        s.dodaj(guzik(T("Na wprost dławika"), lambda: self.sesja.na_wprost_dlawika(e["id"], z.ident), podpowiedz=podp("na_wprost_dlawika")),
                etykieta(T("Gniazdo jest {0} dławika.").format(opis).replace(".", znak(), opis.count(".")) if opis else T("Gniazdo leży na osi dławika."), "trzeci", True))

    def _pierscien(self, s, e, z):
        """Wymiary pierścienia TPU na gwint; puste ustawienie znaczy „dobierz do gwintu i kołnierza”."""
        if not uszczelka_zlacza.wystepuje(self.sesja.projekt["parametry"], z):
            return
        q = uszczelka_zlacza.dla_zlacza(z)
        s.dodaj(etykieta(T("Uszczelka TPU na gwint"), "drugi"))
        for pole, opis in (("wew", T("Średnica wewnętrzna")), ("zew", T("Średnica zewnętrzna")), ("gr", T("Grubość"))):
            liczba = Liczba(*uszczelka_zlacza.ZAKRESY[pole], getattr(q, pole))
            liczba.valueChanged.connect(lambda v, k=pole: self.sesja.zmien(lambda _: e["zlacza"].setdefault(z.ident, {}).setdefault("uszczelka", {}).update({k: v})))
            s.dodaj(wiersz(opis, liczba, f"pierscien_{pole}"))

    def pokaz_zlacze(self, ident, zlacze):
        """Kliknięcie złącza na planszy przewija do jego ustawień i na chwilę je podświetla."""
        self.odswiez()
        cel = self.zlacza.get(zlacze)
        if cel is not None and self.sesja.zaznaczenie == [ident]:
            obszar = self.findChild(QtWidgets.QScrollArea)
            QtCore.QTimer.singleShot(0, lambda: wskaz(obszar, cel))

    def _margines_okna(self, s, e, z):
        wartosc = e["zlacza"].get(z["id"], {}).get("margines", z.get("margines", self.sesja.projekt["parametry"]["okno_margines"]))
        liczba = Liczba(0.0, 4.0, wartosc)
        liczba.valueChanged.connect(lambda v: self.sesja.zmien(lambda _: e["zlacza"].setdefault(z["id"], {}).update(margines=v)))
        s.dodaj(wiersz(T("Margines okna"), liczba, "okno_margines"))

    def _przycisk(self, s, e, z):
        """Ustawienia drukowanego przycisku; zmiana trafia do projektu od razu, jak każda inna."""
        q = {**przycisk.DOMYSLNE, **e["zlacza"].get(z["id"], {}).get("przycisk", {})}

        def zmien(**nowe):
            self.sesja.zmien(lambda _: e["zlacza"].setdefault(z["id"], {}).setdefault("przycisk", {}).update(nowe))

        rozmiar = Wybor({k: n for k, (n, _) in przycisk.ROZMIARY.items()}, next((k for k, (_, sr) in przycisk.ROZMIARY.items() if sr == q["glowka_sr"]), None), podpowiedz=podp("rozmiar_przycisku"), opis=T("Rozmiar przycisku"))
        rozmiar.wybrano.connect(lambda k: zmien(glowka_sr=przycisk.ROZMIARY[k][1]))
        srednica = Liczba(przycisk.NAJMNIEJSZA_GLOWKA, przycisk.NAJWIEKSZA_GLOWKA, q["glowka_sr"])
        srednica.valueChanged.connect(lambda v: zmien(glowka_sr=v))
        polozenie = Lista(przycisk.POLOZENIA, q["polozenie"])
        polozenie.wybrano.connect(lambda v: zmien(polozenie=v))
        regulacja = QtWidgets.QCheckBox(T("Regulacja wkrętem Ø2×10"))
        dymek(regulacja, podp("regulacja_przycisku"))
        regulacja.setChecked(q["regulacja"])
        regulacja.setEnabled(q["glowka_sr"] >= przycisk.GLOWKA_GRUBEGO_TRZPIENIA)
        regulacja.clicked.connect(lambda v: zmien(regulacja=bool(v)))
        s.dodaj(rozmiar, wiersz(T("Średnica główki"), srednica, "glowka_przycisku"), wiersz(T("Główka"), polozenie, "polozenie_glowki"), regulacja)
        brak = przycisk.brak_wysokosci(self.sesja.plan, e["id"]) if self.sesja.plan else 0.0
        if brak:
            podnies = lambda p: p["parametry"].update(luz_pokrywy=round(p["parametry"]["luz_pokrywy"] + brak, 1))
            s.dodaj(guzik(T("Podnieś pokrywę o {0:.1f} mm").format(brak).replace(".", znak()), lambda: self.sesja.zmien(podnies), "glowny", podp("luz_pokrywy")))

    def _wymiary(self, e, d):
        niepewne = set(self.sesja.niepewne(e["id"])) if not self.sesja.braki else set()
        s = Sekcja(T("Wymiary ({0} do potwierdzenia)").format(len(niepewne)) if niepewne else T("Wymiary"), bool(niepewne))
        wartosci = bib.wartosci(d, e["wymiary"])
        kolejnosc = sorted(d["wymiary"], key=lambda n: n not in niepewne)
        for nazwa in kolejnosc:
            s.dodaj(self._wiersz_wymiaru(e, d, nazwa, wartosci[nazwa], nazwa in niepewne))
        self.tresc.addWidget(s)

    def _wiersz_wymiaru(self, e, d, nazwa, wartosc, niepewny):
        w, zrodlo = d["wymiary"][nazwa], bib.zrodlo_wymiaru(d, e["wymiary"], nazwa)
        opis = pion(etykieta(w["opis"], zawijaj=True), odstep=0)
        tolerancja = f" ±{w['tolerancja']:g}".replace(".", znak()) if w.get("tolerancja") and zrodlo in ("zdjecie", "zalozenie") else ""
        dopisek = etykieta(bib.ZRODLA[zrodlo] + tolerancja, "trzeci", True)
        if niepewny:
            dopisek.setStyleSheet(f"color: {self.styl.barwy['uwaga']};")
        opis.addWidget(dopisek)
        # Dolna granica −0,01 oznacza „nie podano”; dodatnie zero jest poprawnym wymiarem.
        liczba = Liczba(-0.01, 500, -0.01 if wartosc is None else wartosc)
        liczba.setSpecialValueText(T("podaj"))
        liczba.valueChanged.connect(lambda v: v >= 0 and self.sesja.ustaw_wymiar(e["id"], nazwa, v))
        prawa = pion(liczba, odstep=3)
        if niepewny:
            prawa.addWidget(guzik(T("Potwierdź"), lambda: self.sesja.ustaw_wymiar(e["id"], nazwa, liczba.value()), "lekki", podp("potwierdz_wymiar")))
        uklad = poziom(opis, prawa)
        uklad.setStretch(0, 1)
        ramka = QtWidgets.QWidget()
        ramka.setLayout(uklad)
        dymek(ramka, podp("wymiar_elementu") + (f"\n{w['uwaga']}" if w.get("uwaga") else ""))
        return ramka

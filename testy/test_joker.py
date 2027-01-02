"""Obudowa do Joker SDR: wymiary wspólne z projektem autorów, wybory z okna i dzielenie na stół 256 mm. Część testów wymaga FreeCAD."""

import itertools
import os
import sys
import unittest

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio.rdzen import biblioteka, drukarka, dzielenie, ekran_dotykowy, joker, konstrukcja, projekt, radio_gotowe, radio_uchwyty, tabliczka, umieszczenie, walidacja
from enclosure_studio.rdzen.ksztalty import DODAJ, OTWOR

try:
    import FreeCAD  # noqa: F401
    BRYLY = True
except ImportError:
    BRYLY = False

BIBLIOTEKA = biblioteka.Biblioteka()
STOL = 256.0
OSIE = (joker.GLOSNIK, joker.ZASILANIE, joker.SCIANKI, joker.OCHRONA, joker.UCHWYT, joker.PLYTEK, joker.DYSTANSE, joker.EKRAN, joker.PRZYCISKI, joker.WIELKOSC)


def plan(**wybory):
    return konstrukcja.zbuduj(radio_gotowe.joker_z_wyboru(joker.Wybor(**wybory), BIBLIOTEKA))


def element(p, typ):
    return next(u for u in p.umieszczone.values() if u.e["typ"] == typ)


def bledy(p):
    return [u.tresc for u in walidacja.sprawdz(p).bledy]


class WymiaryAutorow(unittest.TestCase):
    """Liczby z Dane/CAD.json i Dane/PCB.json paczki przekazania z 2 stycznia 2027."""

    def test_rozstaw_otworow_duzej_plytki(self):
        for ile in (1, 2, 3, 4):
            otwory = element(plan_z(f"joker_stos_{ile}"), f"joker_stos_{ile}").postac.otwory()
            x, y = sorted({round(q[0], 3) for q in otwory}), sorted({round(q[1], 3) for q in otwory})
            self.assertEqual((round(x[1] - x[0], 3), round(y[1] - y[0], 3)), (125.476, 76.2))

    def test_okno_i_otwory_ekranu(self):
        u = element(plan(), "joker_lcd_7")
        okno = u.zlacza[0]
        otwory = u.postac.otwory()
        self.assertEqual((okno.gniazdo["szer"], okno.gniazdo["wys"]), (158.0, 90.0))
        x0, y0 = min(q[0] for q in otwory), min(q[1] for q in otwory)
        self.assertAlmostEqual(max(q[0] for q in otwory) - x0, 175.0)
        self.assertAlmostEqual(max(q[1] for q in otwory) - y0, 102.0)
        # W panelu autorów okno zaczyna się 7 mm na prawo i 8 mm powyżej lewego dolnego otworu.
        w = u.postac.w
        self.assertAlmostEqual(w["ekran_x"] - x0, 7.0)
        self.assertAlmostEqual(w["ekran_y"] - y0, 8.0)

    def test_niezmierzone_wymiary_blokuja_eksport_koncowy(self):
        raport = walidacja.sprawdz(plan())
        self.assertFalse(raport.mozna_zakonczyc)
        self.assertTrue(raport.niepotwierdzone)


def plan_z(typ):
    p = projekt.nowy("próba")
    p["wkrety"] = dict(BIBLIOTEKA.wkrety)
    projekt.dodaj_element(p, BIBLIOTEKA.podzespoly[typ])
    return konstrukcja.zbuduj(p)


class Wybory(unittest.TestCase):
    def test_kazda_opcja_daje_obudowe_bez_bledow(self):
        baza = joker.Wybor()
        pola = ("glosnik", "zasilanie", "scianki", "ochrona", "uchwyt", "plytek", "dystans", "ekran", "przyciski", "wielkosc")
        for pole, opcje in zip(pola, OSIE):
            for v in opcje:
                with self.subTest(pole=pole, v=v):
                    self.assertEqual(bledy(plan(**{**baza.__dict__, pole: v})), [])

    def test_pary_opcji_ktore_walcza_o_miejsce(self):
        for glosnik, uchwyt, plytek in itertools.product(joker.GLOSNIK, joker.UCHWYT, (4, 8)):
            with self.subTest(glosnik=glosnik, uchwyt=uchwyt, plytek=plytek):
                self.assertEqual(bledy(plan(glosnik=glosnik, uchwyt=uchwyt, plytek=plytek, dystans=30)), [])

    def test_radio_jest_plaskie(self):
        for glosnik, zasilanie in itertools.product(joker.GLOSNIK, joker.ZASILANIE):
            with self.subTest(glosnik=glosnik, zasilanie=zasilanie):
                p = plan(glosnik=glosnik, zasilanie=zasilanie, plytek=8).szafka
                self.assertLessEqual(p.h + 2 * p.scianka, 145.0)      # osiem płytek na 25 mm i głośnik na górze

    def test_glosnik_stoi_z_lewej_strony_ekranu(self):
        for glosnik in joker.GLOSNIKI:
            p = plan(glosnik=glosnik).projekt
            x = {e["typ"]: e["x"] for e in p["elementy"]}
            self.assertLess(x["glosnik_okragly"], x["joker_lcd_7"])
            self.assertLess(x["joker_lcd_7"], x["enkoder_ec11"])

    def test_mniejszy_ekran_daje_nizsze_radio(self):
        wysoko = plan().szafka.h
        for ekran in set(joker.EKRAN) - {"7"}:
            with self.subTest(ekran=ekran):
                p = plan(ekran=ekran)
                self.assertEqual(bledy(p), [])
                self.assertLessEqual(p.szafka.h, wysoko - 20.0)

    def test_kazdy_ekran_z_kazdym_zasilaniem_i_glosnikiem(self):
        for ekran, zasilanie, glosnik in itertools.product(joker.EKRAN, (joker.ZEWNETRZNE, "pap20b3"), joker.GLOSNIK):
            with self.subTest(ekran=ekran, zasilanie=zasilanie, glosnik=glosnik):
                self.assertEqual([u.tresc for u in walidacja.sprawdz(plan(ekran=ekran, zasilanie=zasilanie, glosnik=glosnik)).uwagi if u.poziom == "blad" or "ugnie" in u.tresc], [])

    def test_klasyczny_ma_przyciski_i_okno_jak_panel_autorow(self):
        p = plan(ekran="1_9")
        okno = element(p, "joker_lcd_19").zlacza[0]
        self.assertEqual((okno.gniazdo["szer"], okno.gniazdo["wys"]), (44.0, 25.0))
        przyciski = [(e["x"], e["y"]) for e in p.projekt["elementy"] if e["typ"] == joker.PRZYCISK]
        x, y = sorted({q[0] for q in przyciski}), sorted({q[1] for q in przyciski})
        self.assertEqual((len(przyciski), len(x), len(y)), (9, 3, 3))
        self.assertEqual({round(b - a, 2) for v in (x, y) for a, b in zip(v, v[1:])}, {21.0})

    def test_szesc_albo_dziewiec_przyciskow_przy_kazdym_malym_ekranie(self):
        for ekran, ile in itertools.product((k for k, e in joker.EKRANY.items() if e.z_przyciskami), joker.PRZYCISKI):
            with self.subTest(ekran=ekran, ile=ile):
                p = plan(ekran=ekran, przyciski=ile)
                self.assertEqual(sum(e["typ"] == joker.PRZYCISK for e in p.projekt["elementy"]), ile)
                self.assertEqual(bledy(p), [])

    def test_plytka_wroom_jest_wieksza_od_lilygo(self):
        modul = lambda ekran: element(plan(ekran=ekran), "joker_lcd_19").postac.w["modul_wys"]
        self.assertGreater(modul("1_9_wroom"), modul("1_9"))

    def test_mini_i_mikro_z_kazdym_ekranem_w_jednym_kawalku(self):
        for wielkosc, ekran, scianki in itertools.product(("mini", "mikro"), joker.EKRAN, ("zebra", "molet_rombowy")):
            with self.subTest(wielkosc=wielkosc, ekran=ekran, scianki=scianki):
                p = plan(wielkosc=wielkosc, ekran=ekran, scianki=scianki)
                self.assertEqual(bledy(p), [])
                self.assertEqual(p.ciecia, {})
                self.assertGreater(p.szafka.w, 2 * p.szafka.h)      # także małe radio jest płaskie

    def test_zaden_zestaw_nie_ma_raczki_na_gorze(self):
        self.assertNotIn("gorny", joker.UCHWYT)
        self.assertNotIn("gorny", radio_uchwyty.W_LISCIE)
        for klucz, g in radio_gotowe.GOTOWE.items():
            self.assertNotEqual(g.parametry.get("radio_uchwyt"), "gorny", klucz)

    def test_wieze_stoja_na_jednej_szufladzie_wtykami_do_tylu(self):
        p = plan(plytek=7)
        wieze = [u for u in p.umieszczone.values() if u.e["typ"].startswith("joker_stos")]
        self.assertEqual({u.e["pietro"] for u in wieze}, {1})
        for u in wieze:
            sma = next(b for b in u.bryly if b.nazwa == "przewody SMA")
            plytka = u.bryly[0]
            self.assertGreaterEqual(sma.dol[1], plytka.gora[1] - 0.01)


class EkranITabliczka(unittest.TestCase):
    def test_ekran_dotykowy_nie_ma_szybki_ma_uszczelke(self):
        czesci = {k.czesc for k in plan().ksztalty}
        self.assertTrue(any(c.startswith(ekran_dotykowy.CZESC) for c in czesci))
        self.assertFalse(any(c.startswith(("szybka_", "oprawa_")) for c in czesci))

    def test_uszczelka_lezy_na_szkle_poza_oknem(self):
        p = plan()
        okno = element(p, "joker_lcd_7").zlacza[0]
        k = next(k for k in p.ksztalty if k.czesc.startswith(ekran_dotykowy.CZESC))
        x0, y0, x1, y1, _, szer = k.dane
        self.assertLessEqual(x1, okno.szklo["szer"] / 2)
        self.assertLessEqual(y1, okno.szklo["wys"] / 2)
        self.assertGreaterEqual(x1 - szer, okno.gniazdo["szer"] / 2 - 0.01)

    def test_gniazdo_tabliczki_nie_przebija_panelu(self):
        p = plan()
        gniazda = [k for k in p.ksztalty if k.opis == tabliczka.OPIS_GNIAZDA and not k.rozszerzenie]
        self.assertTrue(gniazda)
        for k in gniazda:
            self.assertGreaterEqual(k.bryla().gora[1] - -p.p["radio_panel_przod"], -0.01)
            self.assertLessEqual(k.bryla().gora[1], -tabliczka.POD_SPODEM + 0.01)

    def test_pusta_tabliczka_nie_ma_liter(self):
        self.assertFalse(any(k.rodzaj == "tekst" and k.czesc.startswith(tabliczka.CZESC) for k in plan(napis="").ksztalty))
        self.assertTrue(any(k.rodzaj == "tekst" and k.czesc.startswith(tabliczka.CZESC) for k in plan(napis="SQ2KRR").ksztalty))


class Dzielenie(unittest.TestCase):
    def test_spoiny_paneli_i_profilu_sie_mijaja(self):
        p = plan()
        profil = p.ciecia["korpus"][0].punkt[0]
        for panel in ("pokrywa_przod", "pokrywa_tyl"):
            for c in p.ciecia[panel]:
                self.assertGreaterEqual(abs(c.punkt[0] - profil), dzielenie.ODSTEP_SPOIN)

    def test_spoina_przodu_omija_otwory(self):
        for glosnik in joker.GLOSNIKI:
            p = plan(glosnik=glosnik)
            x = p.ciecia["pokrywa_przod"][0].punkt[0]
            for a, b in dzielenie._pola_elementow(p.szafka.panele["przod"]):
                self.assertFalse(a < x < b)

    def test_waska_wersja_zostaje_w_calosci(self):
        for glosnik in ("gora", "brak"):
            p = plan(glosnik=glosnik)
            self.assertEqual(p.ciecia, {})
            korpus = [k.bryla() for k in p.ksztalty if k.czesc == "korpus" and k.dzialanie == DODAJ]
            for i in range(3):
                self.assertLess(max(b.gora[i] for b in korpus) - min(b.dol[i] for b in korpus), STOL)

    def test_inne_radiostacje_dzieli_dopiero_przelacznik(self):
        p = radio_gotowe.nowa("xl", BIBLIOTEKA)
        self.assertEqual(konstrukcja.zbuduj(p).ciecia, {})
        p["parametry"]["radio_podzial"] = True
        q = konstrukcja.zbuduj(p)
        self.assertIn("korpus", q.ciecia)
        self.assertEqual(bledy(q), [])

    def test_sruby_grzbietu_maja_w_czym_trzymac(self):
        p = plan()
        wkret = BIBLIOTEKA.wkrety[dzielenie.SRUBA]
        self.assertGreaterEqual(wkret["dlugosc"] - dzielenie.POD_LBEM, wkret["min_zazebienie"])
        for k in (k for k in p.ksztalty if k.opis == dzielenie.OPIS_SRUBY and k.dzialanie == OTWOR):
            self.assertLess(k.bryla().gora[0], p.szafka.spoiny[0] + dzielenie.ZA_SPOINA)


def na_drukarce(klucz, na_czym):
    p = radio_gotowe.nowa(klucz, BIBLIOTEKA)
    p["parametry"]["drukarka"] = na_czym
    if na_czym == "niska":      # wąski stół przy wysokim druku wymusza trzy kawałki
        p["parametry"].update(drukarka=drukarka.WLASNA, drukarka_x=180.0, drukarka_y=180.0, drukarka_z=260.0)
    return p


class Drukarka(unittest.TestCase):
    def test_wieksza_drukarka_to_mniej_kawalkow(self):
        ile = lambda na_czym: drukarka.ile_kawalkow(konstrukcja.zbuduj(na_drukarce("joker_5", na_czym)), "korpus")
        self.assertEqual([ile(k) for k in ("creality_k2_plus", "bambu_x2d", "stol_220", "stol_180")], [1, 2, 2, 2])
        self.assertEqual(drukarka.ile_kawalkow(konstrukcja.zbuduj(na_drukarce("joker_duzy", "stol_180")), "korpus"), 3)

    def test_zaden_kawalek_nie_jest_szerszy_niz_stol(self):
        for klucz in joker.GOTOWE:
            for na_czym in ("bambu_x2d_dwie", "stol_180", "stol_220", "creality_k1_max"):
                p = konstrukcja.zbuduj(na_drukarce(klucz, na_czym))
                stol, wym = drukarka.pole(p.p).dluzszy, p.szafka
                brzeg = wym.scianka + dzielenie.KOLNIERZ
                for czesc in ("korpus", "pokrywa_przod", "pokrywa_tyl"):
                    if czesc == "pokrywa_tyl" and wym.plecy:
                        continue      # obok akumulatora panel tylny jest krótki
                    if czesc == "pokrywa_przod" and any("wolnego pasa" in t for _, t in drukarka.uwagi(p)):
                        continue      # program sam mówi, że tego przodu na tej drukarce nie będzie
                    x = [-brzeg, *(c.punkt[0] for c in p.ciecia.get(czesc, ())), wym.w + brzeg]
                    with self.subTest(klucz=klucz, na_czym=na_czym, czesc=czesc):
                        self.assertLessEqual(max(b - a for a, b in zip(x, x[1:])), stol + 0.01)
                        self.assertEqual(x, sorted(x))

    def test_za_niska_drukarka_daje_ostrzezenie(self):
        ostrzezenia = lambda na_czym: [t for poziom, t in drukarka.uwagi(konstrukcja.zbuduj(na_drukarce("joker_duzy", na_czym)))]
        self.assertEqual(ostrzezenia("bambu_x2d"), [])
        self.assertEqual(len(ostrzezenia("prusa_mk4")), 1)

    def test_wlasne_wymiary(self):
        p = na_drukarce("joker_duzy", drukarka.WLASNA)
        p["parametry"].update(drukarka_x=400.0, drukarka_y=400.0, drukarka_z=400.0)
        self.assertEqual(konstrukcja.zbuduj(p).ciecia, {})

    def test_ukos_miesci_dluzszy_pret(self):
        pole = drukarka.Pole(252.0, 252.0, 256.0)
        self.assertTrue(pole.miesci(330.0, 20.0, 20.0))
        self.assertFalse(pole.miesci(345.0, 20.0, 20.0))
        self.assertFalse(pole.miesci(100.0, 100.0, 257.0))


@unittest.skipUnless(BRYLY, "Wymaga FreeCAD")
class KawalkiDoDruku(unittest.TestCase):
    def test_kazda_sciana_podgladu_ma_kolor(self):
        """Pusta albo za krótka lista kolorów zamykała FreeCAD z Flatpaka przy każdym Jokerze."""
        import Part
        from enclosure_studio.bryly import elementy
        from enclosure_studio.dokument import obiekty
        bez_bryly = set()
        for klucz in joker.GOTOWE:
            for u in konstrukcja.zbuduj(radio_gotowe.nowa(klucz, BIBLIOTEKA)).umieszczone.values():
                bryly, barwy = elementy.model(u)
                self.assertEqual(len(obiekty.kolory_scian(bryly, barwy, 1.0)), len(Part.makeCompound(bryly).Faces), u.e["typ"])
                bez_bryly |= set() if bryly else {u.e["typ"]}
        self.assertEqual(bez_bryly, {"tabliczka_logo"})

    def test_element_bez_bryly_nie_dostaje_pustych_kolorow(self):
        from types import SimpleNamespace
        from unittest import mock
        import Part
        from enclosure_studio.dokument import obiekty
        widok = SimpleNamespace(ShapeColor=(0.5, 0.5, 0.5, 1.0))
        element = SimpleNamespace(ViewObject=widok, Klucz="e5", Shape=Part.makeCompound([]), Zrodlo=SimpleNamespace(Projekt=""))
        zespol = SimpleNamespace(plan=SimpleNamespace(umieszczone={"e5": None}))
        with mock.patch.object(obiekty, "App", SimpleNamespace(GuiUp=True)), mock.patch.object(obiekty, "zespol_dla", return_value=zespol), \
                mock.patch.object(obiekty.elementy, "model", return_value=([], [])):
            obiekty.pokoloruj_element(element)
        self.assertFalse(hasattr(widok, "DiffuseColor"))

    def test_raport_mowi_co_miesci_sie_na_stole(self):
        import tempfile
        from enclosure_studio.bryly import zespol
        from enclosure_studio.dokument import eksport
        p = na_drukarce("joker_mikro", "bambu_x2d")
        z = zespol.zbuduj(p)
        with tempfile.TemporaryDirectory() as katalog:
            eksport.eksportuj(p, z, katalog, ("step",), klucze=("korpus", "pokrywa_przod"))
            raport = next(open(os.path.join(katalog, n), encoding="utf-8").read() for n in os.listdir(katalog) if "raport" in n)
        self.assertEqual(raport.count("[OK] "), 2)
        self.assertIn(drukarka.nazwa(p["parametry"]), raport)

    def test_kazdy_kawalek_jest_bryla_i_miesci_sie_na_stole(self):
        from enclosure_studio.bryly import dzielenie as tnij, zespol
        from enclosure_studio.bryly.prymitywy import granice
        from enclosure_studio.dokument import eksport
        # Dwie dysze X2D mają najwęższy stół 256 mm, a Ender-3 wymusza dzielenie także wąskich obudów.
        przypadki = [(k, "bambu_x2d_dwie") for k in joker.GOTOWE] + [("joker_mini", "stol_180"), ("joker_waski", "stol_220"), ("joker_5", "stol_220"), ("joker_114", "niska")]
        for klucz, na_czym in przypadki:
            projekt_ = na_drukarce(klucz, na_czym)
            z, pole = zespol.zbuduj(projekt_), drukarka.pole(projekt_["parametry"])
            self.assertEqual(z.raport.bledy, [], klucz)
            for czesc, bryla in z.czesci.items():
                kawalki = tnij.kawalki(z.plan, czesc, bryla)
                self.assertAlmostEqual(sum(s.Volume for s in kawalki), bryla.Volume, delta=0.01 * bryla.Volume, msg=czesc)
                if czesc == "pokrywa_przod" and any("wolnego pasa" in t for _, t in drukarka.uwagi(z.plan)):
                    continue
                for s in kawalki:
                    with self.subTest(klucz=klucz, czesc=czesc):
                        self.assertTrue(s.isValid())
                        if czesc.startswith("pokrywa"):
                            self.assertEqual(len(s.Solids), 1)      # skośna spoina nie może odciąć słupka
                        b = granice(tnij.obok_siebie(eksport.do_druku(czesc, s, z.plan), pole.dluzszy))
                        self.assertTrue(pole.miesci(b.XLength, b.YLength, b.ZLength), f"{b}")
            if "korpus" in z.faktury and "korpus" in z.plan.ciecia:
                for siatka in tnij.kawalki_siatki(z.plan, "korpus", z.faktury["korpus"]):
                    self.assertTrue(siatka.do_mesh().isSolid(), klucz)


if __name__ == "__main__":
    unittest.main()

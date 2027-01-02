"""Panel w standardzie dodatków SQ2KRR i dokumentacja obudowy. Wymaga FreeCAD z oknem; bez niego testy są pomijane.

Uruchomienie: w FreeCAD z otwartym środowiskiem Generator Pudełek, python3 -m unittest discover testy
"""

import os
import sys
import tempfile
import unittest

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))

try:
    import FreeCAD as App
    OKNO = bool(App.GuiUp)
except ImportError:
    OKNO = False

if OKNO:
    from enclosure_studio import dokumentacja_wspolna
    from enclosure_studio.dokument import szablony, zapis
    from enclosure_studio.interfejs import miniatury, studio
    from enclosure_studio.interfejs.dokumentacja_obudowy import dokument
    from enclosure_studio.panel_wspolny import bez_podpowiedzi
    from enclosure_studio.rdzen import montaz
    from enclosure_studio.rdzen import projekt as pr


@unittest.skipUnless(OKNO, "Wymaga FreeCAD z oknem")
class PanelWStandardzie(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.studio = studio.biezace() or studio.otworz()
        cls.panel = cls.studio.panel

    def test_tryb_prosty_numeruje_widoczne_kroki(self):
        self.panel.ustaw_tryb("prosty")
        widoczne = [s for s, _ in self.panel.prosty.kroki if not s.isHidden()]
        self.assertEqual([s.numer for s in widoczne], list(range(1, len(widoczne) + 1)))
        self.assertTrue(all(s.naglowek._krok[:2] == (s.tytul, s.numer) for s in widoczne))
        self.assertFalse(self.panel.wybor_trybu.isChecked())

    def test_przelacznik_trybu_pokazuje_zakladki(self):
        self.panel.wybor_trybu.setChecked(True)
        self.assertEqual(self.panel.tryb, "zaawansowany")
        self.assertFalse(self.panel.zakladki.isHidden())
        self.panel.wybor_trybu.setChecked(False)
        self.assertEqual(self.panel.tryb, "prosty")
        self.assertTrue(self.panel.zakladki.isHidden())

    def test_kazda_kontrolka_ma_opis_w_obu_trybach(self):
        for tryb in ("prosty", "zaawansowany"):
            self.panel.ustaw_tryb(tryb)
            self.assertEqual(bez_podpowiedzi(self.panel), [], tryb)
        self.panel.ustaw_tryb("prosty")

    def test_wybor_ksztaltu_i_profilu_ma_rysunki(self):
        self.assertEqual(set(miniatury.ksztaltow()), set(self.panel.prosty.wybory["ksztalt"].przyciski))
        self.assertEqual(set(miniatury.profili()), set(pr.PROFILE))
        for wybor in (self.panel.prosty.wybory["ksztalt"], self.panel.prosty.profil):
            self.assertTrue(all(not g.icon().isNull() for g in wybor.przyciski.values()))

    def test_glowny_przycisk_stoi_nad_spokojnymi(self):
        uklad = self.panel.przelicz.parentWidget().layout()
        rzad = uklad.itemAt(uklad.indexOf(self.panel.przelicz) + 1).layout()
        self.assertEqual([rzad.itemAt(i).widget() for i in range(rzad.count())], [self.panel.przywroc, self.panel.eksport, self.panel.dokumentacja])


@unittest.skipUnless(OKNO, "Wymaga FreeCAD z oknem")
class DokumentacjaObudowy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.studio = studio.biezace() or studio.otworz()
        cls.studio.otworz_szablon(szablony.lista()[0].klucz)
        assert cls.studio.zastosuj()
        cls.sesja = cls.studio.sesja
        cls.dokument = dokument(cls.sesja)

    def test_czesci_sa_tymi_z_dokumentu_freecad(self):
        dane = zapis.znajdz_projekt(self.sesja.doc)
        drukowane = [c for c in self.dokument.czesci if c.pochodzenie == "druk"]
        self.assertEqual([c.nazwa for c in drukowane], [o.Label for o in zapis.czesci(dane)])
        self.assertTrue(all(c.material for c in drukowane))
        gotowe = [c for c in self.dokument.czesci if c.pochodzenie == "istniejaca"]
        self.assertTrue(gotowe)
        self.assertFalse([c.nazwa for c in gotowe if c.nazwa.startswith("Przewód")])

    def test_montaz_i_zakupy_zgadzaja_sie_z_raportem_eksportu(self):
        plan = self.sesja.zespol.plan
        self.assertEqual(len(self.dokument.kroki), len(montaz.kroki(plan)))
        (_, naglowki, wiersze), = self.dokument.tabele
        self.assertEqual(len(wiersze), len(montaz.lista_wkretow(plan)) + len(montaz.lista_innych(plan)))
        self.assertIn("stopnia ochrony IP", self.dokument.uwagi[-1])

    def test_rysunki_i_pdf(self):
        poprzedni = App.ActiveDocument
        widoki = dokumentacja_wspolna.obrazy(self.dokument)
        self.assertIs(App.ActiveDocument, poprzedni)
        self.assertEqual({"zlozenie", "rozstrzelony", "wnetrze", "ciecie_brylowe"}, set(widoki))
        with tempfile.TemporaryDirectory() as katalog:
            plik = os.path.join(katalog, "obudowa.pdf")
            dokumentacja_wspolna.zapisz_pdf(self.dokument, plik, widoki)
            self.assertGreater(os.path.getsize(plik), 20000)


@unittest.skipUnless(OKNO, "Wymaga FreeCAD z oknem")
class DokumentacjaJokera(unittest.TestCase):
    def test_tabliczka_bez_bryly_nie_zatrzymuje_rysunku(self):
        from enclosure_studio.rdzen import radio_gotowe
        st = studio.biezace() or studio.otworz()
        st._zacznij(radio_gotowe.nowa("joker_mikro", st.sesja.biblioteka, st.sesja.nowy_projekt()))
        self.assertTrue(st.zastosuj())
        d = dokument(st.sesja)
        self.assertTrue(all(c.bryla.BoundBox.isValid() for c in d.czesci))
        self.assertTrue(all(c.przesuniecie is not None for c in d.czesci))
        self.assertTrue(all(v.Length < 2000 for v in dokumentacja_wspolna.rozsuniecia(d.czesci)))


if __name__ == "__main__":
    unittest.main()

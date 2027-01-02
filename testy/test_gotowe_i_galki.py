"""Testy gotowych radiostacji, samoczynnego układu, bieżników, obejm, tłoczeń i widoku rozłożonego, bez FreeCAD."""

import copy
import math
import os
import sys
import unittest
from collections import Counter
from unittest import mock

import numpy as np

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio import jezyk
from enclosure_studio.rdzen import biblioteka, bieznik, galka, konstrukcja, kratka, montaz, obejma, odnosniki, opona_siatka, pietra, powierzchnie, projekt, radio, radio_gotowe, radio_tloczenia, radio_uchwyty, rozstrzelenie, uklad_radia, walidacja
from enclosure_studio.rdzen.ksztalty import DODAJ, TLOCZENIE
from enclosure_studio.rdzen.przestrzen import SWIAT

BIBLIOTEKA = biblioteka.Biblioteka()
ZASOBY = os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek", "zasoby")
OS = galka.Os(6.0, 4.5, 12.0)


def wazne(plan):
    return [u.tresc for u in walidacja.sprawdz(plan).uwagi if u.poziom != "informacja" and u.kod != "niepotwierdzony"]


def zestaw(klucz, **parametry):
    p = radio_gotowe.nowa(klucz, BIBLIOTEKA)
    p["parametry"].update(parametry)
    return p


def element(p, typ):
    return next(e for e in p["elementy"] if e["typ"] == typ)


class Gotowe(unittest.TestCase):
    def test_kazda_gotowa_radiostacja_jest_bez_bledow_i_ostrzezen(self):
        for klucz in radio_gotowe.GOTOWE:
            with self.subTest(klucz):
                bez_rady = [u for u in wazne(konstrukcja.zbuduj(zestaw(klucz))) if "odcięcie przy ok. 15 V" not in u]      # ta rada towarzyszy każdemu akumulatorowi
                self.assertEqual(bez_rady, [])

    def test_profil_ma_obiecana_wielkosc_i_miesci_sie_na_stole(self):
        for klucz, g in radio_gotowe.GOTOWE.items():
            with self.subTest(klucz):
                plan = konstrukcja.zbuduj(zestaw(klucz))
                w = plan.szafka
                self.assertAlmostEqual(w.w + 2 * w.scianka, g.wielkosc[0], delta=0.6)
                self.assertAlmostEqual(w.h + 2 * w.scianka, g.wielkosc[1], delta=0.6)
                korpus = [k.bryla() for k in plan.ksztalty if k.czesc == "korpus" and k.dzialanie == DODAJ]
                boki = [max(b.gora[i] for b in korpus) - min(b.dol[i] for b in korpus) for i in range(3)]
                if plan.ciecia:
                    continue      # szeroki profil wychodzi z druku w kawałkach; ich wielkość sprawdza test_joker
                self.assertLess(max(boki), radio_gotowe.STOL if radio_gotowe.na_zwykly_stol(klucz) else 350.0)

    def test_palak_miesci_sie_na_stole_drukarki(self):
        """Pałąk jest o ok. 50 mm szerszy niż radiostacja, więc na stole 256 mm mieści się tylko po podzieleniu."""
        for klucz in radio_gotowe.GOTOWE:
            plan = konstrukcja.zbuduj(zestaw(klucz))
            if plan.p["radio_uchwyt"] != "palak" or not radio_gotowe.na_zwykly_stol(klucz):
                continue
            with self.subTest(klucz):
                q = radio_uchwyty.palak(plan, plan.szafka)
                ramie = [a for a, _ in q.zarys()]
                self.assertLess(max(ramie) - min(ramie), radio_uchwyty._na_stole(projekt.PARAMETRY))
                caly = q.x1 - q.x0 + 2 * q.gr
                self.assertEqual("palak" in plan.czesci(), caly <= radio_uchwyty._na_stole(projekt.PARAMETRY))
                # Sama rękojeść jest prętem, który można położyć po przekątnej.
                self.assertLess((q.x1 - q.x0 + 2 * q.r) / math.sqrt(2), radio_uchwyty._na_stole(projekt.PARAMETRY))

    def test_palak_bez_preta_zostaje_w_jednym_kawalku(self):
        plan = konstrukcja.zbuduj(zestaw("polowa", radio_palak_pret="brak"))
        self.assertIn("palak", plan.czesci())
        self.assertTrue(any("wybierz stalowy pręt" in u for u in wazne(plan)))

    def test_kazdy_zestaw_i_kazda_galka_maja_obrazek(self):
        for katalog, nazwy in (("radiostacje", radio_gotowe.GOTOWE), ("galki", galka.GOTOWE), ("biezniki", bieznik.WZORY), ("obejmy", obejma.RODZAJE)):
            for nazwa in nazwy:
                self.assertTrue(os.path.exists(os.path.join(ZASOBY, katalog, nazwa + ".png")), f"{katalog}/{nazwa}")

    def test_wielkosc_mozna_zmienic_bez_ruszania_elementow(self):
        p = zestaw("przenosna")
        typy = Counter(e["typ"] for e in p["elementy"])
        radio_gotowe.zastosuj(p, "duza", BIBLIOTEKA, wyposazenie=False)
        self.assertEqual(Counter(e["typ"] for e in p["elementy"]), typy)
        self.assertEqual(p["parametry"]["radio_szer"], radio_gotowe.GOTOWE["duza"].wielkosc[0])
        self.assertEqual(wazne(konstrukcja.zbuduj(p)), [])

    def test_kazdy_zestaw_moze_dostac_inne_scianki(self):
        for wyglad in (powierzchnie.GLADKA, radio_gotowe.Z_ZEBRAMI, "plaster_miodu"):
            with self.subTest(wyglad):
                p = radio_gotowe.nowa("polowa", BIBLIOTEKA, scianki=wyglad)
                self.assertEqual({f["wzor"] for f in powierzchnie.przypisane(p).values()}, set() if wyglad != "plaster_miodu" else {"plaster_miodu"})
                self.assertEqual(p["parametry"]["radiator"] != "brak", wyglad == radio_gotowe.Z_ZEBRAMI)
                self.assertEqual(wazne(konstrukcja.zbuduj(p)), [])

    def test_zestaw_powstaje_w_kazdym_jezyku(self):
        """Biblioteka tłumaczy także nazwy rozmiarów, więc „57 mm” po rosyjsku nazywa się inaczej."""
        for kod in ("en", "ru"):
            with mock.patch.object(jezyk, "jezyk", lambda: kod):
                obca = biblioteka.Biblioteka()
                for klucz, g in radio_gotowe.GOTOWE.items():
                    for typ, rozmiar in g.warianty.items():
                        self.assertIn(jezyk.T(rozmiar), [w["nazwa"] for w in obca.podzespoly[typ]["warianty"]], (kod, klucz))
                p = radio_gotowe.nowa("biurkowa", obca)
                self.assertEqual(element(p, "glosnik_okragly")["wariant"], jezyk.T("57 mm"))

    def test_wersje_z_wentylatorami_nie_udaja_szczelnych(self):
        for klucz, g in radio_gotowe.GOTOWE.items():
            if uklad_radia.WENTYLATOR in g.elementy:
                self.assertFalse(zestaw(klucz)["parametry"]["uszczelnienie"], klucz)


class Samouklad(unittest.TestCase):
    def test_nowy_element_staje_w_wolnym_miejscu(self):
        p = zestaw("bazowa")
        for typ in ("potencjometr_16", "przycisk_metal_m10", "sma_panelowe"):
            przed = copy.deepcopy(p)
            projekt.dodaj_element(p, BIBLIOTEKA.podzespoly[typ])
            uklad_radia.po_zmianie(przed, p)
            self.assertTrue(p["parametry"]["radio_samouklad"])
            self.assertEqual([u.tresc for u in walidacja.sprawdz(konstrukcja.zbuduj(p)).bledy], [], typ)

    def test_szyny_omijaja_glosnik_na_boku(self):
        """Szyna obok głośnika sięga od ścianki aż do szuflady, więc bez przerwy przeszłaby przez niego na wylot."""
        for bok in ("lewo", "prawo"):
            p = zestaw("przenosna")
            glosnik = element(p, "glosnik_okragly")
            uklad_radia.przenies(p, glosnik, bok)
            uklad_radia.uloz(p)
            plan = konstrukcja.zbuduj(p)
            szyny = [k.bryla() for k in plan.ksztalty if k.opis == radio.SZYNA]
            pierscien = [k.bryla() for k in plan.ksztalty if k.czesc == f"glosnik_{glosnik['id']}" and k.dzialanie == DODAJ]
            for b in (*plan.umieszczone[glosnik["id"]].wewnetrzne(), *pierscien):
                for s in szyny:
                    self.assertFalse(all(b.dol[i] < s.gora[i] - 0.05 and s.dol[i] < b.gora[i] - 0.05 for i in range(3)), bok)
            self.assertEqual([u for u in wazne(plan) if "zachodzi" in u], [])

    def test_reczne_przesuniecie_wylacza_ukladanie(self):
        p = zestaw("przenosna")
        przed = copy.deepcopy(p)
        element(p, "enkoder_optyczny_38")["x"] += 5.0
        ustawione = [(e["x"], e["y"]) for e in p["elementy"]]
        uklad_radia.po_zmianie(przed, p)
        self.assertFalse(p["parametry"]["radio_samouklad"])
        self.assertEqual([(e["x"], e["y"]) for e in p["elementy"]], ustawione)

    def test_stary_projekt_zachowuje_uklad_i_naroza(self):
        p = zestaw("przenosna")
        p["schemat"] = 11
        p["parametry"].pop("radio_samouklad")
        p["parametry"].update(promien=12.0, sciana=3.0)
        nowy = projekt.z_json(projekt.do_json({**p, "schemat": 11}).replace(f'"schemat": {projekt.SCHEMAT}', '"schemat": 11'))
        self.assertFalse(nowy["parametry"]["radio_samouklad"])
        self.assertEqual(nowy["parametry"]["promien"], 6.0)


class Opony(unittest.TestCase):
    def ustawienia(self, wzor, gr=None, **zmiany):
        return galka.pelne(galka.z_opona(wzor, gr or max(2.4, galka.najciensza_opona(wzor)), **zmiany))

    def test_kazdy_bieznik_miesci_sie_na_duzej_i_na_malej_galce(self):
        for wzor in bieznik.WZORY:
            for sr, wys in ((50.0, 24.0), (22.0, 16.0)):
                with self.subTest(wzor=wzor, sr=sr):
                    g, uwagi = galka.policz(self.ustawienia(wzor), sr, wys, 0.6, OS)
                    self.assertTrue(g.opona)
                    self.assertEqual([u for u in uwagi if u[0] == "ostrzezenie"], [])

    def test_grubsza_guma_siedzi_w_glebszym_podcieciu(self):
        dna = [galka.policz(self.ustawienia("gladka", gr), 40.0, 26.0, 0.6, OS)[0].opona[2] for gr in (1.6, 3.0, 5.0)]
        self.assertEqual([round(20.0 - d, 2) for d in dna], [1.6, 3.0, 5.0])

    def test_pod_rowkiem_zawsze_zostaje_guma(self):
        u = self.ustawienia("kostka", 1.6, bieznik_gl=4.0)
        self.assertAlmostEqual(1.6 + galka.OPONA_WYSTAJE - galka.najglebszy_bieznik(u), bieznik.POD_ROWKIEM)

    def test_opona_ze_wzorem_ze_scianki_jest_zamknieta_siatka(self):
        for wzor in bieznik.ZE_SCIANEK:
            with self.subTest(wzor):
                g, _ = galka.policz(self.ustawienia(wzor), 30.0, 18.0, 0.6, OS)
                punkty, trojkaty = next(iter(opona_siatka.z_ksztaltow(galka.ksztalty(g, "g", SWIAT), 20000).values()))
                krawedzie = np.concatenate([trojkaty[:, [0, 1]], trojkaty[:, [1, 2]], trojkaty[:, [2, 0]]])
                # W zamkniętej siatce każdą krawędź przechodzi się dokładnie raz w każdą stronę.
                w_te, w_tamte = ({tuple(k) for k in krawedzie[:, kolejnosc].tolist()} for kolejnosc in ([0, 1], [1, 0]))
                self.assertEqual(len(w_te), len(krawedzie))
                self.assertEqual(w_te, w_tamte)
                a, b, c = (punkty[trojkaty[:, i]] for i in range(3))
                self.assertGreater(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6, 0.0)


class Obejmy(unittest.TestCase):
    def test_waska_obejma_poszerza_sie_na_cyfry_i_diody(self):
        for rodzaj, najmniej in (("skala", obejma.NA_CYFRY), ("swiatlo", obejma.NA_LUKI)):
            uwagi = []
            o = obejma.policz(galka.pelne({"obejma": rodzaj, "obejma_szer": 2.0}), 10.0, 5.0, "", uwagi)
            self.assertAlmostEqual(o.r - o.r_wew, najmniej)
            self.assertEqual(len(uwagi), 1)

    def test_skala_rosnie_zgodnie_z_ruchem_wskazowek(self):
        for skala in obejma.SKALE:
            o = obejma.policz(galka.pelne({"obejma": "skala", "obejma_skala": skala}), 10.0, 0.0, "", [])
            katy = [k for k, _, _ in obejma.kreski(o)]
            self.assertEqual(katy, sorted(katy, reverse=True), skala)

    def test_diody_stoja_w_srodku_lukow_i_nie_za_rzadko(self):
        for luki, luk in ((1, 150.0), (2, 70.0), (4, 80.0)):
            o = obejma.policz(galka.pelne({"obejma": "swiatlo", "obejma_luki": luki, "obejma_luk": luk}), 26.0, 0.0, "", [])
            wew, zew = o.promien_lukow
            diody = o.diody()
            self.assertEqual(len(diody) % luki, 0)
            for x, y in diody:
                self.assertAlmostEqual(math.hypot(x, y), (wew + zew) / 2)
            dlugosc = math.radians(o.luk) * (wew + zew) / 2
            self.assertLessEqual(dlugosc / (len(diody) / luki), obejma.NA_DIODE + 1e-6)

    def test_miejsce_na_panelu_obejmuje_obejme(self):
        u = galka.pelne({"obejma": "kolnierz", "obejma_szer": 6.0})
        g, _ = galka.policz(u, 20.0, 16.0, 0.6, OS)
        self.assertGreaterEqual(galka.zasieg_z_obejma(u, 20.0), g.obejma.r)

    def test_raczke_na_gorze_przykreca_sie_do_pustego_profilu(self):
        """Jej śruby wchodzą od środka, więc po wsunięciu szuflad nikt by do nich nie sięgnął."""
        tytuly = [k.tytul for k in montaz.kroki(konstrukcja.zbuduj(zestaw("retro", radio_uchwyt="gorny", radio_boki="brak")))]
        raczka = tytuly.index("Przykręć rączkę na górze")
        self.assertLess(raczka, min(i for i, t in enumerate(tytuly) if t.startswith(("Szuflada", "Zamknij", "Wsuń szuflady"))))

    def test_jednakowe_elementy_to_jeden_krok_montazu(self):
        tytuly = [k.tytul for k in montaz.kroki(konstrukcja.zbuduj(zestaw("biurkowa")))]
        self.assertIn("Przód: M8 metal × 21", tytuly)
        self.assertEqual(len(tytuly), len(set(tytuly)))

    def test_dioda_trafia_na_liste_zakupow(self):
        plan = konstrukcja.zbuduj(zestaw("przenosna"))
        diody = sum(len(k.dane[0].diody()) for k in plan.ksztalty if k.rodzaj == "swiecace_luki")
        self.assertGreater(diody, 0)
        self.assertIn(diody, [ile for ile, opis in montaz.lista_innych(plan) if "dioda LED 3 mm" in opis])


class Scianki(unittest.TestCase):
    def test_wzor_na_radiostacji_zdejmuje_zebra(self):
        p = zestaw("terenowa")
        powierzchnie.przypisz(p, "kratka", ("lewa", "prawa"))
        self.assertEqual(p["parametry"]["radiator"], "brak")
        self.assertEqual(set(powierzchnie.przypisane(p)), {"lewa", "prawa"})

    def test_wzor_dostaja_tylko_boki_i_gora(self):
        self.assertEqual(set(powierzchnie.dostepne(zestaw("przenosna"))), {"pokrywa", "lewa", "prawa"})

    def test_tloczenia_mieszcza_sie_miedzy_kolnierzami(self):
        for rodzaj in ("plus", "krzyz", "krzyz_ramka", "ramka", "pasy"):
            with self.subTest(rodzaj):
                plan = konstrukcja.zbuduj(zestaw("retro", radio_tloczenia=rodzaj, radio_uchwyt="brak"))
                listwy = [k.bryla() for k in plan.ksztalty if k.opis == TLOCZENIE]
                self.assertTrue(listwy)
                for b in listwy:
                    naroza = b.naroza()
                    self.assertGreater(min(q[1] for q in naroza), 0.0)
                    self.assertLess(max(q[1] for q in naroza), plan.szafka.dl)

    def test_szczeliny_omijaja_tloczenia(self):
        p = zestaw("domowa", radiator="brak", radio_tloczenia="krzyz", naroza="okragle", zebra=False)
        plan = konstrukcja.zbuduj(p)
        listwy = [k for k in plan.ksztalty if k.opis == TLOCZENIE and k.bryla().dol[0] < 0]
        szczeliny = [k.bryla() for k in plan.ksztalty if k.opis == "szczelina" and k.czesc == "korpus" and k.bryla().gora[0] < 5.0]
        self.assertTrue(listwy)
        self.assertTrue(szczeliny)
        wolne = radio_tloczenia.omija(listwy, (1, 2))
        self.assertTrue(all(wolne(b.dol[1], b.dol[2], b.gora[1], b.gora[2]) for b in szczeliny))

    def test_zaokraglenie_zostawia_material_w_narozu(self):
        for s in (2.4, 3.0, 4.0):
            r, wew = pietra.naroze({"promien": 20.0, "sciana": s}), pietra.NAROZE_WEW
            grubosc = s * math.sqrt(2) + (wew - r) * (math.sqrt(2) - 1)
            self.assertGreaterEqual(grubosc, 0.79 * s)

    def test_kazda_kratka_ma_otwory_a_oprawa_wlasna_czesc(self):
        for wzor in kratka.WZORY:
            for oprawa in kratka.OPRAWY:
                with self.subTest(wzor=wzor, oprawa=oprawa):
                    p = zestaw("glosnik")
                    e = element(p, uklad_radia.GLOSNIK)
                    e["zlacza"].setdefault("panel", {}).update(kratka=wzor, oprawa=oprawa)
                    plan = konstrukcja.zbuduj(p)
                    self.assertTrue([k for k in plan.ksztalty if k.opis == "kratka"])
                    self.assertEqual(f"ramka_glosnika_{e['id']}" in plan.czesci(), oprawa != "brak")

    def test_pelny_kolnierz_obejmuje_wszystkie_sruby(self):
        for klucz in ("przenosna", "retro", "biurkowa"):
            for nr in pietra.KONCE:
                plan = konstrukcja.zbuduj(zestaw(klucz)).szafka.panele[nr].plan
                rama = max((k for k in plan.ksztalty if k.czesc == "pokrywa" and k.opis == "ucho śruby"), key=lambda k: k.dane[2] - k.dane[0])
                x0, y0, x1, y1, r = rama.dane
                leb = plan.polaczenie_pokrywy.wkret["srednica_lba"] / 2
                for x, y in plan.sruby:
                    dx, dy = max(x0 + r - x, x - x1 + r, 0.0), max(y0 + r - y, y - y1 + r, 0.0)
                    do_brzegu = r - math.hypot(dx, dy) if dx and dy else min(x - x0, x1 - x, y - y0, y1 - y)
                    self.assertGreater(do_brzegu, leb + 0.6)

    def test_raczka_na_gorze_ma_stopy_na_srodku_i_ustepuja_jej_tloczenia(self):
        plan = konstrukcja.zbuduj(zestaw("retro", radio_uchwyt="gorny", radio_boki="brak"))      # już tylko w starszych projektach
        raczka = next(k.bryla() for k in plan.ksztalty if k.czesc == "rekojesc" and k.dzialanie == DODAJ)
        self.assertAlmostEqual((raczka.dol[0] + raczka.gora[0]) / 2, plan.szafka.w / 2, places=3)
        self.assertGreater(raczka.dol[2], plan.szafka.h)
        self.assertEqual(sum(ile for ile, opis in montaz.lista_innych(plan) if "M4" in opis), 8)


class NaPanelu(unittest.TestCase):
    def test_czolo_miernika_lezy_na_licu_panelu_kazdej_grubosci(self):
        for grubosc in (3.0, 5.4, 8.0):
            p = zestaw("retro", radio_panel_przod=grubosc)
            plan = konstrukcja.zbuduj(p)
            u = plan.umieszczone[element(p, "miernik_wskazowkowy")["id"]]
            czolo = next(b for b in u.bryly if b.nazwa == "czoło")
            self.assertAlmostEqual(czolo.gora[1], -grubosc, places=3)

    def test_klawiatura_na_galce_to_blad(self):
        p = zestaw("wojskowa")
        klawiatura, galka_ = element(p, "klawiatura_membranowa_4x4"), element(p, "enkoder_optyczny_38")
        uklad_radia.postaw(p, galka_, klawiatura["x"], klawiatura["y"] + 40.0)
        self.assertTrue([u for u in walidacja.sprawdz(konstrukcja.zbuduj(p)).bledy if "zachodzi na" in u.tresc])

    def test_zestaw_ze_zdjec_ma_stale_rozmieszczenie(self):
        for klucz, g in radio_gotowe.GOTOWE.items():
            p = zestaw(klucz)
            self.assertEqual(p["parametry"]["radio_samouklad"], not g.miejsca, klucz)
            for typ, punkty in g.miejsca.items():
                self.assertEqual(sum(e["typ"] == typ and pietra.pietro(p, e) in pietra.PANELE for e in p["elementy"]), len(punkty), f"{klucz}: {typ}")


class Rozlozenie(unittest.TestCase):
    def granice(self, plan):
        wynik = {}
        for k in (k for k in plan.ksztalty if k.dzialanie == DODAJ):
            b = k.bryla()
            od, do = wynik.get(k.czesc, (b.dol, b.gora))
            wynik[k.czesc] = tuple(map(min, od, b.dol)), tuple(map(max, do, b.gora))
        return wynik

    def test_czesci_jada_w_strone_z_ktorej_sie_je_montuje(self):
        plan = konstrukcja.zbuduj(zestaw("przenosna"))
        granice = self.granice(plan)
        o_ile = rozstrzelenie.przesuniecia(plan, granice)
        self.assertEqual(o_ile["korpus"], (0.0, 0.0, 0.0))
        self.assertLess(o_ile["pokrywa_przod"][1], 0.0)
        self.assertGreater(o_ile["pokrywa_tyl"][1], 0.0)
        self.assertLess(o_ile["nozki"][2], 0.0)

    def test_po_rozlozeniu_nic_na_siebie_nie_zachodzi(self):
        plan = konstrukcja.zbuduj(zestaw("tuner"))
        granice = self.granice(plan)
        o_ile = rozstrzelenie.przesuniecia(plan, granice)
        po = {k: tuple(tuple(v + d for v, d in zip(p, o_ile[k])) for p in g) for k, g in granice.items() if not k.startswith("szuflada")}
        for a in po:
            for b in po:
                if a < b:
                    wspolne = [min(po[a][1][i], po[b][1][i]) - max(po[a][0][i], po[b][0][i]) for i in range(3)]
                    self.assertLess(min(wspolne), 0.6, f"{a} i {b}")

    def test_kolka_na_rysunku_nie_zachodza_na_siebie(self):
        zasiegi = {str(n): ((10.0 + n, 90.0), (10.0 + n, 10.0)) for n in range(12)}
        wynik = odnosniki.rozmiesc(zasiegi, 200.0, 100.0, 12.0)
        for strona in ("gora", "dol"):
            xs = sorted(x for s, x, _ in wynik.values() if s == strona)
            self.assertTrue(all(b - a >= 12.0 - 1e-6 for a, b in zip(xs, xs[1:])))

    def test_jednakowe_czesci_maja_jeden_numer(self):
        p = odnosniki.pozycje([("raczka_1", "Rączka", "PETG"), ("raczka_2", "Rączka", "PETG"), ("nozki", "Nóżki", "TPU")])
        self.assertEqual([(q.numer, q.ile) for q in p], [(1, 2), (2, 1)])


if __name__ == "__main__":
    unittest.main()

"""Model projektu: zwykły słownik zapisywany w FCStd i w przenośnym JSON.

Pracujemy na słowniku, a nie na zamkniętych klasach, żeby pola dopisane
przez nowszą wersję dodatku przetrwały odczyt i zapis w starszej.
"""

import copy
import json

from .. import WERSJA
from . import biblioteka as bib
from . import akumulator, pancerz, pietra, styk
from enclosure_studio.jezyk import T, jezyk, znak

FORMAT = "EnclosureStudio"
# 3: słupy, dławiki, ramka szybki i przyciski; 4: światła diod i koszyki; 5: wnęki uszczelek złączy; 6: gniazdo anteny, gwint metryczny
# i uszczelki otworów. Starsza wersja by ich nie narysowała. Od 1.0 schemat rośnie tylko razem z pierwszą liczbą numeru wersji.
# 7: obudowa rurowa, części oznaczone jako wydrukowane i poprawki z wydruku.
# 8: kompaktowe dekielki, niezrozumiałe dla starszych wersji.
# 9: żebrowanie jak w radiatorze; starsza wersja narysowałaby obudowę bez niego.
# 10: szafka z szufladami; starsza wersja postawiłaby wszystkie piętra jedno na drugim.
# 11: radiostacja z panelami i drukowane gałki z generatora; starsza wersja nie zna ani jednego, ani drugiego.
# 12: bieżniki opon i panele radiostacji, które układają się same; starsza wersja narysowałaby inną gałkę.
# 13: komora akumulatora pod dnem; starsza wersja zbudowałaby samo pudełko bez niej.
# 14: akumulator w tylnym narożu radiostacji; starsza wersja nie zna takiego miejsca.
# 15: tabliczka z logo, śruby od spodu i okno ekranu dotykowego; starsza wersja narysowałaby ten sam projekt bez nich.
SCHEMAT = 15

PARAMETRY = {
    "ksztalt": "prostokatna", "rura_wnetrze": "szuflada", "rura_sr": 0.0, "rura_dl": 0.0, "rura_sciana": 3.0,
    "szuflada_gr": 3.0, "szuflada_przy": "brak", "luz_szyn": 0.3,
    "dekielek_lewy": "auto", "dekielek_prawy": "auto", "dekielek_gr": 5.0, "dekielek_gwint": 12.0, "luz_dekielka": 0.2, "dekielek_uchwyt": "zlobki",
    "dekielek_nos_sr": 8.0, "dekielek_nos_dl": 8.0, "dekielek_nos_otwor": 5.0, "dekielek_stozek_dl": 0.0,
    "rura_usz_gr": 2.0, "rura_usz_scisk": 25.0,
    "szafka_pietra": 3, "szafka_przod": "y-", "szafka_sciana": 2.4, "szafka_polka": 2.0, "szafka_tyl_gr": 2.4, "szafka_promien": 4.0, "szafka_szer": 0.0, "szafka_gl": 0.0,
    "szafka_prowadzenie": "rowki", "szafka_listwa": 4.0, "szafka_luz_bok": 0.4, "szafka_luz_pion": 0.4, "szafka_zatrzask": 0.4,
    "szafka_czola": "wspolna", "szafka_szczelina": 0.5, "szafka_czolo_r": 1.5, "szafka_czolo_faza": 0.6,
    "szafka_tyl": "pelny", "szafka_przewody": "tyl", "szafka_szyb": 0.0, "szafka_wyjscie": "tyl_dol", "szafka_wyjscie_sr": 8.0,
    "szafka_wentylacja": "brak", "szafka_mocowanie": "brak", "szafka_nozki": False, "szafka_nozka_sr": 10.0,
    "pietro_wys": 0.0, "pietro_scianka": 2.4, "pietro_dno_gr": 2.4, "pietro_dno": "pelne", "pietro_bok_wys": 6.0, "pietro_czolo": "pelne",
    "pietro_uchwyt": "wyciecie", "pietro_uchwyt_szer": 24.0, "pietro_uchwyt_x": 0.0, "pietro_uchwyt_sr": 4.0, "pietro_blokada": "zatrzask", "pietro_stop": True,
    "pietro_etykieta": "numer", "pietro_etykieta_wys": 5.0,
    "pietro_przepust": "wyciecie", "pietro_przepust_szer": 20.0, "pietro_przepust_wys": 8.0, "pietro_przepust_x": 0.0,
    "radio_szer": 0.0, "radio_wys": 0.0, "radio_gl": 0.0, "radio_panel_przod": 5.0, "radio_panel_tyl": 4.5, "radio_zapas": 6.0, "radio_samouklad": True, "radio_podzial": False, "drukarka": "stol_256", "drukarka_x": 256.0, "drukarka_y": 256.0, "drukarka_z": 256.0,
    "radio_podpora": "skladana", "radio_podpora_kat": 12.0, "radio_nozka_wys": 9.0, "radio_nozka_sr": 14.0,
    "radio_boki": "brak", "radio_boki_sposob": "nakretka", "radio_boki_ile": 1, "radio_boki_rozstaw": 40.0, "radio_boki_od_przodu": 0.0, "radio_boki_wys": 0.0,
    "radio_uchwyt": "brak", "radio_palak_sr": 28.0, "radio_palak_gr": 12.0, "radio_palak_pret": "m6", "radio_palak_budowa": "sam", "radio_palak_pozycja": "podstawka", "radio_luz_zebow": 0.35, "radio_masa": 3.0,
    "radio_raczki": "brak", "radio_raczki_sr": 22.0, "radio_raczki_wysieg": 50.0, "radio_wentylacja": "brak",
    "barwy": "grafit", "aku_styl": "gladki",
    "radio_tloczenia": "brak", "radio_tloczenia_gdzie": "gora_boki", "radio_tloczenia_szer": 8.0, "radio_tloczenia_wys": 1.6,
    "sciana": 2.4, "dno": 2.4, "pokrywa": 3.0, "promien": 4.0,
    "krawedz_dna": "faza", "krawedz_dna_wym": 1.0, "krawedz_pokrywy": "faza", "krawedz_pokrywy_wym": 1.0, "krawedz_styku": 0.3,
    "luz_plytki": 0.3, "odstep_elementow": 1.0, "luz_pokrywy": 0.5,
    "zakladka": 2.4, "luz_zakladki": 0.2,
    "rodzaj_pokrywy": "wkrety", "wkret_pokrywy": "sruba_m3x10", "polozenie_srub": "wewnatrz", "rozstaw_srub": 110.0,
    "uszczelnienie": False, "styk_pokrywy": "listwa",
    "uszczelka_przekroj": "prostokatny", "uszczelka_szer": 2.4, "uszczelka_wys": 2.5, "uszczelka_scisk": 20.0,
    "uszczelka_wypelnienie_rowka": 90.0, "uszczelka_material": "tpu95a", "uszczelka_gestosc": 40.0, "rowek_brzeg": 1.4,
    "uszczelka_dodatek": 0.0, "uszczelki_zlaczy": False, "uszczelki_otworow": False, "uszczelki_pokrywy": False,
    "szybka_usz_szer": 2.2, "szybka_usz_wys": 1.6, "szybka_usz_scisk": 20.0, "szybka_usz_dodatek": 0.0,
    "szybka": False, "szybka_gr": 2.0, "szybka_zakladka": 3.0, "szybka_uszczelka": 1.0, "okno_margines": 0.8, "mocowanie_szybki": "klejona", "wkret_ramki": "wkret_2x10",
    "wentylacja": "brak", "szczelina_szer": 1.8, "szczelina_dl": 14.0, "szczelina_odstep": 2.4,
    "zebra": False, "zebro_wys": 1.4, "zebro_szer": 2.4, "zebro_rozstaw": 12.0,
    "radiator": "brak", "radiator_wys": 6.0, "radiator_gr": 2.0, "radiator_przerwa": 4.0,
    "zebra_pelne": False, "naroza": "okragle", "cokol": False, "cokol_wys": 5.0,
    "ramka_okna": False, "ramka_okna_wys": 1.6, "ramka_okna_szer": 3.0,
    "luz_gwintu": 0.15, "luz_anteny": 0.15, "podkladki_dlawikow": True, "podkladka_gr": 1.5, "luz_prowadnicy": 0.25, "luz_swiatlowodu": 0.1, "barwa_pokrywy": "nieznana",
    "oslony_zlaczy": False, "oslona_wys": 5.0, "narozniki_tpu": False, "naroznik_gr": 2.0,
    "uszy": "brak", "ucho_otwor": 4.5,
    "stopki_slupkow": False, "stopka_wym": 1.5, "pachwiny_dna": False, "pachwina_wym": 1.6, "kolnierze_zlaczy": False, "kolnierz_wys": 1.0,
    "napis": "", "napis_wys": 6.0, "napis_gleb": 0.6, "napis_x": 0.0, "napis_y": 0.0, "napis_auto": False, "napis_czcionka": "plex",
    "min_dx": 0.0, "min_dy": 0.0, "min_dz": 0.0, "max_dx": 0.0, "max_dy": 0.0, "max_dz": 0.0,
    "kompensacja_otworow": 0.0, "material": "PETG", "dysza": 0.4, "orientacja_pokrywy": "auto",
    "limit_trojkatow": 800.0, "dokladnosc_faktur": "normalna",
}

OPISY = {
    "rura_sr": (T("Średnica zewnętrzna rury (0 = najmniejsza)"), "mm", 0.0, 200.0), "rura_dl": (T("Długość rury (0 = najkrótsza)"), "mm", 0.0, 400.0),
    "rura_sciana": (T("Ścianka rury"), "mm", 2.4, 6.0), "szuflada_gr": (T("Grubość szuflady"), "mm", 2.0, 6.0), "luz_szyn": (T("Luz szuflady i płytek w szynach"), "mm", 0.1, 1.0),
    "dekielek_gr": (T("Grubość dekielka"), "mm", 4.0, 10.0), "dekielek_gwint": (T("Długość gwintu dekielka"), "mm", 8.0, 25.0), "luz_dekielka": (T("Luz gwintu dekielka na stronę"), "mm", 0.05, 0.6),
    "dekielek_nos_sr": (T("Średnica nosa sondy/stożka"), "mm", 5.0, 20.0),
    "dekielek_nos_dl": (T("Długość nosa sondy"), "mm", 3.0, 30.0),
    "dekielek_nos_otwor": (T("Średnica kieszeni czujnika"), "mm", 1.0, 15.0),
    "dekielek_stozek_dl": (T("Długość stożka (0 = automatyczna)"), "mm", 0.0, 60.0),
    "rura_usz_gr": (T("Grubość uszczelki dekielka"), "mm", 1.0, 4.0), "rura_usz_scisk": (T("Ścisk uszczelki dekielka"), "%", 10.0, 40.0),
    "szafka_sciana": (T("Ścianki obudowy"), "mm", 1.6, 6.0), "szafka_polka": (T("Grubość półek i listew"), "mm", 1.2, 5.0), "szafka_tyl_gr": (T("Tylna ścianka obudowy"), "mm", 1.6, 6.0),
    "szafka_promien": (T("Promień naroży obudowy"), "mm", 0.0, 20.0), "szafka_szer": (T("Szerokość obudowy (0 = najmniejsza)"), "mm", 0.0, 400.0), "szafka_gl": (T("Głębokość obudowy (0 = najmniejsza)"), "mm", 0.0, 400.0),
    "szafka_listwa": (T("Szerokość listew i rowków"), "mm", 2.0, 12.0), "szafka_luz_bok": (T("Luz szuflady po bokach"), "mm", 0.1, 1.5), "szafka_luz_pion": (T("Luz szuflady w pionie"), "mm", 0.1, 2.0),
    "szafka_zatrzask": (T("Siła zatrzasku"), "mm", 0.2, 1.0), "szafka_szczelina": (T("Szczelina między czołami"), "mm", 0.2, 2.0),
    "szafka_czolo_r": (T("Promień naroży czoła"), "mm", 0.0, 10.0), "szafka_czolo_faza": (T("Faza czoła"), "mm", 0.0, 2.0),
    "szafka_szyb": (T("Głębokość szybu na przewody (0 = dobierz)"), "mm", 0.0, 80.0), "szafka_wyjscie_sr": (T("Średnica wyjścia przewodów"), "mm", 3.0, 30.0), "szafka_nozka_sr": (T("Średnica nóżek"), "mm", 5.0, 20.0),
    "pietro_wys": (T("Wysokość wnętrza szuflady (0 = z zawartości)"), "mm", 0.0, 150.0), "pietro_scianka": (T("Ścianki szuflad i pokrywa albo czoło"), "mm", 1.6, 5.0), "pietro_dno_gr": (T("Dno szuflady"), "mm", 1.2, 5.0),
    "pietro_bok_wys": (T("Wysokość boków szuflady (0 = pełna)"), "mm", 0.0, 100.0), "pietro_uchwyt_szer": (T("Szerokość uchwytu"), "mm", 10.0, 80.0), "pietro_uchwyt_x": (T("Uchwyt: przesunięcie w bok"), "mm", -150.0, 150.0),
    "pietro_uchwyt_sr": (T("Otwór na kupioną gałkę"), "mm", 2.0, 8.0), "pietro_etykieta_wys": (T("Wysokość liter na czole"), "mm", 3.0, 20.0),
    "pietro_przepust_szer": (T("Szerokość przepustu na przewody"), "mm", 4.0, 80.0), "pietro_przepust_wys": (T("Wysokość przepustu na przewody"), "mm", 3.0, 30.0), "pietro_przepust_x": (T("Przepust: przesunięcie w bok"), "mm", -150.0, 150.0),
    "radio_szer": (T("Szerokość radiostacji (0 = najmniejsza)"), "mm", 0.0, 400.0), "radio_wys": (T("Wysokość radiostacji (0 = najmniejsza)"), "mm", 0.0, 300.0), "radio_gl": (T("Głębokość radiostacji (0 = najmniejsza)"), "mm", 0.0, 400.0),
    "radio_panel_przod": (T("Grubość przedniego panelu"), "mm", 2.4, 8.0), "radio_panel_tyl": (T("Grubość tylnego panelu"), "mm", 2.4, 8.0), "radio_zapas": (T("Miejsce na przewody za panelami"), "mm", 0.0, 40.0),
    "radio_podpora_kat": (T("Kąt uniesienia przodu"), "°", 3.0, 25.0), "radio_nozka_wys": (T("Wysokość nóżek"), "mm", 5.0, 25.0), "radio_nozka_sr": (T("Średnica nóżek"), "mm", 8.0, 25.0),
    "radio_palak_sr": (T("Średnica rękojeści pałąka"), "mm", 20.0, 40.0), "radio_palak_gr": (T("Grubość ramion pałąka"), "mm", 8.0, 20.0), "radio_masa": (T("Masa gotowej radiostacji"), "kg", 0.5, 20.0), "radio_luz_zebow": (T("Luz zębów pałąka"), "mm", 0.1, 0.8),
    "radio_raczki_sr": (T("Średnica rączek z przodu"), "mm", 16.0, 32.0), "radio_raczki_wysieg": (T("Wysięg rączek od panelu"), "mm", 25.0, 80.0),
    "radio_tloczenia_szer": (T("Szerokość tłoczenia"), "mm", 4.0, 20.0), "radio_tloczenia_wys": (T("Wysokość tłoczenia"), "mm", 0.8, 3.0),
    "radio_boki_rozstaw": (T("Rozstaw otworów na boku"), "mm", 20.0, 150.0), "radio_boki_od_przodu": (T("Otwory na boku: od przodu (0 = środek)"), "mm", 0.0, 300.0), "radio_boki_wys": (T("Otwory na boku: od spodu (0 = środek)"), "mm", 0.0, 200.0),
    "sciana": (T("Ścianka"), "mm", 1.2, 6.0), "dno": (T("Dno"), "mm", 1.2, 6.0), "pokrywa": (T("Pokrywa"), "mm", 1.6, 8.0),
    "promien": (T("Promień naroży"), "mm", 0.0, 20.0), "krawedz_dna_wym": (T("Krawędź podstawy"), "mm", 0.2, 8.0),
    "krawedz_pokrywy_wym": (T("Krawędź pokrywy"), "mm", 0.2, 6.0), "krawedz_styku": (T("Faza na styku części"), "mm", 0.0, 1.0),
    "luz_plytki": (T("Luz płytki na stronę"), "mm", 0.0, 2.0),
    "odstep_elementow": (T("Odstęp między elementami"), "mm", 0.0, 20.0),
    "luz_pokrywy": (T("Luz pod pokrywą"), "mm", 0.0, 10.0),
    "zakladka": (T("Wysokość zakładki pokrywy"), "mm", 0.8, 6.0), "luz_zakladki": (T("Luz zakładki"), "mm", 0.05, 0.6),
    "rozstaw_srub": (T("Największy rozstaw śrub"), "mm", 25.0, 200.0),
    "uszczelka_szer": (T("Szerokość uszczelki"), "mm", 1.0, 8.0), "uszczelka_wys": (T("Wysokość uszczelki"), "mm", 0.8, 8.0),
    "uszczelka_scisk": (T("Nominalny ścisk"), "%", 5.0, 40.0),
    "uszczelka_wypelnienie_rowka": (T("Największe wypełnienie rowka"), "%", 70.0, 98.0),
    "uszczelka_gestosc": (T("Udział materiału w przekroju"), "%", 15.0, 100.0),
    "rowek_brzeg": (T("Ścianka przy rowku"), "mm", 0.8, 4.0),
    "uszczelka_dodatek": (T("Pogrub uszczelkę, rowek bez zmian"), "mm", 0.0, 1.5),
    "szybka_usz_szer": (T("Szerokość uszczelki szybki"), "mm", 1.6, 4.0), "szybka_usz_wys": (T("Wysokość uszczelki szybki"), "mm", 1.2, 4.0),
    "szybka_usz_scisk": (T("Ścisk uszczelki szybki"), "%", 10.0, 40.0), "szybka_usz_dodatek": (T("Pogrub uszczelkę, rowek bez zmian"), "mm", 0.0, 1.5),
    "szybka_gr": (T("Grubość szybki"), "mm", 0.1, 5.0), "szybka_zakladka": (T("Zakładka szybki"), "mm", 1.5, 8.0),
    "szybka_uszczelka": (T("Uszczelka szybki"), "mm", 0.4, 2.0), "okno_margines": (T("Margines okna"), "mm", 0.0, 4.0),
    "szczelina_szer": (T("Szerokość szczelin"), "mm", 0.8, 5.0), "szczelina_dl": (T("Długość szczelin"), "mm", 4.0, 60.0),
    "szczelina_odstep": (T("Odstęp szczelin"), "mm", 1.2, 10.0),
    "zebro_wys": (T("Wysokość żeber"), "mm", 0.6, 4.0), "zebro_szer": (T("Szerokość żeber"), "mm", 1.0, 6.0),
    "zebro_rozstaw": (T("Rozstaw żeber"), "mm", 5.0, 40.0),
    "radiator_wys": (T("Wysokość żeber radiatora"), "mm", 2.0, 20.0), "radiator_gr": (T("Grubość żeber radiatora"), "mm", 1.2, 5.0),
    "radiator_przerwa": (T("Przerwa między żebrami radiatora"), "mm", 2.0, 15.0),
    "cokol_wys": (T("Wysokość cokołu"), "mm", 2.0, 20.0),
    "ramka_okna_wys": (T("Wysokość ramki ekranu"), "mm", 0.6, 4.0), "ramka_okna_szer": (T("Szerokość ramki ekranu"), "mm", 1.5, 8.0),
    "luz_gwintu": (T("Luz gwintu dławika na stronę"), "mm", 0.0, 0.5), "luz_anteny": (T("Luz gwintu anteny na stronę"), "mm", 0.0, 0.5), "podkladka_gr": (T("Grubość podkładki dławika"), "mm", 0.8, 4.0), "luz_prowadnicy": (T("Luz drukowanych przycisków na stronę"), "mm", 0.1, 0.6),
    "luz_swiatlowodu": (T("Luz światłowodów na stronę"), "mm", 0.0, 0.4),
    "oslona_wys": (T("Wysunięcie osłon złączy"), "mm", 2.0, 15.0), "naroznik_gr": (T("Grubość narożników TPU"), "mm", 1.2, 4.0),
    "ucho_otwor": (T("Otwór w uchu"), "mm", 2.0, 8.0),
    "stopka_wym": (T("Stopka słupka"), "mm", 0.5, 4.0), "pachwina_wym": (T("Pachwina przy dnie"), "mm", 0.6, 4.0),
    "kolnierz_wys": (T("Wysokość kołnierza"), "mm", 0.6, 3.0), "dysza": (T("Dysza drukarki"), "mm", 0.2, 1.0),
    "drukarka_x": (T("Szerokość stołu"), "mm", 100.0, 1000.0), "drukarka_y": (T("Głębokość stołu"), "mm", 100.0, 1000.0), "drukarka_z": (T("Wysokość druku"), "mm", 100.0, 1000.0),
    "limit_trojkatow": (T("Limit trójkątów na część"), "tys.", 50.0, 3000.0),
    "napis_wys": (T("Wysokość liter"), "mm", 3.0, 30.0), "napis_gleb": (T("Głębokość liter"), "mm", 0.2, 2.0),
    "napis_x": (T("Napis: przesunięcie X"), "mm", -200.0, 200.0), "napis_y": (T("Napis: przesunięcie Y"), "mm", -200.0, 200.0),
    "min_dx": (T("Najmniejszy wymiar X (0 = dowolny)"), "mm", 0.0, 400.0), "min_dy": (T("Najmniejszy wymiar Y (0 = dowolny)"), "mm", 0.0, 400.0),
    "min_dz": (T("Najmniejszy wymiar Z (0 = dowolny)"), "mm", 0.0, 400.0), "max_dx": (T("Największy wymiar X (0 = dowolny)"), "mm", 0.0, 400.0),
    "max_dy": (T("Największy wymiar Y (0 = dowolny)"), "mm", 0.0, 400.0), "max_dz": (T("Największy wymiar Z (0 = dowolny)"), "mm", 0.0, 400.0),
    "kompensacja_otworow": (T("Poprawka średnicy otworów"), "mm", -0.3, 0.8),
}

# Profil to tylko zestaw wartości początkowych: po wyborze każdy parametr
# pozostaje niezależny, dlatego profile dają się łączyć.
PROFILE = {
    "standardowa": (T("Standardowa"), {"sciana": 2.4, "dno": 2.4, "pokrywa": 3.0, "promien": 4.0}, "objetosc"),
    "uszczelniana": (T("Uszczelniana"), {"sciana": 2.4, "dno": 2.4, "pokrywa": 4.0, "promien": 4.0}, "objetosc"),
    "wzmocniona": (T("Wzmocniona"), {"sciana": 3.2, "dno": 3.2, "pokrywa": 4.0, "promien": 6.0}, "objetosc"),
    "plaska": (T("Płaska"), {"sciana": 2.0, "dno": 2.0, "pokrywa": 2.6, "promien": 4.0}, "wysokosc"),
    "kompaktowa": (T("Kompaktowa"), {"sciana": 2.0, "dno": 2.0, "pokrywa": 2.6, "promien": 3.0,
                                  "odstep_elementow": 0.6, "luz_pokrywy": 0.3}, "objetosc"),
    "terenowa": (T("Terenowa"), {"sciana": 3.0, "dno": 3.0, "pokrywa": 5.0, "promien": 6.0}, "objetosc"),
}
# Luzy między częściami w zależności od tego, jak dokładnie drukuje konkretna maszyna.
TOLERANCJE = {
    "ciasne": (T("Ciasne"), {"luz_zakladki": 0.12, "luz_plytki": 0.2}),
    "standardowe": (T("Standard"), {"luz_zakladki": 0.2, "luz_plytki": 0.3}),
    "luzne": (T("Luźne"), {"luz_zakladki": 0.3, "luz_plytki": 0.5}),
}
CECHY = {
    "uszczelnienie": {"uszczelnienie": True, "polozenie_srub": "na_zewnatrz", "rozstaw_srub": 55.0, "pokrywa": 4.0,
                      "wentylacja": "brak", "rodzaj_pokrywy": "wkrety", "szybka": True, "uszczelki_zlaczy": True, "uszczelki_otworow": True, "uszczelki_pokrywy": True},
    "wzmocnienie": {"zebra": True, "oslony_zlaczy": True, "narozniki_tpu": True, "sciana": 3.2, "dno": 3.2, "promien": 6.0,
                    "stopki_slupkow": True, "pachwiny_dna": True, "kolnierze_zlaczy": True},
    # Styl terenowy zawsze jest uszczelniany: jego słupy śrub stoją na zewnątrz obwodu uszczelki.
    "teren": {"naroza": "pancerne", "cokol": True, "zebra": True, "zebra_pelne": True, "zebro_wys": 2.4, "zebro_szer": 3.0, "zebro_rozstaw": 22.0,
              "ramka_okna": True, "mocowanie_szybki": "ramka", "styk_pokrywy": "wpust", "uszczelka_przekroj": "daszkowy", "uszczelka_szer": 2.2, "uszczelka_wys": 2.6, "uszczelka_scisk": 15.0,
              "krawedz_dna": "faza", "krawedz_dna_wym": 1.2, "krawedz_pokrywy": "faza", "krawedz_pokrywy_wym": 1.4,
              "stopki_slupkow": True, "pachwiny_dna": True, "napis_czcionka": "szablonowa"},
}


# Nowe projekty dostają grubszą uszczelkę szybki; 1,6 mm zostaje domyślne, żeby otwarty stary projekt się nie zmienił.
STARTOWE = {"napis_auto": True, "szybka_usz_szer": 2.4, "szybka_usz_wys": 2.4, "szybka_usz_scisk": 25.0}


class BladProjektu(ValueError):
    pass


def nowy(nazwa=T("Nowa obudowa")):
    return {"format": FORMAT, "schemat": SCHEMAT, "nazwa": nazwa, "profil": "standardowa",
            "parametry": {**PARAMETRY, **STARTOWE}, "elementy": [], "przewody": [], "definicje": {}, "wkrety": {},
            "pietra": {}, "faktury": {}, "wydruki": {}, "trzymane": {}, "galki": [], "bez_obudowy": False, "nastepny_numer": 1}


def zastosuj_profil(projekt, profil, uszczelnienie=False, wzmocnienie=False):
    if profil not in PROFILE:
        raise BladProjektu(T("nieznany profil: {0}").format(profil))
    p = projekt["parametry"]
    cechy = ("uszczelnienie", "zebra", "oslony_zlaczy", "narozniki_tpu", "szybka", "polozenie_srub", "rozstaw_srub",
             "odstep_elementow", "luz_pokrywy", "rodzaj_pokrywy", "uszczelki_zlaczy", "uszczelki_otworow", "uszczelki_pokrywy", "stopki_slupkow", "pachwiny_dna", "kolnierze_zlaczy", *CECHY["teren"])
    p.update({k: PARAMETRY[k] for k in cechy})
    p.update(PROFILE[profil][1])
    if wzmocnienie or profil == "wzmocniona":
        p.update(CECHY["wzmocnienie"])
    if uszczelnienie or profil in ("uszczelniana", "terenowa"):
        p.update(CECHY["uszczelnienie"])
        # Śruby na zewnątrz zajmują naroża, więc nie ma miejsca na nakładki TPU.
        p["narozniki_tpu"] = False
    if profil == "terenowa":
        p.update({**CECHY["teren"], **PROFILE[profil][1], "rozstaw_srub": 50.0})
    if akumulator.element(projekt):
        akumulator.przygotuj_obudowe(p)
    projekt["profil"] = profil


# Ustawienia dostępne wprost w trybie prostym: ich zmiana nie jest „zmianą w zaawansowanym”.
W_TRYBIE_PROSTYM = ("min_dx", "min_dy", "min_dz", "radiator", "napis", "napis_x", "napis_y", "napis_auto", "napis_czcionka", "napis_wys", "napis_gleb", "uszczelnienie", "barwa_pokrywy", "aku_styl")


# Kształt i wymiary rury wybiera się wprost w obu trybach, a profile opisują tylko pudełko.
RUROWE = tuple(k for k in PARAMETRY if k == "ksztalt" or k.startswith(("rura_", "dekielek_", "szuflada_")) or k in ("luz_szyn", "luz_dekielka"))


SZAFKOWE = tuple(k for k in PARAMETRY if k.startswith(("szafka_", "pietro_", "radio_")))


def zmienione_poza_profilem(projekt):
    """Nazwy parametrów, które różnią się od wartości wybranego profilu; tryb prosty mówi o nich, zamiast je ukrywać."""
    p = projekt["parametry"]
    if p["ksztalt"] != "prostokatna":
        return []
    wzor = nowy()
    zastosuj_profil(wzor, projekt["profil"], p["uszczelnienie"], p["zebra"] and p["oslony_zlaczy"])
    return [k for k, v in wzor["parametry"].items() if k not in (*W_TRYBIE_PROSTYM, *RUROWE, *SZAFKOWE) and p.get(k) != v and not _bez_znaczenia(p, k)]


def _bez_znaczenia(p, nazwa):
    """Wymiar uszczelki w obudowie bez uszczelek niczego nie zmienia, więc nie ma o czym mówić."""
    wlacznik = next((w for poczatek, w in (("szybka_", "szybka"), ("uszczelk", "uszczelnienie"), ("rowek_", "uszczelnienie"), ("podkladka_", "podkladki_dlawikow")) if nazwa.startswith(poczatek)), None)
    return wlacznik is not None and not p[wlacznik]


def wroc_do_profilu(projekt):
    """Przywraca parametry profilu; podzespoły, napis, faktury i wkręty zostają."""
    p = projekt["parametry"]
    zostaje = {k: p[k] for k in (*W_TRYBIE_PROSTYM, *RUROWE, *SZAFKOWE)}
    uszczelnienie, wzmocnienie = p["uszczelnienie"], p["zebra"] and p["oslony_zlaczy"]
    p.update({**PARAMETRY, **STARTOWE})
    zastosuj_profil(projekt, projekt["profil"], uszczelnienie, wzmocnienie)
    p.update(zostaje)


# ------------------------------------------------------------------ elementy

def przykrec_szybke(projekt, tak=True):
    """Włącza ramkę dociskową razem z tym, czego wymaga: płaskim spodem pokrywy albo jej grubością."""
    p = projekt["parametry"]
    p.update(szybka=True, mocowanie_szybki="ramka" if tak else "klejona")
    if not tak:
        return
    if p["uszczelnienie"]:
        p["styk_pokrywy"] = "wpust"
    else:
        p["pokrywa"] = max(p["pokrywa"], 5.4)


def _opis(definicja):
    """Kopia podzespołu z biblioteki, taka jaką trzyma projekt; miejsce na półce biblioteki go nie dotyczy."""
    return copy.deepcopy({k: v for k, v in definicja.items() if k not in ("wlasny", "podgrupa")})


def dodaj_element(projekt, definicja, x=0.0, y=0.0, kat=0):
    typ = definicja["id"]
    projekt["definicje"][typ] = _opis(definicja)
    numer = projekt["nastepny_numer"]
    projekt["nastepny_numer"] = numer + 1
    mocowanie = definicja["mocowanie"]
    element = {"id": f"e{numer}", "typ": typ, "nazwa": definicja["skrot"], "x": x, "y": y,
               "z": mocowanie["odstep"], "kat": kat, "postawa": "lezy", "montaz": mocowanie.get("montaz", "dno"),
               "mocowanie": {}, "zlacza": {}, "wymiary": {}, "blokady": {}}
    projekt["elementy"].append(element)
    if typ in akumulator.TYPY:
        akumulator.przygotuj_obudowe(projekt["parametry"])
    return element


def element(projekt, ident):
    for e in projekt["elementy"]:
        if e["id"] == ident:
            return e
    raise BladProjektu(T("brak elementu {0}").format(ident))


def usun_elementy(projekt, identy):
    identy = set(identy)
    projekt["elementy"] = [e for e in projekt["elementy"] if e["id"] not in identy]
    projekt["przewody"] = [p for p in projekt["przewody"]
                           if p["od"][0] not in identy and p["do"][0] not in identy]


def wymien_typ(projekt, ident, definicja):
    """Zmienia podzespół na inny, zachowując położenie, blokady i identyfikator."""
    e = element(projekt, ident)
    projekt["definicje"][definicja["id"]] = _opis(definicja)
    wybrany = e.pop("wariant", None)
    if e["nazwa"] in (projekt["definicje"][e["typ"]]["skrot"], wybrany):
        e["nazwa"] = definicja["skrot"]
    e.update(typ=definicja["id"], wymiary={})
    # Podwójny koszyk zamiast pojedynczego ma dalej trzymać ten sam rodzaj ogniwa.
    if any(w["nazwa"] == wybrany for w in definicja.get("warianty", [])):
        ustaw_wariant(projekt, ident, wybrany)


def jest_nowszy_opis(projekt, definicja):
    nowy, zapisany = _opis(definicja), projekt["definicje"].get(definicja["id"])
    # Projekt zapisany w innym języku ma te same wymiary, tylko inne słowa; to nie jest nowsza wersja.
    return nowy != zapisany if jezyk() == "pl" else bib.bez_tekstow(nowy) != bib.bez_tekstow(zapisany)


def odswiez_opis(projekt, definicja):
    """Bierze z biblioteki nowszy opis podzespołu; wymiary i ustawienia wpisane w projekcie zostają."""
    projekt["definicje"][definicja["id"]] = _opis(definicja)


def ustaw_wariant(projekt, ident, nazwa):
    """Zmienia rozmiar albo rodzaj podzespołu, np. dławika; źródła wymiarów zostają z biblioteki."""
    e = element(projekt, ident)
    d = projekt["definicje"][e["typ"]]
    wariant = next((w for w in d.get("warianty", []) if w["nazwa"] == nazwa), None)
    if wariant is None:
        raise BladProjektu(T("podzespół nie ma wariantu „{0}”").format(nazwa))
    # „PG11” to dobra nazwa elementu, ale rodzaj ogniwa opisuje zawartość koszyka, a nie sam koszyk.
    if "warianty_nazwa" not in d and e["nazwa"] in (d["skrot"], e.get("wariant")):
        e["nazwa"] = nazwa
    e["wariant"] = nazwa
    for k, v in wariant["wymiary"].items():
        e["wymiary"][k] = dict(v) if isinstance(v, dict) else {"wartosc": v, "zrodlo": d["wymiary"][k]["zrodlo"]}


def ustaw_wymiar(projekt, ident, nazwa, wartosc, zrodlo="potwierdzone"):
    e = element(projekt, ident)
    if nazwa not in projekt["definicje"][e["typ"]]["wymiary"]:
        raise BladProjektu(T("element nie ma wymiaru „{0}”").format(nazwa))
    e["wymiary"][nazwa] = {"wartosc": wartosc, "zrodlo": zrodlo}


def postac(projekt, e):
    p = projekt["parametry"]
    if p["ksztalt"] in pietra.KSZTALTY:      # ścianka, w której siedzi dławik, należy do szuflady
        p = pietra.parametry(projekt, pietra.pietro(projekt, e))
    return bib.Postac(projekt["definicje"][e["typ"]], e.get("wymiary"), {**styk.wymiary_obudowy(p, e["montaz"]), "sciana_zew": pancerz.lico_boku(p, projekt["wkrety"].get(p["wkret_pokrywy"]))})


# ------------------------------------------------------------------ zapis i odczyt

def do_json(projekt, wciecie=1):
    return json.dumps(projekt, ensure_ascii=False, indent=wciecie, sort_keys=False)


def z_json(tekst):
    try:
        dane = json.loads(tekst)
    except ValueError:
        raise BladProjektu(T("to nie jest poprawny plik JSON")) from None
    if not isinstance(dane, dict) or dane.get("format") != FORMAT:
        raise BladProjektu(T("to nie jest projekt Generatora Pudełek"))
    return przenies(dane)


def przenies(dane):
    """Dostosowuje dane do bieżącego schematu, nie gubiąc pól nieznanych."""
    if dane.get("schemat", 0) > SCHEMAT:
        potrzebna = T("wersję {0}").format(dane['wersja_dodatku']) if "wersja_dodatku" in dane else T("nowszą")
        raise BladProjektu(T("zapisała go nowsza wersja dodatku niż ta, która teraz działa ({0}). Zainstaluj {1} i uruchom FreeCAD ponownie").format(WERSJA, potrzebna))
    wynik = {**nowy(), **_przenies_schemat(copy.deepcopy(dane))}
    wynik["parametry"] = {**PARAMETRY, **wynik["parametry"]}
    for e in wynik["elementy"]:
        for klucz in ("mocowanie", "zlacza", "wymiary", "blokady"):
            e.setdefault(klucz, {})
        if e["typ"] not in wynik["definicje"]:
            raise BladProjektu(T("projekt nie zawiera definicji podzespołu „{0}”").format(e['typ']))
    for definicja in wynik["definicje"].values():
        bib.sprawdz_podzespol(definicja)
        bib.uzupelnij_uszczelki(definicja)
    wynik["wydruki"] = {k: w for k, w in (wynik["wydruki"] or {}).items() if isinstance(w, dict) and {"wymiary", "objetosc", "pole", "sumy", "wierzcholki"} <= set(w)}
    wynik["schemat"] = SCHEMAT
    return wynik


def _przenies_schemat(dane):
    """Schemat 1 miał jedną fazę dla podstawy i pokrywy, a radiostacje do schematu 11 układało się ręcznie i miały mniejsze naroża; nowy projekt ma wyglądać dokładnie tak jak stary."""
    if dane.get("schemat", 0) < 12 and dane.get("elementy"):
        dane.setdefault("parametry", {}).setdefault("radio_samouklad", False)
    if dane.get("schemat", 0) < 12 and dane.get("parametry", {}).get("ksztalt") == "radiowa":
        stare = {**PARAMETRY, **dane["parametry"]}
        dane["parametry"]["promien"] = min(stare["promien"], stare["sciana"] + 3.0)
        dane["parametry"].setdefault("radio_palak_budowa", "calosc")
    if dane.get("schemat", 0) >= 2:
        return dane
    p = dane.setdefault("parametry", {})
    faza = float(p.pop("faza", 1.0))
    for koniec in ("dna", "pokrywy"):
        p.setdefault(f"krawedz_{koniec}", "faza" if faza > 0.05 else "brak")
        p.setdefault(f"krawedz_{koniec}_wym", max(faza, 0.2))
    p.setdefault("krawedz_styku", 0.0)
    return dane


def ogranicz_parametr(nazwa, wartosc):
    """Przycina liczbę do zakresu bezpiecznego; zwraca (wartość, czy przycięto)."""
    if nazwa not in OPISY:
        return wartosc, False
    _, _, od, do = OPISY[nazwa]
    przycieta = min(max(float(wartosc), od), do)
    return przycieta, abs(przycieta - wartosc) > 1e-9


def popraw_zakresy(projekt):
    """Wartości spoza zakresu, np. z ręcznie edytowanego pliku, zamienia na najbliższe bezpieczne; zwraca opisy zmian."""
    zmiany, p = [], projekt["parametry"]
    for nazwa, (opis, jednostka, *_) in OPISY.items():
        poprawna, poprawiono = ogranicz_parametr(nazwa, p[nazwa])
        if poprawiono:
            zmiany.append(T("{0}: {1:g} na {2:g} {3}").format(opis, p[nazwa], poprawna, jednostka).strip().replace(".", znak()))
            p[nazwa] = poprawna
    return zmiany


# ------------------------------------------------------------------ historia

class Historia:
    """Cofanie i ponawianie na kopiach całego projektu.

    Projekt ma kilkanaście kilobajtów, więc pełne kopie są prostsze
    i pewniejsze niż odwracanie pojedynczych operacji.
    """

    def __init__(self, projekt, pojemnosc=200):
        self.pojemnosc = pojemnosc
        self._stany, self._pozycja = [copy.deepcopy(projekt)], 0

    def zapisz(self, projekt):
        if projekt == self._stany[self._pozycja]:
            return False
        self._stany = self._stany[:self._pozycja + 1][-self.pojemnosc:]
        self._stany.append(copy.deepcopy(projekt))
        self._pozycja = len(self._stany) - 1
        return True

    def nadpisz(self, projekt):
        """Zmiana, której nie cofa się razem z projektem, np. oznaczenie wydrukowanej części."""
        self._stany[self._pozycja] = copy.deepcopy(projekt)

    @property
    def ostatni(self):
        """Projekt sprzed bieżącej zmiany, tylko do odczytu."""
        return self._stany[self._pozycja]

    @property
    def mozna_cofnac(self):
        return self._pozycja > 0

    @property
    def mozna_ponowic(self):
        return self._pozycja < len(self._stany) - 1

    def cofnij(self):
        self._pozycja = max(0, self._pozycja - 1)
        return copy.deepcopy(self._stany[self._pozycja])

    def ponow(self):
        self._pozycja = min(len(self._stany) - 1, self._pozycja + 1)
        return copy.deepcopy(self._stany[self._pozycja])

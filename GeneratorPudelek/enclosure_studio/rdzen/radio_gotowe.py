"""Gotowe radiostacje do wyboru z listy: korpus ze wzorem albo z żebrami, moletowane uchwyty i wyposażenie, od przenośnej po największą.

Gotowa radiostacja to zwykły projekt. Po wybraniu można w niej zmienić każdy
wymiar i każdy element, a panele układają się same.
"""

import copy

from . import akumulator, galka, joker, pietra, powierzchnie, projekt as pr, radiator, uklad_radia, uklad_rury
from .radio_zestaw import PRZOD, SZCZELNA, UCHWYTY, ZEBRA, Gotowa
from enclosure_studio.jezyk import T

PANELE_RAZEM, KOMORA_Z_TYLU = 9.5, 76.0      # oba panele i komora akumulatora drukują się osobno, więc nie liczą się do długości profilu
STOL = 256.0                 # bok typowego stołu; większe radiostacje mówią wprost, że się na nim nie zmieszczą
TEREN = {**UCHWYTY, **ZEBRA}
# Powietrze wchodzi szczelinami po bokach, a wentylatory wyrzucają je z tyłu; dlatego te wersje nie mają uszczelek.
PRZEWIEWNA = {**TEREN, "uszczelnienie": False, "uszczelki_zlaczy": False, "uszczelki_otworow": False, "uszczelki_pokrywy": False, "radio_wentylacja": "tyl_boki", "szczelina_dl": 36.0, "szczelina_szer": 3.0, "szczelina_odstep": 5.0,
              "radio_panel_przod": uklad_radia.PANEL_BEZ_USZCZELKI}
STOLOWA = {"radio_podpora": "skladana", "radio_boki": "brak", "radio_uchwyt": "brak"}
TYL = {"so239_kolnierz": 1, "xt60e_panel": 1, "bezpiecznik_5x20": 1, "zacisk_masy_m5": 1}
TYL_BAZY = {**TYL, "so239_kolnierz": 2, "powerpole_panel": 1}
MIKROFON = {"gniazdo_mikrofonowe_8": 1, "jack_35_panel": 1}
PLYTKI = {"stm32_black_pill": 1, "si5351_bez_sma": 1, "tda2030": 1, "lm2596_modul": 1}
BOCZNA = ("podswietlana", 18.0, 15.0, {"obejma": "brak"})      # sama gałka, bo przy krawędzi panelu na obejmę nie ma miejsca
W_SIATCE, W_RAMCE = {"kratka": "siatka", "oprawa": "pierscien"}, {"oprawa": "ramka"}
# Style mają gładki kołnierz zamiast uszu śrub, a grubsza ścianka pozwala mocniej zaokrąglić profil.
ZAOKRAGLONA = {**SZCZELNA, "sciana": 4.0, "dno": 4.0, "promien": 9.0, "krawedz_pokrywy_wym": 2.0, "radio_raczki": "brak", "radio_uchwyt": "brak", "radio_boki": "brak"}
RETRO = {**ZAOKRAGLONA, "radio_tloczenia": "plus", "radio_tloczenia_szer": 12.0, "radio_tloczenia_wys": 2.4, "radio_uchwyt": "palak", "radio_boki": "m6", "barwy": "oliwkowy"}
WOJSKOWA = {**SZCZELNA, "radio_raczki": "oslony", "radio_raczki_wysieg": 40.0, "radio_uchwyt": "brak", "barwy": "oliwkowy"}
NOWOCZESNA = {**ZAOKRAGLONA, "radio_podpora": "skladana", "barwy": "czarny"}
BIURKOWA = {**PRZEWIEWNA, "radiator": "brak", "naroza": "kolnierz", "zebra": False, "promien": 6.0, "radio_raczki": "brak", "radio_uchwyt": "brak", "radio_boki": "brak", "radio_wentylacja": "tyl_gora", "barwy": "niebieski"}
PLASKA = {**SZCZELNA, "radio_podpora": "klejone", "radio_raczki": "brak", "radio_uchwyt": "palak", "radio_boki": "m6", "aku_styl": "rowki", "promien": 6.0}
W_SZCZELINY = {"kratka": "szczeliny"}
TYL_PLASKIEJ = {"so239_kolnierz": 1, "gniazdo_dc_m11": 1, "radiator_aluminiowy": 1}
MIEJSCA_Z_TYLU = {"radiator_aluminiowy": ((0.0, 13.0),), "so239_kolnierz": ((-13.0, -20.4),), "gniazdo_dc_m11": ((17.0, -20.4),)}
GRUPY = {joker.GRUPA: T("Joker SDR, ekrany od 1,9 do 7 cali"), "plaskie": T("Płaskie, z akumulatorem z tyłu"), "style": T("Nowoczesna, retro, wojskowa i biurkowa"), "szczelne": T("Szczelne, ze wzorem na ściankach"), "terenowe": T("Szczelne, z żebrami"), "przewiewne": T("Z głośnikiem z przodu i wentylatorami"), "dodatki": T("Do kompletu")}
JAK_W_ZESTAWIE, Z_ZEBRAMI = "zestaw", "zebra"
ZE_WZOREM = tuple(powierzchnie.RADIOWE)


GOTOWE = {
    **joker.GOTOWE,
    "plaska": Gotowa(
        "plaskie", T("Płaska"), T("Głośnik, duża gałka i ekran 2,4 cala w jednym rzędzie. Parkside leży w tylnym narożu, obok radiator i złącza, a z boku pałąk."), (229.0, 97.0, 167.0),
        {"tft_24_ili9341": 1, "enkoder_optyczny_38": 1, "przycisk_metal_m10": 3, **MIKROFON, "glosnik_okragly": 1, **TYL_PLASKIEJ, **PLYTKI},
        {"enkoder_optyczny_38": "teren"}, {"glosnik_okragly": "50 mm", "radiator_aluminiowy": "40 × 40 mm"}, PRZOD, {**PLASKA, "barwy": "grafit"}, "uszczelniana", kratka=W_SZCZELINY,
        miejsca={"glosnik_okragly": ((-70.0, 14.0),), "gniazdo_mikrofonowe_8": ((-84.0, -31.0),), "jack_35_panel": ((-57.0, -31.0),), "enkoder_optyczny_38": ((-9.0, 0.0),), "tft_24_ili9341": ((58.0, 14.0),),
                 "przycisk_metal_m10": ((34.0, -31.0), (58.0, -31.0), (82.0, -31.0)), **MIEJSCA_Z_TYLU}, akumulator=("pap20b3", "x-")),
    "plaska_terenowa": Gotowa(
        "plaskie", T("Płaska terenowa"), T("Oliwkowa, z kostką na ściankach i ekranem 2,42 cala za szybką. Z tyłu Parkside Performance, gniazdo antenowe i radiator."), (229.0, 93.0, 167.0),
        {"oled_m242_ssd1309": 1, "enkoder_optyczny_38": 1, "potencjometr_9": 2, "przycisk_metal_m10": 2, **MIKROFON, "glosnik_okragly": 1, **TYL_PLASKIEJ, **PLYTKI},
        {"enkoder_optyczny_38": "traktor", "potencjometr_9": "mala_opona"}, {"glosnik_okragly": "40 mm", "radiator_aluminiowy": "40 × 40 mm"}, PRZOD, {**PLASKA, "barwy": "oliwkowy"}, "uszczelniana", "kostka_terenowa", W_SZCZELINY,
        miejsca={"glosnik_okragly": ((-74.0, 14.0),), "gniazdo_mikrofonowe_8": ((-85.0, -28.0),), "jack_35_panel": ((-60.0, -28.0),), "enkoder_optyczny_38": ((-16.0, 0.0),), "oled_m242_ssd1309": ((56.0, 13.0),),
                 "potencjometr_9": ((24.0, -30.0), (50.0, -30.0)), "przycisk_metal_m10": ((73.0, -30.0), (91.0, -30.0)), **MIEJSCA_Z_TYLU}, akumulator=("pap204a1", "x-")),
    "plaska_zasilacz": Gotowa(
        "plaskie", T("Płaski zasilacz"), T("Woltomierz, dwa włączniki, bezpiecznik i cztery wyjścia z przodu. Z tyłu DeWalt DCB182 i radiator, w środku przetwornica 5 A."), (229.0, 87.0, 153.0),
        {"woltomierz_led_48x29": 1, "przelacznik_kolyskowy_okragly_20": 2, "bezpiecznik_5x20": 1, "powerpole_panel": 2, "xt60e_panel": 1, "gniazdo_dc_m11": 1, "kontrolka_led_m8": 2, "radiator_aluminiowy": 1, "xl4015_modul": 1, "lm2596_modul": 1},
        {}, {"radiator_aluminiowy": "50 × 50 mm"}, {t: "przod" for t in ("bezpiecznik_5x20", "powerpole_panel", "xt60e_panel", "gniazdo_dc_m11")}, {**PLASKA, "barwy": "czarny"}, "uszczelniana",
        miejsca={"woltomierz_led_48x29": ((-68.0, 16.0),), "kontrolka_led_m8": ((-26.0, 16.0), (-6.0, 16.0)), "przelacznik_kolyskowy_okragly_20": ((28.0, 16.0), (62.0, 16.0)), "bezpiecznik_5x20": ((92.0, 16.0),),
                 "xt60e_panel": ((-72.0, -20.0),), "powerpole_panel": ((-24.0, -20.0), (24.0, -20.0)), "gniazdo_dc_m11": ((72.0, -20.0),)}, akumulator=("dcb182", "x-")),
    "nowoczesna": Gotowa(
        "style", T("Nowoczesna"), T("Niska, czarna i zaokrąglona. Duża gałka między świecącymi łukami, a po bokach ogumione pokrętła na diody 3 mm."), (229.0, 114.0, 170.0),
        {"tft_28_ili9341": 1, "enkoder_optyczny_38": 1, "potencjometr_9": 3, "enkoder_ec11": 1, "przycisk_metal_m8": 9, "glosnik_okragly": 1, **MIKROFON, **TYL, **PLYTKI},
        {"enkoder_optyczny_38": ("nowoczesna", 46.0, 20.0, {"obejma_szer": 5.6}), "potencjometr_9": BOCZNA, "enkoder_ec11": BOCZNA}, {"glosnik_okragly": "50 mm"}, {t: "tyl" for t in MIKROFON}, NOWOCZESNA, "uszczelniana", "drobne_ziarno",
        miejsca={"tft_28_ili9341": ((-32.0, 8.0),), "enkoder_optyczny_38": ((48.0, 0.0),), "potencjometr_9": ((-91.0, 24.0), (-91.0, -24.0), (91.0, 24.0)), "enkoder_ec11": ((91.0, -24.0),),
                 "przycisk_metal_m8": ((-66.0, -36.0), (-49.0, -36.0), (-32.0, -36.0), (-15.0, -36.0), (2.0, -36.0), (21.0, 38.0), (74.0, 38.0), (21.0, -38.0), (74.0, -38.0))}),
    "retro": Gotowa(
        "style", T("Retro"), T("Oliwkowa skrzynka z krzyżami na blasze, miernikiem wskazówkowym, głośnikiem za siatką i gałką z tarczą 0–100. Na bokach obracany pałąk."), (225.0, 168.0, 190.0),
        {"max7219_8cyfr": 1, "miernik_wskazowkowy": 1, "glosnik_okragly": 1, "enkoder_optyczny_38": 1, "przelacznik_dzwigniowy_m6": 3, **MIKROFON, **TYL, **PLYTKI},
        {"enkoder_optyczny_38": "tarcza"}, {"glosnik_okragly": "66 mm"}, {**PRZOD, **{t: "tyl" for t in MIKROFON}}, RETRO, "uszczelniana", kratka=W_RAMCE,
        miejsca={"miernik_wskazowkowy": ((-49.0, 46.0),), "glosnik_okragly": ((-49.0, -33.0),), "max7219_8cyfr": ((50.0, 56.0),), "przelacznik_dzwigniowy_m6": ((22.0, 24.0), (50.0, 17.0), (78.0, 10.0)), "enkoder_optyczny_38": ((50.0, -39.0),)}),
    "wojskowa": Gotowa(
        "style", T("Wojskowa"), T("Osłony po bokach panelu chronią klawiaturę, gniazda i ogumione gałki. Ścianki mają skośne żebra."), (229.0, 152.0, 210.0),
        {"lcd_1602": 1, "klawiatura_membranowa_4x4": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 6, "przycisk_metal_m10": 4, "gniazdo_gwintowane": 3, "glosnik_okragly": 1, **TYL, "powerpole_panel": 1, **PLYTKI},
        {"enkoder_optyczny_38": "teren", "potencjometr_16": "mala_opona"}, {"glosnik_okragly": "66 mm", "gniazdo_gwintowane": "GX16"}, {"gniazdo_gwintowane": "przod"}, WOJSKOWA, "uszczelniana", "ukosne_zebra", kratka=W_SIATCE,
        wzor_ust={"podzialka": 9.0, "glebokosc": 1.4},
        miejsca={"lcd_1602": ((-48.0, 47.0),), "klawiatura_membranowa_4x4": ((33.0, 29.0),), "enkoder_optyczny_38": ((61.0, -41.0),), "potencjometr_16": ((82.0, 56.0), (82.0, 30.0), (82.0, 4.0), (-78.0, -18.0), (-48.0, -18.0), (-18.0, -18.0)),
                 "przycisk_metal_m10": ((-84.0, 12.0), (-60.0, 12.0), (-36.0, 12.0), (-12.0, 12.0)), "gniazdo_gwintowane": ((-78.0, -50.0), (-48.0, -50.0), (-18.0, -50.0))}),
    "biurkowa": Gotowa(
        "style", T("Biurkowa"), T("Szeroki niebieski panel: ekran pośrodku, dwanaście pokręteł, klawisze pasm i głośnik za rzędami otworów. Z tyłu wentylator 80 mm."), (322.0, 150.0, 240.0),
        {"tft_43_ssd1963": 1, "enkoder_optyczny_38": 1, "potencjometr_9": 12, "przycisk_metal_m8": 21, "gniazdo_mikrofonowe_8": 1, "jack_635_panel": 2, "glosnik_okragly": 1, **TYL_BAZY, "gniazdo_n_kolnierz": 1, "wentylator": 1, **PLYTKI},
        {"enkoder_optyczny_38": "strojenie", "potencjometr_9": "klasyczna"}, {"glosnik_okragly": "57 mm", "wentylator": "80 mm"}, PRZOD, BIURKOWA, kratka={"kratka": "rzedy"},
        miejsca={"tft_43_ssd1963": ((0.0, 28.0),), "glosnik_okragly": ((-107.0, 14.0),), "enkoder_optyczny_38": ((95.0, -34.0),),
                 "potencjometr_9": (*((x, y) for y in (59.0, -31.0) for x in (-138.5, -117.5, -96.5, -75.5)), *((138.0, y) for y in (56.0, 26.0, -4.0, -34.0))),
                 "przycisk_metal_m8": (*((x, y) for y in (60.0, 42.0, 24.0) for x in (77.0, 95.0, 113.0)), *((x, y) for y in (-26.0, -46.0) for x in (-47.5, -28.5, -9.5, 9.5, 28.5, 47.5))),
                 "gniazdo_mikrofonowe_8": ((-136.0, -57.0),), "jack_635_panel": ((-110.0, -57.0), (-86.0, -57.0))}),
    "przenosna": Gotowa(
        "szczelne", T("Przenośna"), T("Ekran 3,5 cala, duża gałka ze świecącymi łukami i cztery ogumione pokrętła. Na ściankach plaster miodu."), (214.0, 149.0, 150.0),
        {"tft_35_ili9488": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 3, "enkoder_ec11": 1, "przycisk_metal_m10": 4, **MIKROFON, "glosnik_okragly": 1, **TYL, **PLYTKI},
        {"enkoder_optyczny_38": "nowoczesna", "potencjometr_16": "mala_guma", "enkoder_ec11": "mala_guma"}, {"glosnik_okragly": "50 mm"}, parametry=SZCZELNA, profil="uszczelniana", wzor="plaster_miodu"),
    "polowa": Gotowa(
        "szczelne", T("Polowa"), T("Głębsza, z miejscem na akumulator i głośnikiem 77 mm na górze. Kostka na ściankach taka sama jak na oponie gałki."), (228.0, 142.0, 200.0),
        {"tft_35_ili9488": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 4, "enkoder_ec11": 1, "przycisk_metal_m10": 5, **MIKROFON, "glosnik_okragly": 1, **TYL, "powerpole_panel": 1, **PLYTKI},
        {"enkoder_optyczny_38": "teren", "potencjometr_16": "mala_opona", "enkoder_ec11": "mala_opona"}, {"glosnik_okragly": "77 mm"}, parametry=SZCZELNA, profil="uszczelniana", wzor="kostka_terenowa"),
    "bazowa": Gotowa(
        "szczelne", T("Bazowa"), T("Ekran 4 cale nad gałkami, sześć pokręteł i dwa gniazda antenowe. Molet rombowy na ściankach i na gałkach."), (225.0, 175.0, 220.0),
        {"tft_40_st7796": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 4, "enkoder_ec11": 2, "przycisk_metal_m10": 6, **MIKROFON, "glosnik_okragly": 1, **TYL_BAZY, **PLYTKI},
        {"enkoder_optyczny_38": "moleta", "potencjometr_16": "mala_guma", "enkoder_ec11": "mala_guma"}, {"glosnik_okragly": "66 mm"}, parametry=SZCZELNA, profil="uszczelniana", wzor="molet_rombowy"),
    "duza": Gotowa(
        "szczelne", T("Duża bazowa"), T("Największa szczelna na stół 256 mm. Ekran 4,3 cala i miejsce na wzmacniacz z zasilaczem. Jodełka jak na oponie traktora."), (226.0, 190.0, 245.0),
        {"tft_43_ssd1963": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 6, "enkoder_ec11": 2, "przycisk_metal_m10": 6, **MIKROFON, "jack_635_panel": 1, "glosnik_okragly": 1, **TYL_BAZY, "gniazdo_n_kolnierz": 1, **PLYTKI},
        {"enkoder_optyczny_38": "traktor", "enkoder_ec11": "mala_opona"}, {"glosnik_okragly": "77 mm"}, parametry=SZCZELNA, profil="uszczelniana", wzor="jodelka"),
    "terenowa": Gotowa(
        "terenowe", T("Terenowa"), T("Słupy, żebra i pałąk. Ekran 3,5 cala, duża gałka z oponą terenową i głośnik 77 mm na górze."), (228.0, 142.0, 200.0),
        {"tft_35_ili9488": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 4, "enkoder_ec11": 1, "przycisk_metal_m10": 5, **MIKROFON, "glosnik_okragly": 1, **TYL, "powerpole_panel": 1, **PLYTKI},
        {"enkoder_optyczny_38": "teren"}, {"glosnik_okragly": "77 mm"}),
    "terenowa_duza": Gotowa(
        "terenowe", T("Terenowa duża"), T("Ta sama budowa z ekranem 4,3 cala, ośmioma pokrętłami i miejscem na wzmacniacz z zasilaczem."), (226.0, 190.0, 245.0),
        {"tft_43_ssd1963": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 6, "enkoder_ec11": 2, "przycisk_metal_m10": 6, **MIKROFON, "jack_635_panel": 1, "glosnik_okragly": 1, **TYL_BAZY, "gniazdo_n_kolnierz": 1, **PLYTKI},
        {"enkoder_optyczny_38": "traktor", "enkoder_ec11": "mala_opona"}, {"glosnik_okragly": "77 mm"}),
    "domowa": Gotowa(
        "przewiewne", T("Domowa"), T("Głośnik 66 mm obok gałki, ekran 3,5 cala, z tyłu szczeliny i dwa wentylatory 60 mm."), (228.0, 205.0, 220.0),
        {"tft_35_ili9488": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 2, "enkoder_ec11": 1, "przycisk_metal_m10": 6, **MIKROFON, "glosnik_okragly": 1, **TYL_BAZY, "wentylator": 2, **PLYTKI},
        {"enkoder_optyczny_38": "teren"}, {"glosnik_okragly": "66 mm", "wentylator": "60 mm"}, PRZOD, PRZEWIEWNA),
    "nadajnik": Gotowa(
        "przewiewne", T("Duża z chłodzeniem"), T("Głośnik 77 mm z przodu, ekran 4,3 cala i dwa wentylatory 80 mm. Mieści się na stole 256 mm."), (229.0, 218.0, 245.0),
        {"tft_43_ssd1963": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 2, "enkoder_ec11": 1, "przycisk_metal_m10": 6, **MIKROFON, "glosnik_okragly": 1, **TYL_BAZY, "wentylator": 2, **PLYTKI},
        {"enkoder_optyczny_38": "traktor", "enkoder_ec11": "mala_opona"}, {"glosnik_okragly": "77 mm", "wentylator": "80 mm"}, PRZOD, PRZEWIEWNA),
    "xl": Gotowa(
        "przewiewne", T("XL"), T("Ekran 5 cali, głośnik 77 mm, siedem pokręteł i trzy wentylatory 80 mm."), (320.0, 191.0, 270.0),
        {"tft_5_hdmi": 1, "enkoder_optyczny_38": 1, "potencjometr_16": 4, "enkoder_ec11": 2, "przycisk_metal_m10": 6, **MIKROFON, "glosnik_okragly": 1, **TYL_BAZY, "gniazdo_n_kolnierz": 1, "wentylator": 3, **PLYTKI},
        {"enkoder_optyczny_38": "teren", "enkoder_ec11": "mala_opona"}, {"glosnik_okragly": "77 mm", "wentylator": "80 mm"}, PRZOD, PRZEWIEWNA),
    "xxl": Gotowa(
        "przewiewne", T("XXL"), T("Ekran 5 cali, dwie duże gałki, głośnik 77 mm i dwa wentylatory 120 mm. Zmieści się w niej cały wzmacniacz mocy."), (322.0, 266.0, 300.0),
        {"tft_5_hdmi": 1, "enkoder_optyczny_38": 2, "potencjometr_16": 6, "enkoder_ec11": 2, "przycisk_metal_m10": 8, **MIKROFON, "jack_635_panel": 1, "glosnik_okragly": 1, **TYL_BAZY, "gniazdo_n_kolnierz": 1, "wentylator": 2, **PLYTKI},
        {"enkoder_optyczny_38": "traktor", "enkoder_ec11": "mala_opona"}, {"glosnik_okragly": "77 mm", "wentylator": "120 mm"}, PRZOD, PRZEWIEWNA),
    "wzmacniacz": Gotowa(
        "dodatki", T("Wzmacniacz mocy"), T("Wysokie żebra, trzy wentylatory 60 mm z tyłu, woltomierz, włączniki i kontrolki."), (228.0, 134.0, 240.0),
        {"woltomierz_led_48x29": 1, "przelacznik_kolyskowy_okragly_20": 1, "przelacznik_dzwigniowy_m6": 2, "przelacznik_obrotowy_25": 1, "kontrolka_led_m8": 4, "so239_kolnierz": 2, "powerpole_panel": 2, "zacisk_masy_m5": 1, "bezpiecznik_5x20": 1, "wentylator": 3, "przekaznik_2": 1, "arduino_nano": 1, "lm2596_modul": 1},
        {"przelacznik_obrotowy_25": "strzalka"}, {"wentylator": "60 mm"}, parametry={**PRZEWIEWNA, **STOLOWA, "radiator_wys": 10.0}),
    "tuner": Gotowa(
        "dodatki", T("Skrzynka antenowa"), T("Dwie duże gałki ze skalą, przełącznik cewki i cztery gniazda antenowe z tyłu."), (226.0, 120.0, 180.0),
        {"potencjometr_24": 2, "przelacznik_obrotowy_25": 1, "przelacznik_dzwigniowy_m6": 1, "kontrolka_led_m8": 2, "so239_kolnierz": 3, "gniazdo_n_kolnierz": 1, "zacisk_masy_m5": 1},
        {"potencjometr_24": "skala", "przelacznik_obrotowy_25": "strzalka"}, parametry={**TEREN, **STOLOWA}),
    "glosnik": Gotowa(
        "dodatki", T("Głośnik zewnętrzny"), T("Głośnik 77 mm z przodu, regulacja głośności i wzmacniacz w środku."), (183.0, 130.0, 140.0),
        {"glosnik_okragly": 1, "potencjometr_16": 1, "przelacznik_dzwigniowy_m6": 1, "jack_35_panel": 1, "gniazdo_dc_m11": 1, "tda2030": 1},
        {"potencjometr_16": "mala_opona"}, {"glosnik_okragly": "77 mm"}, {**PRZOD, "jack_35_panel": "tyl"}),
    "zasilacz": Gotowa(
        "dodatki", T("Zasilacz do biurkowej"), T("Ta sama wysokość i głębokość. Dwa mierniki wskazówkowe, włączniki, bezpiecznik z przodu i nawiew za rzędami otworów."), (170.0, 150.0, 240.0),
        {"miernik_wskazowkowy": 2, "przelacznik_kolyskowy_19x13": 2, "kontrolka_led_m8": 2, "bezpiecznik_5x20": 1, "wentylator": 2, "powerpole_panel": 2, "zacisk_masy_m5": 1, "xl4015_modul": 1},
        {}, {"wentylator": "60 mm"}, {"bezpiecznik_5x20": "przod"}, BIURKOWA,
        miejsca={"miernik_wskazowkowy": ((38.0, 36.0), (38.0, -30.0)), "przelacznik_kolyskowy_19x13": ((-58.0, 50.0), (-28.0, 50.0)), "kontrolka_led_m8": ((-58.0, 28.0), (-28.0, 28.0)), "bezpiecznik_5x20": ((-43.0, 4.0),)}),
}


def zastosuj(projekt, klucz, biblioteka, wyposazenie=True, scianki=JAK_W_ZESTAWIE):
    """Zmienia projekt w gotową radiostację. Bez `wyposazenia` zostają elementy, które już są, a zmienia się wielkość i wygląd."""
    wstaw(projekt, GOTOWE[klucz], biblioteka, wyposazenie, scianki)


def wstaw(projekt, g, biblioteka, wyposazenie=True, scianki=JAK_W_ZESTAWIE):
    """To samo dla zestawu spoza listy, np. złożonego w oknie Jokera."""
    p = projekt["parametry"]
    pr.zastosuj_profil(projekt, g.profil)
    p.update({k: v for k, v in pr.PARAMETRY.items() if k.startswith(("radio_", "radiator"))})
    p.update({**g.parametry, **dict(zip(("radio_szer", "radio_wys", "radio_gl"), g.wielkosc))})
    projekt["faktury"], projekt["trzymane"] = {}, {}
    if akumulator.element(projekt):
        akumulator.przygotuj_obudowe(p)
    if wyposazenie:
        _wyposaz(projekt, g, biblioteka)
    if pietra.radiowa(projekt):
        uklad_radia.rozloz(projekt)
    else:
        uklad_rury.ustaw_ksztalt(projekt, "radiowa")
    if g.akumulator:
        akumulator.zaloz(projekt, biblioteka, *g.akumulator)
    if wyposazenie:
        _dopasuj(projekt, g)
    elif g.akumulator:
        uklad_radia.uloz(projekt)
    if g.wzor != powierzchnie.GLADKA:
        powierzchnie.przypisz(projekt, g.wzor, ZE_WZOREM)
        for f in projekt["faktury"].values():
            f.update(g.wzor_ust)
    zmien_scianki(projekt, scianki)


def zmien_scianki(projekt, wyglad):
    """Ten sam zestaw z innymi ściankami: gładkimi, z żebrami albo z dowolnym wzorem."""
    if wyglad == JAK_W_ZESTAWIE:
        return
    projekt["faktury"] = {}
    projekt["parametry"].update(ZEBRA if wyglad == Z_ZEBRAMI else {"radiator": radiator.BRAK})
    if wyglad not in (Z_ZEBRAMI, powierzchnie.GLADKA):
        powierzchnie.przypisz(projekt, wyglad, ZE_WZOREM)


def _wyposaz(projekt, g, biblioteka):
    projekt.update(elementy=[], przewody=[])
    for typ, ile in g.elementy.items():
        for _ in range(ile):
            e = pr.dodaj_element(projekt, biblioteka.podzespoly[typ])
            if typ in g.warianty:
                # Biblioteka jest już w języku użytkownika, a po rosyjsku także „mm” pisze się inaczej.
                uklad_radia.ustaw_rozmiar(projekt, e, T(g.warianty[typ]))


def _dopasuj(projekt, g):
    """Gałki i ścianki inne niż zwykle; po nich panele trzeba ułożyć jeszcze raz, bo zmieniły się wielkości."""
    for e in projekt["elementy"]:
        if e["typ"] in g.sciany:
            uklad_radia.przenies(projekt, e, g.sciany[e["typ"]])
        if e["typ"] in g.galki:
            _zaloz_galke(projekt, e, g.galki[e["typ"]])
        if e["typ"] == uklad_radia.GLOSNIK and g.kratka:
            e["zlacza"].setdefault(projekt["definicje"][e["typ"]]["zlacza"][0]["id"], {}).update(g.kratka)
        if e["typ"] in g.ustawienia:
            e["zlacza"].setdefault(projekt["definicje"][e["typ"]]["zlacza"][0]["id"], {}).update(g.ustawienia[e["typ"]])
        if e["typ"] == uklad_radia.WENTYLATOR:
            uklad_radia.przewiewna_kratka(e)
    uklad_radia.uloz(projekt)
    if g.miejsca:
        _rozstaw(projekt, g)


def _zaloz_galke(projekt, e, wzor):
    """`wzor` to nazwa gotowej gałki albo (nazwa, średnica, wysokość, zmiany)."""
    if isinstance(wzor, str):
        uklad_radia.zaproponuj_galke(projekt, e, wzor)
        return
    nazwa, sr, wys, zmiany = wzor
    uklad_radia.zaloz_galke(e, projekt["definicje"][e["typ"]]["zlacza"][0]["id"], sr, wys, {**galka.gotowa(nazwa)[2], **zmiany})


def _rozstaw(projekt, g):
    """Panel zaprojektowany z góry; program nie układa go potem od nowa, bo rozmieszczenie jest częścią stylu."""
    for typ, punkty in g.miejsca.items():
        for e, (x, y) in zip([e for e in projekt["elementy"] if e["typ"] == typ], punkty):
            uklad_radia.postaw(projekt, e, x, y)
    if g.na_szufladzie:
        uklad_radia.na_jednej_szufladzie(projekt, g.na_szufladzie)
    else:
        uklad_radia.rozloz_szuflady(projekt, [e for e in projekt["elementy"] if pietra.pietro(projekt, e) not in (*pietra.PANELE, pietra.PLECY)])
    projekt["parametry"]["radio_samouklad"] = False


def nowa(klucz, biblioteka, projekt=None, scianki=JAK_W_ZESTAWIE):
    """Gotowa radiostacja w nowym projekcie; `projekt` może wnieść domyślne luzy i śruby użytkownika."""
    projekt = projekt or pr.nowy()
    projekt.update(nazwa=GOTOWE[klucz].nazwa, wkrety=copy.deepcopy(biblioteka.wkrety))
    zastosuj(projekt, klucz, biblioteka, scianki=scianki)
    return projekt


def joker_z_wyboru(wybor, biblioteka, projekt=None):
    """Joker złożony w oknie z pojedynczych wyborów, w nowym projekcie."""
    g, projekt = joker.zestaw(wybor), projekt or pr.nowy()
    projekt.update(nazwa=g.nazwa, wkrety=copy.deepcopy(biblioteka.wkrety))
    wstaw(projekt, g, biblioteka)
    return projekt


def na_zwykly_stol(klucz):
    szer, wys, gl = GOTOWE[klucz].wielkosc
    poza_profilem = PANELE_RAZEM + (KOMORA_Z_TYLU if GOTOWE[klucz].akumulator else 0.0)
    return max(szer, wys, gl - poza_profilem) <= STOL - 5.0

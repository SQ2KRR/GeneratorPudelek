"""Spód i wentylacja radiostacji: nóżki, składana podpórka i szczeliny.

Wszystko poza osobnymi częściami wyrasta z profilu na zewnątrz i od strony
tylnego końca ma skos 45°. Profil stoi na nim w druku, więc nic nie wymaga
podpór, a w środku zostaje wolna droga dla szuflad.
"""

import math
from dataclasses import dataclass

from . import dzielenie, kratka, radiator, radio_plecy, radio_tloczenia, sterowanie, wkrety
from .ksztalty import DODAJ, OTWOR, TLOCZENIE, pryzmat, pudlo, walec
from .pancerz import ZATOPIENIE
from .przestrzen import SWIAT, Uklad
from .szafka_korpus import SKORUPA      # zarys całego profilu w planie, a nie osobny kształt
from enclosure_studio.jezyk import T

PODPORY = {"skladana": T("Składana podpórka i nóżki"), "nozki": T("Przykręcane nóżki TPU"), "klejone": T("Gniazda na samoprzylepne nóżki"), "brak": T("Gładki spód")}
BOKI = {"brak": T("Bez otworów"), "m4": "M4", "m5": "M5", "m6": "M6", "m8": "M8"}
SPOSOBY = {"nakretka": T("Nakrętka wciśnięta od środka"), "wkladka": T("Mosiężna wkładka"), "gwintownik": T("Otwór do nagwintowania")}
WENTYLACJA = {"brak": T("Brak"), "gora": T("Góra"), "boki": T("Boki"), "gora_boki": T("Góra i boki"), "gora_spod": T("Góra i spód"),
              "tyl": T("Tył"), "tyl_boki": T("Tył i boki"), "tyl_gora": T("Tył i góra")}
SCIANKI_SZCZELIN = {"gora": ("gora",), "boki": ("lewo", "prawo"), "gora_boki": ("gora", "lewo", "prawo"), "gora_spod": ("gora", "dol"),
                    "tyl": ("tyl",), "tyl_boki": ("tyl", "lewo", "prawo"), "tyl_gora": ("tyl", "gora")}
PODPORA, NOZKI = "podpora", "nozki"
WYSTEP, OTWOR_BOKU, WIDELKI = T("występ boczny"), T("otwór na boku"), T("widełki podpórki")


@dataclass(frozen=True)
class Gwint:
    """Wymiary nakrętki DIN 934, otworu pod gwintownik i typowej wkładki wtapianej."""

    sr: float
    klucz: float
    nakretka: float
    pod_gwint: float
    wkladka_sr: float
    wkladka_dl: float


GWINTY = {"m4": Gwint(4.0, 7.0, 3.2, 3.3, 5.6, 8.1), "m5": Gwint(5.0, 8.0, 4.0, 4.2, 6.4, 9.5), "m6": Gwint(6.0, 10.0, 5.0, 5.0, 8.0, 12.7), "m8": Gwint(8.0, 13.0, 6.5, 6.8, 9.7, 12.7)}
LUZ_CZOLA, PRZY_CZOLE, WYS_POLA = 2.0, 4.0, 15.0      # pola przed pokrętłem na boku: luz, odsunięcie żeber i wysokość skosu 45°
ZA_SRUBA = 4.0               # tyle słupa zostaje za końcem śruby panelu
OD_KONCA = 16.0              # nóżki i podpórka omijają kołnierze uszczelek na końcach profilu
OD_BOKU = 15.0               # i słupy śrub w narożach
SLUP_NOZKI, WYS_SLUPA, LUZ_NOZKI = 4.5, 5.0, 0.2
RAMIE, PLYTKA_WIDELEK, LUZ_RAMIENIA = 8.0, 4.0, 0.4
POD_SCIANKA = 5.5            # oś podpórki pod spodem profilu
NAJKROTSZA_PODPORA = 24.0
WYCHYLENIE = 15.0            # rozłożona podpórka stoi lekko do przodu, więc ciężar ją blokuje, a nie składa
SPIECIE = "sruba_m3x10"
# Rysunek w płaszczyźnie (y, −z) ciągnięty wzdłuż x oraz w płaszczyźnie (y, na zewnątrz) ciągnięty wzdłuż z.
WZDLUZ_X = Uklad(((0, 0, 1), (1, 0, 0), (0, 1, 0)))


def pominac(plan, panel, k):
    """Na spodzie nie ma żeber, bo stoi na nim cała radiostacja. Żebro, które trafiłoby na głośnik albo pokrętło, znika całe: krótkie kikuty wyglądają jak błąd."""
    if k.opis not in (T("żebro"), radiator.OPIS) or k.czesc != "korpus":
        return False
    naroza, wym = [panel.uklad.zloz(k.uklad).punkt(k.uklad.odwrotnie(n)) for n in k.bryla().naroza()], plan.szafka
    zakres = [(min(q[i] for q in naroza), max(q[i] for q in naroza)) for i in range(3)]
    if zakres[2][1] < 0.5:
        return True
    nr = "gora" if zakres[2][0] > wym.h - 1.0 else "lewo" if zakres[0][1] < 1.0 else "prawo"
    od, do = zakres[0 if nr == "gora" else 2]
    if dzielenie.bez_zebra(wym, (od + do) / 2, nr == "gora"):
        return True
    return any(od < b and do > a for a, b in _zajete_na_boku(wym, nr))


def _zajete_na_boku(wym, nr):
    """[(od, do)] w poprzek profilu: miejsca, przed którymi stoi coś większego od żebra."""
    panel, os = wym.panele[nr], 0 if nr in ("gora", "dol") else 2
    wynik = []
    for u in panel.elementy.values():
        for z in (z for z in u.zlacza if z.otwarte and z.sciana == "pokrywa"):
            srodek, r = panel.uklad.punkt(z.punkt)[os], promien_czola(panel.plan, u, z) + PRZY_CZOLE
            wynik.append((srodek - r, srodek + r))
    return wynik


def promien_czola(plan, u, z):
    """Promień wokół osi złącza, który zajmuje przed ścianką kratka, gałka, kołnierz albo łeb elementu."""
    lico, okragle = plan.wnetrze.h + plan.p["pokrywa"], z.rodzaj in ("sterowanie", "dostep", "dioda")
    r = [kratka.zasieg(z) if z.rodzaj == kratka.RODZAJ else z.gniazdo["srednica"] / 2 + 2.0 if "srednica" in z.gniazdo else math.hypot(z.gniazdo["szer"], z.gniazdo["wys"]) / 2]
    if z.rodzaj == "sterowanie":
        r.append(sterowanie.zasieg(z))
    for b in (b for b in u.bryly if b.gora[2] > lico + 0.3 and b.rola != "przewody"):
        polowy = [max(abs(b.dol[i] - z.punkt[i]), abs(b.gora[i] - z.punkt[i])) for i in range(2)]
        r.append(max(polowy) if okragle else math.hypot(*polowy))
    return max(r)


def pola_na_czola(plan, wym):
    """Słupy śrub i żebra profilu biegną przez całą długość, więc przed pokrętłem albo gniazdem na boku powierzchnia ma być płaska."""
    for nr in ("gora", "lewo", "prawo"):
        panel = wym.panele[nr]
        lico = panel.plan.wnetrze.h + panel.plan.p["pokrywa"]
        for u in panel.elementy.values():
            for z in (z for z in u.zlacza if z.otwarte and z.sciana == "pokrywa" and z.rodzaj != kratka.RODZAJ):
                plan.ksztalty.append(walec("korpus", OTWOR, z.punkt[0], z.punkt[1], promien_czola(panel.plan, u, z) + LUZ_CZOLA, lico, lico + WYS_POLA, panel.uklad, T("pole kratki"), u.id, WYS_POLA))


def przerwa_w_slupach(plan, wym):
    """(od, do) wzdłuż profilu, gdzie na spodzie nie ma słupów śrub: tam składa się podpórka. None, gdy słupy biegną przez całą długość."""
    if plan.p["radio_podpora"] != "skladana":
        return None
    dlugosci = {nr: wym.panele[nr].plan.polaczenie_pokrywy.glebokosc + ZA_SRUBA for nr in wym.konce if wym.panele[nr].plan.polaczenie_pokrywy}
    od, do = dlugosci.get("przod", 0.0), wym.dl - dlugosci.get("tyl", 0.0)
    return (od, do) if do - od > 10.0 else None


def pas_boku(p):
    """Najmniejsza szerokość pasa z szynami; otwory boczne niczego od niego nie chcą, bo ich występ jest na zewnątrz."""
    return p["szafka_listwa"]


def zbuduj(plan, wym):
    for budowa in (_nozki, _podpora, _wentylacja):
        budowa(plan, wym, plan.p)


# ------------------------------------------------------------------ wspólne

def zasieg_profilu(plan, os, znak):
    """Jak daleko od osi wystaje sam profil z żebrami i słupami śrub."""
    bryly = [k.bryla() for k in plan.ksztalty if k.czesc == "korpus" and k.dzialanie == DODAJ and k.opis not in (WYSTEP, WIDELKI)]
    return max(b.gora[os] for b in bryly) if znak > 0 else min(b.dol[os] for b in bryly)


def dol(plan):
    """Najniższy punkt samego profilu."""
    return zasieg_profilu(plan, 2, -1)


def gora_profilu(plan):
    return zasieg_profilu(plan, 2, 1)


def wystep_boczny(plan, x_lica, znak, y, z, r, wys, opis=WYSTEP):
    """Pogrubienie boku o ściętych brzegach; `wys` mierzy się od lica ścianki."""
    lico = x_lica - znak * ZATOPIENIE
    stopa = r + wys + ZATOPIENIE
    zarys = [(lico, y - stopa), (x_lica + znak * wys, y - r), (x_lica + znak * wys, y + r), (lico, y + stopa)]
    plan.ksztalty.append(pryzmat("korpus", DODAJ, zarys if znak < 0 else zarys[::-1], z - r, z + r, SWIAT, opis))


def _wystep_spodu(plan, wym, x, y, r, wys, opis=WYSTEP):
    """To samo na spodzie, jako pryzmat ciągnięty wzdłuż x."""
    s, stopa = wym.scianka, r + wys + ZATOPIENIE
    zarys = [(y - stopa, -s + ZATOPIENIE), (y - r, -s - wys), (y + r, -s - wys), (y + stopa, -s + ZATOPIENIE)]
    plan.ksztalty.append(pryzmat("korpus", DODAJ, zarys, x - r, x + r, WZDLUZ_X, opis))


SPOD = Uklad(((1, 0, 0), (0, -1, 0), (0, 0, -1)))      # oś z w dół


# ------------------------------------------------------------------ nóżki i podpórka

def wysokosc_nozek(plan, wym):
    """Od spodu ścianki do stołu; nóżka wystaje poniżej słupów śrub, a przy podpórce mieści ją złożoną."""
    p, wystaje = plan.p, -wym.scianka - dol(plan)
    zlozona = POD_SCIANKA + RAMIE / 2 + 1.0 if p["radio_podpora"] == "skladana" else 0.0
    return max(p["radio_nozka_wys"], wystaje + 2.0, zlozona, WYS_SLUPA + 3.5)


def miejsca_nozek(plan, wym, od_konca=OD_KONCA):
    x0, y0 = min(OD_BOKU, wym.w / 4), min(od_konca, wym.dl / 3)
    if wym.plecy:
        return [(x0, y0), (wym.w - x0, y0)]      # tylna para stoi pod komorą i skrzynką
    return [(x, y) for x in (x0, wym.w - x0) for y in (y0, wym.dl - y0)]


def _nozki(plan, wym, p):
    rodzaj = p["radio_podpora"]
    if rodzaj == "brak":
        return
    if rodzaj == "klejone":
        _gniazda_klejone(plan, wym, p)
        return
    wkret = plan.projekt["wkrety"].get(SPIECIE)
    wys, r = wysokosc_nozek(plan, wym), p["radio_nozka_sr"] / 2
    zew, pod_lbem = -wym.scianka - wys, 3.0
    pol = wkrety.dobierz(wkret, pod_lbem - (0.0), WYS_SLUPA + wym.scianka) if wkret else None
    wewn = -wym.scianka - WYS_SLUPA
    for x, y in miejsca_nozek(plan, wym):
        _wystep_spodu(plan, wym, x, y, SLUP_NOZKI, WYS_SLUPA)
        plan.ksztalty += [
            walec(NOZKI, DODAJ, x, -y, r, wym.scianka + 0.4, -zew - 1.0, SPOD, T("nóżka")), walec(NOZKI, DODAJ, x, -y, r - 1.0, -zew, -zew - 1.0, SPOD, T("nóżka"), rozszerzenie=1.0),
            pudlo(NOZKI, OTWOR, x - SLUP_NOZKI - LUZ_NOZKI, -y - r - 1.0, x + SLUP_NOZKI + LUZ_NOZKI, -y + r + 1.0, wym.scianka - 1.0, -wewn + LUZ_NOZKI, SPOD, T("gniazdo nóżki"))]
        if pol:
            plan.ksztalty += [walec("korpus", OTWOR, x, -y, wkrety.srednica_otworu(wkret, p["kompensacja_otworow"]) / 2, -wewn - pol.glebokosc, -wewn + 0.5, SPOD, T("otwór pod wkręt")),
                              walec(NOZKI, OTWOR, x, -y, wkret["przelot"] / 2, 0.0, -zew + 1.0, SPOD, T("otwór nóżki")),
                              walec(NOZKI, OTWOR, x, -y, wkret["srednica_lba"] / 2 + 0.5, -wewn + pod_lbem, -zew + 1.0, SPOD, T("otwór nóżki"))]
            plan.wkrety_szuflady.append(wkret)


def _gniazda_klejone(plan, wym, p):
    r = p["radio_nozka_sr"] / 2
    wys = max(-wym.scianka - dol(plan), 0.0) + 0.8
    for x, y in miejsca_nozek(plan, wym, max(OD_KONCA, r + wys + 3.5)):
        _wystep_spodu(plan, wym, x, y, r + 1.6, wys)
        plan.ksztalty.append(walec("korpus", OTWOR, x, -y, r + 0.3, wym.scianka + wys - 0.8, wym.scianka + wys + 1.0, SPOD, T("gniazdo nóżki")))
    if not wym.plecy:
        return
    for czesc, x, y in radio_plecy.miejsca_nozek(wym, r + 1.6 + wys):
        # Stożek zamiast skosu: komorę drukuje się na boku, a skrzynkę na dnie, więc brzeg ma być łagodny z każdej strony.
        plan.ksztalty += [walec(czesc, DODAJ, x, -y, r + 1.6, wym.scianka + wys, wym.scianka - ZATOPIENIE, SPOD, WYSTEP, rozszerzenie=wys + ZATOPIENIE),
                          walec(czesc, OTWOR, x, -y, r + 0.3, wym.scianka + wys - 0.8, wym.scianka + wys + 1.0, SPOD, T("gniazdo nóżki"))]


@dataclass(frozen=True)
class Podpora:
    """Składana podpórka: rama w kształcie U na dwóch osiach pod przodem radiostacji."""

    x0: float                   # środki ramion
    x1: float
    y: float                    # oś
    z: float
    dl: float                   # od osi do stołu, gdy jest rozłożona


def podpora(plan, wym):
    p = plan.p
    wys = wysokosc_nozek(plan, wym)
    x0 = min(OD_BOKU, wym.w / 4) + p["radio_nozka_sr"] / 2 + PLYTKA_WIDELEK + LUZ_RAMIENIA + RAMIE / 2 + 1.5
    przerwa = przerwa_w_slupach(plan, wym) or (0.0, wym.dl)
    y = max(OD_KONCA + p["radio_nozka_sr"] / 2 + 12.0, przerwa[0] + 10.0)
    tyl = wym.dl - OD_KONCA
    opada = wys + (tyl - y) * math.tan(math.radians(p["radio_podpora_kat"]))
    # Poprzeczka krótszej podpórki po złożeniu uderzałaby w widełki.
    dl = max((opada - POD_SCIANKA) / math.cos(math.radians(WYCHYLENIE)), NAJKROTSZA_PODPORA)
    return Podpora(x0, wym.w - x0, y, -wym.scianka - POD_SCIANKA, dl)


def kat_podpory(plan, wym):
    """O ile stopni rozłożona podpórka naprawdę podnosi przód."""
    q = podpora(plan, wym)
    przod = q.dl * math.cos(math.radians(WYCHYLENIE)) + POD_SCIANKA
    return math.degrees(math.atan2(przod - wysokosc_nozek(plan, wym), wym.dl - OD_KONCA - q.y))


def _podpora(plan, wym, p):
    if p["radio_podpora"] != "skladana":
        return
    q, wkret = podpora(plan, wym), plan.projekt["wkrety"].get(SPIECIE)
    if q.x1 - q.x0 < 24.0 or q.y + q.dl > (przerwa_w_slupach(plan, wym) or (0.0, wym.dl - 4.0))[1]:
        plan.uwagi.append(("ostrzezenie", "", T("składana podpórka nie mieści się pod tak małą radiostacją; zmniejsz kąt albo wybierz same nóżki")))
        return
    if kat_podpory(plan, wym) > p["radio_podpora_kat"] + 0.5:
        plan.uwagi.append(("informacja", "", T("podpórka podniesie przód o {0:.0f}°, bo krótszej nie da się złożyć").format(kat_podpory(plan, wym))))
    s, a = wym.scianka, math.radians(WYCHYLENIE)
    spod = q.z - RAMIE / 2 - 0.5
    for x, do_srodka in ((q.x0, 1), (q.x1, -1)):
        pol = RAMIE / 2 + LUZ_RAMIENIA
        for znak in (-1, 1):
            xa, xb = sorted((x + znak * pol, x + znak * (pol + PLYTKA_WIDELEK)))
            zarys = [(q.y - 9.0, -s + ZATOPIENIE), (q.y - 7.0, spod), (q.y + 5.5, spod), (q.y + 5.5 + (-s - spod) + ZATOPIENIE, -s + ZATOPIENIE)]
            plan.ksztalty.append(pryzmat("korpus", DODAJ, zarys, xa, xb, WZDLUZ_X, WIDELKI))
        # Zderzak między płytkami: rozłożone ramię opiera się o niego całą szerokością.
        lico = RAMIE / 2 + 0.2
        na_licu = lambda z: q.y - math.tan(a) * (q.z - z) - lico / math.cos(a)
        zderzak = [(q.y - 9.0, -s + ZATOPIENIE), (q.y - 7.0, spod), (na_licu(spod), spod), (na_licu(-s + ZATOPIENIE), -s + ZATOPIENIE)]
        if na_licu(spod) > q.y - 6.8:
            plan.ksztalty.append(pryzmat("korpus", DODAJ, zderzak, x - pol - 0.2, x + pol + 0.2, WZDLUZ_X, WIDELKI))
        if wkret:
            xa, xb = sorted((x + do_srodka * (pol - 0.5), x + do_srodka * (pol + PLYTKA_WIDELEK + 0.5)))
            plan.ksztalty.append(walec("korpus", OTWOR, q.y, q.z, wkret["przelot"] / 2, xa, xb, WZDLUZ_X, T("oś podpórki")))
            plan.wkrety_szuflady.append(wkret)
    plan.ksztalty += _rama(plan, q, wkret)


def _rama(plan, q, wkret):
    """Podpórka złożona, czyli wzdłuż spodu: tak leży w transporcie i tak ją pokazuje podgląd."""
    b, koniec = RAMIE / 2, q.y + q.dl
    ksztalty = [pudlo(PODPORA, DODAJ, q.x0 - b, q.y, q.x0 + b, koniec, q.z - b, q.z + b, SWIAT, T("podpórka")), pudlo(PODPORA, DODAJ, q.x1 - b, q.y, q.x1 + b, koniec, q.z - b, q.z + b, SWIAT, T("podpórka")),
                pudlo(PODPORA, DODAJ, q.x0 - b, koniec - RAMIE, q.x1 + b, koniec, q.z - b, q.z + b, SWIAT, T("podpórka"), r=2.0)]
    for x, do_srodka in ((q.x0, 1), (q.x1, -1)):
        ksztalty.append(walec(PODPORA, DODAJ, q.y, q.z, b, x - b, x + b, WZDLUZ_X, T("podpórka")))
        if wkret:
            xa, xb = sorted((x + do_srodka * (b + 0.5), x + do_srodka * (b - 6.3)))
            ksztalty.append(walec(PODPORA, OTWOR, q.y, q.z, wkrety.srednica_otworu(wkret, plan.p["kompensacja_otworow"]) / 2, xa, xb, WZDLUZ_X, T("oś podpórki")))
    return ksztalty


# ------------------------------------------------------------------ wentylacja

def _wentylacja(plan, wym, p):
    """Szczeliny wzdłuż profilu, czyli w druku pionowe."""
    gdzie = SCIANKI_SZCZELIN.get(p["radio_wentylacja"])
    if not gdzie:
        return
    if p["uszczelnienie"]:
        plan.uwagi.append(("ostrzezenie", "", T("szczelina wentylacyjna i szczelność wykluczają się; radiostacja została bez szczelin")))
        return
    b, dl, krok = p["szczelina_szer"] / 2, p["szczelina_dl"], p["szczelina_szer"] + p["szczelina_odstep"]
    ys, gruba = _rownomiernie(12.0 + dl / 2, wym.dl - 12.0 - dl / 2, dl + 6.0), wym.scianka + 1.0
    if "tyl" in gdzie:
        _szczeliny_tylu(plan, wym, b, dl, krok)
    for nr in ("gora", "dol"):
        if nr in gdzie:
            z0, z1 = (wym.h - 0.5, wym.h + gruba) if nr == "gora" else (-gruba, 0.5)
            wolne = _wolne_od_przeszkod(plan, wym, nr)
            for x in _rownomiernie(wym.w * 0.15, wym.w * 0.85, krok):
                plan.ksztalty += [pudlo("korpus", OTWOR, x - b, y - dl / 2, x + b, y + dl / 2, z0, z1, SWIAT, T("szczelina"), r=b * 0.98) for y in ys if wolne(x - b, y - dl / 2, x + b, y + dl / 2)]
    if "lewo" not in gdzie:
        return
    szyny = [(q.z - wym.polka - b, q.z + q.dno + wym.p["szafka_luz_pion"] + wym.polka + b) for q in wym.pietra]
    for nr, x0, x1 in (("lewo", -gruba, 0.5), ("prawo", wym.w - 0.5, wym.w + gruba)):
        wolne = _wolne_od_przeszkod(plan, wym, nr)
        for z in _rownomiernie(wym.h * 0.15, wym.h * 0.85, krok):
            if any(od < z < do for od, do in szyny):
                continue
            plan.ksztalty += [pudlo("korpus", OTWOR, y - dl / 2, z - b, y + dl / 2, z + b, x0, x1, WZDLUZ_X, T("szczelina"), r=b * 0.98) for y in ys if wolne(y - dl / 2, z - b, y + dl / 2, z + b)]


def _szczeliny_tylu(plan, wym, b, dl, krok):
    """Szczeliny w całej wolnej części tylnego panelu, między złączami i wentylatorami."""
    panel, brzeg = wym.panele["tyl"], 14.0
    lico, gruba = panel.plan.wnetrze.h + panel.plan.p["pokrywa"], panel.plan.p["pokrywa"] + 1.0
    wolne = _wolne_od_przeszkod(plan, wym, "tyl")
    od, do = wym.plecy.skrzynka if wym.plecy else (0.0, wym.w)
    for z in _rownomiernie(brzeg + dl / 2, wym.h - brzeg - dl / 2, dl + 5.0):
        plan.ksztalty += [pudlo("pokrywa_tyl", OTWOR, x - b, y - dl / 2, x + b, y + dl / 2, lico - gruba, lico + 1.0, panel.uklad, T("szczelina"), r=b * 0.98)
                          for q in _rownomiernie(od + brzeg, do - brzeg, krok) if wolne(q - b, z - dl / 2, q + b, z + dl / 2)
                          for x, y, _ in (panel.uklad.odwrotnie((q, wym.dl, z)),)]


def _wolne_od_przeszkod(plan, wym, nr):
    """Funkcja mówiąca, czy prostokąt na ściance omija jej elementy, żebra, słupy śrub i występy."""
    osie, granica = {"gora": ((0, 1), lambda b: b.gora[2] > wym.h + 0.5), "dol": ((0, 1), lambda b: b.dol[2] < -0.5), "lewo": ((1, 2), lambda b: b.dol[0] < -0.5), "prawo": ((1, 2), lambda b: b.gora[0] > wym.w + 0.5), "tyl": ((0, 2), lambda b: b.dol[1] > wym.dl - 0.5)}[nr]
    # Płyta tylnego panelu nie jest przeszkodą, bo to w niej powstają szczeliny; przeszkadzają tylko mocowania elementów.
    czesc, bez = ("pokrywa_tyl", (SKORUPA, "")) if nr == "tyl" else ("korpus", (SKORUPA,))
    bryly = [k.bryla() for k in plan.ksztalty if k.czesc == czesc and k.dzialanie == DODAJ and k.wlasciciel not in bez and k.opis != TLOCZENIE]
    zajete = [(b, 1.5) for b in bryly if granica(b)] + [(b, 6.0) for i in wym.panele[nr].elementy for b in plan.umieszczone[i].bryly]
    prostokaty = [(b.dol[osie[0]] - m, b.dol[osie[1]] - m, b.gora[osie[0]] + m, b.gora[osie[1]] + m) for b, m in zajete]
    poza_listwami = radio_tloczenia.omija([k for k in plan.ksztalty if k.opis == TLOCZENIE and granica(k.bryla())], osie)
    return lambda x0, y0, x1, y1: not any(x0 < q[2] and x1 > q[0] and y0 < q[3] and y1 > q[1] for q in prostokaty) and poza_listwami(x0, y0, x1, y1)


def _rownomiernie(od, do, krok):
    if do < od:
        return []
    ile = int((do - od) / krok + 1e-6)
    poczatek = (od + do - ile * krok) / 2
    return [poczatek + k * krok for k in range(ile + 1)]

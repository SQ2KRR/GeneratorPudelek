"""Bryły radiostacji: profil z dwóch pudełek bez dna, panele i ustawienie części do druku."""

import dataclasses

import FreeCAD as App

from ..rdzen import konstrukcja, pancerz, pietra, radio_dodatki, radio_plecy, radio_uchwyty
from ..rdzen.ksztalty import DODAJ, OTWOR, PODCIECIE, pryzmat, pudlo
from ..rdzen.przestrzen import SWIAT
from . import gwint, obudowa, szafka
from .prymitywy import W, bryla, grupy, oczysc, odetchnij, otwory, polacz, polozenie, utrwal_polozenie
from enclosure_studio.jezyk import T

NIESKONCZONOSC = 2000.0


def na_miejsce(s, uklad):
    s = s.copy()
    s.Placement = polozenie(uklad).multiply(s.Placement)
    return utrwal_polozenie(s)


def korpus(plan, uwagi):
    """Oba pudełka stykają się plecami bez dna, więc zostaje sama rura prostokątna z kołnierzami, słupami śrub i żebrami."""
    konce = [_koniec(plan, plan.szafka.panele[nr], uwagi) for nr in plan.szafka.konce]
    wlasne = [k for k in plan.wlasne if k.czesc == "korpus"]
    dodatki = grupy([k for k in wlasne if k.dzialanie != OTWOR])
    wyciecia, gwinty = otwory([k for k in wlasne if k.rodzaj != "gwint"]), []
    for nr in pietra.BOKI:
        panel = plan.szafka.panele[nr]
        swoje = [dataclasses.replace(k, uklad=panel.uklad.zloz(k.uklad)) for k in panel.plan.ksztalty if k.czesc == "pokrywa"]
        dodatki += grupy([k for k in swoje if k.dzialanie in (DODAJ, PODCIECIE)])
        wyciecia += otwory([k for k in swoje if k.rodzaj != "gwint"])
        gwinty += [k for k in swoje if k.rodzaj == "gwint"]
    konce = _bez_slupow_na_srodku_spodu(plan, konce)
    s = konce[0].multiFuse(konce[1:] + dodatki)
    for k in gwinty:
        s = gwint.natnij(s, k)
    return oczysc(s.cut(wyciecia) if wyciecia else s, "korpus")


def _bez_slupow_na_srodku_spodu(plan, konce):
    """Podpórka składa się między słupami przodu i tyłu. Przednie kończą się skosem 45°, bo w druku zaczynają się w powietrzu."""
    przerwa, s, w = radio_dodatki.przerwa_w_slupach(plan, plan.szafka), plan.szafka.scianka, plan.szafka.w
    if przerwa is None or plan.p["naroza"] != "pancerne":
        return konce
    (od, do), h = przerwa, 40.0
    naroze = pancerz.zasieg_naroza(plan.p, plan.szafka.panele["przod"].plan.pas, plan.szafka.panele["przod"].plan.polaczenie_pokrywy.wkret) + 0.5
    zarys = [(od, -s), (od - h, -s - h), (do, -s - h), (do, -s)]
    # Słupy narożne zostają całe, bo stoją poza podpórką i usztywniają krawędzie.
    klin = bryla(pryzmat("", DODAJ, zarys, naroze, w - naroze, radio_dodatki.WZDLUZ_X))
    return [k.cut(klin) for k in konce]


def _koniec(plan, panel, uwagi):
    swoje = [k for k in panel.plan.ksztalty if not radio_dodatki.pominac(plan, panel, k)]
    caly = obudowa.korpus(dataclasses.replace(panel.plan, ksztalty=swoje), uwagi)
    a = NIESKONCZONOSC
    return na_miejsce(caly.common(bryla(pudlo("", DODAJ, -a, -a, a, a, 0.0, a, panel.uklad.__class__()))), panel.uklad)


def pokrywa(plan, panel, uwagi):
    s = na_miejsce(obudowa.pokrywa(panel.plan, uwagi), panel.uklad)
    wyciecia = otwory([k for k in plan.wlasne if k.czesc == f"pokrywa_{panel.nazwa}"])
    odetchnij()
    return oczysc(s.cut(wyciecia), "pokrywa") if wyciecia else s


def osobne(plan):
    """Części, które nie należą do żadnej ścianki ani szuflady: nóżki, podpórka, kabłąk, rączki."""
    return list(dict.fromkeys(k.czesc for k in plan.wlasne if k.czesc not in ("korpus", radio_plecy.SKRZYNKA, "komora_aku") and not k.czesc.startswith("pokrywa_")))


def panel_czesci(plan, klucz):
    """(panel, nazwa części w jego pudełku) albo None dla profilu, szuflad i dodatków."""
    poczatek, _, koniec = klucz.rpartition("_")
    if koniec in pietra.KONCE and poczatek in ("pokrywa", "uszczelka"):
        return plan.szafka.panele[koniec], poczatek
    return next(((q, klucz) for q in plan.szafka.panele.values() if koniec in q.elementy), None)


def obrot_do_druku(plan, klucz):
    """Kierunek części, która nie należy do żadnego panelu, zwrócony na stole drukarki w dół."""
    if klucz == "korpus":
        return W(0, 1, 0)      # profil stoi na tylnym końcu, więc szyny i żebra są pionowe
    if klucz == radio_plecy.SKRZYNKA:
        return W(0, -1, 0)     # dnem na stole, otwarta do góry
    if klucz in ("kaseta_aku", radio_plecy.USZCZELKA) or klucz.startswith("uszczelka_aku"):
        return W(0, -1, 0)     # płaskim kołnierzem na stole
    kierunek = radio_uchwyty.dol_w_druku(plan, klucz)
    return W(*kierunek) if kierunek else None


# ------------------------------------------------------------------ próbnik zębów pałąka

NA_BOKU = (radio_dodatki.WYSTEP, radio_dodatki.OTWOR_BOKU, radio_uchwyty.GNIAZDO_NAKRETKI, radio_uchwyty.ZAB)
ZAPAS_PROBKI = 8.0


def probnik_palaka(projekt):
    """[(nazwa, bryła)]: kawałek boku z gwintem i zębami, koniec ramienia i pokrętło, każde ułożone tak jak cała część."""
    p = {**projekt["parametry"], "ksztalt": "radiowa", "radio_palak_pozycja": "rekojesc", "radio_palak_budowa": "calosc", "radio_raczki": "brak", "radio_szer": 0.0, "radio_wys": 0.0, "radio_gl": 0.0}
    radio_uchwyty.wybierz(p, "radio_uchwyt", "palak")
    # Pusta radiostacja ma te same zęby i ten sam gwint, a liczy się od razu.
    plan = konstrukcja.zbuduj({**projekt, "parametry": p, "elementy": [], "przewody": []})
    (y, z), r, wym = radio_uchwyty.otwory_bokow(plan, plan.szafka)[0], radio_uchwyty.TARCZE[p["radio_boki"]] + ZAPAS_PROBKI, plan.szafka
    lewe = [k for k in plan.ksztalty if k.bryla().gora[0] < wym.w / 2]
    # Występy podpórki mają ten sam opis, ale leżą niżej, na spodzie profilu.
    na_boku = [k for k in lewe if k.czesc == "korpus" and k.opis in NA_BOKU and k.bryla().gora[2] > 0.0 and k.bryla().dol[0] < -wym.scianka]
    scianka = pudlo("korpus", DODAJ, -wym.scianka, y - r - 4.0, 0.0, y + r + 4.0, z - r, z + r, SWIAT)
    bok = _z_ksztaltow([scianka] + na_boku, T("bok"))
    ramie = _z_ksztaltow([k for k in lewe if k.czesc == radio_uchwyty.PALAK and k.opis in (radio_uchwyty.RAMIE, radio_uchwyty.ZAB, radio_uchwyty.OTWOR_PALAKA)], radio_uchwyty.RAMIE)
    a = NIESKONCZONOSC
    ramie = oczysc(ramie.common(bryla(pudlo("", DODAJ, -a, -a, wym.w / 2, a, -a, z + r + 6.0, SWIAT))), radio_uchwyty.RAMIE)
    wynik = [(T("Próbka boku z zębami"), "korpus", bok), (T("Próbka ramienia pałąka"), radio_uchwyty.PALAK, ramie), (T("Pokrętło"), "pokretlo_1", szafka.czesc(plan, "pokretlo_1"))]
    return [(nazwa, _na_stol(plan, klucz, s)) for nazwa, klucz, s in wynik]


def _z_ksztaltow(ksztalty, nazwa):
    return oczysc(polacz(grupy([k for k in ksztalty if k.dzialanie != OTWOR])).cut(otwory(ksztalty)), nazwa)


def _na_stol(plan, klucz, s):
    w_dol = obrot_do_druku(plan, klucz)
    s.Placement = App.Placement(W(), App.Rotation(w_dol, W(0, 0, -1)) if w_dol else App.Rotation()).multiply(s.Placement)
    return utrwal_polozenie(s)

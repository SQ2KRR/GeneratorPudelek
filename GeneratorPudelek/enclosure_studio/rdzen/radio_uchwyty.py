"""Za co się radiostację trzyma: otwory z gwintem na bokach, moletowane rączki, obracany pałąk i kabłąk.

Pałąk ma dwie tarcze z zębami, które wchodzą w zęby na bokach profilu. Śruba
tylko je dociska, a położenia pilnują zęby, więc podstawka nie złoży się pod
ciężarem, a rękojeść nie obróci w dłoni. Po odkręceniu dwóch gałek schodzi cały.
Pałąk szerszy niż stół drukarki to dwa ramiona i rękojeść, skręcone prętem.
"""

import math
from dataclasses import dataclass, replace

from . import drukarka, galka, moletka
from .ksztalty import DODAJ, OTWOR, pryzmat, pudlo, walec
from .przestrzen import SWIAT, Uklad
from .radio_dodatki import GWINTY, WZDLUZ_X, dol, gora_profilu, wysokosc_nozek, wystep_boczny, zasieg_profilu, OTWOR_BOKU
from .szuflada import NA_CZOLE
from enclosure_studio.jezyk import T

UCHWYTY = {"brak": T("Bez uchwytu"), "palak": T("Pałąk: podstawka i rękojeść"), "kablak": T("Kabłąk do przykręcenia"), "gorny": T("Rączka na górze")}
W_LISCIE = {k: v for k, v in UCHWYTY.items() if k != "gorny"}      # rączka na górze została dla starszych projektów, ale nowych już nie proponujemy
NA_BOKACH = ("palak", "kablak")
RACZKI = {"brak": T("Bez rączek"), "moletowane": T("Moletowane rączki"), "gladkie": T("Gładkie rączki"), "oslony": T("Osłony po bokach panelu")}
POZYCJE = {"podstawka": T("Rozłożony jako podstawka"), "rekojesc": T("Podniesiony do noszenia")}
PRETY = {"brak": T("Bez pręta"), "m6": T("Pręt gwintowany M6"), "m8": T("Pręt gwintowany M8")}
BUDOWY_PALAKA = {"sam": T("Dobierz do stołu drukarki"), "calosc": T("W jednym kawałku"), "czesci": T("Z trzech części")}
RACZKA, KABLAK, PALAK, POKRETLO, PODKLADKI = "raczka", "kablak", "palak", "pokretlo", "uszczelka_raczek"
REKOJESC, OWIJKA = "rekojesc", "owijka"
RAMIE_PALAKA, CHWYT_PALAKA = "ramie_palaka", "chwyt_palaka"      # części pałąka skręcanego z trzech kawałków
PALAKI = (PALAK, RAMIE_PALAKA, CHWYT_PALAKA)
GNIAZDO_NAKRETKI = T("gniazdo nakrętki")

PRZED_NAKRETKA, PRZED_NAKRETKA_PALAKA = 3.5, 6.0      # tyle tworzywa ściska śruba między nakrętką a uchwytem
TARCZE = {"m4": 12.0, "m5": 13.0, "m6": 15.0, "m8": 18.0}
ZEBY = 24                    # pałąk ustawia się co 15°
ZAB, RAMIE, OTWOR_PALAKA = T("ząb tarczy"), T("pałąk"), T("otwór pałąka")
LUZ_OBROTU = 8.0             # tyle zostaje między rękojeścią a narożem, które mija
NA_DLON = 34.0               # między górą radiostacji a rękojeścią
PLASKI = 0.71                # płaski spód wałka przy 45°: niżej tworzywo wisiałoby w powietrzu
WZMOCNIENIE = 7.0            # skos w kącie między ramieniem a rękojeścią
GNIAZDO, POL_CZOPA, LUZ_CZOPA = 7.0, 8.0, 0.2      # głębokość gniazda w ramieniu oraz połowa szerokości i luz końca rękojeści, który w nie wchodzi
SZARPNIECIE = 3.0            # przy podnoszeniu i potknięciu uchwyt dostaje kilka razy więcej niż sam ciężar
NAPREZENIE = 8.0             # MPa; powyżej drukowany uchwyt przestaje być solidny
GR_KABLAKA, SZER_KABLAKA = 7.0, 26.0
STOPA, GR_STOPY, SRUBA_STOPY, GR_SLUPKA = 20.0, 7.0, 12.0, 11.0      # rączka na górze: połowa stopy, jej grubość, śruby od środka stopy i grubość słupka
POL_REKOJESCI, GR_REKOJESCI, SCIANKA_OWIJKI = 13.0, 11.0, 3.0
GR_OSLONY, RAMA_OSLONY, OD_KONCA_OKNA = 14.0, 9.0, 30.0      # grubość osłony panelu, pas nad oknem na palce i odległość okna od jej końców
SRUBA_RACZKI = GWINTY["m5"]
LEB_PODKLADKA = 14.0         # łeb M5 z podkładką
NAD_NAKRETKA, NAJMNIEJ_DLONI = 9.0, 45.0
SR_POKRETLA, WYS_POKRETLA = {"m4": 28.0, "m5": 30.0, "m6": 36.0, "m8": 42.0}, {"m4": 13.0, "m5": 14.0, "m6": 17.0, "m8": 20.0}
DLUGOSCI_SRUB = (12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 70, 80)


def wybierz(p, nazwa, wartosc):
    """Uchwyt dobiera sobie najmocniejszy gwint, a rezygnacja z otworów zdejmuje także uchwyt."""
    p[nazwa] = wartosc
    if nazwa == "radio_uchwyt" and wartosc in NA_BOKACH and p["radio_boki"] == "brak":
        p.update(radio_boki="m8", radio_boki_sposob="nakretka")
    if nazwa == "radio_boki" and wartosc == "brak" and p["radio_uchwyt"] in NA_BOKACH:
        p["radio_uchwyt"] = "brak"


Z_BOKU_PANELU = Uklad(((0, 0, 1), (0, -1, 0), (1, 0, 0)))      # rysunek (wysokość, odległość przed panelem) ciągnięty wzdłuż x


def boki(plan, wym):
    """Występy z gwintem; muszą powstać przed szczelinami, które je omijają."""
    p, miejsca = plan.p, otwory_bokow(plan, wym)
    if p["radio_uchwyt"] in NA_BOKACH and not miejsca:
        plan.uwagi.append(("ostrzezenie", "", T("uchwyt trzyma się na śrubach z boku; wybierz gwint otworów na bokach")))
    if not miejsca:
        return
    g, wys, r, luz = GWINTY[p["radio_boki"]], wysokosc_wystepu(plan, wym), _promien_wystepu(p), p["kompensacja_otworow"] / 2
    if any(y - r - wys < 3.0 or y + r + wys > wym.dl - 3.0 for y, _ in miejsca):
        plan.uwagi.append(("ostrzezenie", "", T("otwory na boku stoją za blisko końca profilu; pogłęb radiostację, przesuń je albo zmniejsz rozstaw")))
    for znak, x in _strony(wym):
        u = _z_boku(znak, x)
        for y, z in miejsca:
            wystep_boczny(plan, x, znak, y, z, r, wys)
            plan.ksztalty += _otwor_z_gwintem(p, g, (-znak * z, y), -wym.scianka, wys, u, luz)
            if p["radio_uchwyt"] == "palak":
                plan.ksztalty += _zeby("korpus", DODAJ, p, u.zloz(Uklad(przesuniecie=(-znak * z, y, wys))), 0.0)
    if p["radio_boki_sposob"] == "nakretka" and p["uszczelnienie"]:
        plan.uwagi.append(("informacja", "", T("otwory na bokach przechodzą na wylot; pod śrubę daj podkładkę gumową albo wybierz wkładkę")))
    if p["radio_uchwyt"] == "palak" and p["radio_boki_sposob"] != "nakretka":
        plan.uwagi.append(("ostrzezenie", "", T("do noszenia za pałąk wybierz nakrętki od środka; wkładka albo gwint w tworzywie mogą się wyrwać")))


def zbuduj(plan, wym):
    for budowa in (_raczki, _palak, _kablak, _gorny):
        budowa(plan, wym, plan.p)


# ------------------------------------------------------------------ otwory z gwintem na bokach

def _strony(wym):
    return (-1, -wym.scianka), (1, wym.w + wym.scianka)


def _z_boku(znak, x=0.0):
    """Układ o osi z skierowanej w lewo albo w prawo, z y do tyłu radiostacji."""
    return Uklad(((0, 0, znak), (0, 1, 0), (-znak, 0, 0)), (x, 0.0, 0.0))


def otwory_bokow(plan, wym):
    """[(y, z)] otworów; takie same z lewej i z prawej, żeby uchwyt pasował."""
    p = plan.p
    if p["radio_boki"] == "brak":
        return []
    r = _promien_wystepu(p)
    z = min(max(p["radio_boki_wys"] - wym.scianka if p["radio_boki_wys"] else wym.h / 2, r), wym.h - r)
    srodek = p["radio_boki_od_przodu"] - wym.czola if p["radio_boki_od_przodu"] else wym.dl / 2
    if p["radio_uchwyt"] == "palak":
        # Pałąk obraca się na jednej osi. Z akumulatorem z tyłu środek ciężkości leży głębiej, więc oś też. Bez niego bliżej przodu ma krótszą drogę wokół gałek, ale nadal łapie radiostację blisko środka ciężkości.
        od_konca = r + wysokosc_wystepu(plan, wym) + 3.5
        return [(srodek if p["radio_boki_od_przodu"] else max(0.42 * wym.dl, min(od_konca, wym.dl / 2)) if not wym.plecy else max(wym.dl - od_konca, wym.dl / 2), z)]
    if p["radio_boki_ile"] == 1:
        return [(srodek, z)]
    return [(srodek - p["radio_boki_rozstaw"] / 2, z), (srodek + p["radio_boki_rozstaw"] / 2, z)]


def _promien_wystepu(p):
    g = GWINTY[p["radio_boki"]]
    return TARCZE[p["radio_boki"]] if p["radio_uchwyt"] == "palak" else max(g.klucz / math.sqrt(3), g.wkladka_sr / 2) + 2.6


def _przed_nakretka(p):
    return PRZED_NAKRETKA_PALAKA if p["radio_uchwyt"] == "palak" else PRZED_NAKRETKA


def wysokosc_wystepu(plan, wym):
    """Tyle, ile potrzebuje gwint, a co najmniej do lica słupów śrub, żeby uchwyt przylegał płasko i mógł się obrócić."""
    p, g = plan.p, GWINTY[plan.p["radio_boki"]]
    material = {"nakretka": _przed_nakretka(p) + g.nakretka + 0.6, "wkladka": g.wkladka_dl + 2.0, "gwintownik": 1.6 * g.sr + 1.5}[p["radio_boki_sposob"]]
    return max(material - wym.scianka, zasieg_profilu(plan, 0, 1) - wym.w - wym.scianka + 0.5, 1.0)


def _otwor_z_gwintem(p, g, srodek, wew, zew, u, luz):
    if p["radio_boki_sposob"] == "nakretka":
        return [walec("korpus", OTWOR, *srodek, g.sr / 2 + 0.25 + luz, wew - 1.0, zew + 3.0, u, OTWOR_BOKU),
                pryzmat("korpus", OTWOR, szesciokat(*srodek, g.klucz + 0.3 + 2 * luz), wew - 1.0, zew - _przed_nakretka(p), u, GNIAZDO_NAKRETKI)]
    if p["radio_boki_sposob"] == "wkladka":
        return [walec("korpus", OTWOR, *srodek, g.wkladka_sr / 2 + luz, zew - g.wkladka_dl - 1.0, zew + 3.0, u, OTWOR_BOKU)]
    return [walec("korpus", OTWOR, *srodek, g.pod_gwint / 2 + luz, zew - 1.6 * g.sr, zew + 3.0, u, OTWOR_BOKU)]


def szesciokat(x, y, klucz):
    r = klucz / math.sqrt(3)
    return [(x + r * math.cos(math.pi / 3 * k), y + r * math.sin(math.pi / 3 * k)) for k in range(6)]


# ------------------------------------------------------------------ zęby tarczy

def _zeby(czesc, dzialanie, p, u, powiekszenie):
    """Promieniowe zęby o bokach pod 45°; `powiekszenie` robi z nich gniazda w tarczy pałąka."""
    r2 = TARCZE[p["radio_boki"]]
    r1 = max(GWINTY[p["radio_boki"]].sr / 2 + 2.5, 0.55 * r2)
    h, pod = math.pi * r1 / ZEBY * 0.95, 0.2
    zarys = [(-h - pod - powiekszenie, -pod), (h + pod + powiekszenie, -pod), (0.0, h + powiekszenie)]
    dl0, dl1 = (r1, r2 - 0.6) if dzialanie == DODAJ else (r1 - 0.5, r2 + 6.0)
    return [pryzmat(czesc, dzialanie, zarys, dl0, dl1, u.zloz(Uklad(((-math.sin(a), 0, math.cos(a)), (math.cos(a), 0, math.sin(a)), (0, 1, 0)))), ZAB)
            for a in (2 * math.pi * k / ZEBY for k in range(ZEBY))]


# ------------------------------------------------------------------ pałąk

@dataclass(frozen=True)
class Palak:
    """Wymiary pałąka; `kat` to pochylenie ramion pod poziom w stronę przodu (90 = w dół, −90 = w górę)."""

    y: float                    # oś obrotu
    z: float
    dl: float                   # od osi obrotu do osi rękojeści
    r: float                    # rękojeści
    tarcza: float
    gr: float                   # ramienia
    x0: float                   # wewnętrzne lica ramion
    x1: float
    kat: float
    uniesienie: float           # o ile stopni podnosi przód jako podstawka

    @property
    def plaski(self):
        return PLASKI * self.r

    @property
    def os_chwytu(self):
        """Rękojeść jest zsunięta z osi ramienia tak, żeby płaskie spody obu leżały na stole drukarki w jednej płaszczyźnie."""
        return self.plaski - self.tarcza

    def ramie(self, kat=None):
        """Układ ramienia: a wzdłuż niego, b w poprzek, z wzdłuż x radiostacji."""
        k = math.radians(self.kat if kat is None else kat)
        dy, dz = -math.cos(k), -math.sin(k)
        return Uklad(((0, 0, 1), (dy, -dz, 0), (dz, dy, 0)), (0.0, self.y, self.z))

    def zarys(self):
        """Obrys ramienia (a, b): przy tarczy pełna szerokość, przy rękojeści tyle, ile trzeba na nakrętkę pręta."""
        r, koniec, gora, c = self.tarcza, self.dl + self.r + 4.0, self.os_chwytu + self.r + 2.0, 4.0
        return [(-r + 2 * c, -r), (koniec - c, -r), (koniec, -r + c), (koniec, gora - c), (koniec - c, gora), (r * 0.6, r), (-r + 2 * c, r), (-r, r - 2 * c), (-r, -r + 2 * c)]


def palak(plan, wym):
    p, (y, z) = plan.p, otwory_bokow(plan, wym)[0]
    wys, r = wysokosc_wystepu(plan, wym), p["radio_palak_sr"] / 2
    punkty = _na_drodze(plan, y)
    dl = max(max(math.dist((y, z), q) for q in punkty) + r + LUZ_OBROTU, gora_profilu(plan) - z + NA_DLON + r)
    q = Palak(y, z, math.ceil(dl), r, TARCZE[p["radio_boki"]], p["radio_palak_gr"], -wym.scianka - wys - 0.2, wym.w + wym.scianka + wys + 0.2, 0.0, 0.0)
    kat, uniesienie = _podstawka(plan, wym, q)
    return Palak(q.y, q.z, q.dl, q.r, q.tarcza, q.gr, q.x0, q.x1, kat if p["radio_palak_pozycja"] == "podstawka" else -90.0, uniesienie)


def w_czesciach(p, q):
    """Czy pałąk składa się z ramion i rękojeści. Trzyma je pręt, więc bez niego zostaje w jednym kawałku."""
    if p["radio_palak_pret"] == "brak" or p["radio_palak_budowa"] == "calosc":
        return False
    return p["radio_palak_budowa"] == "czesci" or _szer_palaka(q) > _na_stole(p)


def _na_stole(p):
    return drukarka.pole(p).dluzszy - 2.0


def _szer_palaka(q):
    return q.x1 - q.x0 + 2 * q.gr


def _na_drodze(plan, y_osi):
    """Naroża wszystkiego, co rękojeść mija w drodze spod przodu nad radiostację: profilu, paneli, gałek i rączek."""
    wynik = []
    for k in plan.ksztalty:
        if k.dzialanie == DODAJ and (k.czesc in ("korpus", "pokrywa_przod", "podpora", "nozki") or k.czesc.startswith(("galka", "opona", "korbka", "oprawa", "kolnierz_galki", "ramka_glosnika", RACZKA))):
            b = k.bryla()
            wynik += [(min(yy, y_osi), zz) for yy in (b.dol[1], b.gora[1]) for zz in (b.dol[2], b.gora[2]) if b.dol[1] < y_osi]
    return wynik


def _podstawka(plan, wym, q):
    """(kąt ramion, uniesienie przodu): jedno z ustawień co 15°, które daje kąt najbliższy zadanemu."""
    stopa = wym.yz - 16.0 if wym.plecy else wym.dl - 16.0, -wym.scianka - (wysokosc_nozek(plan, wym) if plan.p["radio_podpora"] in ("skladana", "nozki") else max(-wym.scianka - dol(plan), 0.0))
    wynik = []
    for k in range(1, 6):
        kat = 360.0 / ZEBY * k
        u = q.ramie(kat)
        naroza = [u.punkt((a, b, 0.0)) for a, b in q.zarys()]
        wynik.append((kat, max(math.degrees(math.atan2(stopa[1] - n[2], stopa[0] - n[1])) for n in naroza)))
    dobre = [w for w in wynik if w[1] >= 4.0] or wynik[-1:]
    return min(dobre, key=lambda w: abs(w[1] - plan.p["radio_podpora_kat"]))


def _palak(plan, wym, p):
    if p["radio_uchwyt"] != "palak" or not otwory_bokow(plan, wym):
        return
    q, g = palak(plan, wym), GWINTY[p["radio_boki"]]
    u, luz = q.ramie(), p["kompensacja_otworow"] / 2
    pret, dzielony = GWINTY.get(p["radio_palak_pret"]), w_czesciach(p, q)
    ramiona, chwyt = ((f"{RAMIE_PALAKA}_1", f"{RAMIE_PALAKA}_2"), CHWYT_PALAKA) if dzielony else ((PALAK, PALAK), PALAK)
    ksztalty = []
    for czesc, a, b, wew in ((ramiona[0], q.x0 - q.gr, q.x0, q.x0), (ramiona[1], q.x1, q.x1 + q.gr, q.x1)):
        ksztalty += [pryzmat(czesc, DODAJ, q.zarys(), a, b, u, RAMIE), walec(czesc, OTWOR, 0.0, 0.0, g.sr / 2 + 0.3 + luz, a - 1.0, b + 1.0, u, OTWOR_PALAKA)]
        if pret:
            zew, w_glab = (a, 1) if wew == b else (b, -1)
            ksztalty += [walec(czesc, OTWOR, q.dl, q.os_chwytu, pret.klucz / math.sqrt(3) + 1.4, *sorted((zew - w_glab, zew + w_glab * (pret.nakretka + 0.5))), u, T("gniazdo nakrętki pręta"))]
        # Skos w kącie: bez niego całe szarpnięcie zbierałoby się w jednej ostrej krawędzi.
        w_srodek = 1 if wew == q.x0 else -1
        klin = [(q.dl - q.r - WZMOCNIENIE, wew - 0.5 * w_srodek), (q.dl - q.r + 2.0, wew - 0.5 * w_srodek), (q.dl - q.r + 2.0, wew + w_srodek * (GNIAZDO if dzielony else WZMOCNIENIE + 2.0))]
        ksztalty.append(pryzmat(czesc, DODAJ, klin, -(q.os_chwytu + 0.4 * q.r), q.tarcza, u.zloz(NA_CZOLE), RAMIE))
        if dzielony:
            ksztalty += _gniazdo_chwytu(q, u, czesc, wew, w_srodek)
    cofniecie = GNIAZDO + 0.1 if dzielony else -1.0
    ksztalty.append(moletka.walek(chwyt, q.r, q.x0 + cofniecie, q.x1 - cofniecie, u.zloz(Uklad(((0, -1, 0), (1, 0, 0), (0, 0, 1)), (q.dl, q.os_chwytu, 0.0))), T("rękojeść"), plaski=q.plaski))
    if pret:
        ksztalty += [walec(czesc, OTWOR, q.dl, q.os_chwytu, pret.sr / 2 + 0.3 + luz, q.x0 - q.gr - 1.0, q.x1 + q.gr + 1.0, u, T("otwór na pręt")) for czesc in dict.fromkeys((*ramiona, chwyt))]
    wys = wysokosc_wystepu(plan, wym)
    for czesc, (znak, x) in zip(ramiona, _strony(wym)):
        ksztalty += _zeby(czesc, OTWOR, p, _z_boku(znak, x).zloz(Uklad(przesuniecie=(-znak * q.z, q.y, wys))), p["radio_luz_zebow"])
    plan.ksztalty += ksztalty + _pokretla(plan, wym, g, q.gr + 0.2)
    _ocen_palak(plan, wym, q, pret)


def _gniazdo_chwytu(q, u, czesc, wew, w_srodek):
    """Kanciasty koniec rękojeści wchodzi w kołnierz na ramieniu, więc w dłoni nic się nie przekręca, a siłę niesie kołnierz, nie sam pręt.

    Kołnierz jest otwarty od strony stołu drukarki: obie części leżą na nim płasko i nie potrzebują podpór.
    """
    def zarys(pol, gora, c, spod=0.0):
        a, b = q.dl, -q.tarcza - spod
        return [(a - pol, b), (a + pol, b), (a + pol, q.os_chwytu + gora - c), (a + pol - c, q.os_chwytu + gora), (a - pol + c, q.os_chwytu + gora), (a - pol, q.os_chwytu + gora - c)]
    s = min(POL_CZOPA, 0.62 * q.r)
    od_lica = lambda x0, x1: sorted((wew + w_srodek * x0, wew + w_srodek * x1))
    return [pryzmat(czesc, DODAJ, zarys(q.r, q.r, 0.6 * q.r), *od_lica(-0.5, GNIAZDO), u, RAMIE),
            pryzmat(czesc, OTWOR, zarys(s + LUZ_CZOPA, s + LUZ_CZOPA, 2.0, 1.0), *od_lica(0.0, GNIAZDO + 1.0), u, T("gniazdo rękojeści")),
            pryzmat(CHWYT_PALAKA, DODAJ, zarys(s, s, 2.0), *od_lica(0.5, GNIAZDO + 2.0), u, T("rękojeść"))]


def _ocen_palak(plan, wym, q, pret):
    p = plan.p
    rozpietosc = q.x1 - q.x0
    if q.uniesienie < 4.0:
        plan.uwagi.append(("ostrzezenie", "", T("pałąk jest za krótki, żeby unieść przód; obniż oś otworów na bokach albo nóżki")))
    elif p["radio_palak_pozycja"] == "podstawka":
        plan.uwagi.append(("informacja", "", T("pałąk unosi przód o {0:.0f}°, a w górze zostawia na dłoń {1:.0f} mm").format(q.uniesienie, q.dl - q.r - (gora_profilu(plan) - q.z))))
    if w_czesciach(p, q):
        plan.uwagi.append(("informacja", "", T("pałąk ma {0:.0f} mm szerokości; to dwa ramiona i rękojeść skręcone prętem").format(_szer_palaka(q))))
    elif not pret and (p["radio_palak_budowa"] == "czesci" or p["radio_palak_budowa"] == "sam" and _szer_palaka(q) > _na_stole(p)):
        plan.uwagi.append(("ostrzezenie", "", T("pałąk ma {0:.0f} mm szerokości; żeby podzielić go na trzy części, wybierz stalowy pręt w rękojeści").format(_szer_palaka(q))))
    sila = p["radio_masa"] * 9.81 * SZARPNIECIE
    naprezenie = sila * rozpietosc / 8 / (math.pi * (2 * q.r) ** 3 / 32)
    if naprezenie > NAPREZENIE:
        plan.uwagi.append(("ostrzezenie", "", T("rękojeść pałąka jest za cienka na {0:g} kg: przy szarpnięciu zgina ją {1:.0f} MPa; powiększ średnicę albo dodaj stalowy pręt").format(p["radio_masa"], naprezenie)))
    if not pret and p["radio_masa"] > 3.0:
        plan.uwagi.append(("ostrzezenie", "", T("do noszenia ponad 3 kg wybierz stalowy pręt w rękojeści; utrzyma radiostację także wtedy, gdy tworzywo pęknie")))
    plan.uwagi.append(("informacja", "", T("zanim zaczniesz nosić radiostację za pałąk, obciąż go pustego na próbę {0:.0f} kg").format(math.ceil(p["radio_masa"] * SZARPNIECIE))))


# ------------------------------------------------------------------ pokrętła śrub i kabłąk

def _pokretla(plan, wym, g, nad_wystepem):
    """Gwiazdy na śruby z łbem sześciokątnym: uchwyt zdejmuje się bez narzędzi."""
    p, wys, wynik = plan.p, wysokosc_wystepu(plan, wym), []
    sr, h, miejsca = SR_POKRETLA[p["radio_boki"]], WYS_POKRETLA[p["radio_boki"]], otwory_bokow(plan, wym)
    if len(miejsca) > 1:
        sr = max(min(sr, p["radio_boki_rozstaw"] - 4.0), 2.2 * g.klucz)
    leb, nr = 0.7 * g.sr + 0.6, 0
    for znak, x in _strony(wym):
        for y, z in miejsca:
            nr += 1
            czesc, u = f"{POKRETLO}_{nr}", _z_boku(znak, x).zloz(Uklad(przesuniecie=(-znak * z, y, wys + nad_wystepem + 0.3)))
            ust = {**galka.gotowa("gwiazda")[2], "luz": 0.0}
            q, _ = galka.policz(ust, sr, h, 0.0, galka.Os(g.sr + 0.4, g.sr + 0.4, h - leb - galka.NAD_OSIA))
            gwiazda = galka.ksztalty(q, nr, u)[0]
            wynik += [replace(gwiazda, czesc=czesc, opis=T("pokrętło śruby")), walec(czesc, OTWOR, 0, 0, g.sr / 2 + 0.2, -1.0, h + 1.0, u, T("otwór śruby")), pryzmat(czesc, OTWOR, szesciokat(0, 0, g.klucz + 0.25), h - leb, h + 1.0, u, T("gniazdo łba"))]
    return wynik


def _kablak(plan, wym, p):
    """Uchwyt w kształcie U do przykręcenia na blacie, pod półką albo w samochodzie."""
    miejsca = otwory_bokow(plan, wym)
    if p["radio_uchwyt"] != "kablak" or not miejsca:
        return
    g, wys, t, opis = GWINTY[p["radio_boki"]], wysokosc_wystepu(plan, wym), GR_KABLAKA, T("kabłąk")
    x0, x1 = -wym.scianka - wys - 0.5, wym.w + wym.scianka + wys + 0.5
    y0, y1, z = min(y for y, _ in miejsca) - SZER_KABLAKA / 2, max(y for y, _ in miejsca) + SZER_KABLAKA / 2, miejsca[0][1]
    podstawa = min(dol(plan), -wym.scianka - (wysokosc_nozek(plan, wym) if p["radio_podpora"] in ("skladana", "nozki") else 0.0)) - 8.0
    ksztalty = [pudlo(KABLAK, DODAJ, x0 - t, y0, x1 + t, y1, podstawa - t, podstawa, SWIAT, opis)]
    for a, b, znak in ((x0 - t, x0, 1), (x1, x1 + t, -1)):
        kat = b if znak > 0 else a
        ksztalty += [pudlo(KABLAK, DODAJ, a, y0, b, y1, podstawa - t, z + SZER_KABLAKA / 2, SWIAT, opis),
                     pryzmat(KABLAK, DODAJ, [(kat - 0.5 * znak, podstawa - 0.5), (kat + 8.0 * znak, podstawa - 0.5), (kat - 0.5 * znak, podstawa + 8.0)], -y1, -y0, SWIAT.zloz(NA_CZOLE), opis)]
        ksztalty += [walec(KABLAK, OTWOR, y, zo, g.sr / 2 + 0.3, a - 1.0, b + 1.0, WZDLUZ_X, T("otwór kabłąka")) for y, zo in miejsca]
    for a in (x0 + 16.0, x1 - 16.0, (x0 + x1) / 2):
        ksztalty.append(pudlo(KABLAK, OTWOR, a - 5.0, (y0 + y1) / 2 - 2.75, a + 5.0, (y0 + y1) / 2 + 2.75, podstawa - t - 1.0, podstawa + 1.0, SWIAT, T("otwór kabłąka"), r=2.7))
    plan.ksztalty += ksztalty + _pokretla(plan, wym, g, t + 0.5)


# ------------------------------------------------------------------ rączka na górze

W_POPRZEK = Uklad(((1, 0, 0), (0, 0, -1), (0, 1, 0)))      # rysunek (x, wysokość) ciągnięty wzdłuż radiostacji, ku przodowi


def _gorny(plan, wym, p):
    """Mostek na dwóch stopach, jak w aparaturze pomiarowej, z miękką owijką. Śruby M4 idą od środka, a nakrętki siedzą w stopach."""
    if p["radio_uchwyt"] != "gorny":
        return
    g, srodek, y, lico = GWINTY["m4"], wym.w / 2, wym.dl / 2, wym.h + wym.scianka
    rozpietosc = min(max(0.56 * wym.w, NAJMNIEJ_DLONI + 2 * STOPA + 30.0), 170.0)
    if rozpietosc + 2 * STOPA > wym.w or 2 * POL_REKOJESCI > wym.dl - 60.0:
        plan.uwagi.append(("ostrzezenie", "", T("rączka na górze nie mieści się na tak małej radiostacji; wybierz pałąk albo uchwyt boczny")))
        return
    na_drodze = [u for u in wym.panele["gora"].elementy.values()]
    if any(abs(b.dol[0] + b.gora[0] - 2 * srodek) / 2 + (b.gora[0] - b.dol[0]) / 2 > rozpietosc / 2 - STOPA - 4.0 and b.dol[1] < y + POL_REKOJESCI and b.gora[1] > y - POL_REKOJESCI for u in na_drodze for b in plan.umieszczone[u.id].bryly):
        plan.uwagi.append(("blad", "", T("element na górze stoi na miejscu stopy rączki; przesuń go bliżej środka albo wybierz inny uchwyt")))
    a, h, t = rozpietosc / 2, NA_DLON + GR_REKOJESCI + 6.0, GR_SLUPKA / 2
    prawa = [(a - STOPA, 0.0), (a + STOPA, 0.0), (a + STOPA, GR_STOPY), (a + t + 5.0, GR_STOPY), (a + t, GR_STOPY + 5.0), (a + t, h - 12.0), (a + t - 12.0, h)]
    pod_spodem = [(a - t - 9.0, h - GR_REKOJESCI), (a - t, h - GR_REKOJESCI - 9.0), (a - t, GR_STOPY + 5.0), (a - t - 5.0, GR_STOPY), (a - STOPA, GR_STOPY)]
    lustro = lambda punkty: [(-x, z) for x, z in reversed(punkty)]
    zarys = lustro(pod_spodem) + pod_spodem + prawa + lustro(prawa)
    y0, y1 = y - POL_REKOJESCI, y + POL_REKOJESCI
    plan.ksztalty += [pryzmat(REKOJESC, DODAJ, [(srodek + x, lico + z) for x, z in zarys], -y1, -y0, W_POPRZEK, T("rączka na górze"))]
    pole = STOPA + 3.0
    for x in (srodek - a, srodek + a):
        # Żebra i tłoczenia ustępują stopom, a przecięte kończą się skosem, żeby nie wisiały w druku.
        plan.ksztalty.append(pudlo("korpus", OTWOR, x - pole, y - POL_REKOJESCI - 3.0, x + pole, y + POL_REKOJESCI + 3.0, lico, lico + 15.0, SWIAT, T("pole rączki"), rozszerzenie=15.0))
        for q in (x - SRUBA_STOPY, x + SRUBA_STOPY):
            nakretka = lico + PRZED_NAKRETKA
            plan.ksztalty += [walec("korpus", OTWOR, q, y, g.sr / 2 + 0.25, wym.h - 1.0, lico + 1.0, SWIAT, T("otwór rączki")),
                              walec(REKOJESC, OTWOR, q, y, g.sr / 2 + 0.25, lico - 1.0, lico + GR_STOPY + 1.0, SWIAT, T("otwór rączki")),
                              pryzmat(REKOJESC, OTWOR, szesciokat(q, y, g.klucz + 0.3), nakretka, lico + GR_STOPY + 6.0, SWIAT, GNIAZDO_NAKRETKI)]
    dl, luz = a - t - 12.0, 0.25
    plan.ksztalty += _owijka(srodek, y, lico + h - GR_REKOJESCI, dl, luz)


def _owijka(x, y, spod, dl, luz):
    """Zaokrąglona tuleja z TPU rozcięta od spodu: nasuwa się na płaską rękojeść i wypełnia dłoń."""
    b, s = POL_REKOJESCI + luz, SCIANKA_OWIJKI
    wzdluz = lambda dzialanie, y0, z0, y1, z1, zapas, r: pudlo(OWIJKA, dzialanie, y0, z0, y1, z1, x - dl - zapas, x + dl + zapas, WZDLUZ_X, T("owijka rączki"), r=r)
    return [wzdluz(DODAJ, y - b - s, spod - luz - s, y + b + s, spod + GR_REKOJESCI + luz + s, 0.0, 7.0), wzdluz(OTWOR, y - b, spod - luz, y + b, spod + GR_REKOJESCI + luz, 1.0, 0.5),
            wzdluz(OTWOR, y - 5.0, spod - luz - s - 1.0, y + 5.0, spod, 1.0, 0.0)]


# ------------------------------------------------------------------ rączki przedniego panelu

def szer_raczki(p):
    return GR_OSLONY if p["radio_raczki"] == "oslony" else (1.0 + PLASKI) * p["radio_raczki_sr"] / 2


def _raczki(plan, wym, p):
    """Rączki jak w sprzęcie do szafy rack, tylko grubsze: śruby M5 od środka panelu, a nakrętki schowane w słupkach."""
    if p["radio_raczki"] == "brak":
        return
    czolo, przod, r = wym.czola, SWIAT.zloz(NA_CZOLE), p["radio_raczki_sr"] / 2
    szer, slup, wysieg, pas = szer_raczki(p), 15.0, p["radio_raczki_wysieg"], wym.panele["przod"].plan.pas
    z0, z1 = -pas, wym.h + pas
    oslony = p["radio_raczki"] == "oslony"
    if z1 - z0 - 2 * (slup + pas) < NAJMNIEJ_DLONI:
        plan.uwagi.append(("ostrzezenie", "", T("między słupkami rączek zostaje {0:.0f} mm, a dłoń potrzebuje {1:.0f} mm; podwyższ radiostację").format(max(z1 - z0 - 2 * (slup + pas), 0.0), NAJMNIEJ_DLONI)))
    if wysieg - 2 * r < 24.0 and not oslony:
        plan.uwagi.append(("ostrzezenie", "", T("za rączką zostaje {0:.0f} mm na palce; zwiększ jej wysięg do {1:.0f} mm").format(wysieg - 2 * r, 2 * r + 25.0)))
    gora, od_osi, g, otwory = czolo + wysieg, slup + pas, SRUBA_RACZKI, []
    for nr, znak in ((1, 1), (2, -1)):
        czesc, zew = f"{RACZKA}_{nr}", 0.5 if znak > 0 else wym.w - 0.5      # płaski bok leży na stole drukarki
        a, b = sorted((zew, zew + znak * szer))
        otwory += [(nr, czesc, znak, (a + b) / 2, zo) for zo in (8.0, wym.h - 8.0)]
        if oslony:
            plan.ksztalty += _oslona(czesc, a, b, z0, z1, czolo, gora)
            continue
        os_x, os_c = zew + znak * PLASKI * r, gora - r
        for kraj, zwrot in ((z0, 1), (z1, -1)):
            ku = kraj + zwrot * od_osi
            zarys = [(kraj, czolo), (ku + zwrot * 6.0, czolo), (ku, czolo + 6.0), (ku, gora), (kraj + zwrot * 7.0, gora), (kraj, gora - 7.0)]
            plan.ksztalty.append(pryzmat(czesc, DODAJ, zarys, a, b, Z_BOKU_PANELU, T("rączka")))
        smukla = {"podzialka": 5.0} if p["radio_raczki"] == "moletowane" else {"podzialka": 2.4, "glebokosc": 0.0}
        u = przod.zloz(Uklad(((znak, 0, 0), (0, 0, 1), (0, -znak, 0)), (os_x, 0.0, os_c)))
        plan.ksztalty.append(moletka.walek(czesc, r, z0 + od_osi - 1.0, z1 - od_osi + 1.0, u, T("rączka"), plaski=PLASKI * r, **smukla))
    for nr, czesc, znak, x, z in otwory:
        nakretka = czolo + NAD_NAKRETKA
        wolny = x + znak * (szer / 2 + 1.0)
        plan.ksztalty += [walec(czesc, OTWOR, x, z, g.sr / 2 + 0.3, czolo - 1.0, nakretka + g.nakretka + 5.0, przod, T("otwór rączki")),
                          pudlo(czesc, OTWOR, min(x - znak * (g.klucz / math.sqrt(3) + 0.3), wolny), z - g.klucz / 2 - 0.2, max(x - znak * (g.klucz / math.sqrt(3) + 0.3), wolny), z + g.klucz / 2 + 0.2, nakretka, nakretka + g.nakretka + 0.4, przod, GNIAZDO_NAKRETKI),
                          walec("pokrywa_przod", OTWOR, x, z, g.sr / 2 + 0.3, -1.0, czolo + 1.0, przod, T("otwór rączki"))]
        if p["uszczelnienie"]:
            plan.ksztalty += [walec("pokrywa_przod", OTWOR, x, z, LEB_PODKLADKA / 2 + 0.2, czolo - 0.8, czolo + 1.0, przod, T("wnęka uszczelki")),
                              walec(PODKLADKI, DODAJ, x, z, LEB_PODKLADKA / 2, czolo - 0.8, czolo + 0.2, przod, T("uszczelka elementu")), walec(PODKLADKI, OTWOR, x, z, g.sr / 2 - 0.1, czolo - 2.0, czolo + 1.0, przod, T("otwór uszczelki"))]


def _oslona(czesc, a, b, z0, z1, czolo, gora):
    """Płyta przed panelem, która przyjmuje uderzenie zamiast gałek. Okno mieści palce, więc służy też za uchwyt."""
    c = 0.45 * (gora - czolo)
    zarys = [(z0, czolo), (z1, czolo), (z1, gora - c), (z1 - c, gora), (z0 + c, gora), (z0, gora - c)]
    ksztalty = [pryzmat(czesc, DODAJ, zarys, a, b, Z_BOKU_PANELU, T("osłona panelu"))]
    dol_, gora_ = czolo + RAMA_OSLONY * 0.8, gora - RAMA_OSLONY
    if gora_ - dol_ > 10.0 and z1 - z0 > 2 * OD_KONCA_OKNA + 20.0:
        r = (gora_ - dol_) / 2 * 0.98
        ksztalty.append(pudlo(czesc, OTWOR, z0 + OD_KONCA_OKNA, dol_, z1 - OD_KONCA_OKNA, gora_, a - 1.0, b + 1.0, Z_BOKU_PANELU, T("okno na palce"), r=r))
    return ksztalty


# ------------------------------------------------------------------ do kupienia

def do_kupienia(plan):
    """[(liczba, opis)] śrub, nakrętek i prętów, których nie ma w bibliotece wkrętów."""
    p, wym, wynik = plan.p, plan.szafka, []
    if p["radio_raczki"] != "brak":
        dl = _handlowa(wym.czola + NAD_NAKRETKA + SRUBA_RACZKI.nakretka + 1.0)
        wynik += [(4, T("śruba {0} × {1} mm z podkładką").format("M5", dl)), (4, T("nakrętka {0}").format("M5"))]
    if p["radio_uchwyt"] == "gorny":
        dl = _handlowa(wym.scianka + PRZED_NAKRETKA + GWINTY["m4"].nakretka + 1.0)
        wynik += [(4, T("śruba {0} × {1} mm z podkładką").format("M4", dl)), (4, T("nakrętka {0}").format("M4"))]
    miejsca = otwory_bokow(plan, wym)
    if not miejsca:
        return wynik
    g, m, ile = GWINTY[p["radio_boki"]], p["radio_boki"].upper(), 2 * len(miejsca)
    if p["radio_boki_sposob"] == "nakretka":
        wynik.append((ile, T("nakrętka {0}").format(m)))
    if p["radio_boki_sposob"] == "wkladka":
        wynik.append((ile, T("mosiężna wkładka {0}").format(m)))
    if p["radio_uchwyt"] not in NA_BOKACH:
        return wynik
    gr = p["radio_palak_gr"] if p["radio_uchwyt"] == "palak" else GR_KABLAKA
    w_gwincie = {"nakretka": _przed_nakretka(p) + g.nakretka, "wkladka": g.wkladka_dl, "gwintownik": 1.6 * g.sr}[p["radio_boki_sposob"]]
    wynik.append((ile, T("śruba {0} × {1} mm z łbem sześciokątnym").format(m, _handlowa(WYS_POKRETLA[p["radio_boki"]] - 0.7 * g.sr - 0.6 + gr + w_gwincie, w_dol=p["radio_boki_sposob"] != "nakretka"))))
    pret = GWINTY.get(p["radio_palak_pret"]) if p["radio_uchwyt"] == "palak" else None
    if pret:
        q, m = palak(plan, wym), p["radio_palak_pret"].upper()
        wynik += [(1, T("pręt gwintowany {0}, długość {1:.0f} mm").format(m, q.x1 - q.x0 + 2 * q.gr - 2.0)), (2, T("nakrętka {0} z podkładką").format(m))]
    return wynik


def _handlowa(dl, w_dol=False):
    """Długość z typowego szeregu: śruba do nakrętki może trochę wystawać, w ślepym otworze nie może dojść do dna."""
    if w_dol:
        return max(n for n in DLUGOSCI_SRUB if n <= max(dl, DLUGOSCI_SRUB[0]))
    return next((n for n in DLUGOSCI_SRUB if n >= dl - 0.5), DLUGOSCI_SRUB[-1])


def dol_w_druku(plan, klucz):
    """Kierunek, który na stole drukarki patrzy w dół; None, gdy część leży tak, jak w radiostacji."""
    wym = plan.szafka
    if klucz.startswith(PALAKI):
        return palak(plan, wym).ramie().wektor((0, -1, 0))
    if klucz in (KABLAK, REKOJESC):
        return 0, 1, 0       # na boku: warstwy biegną wzdłuż ramion, a nie w poprzek
    if klucz == OWIJKA:
        return 1, 0, 0
    if klucz.startswith(RACZKA):
        return (-1, 0, 0) if klucz.endswith("1") else (1, 0, 0)
    if klucz.startswith(POKRETLO):
        os = next(k.uklad.wektor((0, 0, 1)) for k in plan.ksztalty if k.czesc == klucz)
        return tuple(-v for v in os)
    return (0, 1, 0) if klucz == PODKLADKI else None

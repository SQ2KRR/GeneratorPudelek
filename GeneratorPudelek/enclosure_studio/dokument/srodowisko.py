"""Miejsca zapisu i ustawienia użytkownika.

Ścieżki pochodzą zawsze z FreeCAD, bo w wersji Flatpak i AppImage
katalog danych jest gdzie indziej.
"""

import json
import os
import re

import FreeCAD as App

from .. import WERSJA, sciezka
from ..rdzen import drukarka
from ..rdzen.biblioteka import Biblioteka

USTAWIENIA = "User parameter:BaseApp/Preferences/Mod/EnclosureStudio"
ILE_OSTATNICH = 8
_biblioteka = None


def katalog_danych():
    return os.path.join(App.getUserAppDataDir(), "EnclosureStudio")


def biblioteka(odswiez=False):
    global _biblioteka
    if _biblioteka is None or odswiez:
        _biblioteka = Biblioteka(os.path.join(katalog_danych(), "biblioteka"))
    return _biblioteka


def sciezka_zdjecia(plik):
    """Zdjęcie podzespołu: najpierw z biblioteki użytkownika, żeby własna płytka też miała miniaturę i nakładkę."""
    plik = os.path.basename(plik)
    wlasne = os.path.join(katalog_danych(), "biblioteka", "zdjecia", plik)
    return wlasne if os.path.isfile(wlasne) else sciezka("zasoby", "zdjecia", plik)


def instrukcja():
    """Ścieżka instrukcji PDF albo „”; bez pliku pozycja menu się nie pojawia, zamiast otwierać nic."""
    plik = sciezka("dokumentacja", "INSTRUKCJA.pdf")
    return plik if os.path.isfile(plik) else ""


def ustawienia():
    return App.ParamGet(USTAWIENIA)


# ------------------------------------------------------------------ zapamiętane wybory

def _z_ustawien(nazwa):
    """Słownik zapisany jako tekst JSON; uszkodzony wpis traktujemy jak brak."""
    try:
        dane = json.loads(ustawienia().GetString(nazwa, ""))
    except ValueError:
        return {}
    return dane if isinstance(dane, dict) else {}


def ostatnia_faktura():
    """Ustawienia ostatnio użytej faktury, wzór wyjściowy dla następnej powierzchni."""
    return _z_ustawien("OstatniaFaktura")


def zapamietaj_fakture(faktura):
    ustawienia().SetString("OstatniaFaktura", json.dumps(faktura))


def domyslne_parametry():
    """Parametry obudowy, od których użytkownik chce zaczynać nowe projekty."""
    return _z_ustawien("DomyslneParametry")


def zapisz_domyslne_parametry(parametry):
    """Napis i narzucone gabaryty należą do konkretnej obudowy, więc do wartości domyślnych nie wchodzą."""
    pomin = ("napis", "min_", "max_")
    ustawienia().SetString("DomyslneParametry", json.dumps({k: v for k, v in parametry.items() if not k.startswith(pomin)}))


def zapamietaj_drukarke(parametry):
    """Drukarka należy do użytkownika, a nie do projektu, więc raz wybrana czeka w każdym następnym."""
    ustawienia().SetString("DomyslneParametry", json.dumps({**domyslne_parametry(), **{k: parametry[k] for k in drukarka.PARAMETRY}}))


def stan_okna():
    return _z_ustawien("StanOkna")


def zapisz_stan_okna(stan):
    ustawienia().SetString("StanOkna", json.dumps(stan))


def tryb_panelu():
    """„prosty” dla nowego użytkownika; wybór zostaje na następne uruchomienia."""
    return "zaawansowany" if ustawienia().GetString("TrybPanelu", "prosty") == "zaawansowany" else "prosty"


def zapisz_tryb_panelu(tryb):
    ustawienia().SetString("TrybPanelu", tryb)


def stan_biblioteki():
    """Zwinięte grupy, ulubione, ostatnio używane i własne grupy podzespołów."""
    zapis = _z_ustawien("Biblioteka")
    return {"zwiniete": list(zapis.get("zwiniete", [])), "ulubione": list(zapis.get("ulubione", [])), "ostatnie": list(zapis.get("ostatnie", [])),
            "grupy": dict(zapis.get("grupy", {})), "widok": "lista" if zapis.get("widok") == "lista" else "kafle"}


def zapisz_stan_biblioteki(stan):
    ustawienia().SetString("Biblioteka", json.dumps(stan))


# ------------------------------------------------------------------ wersja na dysku

def nowsza_wersja_na_dysku():
    """Numer zainstalowanej wersji, gdy jest inna niż uruchomiona, albo „”.

    FreeCAD trzyma w pamięci kod sprzed instalacji, dopóki się go nie uruchomi ponownie. Wtedy
    nowe projekty się nie otwierają, a poprawek nie widać, mimo że pliki są już na miejscu.
    """
    try:
        with open(sciezka("enclosure_studio", "__init__.py"), encoding="utf-8") as f:
            numer = re.search(r'^WERSJA = "([^"]+)"', f.read(), re.M)
    except OSError:
        return ""
    return numer.group(1) if numer and numer.group(1) != WERSJA else ""


# ------------------------------------------------------------------ odzyskiwanie

def _plik_odzyskiwania():
    return os.path.join(katalog_danych(), "niezapisany_projekt.json")


def zachowaj_niezapisany(tekst):
    """Kopia projektu, którego nie ma jeszcze w żadnym dokumencie: edytor startuje bez dokumentu, więc FreeCAD nie zapyta o zapis."""
    os.makedirs(katalog_danych(), exist_ok=True)
    with open(_plik_odzyskiwania(), "w", encoding="utf-8") as f:
        f.write(tekst)


def niezapisany():
    try:
        with open(_plik_odzyskiwania(), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def zapomnij_niezapisany():
    if os.path.isfile(_plik_odzyskiwania()):
        os.remove(_plik_odzyskiwania())


def ostatnie_projekty():
    """Pliki ostatnio otwarte lub zapisane, od najnowszego. Usuniętych nie pokazujemy."""
    return [p for p in _z_ustawien("OstatnieProjekty").get("pliki", []) if os.path.isfile(p)]


def zapamietaj_projekt(plik):
    plik = os.path.abspath(plik)
    pliki = [plik] + [p for p in _z_ustawien("OstatnieProjekty").get("pliki", []) if p != plik]
    ustawienia().SetString("OstatnieProjekty", json.dumps({"pliki": pliki[:ILE_OSTATNICH]}))


def katalog_projektow():
    """Tu otwiera się okno wyboru projektu; bez żadnego projektu tam, gdzie ostatnio trafił eksport, bo on też zapisuje JSON."""
    pliki = _z_ustawien("OstatnieProjekty").get("pliki", [])
    return _istniejacy(os.path.dirname(pliki[0])) if pliki else katalog_eksportu()


def katalog_eksportu():
    return _istniejacy(ustawienia().GetString("KatalogEksportu", ""))


def zapamietaj_katalog_eksportu(katalog):
    ustawienia().SetString("KatalogEksportu", katalog)


def _istniejacy(katalog):
    """Katalog albo najbliższy, który po nim został: rozpakowane archiwa z „Pobranych” szybko znikają."""
    while katalog and not os.path.isdir(katalog):
        wyzej = os.path.dirname(katalog)
        katalog = wyzej if wyzej != katalog else ""
    return katalog or os.path.expanduser("~")


# ------------------------------------------------------------------ profile drukarki

ILE_POPRAWEK = 30
POLA_PROFILU = ("kompensacja_otworow", "luz_plytki", "luz_zakladki", "material", "dysza",
                "luz_anteny", "luz_gwintu", "luz_dekielka", "luz_szyn", "luz_prowadnicy", "luz_swiatlowodu",
                "uszczelka_scisk", "uszczelka_szer", "uszczelka_wys", "uszczelka_material", "uszczelka_gestosc")


def _plik_profili():
    return os.path.join(katalog_danych(), "profile_druku.json")


def profile_druku():
    try:
        with open(_plik_profili(), encoding="utf-8") as f:
            dane = json.load(f)
        return dane if isinstance(dane, dict) else {}
    except (OSError, ValueError):
        return {}


def zapisz_profil_druku(nazwa, projekt, poprawka=None):
    """Zapamiętuje luzy i otwory dobrane na próbnikach dla konkretnej drukarki i materiału; `poprawka` dopisuje się do historii profilu."""
    dane = profile_druku()
    historia = dane.get(nazwa, {}).get("poprawki", []) + ([poprawka] if poprawka else [])
    otwory = {i: w["otwor"] for i, w in projekt["wkrety"].items()}
    dane[nazwa] = {"parametry": {k: projekt["parametry"][k] for k in POLA_PROFILU}, "otwory": otwory, "poprawki": historia[-ILE_POPRAWEK:]}
    os.makedirs(katalog_danych(), exist_ok=True)
    with open(_plik_profili(), "w", encoding="utf-8") as f:
        json.dump(dane, f, ensure_ascii=False, indent=1)


def zastosuj_profil_druku(nazwa, projekt):
    profil = profile_druku()[nazwa]
    projekt["parametry"].update({k: v for k, v in profil["parametry"].items() if k in projekt["parametry"]})
    for ident, otwor in profil["otwory"].items():
        if ident in projekt["wkrety"]:
            projekt["wkrety"][ident]["otwor"] = otwor

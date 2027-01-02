"""Eksport części do druku i do innych programów."""

import os
import re
from types import SimpleNamespace

import FreeCAD as App
import Part

from .. import NAZWA, WERSJA
from ..bryly import dzielenie, radio, rura, szafka, uszczelki, zespol as zs
from ..bryly.prymitywy import granice, polozenie
from ..rdzen import drukarka, montaz, radiator, styk, walidacja
from ..rdzen import projekt as pr
from enclosure_studio.jezyk import T, znak

FORMATY = {"step": "STEP", "stl": "STL", "3mf": "3MF", "dxf": T("DXF szybek i płaskich uszczelek"), "fcstd": T("FCStd z samymi bryłami")}
WZORNIK_GR = 2.0
DOKLADNOSCI_SIATKI = ((0.05, 0.26), (0.04, 0.26), (0.045, 0.22), (0.035, 0.23), (0.03, 0.2), (0.025, 0.17), (0.02, 0.15), (0.015, 0.12))     # odchyłka [mm] i kąt [rad]; od najlżejszego pliku
GRANICA_NAWISU = 0.72        # składowa pionowa normalnej: ściana wychylona ponad 46° od pionu
W = App.Vector
LICEM_W_DOL = App.Rotation(W(1, 0, 0), 180)


class EksportZablokowany(RuntimeError):
    """Projekt ma błędy albo niepotwierdzone wymiary, więc nie wolno oznaczyć go jako końcowy."""


def bezpieczna_nazwa(tekst):
    zamiana = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
    return re.sub(r"[^A-Za-z0-9]+", "_", tekst.translate(zamiana)).strip("_") or "obudowa"


def nazwa_pliku(tekst):
    """Bezpieczna nazwa z numerem wersji na końcu: po niej widać, którym wydaniem dodatku powstał plik."""
    return f"{bezpieczna_nazwa(tekst)}-{WERSJA}"


def orientacja_pokrywy(plan, z_faktura):
    """Rzeczywiste ułożenie pokrywy: automat stawia pokrywę z fakturą na krawędzi.

    Leżąca pokrywa odwzorowałaby relief głębokości 0,3–0,6 mm tylko dwiema lub
    trzema warstwami. Na krawędzi kształt rysuje głowica w osiach X i Y.
    """
    wybor = plan.p["orientacja_pokrywy"]
    if wybor == "auto" and styk.z_wpustem(plan.p):
        return "licem_w_gore"     # spód jest płaski, a lico z ramką ekranu nie położyłoby się na stole
    if wybor == "auto" and radiator.na_pokrywie(plan.p):
        return "na_krawedzi"      # żebra stoją wtedy pionowo i nie trzeba pod nimi podpór
    return ("na_krawedzi" if z_faktura else "licem_w_dol") if wybor == "auto" else wybor


def obrot_druku(klucz, bryla, plan=None, z_faktura=False):
    """Obrót części do położenia na stole drukarki."""
    if plan and plan.szafka and plan.szafka.radio:
        return _obrot_radia(klucz, bryla, plan, z_faktura)
    w_dol = rura.obrot_do_druku(plan, klucz) if plan and plan.rura else szafka.obrot_do_druku(plan, klucz) if plan and plan.szafka else None
    return App.Rotation(w_dol, W(0, 0, -1)) if w_dol else _obrot_zwykly(klucz, bryla, plan, z_faktura)


def _obrot_zwykly(klucz, bryla, plan, z_faktura):
    if klucz.startswith(("zatyczka", "klapka", "podkladka", "uszczelka_zlacza")):
        # Największa płaska ściana (kołnierz) ląduje na stole.
        f = max((x for x in bryla.Faces if isinstance(x.Surface, Part.Plane)), key=lambda x: x.Area)
        return App.Rotation(f.normalAt(0, 0), W(0, 0, -1))
    if klucz.startswith(("galka", "swiatlowod", "swiecacy_znak", "ramka_glosnika")) and plan:
        # Licem na stole, komorą na nakrętkę do góry; część mogła stać w ściance bocznej.
        os = next(k.uklad.wektor((0, 0, 1)) for k in plan.ksztalty if k.czesc == klucz)
        licem = App.Rotation(W(*os), W(0, 0, -1))
        if klucz.startswith("galka"):
            # Kołnierz, wypukłe czoło albo skala wolą stać na spodzie.
            return min((licem, App.Rotation(W(*os), W(0, 0, 1))), key=lambda obrot: round(_wisi(bryla, obrot)))
        return licem
    if klucz.startswith(("opona", "korbka", "wskaznik", "kolnierz_galki", "swiecace_luki")) and plan:
        return App.Rotation(W(*next(k.uklad.wektor((0, 0, 1)) for k in plan.ksztalty if k.czesc == klucz)), W(0, 0, 1))
    if klucz.startswith(("koszyk", "obejma")) and plan:
        # Element mógł zostać obrócony, a koszyk ma stać na dnie; obejma leży na boku, bo wtedy warstwy biegną wzdłuż łuku.
        prosto = polozenie(plan.umieszczone[klucz.rpartition("_")[2]].uklad).Rotation.inverted()
        return App.Rotation(W(0, 1, 0), -90).multiply(prosto) if klucz.startswith("obejma") else prosto
    if klucz in ("komora_aku", "klamra_aku") and plan:
        return App.Rotation(W(*plan.komora.uklad.wektor((0, -1, 0))), W(0, 0, -1))      # zamkniętym końcem na stole, więc kanał szyny nie ma nawisów
    if klucz == "kaseta_aku":
        return App.Rotation(W(1, 0, 0), 180)      # płaskim kołnierzem na stole
    if klucz.startswith("oprawa"):
        return App.Rotation(W(1, 0, 0), 180)      # licem na stole: docisk szybki i skosy rosną wtedy bez podpór
    if klucz != "pokrywa":
        return App.Rotation()
    wybor = orientacja_pokrywy(plan, z_faktura) if plan else "licem_w_dol"
    if wybor == "licem_w_gore":
        return App.Rotation()
    if wybor == "licem_w_dol":
        return App.Rotation(W(1, 0, 0), 180)
    # Dłuższy bok okna staje pionowo, więc nad oknem drukarka robi krótszy most.
    okno = next((z.gniazdo for z in plan.zlacza() if z.rodzaj == "okno" and z.otwarte), None)
    dx, dy, _ = plan.gabaryty
    if radiator.na_pokrywie(plan.p):
        return App.Rotation(W(0, 1, 0), -90) if radiator.wzdluz_x(plan) else App.Rotation(W(1, 0, 0), 90)
    szerokie = okno["szer"] >= okno["wys"] if okno else dy > dx
    return App.Rotation(W(0, 1, 0), -90) if szerokie else App.Rotation(W(1, 0, 0), 90)


def _obrocona(bryla, obrot):
    s = bryla.copy()
    s.Placement = App.Placement(W(), obrot).multiply(s.Placement)
    return s


def _wisi(bryla, obrot):
    s = _obrocona(bryla, obrot)
    s.translate(W(0, 0, -granice(s).ZMin))
    return nawis(s)


def _obrot_radia(klucz, bryla, plan, z_faktura):
    """Panel i to, co na nim siedzi, układa się na stole tak samo jak pokrywa zwykłego pudełka."""
    znaleziony = radio.panel_czesci(plan, klucz)
    if znaleziony:
        panel, w_pudelku = znaleziony
        prosto = polozenie(panel.uklad).Rotation.inverted()
        if w_pudelku == "pokrywa" and plan.p["orientacja_pokrywy"] == "auto" and not radiator.na_pokrywie(panel.plan.p):
            # Siedzenie szybki musi się wydrukować do góry, bo leży na nim uszczelka.
            licem_w_gore = panel.plan.oprawy or _wisi(bryla, prosto) < _wisi(bryla, LICEM_W_DOL.multiply(prosto))
            return prosto if licem_w_gore else LICEM_W_DOL.multiply(prosto)
        return obrot_druku(w_pudelku, _obrocona(bryla, prosto), panel.plan, z_faktura).multiply(prosto)
    w_dol = radio.obrot_do_druku(plan, klucz)
    return App.Rotation(w_dol, W(0, 0, -1)) if w_dol else _obrot_zwykly(klucz, bryla, plan, z_faktura)


def do_druku(klucz, bryla, plan=None, z_faktura=False):
    """Kopia części ułożona na stole i wyśrodkowana."""
    s = bryla.copy()
    s.Placement = App.Placement(W(), obrot_druku(klucz, bryla, plan, z_faktura)).multiply(s.Placement)
    b = granice(s)
    s.translate(W(-b.Center.x, -b.Center.y, -b.ZMin))
    return s


def siatka_do_druku(klucz, siatka, bryla, plan):
    """Siatka z fakturą w tym samym ułożeniu; spód wyznacza relief, nie gładka bryła."""
    m = siatka.do_mesh()
    m.transform(App.Placement(W(), obrot_druku(klucz, bryla, plan, True)).toMatrix())
    b = m.BoundBox
    m.translate(-b.Center.x, -b.Center.y, -b.ZMin)
    return m


def nawis(bryla):
    """Pole ścian [mm²], które wiszą nad stołem bardziej poziomo niż 45°; część ma już leżeć na z = 0."""
    punkty, trojkaty = bryla.tessellate(0.05)
    suma = 0.0
    for a, b, c in ((punkty[i] for i in t) for t in trojkaty):
        n = (b - a).cross(c - a)
        # Trójkąt patrzący w dół i leżący na stole jest pierwszą warstwą, a nie nawisem.
        if n.Length > 1e-9 and n.z / n.Length < -GRANICA_NAWISU and max(a.z, b.z, c.z) > 0.02:
            suma += n.Length / 2
    return suma


# ------------------------------------------------------------------ zapis plików

def eksportuj_tpu(projekt, katalog, formaty=("3mf",)):
    """Każda część elastyczna w osobnym pliku, ułożona płasko. Zwraca (pliki, [(nazwa, pole nawisu)])."""
    gotowy = zs.tylko_tpu(projekt)
    if not gotowy.czesci:
        raise ValueError(T("w tym projekcie nie ma części z TPU; włącz uszczelkę w zakładce Uszczelka"))
    os.makedirs(katalog, exist_ok=True)
    pliki, kontrola = [], []
    for klucz, bryla in gotowy.czesci.items():
        nazwa = zs.nazwa_czesci(klucz, projekt)
        pliki += _zapisz_czesc(klucz, bryla, os.path.join(katalog, f"{bezpieczna_nazwa(projekt['nazwa'])}_{bezpieczna_nazwa(nazwa)}"), formaty, gotowy)
        kontrola.append((nazwa, nawis(do_druku(klucz, bryla, gotowy.plan))))
    return pliki, kontrola


def eksportuj(projekt, gotowy, katalog, formaty=("step", "stl", "3mf"), koncowy=False, klucze=None):
    """Zapisuje pliki i zwraca ich listę; `klucze` ograniczają części, np. do tych, które trzeba wydrukować ponownie. Eksport końcowy odmawia przy błędach i niepotwierdzonych wymiarach."""
    if koncowy and not gotowy.raport.mozna_zakonczyc:
        powody = [u.tresc for u in gotowy.raport.bledy + gotowy.raport.niepotwierdzone]
        raise EksportZablokowany("\n".join(powody))
    os.makedirs(katalog, exist_ok=True)
    rdzen = bezpieczna_nazwa(projekt["nazwa"]) + ("" if koncowy else "_PROBNY")
    pliki = []
    gotowy.na_stole.clear()
    for klucz, bryla in gotowy.czesci.items():
        if klucze is not None and klucz not in klucze:
            continue
        nazwa = os.path.join(katalog, f"{rdzen}_{bezpieczna_nazwa(zs.nazwa_czesci(klucz, projekt))}")
        pliki += _zapisz_czesc(klucz, bryla, nazwa, formaty, gotowy)
    if "step" in formaty:
        pliki.append(_zapisz_step(Part.makeCompound(list(gotowy.czesci.values())), os.path.join(katalog, f"{rdzen}_zlozenie-{WERSJA}.step")))
    if "fcstd" in formaty:
        pliki.append(_zapisz_fcstd(projekt, gotowy, os.path.join(katalog, f"{rdzen}_bryly-{WERSJA}.FCStd")))
    pliki.append(zapisz_projekt(projekt, os.path.join(katalog, f"{rdzen}_projekt-{WERSJA}.json")))
    pliki.append(_zapisz_tekst(os.path.join(katalog, f"{rdzen}_raport-{WERSJA}.txt"), raport_tekstowy(projekt, gotowy, koncowy)))
    return pliki


def _zapisz_czesc(klucz, bryla, nazwa, formaty, gotowy):
    """Część większa niż stół wychodzi w kilku plikach, każdy ułożony osobno."""
    bryly, faktura = dzielenie.kawalki(gotowy.plan, klucz, bryla), gotowy.faktury.get(klucz)
    if len(bryly) == 1:
        return _zapisz_kawalek(klucz, bryla, faktura, nazwa, formaty, gotowy)
    siatki = dzielenie.kawalki_siatki(gotowy.plan, klucz, faktura) if faktura else [None] * len(bryly)
    return [plik for i, (s, f) in enumerate(zip(bryly, siatki), 1) for plik in _zapisz_kawalek(klucz, s, f, f"{nazwa}_{i}_z_{len(bryly)}", formaty, gotowy)]


def _zapisz_kawalek(klucz, bryla, faktura, nazwa, formaty, gotowy):
    pliki, ulozona = [], dzielenie.obok_siebie(do_druku(klucz, bryla, gotowy.plan, faktura is not None), drukarka.pole(gotowy.plan.p).dluzszy)
    if klucz.startswith("szybka") and ulozona.BoundBox.ZLength < WZORNIK_GR:
        # Cienkiej folii się nie drukuje, tylko wycina: do pliku trafia sztywny wzornik o tym samym obrysie.
        ulozona, nazwa = max((f for f in ulozona.Faces), key=lambda f: f.Area).extrude(W(0, 0, WZORNIK_GR)), nazwa + "_wzornik"
    gotowy.na_stole.append((os.path.basename(nazwa), granice(ulozona)))
    nazwa = f"{nazwa}-{WERSJA}"
    if "step" in formaty:
        pliki.append(_zapisz_step(bryla, nazwa + ".step"))
    if "stl" in formaty or "3mf" in formaty:
        siatka = siatka_do_druku(klucz, faktura, bryla, gotowy.plan) if faktura else _siatka(ulozona)
        pliki += [_zapisz_siatke(siatka, f"{nazwa}.{f}") for f in ("stl", "3mf") if f in formaty]
    if "dxf" in formaty and klucz.startswith(("uszczelka", "szybka", "wkladka")):
        pliki.append(zapisz_dxf(ulozona, nazwa + ".dxf"))
    return pliki


def zapisz_pierscienie(pierscien, sztuk, sciezka):
    """Uszczelki złączy z generatora; format wynika z rozszerzenia, bez niego powstaje 3MF."""
    rdzen, rozszerzenie = os.path.splitext(sciezka)
    if rozszerzenie.lower() not in (".3mf", ".stl", ".step"):
        rdzen, rozszerzenie = sciezka, ".3mf"
    bryla = uszczelki.pierscienie(pierscien, sztuk)
    return _zapisz_step(bryla, rdzen + ".step") if rozszerzenie.lower() == ".step" else _zapisz_siatke(_siatka(bryla), rdzen + rozszerzenie.lower())


def zapisz_galke(ksztalty, czesci, sciezka, siatki=None):
    """Gałka z generatora: każda część w osobnym pliku, ułożona do druku. Zwraca listę plików. Opona ze wzorem ma siatkę zamiast bryły."""
    rdzen, rozszerzenie = os.path.splitext(sciezka)
    rozszerzenie = rozszerzenie.lower() if rozszerzenie.lower() in (".3mf", ".stl", ".step") else ".3mf"
    plan, pliki = SimpleNamespace(ksztalty=ksztalty, rura=None, szafka=None), []
    for klucz, s in czesci.items():
        dopisek = "" if klucz.startswith("galka") else "-" + bezpieczna_nazwa(zs.PREFIKSY[zs.rodzaj_czesci(klucz)])
        if klucz in (siatki or {}) and rozszerzenie != ".step":
            pliki.append(_zapisz_siatke(siatka_do_druku(klucz, siatki[klucz], s, plan), rdzen + dopisek + rozszerzenie))
            continue
        gotowa = do_druku(klucz, s, plan)
        pliki.append(_zapisz_step(gotowa, rdzen + dopisek + ".step") if rozszerzenie == ".step" else _zapisz_siatke(_siatka(gotowa), rdzen + dopisek + rozszerzenie))
    return pliki


def _zapisz_step(bryla, sciezka):
    bryla.exportStep(sciezka)
    return _sprawdzony(sciezka)


def _siatka(bryla):
    """Pierwsza czysta siatka. Przy zwojach pojedyncza dokładność zawodzi losowo: szczelina znika już po drobnej zmianie podziału."""
    for liniowa, katowa in DOKLADNOSCI_SIATKI:
        siatka = _posiatkuj(bryla, liniowa, katowa)
        if _czysta(siatka):
            return siatka
    siatka = _posiatkuj(bryla, *DOKLADNOSCI_SIATKI[0])
    siatka.removeDuplicatedPoints()
    siatka.removeNonManifolds()
    return siatka


def _posiatkuj(bryla, liniowa, katowa):
    import MeshPart
    # Kopia nie pamięta poprzedniego podziału, który jądro geometrii inaczej by wykorzystało zamiast liczyć nowy.
    return MeshPart.meshFromShape(Shape=bryla.copy(), LinearDeflection=liniowa, AngularDeflection=katowa, Relative=False)


def _czysta(siatka):
    return siatka.isSolid() and not siatka.hasNonManifolds() and not siatka.hasSelfIntersections()


def nieszczelne(pliki):
    """Nazwy zapisanych plików STL i 3MF, których siatka nie zamyka się w bryłę; slicer mógłby je naprawić po swojemu."""
    import Mesh
    return [os.path.basename(p) for p in pliki if p.endswith((".stl", ".3mf")) and not Mesh.Mesh(p).isSolid()]


def _zapisz_siatke(siatka, sciezka):
    siatka.write(sciezka)
    return _sprawdzony(sciezka)


def zapisz_dxf(bryla, sciezka):
    """Rzut płaskiej uszczelki albo szybki: krawędzie leżące na z = 0, w skali 1:1."""
    import Import
    plaskie = [e for e in bryla.Edges if e.BoundBox.ZMax < 1e-4]
    if not plaskie:
        raise ValueError(T("ta część nie ma płaskiego spodu, więc nie da się jej wyciąć z arkusza"))
    Import.writeDXFShape(Part.makeCompound(plaskie), sciezka, 14, False)
    return _sprawdzony(sciezka)


def _zapisz_fcstd(projekt, gotowy, sciezka):
    aktywny = App.ActiveDocument
    doc = App.newDocument(T("Eksport"), hidden=True, temp=True)
    try:
        for klucz, bryla in gotowy.czesci.items():
            o = doc.addObject("Part::Feature", "Czesc_" + klucz)
            o.Shape, o.Label = bryla, zs.nazwa_czesci(klucz, projekt)
        for klucz, siatka in gotowy.faktury.items():
            o = doc.addObject("Mesh::Feature", "Faktura_" + klucz)
            o.Mesh, o.Label = siatka.do_mesh(), zs.nazwa_czesci(klucz, projekt) + T(" z fakturą")
        doc.recompute()
        doc.saveCopy(sciezka)
    finally:
        App.closeDocument(doc.Name)
        if aktywny:
            App.setActiveDocument(aktywny.Name)
    return _sprawdzony(sciezka)


def _zapisz_tekst(sciezka, tekst):
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(tekst + "\n")
    return sciezka


def _sprawdzony(sciezka):
    if not os.path.isfile(sciezka) or os.path.getsize(sciezka) == 0:
        raise RuntimeError(T("program nie zapisał pliku {0}").format(os.path.basename(sciezka)))
    return sciezka


# ------------------------------------------------------------------ raport

def raport_tekstowy(projekt, gotowy, koncowy=False):
    plan, r = gotowy.plan, gotowy.raport
    dx, dy, dz = plan.gabaryty
    gabaryty = [] if projekt.get("bez_obudowy") else [T("Gabaryty: {0:.1f} × {1:.1f} × {2:.1f} mm, objętość zewnętrzna {3:.0f} cm³").format(dx, dy, dz, plan.objetosc)]
    wiersze = [f"{NAZWA} {WERSJA} — {projekt['nazwa']}", T("Eksport końcowy") if koncowy else T("EKSPORT PRÓBNY — nie jest wersją końcową"), "", *gabaryty]
    wiersze += _wiersze_czesci(projekt, gotowy) + _wiersze_stolu(gotowy) + _wiersze_faktur(gotowy) + _wiersze_wkretow(plan) + _wiersze_uszczelki(plan) + _wiersze_montazu(plan)
    znaki = {walidacja.BLAD: T("BŁĄD"), walidacja.OSTRZEZENIE: "UWAGA", walidacja.INFORMACJA: "INFO"}
    wiersze += ["", T("Kontrola:")] + [f"  [{znaki[u.poziom]}] {u.tresc}" for u in r.uwagi]
    if projekt.get("uwagi"):
        wiersze += ["", T("Uwagi do projektu:")] + [f"  {u}" for u in projekt["uwagi"]]
    wiersze += ["", T("Szczelność nie była badana; projekt nie ma nadanego stopnia ochrony IP.")]
    # W nagłówku jest numer wersji, w którym kropki mają zostać kropkami.
    return "\n".join(wiersze[:1] + [re.sub(r"(?<=\d)\.(?=\d)", znak(), w) for w in wiersze[1:]])


def _wiersze_czesci(projekt, gotowy):
    wynik = ["", T("Części:")]
    for klucz, s in gotowy.czesci.items():
        b = granice(s)
        wynik.append(T("  {0}: {1:.1f} × {2:.1f} × {3:.1f} mm, {4:.1f} cm³, materiał {5}").format(zs.nazwa_czesci(klucz, projekt), b.XLength, b.YLength, b.ZLength, s.Volume / 1000, zs.material(klucz)))
    return wynik


def _wiersze_stolu(gotowy):
    """Wymiary zmierzone na gotowych plikach, a nie przewidziane z projektu."""
    if not gotowy.na_stole:
        return []
    pole = drukarka.pole(gotowy.plan.p)
    wynik = ["", T("Na stole drukarki ({0}):").format(drukarka.nazwa(gotowy.plan.p))]
    for nazwa, b in gotowy.na_stole:
        dobrze = pole.miesci(b.XLength, b.YLength, b.ZLength)
        wynik.append(f"  [{'OK' if dobrze else T('NIE MIEŚCI SIĘ')}] {nazwa}: {b.XLength:.1f} × {b.YLength:.1f} × {b.ZLength:.1f} mm")
    return wynik


def _wiersze_faktur(gotowy):
    if not gotowy.faktury:
        return []
    from ..rdzen import faktury, powierzchnie
    przypisane = powierzchnie.przypisane(gotowy.plan.projekt)
    wynik = ["", T("Faktury (w plikach STL i 3MF; STEP zawiera gładką bryłę):")]
    for siatka in gotowy.faktury.values():
        for o in siatka.opisy:
            f = przypisane[o["powierzchnia"]]
            wynik.append(T("  {0}: {1}, podziałka {2:g} mm, {3} {4:g} mm, {5} tys. trójkątów").format(powierzchnie.dostepne(gotowy.plan.projekt)[o['powierzchnia']].nazwa, faktury.WZORY[f['wzor']].nazwa.lower(), f['podzialka'], T('wypukłość') if f['kierunek'] == 'wypukla' else T('głębokość'), f['glebokosc'], o['trojkaty'] // 1000))
    if "pokrywa" in gotowy.faktury and orientacja_pokrywy(gotowy.plan, True) == "na_krawedzi":
        wynik.append(T("  Pokrywa stoi na krawędzi: włącz obramowanie (brim) i podpory pod listwą zakładki oraz tulejkami diod."))
    return wynik


def _wiersze_wkretow(plan):
    zestaw = montaz.lista_wkretow(plan)
    wynik = ["", T("Wkręty:")] + [f"  {ile} × {n} ({rodzaj})" for n, (ile, rodzaj) in zestaw.items()] if zestaw else []
    inne = montaz.lista_innych(plan)
    return wynik + (["", T("Do kupienia albo ucięcia:")] + [f"  {ile} × {opis}" for ile, opis in inne] if inne else [])


def _wiersze_montazu(plan):
    kroki = [f"  {i}. {k.tytul}" + (f" — {k.opis}" if k.opis else "") for i, k in enumerate(montaz.kroki(plan), 1)]
    return ["", T("Kolejność montażu (demontaż w odwrotnej kolejności):")] + kroki


def _wiersze_uszczelki(plan):
    o = plan.ocena_uszczelki
    if not o:
        return []
    return ["", T("Uszczelka obwodowa:"), T("  rowek {0:.2f} × {1:.2f} mm, wypełnienie {2:.0f}%").format(o.rowek.szerokosc, o.rowek.glebokosc, o.rowek.wypelnienie),
            T("  obwód {0:.0f} mm, szacowany docisk {1:.0f} N ({2:.0f} N na wkręt), ugięcie pokrywy ok. {3:.2f} mm").format(o.obwod, o.sila, o.sila_na_srube, o.ugiecie)]


def zapisz_projekt(projekt, sciezka):
    """Numer wersji jest w pliku po to, żeby starszy dodatek umiał powiedzieć, którą trzeba zainstalować."""
    return _zapisz_tekst(sciezka, pr.do_json({**projekt, "wersja_dodatku": WERSJA}))


def wczytaj_projekt(sciezka):
    with open(sciezka, encoding="utf-8") as f:
        return pr.z_json(f.read())



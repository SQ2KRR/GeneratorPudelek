"""Dokumentacja obudowy we wspólnym układzie dodatków SQ2KRR.

Części bierze z dokumentu FreeCAD (te same bryły, które idą do eksportu), a kolejność montażu, wkręty i uwagi
z tych samych modułów co raport eksportu, więc dokument nie może powiedzieć czegoś innego niż pliki do druku.
"""

from .. import NAZWA, WERSJA
from ..bryly import zespol as zs
from ..dokument import zapis
from ..rdzen import montaz, walidacja
from ..rdzen import projekt as pr
from .widok_3d import Widok3D
from enclosure_studio import dokumentacja_wspolna as wspolna
from enclosure_studio.jezyk import T

MATERIALY = {"TPU": T("TPU"), "przezroczysty": T("filament przezroczysty"), "sztywny": T("filament sztywny")}
# W kontroli zostają tylko uwagi, które coś zmieniają dla budującego; informacje ogólne ma zakładka Kontrola.
POZIOMY = (walidacja.BLAD, walidacja.OSTRZEZENIE)


def _czesci(dane, plan):
    """Części rozsuwają się tak samo jak w widoku „Rozłożona”: panele w swoje strony, a nie wszystko w jednym długim rzędzie."""
    widok = Widok3D()
    ruch = widok.przesuniecia(plan, widok.obiekty(dane.Document))
    drukowane = []
    for obiekt in zapis.czesci(dane):
        czesc, = wspolna.czesci_z_obiektow([obiekt], tylko_widoczne=False, material=MATERIALY[zs.material(obiekt.Klucz)], przesuniecie=ruch.get(obiekt.Klucz))
        drukowane.append(czesc)
    # Płytki i moduły są w dokumencie uproszczonymi modelami: pokazują, co i gdzie siedzi w środku, ale ich nie drukujemy.
    # Przewody (klucz „p…”) pomijamy: w wykazie byłyby sześcioma pozycjami bez wymiaru, a ich podłączenie opisują kroki montażu.
    moduly = [o for o in zapis.podglady(dane) if not o.Klucz.startswith("p")]
    grupy = {}
    for o in moduly:
        grupy.setdefault(ruch.get(o.Klucz), []).append(o)      # takie same moduły łączą się w jedną pozycję tylko wtedy, gdy jadą razem
    return drukowane + [c for przesuniecie, razem in grupy.items() for c in wspolna.czesci_z_obiektow(razem, tylko_widoczne=False, pochodzenie="istniejaca", przesuniecie=przesuniecie)]


def _ustawienia(projekt, plan):
    galki = [(zs.nazwa_czesci(f"galka_{g['id']}", projekt), f"Ø{wspolna._liczba(g['sr'])} × {wspolna._liczba(g['wys'])} mm") for g in projekt.get("galki", ())]
    return galki if projekt.get("bez_obudowy") else _obudowa(projekt, plan) + galki


def _obudowa(projekt, plan):
    dx, dy, dz = plan.gabaryty
    p = projekt["parametry"]
    wynik = [(T("Gabaryty zewnętrzne"), "{0} × {1} × {2} mm".format(*(wspolna._liczba(x) for x in (dx, dy, dz)))),
             (T("Objętość zewnętrzna"), f"{wspolna._liczba(plan.objetosc, 0)} cm³")]
    if projekt.get("profil") in pr.PROFILE and p["ksztalt"] == "prostokatna":
        wynik.append((T("Profil"), pr.PROFILE[projekt["profil"]][0]))
    for klucz, nazwa in (("sciana", T("Ścianka")), ("dno", T("Dno")), ("pokrywa", T("Pokrywa"))):
        if isinstance(p.get(klucz), (int, float)):
            wynik.append((nazwa, f"{wspolna._liczba(p[klucz])} mm"))
    wynik.append((T("Uszczelka pokrywy z TPU"), wspolna.napis("tak" if p.get("uszczelnienie") else "nie")))
    return wynik


def _zakupy(plan):
    wkrety = [(nazwa, ile, rodzaj) for nazwa, (ile, rodzaj) in montaz.lista_wkretow(plan).items()]
    return wkrety + [(opis, ile, "") for ile, opis in montaz.lista_innych(plan)]


def dokument(sesja):
    dane = zapis.znajdz_projekt(sesja.doc)
    projekt, zespol = sesja.zastosowany, sesja.zespol
    plan = zespol.plan
    kroki = [k.tytul + (f": {k.opis}" if k.opis else "") for k in montaz.kroki(plan)]
    zakupy = _zakupy(plan)
    uwagi = [u.tresc for u in zespol.raport.uwagi if u.poziom in POZIOMY]
    uwagi += [*projekt.get("uwagi", []), T("Szczelność nie była badana; projekt nie ma nadanego stopnia ochrony IP.")]
    return wspolna.Dokument(
        tytul=projekt["nazwa"], podtytul=f"{NAZWA} {WERSJA}", czesci=_czesci(dane, plan), parametry=_ustawienia(projekt, plan), kroki=kroki,
        uzytkowanie=[T("Demontaż przebiega w odwrotnej kolejności niż montaż.")] if kroki else [],
        tabele=[(T("Wkręty i materiały do kupienia"), (T("Element"), T("Szt."), T("Rodzaj")), zakupy)] if zakupy else [], uwagi=uwagi)

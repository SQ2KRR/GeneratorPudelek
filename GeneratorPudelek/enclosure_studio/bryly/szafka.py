"""Bryły szafki: korpus z prowadnicami, szuflady, gałki i przykręcana tylna ścianka."""

import Part

from ..rdzen import konstrukcja, pietra, projekt as pr, szafka_korpus, szuflada as opis_szuflady
from ..rdzen.biblioteka import Biblioteka
from ..rdzen.ksztalty import DODAJ, NA_ZEWNATRZ, OTWOR, PODCIECIE, pudlo
from . import gwint, napisy
from .obudowa import czesc_dodatkowa, slup
from .prymitywy import W, bryla, grupy, oczysc, odetchnij, otwory, polacz, utrwal_polozenie
from enclosure_studio.jezyk import T, znak


def czesc(plan, nazwa):
    """Korpus albo tylna ścianka: skorupa z wyciętą komorą, prowadnice, a na końcu wszystkie otwory."""
    swoje = [k for k in plan.ksztalty if k.czesc == nazwa]
    s, narzedzia = polacz(grupy([k for k in swoje if k.dzialanie != OTWOR])), otwory(swoje)
    odetchnij()
    return oczysc(s.cut(narzedzia) if narzedzia else s, nazwa)


def szuflada(plan, q):
    """Skrzynka z zawartością budowana na swoim piętrze i dopiero gotowa przestawiana do szafki."""
    if plan.szafka.wspolna and not plan.szafka.radio:
        return _tacka(plan, q)
    p, swoje = q.plan.p, _z_korpusu(q)
    skrzynka = slup(q.plan, p["sciana"], -p["dno"], q.plan.wnetrze.h).cut([slup(q.plan, 0, 0, q.plan.wnetrze.h + 1)] + [bryla(k) for k in swoje if k.opis == opis_szuflady.OBNIZENIE])
    s = _wytnij(skrzynka.multiFuse(_w_srodku(q, swoje) + _na_zewnatrz(plan, q, swoje)), swoje)
    return na_miejsce(oczysc(s, T("szuflada {0}").format(q.nr)), q)


def _z_korpusu(q):
    return [k for k in q.plan.ksztalty if k.czesc == "korpus"]


def _wytnij(s, swoje):
    for k in (k for k in swoje if k.rodzaj == "gwint"):
        s = gwint.natnij(s, k)
    narzedzia = otwory([k for k in swoje if k.rodzaj != "gwint" and k.opis != opis_szuflady.OBNIZENIE])
    return s.cut(narzedzia) if narzedzia else s


# ------------------------------------------------------------------ szuflady za wspólną pokrywą

LUZ_POKRYWY = 0.3            # szuflada nie może rozpierać pokrywy


def _tacka(plan, q):
    """Szuflada bez czoła: wszystko, co trzyma się przodu, zostaje na wspólnej pokrywie."""
    p, swoje = q.plan.p, _z_korpusu(q)
    skrzynka = slup(q.plan, p["sciana"], -p["dno"], q.plan.wnetrze.h).cut([slup(q.plan, 0, 0, q.plan.wnetrze.h + 1)] + [bryla(k) for k in swoje if k.opis == opis_szuflady.OBNIZENIE])
    dodatki = _czesci_przodu(plan, q, swoje)[0]
    s = (skrzynka.multiFuse(dodatki) if dodatki else skrzynka).common(_za_pokrywa(q))
    return na_miejsce(oczysc(_wytnij(s, [k for k in swoje if k.rodzaj != "gwint" or not _z_przodu(q, k)]), T("szuflada {0}").format(q.nr)), q)


def pokrywa(plan):
    """Jedna płyta na całym przodzie z otworami wszystkich szuflad i z tym, co się na niej trzyma."""
    wlasne, narzedzia = [k for k in plan.ksztalty if k.czesc == szafka_korpus.CZESC_POKRYWY], []
    dodatki = [na_miejsce(d, q) for q in plan.szafka.pietra for d in _czesci_przodu(plan, q, _z_korpusu(q))[1]]
    s = polacz(grupy([k for k in wlasne if k.dzialanie != OTWOR]) + dodatki)
    for q in plan.szafka.pietra:
        swoje = [k for k in _z_korpusu(q) if k.dzialanie == OTWOR and k.opis != opis_szuflady.OBNIZENIE and _z_przodu(q, k)]
        narzedzia += [na_miejsce(n, q) for n in otwory([k for k in swoje if k.rodzaj != "gwint"])]
        for k in (k for k in swoje if k.rodzaj == "gwint"):
            s = na_miejsce(gwint.natnij(_z_miejsca(s, q), k), q)
    return oczysc(s.cut(narzedzia + otwory(wlasne)), T("pokrywa obudowy"))


def _z_przodu(q, k):
    """Czy kształt sięga w pokrywę."""
    return q.lokalnie(k.bryla())[0][1] < -0.05


def _za_pokrywa(q):
    return bryla(pudlo("korpus", DODAJ, -100.0, LUZ_POKRYWY, q.szer + 100.0, q.gl + 100.0, -100.0, 400.0, q.uklad))


def _czesci_przodu(plan, q, swoje):
    """(to, co zostaje na szufladzie; to, co trzyma się pokrywy). O podziale decyduje, czy bryła stoi na dnie albo przy boku."""
    na_szufladzie, na_pokrywie = [], []
    for calosc in _w_srodku(q, swoje) + _na_zewnatrz(plan, q, [k for k in swoje if k.opis != opis_szuflady.CZOLO]):
        for s in calosc.Solids:
            b = s.BoundBox
            rogi = [q.uklad.odwrotnie((x, y, z)) for x in (b.XMin, b.XMax) for y in (b.YMin, b.YMax) for z in (b.ZMin, b.ZMax)]
            od, do = [min(r[i] for r in rogi) for i in range(3)], [max(r[i] for r in rogi) for i in range(3)]
            wisi = od[1] < 0.05 and od[2] > q.dno + 0.05 and od[0] > q.scianka - 0.05 and do[0] < q.szer - q.scianka + 0.05
            (na_pokrywie if wisi or do[1] < LUZ_POKRYWY else na_szufladzie).append(s)
    return na_szufladzie, na_pokrywie


def _w_srodku(q, swoje):
    """Mocowania przycięte do obrysu skrzynki, żeby słupek przy samej ściance nie zahaczał o prowadnice."""
    wewnatrz = polacz(grupy([k for k in swoje if k.opis not in NA_ZEWNATRZ and k.dzialanie in (DODAJ, PODCIECIE)]))
    return [wewnatrz.common(slup(q.plan, q.plan.p["sciana"], -q.plan.p["dno"], q.plan.wnetrze.h + 1))] if wewnatrz else []


def _na_zewnatrz(plan, q, swoje):
    """Skrajne czoła przejmują zaokrąglone naroża szafki; to, co stoi na czole, nie wchodzi do środka szuflady."""
    czola = [bryla(k) for k in swoje if k.opis == opis_szuflady.CZOLO]
    if not plan.szafka.wpuszczane:
        czola = [c.common(bryla(szafka_korpus.obrys_czola(plan.szafka, q))) for c in czola]
    reszta = grupy([k for k in swoje if k.opis in NA_ZEWNATRZ and k.opis != opis_szuflady.CZOLO and k.dzialanie == DODAJ])
    wnetrze = slup(q.plan, 0, 0, q.plan.wnetrze.h + 1)
    return czola + [r.cut(wnetrze) for r in reszta]


def czesc_szuflady(q, nazwa):
    """Gałka, półka albo listwa dociskowa należąca do jednego piętra."""
    return na_miejsce(czesc_dodatkowa(q.plan, nazwa), q)


def _z_miejsca(s, q):
    s = s.copy()
    s.translate(W(*(-v for v in q.przesuniecie)))
    return utrwal_polozenie(s)


def na_miejsce(s, q):
    s = s.copy()
    s.translate(W(*q.przesuniecie))
    return utrwal_polozenie(s)


def obrot_do_druku(plan, klucz):
    """Kierunek części, który na stole drukarki patrzy w dół: obudowa i jej tył leżą na plecach, a pokrywa i gałka licem."""
    if klucz in ("korpus", szafka_korpus.CZESC_TYLU):
        return W(*pietra.obrot(plan.projekt).wektor((0, 1, 0)))
    return W(*pietra.obrot(plan.projekt).wektor((0, -1, 0))) if klucz.startswith(("uchwyt_", szafka_korpus.CZESC_POKRYWY)) else None


# ------------------------------------------------------------------ próbnik prowadnic

GLEBOKOSC_RAMKI = 34.0       # od czoła za sprężysty język z garbem: tyle wystarczy, żeby poczuć luz i kliknięcie


def probnik(projekt, odchylki=(-0.15, 0.0, 0.15)):
    """[(nazwa, bryła)]: jedna mała szuflada i trzy krótkie ramki szafki o różnym luzie po bokach."""
    maly = pr.nowy(T("Próbnik"))
    maly["wkrety"] = projekt["wkrety"]
    maly["parametry"].update({k: projekt["parametry"][k] for k in pr.SZAFKOWE}, ksztalt="szufladowa", szafka_pietra=1, szafka_przod="y-", szafka_szer=0.0, szafka_gl=0.0,
                             szafka_przewody="brak", szafka_tyl="otwarty", szafka_wentylacja="brak", szafka_mocowanie="brak", szafka_nozki=False, pietro_wys=0.0, pietro_dno="pelne",
                             pietro_czolo="pelne", pietro_uchwyt="brak", pietro_etykieta="brak", pietro_blokada="zatrzask")
    e = pr.dodaj_element(maly, Biblioteka().podzespoly["plytka_wlasna"])
    # Płytka daje szufladzie najmniejszą wielkość, przy której da się ją złapać; w druku jej nie ma.
    e["mocowanie"]["rodzaj"] = "brak"
    e["wymiary"].update({k: {"wartosc": v, "zrodlo": "potwierdzone"} for k, v in (("pcb_dl", 36.0), ("pcb_szer", 24.0), ("wys_gora", 5.0))})
    luz, wynik = projekt["parametry"]["szafka_luz_bok"], []
    for odchylka in odchylki:
        maly["parametry"]["szafka_luz_bok"] = round(max(luz + odchylka, 0.1), 2)
        plan = konstrukcja.zbuduj(maly)
        if not wynik:
            wynik.append((T("Szuflada próbna"), szuflada(plan, plan.szafka.pietra[0])))
        wynik.append((T("Ramka, luz {0:.2f} mm").format(maly["parametry"]["szafka_luz_bok"]).replace(".", znak()), _ramka(plan, maly["parametry"]["szafka_luz_bok"])))
    return wynik


def _ramka(plan, luz):
    wym = plan.szafka
    (x0, x1), gora = wym.obrys_x, wym.ztop + wym.scianka
    s = czesc(plan, "korpus").common(Part.makeBox(x1 - x0 + 40, GLEBOKOSC_RAMKI + 20, gora + 40, W(x0 - 20, wym.yf - 20, -20)))
    podpis = napisy.bryla_napisu(f"{luz:.2f}".replace(".", znak()), 6.0, (x0 + x1) / 2, wym.yf + GLEBOKOSC_RAMKI / 2 - 8, gora - 0.6, gora + 1)
    gotowa = oczysc(s.cut(podpis), T("ramka"))
    gotowa.rotate(W(), W(1, 0, 0), -90)      # w druku ramka stoi na tylnej krawędzi, tak jak cała szafka
    return gotowa

"""Korpus, pokrywa i pozostałe części obudowy z gotowego planu."""

import Part

from ..rdzen.ksztalty import DODAJ, NA_ZEWNATRZ, OTWOR, PODCIECIE, Ksztalt
from ..rdzen.mocowania import LUZ_NAD_LBEM
from ..rdzen import styk
from ..rdzen.krawedzie import promien_zewnetrzny
from ..rdzen.przestrzen import SWIAT
from ..rdzen.wnetrze import LISTWA_GR, LUZ_LISTWY
from . import gwint, napisy
from .prymitywy import BLAD_JADRA, W, bryla, grupy, oczysc, odetchnij, otwory, polacz, slup_prostokata
from enclosure_studio.jezyk import T

WYS_KOLNIERZA = 4.0


def slup(plan, odsuniecie, z0, z1):
    """Zaokrąglony prostokąt odsunięty od wnętrza o stałą odległość."""
    w, d = plan.wnetrze, odsuniecie
    r = max(plan.r_wew + d, 0.0)
    if d > 0:
        # Naroże zewnętrzne trzyma promień z parametrów, także gdy wewnętrzny musiał zmaleć.
        r = max(r, promien_zewnetrzny(plan.p) + d - plan.p["sciana"])
    return slup_prostokata(w.x0 - d, w.y0 - d, w.x1 + d, w.y1 + d, r, z0, z1)


def _pierscien(plan, zewn, wewn, z0, z1):
    return slup(plan, zewn, z0, z1).cut(slup(plan, wewn, z0 - 1, z1 + 1))


def wykoncz(s, rodzaj, wielkosc, z, uwagi, nazwa):
    """Faza albo zaokrąglenie krawędzi leżących na wysokości z.

    Gdy pełny wymiar nie mieści się przy danym promieniu naroży, próbujemy
    mniejszych: lepsza mniejsza krawędź z informacją niż ostra bez niej.
    """
    if rodzaj == "brak" or wielkosc < 0.05:
        return s
    krawedzie_ = [e for e in s.Edges if abs(e.BoundBox.ZMin - z) < 1e-4 and abs(e.BoundBox.ZMax - z) < 1e-4]
    for czesc in (1.0, 0.75, 0.5, 0.25):
        try:
            wynik = (s.makeFillet if rodzaj == "zaokraglenie" else s.makeChamfer)(wielkosc * czesc, krawedzie_)
        except BLAD_JADRA:
            continue
        if wynik.isValid() and wynik.Volume > 0:
            if czesc < 1.0:
                uwagi.append(("ostrzezenie", "", T("{0}: przy tym promieniu naroży krawędź zmniejszono z {1:.2f} do {2:.2f} mm").format(nazwa, wielkosc, wielkosc * czesc)))
            return wynik
    uwagi.append(("ostrzezenie", "", T("{0}: krawędzi {1:.2f} mm nie da się wykonać przy tym promieniu, została ostra").format(nazwa, wielkosc)))
    return s


# ------------------------------------------------------------------ korpus

def korpus(plan, uwagi):
    p, w = plan.p, plan.wnetrze
    brzeg = w.h - plan.szczelina
    zewn = _z_cokolem(plan, slup(plan, p["sciana"], -p["dno"], brzeg))
    zewn = wykoncz(zewn, p["krawedz_dna"], plan.krawedz_dna, -p["dno"], uwagi, "korpus")
    if p["uszczelnienie"]:
        zewn = _z_kolnierzem(plan, zewn, brzeg)
    if p["rodzaj_pokrywy"] != "wsuwana":
        zewn = wykoncz(zewn, "faza", p["krawedz_styku"], brzeg, uwagi, T("styk korpusu"))
    if p["rodzaj_pokrywy"] == "wsuwana":
        zewn = zewn.fuse(slup(plan, p["sciana"], brzeg - 1, brzeg + p["pokrywa"]))
    skorupa = zewn.cut(_komora(plan, brzeg + p["pokrywa"] + 1))
    skorupa = _styk_korpusu(plan, skorupa, brzeg)
    swoje = [k for k in plan.ksztalty if k.czesc == "korpus"]
    wewnatrz = polacz(_wewnatrz_korpusu(plan, [k for k in swoje if k.opis not in NA_ZEWNATRZ and k.dzialanie in (DODAJ, PODCIECIE)], brzeg))
    zewnatrz = grupy([k for k in swoje if k.opis in NA_ZEWNATRZ and k.dzialanie == DODAJ])
    dodatki = _poza_wnetrzem(plan, zewnatrz, brzeg)
    if wewnatrz:
        # Słupek w zaokrąglonym narożu wystawałby na zewnątrz, więc przycinamy go do obrysu.
        dodatki.append(wewnatrz.common(slup(plan, p["sciana"], -p["dno"], brzeg)))
    if dodatki:
        skorupa = skorupa.multiFuse(dodatki)
    if styk.z_wpustem(p) and styk.wys_grzbietu(p):
        skorupa = skorupa.fuse(_grzbiet(plan, brzeg))
    if p["uszczelnienie"] and p["uszczelka_przekroj"] != "plaski":
        skorupa = skorupa.cut(_rowek(plan, brzeg))
    for k in (k for k in swoje if k.rodzaj == "gwint"):
        skorupa = gwint.natnij(skorupa, k)
    wyciecia = otwory([k for k in swoje if k.rodzaj != "gwint"])
    return oczysc(skorupa.cut(wyciecia) if wyciecia else skorupa, "korpus")


def _komora(plan, gora):
    """Wnętrze do wycięcia; ścięty spód zostawia przy dnie pachwinę 45°, która biegnie też przez naroża."""
    if not plan.p["pachwiny_dna"]:
        return slup(plan, 0, 0, gora)
    w, c = plan.wnetrze, plan.p["pachwina_wym"]
    skos = Ksztalt("korpus", OTWOR, "pudlo", (w.x0 + c, w.y0 + c, w.x1 - c, w.y1 - c, max(plan.r_wew - c, 0.0)), 0.0, c, SWIAT, rozszerzenie=c)
    return slup(plan, 0, c, gora).fuse(bryla(skos))


def _wewnatrz_korpusu(plan, ksztalty, brzeg):
    """Mocowanie przy ściance nie może zająć miejsca na zakładkę; słupki pokrywy mają na nią własne wycięcia."""
    slupki = grupy([k for k in ksztalty if not k.wlasciciel])
    mocowania = grupy([k for k in ksztalty if k.wlasciciel])
    if not mocowania or plan.p["uszczelnienie"] or plan.p["rodzaj_pokrywy"] == "wsuwana":
        return slupki + mocowania
    zakladka = _pierscien(plan, plan.p["sciana"], 0, brzeg - plan.p["zakladka"], brzeg + 1)
    return slupki + [m.cut(zakladka) for m in mocowania]


def _poza_wnetrzem(plan, ksztalty, brzeg):
    if not ksztalty:
        return []
    zajete = [slup(plan, 0, 0, brzeg + 20)]
    if not plan.p["uszczelnienie"]:
        zajete.append(slup(plan, plan.p["sciana"] / 2, brzeg - plan.p["zakladka"], brzeg + 1))
    return [k.cut(zajete + ([_nad_brzegiem(k, brzeg)] if k.BoundBox.ZMax > brzeg + 1e-6 else [])) for k in ksztalty]


def _nad_brzegiem(s, brzeg):
    """Skos kołnierza dławika sięga wyżej niż jego czoło; ponad brzegiem jest już miejsce uszczelki i pokrywy."""
    b = s.BoundBox
    return Part.makeBox(b.XLength + 2, b.YLength + 2, b.ZMax - brzeg + 1, W(b.XMin - 1, b.YMin - 1, brzeg))


def _z_cokolem(plan, zewn):
    """Pogrubienie u dołu ze skosem, z którego spływa woda; chroni krawędź, na której obudowa najczęściej ląduje."""
    p, w, g = plan.p, plan.wnetrze, plan.wysieg_scianki
    if not p["cokol"] or g < 0.05:
        return zewn
    d, r, gora = p["sciana"], max(plan.r_wew + p["sciana"], p["promien"]), -p["dno"] + p["cokol_wys"]
    skos = Ksztalt("korpus", DODAJ, "pudlo", (w.x0 - d, w.y0 - d, w.x1 + d, w.y1 + d, r), gora + g, gora, SWIAT, rozszerzenie=g)
    return zewn.multiFuse([slup(plan, d + g, -p["dno"], gora), bryla(skos)]).removeSplitter()


def _grzbiet(plan, brzeg):
    """Cienki grzbiet na wewnętrznej krawędzi brzegu: ustawia płaską pokrywę i osłania uszczelkę od środka."""
    szczyt = plan.wnetrze.h + styk.WPUST_WYS
    return _pierscien(plan, styk.WPUST_GR, 0.0, brzeg - 1.0, szczyt)


def _z_kolnierzem(plan, zewn, brzeg):
    """Brzeg poszerzony pod rowek uszczelki, podparty skosem 45°, który drukuje się bez podpór."""
    p, w = plan.p, plan.wnetrze
    dodatek = plan.pas - p["sciana"]
    if dodatek < 0.05:
        return zewn
    d, r = p["sciana"], max(plan.r_wew + p["sciana"], promien_zewnetrzny(p))
    dol = brzeg - WYS_KOLNIERZA
    skos = Ksztalt("korpus", DODAJ, "pudlo", (w.x0 - d, w.y0 - d, w.x1 + d, w.y1 + d, r), dol - dodatek, dol, SWIAT, rozszerzenie=dodatek)
    return zewn.multiFuse([slup(plan, plan.pas, dol, brzeg), bryla(skos)])


def _styk_korpusu(plan, skorupa, brzeg):
    p = plan.p
    if p["uszczelnienie"]:
        return skorupa
    if p["rodzaj_pokrywy"] == "wsuwana":
        return skorupa.cut(_klin_pokrywy(plan, 0.0))
    stopien = p["sciana"] / 2
    return skorupa.cut(slup(plan, stopien, brzeg - p["zakladka"], brzeg + 1))


def _rowek(plan, brzeg):
    r = plan.ocena_uszczelki.rowek
    c = plan.os_rowka
    return _pierscien(plan, c + r.szerokosc / 2, c - r.szerokosc / 2, brzeg - r.glebokosc, brzeg + 1)


# ------------------------------------------------------------------ pokrywa

def pokrywa(plan, uwagi):
    p, h = plan.p, plan.wnetrze.h
    if p["rodzaj_pokrywy"] == "wsuwana":
        s = _klin_pokrywy(plan, 0.2)
    else:
        s = slup(plan, plan.pas, h, h + p["pokrywa"])
        s = wykoncz(s, p["krawedz_pokrywy"], plan.krawedz_pokrywy, h + p["pokrywa"], uwagi, "pokrywa")
        s = wykoncz(s, "faza", p["krawedz_styku"], h, uwagi, T("styk pokrywy"))
    swoje = [k for k in plan.ksztalty if k.czesc == "pokrywa"]
    dodatki = grupy([k for k in swoje if k.dzialanie in (DODAJ, PODCIECIE)])
    listwa = _listwa_pokrywy(plan)
    if listwa:
        dodatki.append(listwa)
    odetchnij()
    if dodatki:
        s = s.multiFuse(dodatki)
    odetchnij()
    for k in (k for k in swoje if k.rodzaj == "gwint"):
        s = gwint.natnij(s, k)
    wyciecia = otwory([k for k in swoje if k.rodzaj != "gwint"]) + napisy.do_wyciecia(plan, uwagi)
    if styk.z_wpustem(p) and styk.wys_grzbietu(p):
        wyciecia.append(_pierscien(plan, styk.WPUST_GR + styk.LUZ_WPUSTU, -styk.LUZ_WPUSTU, h - 1, h + styk.WPUST_WYS + 0.3))
    odetchnij()
    return oczysc(s.cut(wyciecia) if wyciecia else s, "pokrywa")


def _listwa_pokrywy(plan):
    p, h = plan.p, plan.wnetrze.h
    if p["rodzaj_pokrywy"] == "wsuwana" or styk.z_wpustem(p):
        return None
    if p["uszczelnienie"]:
        listwa = _pierscien(plan, -LUZ_LISTWY, -LUZ_LISTWY - LISTWA_GR, h - p["zakladka"], h + 0.4)
        lby = _miejsca_na_lby(plan)
        return listwa.cut(lby) if lby else listwa
    zewn = p["sciana"] / 2 - p["luz_zakladki"]
    listwa = _pierscien(plan, zewn, 0, h - p["zakladka"] + 0.3, h + 0.4)
    if p["polozenie_srub"] == "na_zewnatrz" or not plan.sruby:
        return listwa
    r = plan.projekt["wkrety"][p["wkret_pokrywy"]]["slupek"] / 2 + 0.3
    return listwa.cut([Part.makeCylinder(r, 20, W(x, y, h - 20)) for x, y in plan.sruby])


def _miejsca_na_lby(plan):
    """Wycięcia w listwie nad wkrętami wsporników, które siedzą tuż pod pokrywą."""
    h, wynik = plan.wnetrze.h, []
    for ident, m in plan.mocowania.items():
        if not plan.umieszczone[ident].na_pokrywie:
            continue
        for b in (wk.bryla_lba(LUZ_NAD_LBEM) for wk in m.wkrety):
            x, y = (b.dol[0] + b.gora[0]) / 2, (b.dol[1] + b.gora[1]) / 2
            wynik.append(Part.makeCylinder((b.gora[0] - b.dol[0]) / 2, 20, W(x, y, h - 20)))
    return wynik


def _klin_pokrywy(plan, luz):
    """Płyta o skośnych bokach wsuwana z boku; ten sam klin z zerowym luzem wycina prowadnicę."""
    p, w = plan.p, plan.wnetrze
    h, t = w.h + (luz / 2 if luz else 0), p["pokrywa"] - (luz / 2 if luz else 0)
    a, b = 0.6 * p["sciana"] - luz, 0.6 * p["sciana"] - luz - min(t * 0.5, 0.5 * p["sciana"])
    lewa = "x+" in w.zajete and "x-" not in w.zajete
    x0, x1 = w.x0 - a, w.x1 + p["sciana"] + (0 if luz else 5)
    if lewa:
        x0, x1 = w.x0 - p["sciana"] - (0 if luz else 5), w.x1 + a
    dol = [W(x0, w.y0 - a, h), W(x1, w.y0 - a, h), W(x1, w.y1 + a, h), W(x0, w.y1 + a, h)]
    zwez = a - b
    gx0, gx1 = (x0, x1 - zwez) if lewa else (x0 + zwez, x1)
    gora = [W(gx0, w.y0 - b, h + t), W(gx1, w.y0 - b, h + t), W(gx1, w.y1 + b, h + t), W(gx0, w.y1 + b, h + t)]
    return Part.makeLoft([Part.makePolygon(dol + dol[:1]), Part.makePolygon(gora + gora[:1])], True, True)


# ------------------------------------------------------------------ części dodatkowe

def czesc_dodatkowa(plan, nazwa):
    """Półki, zatyczki, szybki i ich uszczelki: suma własnych kształtów minus własne otwory."""
    swoje = [k for k in plan.ksztalty if k.czesc == nazwa]
    s = polacz(grupy([k for k in swoje if k.dzialanie != OTWOR]))
    wyciecia = otwory(swoje)
    return oczysc(s.cut(wyciecia) if wyciecia else s, nazwa)


def narozniki_tpu(plan, bryla_korpusu, bryla_pokrywy):
    """Cztery elastyczne nakładki obejmujące naroża zmontowanej obudowy od dna po pokrywę."""
    p, w, g, luz = plan.p, plan.wnetrze, plan.p["naroznik_gr"], 0.15
    z0, z1, d = -p["dno"], w.h + p["pokrywa"], plan.pas
    zewn = slup(plan, d + g, z0 - g, z1 + g)
    srodek = slup(plan, d + luz, z0 - luz, z1 + luz)
    okna = slup(plan, d - 3.0, z0 - g - 1, z1 + g + 1)
    skorupa = zewn.cut([srodek, okna])
    zasieg = 13.0
    bloki = [Part.makeBox(zasieg, zasieg, z1 - z0 + 4 * g, W(x, y, z0 - 2 * g))
             for x in (w.x0 - d - g, w.x1 + d + g - zasieg) for y in (w.y0 - d - g, w.y1 + d + g - zasieg)]
    czesci = [skorupa.common(b) for b in bloki]
    czesci = [oczysc(c.cut([bryla_korpusu, bryla_pokrywy]), T("narożnik TPU")) for c in czesci]
    return Part.makeCompound(czesci)

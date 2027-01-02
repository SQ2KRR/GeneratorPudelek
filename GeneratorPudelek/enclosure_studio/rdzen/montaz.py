"""Kolejność montażu: co musi wejść wcześniej, żeby dało się włożyć i przykręcić resztę.

Sprawdzamy ruchy, a nie tylko położenie końcowe: płytka schodzi z góry,
a wkrętak potrzebuje wolnego słupa nad łbem wkręta.
"""

from collections import Counter
from dataclasses import dataclass, replace

from . import akumulator, dekielek, dioda, dzielenie, ekran_dotykowy, gniazdo_anteny, kratka, pietra, radio_uchwyty, uszczelka_zlacza, uszczelki_otworow, wkrety, zasilanie
from .przestrzen import BOCZNE, Bryla, pudlo_swiata, zderzenie
from enclosure_studio.jezyk import T, znak

DLUGOSC_WKRETAKA = 60.0
JAK_USZCZELNIC = {
    "mankiet": (T("Wciśnij mankiet TPU"), T("Od zewnątrz, kołnierzem do ścianki. Gdy przewodu nie ma, włóż w mankiet zatyczkę.")),
    "podkladka": (T("Załóż uszczelkę TPU"), T("Nasuń ją na gwint elementu, a potem wciśnij od środka we wnękę w ściance.")),
    "ramka": (T("Załóż ramkę TPU"), T("Nasuń ją na element przed wciśnięciem go w otwór; leży pod kołnierzem od zewnątrz.")),
    "klapka": (T("Wciśnij klapkę przycisku TPU"), T("Od zewnątrz, aż zadzior przeskoczy pod pokrywę na całym obwodzie. Zamknij pokrywę i sprawdź, czy mikroprzycisk klika.")),
    "korek": (T("Włóż korek TPU"), T("Od zewnątrz, aż zadzior przeskoczy na drugą stronę. Wyjmujesz go tylko na czas regulacji.")),
}


@dataclass(frozen=True)
class Krok:
    tytul: str
    opis: str = ""
    element: str = ""


def droga_wkretaka(w, dlugosc=DLUGOSC_WKRETAKA):
    leb = w.bryla_lba(0.0)
    z = (w.z_lba - w.zwrot * dlugosc, w.z_lba)
    return Bryla(T("wkrętak"), "serwis", (leb.od[0], leb.od[1], min(z)), (leb.do[0], leb.do[1], max(z)), w.uklad)


def _nad(b):
    """Słup nad bryłą: tędy element wjeżdża do korpusu."""
    return pudlo_swiata((b.dol[0], b.dol[1], b.gora[2]), (b.gora[0], b.gora[1], b.gora[2] + 1e3))


def poprzednicy(plan):
    """{element: elementy, które trzeba włożyć przed nim}; tylko to, co zostaje w korpusie."""
    w_korpusie = [u for u in plan.umieszczone.values() if u.w_korpusie]
    wynik = {u.id: set() for u in w_korpusie}
    for a in w_korpusie:
        drogi = [droga_wkretaka(w) for w in plan.mocowania[a.id].wkrety] + [_nad(b).powiekszona(-0.2) for b in a.sztywne()]
        for b in w_korpusie:
            if b.id != a.id and any(zderzenie(d, c) for d in drogi for c in b.sztywne()):
                wynik[b.id].add(a.id)
    return wynik


def kolejnosc(plan):
    """(lista identyfikatorów w kolejności wkładania, elementy zasłaniające się nawzajem)."""
    zostalo, wynik = {k: set(v) for k, v in poprzednicy(plan).items()}, []
    # Gniazda panelowe wchodzą pierwsze, bo nakrętkę wygodnie dokręcić w pustym korpusie.
    waga = {i: (not any(z.panelowe for z in plan.umieszczone[i].zlacza), plan.umieszczone[i].na_pokrywie, i) for i in zostalo}
    while zostalo:
        wolne = sorted((i for i, p in zostalo.items() if not p), key=waga.get)
        if not wolne:
            return wynik + sorted(zostalo), sorted(zostalo)
        wynik.append(wolne[0])
        del zostalo[wolne[0]]
        for p in zostalo.values():
            p.discard(wolne[0])
    return wynik, []


def kroki(plan):
    """Czytelna instrukcja montażu; demontaż to te same kroki od końca."""
    galki = [Krok(T("Złóż gałkę: {0}").format(g["nazwa"]), _przy_galce(plan, g["id"]).strip()) for g in plan.projekt.get("galki", ())]
    return galki if plan.projekt.get("bez_obudowy") else _kroki_obudowy(plan) + galki


def _kroki_obudowy(plan):
    if plan.rura:
        return _kroki_rury(plan)
    if plan.szafka:
        return _kroki_radia(plan) if plan.szafka.radio else _kroki_szafki(plan)
    porzadek, _ = kolejnosc(plan)
    # Zworki i potencjometr przetwornicy ustawia się na stole, zanim cokolwiek jest do niej podłączone.
    wynik = _wkladki(plan) + [Krok(tytul, opis, ident) for ident, tytul, opis in zasilanie.ustawienia(plan)]
    wiazki = list(plan.projekt["przewody"])
    gotowe = set()
    for ident in porzadek:
        # Przewód podłącza się, gdy jest już pierwszy koniec, a drugi element dopiero ląduje na miejscu.
        for p in [q for q in wiazki if ident in (q["od"][0], q["do"][0]) and gotowe & {q["od"][0], q["do"][0]}]:
            wynik.append(Krok(T("Podłącz przewód: {0}").format(p['nazwa']), T("Zrób to, zanim kolejna płytka zasłoni przyłącza.")))
            wiazki.remove(p)
        wynik += _kroki_pierscieni(plan, plan.umieszczone[ident]) + [_krok_elementu(plan, plan.umieszczone[ident])]
        wynik += [Krok(tytul, opis, ident) for tytul, opis in _zestaw(plan.umieszczone[ident]).get("kroki", [])]
        gotowe.add(ident)
    for u in plan.umieszczone.values():
        if not u.w_korpusie:
            wynik.append(_krok_elementu(plan, u))
    wynik += [Krok(T("Podłącz przewód: {0}").format(p['nazwa']), T("Zostaw zapas, który pozwoli odłożyć pokrywę obok obudowy.")) for p in wiazki]
    # Ogniwo wchodzi po ostatnim przewodzie, żeby nikt nie lutował pod napięciem.
    wynik += [Krok(tytul, opis, u.id) for u in plan.umieszczone.values() for tytul, opis in _zestaw(u).get("kroki_koncowe", [])]
    wynik += _kroki_przyciskow(plan) + _kroki_diod(plan) + _kroki_szybek(plan)
    if plan.p["uszczelnienie"]:
        wynik.append(Krok(T("Ułóż uszczelkę TPU w rowku"), T("Bez naciągania, płaskim spodem do dna rowka.")))
    return wynik + ([_krok_pokrywy(plan)] if plan.p["rodzaj_pokrywy"] != "brak" else [])


def _kroki_szafki(plan):
    """Każdą szufladę składa się na stole, a dopiero gotowe wsuwa do szafki i łączy przewodami."""
    p, wynik = plan.p, []
    for q in plan.szafka.pietra:
        gdzie = pietra.opis(plan.projekt, q.nr)
        wynik += [_krok_w_szufladzie(plan, q, gdzie, k) for k in kroki(q.plan)]
        if f"uchwyt_{q.nr}" in plan.czesci():
            wynik.append(Krok(T("{0}: przykręć gałkę").format(gdzie), T("Śruba od środka szuflady, przez czoło w gałkę.")))
    wynik += [Krok(T("Przeciągnij przewód między szufladami: {0}").format(k["nazwa"]), T("Przez przepust szuflady i szyb. Zostaw tyle zapasu, żeby szufladę dało się wysunąć bez odłączania.")) for k in pietra.miedzy_pietrami(plan.projekt)]
    zatrzask = not plan.szafka.wspolna and any(q.u("pietro_blokada") == "zatrzask" for q in plan.szafka.pietra)
    wynik.append(Krok(T("Wsuń szuflady do obudowy"), T("Przewody ułóż za szufladami, żeby żaden nie wszedł w prowadnicę. Za pierwszym razem dociśnij, aż garby na bokach przeskoczą do rowków.") if zatrzask else T("Przewody ułóż za szufladami, żeby żaden nie wszedł w prowadnicę.")))
    for q in plan.szafka.pietra:
        if q.kostka:
            wynik.append(Krok(T("Zablokuj szufladę {0}: 1× {1}").format(q.nr, q.kostka[3]["nazwa"]), T("Z prawej strony obudowy.") if q.kostka[0] == "x+" else T("Z lewej strony obudowy.")))
    if plan.szafka.sruby:
        wynik.append(Krok(T("Przykręć pokrywę: {0}× {1}").format(len(plan.szafka.sruby), plan.szafka.sruby[0]["nazwa"]), T("Pokrywa trzyma szuflady na miejscu. Gniazda i pokrętła zamocowane w niej połącz przewodami, zanim ją zamkniesz.")))
    if p["szafka_tyl"] == "zdejmowany":
        wynik.append(Krok(T("Przykręć tylną ściankę na cztery śruby"), T("Na samym końcu: przez otwarty tył najwygodniej ułożyć przewody.")))
    return wynik


def _kroki_radia(plan):
    """Najpierw to, co przykręca się do pustego profilu, potem szuflady, a na końcu oba panele."""
    p, panele = plan.p, plan.szafka.panele
    wynik = [Krok(tytul, opis) for tytul, opis in dzielenie.kroki(plan)]
    for nr in pietra.BOKI:
        wynik += _na_sciance(nr, panele[nr].plan)
    if p["radio_boki"] != "brak":
        opis = {"nakretka": T("Od środka profilu, aż schowają się w gniazdach. Kropla kleju przytrzyma je, zanim wejdzie śruba."), "wkladka": T("Z zewnątrz, lutownicą rozgrzaną do ok. 220 °C, równo z powierzchnią."),
                "gwintownik": T("Prowadź gwintownik prosto i co pół obrotu cofaj, żeby wiór nie rozepchnął tworzywa.")}[p["radio_boki_sposob"]]
        tytul = {"nakretka": T("Wciśnij nakrętki {0} w boki profilu"), "wkladka": T("Wtop mosiężne wkładki {0} w boki profilu"), "gwintownik": T("Nagwintuj otwory {0} na bokach")}[p["radio_boki_sposob"]]
        wynik.append(Krok(tytul.format(p["radio_boki"].upper()), opis))
    if "nozki" in plan.czesci():
        wynik.append(Krok(T("Przykręć nóżki TPU: 4× {0}").format(plan.projekt["wkrety"]["sruba_m3x10"]["nazwa"]), T("Od spodu. Łeb ma się schować w nóżce.")))
    if "podpora" in plan.czesci():
        wynik.append(Krok(T("Zamocuj składaną podpórkę: 2× {0}").format(plan.projekt["wkrety"]["sruba_m3x10"]["nazwa"]), T("Od wewnętrznej strony, przez widełki w ramię. Dokręć tylko tyle, żeby podpórka obracała się z lekkim oporem.")))
    if radio_uchwyty.REKOJESC in plan.czesci():
        # Śruby rączki wchodzą od środka profilu, więc po wsunięciu szuflad byłoby za późno.
        wynik.append(Krok(T("Przykręć rączkę na górze"), T("Włóż nakrętki M4 w stopy rączki, a śruby z podkładkami gumowymi wkręć od środka pustego profilu. Na rękojeść nasuń owijkę z TPU.")))
    for q in plan.szafka.pietra:
        wynik += [Krok(f"{pietra.opis(plan.projekt, q.nr)}: {k.tytul}", k.opis, k.element) for k in kroki(q.plan)]
    for nr in ("tyl", "przod"):
        wynik += _na_sciance(nr, panele[nr].plan)
        if nr == "przod" and p["radio_raczki"] != "brak":
            tytul = T("Przykręć osłony panelu czterema śrubami M5") if p["radio_raczki"] == "oslony" else T("Przykręć rączki czterema śrubami M5")
            wynik.append(Krok(tytul, T("Wsuń nakrętki w szczeliny słupków, a śruby z podkładkami włóż od środka panelu. W szczelnej radiostacji pod każdy słupek połóż podkładkę TPU.")))
    if plan.komora:
        # Śruby komory i skrzynki wchodzą od środka, więc obie trafiają na pusty profil.
        wynik = _kroki_plecow(plan) + wynik
    wynik.append(_krok_panelu(panele["tyl"].plan, T("Zamknij tył"), T("Śruby dokręcaj na krzyż.")))
    wynik.append(Krok(T("Wsuń szuflady od przodu"), T("Do oporu, aż skrzydła dotkną tylnego panelu. Przewody ułóż w wolnym miejscu za panelami.")))
    wynik += [Krok(T("Połącz przewodem: {0}").format(k["nazwa"]), T("Zostaw zapas, żeby przedni panel dało się odłożyć przed radiostacją.")) for k in pietra.miedzy_pietrami(plan.projekt)]
    wynik.append(_krok_panelu(panele["przod"].plan, T("Zamknij przód"), T("Panel dociska szuflady i to on trzyma je na miejscu. Śruby dokręcaj na krzyż.")))
    if radio_uchwyty.CHWYT_PALAKA in plan.czesci():
        wynik.append(Krok(T("Skręć pałąk z trzech części"), T("Wsuń kanciaste końce rękojeści w gniazda ramion, przełóż pręt {0} przez całość i dokręć nakrętki z obu stron. Oba ramiona połóż przy tym na stole, żeby były równoległe.").format(p["radio_palak_pret"].upper())))
    if p["radio_uchwyt"] == radio_uchwyty.PALAK and any(c.startswith(radio_uchwyty.PALAKI) for c in plan.czesci()):
        pret = T(" Najpierw przełóż przez rękojeść pręt gwintowany i skręć go z obu stron.") if p["radio_palak_pret"] != "brak" and radio_uchwyty.PALAK in plan.czesci() else ""
        wynik.append(Krok(T("Załóż pałąk na śruby {0}").format(p["radio_boki"].upper()), T("Rozchyl ramiona, nasuń je na tarcze i dokręć pokrętła, aż zęby wejdą do końca. Żeby zmienić położenie, poluzuj oba o dwa obroty.") + pret))
        wynik.append(Krok(T("Obciąż pałąk na próbę"), T("Zawieś na nim trzykrotność masy radiostacji na kilka minut, zanim pierwszy raz ją podniesiesz.")))
    if "kablak" in plan.czesci():
        wynik.append(Krok(T("Załóż kabłąk na śruby {0}").format(p["radio_boki"].upper()), T("Dokręć pokrętłami. Kabłąk obraca się na nich do wygodnego kąta.")))
    if plan.komora:
        u = plan.umieszczone[plan.komora.element]
        wynik += [Krok(tytul, opis, u.id) for tytul, opis in _zestaw(u).get("kroki_koncowe", [])]
    return wynik


def _kroki_plecow(plan):
    u, q = plan.umieszczone[plan.komora.element], plan.szafka.plecy
    sruba = akumulator.nazwa_sruby(plan)
    return [Krok(u.e["nazwa"], T("Wciśnij dwie wsuwki 6,3 mm w kasetę, zamknij je klamrą i zalej szczeliny neutralnym silikonem. Połóż uszczelkę, wkręć kasetę w komorę i od środka pustego profilu przykręć komorę do tylnej ściany: {0}.").format(f"{len(plan.komora.sruby)}× {sruba}"), u.id), *(Krok(tytul, opis, u.id) for tytul, opis in _zestaw(u).get("kroki", [])),
            Krok(T("Przykręć skrzynkę tylną: {0}× {1}").format(len(q.sruby), sruba), T("Uszczelkę TPU połóż w rowku dookoła okna. Śruby wkręcasz od środka profilu długim wkrętakiem, tak samo jak śruby komory."))]


def _na_sciance(nr, plan):
    """Kroki jednej ścianki; dwadzieścia jednakowych przycisków to jeden krok, a nie dwadzieścia."""
    grupy = {}
    for k in _kroki_na_panelu(plan):
        grupy.setdefault((k.tytul, k.opis), []).append(k)
    return [replace(g[0], tytul=f"{pietra.PANELE[nr]}: {g[0].tytul}" + (f" × {len(g)}" if len(g) > 1 else "")) for g in grupy.values()]


def _kroki_na_panelu(plan):
    """Kroki samego panelu; jego zamknięcie opisuje już cała radiostacja."""
    if not plan.umieszczone:
        return []
    return [k for k in kroki(plan)[:-1] if not k.tytul.startswith(T("Ułóż uszczelkę TPU w rowku"))]


def _krok_panelu(plan, tytul, opis):
    pol = plan.polaczenie_pokrywy
    uszczelka = T("Połóż uszczelkę w rowku profilu. ") if plan.p["uszczelnienie"] else ""
    return Krok(f"{tytul}: {len(plan.sruby)}× {pol.wkret['nazwa']}" if pol else tytul, uszczelka + opis)


def _krok_w_szufladzie(plan, q, gdzie, k):
    """Przy wspólnej pokrywie szuflada nie ma czoła, więc to, co zwykle trzyma ścianka, trzyma dopiero pokrywa."""
    u = q.plan.umieszczone.get(k.element)
    if plan.szafka.wspolna and u:
        z_przodu = [z for z in u.zlacza if z.otwarte and z.sciana == plan.p["szafka_przod"]]
        if any(z.panelowe for z in z_przodu):
            gdzie = T("Pokrywa")
        elif z_przodu and u.postac.mocowanie(u.e["mocowanie"])["rodzaj"] == "szyny":
            return Krok(f"{gdzie}: {k.tytul}", T("Połóż na szynach i wciśnij tylny koniec pod zaczepy. Przód przytrzyma pokrywa."), k.element)
    return Krok(f"{gdzie}: {k.tytul}", k.opis, k.element)


def _kroki_rury(plan):
    """W rurze wszystko składa się na stole, a na końcu wsuwa i zamyka dekielkami."""
    rura, wewnatrz = plan.rura, [u for u in plan.umieszczone.values() if not any(z.panelowe for z in u.zlacza)]
    wynik = _wkladki(plan) + [Krok(tytul, opis, ident) for ident, tytul, opis in zasilanie.ustawienia(plan)]
    for u in sorted(wewnatrz, key=lambda u: (u.na_pokrywie, u.bryly[0].dol[0])):
        wynik += [_krok_w_rurze(plan, u)] + [Krok(tytul, opis, u.id) for tytul, opis in _zestaw(u).get("kroki", [])]
    wynik += [Krok(T("Podłącz przewód: {0}").format(p['nazwa']), T("Zostaw zapas, żeby po odkręceniu dekielka dało się wyjąć elektronikę razem z przewodem.")) for p in plan.projekt["przewody"]]
    koniec = next((k for k, d in rura.dekielki.items() if d.nazwa == plan.p["szuflada_przy"]), "x-")
    drugi = "x+" if koniec == "x-" else "x-"
    for k in (koniec, drugi):
        for u in [u for u in plan.umieszczone.values() if any(z.panelowe and z.sciana == k for z in u.zlacza)]:
            wynik += _kroki_pierscieni(plan, u) + [Krok(T("Zamocuj w dekielku {0}: {1}").format(_miejscownik(rura.dekielki[k]), u.e['nazwa']), u.postac.definicja.get("montaz_opis", T("Przełóż przez dekielek i dokręć nakrętkę.")), u.id)]
    wynik += [Krok(tytul, opis, u.id) for u in wewnatrz for tytul, opis in _zestaw(u).get("kroki_koncowe", [])]
    if plan.wkrety_szuflady:
        wynik.append(Krok(T("Przykręć szufladę do dekielka {0}: 2× {1}").format(_dopelniacz(rura.dekielki[koniec]), plan.wkrety_szuflady[0]['nazwa']), T("Od góry, przez szufladę w kostki na dekielku.")))
    if rura.szuflada:
        wynik.append(Krok(T("Wsuń szufladę w rurę"), T("Krawędzie trafiają w rowki po obu stronach. Przewody schowaj nad szufladą, żeby nie weszły w rowek.")))
    wynik += [Krok(T("Wsuń w szyny: {0}").format(plan.umieszczone[i].e['nazwa']), T("Od strony {0} dekielka, do oporu.").format(_dopelniacz(rura.dekielki[s.koniec])) + (T(" Za płytką wsuń wkładkę.") if f"dystans_{i}" in plan.czesci() else ""), i)
              for i, s in _kolejnosc_szyn(plan)]
    for q in rura.pola:
        if q.element:
            u = plan.umieszczone[q.element]
            wynik.append(Krok(T("Załóż na boku rury: {0}").format(u.e['nazwa']), u.postac.definicja.get("montaz_opis", T("Przełóż przez ściankę i dokręć nakrętkę.")), u.id))
    for k in (koniec, drugi):
        wynik.append(_krok_dekielka(plan, rura.dekielki[k]))
    if rura.uchwyty:
        wynik.append(Krok(T("Przykręć uchwyty do ściany i wciśnij w nie rurę"), T("Rura wchodzi z zatrzaskiem. Dekielki da się odkręcić bez zdejmowania rury.")))
    return wynik


def _kolejnosc_szyn(plan):
    """Najpierw płytki, które jadą najgłębiej: te bliżej końca zasłoniłyby im drogę."""
    pary = [(i, s) for s in plan.rura.szyny for i in s.elementy]
    return sorted(pary, key=lambda q: (q[1].koniec, -plan.umieszczone[q[0]].bryly[0].gora[0] if q[1].koniec == "x-" else plan.umieszczone[q[0]].bryly[0].dol[0]))


def _miejscownik(d):
    return {"lewy": T("lewym"), "prawy": T("prawym")}[d.nazwa]


def _dopelniacz(d):
    return {"lewy": T("lewego"), "prawy": T("prawego")}[d.nazwa]


def _krok_w_rurze(plan, u):
    m = plan.mocowania[u.id]
    liczba = Counter(w.polaczenie.wkret["nazwa"] for w in m.wkrety)
    sruby = ", ".join(f"{n}× {nazwa}" for nazwa, n in liczba.items())
    if f"sanki_{u.id}" in plan.czesci():
        gdzie = T("Przykręć do sanek") if sruby else T("Wciśnij w zaczepy sanek")
    elif u.na_pokrywie:
        gdzie = T("Od spodu szuflady: włóż tulejki między płytkę a szufladę i przykręć")
    elif not m.ksztalty:
        gdzie = T("Zostaje bez mocowania, wsuniesz ją w rowki") if plan.p["rura_wnetrze"] == "szyny" else T("Obłóż pianką, bo w tej rurze nic jej nie trzyma")
    else:
        gdzie = T("Połóż na szufladzie i przykręć") if sruby else T("Wciśnij w zaczepy szuflady")
    return Krok(u.e["nazwa"], gdzie + (f": {sruby}." if sruby else "."), u.id)


def _krok_dekielka(plan, d):
    uszczelka = T("Załóż płaską uszczelkę TPU na czoło rury. ") if d.uszczelka else ""
    if d.rodzaj in dekielek.SRUBOWE:
        return Krok(T("Przykręć dekielek {0}: {1}× {2}").format(T(d.nazwa), len(d.wkrety), d.polaczenie.wkret['nazwa']), uszczelka + T("Dokręcaj na krzyż, aż dekielek oprze się o powierzchnie oporowe."))
    if d.rodzaj == "wkrecany":
        return Krok(T("Nakręć dekielek {0}").format(T(d.nazwa)), uszczelka + T("Kręć ręką, aż oprze się o stożek na rurze."))
    zeby = T("zębami na żebro w rurze") if plan.rura.kat_zebra is not None else T("prosto na czoło rury i przytrzymaj ją")
    return Krok(T("Załóż tarczę i nakręć nakrętkę: dekielek {0}").format(T(d.nazwa)), uszczelka + T("Tarczę ustaw {0}, a potem dokręć nakrętkę ręką, aż oprze się o stożek na rurze. Tarcza się nie obraca, więc przewody się nie skręcą.").format(zeby))


def _kroki_pierscieni(plan, u):
    pierscienie = [Krok(T("Wciśnij pierścień TPU: {0}").format(z.nazwa), T("Od środka, równo do dna wnęki w ściance. Gwint złącza przejdzie przez niego z oporem; tak ma być."), u.id)
                   for z in u.zlacza if uszczelka_zlacza.wystepuje(plan.p, z)]
    return pierscienie + [Krok(f"{JAK_USZCZELNIC[r][0]}: {z.nazwa}", JAK_USZCZELNIC[r][1], u.id) for z in u.zlacza for r in [uszczelki_otworow.rodzaj(plan.p, z)]
                          if r and any(k.wlasciciel == u.id and k.czesc.startswith(("uszczelka_zlacza_" + z.ident, "zatyczka_" + z.ident, "klapka_" + z.ident)) for k in plan.ksztalty)]


def _kroki_przyciskow(plan):
    wynik = []
    for z in plan.zlacza():
        if z.rodzaj == "dostep" and any(k.opis == "przycisk" and k.czesc.startswith(f"popychacz_{z.ident}_{z.element}") for k in plan.ksztalty):
            regulacja = T(" Najpierw wkręć od dołu trzpienia wkręt regulacyjny Ø2×10.") if any(k.opis == "otwór regulacji" and k.wlasciciel == z.element for k in plan.ksztalty) else ""
            wynik.append(Krok(T("Włóż w pokrywę: {0}").format(z.nazwa), T("Trzpień od zewnątrz, potem od środka wciśnij pierścień w rowek.{0} Zamknij pokrywę i sprawdź, czy przycisk klika i wraca.").format(regulacja), z.element))
    return wynik


def _kroki_diod(plan):
    wynik = []
    for g in plan.diody:
        if g.tryb == "okienko" and g.q["wkladka"]:
            wynik.append(Krok(T("Wklej wkładkę: {0}").format(g.nazwa), T("Od zewnątrz, na stopień wokół okienka. Klej tylko na brzeg, żeby nie zmatowił środka."), g.element))
        elif g.tryb == "swiatlowod" and g.q["pret"] == "drukowany":
            wynik.append(Krok(T("Włóż światłowód: {0}").format(g.nazwa), T("Od zewnątrz, aż głowa oprze się w zagłębieniu. Zabezpiecz kroplą kleju."), g.element))
        elif g.tryb == "swiatlowod" and g.q["pret"] == "filament":
            opis = T("Utnij {0} × {1:.1f} mm przezroczystego filamentu, końce równo i gładko. ").format(len(g.a), dioda.dlugosc_preta(g)).replace(".", znak(), 1)
            opis += T("Wsuń od zewnątrz do oporu.") if g.tulejka else T("Połóż pokrywę licem na stole i wsuń od środka, aż oprze się o stół.")
            wynik.append(Krok(T("Włóż światłowód: {0}").format(g.nazwa), opis + T(" Zabezpiecz kroplą kleju."), g.element))
    return wynik


def _kroki_szybek(plan):
    return [Krok(T("Zamocuj szybkę: {0}").format(plan.umieszczone[i].e['nazwa']),
                 T("Uszczelka w rowek kieszeni, na nią czysta szybka, na wierzch ramka: {0}× {1}. Dokręcaj na krzyż.").format(len(o.wkrety), o.polaczenie.wkret['nazwa']), i) for i, o in plan.oprawy.items()]


def _uzyte_wkrety(plan):
    if plan.projekt.get("bez_obudowy"):
        return []
    uzyte = [w.polaczenie.wkret for m in plan.mocowania.values() for w in m.wkrety]
    uzyte += plan.wkrety_szuflady
    uzyte += [d.polaczenie.wkret for d in plan.rura.dekielki.values() for _ in d.wkrety] if plan.rura else []
    if plan.polaczenie_pokrywy:
        uzyte += [plan.polaczenie_pokrywy.wkret] * len(plan.sruby)
    uzyte += [plan.projekt["wkrety"][w] for u in plan.umieszczone.values() for w, ile in _zestaw(u).get("wkrety", {}).items() for _ in range(ile)]
    uzyte += [plan.projekt["wkrety"]["wkret_2x10"] for z in plan.zlacza() for _ in range(kratka.wkretow(z))]
    uzyte += [plan.projekt["wkrety"][akumulator.SRUBA]] * (len(plan.komora.sruby) if plan.komora else 0)
    return uzyte + plan.wkrety_ramek


def _zestaw(u):
    """Wkręty, drobiazgi i kroki, które należą do samego podzespołu, np. obejmy koszyka."""
    return u.postac.definicja.get("zestaw", {})


def lista_innych(plan):
    """[(liczba, opis)] rzeczy, których dodatek nie drukuje: pianka, blaszki, odcinki filamentu."""
    licznik = Counter()
    for u in plan.umieszczone.values():
        for ile, opis in _zestaw(u).get("inne", []):
            licznik[opis] += ile
    for g in plan.diody:
        if g.tryb == "swiatlowod" and g.q["pret"] == "filament":
            licznik[T("odcinek przezroczystego filamentu 1,75 mm, {0:.1f} mm").format(dioda.dlugosc_preta(g)).replace(".", znak())] += len(g.a)
    diody = sum(len(k.dane[0].diody()) for k in plan.ksztalty if k.rodzaj == "swiecace_luki")
    if diody:
        licznik[T("dioda LED 3 mm z opornikiem, do świecących łuków")] += diody
    if plan.szafka and plan.szafka.radio:
        from . import radio_uchwyty      # moduł radiostacji korzysta z kształtów, a te nie znają montażu
        for ile, opis in radio_uchwyty.do_kupienia(plan):
            licznik[opis] += ile
    return [(ile, opis) for opis, ile in licznik.items()]


def _wkladki(plan):
    ile = sum(1 for w in _uzyte_wkrety(plan) if w.get("rodzaj") == "wkladka")
    return [Krok(T("Wtop wkładki gwintowane ({0} szt.)").format(ile), T("Lutownicą, równo z powierzchnią słupka, w pustym korpusie."))] if ile else []


def _krok_elementu(plan, u):
    m = plan.mocowania[u.id]
    rodzaj = u.postac.mocowanie(u.e["mocowanie"])["rodzaj"]
    liczba = Counter(w.polaczenie.wkret["nazwa"] for w in m.wkrety)
    sruby = ", ".join(f"{n}× {nazwa}" for nazwa, n in liczba.items())
    gdzie = {"szyny": T("Wsuń złączem w ściankę i wciśnij drugi koniec pod zaczepy"), "zatrzaski": T("Wciśnij między zatrzaski"),
             "pionowe": T("Wsuń w prowadnice"), "ramka": T("Przykręć płytkę do ramki, a ramkę do wsporników korpusu"),
             "od_spodu": T("Postaw na tulejach i przykręć od spodu w metalowe słupki"), "polka": T("Przykręć płytkę do półki, a półkę do nóg"), "przez_pokrywe": T("Przełóż wkręty przez pokrywę i płytkę, od tyłu dociśnij listwami"),
             "brak": T("Ustaw na miejscu")}.get(rodzaj, T("Połóż na podparciu i przykręć"))
    if rodzaj == "szyny" and not any(z.otwarte and z.sciana in BOCZNE for z in u.zlacza):
        gdzie = T("Połóż na szynach i wciśnij oba końce pod zaczepy")
    if plan.komora and plan.komora.element == u.id:
        sruby = f"{len(plan.komora.sruby)}× {akumulator.nazwa_sruby(plan)}"
    if any(z.panelowe for z in u.zlacza):
        gdzie = u.postac.definicja.get("montaz_opis", T("Przełóż przez ściankę i dokręć nakrętkę"))
    gdzie += "" if u.w_korpusie or plan.p.get("panel") else T(" (na pokrywie)")
    return Krok(u.e["nazwa"], gdzie + (f": {sruby}." if sruby else ".") + _przy_uszczelce(plan, u) + _przy_galce(plan, u.id), u.id)


def _przy_uszczelce(plan, u):
    """Gniazda, przyciski i osie na panelu mają wspólny krok z uszczelką; elementy w korpusie dostają na nią osobny."""
    ma = not u.w_korpusie and any(uszczelki_otworow.rodzaj(plan.p, z) == "podkladka" and any(k.wlasciciel == u.id and k.czesc.startswith("uszczelka_zlacza_" + z.ident) for k in plan.ksztalty) for z in u.zlacza)
    if any(k.wlasciciel == u.id and k.czesc.startswith(ekran_dotykowy.CZESC) for k in plan.ksztalty):
        return " " + T("Najpierw włóż uszczelkę TPU we wnękę za oknem. Śruby dokręcaj po trochu na krzyż, aż płytka oprze się o słupki.")
    return " " + T("Uszczelka TPU leży od środka, we wnęce w ściance.") if ma else ""


def _przy_galce(plan, ident):
    """Co zrobić z obejmą, oponą i świecącym znakiem, zanim gałka trafi na oś."""
    czesci = {k.rodzaj for k in plan.ksztalty if k.wlasciciel == ident}
    kroki_ = ((" " + T("Wklej obejmę w rowek panelu."), "obejma"), (" " + T("Włóż w nią przezroczyste łuki, a od tyłu wsuń diody 3 mm."), "swiecace_luki"),
              (" " + T("Naciągnij oponę na gałkę od góry."), "opona_galki"), (" " + T("Wklej świecący znak w czoło gałki."), "swiecacy_znak"),
              (" " + T("Na końcu załóż gałkę na oś."), "galka"))
    return "".join(tresc for tresc, rodzaj in kroki_ if rodzaj in czesci)


def _krok_pokrywy(plan):
    if plan.p["rodzaj_pokrywy"] == "wsuwana":
        return Krok(T("Wsuń pokrywę w prowadnice"))
    if plan.p["rodzaj_pokrywy"] == "zatrzaski":
        return Krok(T("Wciśnij pokrywę, aż zatrzasną się wszystkie zaczepy"))
    if not plan.polaczenie_pokrywy:
        return Krok(T("Załóż pokrywę"))
    w = plan.polaczenie_pokrywy.wkret
    rada = {"metryczna": T("Trafiaj w istniejący gwint: przekręć śrubę lekko w lewo, aż wskoczy, dopiero potem dokręcaj."),
            "samogwintujacy": T("Przy ponownym skręcaniu trafiaj w gotowy gwint.")}.get(w.get("rodzaj"), "")
    na_wierzchu = [u for u in plan.umieszczone.values() if not u.w_korpusie]
    if not na_wierzchu:
        opis = T("Pokrywa nie ma żadnych przewodów, zdejmuje się swobodnie. ")
    elif all(z.rodzaj == gniazdo_anteny.RODZAJ for u in na_wierzchu for z in u.zlacza):
        opis = T("Do pokrywy idzie tylko przewód anteny; zostaw zapas, żeby dało się ją odłożyć obok. ")
    else:
        opis = T("Pokrywa ma na sobie elektronikę, uważaj na przewody. ")
    return Krok(T("Przykręć pokrywę: {0}× {1}").format(len(plan.sruby), w['nazwa']), (opis + rada).strip())


def lista_wkretow(plan):
    """{nazwa: (liczba, rodzaj opisowy)} dla całej obudowy."""
    uzyte = _uzyte_wkrety(plan)
    liczba = Counter(w["nazwa"] for w in uzyte)
    rodzaje = {w["nazwa"]: wkrety.RODZAJE.get(w.get("rodzaj"), "") for w in uzyte}
    return {n: (ile, rodzaje[n]) for n, ile in liczba.items()}

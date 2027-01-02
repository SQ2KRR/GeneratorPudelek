"""Opis gotowej radiostacji i ustawienia wspólne dla wielu zestawów."""

from dataclasses import dataclass, field

from . import powierzchnie

UCHWYTY = {"radio_podpora": "nozki", "radio_boki": "m8", "radio_boki_sposob": "nakretka", "radio_boki_ile": 1, "radio_uchwyt": "palak", "radio_palak_pozycja": "podstawka",
           "radio_raczki": "moletowane", "szybka_usz_scisk": 15.0}
# Uszczelka z daszkiem potrzebuje kilka razy mniejszego docisku niż płaska, więc długi panel nie ugina się między śrubami.
SZCZELNA = {**UCHWYTY, "naroza": "kolnierz", "mocowanie_szybki": "ramka", "rozstaw_srub": 50.0, "uszczelka_przekroj": "daszkowy", "uszczelka_szer": 2.2, "uszczelka_wys": 2.6, "uszczelka_scisk": 15.0, "krawedz_pokrywy_wym": 1.4, "sciana": 3.0, "dno": 3.0}
# Tylny panel zostaje gładki: między gniazdami i szczelinami żebra byłyby poszatkowane.
ZEBRA = {"radiator": "sciany", "radiator_wys": 6.0, "radiator_gr": 2.4, "radiator_przerwa": 5.0}
PRZOD = {"glosnik_okragly": "przod"}


@dataclass(frozen=True)
class Gotowa:
    grupa: str
    nazwa: str
    opis: str
    wielkosc: tuple                                   # szerokość, wysokość i głębokość profilu; 0 zostawia najmniejszą
    elementy: dict                                    # {typ: ile sztuk}
    galki: dict = field(default_factory=dict)         # {typ: wzór gałki albo (wzór, średnica, wysokość, zmiany)}
    warianty: dict = field(default_factory=dict)      # {typ: rozmiar z biblioteki}
    sciany: dict = field(default_factory=dict)        # {typ: ścianka}, gdy ma być inna niż zwykle
    parametry: dict = field(default_factory=lambda: {**UCHWYTY, **ZEBRA})
    profil: str = "terenowa"
    wzor: str = powierzchnie.GLADKA                   # na bokach i na górze
    kratka: dict = field(default_factory=dict)        # wygląd otworów przed głośnikiem
    wzor_ust: dict = field(default_factory=dict)      # podziałka i głębokość, gdy mają być inne niż zwykle
    miejsca: dict = field(default_factory=dict)       # {typ: ((x, y), …)} na przednim panelu; bez nich układa program
    akumulator: tuple = ()                            # (rodzaj, strona), gdy siedzi z tyłu radiostacji
    na_szufladzie: tuple = ()                         # ((typ, kąt), …) od lewej na jednej wspólnej szufladzie; bez tego płytki dzieli program
    ustawienia: dict = field(default_factory=dict)     # {typ: ustawienia złącza}, np. tekst na tabliczce

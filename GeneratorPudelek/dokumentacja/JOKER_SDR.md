# Obudowa do Joker SDR

Wzmocniona, płaska obudowa do polskiego transceivera Joker SDR konstrukcji SP9DK i SP9LVZ, z ekranem od 1,14 do 7 cali. **Niewydrukowana i niezłożona, sprawdzona tylko w programie.**

## Jak zacząć

1. W panelu po prawej naciśnij **Joker SDR**.
2. Kliknij zestaw, a pod nim zmień, co chcesz: ekran, zasilanie, głośnik, ścianki, ochronę przodu, uchwyt, liczbę płytek, słupki i napis na tabliczce.
3. Naciśnij **Otwórz na planszy**. To zwykły projekt, więc dalej zmienisz w nim wszystko.

Wymiary obejmują kołnierze pod panele, bez gałki, rączek i pałąka. Samo wnętrze profilu jest o około 20 mm niższe.

| Zestaw | Korpus, szer. × wys. × gł. | Co go wyróżnia |
|---|---|---|
| Terenowy | 375 × 144 × 242 mm | Głośnik 77 mm z lewej, moletowane rączki, żebra, pałąk |
| Z dużym głośnikiem | 375 × 144 × 246 mm | Głośnik 102 mm z lewej, molet na ściankach, pałąk |
| Z akumulatorem | 375 × 144 × 295 mm | Parkside Performance 4 Ah w tylnym narożu, osłony ekranu |
| Wąski | 252 × 144 × 242 mm | Głośnik na górze; profil i panele w jednym kawałku na stole 256 mm |
| 5 cali | 328 × 124 × 248 mm | Moletowane rączki, molet na ściankach, pałąk |
| 4,3 cala | 314 × 124 × 248 mm | Osłony ekranu, plaster miodu, pałąk |
| Klasyczny 1,9 cala | 324 × 124 × 248 mm | Dziewięć przycisków i enkoder jak na panelu autorów, żebra, pałąk |
| 1,14 cala | 349 × 124 × 248 mm | Sześć przycisków, moletowane rączki, kostka terenowa; tylko do własnego programu |
| Mini | 251 × 98 × 169 mm | Dwie małe płytki, głośnik 50 mm, sześć przycisków, pałąk |
| Mikro | 150 × 82 × 140 mm | Dwie małe płytki, trzy przyciski, bez głośnika i uchwytu |

## Małe ekrany

| Ekran | Płytka | Program autorów |
|---|---|---|
| 1,9 cala | LILYGO T-Display-S3, 62 × 26 mm | działa |
| 1,9 cala | bez nazwy, z modułem ESP32-S3-WROOM-1; obrys do zmierzenia | według autorów zamienna z LILYGO |
| 1,14 cala | starsza T-Display z ESP32 bez S3, 51,5 × 25 mm | nie działa |

Przy małym ekranie wybierasz sześć albo dziewięć przycisków. Układ sześciu w dwóch rzędach jest mój; autorzy piszą tylko, że pierwsze panele miały tyle przycisków.

Mini i Mikro to odmiany na dwóch małych płytkach. Autorzy podają jedynie wielkość obudowy Mikro, 50 × 120 × 120 mm. Ta tutaj jest większa, bo ma uszczelki, kołnierze i przyjęte z zapasem płytki 95 × 80 mm. Po wpisaniu swoich wymiarów w zakładce **Element** się dopasuje.

## Co jest z projektu autorów, a co jest propozycją

| Z plików autorów | Założenie do zmierzenia |
|---|---|
| Okno 7 cali 158 × 90 mm, okno 1,9 cala 44 × 25 mm | Obrys modułu ekranu: otwory 3 mm od krawędzi, czyli 181 × 108 mm |
| Otwory ekranu 175 × 102 mm | Szkło 165 × 100 mm, 7,5 mm nad laminatem, i 10 mm za ekranem |
| Duże płytki 132,588 × 83,312 mm | Elementy 18 mm nad górną płytką i 3 mm pod dolną |
| Otwory płytek 125,476 × 76,2 mm | 22 mm na wtyki SMA z łukiem przewodu |
| Płytka Display 90 × 55 mm, otwory 82 × 47 mm | Wysokość wyświetlacza 1,9 cala nad płytką: 14 mm |
| Wspólne złącze 2×20 ekranów 4,3, 5 i 7 cali | Ekrany 5 i 4,3 cala: rozstaw otworów, szkło, grubość i położenie obrazu |
| Słupki 25 albo 30 mm | Długość i gwint enkodera oraz wszystkie gniazda |

Obrysy modułów 5 cali (133,5 × 84 mm) i 4,3 cala (120 × 74 mm) są z opisów modułów SSD1963. W sprzedaży są też inne: 121,1 × 95,2 mm i 105,4 × 86,4 mm; obrys wybierzesz w zakładce **Element**.

Dopóki ich nie potwierdzisz w zakładce **Element**, program zapisze tylko eksport próbny. To celowe.

Z oryginału nie przenosimy blach 230 × 230 mm ani układu tylnego panelu. Rozstaw dwóch wież jest inny niż w podstawie autorów, bo między nimi biegnie grzbiet szuflady.

## Jak to jest zbudowane

- **Dwie wieże płytek** stoją na jednej wysuwanej płycie. Śruba M3×10 wchodzi od spodu w metalowy słupek, więc gwint w tworzywie się nie wyrabia.
- **Ekran nie ma szybki**, bo odcięłaby dotyk. Uszczelka TPU leży na brzegu szkła, a płytka opiera się na słupkach, więc śruby nie ściskają szkła.
- **Tabliczka na logo** to osobna część wklejana w gniazdo, które nie przebija ścianki. Litery są wypukłe: zmień filament na ostatnie warstwy, a wyjdą w drugim kolorze. Własne logo dodasz w slicerze na gładkiej tabliczce.
- **Żebra i molet** usztywniają obudowę i poprawiają chwyt. Nie chłodzą, bo tworzywo słabo przewodzi ciepło. Stopień mocy przykręć do aluminiowego radiatora na tylnym panelu.
- **Akumulator** siedzi za pełną ścianą, w osobnej komorze. Nie podłączaj go wprost do radia: daj bezpiecznik, odcięcie rozładowania i przetwornicę na 13,8 V.

## Druk i Twoja drukarka

Pod listą wyborów jest pole **Twoja drukarka**. Program dzieli części tak, żeby każda zmieściła się na jej stole:

| Drukarka | Szerokie z ekranem 7 cali | Szerokie z ekranem do 5 cali | Wąski | Mini | Mikro |
|---|---|---|---|---|---|
| Bambu X2D, X1, P1, A1 | 2 kawałki | 2 kawałki | całość | całość | całość |
| Bambu H2D, H2S | 2 kawałki | całość albo 2 | całość | całość | całość |
| Creality K1 Max | 2 kawałki | 2 kawałki | całość | całość | całość |
| Ender-3 V3, K1 (220 mm) | nie, przód się nie dzieli | 2 kawałki | nie, przód się nie dzieli | 2 kawałki | całość |
| Prusa MK4S | tylko z akumulatorem | za niska | za niska | 2 kawałki | całość |
| A1 mini, Prusa MINI+ (180 mm) | za mała | za mała | za mała | 2 kawałki | całość |

Liczba kawałków dotyczy profilu. Długi profil stoi w druku na 219–248 mm, dlatego liczy się też wysokość drukarki.

Podzielona część zapisuje się w kawałkach, po jednym pliku na każdy (`…_1_z_2`, `…_2_z_2`).

| Część | Jak się łączy |
|---|---|
| Profil | Śruby M3×10 w grzbietach na górze i na spodzie, do tego klej |
| Panele | Skos 45° sklejany licem na płaskiej szybie |
| Szuflada | Śruby M3×10 w grzbiecie między wieżami |
| Uszczelki paneli | Skos sklejany klejem do TPU albo cyjanoakrylem |
| Rękojeść pałąka | Prosty styk, ściska go pręt gwintowany |

Zacznij od uszczelki ekranu, tabliczki i lewego kawałka przedniego panelu. Spoiny są najsłabszym miejscem szczelności; zanim włożysz elektronikę, sprawdź pustą obudowę suchym papierem w środku.

Ten sam podział włączysz w każdej szerokiej radiostacji: **Dziel szeroką obudowę na kawałki**.

## Czego brakuje

Obudowy wymiennej od dołu (kaseta pod spodem) ani kasety LiFePO4 nie ma: akumulator wsuwa się z tyłu. Nie zaprojektowano osłon w.cz. wewnątrz. Nie badano szczelności, odporności, temperatury ani czasu pracy.

Dane mechaniczne: projekt Joker SDR, SP9DK i SP9LVZ, <https://joker.jrl.pl/>. Prawa do ich plików zostają przy nich; dodatek zawiera tylko wymiary.

# Zakres i ograniczenia wersji 11.0

**11.4:** zamykanie się FreeCAD przy Jokerze naprawiono na podstawie śladu z komputera użytkownika (Flatpak 26.3); w samym Flatpaku poprawki jeszcze nie uruchomiono.

**11.3:** pola druku pochodzą z danych producentów i recenzji. Profilu nie da się podzielić na długość, więc drukarka niższa niż ok. 250 mm nie wydrukuje pełnych Jokerów.

**11.2:** obudowy do Joker SDR nie wydrukowano ani nie złożono. Okno, otwory ekranu i płytek są z plików autorów; obrys i grubość ekranu, wysokości elementów, miejsce na przewody i wszystkie gniazda to założenia, dlatego eksport końcowy czeka na Twoje pomiary. Spoin po podziale na stół 256 mm nie obciążano ani nie sprawdzano wodą. Dzielenie działa tylko w radiostacji i tylko na szerokość. Model w FreeCAD i plik złożenia STEP pokazują części w całości; kawałki są w plikach pojedynczych części.

**10.0:** płaskich radiostacji z akumulatorem nie wydrukowano, nie złożono ani nie obciążono. Stoją tylko na samoprzylepnych nóżkach. Żebra, słupy śrub i wzory są na profilu, a komora i skrzynka mają ścianki gładkie albo z rowkami. Śruby panelu tylnego siedzą za uszczelką, więc do szczelności potrzebne są podkładki gumowe. Program nie liczy, ile ciepła odda radiator.

**9.0:** komory akumulatora ani gotowych obudów z akumulatorem nie wydrukowano, nie złożono i nie obciążono. Komora działa w zwykłym pudełku i od 10.0 w radiostacji. W pudełku wyklucza uszy do ściany oraz nakładki TPU na naroża. Wzory powierzchni kończą się na obudowie, a boki komory mogą być gładkie albo z rowkami. Program nie liczy prądu ani nagrzewania styków i nie zastępuje bezpiecznika. Gotowe obudowy nie mają narysowanych przewodów. Nie sprawdzono FreeCAD 26.3, Windows ani Flatpaka.

**8.1:** przeciąganie gałek i trzymanie wymiarów sprawdzono w FreeCAD 1.1.3 na Linuksie, w oknie na wirtualnym ekranie, z myszą sterowaną przez program. Gałka luzem stoi czołem w tę samą stronę co gałki na obudowie i nie da się jej obrócić. Gałkę, która siedzi na osi, przeciągniesz tylko w widoku 3D; na planszy służy do tego przycisk **Zdejmij**. Przeciąganie nie działa w widoku **Rozłożona**, bo osie nie są tam na swoich miejscach.

**8.0:** obudowy, radiostacje i gałki są takie same jak w 7.0. Nowy panel i dokumentację sprawdzono w FreeCAD 26.3 na Linuksie, w oknie na wirtualnym ekranie; nie sprawdzono ich w FreeCAD 1.1.3, w Windows ani we Flatpaku. Rysunki w dokumentacji pochodzą z modelu CAD i nie są zdjęciami. Widok rozstrzelony w dokumentacji rozsuwa części wzdłuż jednej osi i jest prostszy niż widok **Rozłożona** z panelu.

**7.0:** żadnej gotowej radiostacji, gałki z gumą, obejmy ani pałąka z trzech części nie wydrukowano ani nie złożono; sprawdzono je tylko w programie. Zestawy z wentylatorami nie są szczelne. Wzór na ściance i bieżnik opony są w plikach 3MF i STL, a w STEP te części są gładkie. Czoło, otwór i rozstaw szpilek miernika 64×56 pochodzą z opisów sklepowych, a położenie szpilek w pionie jest założeniem. Zestawy XL i XXL liczą się kilka minut i potrzebują ok. 3 GB wolnej pamięci.

**6.0:** radiostacji, pałąka, rączek ani żadnej gałki z generatora nie wydrukowano. Wytrzymałość rękojeści to prosty rachunek zginania dla trzykrotnej masy, bez zmęczenia, pełzania i temperatury, dlatego przed noszeniem zrób próbę obciążenia. Wymiary kołnierza SO-239, gniazda DC, głośnika Visaton K 50 i enkodera E38S6 pochodzą z kart, pozostałych nowych gniazd i pokręteł to wartości typowe. Szczelności nie badano. Radiostacja nie ma napisów przy gniazdach i gałkach.

**5.0:** obudowy z szufladami nie wydrukowano ani nie złożono. Luzy prowadnic i siła zatrzasku to wartości z rachunku, dlatego zacznij od próbnika prowadnic. Tej obudowy nie da się uszczelnić i nie ma ona faktur.

**4.0:** wymiarów 165 nowych pozycji biblioteki nie zmierzono na płytkach. Źródło każdej liczby widać w zakładce **Element**: „karta katalogowa” to rysunek producenta albo otwarta biblioteka CAD, „szacunek ze zdjęcia” ma dokładność ok. 1 mm, a „założenie” to wymiar typowy. Kopie różnych producentów różnią się o 1–2 mm. Żeber jak w radiatorze nie drukowano; nie chłodzą, bo tworzywo słabo przewodzi ciepło.

**3.0:** nie wykonano wydruków komór ani kompaktowych dekielków. Komora jest oddzielnym dokumentem CAD, bez automatycznego wstawiania na planszę elektroniki, bez potwierdzonego IP, ochrony ogniw i mechanicznej blokady przeciw odwrotnemu włożeniu. Bagnet ma ogranicznik obrotu, nie ma osobnego zatrzasku zabezpieczającego przed samoczynnym obrotem. Faktury na rurze pozostają poza zakresem.

## Czego ta wersja nie robi

| Element | Stan |
|---|---|
| Faktura na zaokrąglonych narożach | Brak. Wzór kończy się przed zaokrągleniem, na płaskiej części ścianki |
| Faktura w pliku STEP | Brak. Relief jest w STL i 3MF, STEP zawiera gładką bryłę |
| Zwrot faktury z Surface Studio | Brak. Surface Studio dostaje niezależną kopię |
| Zawias pokrywy | Brak |
| Uszczelka wargowa i o własnym przekroju | Brak. Są prostokątna, z daszkiem, płaska, okrągła i owalna |
| Nieregularny obrys obudowy | Brak. Obudowa jest prostokątna z zaokrągleniami albo rurowa |
| Faktura na rurze | Brak. Rura jest gładka, a napis leży na płaskim polu |
| Instrukcja PDF | Nie ma jej w tym wydaniu, na prośbę Stefana. Wróci, gdy program będzie zatwierdzony |
| Złącza z dodatku do anten inne niż gwint | Brak. Kołnierz, bagnet i obejmę program odrzuca z wyjaśnieniem |
| Karta podzespołu dla elementów sterujących i dławików | Brak. Kreator i zestaw dla AI robią płytki; pokrętła i przełączniki opisuje pełny plik JSON |
| Główka przycisku przesunięta względem trzpienia | Brak. Przy krawędzi pokrywy zmieści się tylko mniejsza główka; program podaje największą |
| Światło diody w ściance bocznej | Brak. Prześwit, światłowód i okienko działają tylko w pokrywie |
| Koszyk 2×18650 szeregowy | Brak. Podwójny jest równoległy, bo ładowarka TP4056 obsługuje jedno ogniwo |
| Uszczelka ze sznura | Brak, zgodnie z decyzją. Obliczenia są w `pomysly/USZCZELKA_ZE_SZNURA.md` |
| Płytka ochronna do ogniwa w bibliotece | Brak wymiarów. Wstaw „Płytkę własną” i wpisz je |
| Uchwyty na przewody | Brak. Trasa, długość, łuki i kolizje są liczone |
| Więcej niż 10 szuflad i dwie szuflady obok siebie | Brak. Szuflady stoją jedna nad drugą |
| Szuflady: złącza patrzące w górę albo w dół | Brak miejsca na wtyczkę między piętrami. Dotyczy np. DISCO i TFT 5″ HDMI; program ostrzega |
| Automatyczne piętrowanie na półkach w pudełku | Brak. Płytki na piętrach ustawia kształt **Szuflady**, a w pudełku półkę wybierasz ręcznie |
| Obliczenia cieplne | Brak. Cel „Lepsze chłodzenie” tylko zwiększa odstępy i odsuwa elementy spod innych |
| Obliczenia wytrzymałościowe | Tylko rękojeść pałąka radiostacji, w przybliżeniu. Reszta to sprawdzone rozwiązania konstrukcyjne bez obliczeń nośności |
| Wzór na panelach i na spodzie radiostacji | Brak. Panele leżą w druku licem na stole, a na spodzie stoją nóżki |
| Skala na gałkach i obejmach w innym kolorze | Brak osobnej części. Wgłębione cyfry wypełnia się farbą |
| Radiostacja: gniazdo USB płytki z ekranem na przednim panelu | Brak wyjścia. Gniazdo zostaje w środku; USB wyprowadź na panel gniazdem z biblioteki |

## Co działa z zastrzeżeniem

- **Klapka przycisku z TPU** ma błonę 0,6 mm i promień dobrany z rachunku dla TPU 95A, a nie z próby. Trzpień dłuższy niż ok. 18 mm (przy dwóch przyciskach obok siebie) może się wyginać; program ostrzega.
- **Zdjęcie w kreatorze** daje położenia z dokładnością ok. 0,3–0,5 mm, jeśli zrobiono je prosto i z daleka. Dlatego takie wymiary mają źródło „zdjęcie”.
- **Rura z gwintowanymi dekielkami** liczy się ok. 20 s.
- **Porównanie z wydrukiem** patrzy na kształt części. Zmiany materiału, dyszy ani ustawień slicera nie zna.

- **Mankiet na wtyczkę USB** dobrano do największej wtyczki z normy. Mniejsza wtyczka będzie w nim luźniejsza: zmniejsz **Obcisk** albo grubość dopiero po przymierzeniu.
- **Kontrola użyteczności** zna typowy trzon wkrętaka Ø4 mm, klucz z karty dławika i zgięcie przewodu o promieniu trzech średnic. Nie zna Twoich narzędzi.
- **Elementy sterujące** (enkoder, potencjometr, przyciski, przełączniki, dioda, światłowód) mają wymiary założone, nie zmierzone. Popraw je przed drukiem.
- **Limit trójkątów** rozrzedza siatkę tylko do kroku 0,4 mm. Bardzo duża ścianka może go przekroczyć i program o tym powie. W wersji 0.2.0 obudowa 200 × 150 × 60 mm z pięcioma fakturami i podniesionym limitem liczyła się ok. 95 s i zajęła ok. 0,9 GB pamięci.
- **Budowa brył** trwa kilka sekund, z fakturami kilkanaście. Pasek pokazuje postęp, a **Przerwij** działa między krokami, więc reakcja może się opóźnić o czas jednego kroku.
- **Układ automatyczny** daje dobre propozycje, ale nie dowodzi, że są najlepsze. W losowej próbie wszystkie 120 zestawów po 3–7 podzespołów dostały układ bez błędów, ale to nie gwarancja dla każdego.
- **Kontrola na planszy** używa prostopadłościanów. Dokładne przenikanie części liczone jest przy przeliczaniu brył.
- **Płytki obrócone o dowolny kąt** ustawisz ręcznie. Automat używa tylko 0, 90, 180 i 270°.
- **Siła docisku i ugięcie pokrywy** to szacunki rzędu wielkości.
- **3MF** zapisuje każdą część osobno, bez kolorów i ustawień druku.
- **Wzory porównano z Surface Studio 1.0.1-beta.4.** Plaster miodu ma tę samą sieć, a splot ten sam przeplot 2/2. Skóra i ziarno są tu dokładniejsze i wyglądają inaczej niż tam.
- **Ramka szybki jest wysoka**, ok. 8 mm nad pokrywą albo 10 mm z podestem, bo ma schować wkręt długości 10 mm. Z krótszym wkrętem program sam ją obniży.
- **Ramka zasłania ekran przy patrzeniu z dużego ukosu.** Jej okno rozchyla się ku górze, ale pełnego kąta nie zachowuje.
- **Płytki z bazy** mają część wymiarów ze zdjęć. Rozstaw otworów uznano za przyjęty, reszta czeka na potwierdzenie.

## Czego nie sprawdzono

- **Niczego z wersji 1.0 ani 2.0 nie drukowano.** Dotyczy to całej rury (gwint dekielków, szyny, szuflada, uchwyty), klapek TPU, gniazd N, BNC, GX i M, uszczelek w pokrywie, gniazda anteny i dławików metrycznych.
- Kreatora ze zdjęciem nie sprawdzono na zdjęciu z telefonu Stefana, tylko na zdjęciach z biblioteki sztucznie wykrzywionych.
- Pliku złącza nie wymieniono z działającym dodatkiem do anten. Format i wzory odtworzono z jego kodu z rozmowy, w której powstawał.
- Zestawu dla AI nie wypróbowano na różnych modelach.
- Gwint gniazda porównano cyfrowo z siatką anteny Stefana: luz na promieniu wynosi 0,28–0,35 mm. Antena z drukarki ma 20,5 mm zamiast 20,65 mm, więc prawdziwy luz będzie większy. Zacznij od próbnika.
- Dławiki metryczne mają wymiary z kart LAPP SKINTOP ST-M. Inny producent może mieć inny klucz i dłuższy gwint.

- Wydrukowano i złożono jeden odbiornik, z wcześniejszej wersji dodatku. Poprawek z 0.6.0 (uszczelka SMA, wyższe gniazdo USB, grubsze uszczelki) jeszcze nie wydrukowano.
- Wymiary kołnierza i gwintu SMA na płytce RTK pochodzą ze zdjęcia. Przed drukiem korpusu wydrukuj wycinek ścianki i załóż na niego płytkę z pierścieniem.
- Średnice kołnierzy N, BNC, GX i M8–M16 to wartości typowe. Zmierz swoje gniazdo.
- Nie wiadomo, jak Twoja drukarka odda najdrobniejsze wzory. Do tego służy wieża faktur.
- Otwór 2,7 mm pod M3×10 bez wkładki to przeliczenie z Twojej praktyki z Ø2, a nie pomiar.
- Szczelności nie badano. Projekt nie ma stopnia IP. Dotyczy to uszczelki, ramki szybki i dławika.
- Dławik PG11 wkręca się w wydruk (zdjęcia pierwszego odbiornika). Pozostałych rozmiarów PG ani żadnego metrycznego nie próbowano.
- Drukowanych przycisków nie sprawdzono na prawdziwym mikroprzycisku. Skok 0,25 mm to wartość typowa.
- Świateł diod nie sprawdzono na wydruku: ani jasności, ani tego, czy kolory się nie mieszają. Grubość 0,6 mm to punkt startowy do próbnika.
- Koszyka 18650 nie wydrukowano. Siła docisku pianki i wysokość sprężyny na blaszkach są nieznane.
- Ładowarki TP4056 i przetwornic nie sprawdzano elektrycznie. Ustawienie zworek podano według nadruku, dlatego zawsze zmierz wyjście.
- Kontrola napięcia porównuje tylko dwa końce przewodu narysowanego wprost od wyjścia przetwornicy do wejścia płytki. Nie zna prądu, spadków ani połączeń przez przełącznik.
- Otworów USB nie sprawdzono z prawdziwą wtyczką. Do tego służy próbnik z wycinkiem ścianki.
- Szybka z butelki z przetłoczeniem nie przylegała do uszczelki 1,6 mm. Grubszej uszczelki z gładkim kawałkiem PET jeszcze nie próbowano.
- Dodatku nie uruchamiano w prawdziwym Flatpaku, AppImage, Linux Mint ani Windows.
- Wpływu obudowy na zasięg WiFi i odbiór GNSS nie mierzono.

# Stan projektu — Generator Pudełek 11.5

## 11.5 — 2.01.2027

- `dokumentacja_wspolna.py` pomija zespoły bez brył (zmiana także we wzorze w SQ2KRR/standard), a `interfejs/dokumentacja_obudowy.py` bierze rozsunięcie z `Widok3D`.
- Filtry zdarzeń w `wyglad.py` i `panel_wspolny.py` nie wchodzą same w siebie (zmiana także we wzorach).

## 11.4 — 2.01.2027

- `dokument/obiekty.py`: pusta lista w `DiffuseColor` przerywa FreeCAD z Flatpaka (SIGABRT); `pokoloruj_element` ustawia kolory tylko, gdy jest ich tyle co ścian.

## 11.3 — 2.01.2027

- `rdzen/drukarka.py`: lista drukarek, pole druku, opis podziału i uwagi. `rdzen/dzielenie.py` nie ma już stałego stołu; `wym.spoiny` to krotka cięć profilu.
- `dokument/dziennik.py`: ślad kroków na dysku, usuwany po zwykłym końcu liczenia.
- `bryly/zespol.py`: kontrola zderzeń i części dodatkowe są generatorami, żeby okno odświeżało się częściej.
- Otwarte: połączenie z 10.1 (EU1KY), tłumaczenia de i fr.

## 11.2 — 2.01.2027

**Joker 1,14 cala, Mini i Mikro: niewydrukowane, sprawdzone tylko w programie.** Ponad 560 połączeń nowych opcji dostało w planie układ bez błędów i ostrzeżeń. Wymiary płytek Mini, Mikro i WROOM są założeniem.

## 11.1 — 2.01.2027

**Joker z ekranami 5, 4,3 i 1,9 cala oraz z dwoma małymi: niewydrukowane, sprawdzone tylko w programie.** W FreeCAD 1.1.3 na Linuksie zbudowano wszystkie nowe zestawy bez błędów, a 473 połączenia opcji dostały układ bez błędów i ostrzeżeń o ugięciu.

**Przed publikacją:** połączyć z 10.1 (analizator EU1KY) i dodać niemiecki oraz francuski; wymaga tego konstytucja.

## 11.0 — 2.01.2027

**Obudowa do Joker SDR: niewydrukowana i niezłożona, sprawdzona tylko w programie.**

**Co sprawdzono.** W FreeCAD 1.1.3 na Linuksie zbudowano cztery zestawy. Każda część i każdy kawałek po podziale to jedna poprawna bryła, mieści się na stole 256 mm, a sztywne części się nie przenikają. Siatki ze wzorem są po cięciu zamknięte. 269 połączeń opcji, w większości losowych, dostało układ bez błędów i ostrzeżeń. Cztery zestawy wyeksportowano z paczki do 3MF i STEP; wszystkie siatki są zamknięte. Rozstaw otworów płytek i ekranu oraz okno zgadzają się z plikami autorów. W oknie na wirtualnym ekranie, po polsku, angielsku i rosyjsku, sprawdzono okno wyboru, planszę i przeliczenie.

**Czego nie sprawdzono:** wydruku, sklejania i wytrzymałości spoin, dotyku przy uszczelce, prawdziwego ekranu i płytek, szczelności, chłodzenia, zakłóceń, FreeCAD 26.3, Windows ani Flatpaka.

**Do zmierzenia przed drukiem:** moduł ekranu 7 cali, wysokość wież, wtyki SMA, enkoder i gniazda.

## 10.0 — 1.01.2027

**Płaskie radiostacje z akumulatorem: niewydrukowane i niezłożone, sprawdzone tylko w programie.**

**Co sprawdzono.** W FreeCAD 1.1.3 na Linuksie: trzy gotowe zestawy i radiostacja z akumulatorem po prawej. Akumulator wyjeżdża w bok w 12 położeniach i nie zawadza o pałąk ani pokrętła. Komora i skrzynka leżą w jednej płaszczyźnie z profilem. Śruby trafiają w pełny materiał, okna na przewody są wolne, a każda część to jedna poprawna bryła i mieści się na stole 256 mm. W planie sprawdzono wszystkie trzy akumulatory z obu stron. W oknie na wirtualnym ekranie, po polsku i rosyjsku, przeklikano listę, panel, przeliczenie, dokumentację i eksport.

**Czego nie sprawdzono:** wydruku, pasowania z prawdziwym akumulatorem, równowagi na nóżkach i na pałąku, chłodzenia, szczelności, FreeCAD 26.3, Windows, Flatpaka ani ciemnego wyglądu.

**Do pilnowania:** profil ma w druku 252 mm szerokości, więc na stole 256 mm nie zostaje miejsca na szerokie obrzeże.

## 9.0 — 1.01.2027

**Komora akumulatora i trzy gotowe obudowy: niewydrukowane i niezłożone, sprawdzone tylko w programie.**

**Co sprawdzono.** W FreeCAD 1.1.3 na Linuksie, dla trzech akumulatorów: akumulator przechodzi całą drogę wsuwania w 12 położeniach, wysunięty ząb go trzyma, zamek nie przebija płyty, kaseta schodzi w komorę, a wsuwki i klamra wchodzą w kasetę. Każda część to jedna poprawna bryła. Każdy akumulator ustawiono z czterech stron. W oknie na wirtualnym ekranie, po polsku, angielsku i rosyjsku, przeklikano panel, listę gotowych obudów, przeliczenie, dokumentację i eksport 3MF.

**Skąd kształt.** Szyny, kaseta i klamra pochodzą z dodatku AkuZłącza 0.4, który też nie był drukowany. Główne wymiary szyny Parkside zmierzono suwmiarką. W DeWalcie cztery wymiary szyny (A, B, C, D), a w obu systemach część wymiarów korpusu, to szacunek. Dlatego tył prawdziwego akumulatora może wystawać albo chować się o 1–2 mm.

**Czego nie sprawdzono:** wydruku, pasowania z prawdziwym akumulatorem, dojścia palcem do przycisku zwalniającego, wytrzymałości, szczelności, prądu i nagrzewania styków, FreeCAD 26.3, Windows ani Flatpaka.

**Następne:** akumulator Parkside X12V. Ma trzon zamiast szyny, a położenie jego haczyków trzeba jeszcze zmierzyć.

## 8.1 — 1.01.2027

Gałka z generatora jest częścią projektu, a wielkość obudowy idzie za zawartością albo za liczbą wpisaną w milimetrach.

**Gałki.** W pudełku, rurze, szufladach i radiostacji gałkę przesunięto w obliczeniach po całej okolicy obudowy i nigdzie w nią nie weszła. Dla każdego kształtu i dla samej gałki zbudowano bryły i wyeksportowano 3MF: części są osobne, a siatki zamknięte. W oknie FreeCAD 1.1.3 na wirtualnym ekranie sprawdzono, po polsku, angielsku i rosyjsku, przeciąganie na oś na planszy i na modelu, przekładanie, zdejmowanie i cofanie.

**Wielkość.** Na wszystkich 18 gotowych radiostacjach sprawdzono: dodanie głośnika 77 mm z przodu, ponowne rozłożenie, usunięcie głośnika i połowy elementów oraz szerokość trzymaną na 260 mm. Głośnik za każdym razem został z przodu, a kontrola nie zgłosiła błędów.

**Bez zmian.** Porównawcze zestawy pudełek, rur i obudów z szufladami mają te same objętości części co w 8.0, a 18 gotowych radiostacji ten sam układ i wymiary. Testy: 112, z czego 8 w oknie FreeCAD.

Nie sprawdzono: wydruku, FreeCAD 26.3, prawdziwej myszy i karty graficznej Stefana, Windows ani Flatpaka.

## 8.0 — 1.01.2027

Obudowy, radiostacje, gałki i format projektu są takie same jak w 7.0. Zmienił się panel boczny i doszła dokumentacja obudowy we wspólnym układzie dodatków SQ2KRR.

Zmiany przygotowano na 6.0 i przeniesiono na 7.0; kolizja była jedna, w imporcie `panel_prosty.py`. W FreeCAD 26.3 na Linuksie, w oknie na wirtualnym ekranie, przeszedł `testy/test_panel_i_dokumentacja.py`: przełącznik trybu, numeracja kroków, opisy wszystkich kontrolek w obu trybach, rysunki kształtów i profili, kolejność przycisków oraz dokument dla szablonu „ESP32 z akumulatorem 18650” z zapisem do PDF. Pozostałe testy z 7.0 powtórzono bez okna.

Nie sprawdzono: FreeCAD 1.1.3, Windows, Flatpak. Dokumentacji nie zbudowano dla gotowych radiostacji XL i XXL. Niczego nie wydrukowano.

## 7.0 — 1.01.2027

**Gotowe radiostacje, gałki z gumą, obejmy i pałąk z trzech części: niewydrukowane i niezłożone, sprawdzone tylko w programie.** W FreeCAD 1.1.3 na Linuksie zbudowano wszystkie 18 gotowych radiostacji. Każda część to poprawna bryła, żadne dwie się nie przenikają, a siatki ścianek ze wzorem są zamknięte. Zbudowano też 22 gotowe gałki, 14 bieżników, cztery rodzaje obejm, pałąk w pięciu wariantach i radiostacje z głośnikiem na boku.

Każdy z 215 podzespołów o znanych wymiarach program ustawił w radiostacji bez błędów w sześciu profilach, a wszystkie 812 losowych zestawów po 5–14 podzespołów dostały układ bez błędów. Listę radiostacji, planszę, widoki 3D, rysunek PDF i generator gałek sprawdzono w oknie programu po polsku, angielsku i rosyjsku, w jasnym i ciemnym wyglądzie. 68 pudełek, 12 rur i 9 obudów z szufladami ma te same objętości części co w 6.0. Z 18 projektów radiostacji zapisanych w 6.0 piętnaście ma w 7.0 te same wymiary, a trzy z głośnikiem na górze są o 1,5 mm głębsze.

Nie sprawdzono: wydruku, nośności pałąka i rączek, szczelności, dopasowania gumy do gałek i gałek do osi, prawdziwego miernika i klawiatury, Windows ani FreeCAD 26.3. Zanim podniesiesz radiostację za pałąk albo rączkę, obciąż je na próbę.

## 6.0 — 31.12.2026

**Radiostacja, pałąk, rączki i gałki: niewydrukowane, sprawdzone tylko w programie.** W FreeCAD 1.1.3 na Linuksie zbudowano osiem wariantów radiostacji: z pałąkiem, kabłąkiem, składaną podpórką, nóżkami, żebrami radiatora i bez uszczelnienia. Każda część to jedna poprawna bryła i żadne się nie przenikają. Każdy z 213 podzespołów o znanych wymiarach program ustawił w radiostacji bez błędów w sześciu profilach, a z 1467 losowych zestawów po 5–14 podzespołów wszystkie dostały układ bez błędów. Zbudowano wszystkie 12 wzorów gałek i próbnik zębów pałąka. Panel, planszę, kreator, generator gałek, eksport i ponowne otwarcie projektu sprawdzono w oknie programu po polsku; panel i planszę także po angielsku i rosyjsku, w jasnym i ciemnym wyglądzie. 68 pudełek, 12 rur i 9 obudów z szufladami ma te same objętości części co w 5.0.

Nie sprawdzono: wydruku, nośności pałąka i rączek, szczelności, dopasowania gałek do prawdziwych osi, Windows ani FreeCAD 26.3. Zanim podniesiesz radiostację za pałąk, obciąż go na próbę.

## 5.0 — 31.12.2026

**Obudowa z szufladami: niezłożona, sprawdzona tylko w programie.** W FreeCAD 1.1.3 na Linuksie zbudowano 22 różne obudowy, od jednej do dziesięciu szuflad, w tym 12 z jedną wspólną pokrywą: każda część to jedna poprawna bryła i żadne się nie przenikają. Każdy podzespół z biblioteki ustawiono osobno w szufladzie; program ułożył wszystkie, a przy kilku zgłasza ostrzeżenia. Panel, planszę, kreator, przekrój, eksport i ponowne otwarcie projektu sprawdzono w oknie programu po polsku; panel i eksport także po angielsku i rosyjsku. 66 pudełek i 12 rur ma te same objętości części co w 4.0.

Nie sprawdzono: wydruku, luzów prowadnic, siły zatrzasku w osobnych czołach, Windows ani FreeCAD 26.3. Przed obudową wydrukuj próbnik prowadnic.

## 4.0 — 31.12.2026

Sprawdzono w FreeCAD 1.1.3 na Linuksie: dla każdej ze 165 nowych pozycji program ułożył obudowę i zbudował poprawne bryły korpusu i pokrywy bez przenikania z podzespołem. 68 obudów z podzespołami z 3.6 ma te same objętości części co wcześniej. Żebra zbudowano w sześciu układach, a panel obejrzano w oknie programu po polsku i rosyjsku.

Nie sprawdzono: wydruku, Windows, FreeCAD 26.3 ani wymiarów na prawdziwych płytkach. Większość wymiarów to dane katalogowe, odczyty ze zdjęć albo wartości typowe, dlatego program prosi o ich potwierdzenie przed eksportem końcowym.

## 3.3 — 30.12.2026

Interfejs w trzech językach. Sprawdzono w FreeCAD 26.3: 47 zestawów brył ma te same wymiary i objętości co w 3.2, a okna po angielsku i rosyjsku nie pokazują polskich tekstów. Nie sprawdzono wydruku ani Windows.

## Poprawka 3.1 — 29.12.2026

Panel ustawień otwiera się w czytelnym rozmiarze i zachowuje poprawkę katalogu NodeMCU z 3.0. Silnik geometryczny bez zmian. Test Qt poza FreeCAD; brak pełnej próby GUI w FreeCAD 1.1.

27.12.2026: użytkownik potwierdził poprawne uruchomienie po instalacji w Linux Mint / FreeCAD Flatpak. Opublikowano wariant przygotowany przez skrypt paczki publicznej, bez prywatnych zdjęć i projektów TRAWIATOR. Instrukcja PDF wariantu publicznego nie była zawarta w dostarczonym ZIP; dostępna jest aktualna dokumentacja Markdown. Testów brył, GUI, szczelności i Windows nie powtarzano w trakcie tej publikacji.

[Ograniczenia](GeneratorPudelek/dokumentacja/OGRANICZENIA.md) · [Dokumentacja techniczna](GeneratorPudelek/dokumentacja/DOKUMENTACJA_TECHNICZNA.md) · [Poprzedni stan projektu](https://github.com/SQ2KRR/GeneratorPudelek/blob/14b0772a6911525732ed8f36fd8baec3a7f81ce6/STAN_PROJEKTU.md)

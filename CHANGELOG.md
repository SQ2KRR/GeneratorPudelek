# Historia zmian

## 11.5 — 2.01.2027

- **Dokumentacja obudów Jokera działa.** Zatrzymywała się na błędzie „Cannot determine diagonal length of invalid bounding box”, bo tabliczka na logo nie ma w podglądzie własnej bryły.
- **Czytelniejszy widok rozstrzelony w dokumentacji:** części rozsuwają się tak jak w widoku **Rozłożona**, zamiast w jednym długim rzędzie.
- Dwa takie same gniazda mają w wykazie dobrą nazwę. Wcześniej drugie „Jack 3,5” nazywało się „Jack 3,001”.
- Zamknięcie dokumentu z obudową nie zgłasza już błędów.

## 11.4 — 2.01.2027

- **Naprawione zamykanie się FreeCAD przy obudowach Jokera.** Tabliczka na logo nie ma w podglądzie własnej bryły i dostawała pustą listę kolorów. FreeCAD 26.3 z Flatpaka kończył wtedy pracę bez ostrzeżenia. Inne obudowy tego elementu nie używały.
- Akumulator Parkside w podglądzie ma teraz kolor na każdej ścianie.
- Ślad po awarii działa także we Flatpaku i zamiast kilkuset podobnych wierszy pokazuje ostatni.

## 11.3 — 2.01.2027

- **Twoja drukarka:** w oknie Jokera i w ustawieniach radiostacji wybierasz drukarkę albo wpisujesz własne pole druku. Od niego zależy, czy części idą w całości, w dwóch czy w trzech kawałkach. Wybór zostaje na następne projekty.
- Gdy czegoś nie da się podzielić albo profil jest za wysoki, program mówi to przed liczeniem. Raport z eksportu podaje wymiary każdego pliku i czy mieści się na stole.
- **Krótsze przestoje przy przeliczaniu:** kontrola zderzeń zatrzymywała okno na ok. 30 sekund, a system mógł uznać FreeCAD za zawieszony. Teraz okno odświeża się po każdej sprawdzonej parze części.
- **Ślad po awarii:** gdy FreeCAD zamknie się w trakcie liczenia, przy następnym uruchomieniu panel pokaże ostatni krok, przywróci projekt i skopiuje opis do zgłoszenia. Projekt można też przywrócić bez wzorów ścianek.
- Niczego nie wydrukowano.

## 11.2 — 2.01.2027

- **Joker na oba małe ekrany:** 1,9 cala z płytką LILYGO albo z modułem WROOM oraz 1,14 cala. Ekranu 1,14 cala program autorów nie obsługuje, więc jest tylko do własnego oprogramowania.
- **Sześć albo dziewięć przycisków** przy małym ekranie.
- **Joker Mini i Mikro:** dwie małe obudowy na dwie płytki, w jednym kawałku druku. Autorzy nie podają wymiarów tych płytek, więc są założone; po wpisaniu swoich obudowa się dopasuje.
- Zestaw z dwoma ekranami naraz zniknął z obrazków. Układ został na liście ekranów jako propozycja.
- Niczego nie wydrukowano.

## 11.1 — 2.01.2027

- **Joker z każdym ekranem:** oprócz 7 cali także 5 i 4,3 cala z dotykiem oraz 1,9 cala z pierwszej wersji, z dziewięcioma przyciskami jak na panelu autorów. Jest też propozycja z dwoma małymi ekranami i rzędem ośmiu przycisków.
- **Cztery nowe zestawy**, razem osiem. Z mniejszym ekranem korpus ma 124 mm wysokości zamiast 144 mm.
- **Bez rączki na górze.** Joker z dużym głośnikiem i zestaw Retro mają teraz obracany pałąk. Starszy projekt z taką rączką otworzy się bez zmian.
- Poprawka: skośna spoina dzielonego frontu mogła odciąć końce słupków ekranu. Omija je teraz także w innych szerokich radiostacjach.
- Nowe elementy w bibliotece: ekrany Jokera 5 i 4,3 cala oraz płytka Display z ekranem 1,9 cala.
- Nowy wspólny moduł języka, przygotowany na niemiecki i francuski. Tłumaczeń na te języki jeszcze nie ma, więc nie widać ich w menu.
- Nowych zestawów nie wydrukowano.

## 11.0 — 2.01.2027

- **Obudowa do Joker SDR**, polskiego transceivera SP9DK i SP9LVZ z ekranem 7 cali. Pod przyciskiem **Joker SDR** są cztery zestawy i osiem wyborów: zasilanie, głośnik, ścianki, ochrona przodu, uchwyt, liczba płytek, słupki i kolory. Opis: [Joker SDR](GeneratorPudelek/dokumentacja/JOKER_SDR.md).
- **Płasko i szeroko:** głośnik 77 albo 102 mm z lewej strony ekranu, gałka z prawej, korpus 144 mm wysokości razem z kołnierzami. Jest też wersja wąska na jeden kawałek druku.
- **Dzielenie na stół 256 mm.** Profil i szufladę skręcasz śrubami M3×10 w grzbiecie, a panele kleisz na skos. Działa też w biurkowej, XL i XXL, po zaznaczeniu **Dziel szeroką obudowę na stół 256 mm**.
- **Tabliczka na logo:** osobna część na dowolnej ściance, z napisem albo gładka. Nie przebija obudowy.
- **Ekran dotykowy bez szybki:** uszczelka TPU leży wprost na szkle, a brzeg okna jest ścięty.
- **Płytki na metalowych słupkach:** nowe mocowanie śrubami od spodu, a w bibliotece wieże z 1–4 płytek Jokera.
- Głośniki 92 i 102 mm oraz przelotowe gniazdo USB Ø22 w bibliotece. Nowy zestaw kolorów: czarny z fioletem.
- Poprawka: radiostacja z gładkim kołnierzem i wybranymi żebrami wychodziła bez żeber.
- Poprawka: cztery nóżki i podkładki szerokiej obudowy zapisywały się rozrzucone dalej, niż sięga stół.
- Projektu zapisanego w 11.0 starsza wersja nie otworzy. Niczego nie wydrukowano.

## 10.0 — 1.01.2027

- **Płaskie radiostacje z akumulatorem w tylnym narożu**, według odręcznego szkicu. Akumulator leży na boku i kończy się równo z bokiem, górą i tyłem. Obok stoi skrzynka tylna na gniazda i radiator, o tym samym obrysie.
- **Trzy gotowe zestawy:** Płaska (głośnik, duża gałka i ekran w jednym rzędzie, Parkside PAP 20 B3), Płaska terenowa (PAP 204 A1) i Płaski zasilacz (DeWalt DCB182). Są pod przyciskami **Z akumulatorem** i **Gotowe radiostacje**.
- Akumulator dołożysz też do każdej innej radiostacji w kroku **Akumulator z tyłu**. Wsuwa się go z lewej albo z prawej.
- Nowy element w bibliotece: aluminiowy radiator żebrowany 40–80 mm, przykręcany do panelu tylnego.
- Radiostacja z akumulatorem stoi na samoprzylepnych nóżkach; tylna para jest pod akumulatorem i skrzynką.
- Poprawka: lista odmian elementu nie miała podpowiedzi.
- Pudełka z 9.0 i radiostacje bez akumulatora się nie zmieniły. Projektu zapisanego w 10.0 starsza wersja nie otworzy.

## 9.0 — 1.01.2027

- **Akumulator od elektronarzędzi na plecach pudełka.** W kroku **Akumulator z tyłu** wybierasz DeWalt DCB182, Parkside PAP 20 B3 albo PAP 204 A1. Program dodaje pod dnem drukowaną komorę o tym samym obrysie co obudowa, a akumulator kończy się równo ze ścianką. Obudowa sama dopasowuje długość i szerokość, a akumulator wypada na jej środku.
- Akumulator wsuwasz od tyłu, od przodu albo z boku. Boki komory są gładkie albo z rowkami. W obudowie terenowej komora jest zlicowana ze słupami śrub.
- **Trzy gotowe obudowy z akumulatorem**, razem z wyposażeniem: sterownik z DeWaltem, zasilacz przenośny X20V i szczelna terenowa X20V. Są pod przyciskiem **Z akumulatorem** na górze panelu.
- Komora ma wymienną kasetę na dwie wsuwki 6,3 mm, klamrę, dwie uszczelki TPU, ślepy zamek na ząb akumulatora i wycięcia na palce. Trzymają ją śruby M3×10 wkręcane od środka obudowy.
- W wykazie są śruby, wsuwki, bezpiecznik i odcięcie napięcia, a w kolejności montażu sprawdzenie biegunów.
- Poprawka: w FreeCAD 1.1 otwarcie okna **Dokumentacja…** zamykało cały program.
- Poprawka: po angielsku i rosyjsku dławik w ściance bywał zgłaszany jako zderzenie z własną tuleją.
- Pozostałe obudowy się nie zmieniły. Projektu zapisanego w 9.0 starsza wersja nie otworzy.

## 8.1 — 1.01.2027

- **Gałka jest zawsze osobną częścią.** Dotąd gałka z generatora trafiała do dokumentu poza projektem: nie było jej na planszy, a w modelu stała w narożniku i przenikała obudowę. Teraz stoi obok obudowy i jest na planszy, w modelu, w wykazie części, w dokumentacji i w eksporcie.
- **Przeciąganie na oś.** Złap gałkę myszą na planszy albo w widoku 3D. Blisko osi enkodera, potencjometru albo przełącznika sama na nią wskoczy, a otwór dopasuje się do osi. Tak samo zdejmiesz ją z osi i przełożysz na inną. Gałka z generatora, która siedziała tam wcześniej, staje luzem obok.
- **Sama gałka bez pudełka.** W pustym projekcie powstaje tylko gałka. Obudowa dochodzi z pierwszym podzespołem albo przyciskiem **Dodaj obudowę**.
- **Głośnik z przodu zostaje z przodu.** **Rozłóż wszystko od nowa** nie przenosi już elementów na inne ścianki. Gdy większy głośnik się nie mieści, powiększa się obudowa.
- **Obudowa sama rośnie i maleje z zawartością**, także w gotowych radiostacjach. Po usunięciu elementu robi się mniejsza.
- **Wielkość w milimetrach.** W sekcji **Wielkość obudowy** wpisujesz prawdziwy wymiar z zewnątrz, a program się go trzyma, dopóki nie odznaczysz **Trzymaj**. Gdy zawartość się nie mieści, obudowa jest większa i program o tym mówi. Działa w pudełku, rurze, szufladach i radiostacji.
- Wąska radiostacja układa się w jednej kolumnie, zamiast rosnąć w wysoką wieżę.
- Zmiana kształtu z rury na szuflady albo radiostację układa elementy od nowa. Wcześniej zostawały w jednym rzędzie i wychodziła obudowa na metr.
- Kontrola zgłasza błąd, gdy gałka jednego elementu zahacza o sąsiedni.
- Plansza sama pokazuje całą obudowę, gdy ta urośnie poza ekran.
- Poprawki wyglądu: kafle biblioteki miały ucięty prawy brzeg, a po rosyjsku ucinało nazwę radiostacji przy wyborze kształtu.
- Gałka wstawiona w 8.0 i starszych została w dokumencie FreeCAD jako zwykłe bryły. Usuń ją z drzewa i postaw na planszy jeszcze raz.
- Projekty z 8.0 otwierają się bez zmian. Projekt z 8.1 otworzy się w 8.0, ale bez gałek luzem i bez trzymanych wymiarów.
- Niczego nie wydrukowano; sprawdzono tylko w programie.

## 8.0 — 1.01.2027

Numer 8.0, bo zmienia się obsługa panelu i dochodzi dokumentacja obudowy. Obudowy, radiostacje, gałki i format projektu są takie same jak w 7.0.

- **Panel jak w pozostałych dodatkach.** Przełącznik **Prosty | Zaawansowany** wygląda i działa tak samo jak wszędzie, a kroki trybu prostego mają numery. Żadna opcja nie zniknęła.
- **Wybór z rysunkami.** Kształt obudowy (pudełko, rura, szuflady, radiostacja) i profil mają przy nazwie rysunek. Przekrój profilu jest liczony z tych samych liczb co bryła.
- **Co robi to ustawienie?** Pasek nad przyciskami opisuje pole, na którym stoi mysz albo kursor. Działa także przy wyłączonych dymkach i daje się zwinąć.
- **Dokumentacja…** Nowy przycisk pod **Przelicz bryły** składa opis obudowy: rysunek złożeniowy z numerami części, widok rozstrzelony, wnętrze w przekroju, wykaz części z materiałami, kolejność montażu, wkręty do kupienia i uwagi kontroli. Zapiszesz ją w PDF albo w jednym pliku HTML. **Rysunek…** z 7.0, czyli arkusz A3 albo A4 z rzutami i wymiarami, zostaje i otwiera się także z okna dokumentacji.
- **Przelicz bryły** stoi pierwszy i ma całą szerokość panelu, a **Anuluj zmiany**, **Eksport…** i **Dokumentacja…** są pod nim.
- Sprawdzono w FreeCAD 26.3 pod Linuksem, w oknie na wirtualnym ekranie. Nie sprawdzono w Windows, we Flatpaku ani w starszych wersjach FreeCAD. Niczego nie wydrukowano.

## 7.0 — 1.01.2027

- **Gotowe radiostacje z listy.** 18 zestawów z obrazkami, od przenośnej po XXL, razem z wyposażeniem. Cztery mają nowe style: nowoczesna, retro, wojskowa i biurkowa. Po wybraniu zmienisz w nich wszystko, a ścianki wybierasz osobno: gładkie, z żebrami albo ze wzorem.
- **Radiostacja szczelna bez żeber.** Na ściankach są wzory jak na pudełkach, a śruby siedzą w gładkim kołnierzu zamiast w uszach. Doszły trzy wzory: kostka terenowa, jodełka i ukośne żebra.
- **Głośnik z przodu i do czterech wentylatorów 12 V z tyłu**, od 30 do 120 mm. Do wyboru jest sześć rodzajów otworów i dwie oprawy, które drukujesz w dowolnym kolorze.
- **Gałki z gumą.** 14 bieżników na dużych i małych gałkach, regulowana grubość gumy, obejma na panelu ze skalą albo świecącymi łukami, gałki na diodę 3 mm. Gotowych gałek jest teraz 22.
- **Łatwiej je znaleźć:** na górze panelu są przyciski **Gotowe radiostacje** i **Gałki i pokrętła**, a na pasku FreeCAD ich ikony.
- **Widoki jednym kliknięciem:** Złożona, Wnętrze z przezroczystą skorupą, Rozłożona i Przecięta.
- **Rysunek złożeniowy** do PDF: rozłożona obudowa z numerami i listą części, rzuty z wymiarami, zakupy i kolejność montażu.
- **Pałąk szerszy niż stół 256 mm** program dzieli na dwa ramiona i rękojeść, skręcane prętem gwintowanym. W 6.0 był zawsze w jednym kawałku.
- Nowe części radiostacji: rączka na górze z owijką TPU, osłony po bokach panelu i tłoczenia ścianek.
- Panele radiostacji układają się same po każdej zmianie, dopóki czegoś nie przesuniesz ręcznie.
- Sześć zestawów kolorów w widoku 3D.
- Biblioteka: miernik wskazówkowy 64×56, klawiatura membranowa 4×4 oraz wentylatory 92 i 120 mm. Razem 217 pozycji.
- Poprawki w radiostacji: nowy element staje w wolnym miejscu, a nie na innym; żebra i słupy omijają głośnik i pokrętła; głośnik na górze i na boku nie wycina już dziur w kołnierzach ani nie trafia na szyny szuflad.
- Poprawka: po rosyjsku długie nazwy grup ucinały kafelki biblioteki.
- Pudełka, rury i szuflady są takie same jak w 6.0. Projekty z 6.0 otwierają się w 7.0 i zachowują układ; radiostacja z głośnikiem na górze bywa o 1–2 mm głębsza, bo głośnik omija teraz kołnierze. Projektu zapisanego w 7.0 starsza wersja nie otworzy.

## 6.0 — 31.12.2026

- **Nowy kształt: Radiostacja.** Prostokątny profil z szynami do własnego TRX-a, odbiornika albo wzmacniacza. Z przodu ekran, przyciski, duża gałka strojenia i małe pokrętła, z tyłu anteny i zasilanie, na górze głośnik, w środku od 1 do 10 szuflad z płytkami. Program sam rozkłada elementy po ściankach.
- **Pałąk z moletowaną rękojeścią:** na dole podpiera przód, u góry służy do noszenia. Położenia pilnują zęby co 15°, w rękojeści mieści się stalowy pręt gwintowany, a całość schodzi po odkręceniu dwóch pokręteł.
- **Próbnik zębów pałąka:** kawałek boku, koniec ramienia i pokrętło. Sprawdzisz luz, zanim wydrukujesz całość.
- **Solidne rączki z przodu**, jak w sprzęcie do szafy rack: moletowane albo gładkie, na śrubach M5.
- Do wyboru są też: składana podpórka, nóżki TPU, kabłąk do przykręcenia oraz otwory z gwintem M4–M8 na bokach, z nakrętką, mosiężną wkładką albo do nagwintowania.
- **Uszczelki TPU** obu paneli, gniazd, gałek, szybki ekranu i głośnika w profilach wzmocnionych.
- **Generator gałek**: 12 wzorów, od dużej gałki strojenia z oponą TPU albo korbką po małą z kołnierzem i strzałkę do przełącznika pasm. Pasuje do osi 6 mm, 6,35 mm, 4 mm i własnej, z podglądem 3D. Działa też bez obudowy.
- **17 nowych pozycji w bibliotece**, razem jest ich 215: SO-239, gniazdo N, DC, XT60, Powerpole, bezpiecznik, zacisk masy, jack 3,5 i 6,35, gniazdo mikrofonu, enkoder optyczny 38 mm, pokrętło CNC 60 mm, potencjometry 9 i 24 mm, przełącznik obrotowy, głośnik i wentylator.
- Kontrola zderzeń brył pomija części, które na pewno się nie stykają, więc trwa krócej.
- Ta sama informacja dla kilku jednakowych elementów pokazuje się raz.
- Lista wkrętów obejmuje też ramki szybek w obudowie z szufladami.
- Poprawka: po rosyjsku, w ciemnym wyglądzie, paski nad planszą i pod nią były jasne, a podpisy nieczytelne.
- Pudełka, rury i szuflady są takie same jak w 5.0. Projekty z 5.0 otwierają się w 6.0. Projektu zapisanego w 6.0 starsza wersja nie otworzy.

## 5.0 — 31.12.2026

- **Nowy kształt: Szuflady.** Jedna obudowa, a w niej od 1 do 10 szuflad z płytkami, jedna nad drugą. Szuflady jadą na prowadnicach, a całość zamyka przykręcana pokrywa z przodu. Program sam rozkłada płytki; wyświetlacze, gniazda i pokrętła wychodzą przez pokrywę.
- **Wszystko się reguluje**, dla wszystkich szuflad naraz albo tylko dla jednej: wysokość, dno, boki, przepust na przewody. Osobno ustawisz ścianki, prowadnice i luzy.
- **Droga przewodów do wyboru:** z tyłu, z prawej, z lewej, po obu stronach, przez dna, przez przód albo wcale. Przewód można narysować między szufladami; program liczy długość z zapasem na ich wysunięcie.
- Do wyboru są też: prowadzenie w rowkach, na półkach albo na listwach, cztery rodzaje tyłu, wyjście wiązki, wentylacja, uszy, zawieszki i nóżki.
- Dla chętnych: zamiast jednej pokrywy każda szuflada może mieć własne czoło z uchwytem, numerem i zatrzaskiem.
- Próbnik prowadnic: jedna mała szuflada i trzy ramki z różnym luzem.
- Szuflady są w kreatorze krok po kroku, w przekroju, w kontroli, w opisie montażu i w eksporcie. Każda szuflada to osobny plik do druku.
- Ekran można postawić także w ściance bocznej zwykłego pudełka.
- Poprawka: wybrany przycisk na pasku planszy ucinał początek i koniec słowa.
- Pudełka i rury są takie same jak w 4.0. Projekty z 4.0 otwierają się w 5.0. Projektu zapisanego w 5.0 starsza wersja nie otworzy.

## 4.0 — 31.12.2026

- **165 nowych pozycji w bibliotece**, razem jest ich 198. Doszły płytki Arduino, ESP8266, ESP32, STM32 (z Blue Pill i STM32F746G-DISCO z analizatora EU1KY) i Raspberry Pi, wyświetlacze LCD 2×16, 4×20, Nokia 5110, OLED, kolorowe TFT i e-papier, czujniki, moduły radiowe, przekaźniki, sterowniki silników, przetwornice, przyciski metalowe, diody i enkoder KY-040.
- Nowe grupy: Czujniki, Łączność i Moduły. Wyświetlacze mają podgrupy.
- **Żebra jak w radiatorze** na ściankach, na pokrywie albo wszędzie, w obu trybach. Omijają złącza, śruby, okna i napis. To wygląd i sztywność, a nie chłodzenie.
- Czujnik, którego czoło wychodzi na zewnątrz (HC-SR04, HC-SR501), dostaje okrągły otwór w pokrywie.
- Poprawka: przy niskiej obudowie zakładka pokrywy odcinała czubki zaczepów trzymających płytkę bez otworów. Pokrywa podnosi się teraz o brakujący kawałek.
- Poprawka: gniazdo USB płytki opisanej kartą ma zaokrąglone rogi i nie zachodzi już na ściankę. Dotyczy nowych kart; dodane wcześniej zapisz jeszcze raz.
- Projekty z 3.6 otwierają się w 4.0. Projektu zapisanego w 4.0 starsza wersja nie otworzy.

## 3.6 — 31.12.2026

- Po angielsku i rosyjsku obok polskiej nazwy jest dopisek, co dodatek robi: **Generator Pudełek (Enclosure Generator)**. Widać go na liście środowisk, w menu i na stronie projektu. Po polsku nazwa jest bez zmian.
- Obudowy są takie same jak w 3.5.

## 3.5 — 31.12.2026

- Obudowy są takie same jak w 3.4.
- **Panel zawsze otwiera się na pełną wysokość okna po prawej**, na zakładce obok „Zadań”. Wcześniej pusty panel „Zadania” zabierał miejsce i dodatek kulił się w dolnym rogu.
- Wygląd jest wspólny dla wszystkich dodatków SQ2KRR: ten sam nagłówek z przyciskami „?”, „◐” (wygląd), flagą i „☰”, te same kolory pól, list i przycisków.
- Przycisk „◐” daje cztery ustawienia: Auto (jak FreeCAD), Jasny, Ciemny i Wysoki kontrast. Wybór działa od razu we wszystkich dodatkach. Auto rozpoznaje teraz ciemny motyw FreeCAD, więc znikły białe pola na ciemnym tle.
- Szerokość panelu jest zapamiętywana i wspólna. Panel odpięty lub przeniesiony zostaje tam, gdzie go położysz.

## 3.4 — 31.12.2026

- **Przycisk języka z flagą w nagłówku panelu.** Do wyboru: Auto (jak FreeCAD), polski, angielski i rosyjski. Wygląda tak samo we wszystkich dodatkach SQ2KRR.
- Wybór języka jest wspólny: zmiana w jednym dodatku działa w pozostałych. Program proponuje ponowne uruchomienie FreeCAD, żeby cały interfejs zmienił się naraz.
- Obudowy są takie same jak w 3.3.

## 3.3 — 30.12.2026

- Program, biblioteka części, raporty i opisy montażu po polsku, angielsku i rosyjsku. Język zmienisz w menu dodatku: „Język”. Po zmianie uruchom FreeCAD ponownie.
- Projekty z wersji 3.2 otwierają się bez zmian, w każdym języku. Kształt i wymiary części są takie same; na próbniku faktur zmieniają się tylko napisy.

## 3.2 — 30.12.2026

- Dodatek można zainstalować i aktualizować z menedżera dodatków FreeCAD. Adres repozytorium podajesz raz w ustawieniach menedżera.
- Przycisk i komunikaty używają obecnej nazwy dodatku: **Kopia do Wzorów Powierzchni**.

## Poprawka 3.1 — 29.12.2026

Panel ustawień otwiera się w czytelnym rozmiarze i zachowuje poprawkę katalogu NodeMCU z 3.0. Silnik geometryczny bez zmian. Test Qt poza FreeCAD; brak pełnej próby GUI w FreeCAD 1.1.

## 2.0 — 27.12.2026

- Polska nazwa Generator Pudełek i migracja instalacji.
- Obudowy rurowe z szufladą, nowe narzędzia rozmieszczania i złącza, rozbudowa interfejsu.
- Przygotowano publiczny wariant paczki bez prywatnych materiałów.

## Wcześniejsze wydania

# Historia zmian

## 11.5 — 2.01.2027

- **Dokumentacja obudów Jokera działa.** Zatrzymywała się na błędzie „Cannot determine diagonal length of invalid bounding box”, bo tabliczka na logo nie ma w podglądzie własnej bryły.
- **Czytelniejszy widok rozstrzelony w dokumentacji:** części rozsuwają się tak jak w widoku **Rozłożona**, zamiast w jednym długim rzędzie.
- Dwa takie same gniazda mają w wykazie dobrą nazwę. Wcześniej drugie „Jack 3,5” nazywało się „Jack 3,001”.
- Zamknięcie dokumentu z obudową nie zgłasza już błędów.

## 11.4 — 2.01.2027

- **Naprawione zamykanie się FreeCAD przy obudowach Jokera.** Tabliczka na logo nie ma w podglądzie własnej bryły i dostawała pustą listę kolorów. FreeCAD 26.3 z Flatpaka kończył wtedy pracę bez ostrzeżenia. Inne obudowy tego elementu nie używały.
- Akumulator Parkside w podglądzie ma teraz kolor na każdej ścianie.
- Ślad po awarii działa także we Flatpaku i zamiast kilkuset podobnych wierszy pokazuje ostatni.

## 11.3 — 2.01.2027

- **Twoja drukarka:** w oknie Jokera i w ustawieniach radiostacji wybierasz drukarkę albo wpisujesz własne pole druku. Od niego zależy, czy części idą w całości, w dwóch czy w trzech kawałkach. Wybór zostaje na następne projekty.
- Gdy czegoś nie da się podzielić albo profil jest za wysoki, program mówi to przed liczeniem. Raport z eksportu podaje wymiary każdego pliku i czy mieści się na stole.
- **Krótsze przestoje przy przeliczaniu:** kontrola zderzeń zatrzymywała okno na ok. 30 sekund, a system mógł uznać FreeCAD za zawieszony. Teraz okno odświeża się po każdej sprawdzonej parze części.
- **Ślad po awarii:** gdy FreeCAD zamknie się w trakcie liczenia, przy następnym uruchomieniu panel pokaże ostatni krok, przywróci projekt i skopiuje opis do zgłoszenia. Projekt można też przywrócić bez wzorów ścianek.
- Niczego nie wydrukowano.

## 0.6.1 — 26.12.2026

- Czytelne błędy otwierania JSON i FCStd, w tym komunikat o wymaganej wersji.
- Osiem ostatnich projektów i zapamiętywanie katalogów zapisu/otwierania.
- Zapamiętywanie katalogu eksportu pierścieni; komunikat przy nieudanym zapisie JSON.
- Zaktualizowana publiczna instrukcja PDF (40 stron) i utrzymane poprawki instalacji Flatpak.
- Niezależnie 237/237 testów rdzenia; status Public Preview.

## 0.6.0 — 26.12.2026

- Uszczelki panelowe SMA, RP-SMA, BNC, N, GX, M i własne; pierścień TPU oraz wnęka gniazda SMA od środka.
- Pogrubienie uszczelek szybki i pokrywy bez zmiany wydrukowanego rowka, regulowana podkładka dławika.
- Ustawienie USB na osi dławika, kontrola współosiowości i poprawione rozmieszczanie automatyczne.
- Poprawki faktury przy uchach, ścianki zaślepionego gniazda i okna uszczelek.
- Publiczna instrukcja 40 stron. Wersja testowa; nowe rozwiązania wymagają fizycznej próby.

## 0.5.1 — 26.12.2026

- Instrukcja PDF (37 stron w wydaniu publicznym), otwierana z menu dodatku.
- Poprawiony przekrój gwintu dławika oraz rysunek wspornika wyświetlacza.
- Poprawiony układ przycisków uszczelki TPU i zapis liczb w raporcie montażu.
- Uzupełniona instrukcja instalacji: ręczna metoda dla Flatpaka 26.3 i ścieżki z odstępami.

## 0.5.0 — 26.12.2026

Pierwsze publiczne wydanie testowe.

- Obrysy wtyczek USB-C, micro-USB i mini-USB zgodne z wymiarami przyjętymi w bibliotece; możliwość korekty większych wtyków.
- Wybór długości ogniw 18650 i napięcia przetwornic, kontrola zgodności napięcia.
- Odświeżanie definicji elementów z biblioteki bez utraty ustawień projektu.
- Dławiki PG, osobny eksport elementów TPU, ramka szybki, przyciski i światła diod.
- Pokrywy na wkręty, zatrzaski i wsuwane; siedem faktur powierzchni.
- Instalatory oraz instrukcje dla Linuksa i Windows; wersja publiczna bez prywatnych danych.

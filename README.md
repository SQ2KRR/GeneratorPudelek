<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/GeneratorPudelek.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Generator Pudełek"></p>

# Generator Pudełek (Enclosure Generator) 11.5

**Polski** · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Русский](README.ru.md)

**Obudowy elektroniki do druku 3D, zaprojektowane wokół Twoich płytek.**

Wybierasz podzespoły, a dodatek buduje obudowę z mocowaniami, otworami i uszczelkami. Działa bez internetu. Dawniej Enclosure Studio.

| Wersja | Stan | Wymagania | Licencja |
|:---:|:---:|:---:|:---:|
| 11.5 | do prób | FreeCAD 1.1+ | [MIT](LICENSE) |

### [⬇ Pobierz wersję 11.5](https://github.com/SQ2KRR/GeneratorPudelek/raw/main/wydania/GeneratorPudelek-11.5.zip)

<table>
<tr>
<td width="33%" align="center"><img src="grafiki/prototyp/proba_fix/01_zestaw_fix.webp" alt="Odbiornik TRAWIATOR RTK, próba terenowa"><br><sub>Odbiornik TRAWIATOR RTK, próba terenowa</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/bs/10_zlozona_marmur.webp" alt="Złożona stacja bazowa RTK, tło zmienione"><br><sub>Złożona stacja bazowa RTK, tło zmienione</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp" alt="Montaż elektroniki i uszczelki"><br><sub>Montaż elektroniki i uszczelki</sub></td>
</tr>
</table>

<p align="center"><img src="grafiki/joker_sdr.webp" width="100%" alt="Dziesięć obudów do Joker SDR, render z programu"><br><sub>Dziesięć obudów do Joker SDR, render z programu</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_zlozona.webp" width="100%" alt="Zrzut z programu: obudowa Płaska z akumulatorem DeWalt DCB182 w tylnym narożu. W tym samym miejscu zmienisz go na Parkside X20V"><br><sub>Zrzut z programu: obudowa Płaska z akumulatorem DeWalt DCB182 w tylnym narożu. W tym samym miejscu zmienisz go na Parkside X20V</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_rozlozona.webp" width="100%" alt="Zrzut z programu: ta sama obudowa w widoku rozłożonym, z akumulatorem DeWalt DCB182, komorą, skrzynką na złącza i szufladami na płytki"><br><sub>Zrzut z programu: ta sama obudowa w widoku rozłożonym, z akumulatorem DeWalt DCB182, komorą, skrzynką na złącza i szufladami na płytki</sub></p>

<p align="center"><img src="grafiki/plaskie_z_akumulatorem.webp" width="100%" alt="Płaska obudowa z akumulatorem DeWalt albo Parkside w tylnym narożu, równo ze ściankami. Od lewej: Płaska (Parkside PAP 20 B3), Płaska terenowa (Parkside PAP 204 A1) i Płaski zasilacz (DeWalt DCB182). To modele z programu, jeszcze niewydrukowane"><br><sub>Płaska obudowa z akumulatorem DeWalt albo Parkside w tylnym narożu, równo ze ściankami. Od lewej: Płaska (Parkside PAP 20 B3), Płaska terenowa (Parkside PAP 204 A1) i Płaski zasilacz (DeWalt DCB182). To modele z programu, jeszcze niewydrukowane</sub></p>

<p align="center"><img src="grafiki/plaska_rozstrzelona.webp" width="100%" alt="Widok rozstrzelony: u góry wersja na Parkside, na dole na DeWalt. 1 – akumulator, 2 – komora akumulatora, 3 – kaseta ze stykami, 4 – profil, 5 – skrzynka tylna, 6 – radiator, 7 – panel tylny, 8 – szuflady na płytki, 9 – panel przedni, 10 – pałąk. Zielone ramki i pierścienie to uszczelki TPU. Modele z programu"><br><sub>Widok rozstrzelony: u góry wersja na Parkside, na dole na DeWalt. 1 – akumulator, 2 – komora akumulatora, 3 – kaseta ze stykami, 4 – profil, 5 – skrzynka tylna, 6 – radiator, 7 – panel tylny, 8 – szuflady na płytki, 9 – panel przedni, 10 – pałąk. Zielone ramki i pierścienie to uszczelki TPU. Modele z programu</sub></p>

<p align="center"><img src="grafiki/radiostacje.webp" width="100%" alt="Gotowe radiostacje z listy. To modele z programu, jeszcze niewydrukowane"><br><sub>Gotowe radiostacje z listy. To modele z programu, jeszcze niewydrukowane</sub></p>

## Możliwości

- Pudełka, rury z dekielkami i obudowy z szufladami w środku: do 10 pięter płytek za jedną pokrywą
- Obudowa radiostacji do własnego TRX-a. Na liście czeka 18 gotowych: szczelne ze wzorem na ściankach, z żebrami albo z głośnikiem z przodu i wentylatorami
- Płaskie obudowy do transceivera Joker SDR: dziesięć zestawów pod ekrany od 1,14 do 7 cali, także Mini i Mikro
- Wybór drukarki: szeroka obudowa idzie w całości albo dzieli się na kawałki, które mieszczą się na jej stole
- Płaska radiostacja z akumulatorem Parkside albo DeWalt w tylnym narożu, równo ze ściankami, a obok skrzynka na złącza i radiator; trzy gotowe zestawy
- Akumulator DeWalt XR albo Parkside X20V na plecach pudełka, zlicowany ze ściankami, i trzy gotowe obudowy: sterownik, zasilacz i terenowa
- Generator gałek do enkoderów i potencjometrów: 22 wzory, guma TPU z 14 bieżnikami, skale i podświetlenie. Gałkę przeciągasz myszą na oś, na planszy albo na modelu
- Biblioteka 233 podzespołów: Arduino, ESP32, STM32, Raspberry Pi, wyświetlacze, czujniki, przekaźniki, przyciski i diody; do tego własne płytki
- Obudowa sama rośnie i maleje z zawartością albo trzyma wymiar wpisany w milimetrach
- Widok wnętrza, widok rozłożony i rysunek złożeniowy do PDF
- Mocowania, złącza, uszczelki TPU, napisy, wzory powierzchni i żebra jak w radiatorze
- Komory na ogniwa 18650, 26650 i AA/NiMH
- Współpraca z Generatorem Anten
- Tryb prosty i zaawansowany, opis każdego ustawienia oraz dokumentacja modelu: rysunek złożeniowy z numerami części, widok rozstrzelony i przekrój, do PDF albo HTML

## Instalacja

**Z menedżera dodatków FreeCAD.** Usuń z katalogu `Mod` kopię zainstalowaną ręcznie. W ustawieniach menedżera, w tabeli **Custom repositories**, dodaj adres `https://github.com/SQ2KRR/GeneratorPudelek` i gałąź `main`. Potem znajdź dodatek na liście i zainstaluj go.

**Ręcznie z paczki:**

1. Pobierz i rozpakuj paczkę, a potem zamknij FreeCAD.
2. Linux: uruchom `bash zainstaluj_linux.sh`. Windows: uruchom `zainstaluj_windows.bat`.
3. Uruchom FreeCAD i wybierz środowisko **Generator Pudełek**.

## Pierwsze kroki

1. Wybierz **Menu → Obudowa krok po kroku…** albo przeciągnij podzespoły z biblioteki na planszę. Własną płytkę dodasz przyciskiem **Nowy ze zdjęcia…**.
2. W trybie **Prosty** wybierz profil, na przykład **Terenowa**, i naciśnij **Zaproponuj układ…**.
3. Zmierz suwmiarką wymiary oznaczone jako szacunek i potwierdź je w trybie **Zaawansowany**.
4. Naciśnij **Przelicz bryły**, wydrukuj próbniki, a dopiero potem całą obudowę.
5. Chcesz najpierw obejrzeć gotowy projekt? Otwórz **Menu → Gotowe projekty → ESP32 z akumulatorem 18650**.
6. Robisz radiostację? Naciśnij w panelu **Gotowe radiostacje** i kliknij obrazek. Resztę zmienisz na planszy.

## Zanim użyjesz

- Komory na akumulator ani płaskiej radiostacji nikt jeszcze nie wydrukował. Daj bezpiecznik tuż za stykami i odcięcie przy ok. 15 V, bo akumulator może nie mieć własnego zabezpieczenia. Obudów do Joker SDR też nikt nie wydrukował, a wymiary płytek Mini i Mikro są założone.
- Prototyp odbiornika RTK działa, ale jego szczelności nie sprawdzono i nie ma potwierdzonej klasy IP.
- Większość wymiarów z biblioteki pochodzi z kart, zdjęć albo jest typowa. Przed drukiem zmierz swoją płytkę. Wersji 11.5 nie drukowano. Pałąk radiostacji obciąż na próbę, zanim zaczniesz ją za niego nosić.

## Dokumentacja

- [Instalacja](INSTALACJA.md)
- [Instrukcja](GeneratorPudelek/README.md)
- [Obudowa z szufladami](GeneratorPudelek/dokumentacja/SZUFLADY.md)
- [Radiostacja i gałki](GeneratorPudelek/dokumentacja/RADIOSTACJA.md)
- [Obudowa do Joker SDR](GeneratorPudelek/dokumentacja/JOKER_SDR.md)
- [Akumulator z tyłu](GeneratorPudelek/dokumentacja/AKUMULATOR.md)
- [Ograniczenia](GeneratorPudelek/dokumentacja/OGRANICZENIA.md)
- [Jak zbudować stację bazową RTK](https://github.com/SQ2KRR/GeneratorAnten/blob/main/QFHStudio/docs/STACJA_BS.md)
- [Galeria stacji bazowej](grafiki/prototyp/bs/README.md)
- [Galeria odbiornika](grafiki/prototyp/odbiornik/README.md)
- [Historia zmian](CHANGELOG.md)
- [Szczegółowy opis](dokumentacja/OPIS_SZCZEGOLOWY.md)
- [Zgłoś błąd](https://github.com/SQ2KRR/GeneratorPudelek/issues)

## Licencja

Kod i dokumentacja projektu: [MIT](LICENSE). Biblioteki i materiały innych autorów zachowują własne licencje.

---

<p align="center"><a href="https://github.com/SQ2KRR">Wszystkie projekty</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Zasady projektów</a></p>

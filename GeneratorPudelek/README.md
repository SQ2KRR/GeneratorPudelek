# Generator Pudełek 11.5

**Nowość 11.5:** działa dokumentacja obudów Jokera, a widok rozstrzelony jest czytelniejszy. **Od 11.4:** obudowy Jokera nie zamykają już FreeCAD z Flatpaka. **Od 11.3:** wybór drukarki; od jej pola druku zależy, na ile kawałków dzieli się szeroka obudowa. **Od 11.2:** płaskie, wzmocnione obudowy do transceivera Joker SDR z każdym ekranem od 1,14 do 7 cali, także do wersji Mini i Mikro. **Od 11.0:** dzielenie szerokich obudów na stół 256 mm. Opis: [Joker SDR](dokumentacja/JOKER_SDR.md).

**Od 9.0:** akumulator DeWalt albo Parkside na plecach pudełka, zlicowany ze ściankami, i trzy gotowe obudowy z akumulatorem. Opis: [akumulator z tyłu](dokumentacja/AKUMULATOR.md).

**Od 8.1:** gałka z generatora jest zawsze osobną częścią, a na oś enkodera albo potencjometru przeciągasz ją myszą na planszy lub na modelu. Obudowa sama rośnie i maleje razem z zawartością, a wymiar wpisany w milimetrach jest trzymany. Opis: [gałki](dokumentacja/RADIOSTACJA.md#generator-gałek), [wielkość](dokumentacja/RADIOSTACJA.md#wielkość-w-milimetrach).

**Od 8.0:** panel w układzie wspólnym dla wszystkich dodatków SQ2KRR i dokumentacja obudowy. Przełącznik **Prosty | Zaawansowany**, ponumerowane kroki, rysunki przy wyborze kształtu i profilu oraz pasek **Co robi to ustawienie?**. Przycisk **Dokumentacja…** pod **Przelicz bryły** składa opis obudowy: rysunek złożeniowy z numerami części, widok rozstrzelony, przekrój, wykaz części, kolejność montażu i zakupy, do PDF albo HTML. Rysunek na arkuszu z 7.0 zostaje pod przyciskiem **Rysunek…**.

**Od 7.0:** 18 gotowych radiostacji z listy, gałki z gumą i bieżnikiem, widok wnętrza i rysunek złożeniowy do PDF. Opis jest w [instrukcji radiostacji](dokumentacja/RADIOSTACJA.md).

**Od 6.0:** radiostacja do własnego TRX-a, pałąk i rączki do noszenia oraz generator gałek.

**Od 5.0:** szuflady z płytkami w jednej obudowie, od 1 do 10 pięter, z wyborem drogi przewodów. Opis jest w [instrukcji szuflad](dokumentacja/SZUFLADY.md).

**Od 4.0:** biblioteka popularnych płytek, dziś 220 pozycji, i żebra jak w radiatorze.

**Od 3.0:** kompaktowe dekielki na wkręty i kreator komory bateryjnej (18650, 26650, AA; 1–3 ogniwa). Szczegóły w [instrukcji komór i dekielków](dokumentacja/KOMORY_I_DEKIELKI.md).

Dodatek do FreeCAD 1.1 i nowszych, który projektuje obudowy elektroniki do druku 3D. Rozstawiasz płytki na planszy, a dodatek buduje pudełko z pokrywą, rurę z dekielkami, obudowę z szufladami w środku albo radiostację, mocowania, otwory złączy, faktury powierzchni i uszczelki TPU. Działa bez internetu i bez innych dodatków.

## Pierwsza obudowa

1. Zainstaluj dodatek (`dokumentacja/INSTALACJA.md`) i uruchom FreeCAD ponownie.
2. Wybierz środowisko **Generator Pudełek**. Edytor z pustą planszą otworzy się sam.
3. Wybierz **Menu → Obudowa krok po kroku…** albo przeciągnij podzespoły z biblioteki na planszę. Własną płytkę dodasz ze zdjęcia przyciskiem **Nowy ze zdjęcia…**.
4. W trybie **Prosty** wybierz profil, na przykład **Terenowa**: grube ścianki, żebra i uszczelka. Potem przejdź przez złącza, napis i fakturę.
5. Przycisk **Zaproponuj układ…** rozmieści podzespoły sam. Potrzebujesz konkretnej wielkości? Wpisz milimetry w kroku **Wielkość obudowy**.
6. Zmierz wymiary oznaczone jako szacunek i potwierdź je w trybie **Zaawansowany**, w zakładce **Element**.
7. Naciśnij **Przelicz bryły**, wydrukuj próbniki, a potem całą obudowę. Przyciski **Wnętrze** i **Rozłożona** pokażą, jak się składa, a **Rysunek…** zapisze to w PDF.

Najechanie myszą na dowolny przycisk albo pole pokazuje, do czego służy. Na początek możesz też otworzyć gotowy projekt **ESP32 z akumulatorem 18650**: **Menu → Gotowe projekty**.

Gotowy projekt zapiszesz jako własny szablon. Pojawi się wśród gotowych projektów.

## Dokumentacja

| Plik | Zawartość |
|---|---|
| `dokumentacja/INSTALACJA.md` | Linux Mint, Ubuntu, Flatpak, AppImage, Windows |
| `dokumentacja/SZUFLADY.md` | Obudowa z szufladami: ustawienia, przewody, druk i składanie |
| `dokumentacja/AKUMULATOR.md` | Akumulator od elektronarzędzi z tyłu: wybór, druk, składanie i bezpieczeństwo |
| `dokumentacja/RADIOSTACJA.md` | Gotowe radiostacje, rysunek złożeniowy, pałąk, rączki i generator gałek |
| `dokumentacja/OGRANICZENIA.md` | Czego ta wersja nie robi i czego nie sprawdzono |
| `dokumentacja/BIBLIOTEKA.md` | Jak dodać podzespół lub element sterujący |
| `dokumentacja/DOKUMENTACJA_TECHNICZNA.md` | Budowa programu, format danych, dodawanie wzorów |

Kod: MIT. Czcionki IBM Plex i Saira Stencil One: SIL Open Font License 1.1 (licencje w `zasoby/czcionki/`).

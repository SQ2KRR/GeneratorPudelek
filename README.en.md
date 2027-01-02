<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/GeneratorPudelek.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Generator Pudełek"></p>

# Generator Pudełek (Enclosure Generator) 11.5

[Polski](README.md) · **English** · [Deutsch](README.de.md) · [Français](README.fr.md) · [Русский](README.ru.md)

**3D-printable electronics enclosures, designed around your boards.**

Choose your components and the add-on builds an enclosure with mounts, openings and seals. It works offline. Formerly Enclosure Studio.

| Version | Status | Requires | Licence |
|:---:|:---:|:---:|:---:|
| 11.5 | for testing | FreeCAD 1.1+ | [MIT](LICENSE) |

### [⬇ Download version 11.5](https://github.com/SQ2KRR/GeneratorPudelek/raw/main/wydania/GeneratorPudelek-11.5.zip)

<table>
<tr>
<td width="33%" align="center"><img src="grafiki/prototyp/proba_fix/01_zestaw_fix.webp" alt="TRAWIATOR RTK receiver, field test"><br><sub>TRAWIATOR RTK receiver, field test</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/bs/10_zlozona_marmur.webp" alt="Assembled RTK base station, background replaced"><br><sub>Assembled RTK base station, background replaced</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp" alt="Electronics and seal assembly"><br><sub>Electronics and seal assembly</sub></td>
</tr>
</table>

<p align="center"><img src="grafiki/joker_sdr.webp" width="100%" alt="Ten Joker SDR enclosures, rendered from the program"><br><sub>Ten Joker SDR enclosures, rendered from the program</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_zlozona.webp" width="100%" alt="Screenshot: the flat enclosure with a DeWalt DCB182 battery in the rear corner. You can switch it to Parkside X20V in the same place"><br><sub>Screenshot: the flat enclosure with a DeWalt DCB182 battery in the rear corner. You can switch it to Parkside X20V in the same place</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_rozlozona.webp" width="100%" alt="Screenshot: the same enclosure in the exploded view, with the DeWalt DCB182 battery, its bay, the connector housing and the board drawers"><br><sub>Screenshot: the same enclosure in the exploded view, with the DeWalt DCB182 battery, its bay, the connector housing and the board drawers</sub></p>

<p align="center"><img src="grafiki/plaskie_z_akumulatorem.webp" width="100%" alt="Flat enclosure with a DeWalt or Parkside battery in the rear corner, flush with the walls. From the left: flat radio (Parkside PAP 20 B3), flat field radio (Parkside PAP 204 A1) and flat power supply (DeWalt DCB182). These are models from the program, not printed yet"><br><sub>Flat enclosure with a DeWalt or Parkside battery in the rear corner, flush with the walls. From the left: flat radio (Parkside PAP 20 B3), flat field radio (Parkside PAP 204 A1) and flat power supply (DeWalt DCB182). These are models from the program, not printed yet</sub></p>

<p align="center"><img src="grafiki/plaska_rozstrzelona.webp" width="100%" alt="Exploded view: Parkside version at the top, DeWalt version at the bottom. 1 – battery, 2 – battery bay, 3 – contact cassette, 4 – profile, 5 – rear housing, 6 – heatsink, 7 – rear panel, 8 – board drawers, 9 – front panel, 10 – carrying bail. The green frames and rings are TPU gaskets. Models from the program"><br><sub>Exploded view: Parkside version at the top, DeWalt version at the bottom. 1 – battery, 2 – battery bay, 3 – contact cassette, 4 – profile, 5 – rear housing, 6 – heatsink, 7 – rear panel, 8 – board drawers, 9 – front panel, 10 – carrying bail. The green frames and rings are TPU gaskets. Models from the program</sub></p>

<p align="center"><img src="grafiki/radiostacje.webp" width="100%" alt="Ready-made radios from the list. These are models from the program, not printed yet"><br><sub>Ready-made radios from the list. These are models from the program, not printed yet</sub></p>

## Features

- Boxes, tubes with end caps, and enclosures with drawers inside: up to 10 floors of boards behind one lid
- A radio enclosure for your own TRX. The list has 18 ready-made ones: sealed with patterned walls, finned, or with a front speaker and fans
- Flat enclosures for the Joker SDR transceiver: ten sets for screens from 1.14 to 7 inches, including Mini and Mikro
- Printer selection: a wide enclosure is printed whole or split into pieces that fit its bed
- A flat radio with a Parkside or DeWalt battery in the rear corner, flush with the walls, next to a housing for connectors and a heatsink; three ready-made sets
- A DeWalt XR or Parkside X20V battery on the back of the box, flush with the walls, with three ready-made enclosures: a controller, a power supply and a field one
- A knob generator for encoders and potentiometers: 22 designs, TPU rubber with 14 treads, scales and lighting. Drag a knob onto a shaft with the mouse, on the layout or on the model
- A library of 233 components: Arduino, ESP32, STM32, Raspberry Pi, displays, sensors, relays, buttons and LEDs, plus your own boards
- The enclosure grows and shrinks with its contents, or keeps a size you type in millimetres
- Inside view, exploded view and an assembly drawing in PDF
- Mounts, connectors, TPU seals, lettering, surface patterns and heat-sink style fins
- Compartments for 18650, 26650 and AA/NiMH cells
- Works with Generator Anten
- Simple and advanced mode, a description of every setting, and model documentation: an assembly drawing with numbered parts, an exploded view and a section, saved as PDF or HTML

## Installation

**From the FreeCAD Addon Manager.** Remove any copy you installed by hand from the `Mod` folder. In the manager settings, under **Custom repositories**, add `https://github.com/SQ2KRR/GeneratorPudelek` with the branch `main`. Then find the add-on in the list and install it.

**By hand from the package:**

1. Download and extract the package, then close FreeCAD.
2. Linux: run `bash zainstaluj_linux.sh`. Windows: run `zainstaluj_windows.bat`.
3. Start FreeCAD and select the **Generator Pudełek (Enclosure Generator)** workbench.

## First steps

1. Choose **Menu → Enclosure step by step…** or drag components from the library onto the board. Add your own PCB with **New from a photo…**.
2. In **Simple** mode choose a profile such as **Rugged**, then press **Suggest a layout…**.
3. Measure the dimensions marked as estimates and confirm them in **Advanced** mode.
4. Press **Calculate solids**. Print the test pieces first, then the whole enclosure.
5. To look at a finished project first, open **Menu → Gotowe projekty → ESP32 z akumulatorem 18650**.
6. Building a radio? Press **Ready-made radios** in the panel and click a picture. You can change the rest on the layout.

## Before you use it

- Nobody has printed the battery bay or the flat radio yet. Fit a fuse right after the contacts and a cut-off at about 15 V, because the battery may have no protection of its own. Nobody has printed the Joker SDR enclosures either, and the Mini and Mikro board sizes are assumed.
- The RTK receiver prototype works, but its sealing has not been tested and it has no confirmed IP rating.
- Most library dimensions come from datasheets or photos, or are typical values. Measure your board before printing. Version 11.5 has not been test-printed. Load-test the carrying bail of the radio before you carry the radio by it.

## Documentation

- [Installation (Polish)](INSTALACJA.md)
- [User guide (Polish)](GeneratorPudelek/README.md)
- [Enclosure with drawers (Polish)](GeneratorPudelek/dokumentacja/SZUFLADY.md)
- [Radio enclosure and knobs (Polish)](GeneratorPudelek/dokumentacja/RADIOSTACJA.md)
- [Joker SDR enclosure (Polish)](GeneratorPudelek/dokumentacja/JOKER_SDR.md)
- [Battery on the back (Polish)](GeneratorPudelek/dokumentacja/AKUMULATOR.md)
- [Limitations (Polish)](GeneratorPudelek/dokumentacja/OGRANICZENIA.md)
- [How to build the RTK base station (Polish)](https://github.com/SQ2KRR/GeneratorAnten/blob/main/QFHStudio/docs/STACJA_BS.md)
- [Base station gallery (Polish)](grafiki/prototyp/bs/README.md)
- [Receiver gallery (Polish)](grafiki/prototyp/odbiornik/README.md)
- [Changelog (Polish)](CHANGELOG.md)
- [Detailed description (Polish)](dokumentacja/OPIS_SZCZEGOLOWY.md)
- [Report a problem](https://github.com/SQ2KRR/GeneratorPudelek/issues)

## Licence

Project code and documentation: [MIT](LICENSE). Third-party libraries and materials keep their own licences.

---

<p align="center"><a href="https://github.com/SQ2KRR">All projects</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Project standard (Polish)</a></p>

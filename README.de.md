<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/GeneratorPudelek.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Generator Pudełek"></p>

# Generator Pudełek (Gehäusegenerator) 11.5

[Polski](README.md) · [English](README.en.md) · **Deutsch** · [Français](README.fr.md) · [Русский](README.ru.md)

**3D-druckbare Elektronikgehäuse, passend zu deinen Platinen.**

Wähle die Bauteile, und das Add-on baut ein Gehäuse mit Befestigungen, Öffnungen und Dichtungen. Es arbeitet offline. Früher hieß es Enclosure Studio.

| Version | Stand | Voraussetzungen | Lizenz |
|:---:|:---:|:---:|:---:|
| 11.5 | zum Testen | FreeCAD 1.1+ | [MIT](LICENSE) |

### [⬇ Herunterladen: Version 11.5](https://github.com/SQ2KRR/GeneratorPudelek/raw/main/wydania/GeneratorPudelek-11.5.zip)

<table>
<tr>
<td width="33%" align="center"><img src="grafiki/prototyp/proba_fix/01_zestaw_fix.webp" alt="Empfänger TRAWIATOR RTK, Test im Gelände"><br><sub>Empfänger TRAWIATOR RTK, Test im Gelände</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/bs/10_zlozona_marmur.webp" alt="Montierte RTK-Basisstation, Hintergrund ersetzt"><br><sub>Montierte RTK-Basisstation, Hintergrund ersetzt</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp" alt="Einbau von Elektronik und Dichtung"><br><sub>Einbau von Elektronik und Dichtung</sub></td>
</tr>
</table>

<p align="center"><img src="grafiki/joker_sdr.webp" width="100%" alt="Zehn Gehäuse für Joker SDR, aus dem Programm gerendert"><br><sub>Zehn Gehäuse für Joker SDR, aus dem Programm gerendert</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_zlozona.webp" width="100%" alt="Bildschirmfoto: flaches Gehäuse mit Akku DeWalt DCB182 in der hinteren Ecke. An derselben Stelle lässt es sich auf Parkside X20V umstellen"><br><sub>Bildschirmfoto: flaches Gehäuse mit Akku DeWalt DCB182 in der hinteren Ecke. An derselben Stelle lässt es sich auf Parkside X20V umstellen</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_rozlozona.webp" width="100%" alt="Bildschirmfoto: dasselbe Gehäuse in der Explosionsansicht, mit Akku DeWalt DCB182, Akkufach, Anschlussgehäuse und Platinenschubladen"><br><sub>Bildschirmfoto: dasselbe Gehäuse in der Explosionsansicht, mit Akku DeWalt DCB182, Akkufach, Anschlussgehäuse und Platinenschubladen</sub></p>

<p align="center"><img src="grafiki/plaskie_z_akumulatorem.webp" width="100%" alt="Flaches Gehäuse mit DeWalt- oder Parkside-Akku in der hinteren Ecke, bündig mit den Wänden. Von links: flaches Funkgerät (Parkside PAP 20 B3), flaches Feldfunkgerät (Parkside PAP 204 A1) und flaches Netzteil (DeWalt DCB182). Modelle aus dem Programm, noch nicht gedruckt"><br><sub>Flaches Gehäuse mit DeWalt- oder Parkside-Akku in der hinteren Ecke, bündig mit den Wänden. Von links: flaches Funkgerät (Parkside PAP 20 B3), flaches Feldfunkgerät (Parkside PAP 204 A1) und flaches Netzteil (DeWalt DCB182). Modelle aus dem Programm, noch nicht gedruckt</sub></p>

<p align="center"><img src="grafiki/plaska_rozstrzelona.webp" width="100%" alt="Explosionsansicht: oben die Parkside-Ausführung, unten die DeWalt-Ausführung. 1 – Akku, 2 – Akkufach, 3 – Kontaktkassette, 4 – Profil, 5 – hinteres Gehäuse, 6 – Kühlkörper, 7 – Rückwand, 8 – Platinenschubladen, 9 – Frontplatte, 10 – Tragbügel. Die grünen Rahmen und Ringe sind TPU-Dichtungen. Modelle aus dem Programm"><br><sub>Explosionsansicht: oben die Parkside-Ausführung, unten die DeWalt-Ausführung. 1 – Akku, 2 – Akkufach, 3 – Kontaktkassette, 4 – Profil, 5 – hinteres Gehäuse, 6 – Kühlkörper, 7 – Rückwand, 8 – Platinenschubladen, 9 – Frontplatte, 10 – Tragbügel. Die grünen Rahmen und Ringe sind TPU-Dichtungen. Modelle aus dem Programm</sub></p>

<p align="center"><img src="grafiki/radiostacje.webp" width="100%" alt="Fertige Funkgeräte aus der Liste. Modelle aus dem Programm, noch nicht gedruckt"><br><sub>Fertige Funkgeräte aus der Liste. Modelle aus dem Programm, noch nicht gedruckt</sub></p>

## Funktionen

- Kästen, Rohre mit Endkappen und Gehäuse mit Schubladen im Inneren: bis zu 10 Ebenen mit Platinen hinter einem Deckel
- Funkgerätegehäuse für den eigenen TRX. Die Liste enthält 18 fertige: dicht mit gemusterten Wänden, mit Rippen oder mit Frontlautsprecher und Lüftern
- Flache Gehäuse für den Transceiver Joker SDR: zehn Sätze für Displays von 1,14 bis 7 Zoll, auch Mini und Mikro
- Druckerauswahl: Ein breites Gehäuse wird ganz gedruckt oder in Teile zerlegt, die auf das Druckbett passen
- Flaches Funkgerät mit Parkside- oder DeWalt-Akku in der hinteren Ecke, bündig mit den Wänden, neben einem Gehäuse für Anschlüsse und Kühlkörper; drei fertige Sätze
- Akku DeWalt XR oder Parkside X20V auf der Rückseite des Kastens, bündig mit den Wänden, mit drei fertigen Gehäusen: Steuerung, Netzteil und Feldgehäuse
- Knopfgenerator für Encoder und Potentiometer: 22 Entwürfe, TPU-Gummi mit 14 Profilen, Skalen und Beleuchtung. Ein Knopf lässt sich mit der Maus auf die Achse ziehen, im Plan oder am Modell
- Bibliothek mit 233 Bauteilen: Arduino, ESP32, STM32, Raspberry Pi, Displays, Sensoren, Relais, Taster und LEDs, dazu eigene Platinen
- Das Gehäuse wächst und schrumpft mit dem Inhalt oder behält ein in Millimetern eingegebenes Maß
- Innenansicht, Explosionsansicht und Baugruppenzeichnung als PDF
- Halterungen, Steckverbinder, TPU-Dichtungen, Beschriftung, Oberflächenmuster und Rippen wie an einem Kühlkörper
- Fächer für Zellen 18650, 26650 und AA/NiMH
- Arbeitet mit Generator Anten zusammen
- Einfacher und erweiterter Modus, eine Beschreibung zu jeder Einstellung und Modelldokumentation: Baugruppenzeichnung mit Teilenummern, Explosionsansicht und Schnitt, gespeichert als PDF oder HTML

## Installation

**Über den Addon-Manager von FreeCAD.** Entferne eine von Hand installierte Kopie aus dem Ordner `Mod`. Trage in den Einstellungen des Managers unter **Custom repositories** die Adresse `https://github.com/SQ2KRR/GeneratorPudelek` und den Branch `main` ein. Suche dann das Add-on in der Liste und installiere es.

**Von Hand aus dem Paket:**

1. Lade das Paket herunter, entpacke es und schließe FreeCAD.
2. Linux: Führe `bash zainstaluj_linux.sh` aus. Windows: Starte `zainstaluj_windows.bat`.
3. Starte FreeCAD und wähle den Arbeitsbereich **Generator Pudełek (Enclosure Generator)**.

## Erste Schritte

1. Wähle **Menu → Enclosure step by step…** oder ziehe Bauteile aus der Bibliothek auf die Platte. Eine eigene Platine fügst du mit **New from a photo…** hinzu.
2. Wähle im Modus **Simple** ein Profil wie **Rugged** und klicke auf **Suggest a layout…**.
3. Miss die als Schätzung markierten Maße nach und bestätige sie im Modus **Advanced**.
4. Klicke auf **Calculate solids**. Drucke zuerst die Probestücke, dann das ganze Gehäuse.
5. Wenn du dir zuerst ein fertiges Projekt ansehen willst, öffne **Menu → Gotowe projekty → ESP32 z akumulatorem 18650**.
6. Du baust ein Funkgerät? Klicke im Panel auf **Ready-made radios** und dann auf ein Bild. Den Rest änderst du im Plan.

## Vor der Verwendung

- Das Akkufach und das flache Funkgerät hat noch niemand gedruckt. Setze direkt hinter die Kontakte eine Sicherung und eine Abschaltung bei etwa 15 V, denn der Akku hat möglicherweise keinen eigenen Schutz. Auch die Joker-SDR-Gehäuse hat noch niemand gedruckt, und die Platinenmaße von Mini und Mikro sind angenommen.
- Der Prototyp des RTK-Empfängers funktioniert, seine Dichtheit wurde aber nicht geprüft und er hat keine bestätigte IP-Schutzart.
- Die meisten Maße der Bibliothek stammen aus Datenblättern oder von Fotos oder sind typische Werte. Miss deine Platine vor dem Druck. Version 11.5 wurde nicht probegedruckt. Prüfe den Tragbügel des Funkgeräts unter Last, bevor du das Gerät daran trägst.
- Die Oberfläche dieser Version gibt es auf Englisch, Polnisch und Russisch. Eine deutsche Oberfläche ist geplant; bis dahin stehen hier die englischen Bezeichnungen der Schaltflächen.

## Dokumentation

- [Installation (Polnisch)](INSTALACJA.md)
- [Benutzerhandbuch (Polnisch)](GeneratorPudelek/README.md)
- [Gehäuse mit Schubladen (Polnisch)](GeneratorPudelek/dokumentacja/SZUFLADY.md)
- [Funkgerätegehäuse und Knöpfe (Polnisch)](GeneratorPudelek/dokumentacja/RADIOSTACJA.md)
- [Joker-SDR-Gehäuse (Polnisch)](GeneratorPudelek/dokumentacja/JOKER_SDR.md)
- [Akku auf der Rückseite (Polnisch)](GeneratorPudelek/dokumentacja/AKUMULATOR.md)
- [Einschränkungen (Polnisch)](GeneratorPudelek/dokumentacja/OGRANICZENIA.md)
- [So baust du die RTK-Basisstation (Polnisch)](https://github.com/SQ2KRR/GeneratorAnten/blob/main/QFHStudio/docs/STACJA_BS.md)
- [Galerie der Basisstation (Polnisch)](grafiki/prototyp/bs/README.md)
- [Galerie des Empfängers (Polnisch)](grafiki/prototyp/odbiornik/README.md)
- [Änderungsverlauf (Polnisch)](CHANGELOG.md)
- [Ausführliche Beschreibung (Polnisch)](dokumentacja/OPIS_SZCZEGOLOWY.md)
- [Fehler melden](https://github.com/SQ2KRR/GeneratorPudelek/issues)

## Lizenz

Code und Dokumentation des Projekts: [MIT](LICENSE). Bibliotheken und Materialien anderer Urheber behalten ihre eigenen Lizenzen.

---

<p align="center"><a href="https://github.com/SQ2KRR">Alle Projekte</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Projektstandard (Polnisch)</a></p>

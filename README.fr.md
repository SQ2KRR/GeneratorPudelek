<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/GeneratorPudelek.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Generator Pudełek"></p>

# Generator Pudełek (Générateur de boîtiers) 11.5

[Polski](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · **Français** · [Русский](README.ru.md)

**Boîtiers électroniques à imprimer en 3D, conçus autour de vos cartes.**

Choisissez vos composants et l'extension construit un boîtier avec fixations, ouvertures et joints. Elle fonctionne hors ligne. Elle s'appelait auparavant Enclosure Studio.

| Version | État | Prérequis | Licence |
|:---:|:---:|:---:|:---:|
| 11.5 | pour essais | FreeCAD 1.1+ | [MIT](LICENSE) |

### [⬇ Télécharger la version 11.5](https://github.com/SQ2KRR/GeneratorPudelek/raw/main/wydania/GeneratorPudelek-11.5.zip)

<table>
<tr>
<td width="33%" align="center"><img src="grafiki/prototyp/proba_fix/01_zestaw_fix.webp" alt="Récepteur TRAWIATOR RTK, essai sur le terrain"><br><sub>Récepteur TRAWIATOR RTK, essai sur le terrain</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/bs/10_zlozona_marmur.webp" alt="Station de base RTK assemblée, arrière-plan remplacé"><br><sub>Station de base RTK assemblée, arrière-plan remplacé</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp" alt="Montage de l'électronique et du joint"><br><sub>Montage de l'électronique et du joint</sub></td>
</tr>
</table>

<p align="center"><img src="grafiki/joker_sdr.webp" width="100%" alt="Dix boîtiers Joker SDR, rendus depuis le programme"><br><sub>Dix boîtiers Joker SDR, rendus depuis le programme</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_zlozona.webp" width="100%" alt="Capture d'écran : boîtier plat avec batterie DeWalt DCB182 dans l'angle arrière. On peut passer à Parkside X20V au même endroit"><br><sub>Capture d'écran : boîtier plat avec batterie DeWalt DCB182 dans l'angle arrière. On peut passer à Parkside X20V au même endroit</sub></p>

<p align="center"><img src="grafiki/zrzut_plaska_rozlozona.webp" width="100%" alt="Capture d'écran : le même boîtier en vue éclatée, avec la batterie DeWalt DCB182, son logement, le bloc de connecteurs et les tiroirs à cartes"><br><sub>Capture d'écran : le même boîtier en vue éclatée, avec la batterie DeWalt DCB182, son logement, le bloc de connecteurs et les tiroirs à cartes</sub></p>

<p align="center"><img src="grafiki/plaskie_z_akumulatorem.webp" width="100%" alt="Boîtier plat avec batterie DeWalt ou Parkside dans l'angle arrière, à fleur des parois. De gauche à droite : radio plate (Parkside PAP 20 B3), radio de terrain plate (Parkside PAP 204 A1) et alimentation plate (DeWalt DCB182). Modèles du programme, pas encore imprimés"><br><sub>Boîtier plat avec batterie DeWalt ou Parkside dans l'angle arrière, à fleur des parois. De gauche à droite : radio plate (Parkside PAP 20 B3), radio de terrain plate (Parkside PAP 204 A1) et alimentation plate (DeWalt DCB182). Modèles du programme, pas encore imprimés</sub></p>

<p align="center"><img src="grafiki/plaska_rozstrzelona.webp" width="100%" alt="Vue éclatée : version Parkside en haut, version DeWalt en bas. 1 – batterie, 2 – logement de batterie, 3 – cassette de contacts, 4 – profilé, 5 – boîtier arrière, 6 – radiateur, 7 – panneau arrière, 8 – tiroirs à cartes, 9 – façade, 10 – anse. Les cadres et anneaux verts sont des joints TPU. Modèles du programme"><br><sub>Vue éclatée : version Parkside en haut, version DeWalt en bas. 1 – batterie, 2 – logement de batterie, 3 – cassette de contacts, 4 – profilé, 5 – boîtier arrière, 6 – radiateur, 7 – panneau arrière, 8 – tiroirs à cartes, 9 – façade, 10 – anse. Les cadres et anneaux verts sont des joints TPU. Modèles du programme</sub></p>

<p align="center"><img src="grafiki/radiostacje.webp" width="100%" alt="Radios toutes prêtes de la liste. Modèles du programme, pas encore imprimés"><br><sub>Radios toutes prêtes de la liste. Modèles du programme, pas encore imprimés</sub></p>

## Fonctions

- Boîtes, tubes à embouts et boîtiers à tiroirs intérieurs : jusqu'à 10 étages de cartes derrière un seul couvercle
- Boîtier radio pour votre propre TRX. La liste en propose 18 tout prêts : étanches à parois décorées, à ailettes, ou avec haut-parleur en façade et ventilateurs
- Boîtiers plats pour l'émetteur-récepteur Joker SDR : dix ensembles pour écrans de 1,14 à 7 pouces, dont Mini et Mikro
- Choix de l'imprimante : un boîtier large s'imprime d'une pièce ou se divise en éléments à la taille du plateau
- Radio plate avec batterie Parkside ou DeWalt dans l'angle arrière, à fleur des parois, près d'un logement pour connecteurs et radiateur ; trois ensembles prêts
- Batterie DeWalt XR ou Parkside X20V au dos de la boîte, à fleur des parois, avec trois boîtiers prêts : commande, alimentation et terrain
- Générateur de boutons pour encodeurs et potentiomètres : 22 dessins, caoutchouc TPU à 14 profils, graduations et éclairage. On glisse un bouton sur un axe à la souris, sur le plan ou sur le modèle
- Bibliothèque de 233 composants : Arduino, ESP32, STM32, Raspberry Pi, écrans, capteurs, relais, boutons et LED, plus vos propres cartes
- Le boîtier grandit et rétrécit avec son contenu, ou garde une taille saisie en millimètres
- Vue intérieure, vue éclatée et plan d'assemblage en PDF
- Fixations, connecteurs, joints TPU, inscriptions, motifs de surface et ailettes de type radiateur
- Compartiments pour piles 18650, 26650 et AA/NiMH
- Fonctionne avec Generator Anten
- Mode simple et mode avancé, une description de chaque réglage et la documentation du modèle : plan d'assemblage avec numéros de pièces, vue éclatée et coupe, enregistrés en PDF ou HTML

## Installation

**Depuis le gestionnaire d'extensions de FreeCAD.** Supprimez du dossier `Mod` toute copie installée à la main. Dans les réglages du gestionnaire, sous **Custom repositories**, ajoutez l'adresse `https://github.com/SQ2KRR/GeneratorPudelek` et la branche `main`. Trouvez ensuite l'extension dans la liste et installez-la.

**À la main depuis le paquet :**

1. Téléchargez le paquet, décompressez-le, puis fermez FreeCAD.
2. Linux : exécutez `bash zainstaluj_linux.sh`. Windows : lancez `zainstaluj_windows.bat`.
3. Démarrez FreeCAD et choisissez l'atelier **Generator Pudełek (Enclosure Generator)**.

## Premiers pas

1. Choisissez **Menu → Enclosure step by step…** ou glissez des composants de la bibliothèque sur le plan. Ajoutez votre carte avec **New from a photo…**.
2. En mode **Simple**, choisissez un profil comme **Rugged**, puis cliquez sur **Suggest a layout…**.
3. Mesurez les cotes signalées comme estimées et confirmez-les en mode **Advanced**.
4. Cliquez sur **Calculate solids**. Imprimez d'abord les pièces d'essai, puis le boîtier entier.
5. Pour voir d'abord un projet terminé, ouvrez **Menu → Gotowe projekty → ESP32 z akumulatorem 18650**.
6. Vous construisez une radio ? Cliquez sur **Ready-made radios** dans le panneau, puis sur une image. Le reste se modifie sur le plan.

## Avant l'utilisation

- Personne n'a encore imprimé le logement de batterie ni la radio plate. Placez un fusible juste après les contacts et une coupure vers 15 V, car la batterie peut ne pas avoir de protection propre. Les boîtiers Joker SDR n'ont pas été imprimés non plus, et les dimensions des cartes Mini et Mikro sont supposées.
- Le prototype de récepteur RTK fonctionne, mais son étanchéité n'a pas été testée et il n'a aucun indice IP confirmé.
- La plupart des cotes de la bibliothèque viennent de fiches techniques ou de photos, ou sont des valeurs typiques. Mesurez votre carte avant d'imprimer. La version 11.5 n'a pas été imprimée pour essai. Testez l'anse de la radio en charge avant de la porter par là.
- L'interface de cette version existe en anglais, polonais et russe. Une interface française est prévue ; en attendant, cette page donne les noms anglais des boutons.

## Documentation

- [Installation (en polonais)](INSTALACJA.md)
- [Manuel d'utilisation (en polonais)](GeneratorPudelek/README.md)
- [Boîtier à tiroirs (en polonais)](GeneratorPudelek/dokumentacja/SZUFLADY.md)
- [Boîtier radio et boutons (en polonais)](GeneratorPudelek/dokumentacja/RADIOSTACJA.md)
- [Boîtier Joker SDR (en polonais)](GeneratorPudelek/dokumentacja/JOKER_SDR.md)
- [Batterie au dos (en polonais)](GeneratorPudelek/dokumentacja/AKUMULATOR.md)
- [Limites (en polonais)](GeneratorPudelek/dokumentacja/OGRANICZENIA.md)
- [Construire la station de base RTK (en polonais)](https://github.com/SQ2KRR/GeneratorAnten/blob/main/QFHStudio/docs/STACJA_BS.md)
- [Galerie de la station de base (en polonais)](grafiki/prototyp/bs/README.md)
- [Galerie du récepteur (en polonais)](grafiki/prototyp/odbiornik/README.md)
- [Historique des versions (en polonais)](CHANGELOG.md)
- [Description détaillée (en polonais)](dokumentacja/OPIS_SZCZEGOLOWY.md)
- [Signaler un problème](https://github.com/SQ2KRR/GeneratorPudelek/issues)

## Licence

Code et documentation du projet : [MIT](LICENSE). Les bibliothèques et éléments d'autres auteurs gardent leurs propres licences.

---

<p align="center"><a href="https://github.com/SQ2KRR">Tous les projets</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Norme des projets (en polonais)</a></p>

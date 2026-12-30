# Tutoriels MicroPython STeaMi

> **Ce dépôt est archivé et n'est plus mis à jour.** Son contenu continue ailleurs :
>
> | Pour | Voir |
> | --- | --- |
> | Apprendre et trouver des programmes à jour | [Wiki STeaMi, MicroPython](https://wiki.steami.cc/docs/software/micropython/) et [micropython-steami-sample](https://github.com/steamicc/micropython-steami-sample/tree/main/examples) |
> | Les widgets de l'écran, un par un | [Page Widgets du wiki](https://wiki.steami.cc/docs/software/micropython/explorer/ecran/widgets/) |
> | Les maquettes de référence et la mesure de l'écart entre maquette et écran | [`tests/mockups` de micropython-steami-lib](https://github.com/steamicc/micropython-steami-lib/tree/main/tests/mockups) |
> | Essayer un programme sans la carte | [Éditeur et simulateur STeaMi Python](https://python.steami.cc) |
>
> La suite décrit le dépôt tel qu'il était à son archivage.

Tutoriels courts pour la carte [STeaMi](https://www.steami.cc/) : chacun lit un capteur (ou une entrée) et l'affiche sur l'écran rond avec un widget de `steami_screen` (valeur, barre, jauge, graphe, menu, boussole, montre, visage).

Les programmes passent par la couche `steami` de [micropython-steami-lib](https://github.com/steamicc/micropython-steami-lib), intégrée au firmware MicroPython de la carte :

- les classes par fonction (`Temperature`, `Humidity`, `Distance`, `Battery`, `Compass`, `Buttons`…) détectent la release de la carte et choisissent le bon capteur ;
- `steami.Screen` dessine sur l'écran de la release : écran rond couleur GC9A01 de 240 px sur V1c, écran OLED gris SSD1327 de 128 px sur V1a et V1b.

Le même `main.py` tourne donc sans modification sur les trois releases. Voir le [README de la couche steami](https://github.com/steamicc/micropython-steami-lib/blob/main/lib/steami/README.md) et celui de [steami_screen](https://github.com/steamicc/micropython-steami-lib/blob/main/lib/steami_screen/README.md).

## Sommaire

- [Liste des tutoriels](#liste-des-tutoriels)
- [Firmware nécessaire](#firmware-nécessaire)
- [Lancer un tutoriel](#lancer-un-tutoriel)
- [Captures et validation](#captures-et-validation)
- [Organisation du dépôt](#organisation-du-dépôt)
- [Financement](#financement)

## Liste des tutoriels

| Tutoriel | Widget | Capteur ou entrée | Releases |
| --- | --- | --- | --- |
| [01_temperature](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/01_temperature/main.py) | `value()` | `Temperature` : BME280 (V1c), WSEN-HIDS (V1a/V1b) | V1a, V1b, V1c |
| [02_battery](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/02_battery/main.py) | `value()` + `bar()` | `Battery` : jauge BQ27441 | V1a, V1b, V1c |
| [03_comfort_dual](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/03_comfort_dual/main.py) | `value()` ×2 | `Temperature` + `Humidity` : BME280 (V1c), WSEN-HIDS (V1a/V1b) | V1a, V1b, V1c |
| [04_circular_gauge](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/04_circular_gauge/main.py) | `gauge()` + `value()` | `Distance` : VL53L1X | V1a, V1b, V1c |
| [05_scrolling_graph](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/05_scrolling_graph/main.py) | `graph()` | `Distance` : VL53L1X (1) | V1a, V1b, V1c |
| [06_dpad_menu](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/06_dpad_menu/main.py) | `menu()` | `Buttons` : croix directionnelle (MCP23009E) et bouton A | V1a, V1b, V1c |
| [07_compass](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/07_compass/main.py) | `compass()` | `Compass` : magnétomètre LIS2MDL, calibration avec MENU (2) | V1a, V1b, V1c |
| [08_smiley_reactive](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/08_smiley_reactive/main.py) | `face()` | `Distance` : VL53L1X | V1a, V1b, V1c |
| [09_watch](https://github.com/steamicc/micropython-steami-tutorials/blob/main/tutorials/09_watch/main.py) | `watch()` | horloge temps réel (RTC) du microcontrôleur (3) | V1a, V1b, V1c |

1. Ce tutoriel traçait la lumière ambiante de l'APDS-9960, capteur absent de la V1c. Il trace désormais la distance, mesurée sur toutes les releases : l'objectif (un graphe qui défile) est le même.
2. Ce tutoriel calculait le cap à partir du gyroscope d'un LSM6DSL, puce qu'aucune release ne porte et que la bibliothèque ne gère pas. La boussole lit maintenant le magnétomètre : toute la rose tourne pour que l'aiguille et le N montrent le vrai nord.
3. Régler l'heure de la carte depuis l'ordinateur avec `mpremote rtc --set` avant de lancer le programme.

Les dossiers `08_smiley_angry`, `08_smiley_happy`, `08_smiley_love`, `08_smiley_sad`, `08_smiley_sleeping` et `08_smiley_surprised` ne contiennent qu'un `screenshot.py` : ils montrent chaque expression de `face()` dans la [galerie des maquettes](https://github.com/steamicc/micropython-steami-tutorials/blob/main/docs/mockups/README.md).

Sans capteur (capteur absent ou qui ne répond pas), la lecture vaut `nan` ou `-1` : l'écran affiche `--` au lieu de la valeur et la bibliothèque écrit sur la console un message avec son code (par exemple `E10`).

## Firmware nécessaire

Les tutoriels demandent le firmware MicroPython STeaMi **v0.35.0 ou plus récent**, publié avec les [releases de micropython-steami-lib](https://github.com/steamicc/micropython-steami-lib/releases) (fichier `steami-micropython-firmware-vX.Y.Z.bin`) :

- v0.28.0 : couche `steami` (classes par fonction) ;
- v0.30.0 : `steami.Screen` et l'écran GC9A01 de la V1c ;
- v0.32.5 : les widgets affichent `--` pour une valeur `nan` au lieu de s'arrêter sur une erreur ;
- v0.35.0 : la rose de `compass()` tourne pour que l'aiguille montre le nord (tutoriel 07).

La dernière release est recommandée. Depuis la v0.38.0, un appui bref sur un bouton entre deux lectures n'est plus perdu (tutoriels 06 et 07).

Pour connaître la version installée sur la carte, taper dans le REPL :

```python
import steami.version
print(steami.version.VERSION)
```

L'installation du firmware est décrite dans le wiki : [Installer MicroPython](https://wiki.steami.cc/docs/software/micropython/install). La v0.31.0 a déplacé le système de fichiers : la première mise à jour depuis une version antérieure efface les fichiers enregistrés sur la carte.

## Lancer un tutoriel

Avec [mpremote](https://wiki.steami.cc/docs/software/micropython/mpremote), la carte branchée en USB :

```bash
# Lancer le programme sans l'enregistrer sur la carte (Ctrl-C pour l'arrêter)
mpremote run tutorials/01_temperature/main.py

# Ou l'installer comme programme de démarrage
mpremote cp tutorials/01_temperature/main.py :main.py
mpremote reset

# Tutoriel 09 : régler l'heure, puis lancer la montre
mpremote rtc --set run tutorials/09_watch/main.py
```

Aucun fichier n'est à copier dans `/lib` : les bibliothèques sont intégrées au firmware.

## Captures et validation

Chaque tutoriel a un `screenshot.py` qui dessine un écran type avec des valeurs fixes. Ces outils tournent sur l'ordinateur, avec Python 3 :

```bash
pip install Pillow numpy cairosvg scikit-image

python validate.py                  # captures simulées + comparaison (SSIM ≥ 0,85) avec les maquettes SVG
python generate_report.py           # régénère docs/mockups/README.md
python tools/board_validate.py      # même dessin sur la carte, via mpremote (V1a, V1b ou V1c)
```

- `validate.py` et `generate_report.py` utilisent le simulateur Pillow de `sim/` et la copie de simulation `lib/steami_screen.py`. Cette copie suit l'API de la bibliothèque du firmware (`gauge()` sans valeur, rose de `compass()` qui tourne), mais pas sa mise en page de 240 px ni ses polices : les captures montrent l'écran de 128 px.
- `tools/board_validate.py` exécute le dessin sur la carte avec la bibliothèque du firmware (`steami.Screen`), récupère l'image de l'écran (128 px en gris, ou 240 px en couleur sur V1c) et la compare à la capture simulée.

## Organisation du dépôt

| Chemin | Contenu |
| --- | --- |
| `tutorials/*/main.py` | Programme à lancer sur la carte |
| `tutorials/*/screenshot.py` | Écran type, pour la galerie et la validation |
| `docs/mockups/` | Maquettes SVG de référence et [galerie générée](https://github.com/steamicc/micropython-steami-tutorials/blob/main/docs/mockups/README.md) |
| `docs/design-constraints.md` | Zones de l'écran et contraintes des widgets |
| `lib/`, `sim/` | Copie de simulation de `steami_screen` et simulateur Pillow (ordinateur seulement) |
| `validate.py`, `generate_report.py`, `tools/` | Outils de capture et de validation |

## Financement

Le développement de ce projet a été financé dans le cadre du projet I-NOVMICRO #2.

> Opération soutenue par l'État dans le cadre de l'AMI Compétences et Métiers d'Avenir du Programme France 2030, opéré par la Caisse des Dépôts, avec le soutien de la Région Sud.

<p>
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/france-2030.png" alt="France 2030" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/banque-des-territoires-caisse-des-depots.png" alt="Banque des Territoires – Caisse des Dépôts" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/region-sud.png" alt="Région Sud" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/campus-excellence-industrie-du-futur.png" alt="Campus d'excellence Industrie du Futur Sud" height="80">
</p>

## Licence

[GPL-3.0-or-later](LICENSE).

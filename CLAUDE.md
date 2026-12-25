# CLAUDE.md — Contexte projet tutoriels STeaMi

## Le projet

On crée des tutoriels MicroPython pour la carte **STeaMi** (https://www.steami.cc/), une carte éducative conçue par le L.A.B. (Laboratoire d'Aix-périmentation et de Bidouille) pour enseigner la programmation et l'expérimentation assistée par ordinateur au collège et au lycée.

- Repo d'exemples existants : https://github.com/steamicc/micropython-steami-sample
- Support MicroPython : https://github.com/steamicc/micropython-steami/tree/stm32-steami-rev1d-final
- Drivers : https://github.com/steamicc/micropython-steami-lib
- Design carte : https://github.com/steamicc/steami-reference-design
- Documentation : https://steamicc.notion.site/Documentation-1fd4a41b9b8f4899878e3d42887d2d78?pvs=74

---

## Hardware de la carte STeaMi

Trois releases matérielles : **V1a**, **V1b** et **V1c** (la V1c est la seule distribuée). Les capteurs
d'environnement et l'écran changent selon la release ; la couche `steami` de micropython-steami-lib
détecte la release et choisit la bonne puce (voir « API MicroPython »).

| Fonction | V1a / V1b | V1c |
|----------|-----------|-----|
| Écran | SSD1327 OLED 128×128, 16 gris | GC9A01 TFT rond 240×240, 16 couleurs |
| Température / humidité | WSEN-HIDS | BME280 |
| Pression | WSEN-PADS | BME280 |
| Lumière, couleur, geste | APDS9960 | **absent** |
| Distance | VL53L1X | VL53L1X |
| Accéléromètre, gyroscope | ISM330DL | ISM330DL |
| Magnétomètre, boussole | LIS2MDL | LIS2MDL |
| Batterie | BQ27441 | BQ27441 |
| Croix directionnelle | MCP23009E | MCP23009E |

Aucune carte n'a de HTS221 ni de LSM6DSL : ne pas les utiliser.

- **MCU** : STM32WB55 (Cortex-M4 64MHz + Cortex-M0+ pour BLE)
- **LED RGB** : 3 LEDs séparées (rouge=pyb.LED(1), verte=pyb.LED(2), bleue=pyb.LED(3)) — aussi accessibles via Pin("LED_RED"), Pin("LED_GREEN"), Pin("LED_BLUE")
- **Buzzer** : `from steami import tone, no_tone` (Timer 1 sur SPEAKER)
- **Boutons** : A, B, MENU sur le MCU + D-PAD (UP/DOWN/LEFT/RIGHT) sur l'expandeur MCP23009E — via `steami.Buttons`
- **BLE** : Bluetooth Low Energy via `aioble`
- **Connecteurs** : 2× Jacdac + 1× micro:bit + 1× Qwiic
- **Bus I2C** : I2C(1) = bus interne (capteurs on-board), I2C(3) = bus externe (connecteurs)
- **Bus SPI** : SPI(1) = bus interne (écran), SPI(2) = bus externe
- **USB** : drag & drop + série (REPL sur LPUART1, 115200 baud)
- **Batterie** : connecteur batterie LiPo

---

## Bibliothèque steami_screen — API haut niveau

**Sur la carte** : le paquet `steami_screen` de micropython-steami-lib, intégré au firmware
(v0.30.0+), utilisé via `steami.Screen`. Rien à copier dans `/lib`.

**Sur PC** : `lib/steami_screen.py` est une copie de simulation (Pillow, `sim/`) pour les
`screenshot.py`. Elle suit l'API du firmware (`gauge()` sans valeur, rose de `compass()` qui tourne)
mais garde la mise en page 128 px.

Écrans :
- **SSD1327** (128×128, GS4_HMSB) — V1a et V1b
- **GC9A01** (240×240, 16 couleurs) — V1c

**CRITICAL** : Appeler `screen.clear()` en début de boucle et `screen.show()` **une seule fois** à la fin.

### Initialisation sur la carte (toutes releases)

```python
from steami import Screen

screen = Screen()
screen.begin()  # en premier : le framebuffer V1c demande un gros bloc de RAM
```

### Propriétés utiles

```python
screen.center   # (cx, cy) — (64,64) sur 128px, (120,120) sur 240px
screen.radius   # rayon utile — 64 sur 128px, 120 sur 240px
```

### Widgets disponibles

```python
screen.title("Label")                            # texte centré en haut (y=20), max 16 chars
screen.subtitle("Ligne 1", "Ligne 2")            # texte centré en bas, max 1-2 lignes
screen.value(42, unit="mm", at="CENTER")         # grande valeur (scale×2), at="W"/"E" pour 2 valeurs
screen.bar(val, max_val=100)                     # barre de progression horizontale
screen.gauge(val, min_val=0, max_val=100)       # arc 270° + min/max seulement — APPELER AVANT title()
screen.value(val, unit="mm")                     # la valeur de la jauge : appel séparé
screen.graph(data, min_val=0, max_val=100)       # graphe scrollant (data = liste de floats)
screen.menu(items, selected=0)                   # liste avec surlignage — PAS de subtitle compatible
screen.compass(heading)                          # rose qui tourne de -heading (aiguille = nord) — immersif
screen.watch(hours, minutes, seconds=0)          # aiguilles analogiques — widget immersif seul
screen.face(expression, compact=False)           # visage ou signe vectoriel, jaune par défaut — immersif (peut avoir title+subtitle)
```

Expressions `face()` valides : `"happy"` `"sad"` `"surprised"` `"sleeping"` `"angry"` `"love"` `"neutral"` `"wink"` `"joy"` `"silly"` `"confused"` `"cool"` `"skull"`, et les signes `"yes"` `"no"` `"heart"`. Un tuple de 8 octets dessine un bitmap 8×8 personnel.

### Dessin bas niveau

```python
screen.text("txt", at="CENTER", scale=1)
screen.line(x1, y1, x2, y2)
screen.circle(x, y, r, fill=False)
screen.rect(x, y, w, h, fill=False)
screen.pixel(x, y)
screen.clear()   # efface tout en noir
screen.show()    # envoie le framebuf à l'écran
```

### Couleurs disponibles (steami_screen)

```python
from steami_screen import BLACK, DARK, GRAY, LIGHT, WHITE, GREEN, RED, YELLOW, BLUE
# BLACK=0, DARK~6, GRAY~9, LIGHT~11, WHITE=15 (valeurs GS4 pour SSD1327)
# GREEN/RED/YELLOW/BLUE : couleurs accentuées (dégradent en gris sur SSD1327)
```

---

## Tooling — workflow de développement

### Commandes principales

```bash
# Valider tous les tutoriels (SSIM ≥ 0.85 requis)
~/venv/bin/python3 validate.py

# Valider un seul tutoriel
~/venv/bin/python3 validate.py 04_circular_gauge

# Régénérer le rapport galerie (docs/mockups/README.md)
~/venv/bin/python3 generate_report.py

# Générer le screenshot d'un tutoriel
~/venv/bin/python3 tutorials/04_circular_gauge/screenshot.py
```

**ALWAYS** : après avoir modifié un SVG ou un `screenshot.py`, relancer `validate.py` pour vérifier le SSIM.

### Fichiers outils

| Fichier | Rôle |
|---------|------|
| `validate.py` | Lance chaque `screenshot.py`, rasterise le SVG, calcule le SSIM |
| `generate_report.py` | Génère `docs/mockups/README.md` — galerie HTML 2 colonnes |
| `sim/sim_backend.py` | Backend Pillow pour simuler l'écran sur PC |
| `lib/steami_screen.py` | Copie de simulation de `steami_screen` (PC seulement ; la carte utilise celle du firmware) |
| `lib/steami_ssd1327.py` | Ancien wrapper SSD1327 (remplacé par `steami_screen.SSD1327Display` du firmware) |
| `lib/steami_gc9a01.py` | Ancien wrapper GC9A01 (remplacé par `steami_screen.GC9A01Display` du firmware) |
| `tools/board_validate.py` | Exécute le `draw()` de chaque `screenshot.py` sur la carte via `steami.Screen`, compare l'image |
| `lib/steami_colors.py` | Constantes couleurs |
| `docs/design-constraints.md` | Zones de layout, contraintes widgets (2 écrans) |
| `docs/layout-zones.svg` | Schéma SVG comparatif 128×128 vs 240×240 |
| `docs/mockups/README.md` | Galerie générée — NE PAS ÉDITER MANUELLEMENT |

### Pattern screenshot.py — REQUIRED pour chaque tutoriel

**CRITICAL** : tout nouveau tutoriel doit avoir ce fichier `screenshot.py`.

```python
METADATA = {
    "title": "Nom affiché dans la galerie",
    "widget": "screen.gauge(val, min_val, max_val) + screen.value(val, unit)",
    "description": "Description courte en anglais",
}

import sys, os
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(root, "lib"))
sys.path.insert(0, os.path.join(root, "sim"))

from steami_screen import Screen, GREEN   # importer les couleurs nécessaires
from sim_backend import SimBackend

backend = SimBackend(128, 128, scale=3)   # scale=3 pour PNG lisible
screen = Screen(backend)

# --- Même code que main.py, avec des valeurs fixes ---
screen.clear()
screen.title("Title")
screen.value(42, unit="mm")
screen.show()

out_dir = os.path.join(root, "docs", "mockups")
out_path = os.path.join(out_dir, "04_circular_gauge_sim.png")
backend.save(out_path)
print("Saved:", out_path)
```

### Pattern mockup SVG — REQUIRED pour chaque tutoriel

**CRITICAL** : le fichier `docs/mockups/{name}.svg` est la référence de validation SSIM.
- Viewbox 200×200, clipPath sur cercle r=95, cx=cy=100
- Couleurs : `#000` fond, `#999` GRAY, `#bbb` LIGHT, `#fff` WHITE, `#7f7` GREEN, `#f55` RED, etc.
- **Facteur SVG** : les coordonnées écran 128px → coordonnées SVG via `(coord_px / 128) × 200`
- Titre positionné à `y=43` (≈ y=20 px écran × 200/128 + 12 pour baseline)

---

## Tutoriels réalisés (15/15 PASS)

| Dossier | Widget principal | Capteur/composant |
|---------|-----------------|-------------------|
| `01_temperature` | `value()` | `Temperature` (BME280 / WSEN-HIDS) |
| `02_battery` | `value()` + `bar()` | BQ27441 état de charge |
| `03_comfort_dual` | `value("W")` + `value("E")` | `Temperature` + `Humidity` |
| `04_circular_gauge` | `gauge()` + `value()` | VL53L1X distance |
| `05_scrolling_graph` | `graph()` | VL53L1X historique |
| `06_dpad_menu` | `menu()` | `Buttons` (D-PAD) |
| `07_compass` | `compass()` | `Compass` (LIS2MDL) |
| `08_smiley_angry` | `face("angry")` | — |
| `08_smiley_happy` | `face("happy")` | — |
| `08_smiley_love` | `face("love")` | — |
| `08_smiley_reactive` | `face(expr)` | VL53L1X distance → expression |
| `08_smiley_sad` | `face("sad")` | — |
| `08_smiley_sleeping` | `face("sleeping")` | — |
| `08_smiley_surprised` | `face("surprised")` | — |
| `09_watch` | `watch()` | RTC / horloge |

---

## Ce qu'il reste à faire

### Série "Projets combinés" (PAS ENCORE CODÉS)

| # | Projet | Composants |
|---|--------|-----------|
| 1 | Theremin lumineux | Distance → fréquence buzzer + `bar()` |
| 2 | Feux tricolores | LED RGB + boutons + distance → machine à états |
| 3 | Gardien de salle | Distance + LED + buzzer → alarme avec seuil |
| 4 | Station confort | Temp + humidité → indice de confort + `gauge()` |
| 5 | Luxmètre scientifique | Lumière → `graph()` scrollant + série |
| 6 | Talkie-Walkie Morse | BLE + boutons + buzzer |
| 7 | Radar de poche | Servo + distance → vue radar |
| 8 | Robot expressif | KS4034F + `face()` + sons |

### Série "Explorations" — patterns non couverts (PAS ENCORE CODÉS)

| # | Sujet | Lacune comblée |
|---|-------|---------------|
| 1 | Proximité APDS9960 | Mode proximité (0-255) jamais montré |
| 2 | GPIO extension | Pins P0-P16, ADC jamais exploités |
| 3 | Capteur externe Qwiic | I2C(3) jamais illustré |
| 4 | Multitâche asyncio | `async/await`, `asyncio.gather()` |
| 5 | Interruptions (IRQ) | `Pin.irq()`, `mcp.interrupt_on_change()` |
| 6 | Machine à états | enum d'états, transitions |
| 7 | Enregistreur de données | `open()`/`write()` flash + CSV + timestamps RTC |
| 8 | Console série bidirectionnelle | `sys.stdin`/`input()` depuis le PC |
| 9 | Palette de gris | 16 niveaux, `display.lookup()` |

---

## API MicroPython — Patterns vérifiés

Passer par la couche `steami` (firmware v0.28.0+) : le même code tourne sur V1a, V1b et V1c.
Voir https://github.com/steamicc/micropython-steami-lib/blob/main/lib/steami/README.md

### Capteurs
```python
from steami import Temperature, Humidity, Pressure, Distance, Battery, Compass

t = Temperature()
if not t.begin():          # False si le capteur ne répond pas ; t.error() dit pourquoi
    print(t.error())
t.read()                   # °C, nan sans capteur ; t.chip() = "BME280" sur V1c
Humidity().read()          # % RH, nan sans capteur
Pressure().read()          # hPa
Distance().read()          # mm, -1 sans cible ou sans capteur
b = Battery()
b.percent(); b.voltage()   # %, V (nan sans batterie)
Compass().heading()        # degrés depuis le nord, carte à plat ; calibrate(12)
```

`Light`, `Color`, `Gesture` (APDS9960) n'existent que sur V1a/V1b : sur V1c `begin()` renvoie False (E20).
Les widgets affichent `--` pour une valeur `nan` (firmware v0.32.5+).

### Boutons et D-PAD
```python
from steami import Buttons
buttons = Buttons()
buttons.begin()
buttons.was_pressed("UP")   # True une fois par appui : "A", "B", "MENU", "UP", "DOWN", "LEFT", "RIGHT"
buttons.is_pressed("A")
```

### LED RGB et buzzer
```python
import pyb
led_rouge = pyb.LED(1)  # pyb.LED(2)=vert, pyb.LED(3)=bleu
led_rouge.on() ; led_rouge.off()

from steami import tone, no_tone
tone(440)       # jusqu'à no_tone()
tone(880, 200)  # 200 ms, sans bloquer
```

### Écran — fonctions bas niveau (sans steami_screen)
```python
display.fill(0)
display.text("texte", x, y, couleur)
display.framebuf.fill_rect(x, y, w, h, couleur)
display.framebuf.hline(x, y, w, couleur)
display.framebuf.vline(x, y, h, couleur)
display.show()
```

---

## Conventions de code

- **Langue du code** : anglais pour les commentaires et noms de fonctions
- **Langue des textes écran** : anglais sans accents (limitation ASCII 7-bit du driver)
- **Fichiers autonomes** : chaque `main.py` contient tout (pas de module partagé)
- **Toutes releases** : capteurs via la couche `steami`, écran via `steami.Screen` ; gérer l'absence de capteur (`nan`, `-1`)
- **Pattern capteur** : étape 1 (écran) → 2 (capteur) → 3 (lire) → 4 (afficher) → 5 (boucle)
- **Sleep** : 0.5s par défaut, 0.1s pour les boutons, 2s pour la batterie
- **Print série** : toujours en parallèle de l'affichage écran

## Contenu existant dans le repo upstream (ne pas dupliquer)

| Dossier | Contenu |
|---------|---------|
| LED/blink | Cycle RGB avec affichage texte |
| BUTTON/set_led_on | Bouton → LED |
| SCREEN/steami_faces | Smileys bitmap 8×8 scalés |
| SCREEN/steami_animation | Animation |
| SENSOR/show_distance | VL53L1X → écran |
| SENSOR/show_luminosity | APDS9960 → écran |
| SENSOR/show_temp_humidity | HTS221 → écran |
| SENSOR/show_fuel_gauge | BQ27441 → écran |
| GAME/snake | Snake dans cercle |
| BLE/STeaMi_adv | Advertising BLE |
| BLE/STeaMi_talk | Communication bidirectionnelle |
| DEMO/ | Menu combiné (sensors, buzzer, LED, screen, button) |
| ROBOT/KS4034F/ | Moteurs, suivi de ligne, ultrason |

## Commandes utiles

```bash
# Copier un script sur la carte
mpremote connect auto fs cp tutorials/01_temperature/main.py :main.py
mpremote connect auto reset

# Ouvrir le REPL
mpremote connect auto

# Lister les fichiers sur la carte
mpremote connect auto fs ls
```

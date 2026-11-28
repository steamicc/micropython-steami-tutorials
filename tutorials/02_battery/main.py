"""
Tutorial 02 — Battery
Displays the BQ27441 battery level with a progress bar.

Runs on every release (V1a, V1b, V1c): steami.Battery reads the BQ27441 fuel
gauge, and steami.Screen draws on the screen of the board. Without a battery
the gauge does not answer: the screen then shows "--".
Firmware: micropython-steami-lib v0.35.0 or later.
"""

import math
from time import sleep

from steami import Battery, Screen
from steami_screen import GREEN

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- Sensor setup ---
battery = Battery()
if battery.begin():
    print("Battery gauge:", battery.chip())
else:
    print("No battery gauge:", battery.error())

# --- Main loop ---
while True:
    pct = battery.percent()  # 0 to 100, 0 without a battery
    volts = battery.voltage()  # volts, nan without a battery

    if battery.is_available() and not math.isnan(volts):
        charge = f"{pct}%"
        millivolts = f"{round(volts * 1000)} mV"
    else:
        charge = "--%"
        millivolts = "-- mV"

    screen.clear()
    screen.title("Battery")
    screen.value(charge, y_offset=-15)
    screen.bar(pct, y_offset=-12, color=GREEN)
    screen.subtitle(millivolts, "BQ27441")
    screen.show()

    print("Battery:", charge, millivolts)
    sleep(1)

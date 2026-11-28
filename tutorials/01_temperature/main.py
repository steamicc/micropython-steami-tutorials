"""
Tutorial 01 — Temperature
Displays the board temperature on the round screen.

Runs on every release (V1a, V1b, V1c): steami.Temperature reads the BME280
on a V1c and the WSEN-HIDS on a V1a or V1b, and steami.Screen draws on the
screen of the board (240 px colour on V1c, 128 px grey on V1a/V1b).
Firmware: micropython-steami-lib v0.35.0 or later.
"""

import math
from time import sleep_ms

from steami import Screen, Temperature

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- Sensor setup ---
temperature = Temperature()
if temperature.begin():
    print("Temperature sensor:", temperature.chip())
else:
    print("No temperature sensor:", temperature.error())

# --- Main loop ---
while True:
    temp = temperature.read()  # degrees Celsius, nan without a sensor

    screen.clear()
    screen.title("Temperature")
    screen.value(round(temp, 1), unit="C")  # nan is shown as "--"
    screen.subtitle(temperature.chip() or "No sensor")
    screen.show()

    if not math.isnan(temp):
        print(f"Temperature: {temp:.1f} C")
    sleep_ms(500)

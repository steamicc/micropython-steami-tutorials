"""
Tutorial 03 — Comfort (dual display)
Shows temperature and humidity side by side with a comfort indicator.

Runs on every release (V1a, V1b, V1c): steami.Temperature and steami.Humidity
read the BME280 on a V1c and the WSEN-HIDS on a V1a or V1b. The separator is
drawn from screen.center and screen.radius, so it fits both the 128 px and the
240 px screen.
Firmware: micropython-steami-lib v0.35.0 or later.
"""

import math
from time import sleep

from steami import Humidity, Screen, Temperature
from steami_screen import DARK, GREEN

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- Sensor setup ---
temperature = Temperature()
humidity = Humidity()
if temperature.begin() and humidity.begin():
    print("Sensor:", temperature.chip())
else:
    print("No sensor:", temperature.error() or humidity.error())


def comfort_label(temp, hum):
    """Simple comfort index based on temperature and humidity."""
    if math.isnan(temp) or math.isnan(hum):
        return "No sensor"
    if 20 <= temp <= 26 and 30 <= hum <= 60:
        return "Comfortable"
    elif temp < 18 or hum < 20:
        return "Too dry/cold"
    else:
        return "Uncomfortable"


# --- Main loop ---
while True:
    temp = round(temperature.read(), 1)  # nan without a sensor
    hum = humidity.read()  # nan without a sensor
    if not math.isnan(hum):
        hum = round(hum)  # whole percent (round() of nan would fail)
    label = comfort_label(temp, hum)

    cx, cy = screen.center
    half = screen.radius // 2  # the separator spans half the screen height

    screen.clear()
    screen.title("Comfort")
    screen.line(cx, cy - half, cx, cy + half, color=DARK)
    screen.value(temp, unit="°C", at="W", label="TEMP")  # nan is shown as "--"
    screen.value(hum, unit="%", at="E", label="HUM")
    screen.subtitle(label, temperature.chip(), color=GREEN)
    screen.show()

    print("Comfort:", temp, "C", hum, "%", label)
    sleep(1)

"""
Tutorial 05 — Scrolling Graph
Displays the VL53L1X distance with a scrolling line graph.

This tutorial used the APDS-9960 light sensor, which only V1a and V1b have.
It now graphs the distance, measured on every release (V1a, V1b, V1c): move a
hand in front of the sensor to draw the curve. A reading without a target is
kept as nan: the curve leaves a gap there and the value shows "--".
Firmware: micropython-steami-lib v0.35.0 or later.
"""

from time import sleep

from steami import Distance, Screen

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- Sensor setup ---
distance = Distance()
if distance.begin():
    print("Distance sensor:", distance.chip())
else:
    print("No distance sensor:", distance.error())

# --- Data buffer (scrolling window) ---
MAX_POINTS = 20
data = []

# --- Main loop ---
while True:
    dist = distance.read()  # mm, -1 without a target or a sensor
    data.append(dist if dist >= 0 else float("nan"))
    if len(data) > MAX_POINTS:
        data.pop(0)

    screen.clear()
    screen.title("Dist. (mm)")
    screen.graph(data, min_val=0, max_val=1000)
    screen.subtitle("VL53L1X", "20s window")
    screen.show()

    print("Distance:", dist, "mm")
    sleep(1)

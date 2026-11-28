"""
Tutorial 04 — Circular Gauge
Displays VL53L1X time-of-flight distance with an arc gauge.

Runs on every release (V1a, V1b, V1c): steami.Distance reads the VL53L1X.
gauge() draws the arc only (with its min and max): the value is drawn by a
separate value() call. Without a target in range the sensor gives -1, shown
as "--".
Firmware: micropython-steami-lib v0.35.0 or later.
"""

from time import sleep_ms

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

MAX_DIST = 500  # mm, the end of the gauge

# --- Main loop ---
while True:
    dist = distance.read()  # mm, -1 without a target or a sensor

    screen.clear()
    screen.gauge(max(dist, 0), min_val=0, max_val=MAX_DIST)
    screen.title("Distance")
    screen.value(dist if dist >= 0 else "--", unit="mm")
    screen.subtitle("VL53L1X ToF")
    screen.show()

    print("Distance:", dist, "mm")
    sleep_ms(200)

"""
Tutorial 08 — Reactive Smiley
Displays face expressions that react to distance sensor input.

Runs on every release (V1a, V1b, V1c): steami.Distance reads the VL53L1X.
Bring a hand closer to the sensor to change the mood. Without a target in
range the sensor gives -1: the face then falls asleep.
Firmware: micropython-steami-lib v0.35.0 or later.
"""

from time import sleep_ms

from steami import Distance, Screen
from steami_screen import GREEN, LIGHT, RED, YELLOW

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- Sensor setup ---
distance = Distance()
if distance.begin():
    print("Distance sensor:", distance.chip())
else:
    print("No distance sensor:", distance.error())


def choose_expression(dist):
    """Pick a face based on distance (mm), -1 when nothing is seen."""
    if dist < 0:
        return "sleeping", "NOBODY", LIGHT
    elif dist < 50:
        return "surprised", "SURPRISED", YELLOW
    elif dist < 150:
        return "happy", "HAPPY", GREEN
    elif dist < 300:
        return "sleeping", "SLEEPING", LIGHT
    else:
        return "sad", "SAD", RED


# --- Main loop ---
while True:
    dist = distance.read()  # mm, -1 without a target or a sensor
    expr, label, color = choose_expression(dist)

    screen.clear()
    screen.title("Mood")
    screen.face(expr, compact=True, color=color)
    screen.subtitle(label, f"dist:{dist}mm" if dist >= 0 else "dist:--")
    screen.show()

    print("Distance:", dist, "mm ->", label)
    sleep_ms(200)

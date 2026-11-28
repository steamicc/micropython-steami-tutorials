"""
Tutorial 07 — Compass
Displays a compass rose whose needle points to the north (LIS2MDL).

Runs on every release (V1a, V1b, V1c): steami.Compass reads the LIS2MDL
magnetometer. Hold the board flat, screen up. heading() is in degrees clockwise
from north; compass() turns the whole rose so that the needle and the N show
the real north.

Press MENU to calibrate for 12 seconds: turn the board slowly in every
direction meanwhile. The calibration lives in RAM and is lost on reset.
Firmware: micropython-steami-lib v0.35.0 or later (the rose turns since then).
"""

import math
from time import sleep_ms

from steami import Buttons, Compass, Screen, Steami

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- Sensor setup ---
compass = Compass()
buttons = Buttons()
if compass.begin():
    # Smooth the heading: the raw value jitters by a few degrees on a still board.
    Steami.lis2mdl().set_heading_filter(0.2)
    print("Compass ready. Press MENU to calibrate (12 s).")
else:
    print("No compass:", compass.error())
buttons.begin()

# --- Main loop ---
while True:
    if buttons.was_pressed("MENU"):
        screen.clear()
        screen.title("Calibration")
        screen.subtitle("Turn the board", "in every way")
        screen.show()
        compass.calibrate(12)  # blocks for 12 s
        print("Calibration done.")

    heading = compass.heading()  # nan without a sensor: no needle is drawn

    screen.clear()
    screen.compass(heading)
    screen.show()

    if not math.isnan(heading):
        print("Heading:", round(heading) % 360, "deg", compass.direction())
    sleep_ms(50)

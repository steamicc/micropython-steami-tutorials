"""
Tutorial 09 — Analog Watch
Displays an analog clock face using the built-in RTC.

Runs on every release (V1a, V1b, V1c): the RTC is in the microcontroller.
It does not know the time of day until it is set: set it from the computer
with `mpremote rtc --set` before running the program.
Firmware: micropython-steami-lib v0.35.0 or later.
"""

from time import sleep_ms

from machine import RTC
from steami import Screen

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- RTC setup ---
rtc = RTC()

# --- Main loop ---
while True:
    _, _, _, _, h, m, s, _ = rtc.datetime()

    screen.clear()
    screen.watch(h, m, s)
    screen.show()

    print(f"Time: {h:02d}:{m:02d}:{s:02d}")
    sleep_ms(500)

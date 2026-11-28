"""
Tutorial 06 — D-pad Menu
Displays a scrollable menu navigated with the D-pad buttons.

Runs on every release (V1a, V1b, V1c): steami.Buttons reads the D-pad on the
MCP23009E expander, and A, B and MENU on the microcontroller. UP and DOWN move
the selection, A prints the selected item on the serial console.
The items name functions that every release has.
Firmware: micropython-steami-lib v0.35.0 or later.
"""

from time import sleep_ms

from steami import Buttons, Screen

# --- Screen setup (first: its frame buffer needs one large block of RAM) ---
screen = Screen()
screen.begin()

# --- Buttons setup ---
buttons = Buttons()
if not buttons.begin():
    print("D-pad unavailable:", buttons.error())

# --- Menu items ---
items = ["Temperature", "Humidity", "Distance", "Pressure", "Battery", "Compass"]
selected = 0

# --- Main loop ---
while True:
    # was_pressed() is True once per press: no need to wait for the release.
    if buttons.was_pressed("UP"):
        selected = (selected - 1) % len(items)
    if buttons.was_pressed("DOWN"):
        selected = (selected + 1) % len(items)
    if buttons.was_pressed("A"):
        print("Selected:", items[selected])

    screen.clear()
    screen.title("Menu")
    screen.menu(items, selected=selected)
    screen.show()

    sleep_ms(50)

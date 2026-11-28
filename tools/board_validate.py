#!/usr/bin/env python3
"""
Board validation for steami_screen tutorials.

For each tutorial, runs the drawing code on the real STeaMi hardware via
mpremote, dumps the GS4_HMSB framebuffer, decodes it to PNG, and compares
the board render against the simulator PNG and the SVG reference.

This lets you verify that steami_screen behaves correctly on real hardware.

The drawing code runs on the steami_screen library frozen in the firmware,
through steami.Screen: the 128 px grey SSD1327 on V1a/V1b, the 240 px colour
GC9A01 on V1c (firmware micropython-steami-lib v0.35.0 or later). The local
lib/ copy is only used by the PC simulator: frozen modules come before /lib on
the board, so uploading it would change nothing.

Prerequisites:
    pip install mpremote Pillow numpy scikit-image cairosvg
    The board must be connected via USB.

Usage:
    python tools/board_validate.py                    # validate all tutorials
    python tools/board_validate.py 04_circular_gauge  # one tutorial
    python tools/board_validate.py --threshold 0.60   # custom threshold

Note on expected scores:
    Board vs sim: ~0.60–0.80 (board uses 8x8 pixel font, sim uses TrueType)
    Board vs ref: ~0.55–0.75
    These differences are normal and expected — the board score shows the real
    rendering gap between the hardware and the simulation. On a V1c the board
    draws the 240 px layout with the Spleen fonts, so expect lower scores.
"""

import argparse
import importlib.util
import inspect
import os
import subprocess
import sys
import tempfile
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCKUPS_DIR = os.path.join(ROOT, "docs", "mockups")
TUTORIALS_DIR = os.path.join(ROOT, "tutorials")
LIB_DIR = os.path.join(ROOT, "lib")

# Add lib/ to path so we can load screenshot.py modules that import steami_screen
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

DEFAULT_THRESHOLD = 0.50

# Board runner template — injected with the draw() body, runs via mpremote.
# steami.Screen picks the screen of the release; the frame of its driver is
# printed in hex by chunks (a single hex string of the 28 800-byte V1c frame
# would need too much RAM), after its size and, on the GC9A01, its palette.
_BOARD_TEMPLATE = """\
from binascii import hexlify
from steami import Screen, Steami
from steami_screen import (
    BLACK, DARK, GRAY, LIGHT, WHITE, GREEN, RED, YELLOW, BLUE
)

screen = Screen()
if not screen.begin():
    print("ERROR: no screen:", screen.error())
    raise SystemExit

{draw_body}

# --- Framebuffer dump (GS4_HMSB: 8192 bytes on 128 px, 28800 on 240 px) ---
raw = Steami.display()._raw
print("SIZE:%dx%d" % (raw.width, raw.height))
if screen.chip() == "GC9A01":
    from gc9a01 import PALETTE
    print("PAL:" + ",".join("%d.%d.%d" % c for c in PALETTE))
buf = memoryview(raw.buffer)
print("FB:", end="")
for i in range(0, len(buf), 256):
    print(hexlify(buf[i:i + 256]).decode(), end="")
print()
"""


# ---------------------------------------------------------------------------
# Tutorial discovery
# ---------------------------------------------------------------------------

def find_tutorials():
    """Discover all tutorials that have a screenshot.py with a draw() function."""
    tutorials = []
    if not os.path.isdir(TUTORIALS_DIR):
        return tutorials
    for name in sorted(os.listdir(TUTORIALS_DIR)):
        screenshot = os.path.join(TUTORIALS_DIR, name, "screenshot.py")
        if os.path.isfile(screenshot):
            tutorials.append(name)
    return tutorials


# ---------------------------------------------------------------------------
# Draw body extraction
# ---------------------------------------------------------------------------

def load_draw_body(screenshot_path):
    """Load screenshot.py and extract the body of its draw() function.

    Returns the dedented function body as a string (without the def line).
    """
    spec = importlib.util.spec_from_file_location("_scr", screenshot_path)
    mod = importlib.util.module_from_spec(spec)
    # Prevent __name__ == "__main__" block from executing
    mod.__name__ = "_scr"
    spec.loader.exec_module(mod)

    if not hasattr(mod, "draw"):
        raise AttributeError(
            f"screenshot.py has no draw() function: {screenshot_path}\n"
            "Run refactoring first (see tools/board_validate.py docs)."
        )

    src = inspect.getsource(mod.draw)
    lines = src.splitlines()
    # Skip first line ("def draw(screen):") and dedent the body
    body = textwrap.dedent("\n".join(lines[1:]))
    return body.strip()


# ---------------------------------------------------------------------------
# Board script construction and execution
# ---------------------------------------------------------------------------

def build_board_script(draw_body):
    """Build the self-contained MicroPython script to run on the board."""
    return _BOARD_TEMPLATE.format(draw_body=draw_body)


def parse_board_output(stdout):
    """Return (dump, error) from what the board script printed.

    dump is a dict with "hex" (the frame), "width", "height" and "palette"
    (a list of 16 RGB tuples on the GC9A01, None on the grey SSD1327).
    """
    dump = {"hex": None, "width": 128, "height": 128, "palette": None}
    for line in stdout.splitlines():
        if line.startswith("SIZE:"):
            width, height = line[5:].strip().split("x")
            dump["width"], dump["height"] = int(width), int(height)
        elif line.startswith("PAL:"):
            dump["palette"] = [
                tuple(int(v) for v in color.split("."))
                for color in line[4:].strip().split(",")
            ]
        elif line.startswith("FB:"):
            dump["hex"] = line[3:].strip()
    if dump["hex"] is None:
        # No FB: line found — show what the board printed for debugging
        return None, f"No 'FB:' line in board output:\n{stdout.strip()}"
    return dump, None


def run_on_board(script):
    """Write script to a temp file, run via mpremote, return (dump, error)."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, prefix="steami_cap_"
    ) as f:
        f.write(script)
        tmp_path = f.name

    try:
        result = subprocess.run(
            ["mpremote", "connect", "auto", "run", tmp_path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            return None, result.stderr.strip() or result.stdout.strip()

        return parse_board_output(result.stdout)

    except subprocess.TimeoutExpired:
        return None, "mpremote timed out (30s)"
    except FileNotFoundError:
        return None, "mpremote not found — install with: pip install mpremote"
    finally:
        os.unlink(tmp_path)


# ---------------------------------------------------------------------------
# GS4_HMSB framebuffer decoding
# ---------------------------------------------------------------------------

def gs4_hmsb_to_image(hex_data, width=128, height=128, palette=None):
    """Decode a GS4_HMSB hex dump to a PIL RGB image.

    GS4_HMSB: 4 bits per pixel, high nibble = left pixel.
    Each byte encodes two adjacent pixels. Without a palette a pixel is a
    grey level (SSD1327); with one it is an index into it (GC9A01).
    """
    import numpy as np
    from PIL import Image

    raw = bytes.fromhex(hex_data)
    expected = (width + 1) // 2 * height
    if len(raw) != expected:
        raise ValueError(f"Expected {expected} bytes, got {len(raw)}")

    data = np.frombuffer(raw, dtype=np.uint8).reshape(height, (width + 1) // 2)
    levels = np.empty((height, data.shape[1] * 2), dtype=np.uint8)
    levels[:, 0::2] = data >> 4    # high nibble → left pixel
    levels[:, 1::2] = data & 0x0F  # low nibble  → right pixel
    levels = levels[:, :width]

    if palette is None:
        grey = levels * 17  # 0-15 → 0-255
        return Image.fromarray(grey, "L").convert("RGB")
    lut = np.array(palette, dtype=np.uint8)
    return Image.fromarray(lut[levels], "RGB")


# ---------------------------------------------------------------------------
# Image comparison (reused from validate.py logic)
# ---------------------------------------------------------------------------

def structural_similarity(img_path_a, img_path_b):
    """Compute SSIM or pixel-MAE similarity between two image files."""
    try:
        from PIL import Image
        import numpy as np
        from skimage.metrics import structural_similarity as ssim

        img_a = np.array(Image.open(img_path_a).convert("RGB"))
        img_b = np.array(Image.open(img_path_b).convert("RGB"))

        if img_a.shape != img_b.shape:
            from PIL import Image as _I
            min_h = min(img_a.shape[0], img_b.shape[0])
            min_w = min(img_a.shape[1], img_b.shape[1])
            img_a = np.array(_I.open(img_path_a).convert("RGB").resize((min_w, min_h)))
            img_b = np.array(_I.open(img_path_b).convert("RGB").resize((min_w, min_h)))

        score = ssim(img_a, img_b, channel_axis=-1)
        return score, "SSIM"
    except ImportError:
        return _pixel_similarity(img_path_a, img_path_b), "pixel-MAE"


def _pixel_similarity(img_path_a, img_path_b):
    from PIL import Image
    img_a = Image.open(img_path_a).convert("RGB")
    img_b = Image.open(img_path_b).convert("RGB")
    size = (min(img_a.width, img_b.width), min(img_a.height, img_b.height))
    img_a = img_a.resize(size)
    img_b = img_b.resize(size)
    pa = list(img_a.getdata())
    pb = list(img_b.getdata())
    total = sum(abs(a[i] - b[i]) for a, b in zip(pa, pb) for i in range(3))
    return 1.0 - total / (255 * 3 * len(pa))


def generate_diff_image(img_path_a, img_path_b, out_path):
    """Save an amplified difference image (×5) between two files."""
    from PIL import Image
    img_a = Image.open(img_path_a).convert("RGB")
    img_b = Image.open(img_path_b).convert("RGB")
    size = (min(img_a.width, img_b.width), min(img_a.height, img_b.height))
    img_a = img_a.resize(size)
    img_b = img_b.resize(size)
    pa, pb = list(img_a.getdata()), list(img_b.getdata())
    diff = [
        tuple(min(255, abs(a[i] - b[i]) * 5) for i in range(3))
        for a, b in zip(pa, pb)
    ]
    diff_img = Image.new("RGB", size)
    diff_img.putdata(diff)
    diff_img.save(out_path)


# ---------------------------------------------------------------------------
# Per-tutorial validation
# ---------------------------------------------------------------------------

def validate_tutorial(tutorial_name, threshold):
    """Capture board render and compare with sim + ref. Returns True if PASS."""
    print(f"\n--- {tutorial_name} ---")

    screenshot_path = os.path.join(TUTORIALS_DIR, tutorial_name, "screenshot.py")
    if not os.path.isfile(screenshot_path):
        print("  ERROR: no screenshot.py found")
        return False

    # Step 1: Extract draw() body
    print("  [1/4] Extracting draw() from screenshot.py...")
    try:
        draw_body = load_draw_body(screenshot_path)
    except AttributeError as e:
        print(f"  ERROR: {e}")
        return False

    # Step 2: Run on board and get framebuffer
    print("  [2/4] Running on board (mpremote)...")
    script = build_board_script(draw_body)
    dump, err = run_on_board(script)
    if dump is None:
        print(f"  ERROR: {err}")
        return False
    print(
        f"  Received {len(dump['hex']) // 2} bytes from board "
        f"({dump['width']}x{dump['height']})"
    )

    # Step 3: Decode and save board PNG
    print("  [3/4] Decoding framebuffer...")
    try:
        board_img = gs4_hmsb_to_image(
            dump["hex"], dump["width"], dump["height"], dump["palette"]
        )
    except (ValueError, Exception) as e:
        print(f"  ERROR decoding framebuffer: {e}")
        return False

    board_png = os.path.join(MOCKUPS_DIR, f"{tutorial_name}_board.png")
    board_img.save(board_png)
    print(f"  Saved: {board_png}")

    # Step 4: Compare
    print("  [4/4] Comparing...")
    results = {}

    sim_png = os.path.join(MOCKUPS_DIR, f"{tutorial_name}_sim.png")
    if os.path.isfile(sim_png):
        score, method = structural_similarity(board_png, sim_png)
        status = "PASS" if score >= threshold else "FAIL"
        results["board_vs_sim"] = (score, method, status)
        diff_path = os.path.join(MOCKUPS_DIR, f"{tutorial_name}_board_diff.png")
        generate_diff_image(board_png, sim_png, diff_path)
        print(f"  board vs sim : {score:.4f} ({method}) — {status}")
    else:
        print("  board vs sim : SKIP (no sim PNG, run validate.py first)")

    ref_png = os.path.join(MOCKUPS_DIR, f"{tutorial_name}_ref.png")
    if os.path.isfile(ref_png):
        score, method = structural_similarity(board_png, ref_png)
        status = "PASS" if score >= threshold else "FAIL"
        results["board_vs_ref"] = (score, method, status)
        print(f"  board vs ref : {score:.4f} ({method}) — {status}")
    else:
        print("  board vs ref : SKIP (no ref PNG, run validate.py first)")

    # Overall: pass if at least one comparison passes
    if not results:
        print("  No comparisons available (run validate.py first)")
        return True  # board capture itself succeeded

    return any(v[2] == "PASS" for v in results.values())


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Validate steami_screen tutorials on real hardware"
    )
    parser.add_argument(
        "tutorials", nargs="*",
        help="Tutorial names to validate (default: all)"
    )
    parser.add_argument(
        "--threshold", type=float, default=DEFAULT_THRESHOLD,
        help=f"SSIM threshold for board comparisons (default: {DEFAULT_THRESHOLD})"
    )
    parser.add_argument(
        "--list", action="store_true",
        help="List available tutorials and exit"
    )
    args = parser.parse_args()

    all_tutorials = find_tutorials()

    if args.list:
        print("Available tutorials:")
        for t in all_tutorials:
            print(f"  {t}")
        return

    tutorials = args.tutorials if args.tutorials else all_tutorials
    if not tutorials:
        print("No tutorials found.")
        return

    print(
        f"\nBoard validation: {len(tutorials)} tutorial(s), "
        f"threshold={args.threshold}"
    )
    print("Note: board vs sim scores ~0.60–0.80 are normal (font differences)")

    results = {}
    for name in tutorials:
        if name not in all_tutorials:
            print(f"\nWARNING: tutorial '{name}' not found, skipping")
            continue
        results[name] = validate_tutorial(name, args.threshold)

    # Summary
    print("\n" + "=" * 40)
    print("BOARD VALIDATION SUMMARY")
    print("=" * 40)
    passed = sum(1 for v in results.values() if v)
    failed = sum(1 for v in results.values() if not v)
    for name, ok in results.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    print(f"\n{passed} passed, {failed} failed out of {len(results)}")

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()

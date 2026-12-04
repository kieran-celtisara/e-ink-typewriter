"""Smoke test for the 6 inch panel: clear it, then draw a test card. Run on the Pi."""

import sys
import time

from IT8951 import constants
from IT8951.display import AutoEPDDisplay
from PIL import ImageDraw, ImageFont

VCOM = float(sys.argv[1]) if len(sys.argv) > 1 else -2.81

t0 = time.monotonic()
display = AutoEPDDisplay(vcom=VCOM)
print(f"init: {time.monotonic() - t0:.2f}s, panel {display.width}x{display.height}, vcom {display.epd.get_vcom()}")

t0 = time.monotonic()
display.clear()
print(f"clear (INIT mode): {time.monotonic() - t0:.2f}s")

font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 44)
draw = ImageDraw.Draw(display.frame_buf)
draw.rectangle((20, 20, display.width - 21, display.height - 21), outline=0, width=4)
draw.text((60, 60), "Hello from the typewriter", font=font, fill=0)
draw.text((60, 130), "The quick brown fox jumps over the lazy dog.", font=font, fill=0)
for i, grey in enumerate(range(0, 256, 16)):
    draw.rectangle((60 + i * 80, 260, 60 + i * 80 + 70, 340), fill=grey, outline=0)

t0 = time.monotonic()
display.draw_full(constants.DisplayModes.GC16)
print(f"draw_full GC16: {time.monotonic() - t0:.2f}s")
display.epd.sleep()

"""Time the 6 inch panel's update modes. Run on the Pi: .venv/bin/python tools/panel_spike.py [vcom] [updates]

For each mode and region it sends `updates` alternating images and measures the time from sending
the image until the controller reports ready again. Prints a table (also saved to out/panel_spike.txt).
"""

import statistics
import sys
import time

from IT8951.constants import DisplayModes, PixelModes
from IT8951.display import AutoEPDDisplay
from PIL import Image, ImageDraw, ImageFont

VCOM = float(sys.argv[1]) if len(sys.argv) > 1 else -2.81
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10
MODES = [("GC16", DisplayModes.GC16), ("GL16", DisplayModes.GL16), ("DU", DisplayModes.DU),
         ("DU4", DisplayModes.DU4), ("A2", DisplayModes.A2)]

display = AutoEPDDisplay(vcom=VCOM)
epd = display.epd
W, H = epd.width, epd.height
REGIONS = [  # name, x, y, width, height (x and width multiples of 32)
    ("full screen", 0, 0, W, H),
    ("one row", 64, 400, 1312, 64),
    ("one word", 64, 400, 224, 64),
]
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 44)


def frame(w: int, h: int, flip: bool) -> bytes:
    img = Image.new("L", (w, h), 0 if flip else 255)
    ImageDraw.Draw(img).text((8, 6), "typewriter 0123456789", font=font, fill=255 if flip else 0)
    return img.tobytes()


def timed_update(x, y, w, h, mode, flip) -> float:
    epd.wait_display_ready()
    t0 = time.monotonic()
    epd.load_img_area(frame(w, h, flip), xy=(x, y), dims=(w, h), pixel_format=PixelModes.M_4BPP)
    epd.display_area((x, y), (w, h), mode)
    epd.wait_display_ready()
    return time.monotonic() - t0


rows = []
display.clear()
for rname, x, y, w, h in REGIONS:
    for mname, mode in MODES:
        try:
            timed_update(x, y, w, h, DisplayModes.GC16, False)  # known starting state
            times = [timed_update(x, y, w, h, mode, i % 2 == 0) for i in range(N)]
            rows.append((mname, rname, statistics.mean(times), min(times), max(times)))
        except Exception as e:  # a mode the panel rejects should not stop the table
            rows.append((mname, rname, None, None, str(e)))
    timed_update(0, 0, W, H, DisplayModes.GC16, False)

lines = [f"{'mode':<6} {'region':<12} {'mean s':>7} {'min s':>7} {'max s':>7}   ({N} updates each)"]
for m, r, mean, lo, hi in rows:
    lines.append(f"{m:<6} {r:<12} " + (f"{mean:7.2f} {lo:7.2f} {hi:7.2f}" if mean is not None else f"failed: {hi}"))
print("\n".join(lines))
epd.sleep()

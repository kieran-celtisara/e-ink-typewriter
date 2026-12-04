"""Measure keypress-to-update time on the real panel with the real keyboard.

Run on the Pi with the editor stopped:  .venv/bin/python tools/panel_latency.py
Press 30 keys (letters, a moment apart). It draws a small box per key the way the editor does
(fast update of one text row) and prints the median and worst time from the keypress to the
panel finishing the update.
"""

import statistics
import time

from PIL import Image, ImageDraw

from typewriter import config
from typewriter.display import RefreshMode
from typewriter.display_it8951 import A2, DU, IT8951Display
from typewriter.input_evdev import read_events
from typewriter.keys import Char
from typewriter.render import text_geometry
from typewriter.fonts import load_font

SAMPLES = 30


def main() -> None:
    display = IT8951Display(vcom=config.PANEL_VCOM, fast_mode={"DU": DU, "A2": A2}[config.PANEL_FAST_MODE])
    geom = text_geometry(display.size, load_font(config.FONT_PX))
    image = Image.new("L", display.size, 255)
    display.show(image)
    print(f"fast mode {config.PANEL_FAST_MODE}: press {SAMPLES} letter keys, a moment apart")
    times, x = [], geom.text_left
    for event in read_events():
        if not isinstance(event, Char):
            continue
        started = time.monotonic()
        ImageDraw.Draw(image).rectangle([x, geom.text_top, x + 20, geom.text_top + 30], fill=0)
        x = x + 24 if x + 48 < display.size[0] else geom.text_left
        display.show(image, geom.row_rect(0), RefreshMode.FAST)
        times.append(time.monotonic() - started)
        print(f"{len(times):2d}: {times[-1]:.2f}s")
        if len(times) >= SAMPLES:
            break
    display.close()
    print(f"median {statistics.median(times):.2f}s, worst {max(times):.2f}s")


if __name__ == "__main__":
    main()

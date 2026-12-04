"""Draws the editor on the Waveshare 6 inch HD panel through its IT8951 controller."""

from __future__ import annotations

from PIL import Image

from typewriter import config
from typewriter.display import Rect, RefreshMode

# The controller's waveform modes (the same numbers as IT8951.constants.DisplayModes).
INIT, DU, GC16, GL16, A2, DU4 = 0, 1, 2, 3, 6, 7

X_ALIGN = 32  # the 6 inch HD panel only takes fast updates that start and end on multiples of 32 pixels
Y_ALIGN = 4


def align_region(rect: Rect, size: tuple[int, int]) -> Rect:
    """Clamp a changed rectangle to the panel, then widen it outward to the controller's alignment."""
    width, height = size
    left, top = max(rect[0], 0), max(rect[1], 0)
    right, bottom = min(rect[2], width), min(rect[3], height)
    if left >= right or top >= bottom:
        raise ValueError(f"region {rect} is outside the {width}x{height} panel")
    return (
        left - left % X_ALIGN,
        top - top % Y_ALIGN,
        min(-(-right // X_ALIGN) * X_ALIGN, width),
        min(-(-bottom // Y_ALIGN) * Y_ALIGN, height),
    )


class IT8951Display:
    supports_regions = True

    def __init__(self, vcom: float, *, epd=None, fast_mode: int = DU) -> None:
        if epd is None:
            from IT8951.interface import EPD  # only installed on the Pi (pip install -e ".[pi]")

            epd = EPD(vcom=vcom)
        self._epd = epd
        self._fast_mode = fast_mode
        self._asleep = False
        self.size = (epd.width, epd.height)

    def show(
        self,
        image: Image.Image,
        dirty: Rect | None = None,
        mode: RefreshMode = RefreshMode.FULL,
    ) -> None:
        if image.size != self.size:
            raise ValueError(f"image is {image.size}, the panel is {self.size[0]}x{self.size[1]}")
        if mode is RefreshMode.FULL or dirty is None:
            rect = (0, 0, *self.size)
        else:
            rect = align_region(dirty, self.size)
        hardware_mode = GC16 if mode is RefreshMode.FULL else self._fast_mode
        left, top, right, bottom = rect
        data = image.convert("L").crop(rect).tobytes()
        if self._asleep:
            self._epd.run()
            self._asleep = False
        self._epd.wait_display_ready()
        self._epd.load_img_area(data, xy=(left, top), dims=(right - left, bottom - top))
        self._epd.display_area((left, top), (right - left, bottom - top), hardware_mode)

    def blank(self) -> None:
        """Wipe the panel to white, then let the controller sleep (the image stays without power)."""
        self.show(Image.new("L", self.size, 255), None, RefreshMode.FULL)
        self.close()

    def close(self) -> None:
        if self._asleep:
            return
        self._epd.wait_display_ready()
        self._epd.sleep()
        self._asleep = True

from pathlib import Path

from PIL import ImageFont

_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Monaco.ttf",
]


def load_font(px: int) -> ImageFont.FreeTypeFont:
    """A monospace font at `px` pixels, falling back to Pillow's default."""
    for candidate in _CANDIDATES:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, px, layout_engine=ImageFont.Layout.BASIC)
            except OSError:
                continue
    return ImageFont.load_default(px)

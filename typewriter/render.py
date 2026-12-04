import math
import unicodedata
from dataclasses import dataclass

from PIL import Image, ImageDraw

from typewriter.display import Rect

_MARGIN = 60
_EDGE = 20
_GAP = 16
_RIGHT_CHARS = 26  # width of the top-right status area (WiFi and sync), in characters
_WIFI_CHARS = 12
_STATUS_BESIDE_MODE = 21  # longest status that still leaves room for the mode name


@dataclass
class ScreenState:
    title: str
    mode_name: str
    rows: list[tuple[str, bool]]  # (text, bold) for each visible row
    cursor: tuple[int, int] | None  # (visible row, column)
    highlight: int | None
    words: int
    status: str
    wifi: str = "wifi -"
    sync: str = ""


@dataclass(frozen=True)
class Geometry:
    cols: int
    rows: int
    cell_w: int
    cell_h: int
    text_top: int
    text_left: int
    bottom_rect: Rect  # the word count and status line
    top_rect: Rect  # the WiFi and battery area at the top right

    def row_rect(self, visible_row: int) -> Rect:
        top = self.text_top + visible_row * self.cell_h
        return (
            self.text_left,
            top,
            self.text_left + self.cols * self.cell_w,
            top + self.cell_h,
        )


def _cell_size(font) -> tuple[int, int]:
    ascent, descent = font.getmetrics()
    return math.ceil(font.getlength("M")), ascent + descent + 6


def text_geometry(size: tuple[int, int], font) -> Geometry:
    width, height = size
    cell_w, cell_h = _cell_size(font)
    text_top = _EDGE + cell_h + _GAP
    bottom_bar_top = height - _EDGE - cell_h
    return Geometry(
        cols=(width - 2 * _MARGIN) // cell_w,
        rows=(bottom_bar_top - _GAP - text_top) // cell_h,
        cell_w=cell_w,
        cell_h=cell_h,
        text_top=text_top,
        text_left=_MARGIN,
        bottom_rect=(_MARGIN, bottom_bar_top, width - _MARGIN, bottom_bar_top + cell_h),
        top_rect=(width - _MARGIN - _RIGHT_CHARS * cell_w, _EDGE, width - _MARGIN, _EDGE + cell_h),
    )


def _clean(text: str) -> str:
    """Make text safe to draw, one character in, one character out.

    Undecodable bytes (lone surrogates) and control or line-separator
    characters become "?" because the text shaper rejects them; a tab
    becomes one space so the cursor math stays one cell per character.
    """
    text = text.encode("utf-8", errors="replace").decode("utf-8")
    out = []
    for ch in text:
        if ch == "\t":
            out.append(" ")
        elif unicodedata.category(ch) in ("Cc", "Zl", "Zp"):
            out.append("?")
        else:
            out.append(ch)
    return "".join(out)


def _fit(text: str, max_chars: int) -> str:
    text = _clean(text)
    return text if len(text) <= max_chars else text[: max(0, max_chars - 1)] + "…"


def render_screen(state: ScreenState, size: tuple[int, int], font) -> Image.Image:
    width, height = size
    geom = text_geometry(size, font)
    img = Image.new("L", size, 255)
    draw = ImageDraw.Draw(img)

    def put(x: int, y: int, text: str, bold: bool = False, fill: int = 0) -> None:
        draw.text((x, y), text, font=font, fill=fill)
        if bold:
            draw.text((x + 1, y), text, font=font, fill=fill)

    top_y = _EDGE
    bottom_y = height - _EDGE - geom.cell_h
    put(_MARGIN, top_y, _fit(state.title, geom.cols - _RIGHT_CHARS - 2))
    right_text = _fit(state.wifi, _WIFI_CHARS) + (f"  {_clean(state.sync)}" if state.sync else "")
    put(width - _MARGIN - len(right_text) * geom.cell_w, top_y, right_text)
    draw.line([(_MARGIN, top_y + geom.cell_h + 4), (width - _MARGIN, top_y + geom.cell_h + 4)], fill=0, width=2)
    draw.line([(_MARGIN, bottom_y - 8), (width - _MARGIN, bottom_y - 8)], fill=0, width=2)

    for i, (text, bold) in enumerate(state.rows[: geom.rows]):
        left, top, right, bottom = geom.row_rect(i)
        if state.highlight == i:
            draw.rectangle([left, top, right, bottom], fill=0)
            put(left, top, _clean(text), bold, fill=255)
        else:
            put(left, top, _clean(text), bold)

    if state.cursor is not None:
        row, col = state.cursor
        if 0 <= row < geom.rows:
            _, top, _, bottom = geom.row_rect(row)
            shown = _clean(state.rows[row][0]) if row < len(state.rows) else ""
            # Measure the text itself: the font's real advance is a little
            # narrower than the whole-pixel cell used for the row grid.
            x = geom.text_left + round(font.getlength(shown[:col]))
            under = shown[col : col + 1] or "M"
            cursor_w = max(1, round(font.getlength(under)))
            draw.rectangle([x, bottom - 5, x + cursor_w, bottom - 2], fill=0)

    put(_MARGIN, bottom_y, f"{state.words} words")
    mode_text = _clean(state.mode_name)
    if len(state.status) <= _STATUS_BESIDE_MODE:  # a long message needs the room more than the mode name does
        put((width - len(mode_text) * geom.cell_w) // 2, bottom_y, mode_text)
    status = _fit(state.status, geom.cols // 2)
    put(width - _MARGIN - len(status) * geom.cell_w, bottom_y, status)
    return img

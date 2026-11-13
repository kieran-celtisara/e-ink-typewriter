import math
from dataclasses import dataclass

from PIL import Image, ImageDraw

from typewriter.display import Rect

_MARGIN = 60
_EDGE = 20
_GAP = 16
_PLACEHOLDER = "wifi -  bat -"


@dataclass
class ScreenState:
    title: str
    mode_name: str
    rows: list[tuple[str, bool]]  # (text, bold) for each visible row
    cursor: tuple[int, int] | None  # (visible row, column)
    highlight: int | None
    words: int
    status: str


@dataclass(frozen=True)
class Geometry:
    cols: int
    rows: int
    cell_w: int
    cell_h: int
    text_top: int
    text_left: int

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
    )


def _clean(text: str) -> str:
    # Undecodable bytes arrive as lone surrogates; show them as "?".
    return text.encode("utf-8", errors="replace").decode("utf-8")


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
    put(_MARGIN, top_y, _fit(state.title, geom.cols // 2))
    mode_text = _clean(state.mode_name)
    put((width - len(mode_text) * geom.cell_w) // 2, top_y, mode_text)
    right_x = width - _MARGIN - len(_PLACEHOLDER) * geom.cell_w
    put(right_x, top_y, _PLACEHOLDER)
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
            x = geom.text_left + col * geom.cell_w
            draw.rectangle([x, bottom - 5, x + geom.cell_w, bottom - 2], fill=0)

    put(_MARGIN, bottom_y, f"{state.words} words")
    status = _fit(state.status, geom.cols // 2)
    put(width - _MARGIN - len(status) * geom.cell_w, bottom_y, status)
    return img

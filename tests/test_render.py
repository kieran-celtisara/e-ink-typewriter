from PIL import ImageChops

from typewriter import config
from typewriter.fonts import load_font
from typewriter.render import ScreenState, render_screen, text_geometry

SIZE = config.SCREEN_SIZE


def state(**kw):
    base = dict(
        title="notes.md", mode_name="NOTES", rows=[("hello", False)],
        cursor=None, highlight=None, words=1, status="",
    )
    base.update(kw)
    return ScreenState(**base)


def differs(a, b):
    return ImageChops.difference(a, b).getbbox() is not None


def test_text_geometry():
    font = load_font(config.FONT_PX)
    geom = text_geometry(SIZE, font)
    assert geom.cols >= 40
    assert geom.rows >= 10
    assert geom.text_left + geom.cols * geom.cell_w <= SIZE[0]
    assert geom.text_top + geom.rows * geom.cell_h <= SIZE[1] - geom.cell_h


def test_row_rect_covers_one_row():
    font = load_font(config.FONT_PX)
    geom = text_geometry(SIZE, font)
    left, top, right, bottom = geom.row_rect(2)
    assert bottom - top == geom.cell_h
    assert top == geom.text_top + 2 * geom.cell_h
    assert left == geom.text_left
    assert right == geom.text_left + geom.cols * geom.cell_w


def test_render_size_and_ink():
    font = load_font(config.FONT_PX)
    img = render_screen(state(), SIZE, font)
    assert img.size == SIZE
    assert img.mode == "L"
    assert img.getextrema()[0] < 128


def test_render_changes_with_text_cursor_and_highlight():
    font = load_font(config.FONT_PX)
    base = render_screen(state(), SIZE, font)
    assert differs(base, render_screen(state(rows=[("goodbye", False)]), SIZE, font))
    assert differs(base, render_screen(state(cursor=(0, 2)), SIZE, font))
    assert differs(base, render_screen(state(highlight=0), SIZE, font))
    assert differs(base, render_screen(state(rows=[("hello", True)]), SIZE, font))
    assert differs(base, render_screen(state(status="saved 14:02"), SIZE, font))


def test_render_survives_odd_text():
    font = load_font(config.FONT_PX)
    odd = state(rows=[("café \U0001F600", False), ("bad \udce9 byte", False)])
    img = render_screen(odd, SIZE, font)
    assert img.size == SIZE

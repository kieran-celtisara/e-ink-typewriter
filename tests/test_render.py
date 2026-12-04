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
    odd = state(
        rows=[
            ("café \U0001F600", False),
            ("bad \udce9 byte", False),
            ("cr\rlf \x1c sep \u0085   tab\there", False),
        ]
    )
    img = render_screen(odd, SIZE, font)
    assert img.size == SIZE


def ink_box(img):
    return ImageChops.invert(img).getbbox()


def test_cursor_sits_right_after_the_last_character():
    font = load_font(config.FONT_PX)
    geom = text_geometry(SIZE, font)
    text = "a" * 45
    plain = render_screen(state(rows=[(text, False)]), SIZE, font)
    with_cursor = render_screen(state(rows=[(text, False)], cursor=(0, 45)), SIZE, font)
    left, top, right, bottom = geom.row_rect(0)
    cursor_box = ImageChops.difference(plain, with_cursor).getbbox()
    text_box = ink_box(plain.crop((0, top, SIZE[0], bottom)))
    assert cursor_box is not None
    assert abs(cursor_box[0] - text_box[2]) <= 8


def test_the_top_bar_shows_the_wifi_label():
    font = load_font(config.FONT_PX)
    geom = text_geometry(SIZE, font)
    home = render_screen(state(wifi="wifi Home"), SIZE, font)
    off = render_screen(state(wifi="wifi off"), SIZE, font)
    assert differs(home, off)
    box = ImageChops.difference(home, off).getbbox()
    left, top, right, bottom = geom.top_rect
    assert left <= box[0] and box[2] <= right and top <= box[1] and box[3] <= bottom


def test_a_long_network_name_stays_inside_the_top_right_area():
    font = load_font(config.FONT_PX)
    geom = text_geometry(SIZE, font)
    plain = render_screen(state(wifi="wifi"), SIZE, font)
    long = render_screen(state(wifi="wifi " + "N" * 60), SIZE, font)
    left, top, right, bottom = geom.top_rect
    box = ImageChops.difference(plain, long).getbbox()
    assert left <= box[0] and box[2] <= right

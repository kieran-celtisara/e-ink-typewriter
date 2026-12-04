from pathlib import Path

from typewriter import config
from typewriter.splash import load_splash

SIZE = (1448, 1072)


def frames():
    return load_splash(SIZE, config.SPLASH_CAT, config.SPLASH_TITLE)


def black_box(image, top=0, bottom=None):
    """Bounding box (left, top, right, bottom) of black pixels between two rows."""
    bottom = image.height if bottom is None else bottom
    strip = image.crop((0, top, image.width, bottom)).point(lambda v: 255 if v == 0 else 0)
    box = strip.getbbox()
    return None if box is None else (box[0], box[1] + top, box[2], box[3] + top)


def test_load_splash_returns_one_panel_sized_frame_per_gif_frame():
    result = frames()
    assert len(result) == 5
    assert all(f.size == SIZE and f.mode == "L" for f in result)


def test_frames_are_pure_black_and_white():
    for frame in frames():
        histogram = frame.histogram()
        assert sum(histogram[1:255]) == 0


def cat_span(frame):
    """(top, bottom) of the cat rows: everything above the gap before the title."""
    rows = [y for y in range(SIZE[1]) if black_box(frame, y, y + 1)]
    gaps = [(a, b) for a, b in zip(rows, rows[1:]) if b - a > 20]
    return rows[0], gaps[-1][0] + 1


def test_cat_is_about_half_the_screen_tall_and_centred():
    result = frames()
    spans = [cat_span(f) for f in result]
    top, bottom = min(s[0] for s in spans), max(s[1] for s in spans)
    assert 0.45 * SIZE[1] <= bottom - top <= 0.55 * SIZE[1]
    box = black_box(result[0], top, bottom)
    assert abs((box[0] + box[2]) / 2 - SIZE[0] / 2) <= 10


def test_title_sits_below_the_cat_and_is_visible():
    frame = frames()[0]
    rows = [y for y in range(SIZE[1]) if black_box(frame, y, y + 1)]
    gaps = [(a, b) for a, b in zip(rows, rows[1:]) if b - a > 20]
    assert gaps, "no gap between cat and title"
    title_top = gaps[-1][1]
    assert black_box(frame, title_top, SIZE[1]) is not None


def test_missing_assets_give_none(tmp_path):
    assert load_splash(SIZE, tmp_path / "no.gif", config.SPLASH_TITLE) is None
    assert load_splash(SIZE, config.SPLASH_CAT, tmp_path / "no.png") is None


def test_corrupt_asset_gives_none(tmp_path):
    bad = tmp_path / "bad.gif"
    bad.write_bytes(b"not an image")
    assert load_splash(SIZE, bad, config.SPLASH_TITLE) is None

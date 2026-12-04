from PIL import Image

from typewriter.display import ImageFileDisplay, RefreshMode


def test_image_display_writes_png(tmp_path):
    out = tmp_path / "out.png"
    display = ImageFileDisplay(out)
    assert display.size == (1448, 1072)
    display.show(Image.new("L", (1448, 1072), 255))
    saved = Image.open(out)
    assert saved.size == (1448, 1072)
    assert display.calls == [(None, RefreshMode.FULL)]


def test_image_display_records_dirty_rect_and_mode(tmp_path):
    display = ImageFileDisplay(tmp_path / "out.png")
    display.show(Image.new("L", (1448, 1072), 255), (0, 10, 100, 60), RefreshMode.FAST)
    assert display.calls == [((0, 10, 100, 60), RefreshMode.FAST)]
    assert display.supports_regions is True


def test_image_display_blank_writes_a_white_image(tmp_path):
    from PIL import Image

    display = ImageFileDisplay(tmp_path / "out.png", size=(64, 48))
    display.show(Image.new("L", (64, 48), 0))
    display.blank()
    assert set(Image.open(tmp_path / "out.png").convert("L").getdata()) == {255}
    assert display.calls[-1] == (None, RefreshMode.FULL)

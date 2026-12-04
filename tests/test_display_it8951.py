import pytest
from PIL import Image, ImageDraw

from typewriter.display import RefreshMode
from typewriter.display_it8951 import DU, GC16, IT8951Display, align_region


class FakeEPD:
    """Records what the panel driver would be told, in order."""

    width, height = 1448, 1072

    def __init__(self):
        self.log = []

    def wait_display_ready(self):
        self.log.append(("wait",))

    def load_img_area(self, buf, xy=None, dims=None, pixel_format=None):
        self.log.append(("load", bytes(buf), xy, dims))

    def display_area(self, xy, dims, mode):
        self.log.append(("display", xy, dims, mode))

    def sleep(self):
        self.log.append(("sleep",))

    def run(self):
        self.log.append(("run",))

    def calls(self, name):
        return [entry for entry in self.log if entry[0] == name]


def screen(fill=255):
    return Image.new("L", (1448, 1072), fill)


def test_size_comes_from_the_panel():
    assert IT8951Display(vcom=-2.81, epd=FakeEPD()).size == (1448, 1072)
    assert IT8951Display(vcom=-2.81, epd=FakeEPD()).supports_regions is True


def test_full_refresh_sends_the_whole_screen_in_the_high_quality_mode():
    epd = FakeEPD()
    IT8951Display(vcom=-2.81, epd=epd).show(screen(), None, RefreshMode.FULL)
    (load,) = epd.calls("load")
    assert load[2:] == ((0, 0), (1448, 1072))
    assert len(load[1]) == 1448 * 1072
    assert epd.calls("display") == [("display", (0, 0), (1448, 1072), GC16)]


def test_fast_update_sends_only_the_aligned_region_in_the_fast_mode():
    epd = FakeEPD()
    img = screen()
    ImageDraw.Draw(img).rectangle((100, 403, 300, 420), fill=0)
    IT8951Display(vcom=-2.81, epd=epd).show(img, (100, 403, 301, 421), RefreshMode.FAST)
    (load,) = epd.calls("load")
    assert load[2:] == ((96, 400), (224, 24))
    assert load[1] == img.crop((96, 400, 320, 424)).tobytes()
    assert epd.calls("display") == [("display", (96, 400), (224, 24), DU)]


def test_fast_update_without_a_region_refreshes_the_whole_screen_fast():
    epd = FakeEPD()
    IT8951Display(vcom=-2.81, epd=epd).show(screen(), None, RefreshMode.FAST)
    assert epd.calls("display") == [("display", (0, 0), (1448, 1072), DU)]


def test_the_controller_is_ready_before_each_new_image_is_sent():
    epd = FakeEPD()
    IT8951Display(vcom=-2.81, epd=epd).show(screen(), None, RefreshMode.FULL)
    assert [entry[0] for entry in epd.log] == ["wait", "load", "display"]


def test_fast_mode_is_chosen_by_the_caller():
    epd = FakeEPD()
    IT8951Display(vcom=-2.81, epd=epd, fast_mode=6).show(screen(), (0, 0, 64, 64), RefreshMode.FAST)
    assert epd.calls("display")[0][3] == 6


def test_a_wrong_sized_image_is_refused_before_anything_is_sent():
    epd = FakeEPD()
    with pytest.raises(ValueError, match="1448"):
        IT8951Display(vcom=-2.81, epd=epd).show(Image.new("L", (800, 600)), None, RefreshMode.FULL)
    assert epd.log == []


def test_a_colour_image_is_sent_as_grey():
    epd = FakeEPD()
    IT8951Display(vcom=-2.81, epd=epd).show(Image.new("RGB", (1448, 1072), (255, 255, 255)), None, RefreshMode.FULL)
    assert set(epd.calls("load")[0][1]) == {255}


def test_close_waits_for_the_last_update_then_sleeps_the_controller():
    epd = FakeEPD()
    display = IT8951Display(vcom=-2.81, epd=epd)
    display.show(screen(), None, RefreshMode.FULL)
    epd.log.clear()
    display.close()
    assert epd.log == [("wait",), ("sleep",)]


def test_a_second_update_wakes_the_controller_after_close_sleeps_it():
    epd = FakeEPD()
    display = IT8951Display(vcom=-2.81, epd=epd)
    display.close()
    display.show(screen(), None, RefreshMode.FULL)
    assert [entry[0] for entry in epd.log] == ["wait", "sleep", "run", "wait", "load", "display"]


def test_closing_twice_sleeps_only_once():
    epd = FakeEPD()
    display = IT8951Display(vcom=-2.81, epd=epd)
    display.close()
    display.close()
    assert len(epd.calls("sleep")) == 1


@pytest.mark.parametrize(
    "rect, expected",
    [
        ((100, 403, 301, 421), (96, 400, 320, 424)),
        ((0, 0, 1, 1), (0, 0, 32, 4)),
        ((1430, 1068, 1448, 1072), (1408, 1068, 1448, 1072)),   # clamped to the panel
        ((32, 8, 64, 12), (32, 8, 64, 12)),                      # already aligned stays put
        ((-20, -5, 40, 10), (0, 0, 64, 12)),                     # off-screen part is dropped
    ],
)
def test_regions_snap_outward_to_the_panels_alignment(rect, expected):
    assert align_region(rect, (1448, 1072)) == expected


def test_a_region_entirely_off_screen_is_refused():
    with pytest.raises(ValueError):
        align_region((2000, 0, 2100, 50), (1448, 1072))


def test_blank_clears_to_white_then_sleeps():
    epd = FakeEPD()
    display = IT8951Display(vcom=-2.81, epd=epd)
    display.blank()
    (load,) = epd.calls("load")
    assert load[1] == bytes([255]) * (1448 * 1072)
    assert epd.calls("display") == [("display", (0, 0), (1448, 1072), GC16)]
    assert epd.log.index(epd.calls("display")[0]) < epd.log.index(("sleep",))

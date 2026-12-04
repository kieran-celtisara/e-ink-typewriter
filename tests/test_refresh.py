import pytest

from typewriter import config
from typewriter.display import RefreshMode
from typewriter.fonts import load_font
from typewriter.refresh import RefreshPlanner, changed_rects
from typewriter.render import ScreenState, text_geometry

GEOM = text_geometry(config.SCREEN_SIZE, load_font(config.FONT_PX))


def state(rows, cursor=(0, 0), words=1, status="", title="note.md"):
    return ScreenState(title, "notes", [(t, False) for t in rows], cursor, None, words, status)


def span(first, last):
    """The rectangle covering text rows first..last."""
    return (GEOM.row_rect(first)[0], GEOM.row_rect(first)[1], GEOM.row_rect(last)[2], GEOM.row_rect(last)[3])


def test_bottom_bar_is_inside_the_screen_below_the_text():
    left, top, right, bottom = GEOM.bottom_rect
    assert GEOM.row_rect(GEOM.rows - 1)[3] <= top < bottom <= config.SCREEN_SIZE[1]
    assert 0 < left < right <= config.SCREEN_SIZE[0]


def test_nothing_changed_means_nothing_to_draw():
    s = state(["Hello"], (0, 5))
    assert changed_rects(s, s, GEOM) == []


def test_typed_character_changes_only_that_row():
    prev, new = state(["Hello"], (0, 5)), state(["Hello!"], (0, 6))
    assert changed_rects(prev, new, GEOM) == [GEOM.row_rect(0)]


def test_a_character_on_a_lower_row_changes_only_that_row():
    prev = state(["one", "two", "thr"], (2, 3), words=3)
    new = state(["one", "two", "thre"], (2, 4), words=3)
    assert changed_rects(prev, new, GEOM) == [GEOM.row_rect(2)]


def test_finishing_a_word_also_changes_the_bottom_bar():
    prev, new = state(["Hello"], (0, 5), words=1), state(["Hello w"], (0, 7), words=2)
    assert changed_rects(prev, new, GEOM) == [GEOM.row_rect(0), GEOM.bottom_rect]


def test_a_new_status_message_changes_the_bottom_bar():
    prev, new = state(["Hello"], (0, 5)), state(["Hello"], (0, 5), status="Saved")
    assert changed_rects(prev, new, GEOM) == [GEOM.bottom_rect]


def test_enter_changes_the_rows_from_the_old_cursor_row_down_not_the_whole_screen():
    prev = state(["a", "b", "c"], (0, 1), words=3)
    new = state(["a", "", "b", "c"], (1, 0), words=3)
    assert changed_rects(prev, new, GEOM) == [span(0, 3)]
    assert span(0, 3)[3] < config.SCREEN_SIZE[1] // 2


def test_moving_the_cursor_redraws_the_row_it_left_and_the_row_it_reached():
    prev = state(["abc", "def"], (0, 2), words=2)
    new = state(["abc", "def"], (1, 2), words=2)
    assert changed_rects(prev, new, GEOM) == [span(0, 1)]


def test_a_row_that_disappeared_is_redrawn():
    prev = state(["a", "b", "c"], (2, 1), words=3)
    new = state(["a", "b"], (1, 1), words=2)
    assert changed_rects(prev, new, GEOM) == [span(1, 2), GEOM.bottom_rect]


def test_bold_change_redraws_the_row():
    prev = ScreenState("n", "notes", [("# Hi", False)], (0, 4), None, 1, "")
    new = ScreenState("n", "notes", [("# Hi", True)], (0, 4), None, 1, "")
    assert changed_rects(prev, new, GEOM) == [GEOM.row_rect(0)]


def test_no_previous_screen_means_everything_is_unknown():
    assert changed_rects(None, state(["x"]), GEOM) is None


RECT = (0, 100, 1448, 164)


def test_first_update_is_a_full_refresh():
    assert RefreshPlanner(60, 40).plan(0.0, RECT, False, False) == (None, RefreshMode.FULL)


def test_typed_character_is_one_row_fast():
    p = RefreshPlanner(60, 40)
    p.plan(0.0, RECT, False, True)
    assert p.plan(1.0, RECT, False, False) == (RECT, RefreshMode.FAST)


def test_scroll_forces_full():
    p = RefreshPlanner(60, 40)
    p.plan(0.0, RECT, False, True)
    assert p.plan(1.0, RECT, True, False) == (None, RefreshMode.FULL)


def test_screen_change_forces_full():
    p = RefreshPlanner(60, 40)
    p.plan(0.0, RECT, False, True)
    assert p.plan(1.0, RECT, False, True) == (None, RefreshMode.FULL)


def test_full_every_n_fast_updates():
    p = RefreshPlanner(1000, 3)
    p.plan(0.0, RECT, False, True)
    modes = [p.plan(float(i), RECT, False, False)[1] for i in range(1, 8)]
    assert modes == [RefreshMode.FAST] * 3 + [RefreshMode.FULL] + [RefreshMode.FAST] * 3


def test_full_after_interval():
    p = RefreshPlanner(10, 1000)
    p.plan(0.0, RECT, False, True)
    assert p.plan(9.9, RECT, False, False)[1] is RefreshMode.FAST
    assert p.plan(10.0, RECT, False, False) == (None, RefreshMode.FULL)
    assert p.plan(10.5, RECT, False, False)[1] is RefreshMode.FAST


def test_a_full_refresh_restarts_both_counters():
    p = RefreshPlanner(10, 3)
    p.plan(0.0, RECT, False, True)
    for t in (1.0, 2.0):
        p.plan(t, RECT, False, False)
    p.plan(3.0, RECT, True, False)  # a scroll: full
    assert [p.plan(4.0 + i, RECT, False, False)[1] for i in range(3)] == [RefreshMode.FAST] * 3
    assert p.plan(7.0, RECT, False, False)[1] is RefreshMode.FULL


def test_fast_update_with_no_region_is_a_full_refresh():
    p = RefreshPlanner(60, 40)
    p.plan(0.0, RECT, False, True)
    assert p.plan(1.0, None, False, False) == (None, RefreshMode.FULL)


def test_planner_rejects_nonsense_settings():
    with pytest.raises(ValueError):
        RefreshPlanner(0, 40)
    with pytest.raises(ValueError):
        RefreshPlanner(60, 0)


def test_idle_clean_is_due_after_fast_updates_and_a_quiet_spell():
    planner = RefreshPlanner(60.0, 40)
    planner.plan(0.0, None, False, True)
    planner.plan(1.0, (0, 0, 32, 4), False, False)
    assert not planner.idle_clean_due(3.0, 4.0)
    assert planner.idle_clean_due(5.1, 4.0)


def test_idle_clean_not_due_with_nothing_fast_since_the_last_full():
    planner = RefreshPlanner(60.0, 40)
    planner.plan(0.0, None, False, True)
    assert not planner.idle_clean_due(100.0, 4.0)


def test_a_full_refresh_clears_the_idle_clean_need():
    planner = RefreshPlanner(60.0, 40)
    planner.plan(0.0, None, False, True)
    planner.plan(1.0, (0, 0, 32, 4), False, False)
    planner.plan(2.0, None, False, True)
    assert not planner.idle_clean_due(50.0, 4.0)


def test_a_wifi_change_redraws_only_the_top_right_rect():
    a = state(["Hello"], (0, 5))
    b = ScreenState(a.title, a.mode_name, a.rows, a.cursor, a.highlight, a.words, a.status, "wifi Home")
    assert changed_rects(a, b, GEOM) == [GEOM.top_rect]


def _with(a, **changes):
    values = dict(
        title=a.title, mode_name=a.mode_name, rows=a.rows, cursor=a.cursor, highlight=a.highlight,
        words=a.words, status=a.status, wifi=a.wifi, sync=a.sync,
    )
    values.update(changes)
    return ScreenState(**values)


def test_a_sync_change_redraws_only_the_top_right_rect():
    a = state(["Hello"], (0, 5))
    assert changed_rects(a, _with(a, sync="sync 14:02"), GEOM) == [GEOM.top_rect]


def test_wifi_and_sync_changing_together_give_one_top_rect():
    a = state(["Hello"], (0, 5))
    assert changed_rects(a, _with(a, wifi="wifi Home", sync="sync 14:02"), GEOM) == [GEOM.top_rect]

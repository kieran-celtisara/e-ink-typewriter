import os
from datetime import datetime

from PIL import Image, ImageDraw

from typewriter import config, files
from typewriter.app import App
from typewriter.display import ImageFileDisplay, RefreshMode
from typewriter.fonts import load_font
from typewriter.keys import Char, Command
from typewriter.layout import cursor_row_col, wrap


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def make_app(tmp_path, folder=None, shutdown=None, splash=None):
    folder = folder if folder is not None else tmp_path / "writing"
    clock = Clock()
    display = ImageFileDisplay(tmp_path / "out.png")
    app = App(
        folder,
        display,
        load_font(config.FONT_PX),
        clock=clock,
        now=lambda: datetime(2026, 11, 13, 14, 2),
        shutdown=shutdown or (lambda: None),
        splash=splash,
    )
    return app, clock, display


def type_text(app, text):
    for ch in text:
        app.handle(Char(ch))


def boom(*args, **kwargs):
    raise OSError(28, "No space left on device")


def test_typing_edits_buffer_and_redraws(tmp_path):
    app, _, display = make_app(tmp_path)
    before = len(display.calls)
    app.handle(Char("h"))
    middle = len(display.calls)
    app.handle(Char("i"))
    assert app.buffer.text() == "hi"
    assert middle > before and len(display.calls) > middle


def test_enter_and_backspace(tmp_path):
    app, _, _ = make_app(tmp_path)
    type_text(app, "ab")
    app.handle(Command("enter"))
    type_text(app, "c")
    app.handle(Command("backspace"))
    assert app.buffer.lines == ["ab", ""]


def test_ctrl_s_saves(tmp_path):
    app, _, _ = make_app(tmp_path)
    type_text(app, "hello")
    app.handle(Command("save"))
    assert app.path.read_text() == "hello"
    assert app.buffer.dirty is False
    assert app.status.startswith("saved")


def test_explicit_save_keeps_previous_version_as_bak(tmp_path):
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "note.md").write_text("old")
    app, _, _ = make_app(tmp_path, folder)
    type_text(app, " new")
    app.handle(Command("save"))
    assert (folder / "note.md").read_text() == "old new"
    assert (folder / "note.md.bak").read_text() == "old"


def test_tick_autosaves_after_idle_and_keeps_bak(tmp_path):
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "note.md").write_text("old")
    app, clock, _ = make_app(tmp_path, folder)
    type_text(app, " new")
    app.tick()
    assert (folder / "note.md").read_text() == "old"
    clock.t += 3.0
    app.tick()
    assert (folder / "note.md").read_text() == "old new"
    assert (folder / "note.md.bak").read_text() == "old"
    type_text(app, "!")
    clock.t += 3.0
    app.tick()
    assert (folder / "note.md").read_text() == "old new!"
    assert (folder / "note.md.bak").read_text() == "old"


def test_save_failure_keeps_dirty_and_shows_error(tmp_path, monkeypatch):
    app, _, _ = make_app(tmp_path)
    type_text(app, "x")
    monkeypatch.setattr(files, "save_atomic", boom)
    assert app.save() is False
    assert app.buffer.dirty is True
    assert "save failed" in app.status.lower()
    assert "saved" not in app.status.lower()


def test_autosave_failure_retries_after_idle_not_every_tick(tmp_path, monkeypatch):
    app, clock, _ = make_app(tmp_path)
    calls = []

    def counting_boom(*args, **kwargs):
        calls.append(1)
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(files, "save_atomic", counting_boom)
    type_text(app, "x")
    clock.t = 3.0
    app.tick()
    assert len(calls) == 1
    clock.t = 3.5
    app.tick()
    assert len(calls) == 1
    clock.t = 6.1
    app.tick()
    assert len(calls) == 2
    assert app.buffer.dirty is True


def test_first_launch_missing_folder(tmp_path):
    folder = tmp_path / "does" / "not" / "exist"
    app, _, _ = make_app(tmp_path, folder)
    assert folder.is_dir()
    assert app.buffer.text() == ""
    assert files.list_files(folder) == []
    app.handle(Command("open"))
    assert app.screen == "open"
    app.handle(Command("enter"))
    assert app.screen == "edit"
    app.handle(Command("open"))
    app.handle(Command("escape"))
    assert app.screen == "edit"


def test_startup_opens_most_recent_file_with_cursor_at_end(tmp_path):
    folder = tmp_path / "writing"
    folder.mkdir()
    old = folder / "old.md"
    new = folder / "new.md"
    old.write_text("OLD")
    new.write_text("one\ntwo")
    os.utime(old, (1000, 1000))
    os.utime(new, (2000, 2000))
    app, _, _ = make_app(tmp_path, folder)
    assert app.path == new
    assert (app.buffer.row, app.buffer.col) == (1, 3)


def test_new_file_saves_current_first(tmp_path):
    app, _, _ = make_app(tmp_path)
    type_text(app, "keep")
    first = app.path
    app.handle(Command("new"))
    assert first.read_text() == "keep"
    assert app.buffer.text() == ""
    assert app.path != first
    assert app.path.name.startswith("2026-11-13-1402")


def test_new_file_blocked_when_save_fails(tmp_path, monkeypatch):
    app, _, _ = make_app(tmp_path)
    type_text(app, "x")
    first = app.path
    monkeypatch.setattr(files, "save_atomic", boom)
    app.handle(Command("new"))
    assert app.buffer.text() == "x"
    assert app.path == first
    assert "save failed" in app.status.lower()


def test_open_screen_opens_selected_file(tmp_path):
    folder = tmp_path / "writing"
    folder.mkdir()
    a = folder / "a.md"
    b = folder / "b.md"
    a.write_text("A")
    b.write_text("B")
    os.utime(a, (1000, 1000))
    os.utime(b, (2000, 2000))
    app, _, _ = make_app(tmp_path, folder)
    assert app.path == b
    app.handle(Command("open"))
    app.handle(Command("down"))
    app.handle(Command("enter"))
    assert app.screen == "edit"
    assert app.path == a
    assert app.buffer.text() == "A"


def test_quit_menu_shutdown_flushes_and_calls_shutdown(tmp_path):
    shown_at_shutdown = []
    holder = {}

    def fake_shutdown():
        shown_at_shutdown.append(len(holder["display"].calls))

    app, _, display = make_app(tmp_path, shutdown=fake_shutdown)
    holder["display"] = display
    type_text(app, "bye")
    app.handle(Command("quit"))
    assert app.screen == "quit"
    app.handle(Command("down"))
    before = len(display.calls)
    app.handle(Command("enter"))
    assert app.path.read_text() == "bye"
    assert app.screen == "bye"
    assert len(shown_at_shutdown) == 1
    assert shown_at_shutdown[0] > before


def test_shutdown_blocked_when_save_fails(tmp_path, monkeypatch):
    calls = []
    app, _, _ = make_app(tmp_path, shutdown=lambda: calls.append(1))
    type_text(app, "x")
    monkeypatch.setattr(files, "save_atomic", boom)
    app.handle(Command("quit"))
    app.handle(Command("down"))
    app.handle(Command("enter"))
    assert calls == []
    assert "save failed" in app.status.lower()


def test_quit_menu_back_and_escape_return_to_edit(tmp_path):
    app, _, _ = make_app(tmp_path)
    app.handle(Command("quit"))
    app.handle(Command("enter"))
    assert app.screen == "edit"
    app.handle(Command("quit"))
    app.handle(Command("escape"))
    assert app.screen == "edit"


def test_crlf_file_keeps_crlf_through_app(tmp_path):
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "w.md").write_bytes(b"a\r\nb\r\n")
    app, _, _ = make_app(tmp_path, folder)
    type_text(app, "x")
    app.handle(Command("save"))
    assert (folder / "w.md").read_bytes() == b"a\r\nb\r\nx"


def test_up_down_move_by_screen_row_in_wrapped_paragraph(tmp_path):
    app, _, _ = make_app(tmp_path)
    type_text(app, "word " * 39 + "abc")
    rows = wrap(app.buffer.lines, app.geom.cols)
    idx, col_in_row = cursor_row_col(rows, 0, app.buffer.col)
    assert idx > 1
    app.handle(Command("up"))
    assert app.buffer.row == 0
    assert app.buffer.col == rows[idx - 1].start + col_in_row
    app.handle(Command("down"))
    assert app.buffer.col == rows[idx].start + col_in_row


def test_pageup_pagedown_move_a_screenful(tmp_path):
    app, _, _ = make_app(tmp_path)
    for i in range(60):
        type_text(app, f"line {i}")
        app.handle(Command("enter"))
    app.buffer.row, app.buffer.col = 0, 0
    app.handle(Command("pagedown"))
    assert app.buffer.row == app.geom.rows
    app.handle(Command("pageup"))
    assert app.buffer.row == 0


def test_bak_refreshes_after_explicit_save(tmp_path):
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "n.md").write_text("v0")
    app, clock, _ = make_app(tmp_path, folder)
    type_text(app, "A")
    app.handle(Command("save"))
    type_text(app, "B")
    clock.t += 3.0
    app.tick()
    assert (folder / "n.md").read_text() == "v0AB"
    assert (folder / "n.md.bak").read_text() == "v0A"


def test_new_file_gets_bak_after_first_save(tmp_path):
    app, clock, _ = make_app(tmp_path)
    type_text(app, "x")
    app.handle(Command("save"))
    type_text(app, "y")
    clock.t += 3.0
    app.tick()
    bak = app.path.with_name(app.path.name + ".bak")
    assert app.path.read_text() == "xy"
    assert bak.read_text() == "x"


def test_open_failure_keeps_current_file(tmp_path):
    folder = tmp_path / "writing"
    folder.mkdir()
    a = folder / "a.md"
    b = folder / "b.md"
    a.write_text("A")
    b.write_text("B")
    os.utime(a, (1000, 1000))
    os.utime(b, (2000, 2000))
    app, _, _ = make_app(tmp_path, folder)
    app.handle(Command("open"))
    a.unlink()
    app.handle(Command("down"))
    app.handle(Command("enter"))
    assert app.path == b
    assert app.buffer.text() == "B"
    assert app.screen == "edit"
    assert "open failed" in app.status.lower()


def test_startup_skips_unreadable_newest_file(tmp_path, monkeypatch):
    folder = tmp_path / "writing"
    folder.mkdir()
    old = folder / "old.md"
    new = folder / "new.md"
    old.write_text("OLD")
    new.write_text("NEW")
    os.utime(old, (1000, 1000))
    os.utime(new, (2000, 2000))
    real_load = files.load

    def flaky(path):
        if path.name == "new.md":
            raise PermissionError(13, "Permission denied")
        return real_load(path)

    monkeypatch.setattr(files, "load", flaky)
    app, _, _ = make_app(tmp_path, folder)
    assert app.path == old
    assert app.buffer.text() == "OLD"


def test_startup_with_every_file_unreadable_starts_new_file(tmp_path, monkeypatch):
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "only.md").write_text("X")

    def always_fail(path):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(files, "load", always_fail)
    app, _, _ = make_app(tmp_path, folder)
    assert app.buffer.text() == ""
    assert app.path.name.startswith("2026-11-13-1402")


def test_shutdown_failure_returns_to_edit(tmp_path):
    def failing():
        raise OSError("sudo: a password is required")

    app, _, _ = make_app(tmp_path, shutdown=failing)
    type_text(app, "x")
    app.handle(Command("quit"))
    app.handle(Command("down"))
    app.handle(Command("enter"))
    assert app.screen == "edit"
    assert "shutdown failed" in app.status.lower()
    assert app.path.read_text() == "x"


# ---- partial updates ----

def last(display):
    return display.calls[-1]


def test_first_screen_is_a_full_refresh(tmp_path):
    _, _, display = make_app(tmp_path)
    assert display.calls[0] == (None, RefreshMode.FULL)


def test_typing_a_character_redraws_only_its_row_fast(tmp_path):
    app, _, display = make_app(tmp_path)
    type_text(app, "hello")
    app.handle(Char("x"))
    assert last(display) == (app.geom.row_rect(0), RefreshMode.FAST)


def test_finishing_a_word_also_redraws_the_bottom_bar(tmp_path):
    app, _, display = make_app(tmp_path)
    type_text(app, "hello")
    before = len(display.calls)
    type_text(app, " w")
    assert (app.geom.bottom_rect, RefreshMode.FAST) in display.calls[before:]


def test_a_key_that_changes_nothing_draws_nothing(tmp_path):
    app, _, display = make_app(tmp_path)
    before = len(display.calls)
    app.handle(Command("backspace"))
    assert len(display.calls) == before


def test_scrolling_the_page_is_a_full_refresh(tmp_path):
    from typewriter.refresh import RefreshPlanner

    app, _, display = make_app(tmp_path)
    app._planner = RefreshPlanner(1e9, 10**9)  # so only the scroll can cause a full refresh
    app._planner.plan(0.0, None, False, True)  # ...and it has already done its first full refresh
    app.handle(Char("a"))
    top = app._top
    for _ in range(app.geom.rows + 2):
        app.handle(Command("enter"))
        if app._top != top:
            break
        app.handle(Char("a"))
    assert app._top != top, "the page never scrolled"
    assert last(display) == (None, RefreshMode.FULL)
    assert (None, RefreshMode.FULL) not in display.calls[1:-1]


def test_switching_screens_is_a_full_refresh(tmp_path):
    app, _, display = make_app(tmp_path)
    app.handle(Command("quit"))
    assert last(display) == (None, RefreshMode.FULL)
    app.handle(Command("escape"))
    assert last(display) == (None, RefreshMode.FULL)


def test_a_display_without_regions_always_gets_whole_screens(tmp_path):
    folder = tmp_path / "writing"
    display = ImageFileDisplay(tmp_path / "out.png")
    display.supports_regions = False
    app = App(folder, display, load_font(config.FONT_PX), shutdown=lambda: None)
    type_text(app, "hi")
    assert {call for call in display.calls} == {(None, RefreshMode.FULL)}


def test_the_screen_is_cleaned_with_a_full_refresh_after_enough_fast_updates(tmp_path):
    app, _, display = make_app(tmp_path)
    type_text(app, "a" * 60)
    assert display.calls.count((None, RefreshMode.FULL)) >= 2


def test_deferred_events_render_once_on_flush(tmp_path):
    app, _, display = make_app(tmp_path)
    before = len(display.calls)
    for ch in "abc":
        app.handle(Char(ch), render=False)
    assert len(display.calls) == before
    app.flush()
    # one redraw = the text row plus the word-count bar
    assert len(display.calls) == before + 2
    app.flush()
    assert len(display.calls) == before + 2


def test_the_screen_is_cleaned_after_typing_stops(tmp_path):
    app, clock, display = make_app(tmp_path)
    type_text(app, "hi")
    clock.t += 5.0
    app.tick()
    assert display.calls[-1] == (None, RefreshMode.FULL)
    count = len(display.calls)
    clock.t += 5.0
    app.tick()
    assert len(display.calls) == count


def test_no_idle_clean_on_the_quit_screen(tmp_path):
    app, clock, display = make_app(tmp_path)
    type_text(app, "hi")
    app.handle(Command("quit"))
    count = len(display.calls)
    clock.t += 5.0
    app.tick()
    assert len(display.calls) == count


def _shutdown_app(tmp_path, blank, log):
    app, _, display = make_app(tmp_path, shutdown=lambda: log.append("halt"))
    display.blank = blank
    real_write = app._write

    def write():
        log.append("save")
        return real_write()

    app._write = write
    type_text(app, "bye")
    app.handle(Command("quit"))
    app.handle(Command("down"))
    return app


def test_shutdown_saves_blanks_then_halts_in_that_order(tmp_path):
    log = []
    app = _shutdown_app(tmp_path, lambda: log.append("blank"), log)
    app.handle(Command("enter"))
    assert log == ["save", "blank", "halt"]
    assert app.path.read_text() == "bye"


def test_shutdown_still_halts_when_blank_raises(tmp_path):
    log = []

    def blank():
        raise OSError("panel gone")

    app = _shutdown_app(tmp_path, blank, log)
    app.handle(Command("enter"))
    assert log == ["save", "halt"]


def test_shutdown_still_halts_when_blank_hangs(tmp_path, monkeypatch):
    import time

    monkeypatch.setattr(config, "BLANK_TIMEOUT_S", 0.05)
    log = []
    app = _shutdown_app(tmp_path, lambda: time.sleep(1.0), log)
    app.handle(Command("enter"))
    assert log == ["save", "halt"]


def test_failed_halt_returns_to_the_editor_with_an_error(tmp_path):
    app, _, display = make_app(tmp_path, shutdown=lambda: (_ for _ in ()).throw(RuntimeError("no sudo")))
    app.handle(Command("quit"))
    app.handle(Command("down"))
    app.handle(Command("enter"))
    assert app.screen == "edit"
    assert "Shutdown failed" in app.status
    assert display.calls[-1] == (None, RefreshMode.FULL)


def splash_frames(n=3):
    frames = []
    for i in range(n):
        image = Image.new("L", config.SCREEN_SIZE, 255)
        ImageDraw.Draw(image).rectangle([100 + 200 * i, 100, 180 + 200 * i, 180], fill=0)
        frames.append(image)
    return frames


def test_splash_shows_frames_in_order_then_the_editor(tmp_path):
    app, clock, display = make_app(tmp_path, splash=splash_frames(3))
    assert app.screen == "splash"
    assert display.calls == [(None, RefreshMode.FULL)]
    for _ in range(2):
        clock.t += config.SPLASH_FRAME_S + 0.01
        app.tick()
    assert [mode for _, mode in display.calls] == [RefreshMode.FULL, RefreshMode.FAST, RefreshMode.FAST]
    assert app.screen == "splash"
    clock.t += config.SPLASH_HOLD_S + 0.01
    app.tick()
    assert app.screen == "edit"
    assert display.calls[-1] == (None, RefreshMode.FULL)


def test_a_key_during_the_splash_skips_it_and_is_not_typed(tmp_path):
    app, _, display = make_app(tmp_path, splash=splash_frames())
    app.handle(Char("x"))
    assert app.screen == "edit"
    assert app.buffer.text() == ""
    assert display.calls[-1] == (None, RefreshMode.FULL)


def test_the_second_key_is_typed(tmp_path):
    app, _, _ = make_app(tmp_path, splash=splash_frames())
    app.handle(Char("x"))
    app.handle(Char("y"))
    assert app.buffer.text() == "y"


def test_autosave_keeps_running_during_the_splash(tmp_path):
    app, clock, _ = make_app(tmp_path, splash=splash_frames())
    app.buffer.insert("kept")
    app.policy.note_edit(clock())
    clock.t += config.AUTOSAVE_MAX_S + 1
    app.tick()
    assert app.path.read_text() == "kept"


def wifi_app(tmp_path, label):
    folder = tmp_path / "writing"
    clock = Clock()
    display = ImageFileDisplay(tmp_path / "out.png")
    app = App(
        folder, display, load_font(config.FONT_PX), clock=clock,
        now=lambda: datetime(2026, 11, 13, 14, 2), shutdown=lambda: None,
        wifi_label=lambda: label["text"],
    )
    return app, clock, display


def test_wifi_change_while_typing_is_a_fast_update_of_the_top_rect(tmp_path):
    label = {"text": "wifi off"}
    app, clock, display = wifi_app(tmp_path, label)
    type_text(app, "hi")
    before = len(display.calls)
    label["text"] = "wifi Home"
    clock.t += 0.5
    app.tick()
    assert display.calls[before:] == [(app.geom.top_rect, RefreshMode.FAST)]


def test_no_redraw_when_wifi_is_unchanged(tmp_path):
    label = {"text": "wifi off"}
    app, clock, display = wifi_app(tmp_path, label)
    type_text(app, "hi")
    before = len(display.calls)
    clock.t += 0.5
    app.tick()
    assert len(display.calls) == before


# ---- WiFi menu ----

import threading
import time

from typewriter.wifi import Network


class FakeWifi:
    def __init__(self, networks, ok=True, gate=None):
        self.networks, self.ok, self.gate = networks, ok, gate
        self.connected = []

    def scan(self):
        return self.networks

    def connect(self, ssid, password):
        if self.gate:
            self.gate.wait(2)
        self.connected.append((ssid, password))
        return self.ok, (f"connected {ssid}" if self.ok else "wifi failed: nope")


def wifi_menu_app(tmp_path, wifi):
    folder = tmp_path / "writing"
    clock = Clock()
    display = ImageFileDisplay(tmp_path / "out.png")
    app = App(folder, display, load_font(config.FONT_PX), clock=clock,
              now=lambda: datetime(2026, 11, 13, 14, 2), shutdown=lambda: None, wifi=wifi)
    return app, clock, display


def settle(app, until):
    deadline = time.time() + 2
    while not until() and time.time() < deadline:
        app.tick()
        time.sleep(0.005)
    assert until()


NETS = [Network("Home", 80, True), Network("Cafe", 40, False)]


def test_ctrl_w_opens_the_network_list_and_scans(tmp_path):
    app, _, _ = wifi_menu_app(tmp_path, FakeWifi(NETS))
    app.handle(Command("wifi"))
    assert app.screen == "wifi"
    settle(app, lambda: [r[0] for r in app._screen_state().rows] == ["Home", "Cafe (open)"])


def test_picking_a_secured_network_asks_for_a_password_masked_with_stars(tmp_path):
    app, _, _ = wifi_menu_app(tmp_path, FakeWifi(NETS))
    app.handle(Command("wifi"))
    settle(app, lambda: app._screen_state().rows[0][0] == "Home")
    app.handle(Command("enter"))
    assert app.screen == "wifi_password"
    type_text(app, "abc")
    texts = [r[0] for r in app._screen_state().rows]
    assert "***" in texts
    assert all("abc" not in t for t in texts)


def test_open_networks_connect_without_a_password(tmp_path):
    wifi = FakeWifi(NETS)
    app, _, _ = wifi_menu_app(tmp_path, wifi)
    app.handle(Command("wifi"))
    settle(app, lambda: app._screen_state().rows[0][0] == "Home")
    app.handle(Command("down"))
    app.handle(Command("enter"))
    settle(app, lambda: app.screen == "edit")
    assert wifi.connected == [("Cafe", None)]


def test_a_successful_connect_returns_to_the_editor_with_a_status(tmp_path):
    wifi = FakeWifi(NETS)
    app, _, _ = wifi_menu_app(tmp_path, wifi)
    app.handle(Command("wifi"))
    settle(app, lambda: app._screen_state().rows[0][0] == "Home")
    app.handle(Command("enter"))
    type_text(app, "secret")
    app.handle(Command("enter"))
    settle(app, lambda: app.screen == "edit")
    assert wifi.connected == [("Home", "secret")]
    assert app.status == "connected Home"


def test_a_failed_connect_shows_wifi_failed_and_keeps_the_buffer(tmp_path):
    app, _, _ = wifi_menu_app(tmp_path, FakeWifi(NETS, ok=False))
    type_text(app, "draft")
    app.handle(Command("wifi"))
    settle(app, lambda: app._screen_state().rows[0][0] == "Home")
    app.handle(Command("enter"))
    type_text(app, "pw")
    app.handle(Command("enter"))
    settle(app, lambda: app.screen == "edit")
    assert app.status.startswith("wifi failed")
    assert app.buffer.text() == "draft"


def test_escape_leaves_the_wifi_screen_and_a_late_result_is_ignored_safely(tmp_path):
    gate = threading.Event()
    app, _, _ = wifi_menu_app(tmp_path, FakeWifi(NETS, gate=gate))
    app.handle(Command("wifi"))
    settle(app, lambda: app._screen_state().rows[0][0] == "Home")
    app.handle(Command("enter"))
    type_text(app, "pw")
    app.handle(Command("enter"))
    assert app.screen == "wifi_connecting"
    app.handle(Command("escape"))
    assert app.screen == "edit"
    gate.set()
    time.sleep(0.1)
    app.tick()
    assert app.screen == "edit"
    assert app.status == ""


def test_wifi_screens_never_lose_unsaved_text(tmp_path):
    app, clock, _ = wifi_menu_app(tmp_path, FakeWifi(NETS))
    type_text(app, "precious")
    app.handle(Command("wifi"))
    clock.t += config.AUTOSAVE_MAX_S + 1
    app.tick()
    assert app.path.read_text() == "precious"


def test_no_wifi_object_means_ctrl_w_shows_wifi_not_available(tmp_path):
    app, _, _ = wifi_menu_app(tmp_path, None)
    app.handle(Command("wifi"))
    assert app.screen == "edit"
    assert "not available" in app.status


def test_a_failed_scan_shows_why_instead_of_an_empty_list(tmp_path):
    wifi = FakeWifi([])
    wifi.last_error = "Not authorized to control networking."
    app, _, _ = wifi_menu_app(tmp_path, wifi)
    app.handle(Command("wifi"))
    settle(app, lambda: not app._wifi_scanning)
    assert "Not authorized" in app._screen_state().rows[0][0]


# ---- Drive sync ----

from typewriter.sync import SyncResult


class FakeRunner:
    def __init__(self, label="sync off"):
        self.label = label
        self.saved = 0
        self.requested = 0
        self.ticks = []
        self.result = None

    def note_saved(self):
        self.saved += 1

    def request_now(self, force=False):
        self.requested += 1
        self.forced = force

    def tick(self, now, wifi_connected):
        self.ticks.append(wifi_connected)
        result, self.result = self.result, None
        return result


def sync_app(tmp_path, runner, wifi="wifi Home"):
    folder = tmp_path / "writing"
    clock = Clock()
    display = ImageFileDisplay(tmp_path / "out.png")
    app = App(folder, display, load_font(config.FONT_PX), clock=clock,
              now=lambda: datetime(2026, 11, 13, 14, 2), shutdown=lambda: None,
              wifi_label=lambda: wifi, sync=runner)
    return app, clock, display


def test_ctrl_y_requests_a_sync_and_shows_status(tmp_path):
    runner = FakeRunner()
    app, _, _ = sync_app(tmp_path, runner)
    app.handle(Command("sync"))
    assert runner.requested == 1
    assert app.status == "syncing..."


def test_ctrl_y_without_sync_says_not_available(tmp_path):
    app, _, _ = sync_app(tmp_path, None)
    app.handle(Command("sync"))
    assert "not available" in app.status


def test_saving_tells_the_runner(tmp_path):
    runner = FakeRunner()
    app, _, _ = sync_app(tmp_path, runner)
    type_text(app, "hi")
    app.handle(Command("save"))
    assert runner.saved == 1


def test_tick_passes_the_wifi_state_to_the_runner(tmp_path):
    for label, expected in [("wifi Home", True), ("wifi off", False), ("wifi n/a", False),
                            ("wifi ...", False), ("wifi -", False)]:
        runner = FakeRunner()
        app, _, _ = sync_app(tmp_path / label.replace(" ", "_").replace("/", "_"), runner, wifi=label)
        app.tick()
        assert runner.ticks == [expected], label


def test_sync_label_appears_in_the_top_bar_state(tmp_path):
    app, _, _ = sync_app(tmp_path, FakeRunner("sync 14:02"))
    assert app._screen_state().sync == "sync 14:02"


def test_a_changed_sync_label_redraws_the_top_right_rect(tmp_path):
    runner = FakeRunner("sync off")
    app, clock, display = sync_app(tmp_path, runner)
    before = len(display.calls)
    runner.label = "sync 14:02"
    clock.t += 0.5
    app.tick()
    assert display.calls[before:] == [(app.geom.top_rect, RefreshMode.FAST)]


def _drive_changes_the_file(app, text):
    app.path.write_text(text)
    os.utime(app.path, ns=(app.path.stat().st_atime_ns, app.path.stat().st_mtime_ns + 5_000_000_000))


def test_a_clean_open_file_reloads_when_drive_changed_it(tmp_path):
    runner = FakeRunner()
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "w.md").write_text("old")
    app, clock, _ = sync_app(tmp_path, runner)
    assert app.buffer.text() == "old"
    _drive_changes_the_file(app, "from drive")
    runner.result = SyncResult("ok", "")
    clock.t += 0.5
    app.tick()
    assert app.buffer.text() == "from drive"
    assert app.status == "updated from Drive"


def test_a_dirty_buffer_is_left_alone_when_drive_changed_the_file(tmp_path):
    runner = FakeRunner()
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "w.md").write_text("old")
    app, clock, _ = sync_app(tmp_path, runner)
    app.buffer.insert("mine")
    _drive_changes_the_file(app, "from drive")
    runner.result = SyncResult("ok", "")
    clock.t += 0.5
    app.tick()
    assert "mine" in app.buffer.text()
    assert app.status == "changed on Drive"


def test_our_own_save_is_not_mistaken_for_a_drive_change(tmp_path):
    runner = FakeRunner()
    app, clock, _ = sync_app(tmp_path, runner)
    type_text(app, "hi")
    app.handle(Command("save"))
    runner.result = SyncResult("ok", "")
    clock.t += 0.5
    app.tick()
    assert app.status != "updated from Drive" and app.status != "changed on Drive"


def test_the_runner_is_not_ticked_once_shutdown_has_begun(tmp_path):
    runner = FakeRunner()
    app, _, _ = sync_app(tmp_path, runner)
    app.handle(Command("quit"))
    app.handle(Command("down"))
    app.handle(Command("enter"))
    assert app.screen == "bye"
    count = len(runner.ticks)
    app.tick()
    assert len(runner.ticks) == count


# ---- delete from the Open screen ----


def folder_with(tmp_path, **named):
    folder = tmp_path / "writing"
    folder.mkdir(exist_ok=True)
    for i, (name, text) in enumerate(named.items()):
        p = folder / name
        p.write_text(text)
        os.utime(p, (1000 + i, 1000 + i))
    return folder


def open_screen(app):
    app.handle(Command("open"))
    assert app.screen == "open"


def test_ctrl_d_on_the_open_screen_asks_before_deleting(tmp_path):
    folder = folder_with(tmp_path, **{"a.md": "A", "b.md": "B"})
    app, _, _ = make_app(tmp_path, folder)
    open_screen(app)
    app.handle(Command("trash"))
    assert app.screen == "confirm_delete"
    assert (folder / "b.md").exists() and (folder / "a.md").exists()
    assert "b.md" in [r[0] for r in app._screen_state().rows]


def test_escape_cancels_the_delete(tmp_path):
    folder = folder_with(tmp_path, **{"a.md": "A"})
    app, _, _ = make_app(tmp_path, folder)
    open_screen(app)
    app.handle(Command("trash"))
    app.handle(Command("escape"))
    assert app.screen == "open" and (folder / "a.md").exists()


def test_enter_deletes_and_returns_to_the_open_list(tmp_path):
    folder = folder_with(tmp_path, **{"a.md": "A", "b.md": "B"})
    app, _, _ = make_app(tmp_path, folder)
    open_screen(app)
    app.handle(Command("down"))  # a.md, the older one (not the open file)
    app.handle(Command("trash"))
    app.handle(Command("enter"))
    assert app.screen == "open"
    assert not (folder / "a.md").exists()
    assert (folder / ".trash" / "a.md").read_text() == "A"
    assert [p.name for p in app._files] == ["b.md"]


def test_deleting_the_open_file_opens_the_next_one(tmp_path):
    folder = folder_with(tmp_path, **{"a.md": "A", "b.md": "B"})
    app, _, _ = make_app(tmp_path, folder)
    assert app.path.name == "b.md"
    open_screen(app)
    app.handle(Command("trash"))
    app.handle(Command("enter"))
    assert not (folder / "b.md").exists()
    assert app.path.name == "a.md" and app.buffer.text() == "A"


def test_deleting_the_only_file_leaves_a_new_empty_file_ready_to_write(tmp_path):
    folder = folder_with(tmp_path, **{"a.md": "A"})
    app, _, _ = make_app(tmp_path, folder)
    open_screen(app)
    app.handle(Command("trash"))
    app.handle(Command("enter"))
    assert (folder / ".trash" / "a.md").exists()
    assert app.path.name != "a.md" and app.buffer.text() == ""
    app.handle(Command("escape"))
    type_text(app, "fresh")
    app.handle(Command("save"))
    assert app.path.read_text() == "fresh"


def test_unsaved_edits_are_saved_before_the_open_file_is_deleted(tmp_path):
    folder = folder_with(tmp_path, **{"a.md": "A"})
    app, _, _ = make_app(tmp_path, folder)
    type_text(app, "x")
    open_screen(app)
    app.handle(Command("trash"))
    app.handle(Command("enter"))
    assert (folder / ".trash" / "a.md").read_text() == "Ax"


def test_a_save_after_drive_changed_the_file_keeps_drives_version(tmp_path):
    runner = FakeRunner()
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "w.md").write_text("old")
    app, _, _ = sync_app(tmp_path, runner)
    app.buffer.insert("mine")
    _drive_changes_the_file(app, "from drive")
    app.handle(Command("save"))
    assert "mine" in app.path.read_text()
    kept = [p for p in folder.iterdir() if p.name.startswith("w.md.") and not p.name.endswith((".bak", ".tmp"))]
    assert [p.read_text() for p in kept] == ["from drive"]
    assert "Drive" in app.status


def test_a_timestamp_only_change_neither_reloads_nor_warns(tmp_path):
    runner = FakeRunner()
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "w.md").write_text("same")
    app, clock, _ = sync_app(tmp_path, runner)
    row, col = app.buffer.row, app.buffer.col
    app.buffer.move("home")
    stamp = app.path.stat().st_mtime_ns + 5_000_000_000
    os.utime(app.path, ns=(stamp, stamp))
    runner.result = SyncResult("ok", "")
    clock.t += 0.5
    app.tick()
    assert (app.buffer.row, app.buffer.col) == (row, 0)
    assert app.status == ""


def test_an_open_file_renamed_away_by_sync_shows_a_conflict_status(tmp_path):
    runner = FakeRunner()
    folder = tmp_path / "writing"
    folder.mkdir()
    (folder / "w.md").write_text("old")
    app, clock, _ = sync_app(tmp_path, runner)
    app.path.rename(folder / "w.md.conflict1")
    runner.result = SyncResult("conflict", "")
    clock.t += 0.5
    app.tick()
    assert "conflict" in app.status.lower()


def test_deleting_a_file_requests_a_forced_sync(tmp_path):
    runner = FakeRunner()
    folder = folder_with(tmp_path, **{"a.md": "A", "b.md": "B"})
    app, _, _ = sync_app(tmp_path, runner)
    open_screen(app)
    app.handle(Command("down"))
    app.handle(Command("trash"))
    app.handle(Command("enter"))
    assert runner.requested == 1 and runner.forced is True

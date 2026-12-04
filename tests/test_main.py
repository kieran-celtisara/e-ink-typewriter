import pytest

from typewriter import config as _config
from typewriter import files

REAL_CAT = _config.SPLASH_CAT
from typewriter.__main__ import main, parse_args
from typewriter.input_evdev import key_name
from typewriter.keys import Char, Command


def test_parse_args_defaults():
    args = parse_args([])
    assert args.display == "image"
    assert args.input == "terminal"
    assert args.image_path == "out.png"


def test_main_runs_scripted_events_and_saves(tmp_path):
    folder = tmp_path / "writing"
    code = main(
        ["--dir", str(folder), "--image-path", str(tmp_path / "o.png")],
        events=[Char("h"), Char("i"), Command("save"), None],
    )
    assert code == 0
    saved = files.list_files(folder)
    assert len(saved) == 1
    assert saved[0].read_text() == "hi"
    assert (tmp_path / "o.png").exists()


def test_main_saves_unsaved_text_when_input_ends(tmp_path):
    folder = tmp_path / "writing"
    main(
        ["--dir", str(folder), "--image-path", str(tmp_path / "o.png")],
        events=[Char("x"), Char("y")],
    )
    assert files.list_files(folder)[0].read_text() == "xy"


def test_main_explains_how_to_get_the_panel_library_when_it_is_missing(tmp_path, monkeypatch):
    def no_library(vcom, **kwargs):
        raise ImportError("No module named 'IT8951'")

    monkeypatch.setattr("typewriter.display_it8951.IT8951Display", no_library)
    with pytest.raises(SystemExit, match="Pi extras"):
        main(["--dir", str(tmp_path), "--display", "it8951"], events=[])


def test_main_drives_the_panel_with_this_panels_vcom(tmp_path, monkeypatch):
    from typewriter import config
    from typewriter.display import ImageFileDisplay

    made = []

    def fake_panel(vcom, **kwargs):
        made.append(vcom)
        return ImageFileDisplay(tmp_path / "panel.png")

    monkeypatch.setattr("typewriter.display_it8951.IT8951Display", fake_panel)
    main(["--dir", str(tmp_path / "w"), "--display", "it8951"], events=[])
    assert made == [config.PANEL_VCOM] == [-2.81]


def test_key_name_handles_evdev_shapes():
    assert key_name("KEY_A") == "KEY_A"
    assert key_name(["KEY_MIN_INTERESTING", "KEY_MUTE"]) == "KEY_MIN_INTERESTING"
    assert key_name(None) is None


def test_terminal_mode_shut_down_exits_instead_of_shutting_down(tmp_path, monkeypatch):
    from typewriter import power

    monkeypatch.setattr(power, "safe_shutdown", lambda: pytest.fail("real shutdown ran"))
    folder = tmp_path / "writing"
    main(
        ["--dir", str(folder), "--image-path", str(tmp_path / "o.png")],
        events=[Char("a"), Command("quit"), Command("down"), Command("enter"), Char("z")],
    )
    assert files.list_files(folder)[0].read_text() == "a"


def test_sigterm_saves_unsaved_text_and_restores_handler(tmp_path):
    import os
    import signal

    before = signal.getsignal(signal.SIGTERM)

    def events():
        yield Char("h")
        yield Char("i")
        os.kill(os.getpid(), signal.SIGTERM)
        yield Char("!")

    folder = tmp_path / "writing"
    main(["--dir", str(folder), "--image-path", str(tmp_path / "o.png")], events=events())
    assert files.list_files(folder)[0].read_text() == "hi"
    assert signal.getsignal(signal.SIGTERM) == before


def _splash_run(tmp_path, monkeypatch, cat):
    from typewriter import config
    from typewriter.display import ImageFileDisplay

    shown = []

    class Spy(ImageFileDisplay):
        def show(self, image, dirty=None, mode=None):
            shown.append(image.copy())
            super().show(image, dirty, mode) if mode else super().show(image, dirty)

    monkeypatch.setattr("typewriter.display_it8951.IT8951Display", lambda vcom, **kwargs: Spy(tmp_path / "p.png"))
    monkeypatch.setattr(config, "SPLASH_CAT", cat)
    main(["--dir", str(tmp_path / "w"), "--display", "it8951"], events=[])
    return shown


def test_main_starts_with_the_splash_on_the_panel_when_the_assets_exist(tmp_path, monkeypatch):
    from typewriter import config
    from typewriter.splash import load_splash

    shown = _splash_run(tmp_path, monkeypatch, config.SPLASH_CAT)
    first = load_splash((1448, 1072), config.SPLASH_CAT, config.SPLASH_TITLE)[0]
    assert shown[0].tobytes() == first.tobytes()


def test_main_starts_the_editor_when_the_splash_assets_are_missing(tmp_path, monkeypatch):
    from typewriter import config
    from typewriter.splash import load_splash

    shown = _splash_run(tmp_path, monkeypatch, tmp_path / "missing.gif")
    splash0 = load_splash((1448, 1072), REAL_CAT, config.SPLASH_TITLE)[0]
    assert shown[0].tobytes() != splash0.tobytes()


def test_main_passes_the_configured_fast_mode_to_the_panel(tmp_path, monkeypatch):
    from typewriter import config
    from typewriter.display import ImageFileDisplay

    got = {}

    def fake_panel(vcom, fast_mode):
        got["fast_mode"] = fast_mode
        return ImageFileDisplay(tmp_path / "p.png")

    monkeypatch.setattr("typewriter.display_it8951.IT8951Display", fake_panel)
    monkeypatch.setattr(config, "PANEL_FAST_MODE", "A2")
    main(["--dir", str(tmp_path / "w"), "--display", "it8951"], events=[])
    assert got["fast_mode"] == 6


def test_unknown_fast_mode_is_rejected(tmp_path, monkeypatch):
    from typewriter import config

    monkeypatch.setattr(config, "PANEL_FAST_MODE", "TURBO")
    monkeypatch.setattr("typewriter.display_it8951.IT8951Display", lambda vcom, **kw: None)
    with pytest.raises(SystemExit, match="PANEL_FAST_MODE"):
        main(["--dir", str(tmp_path / "w"), "--display", "it8951"], events=[])


def test_shutdown_does_not_touch_the_panel_again_on_exit(tmp_path):
    from typewriter.display import ImageFileDisplay

    closed = []

    class Spy(ImageFileDisplay):
        def close(self):
            closed.append(1)

    import typewriter.__main__ as entry

    original = entry._make_display
    entry._make_display = lambda args: Spy(tmp_path / "p.png")
    try:
        main(
            ["--dir", str(tmp_path / "w"), "--image-path", str(tmp_path / "o.png")],
            events=[Char("a"), Command("quit"), Command("down"), Command("enter")],
        )
    finally:
        entry._make_display = original
    assert closed == []

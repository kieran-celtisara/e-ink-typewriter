import pytest

from typewriter import files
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
    def no_library(vcom):
        raise ImportError("No module named 'IT8951'")

    monkeypatch.setattr("typewriter.display_it8951.IT8951Display", no_library)
    with pytest.raises(SystemExit, match="Pi extras"):
        main(["--dir", str(tmp_path), "--display", "it8951"], events=[])


def test_main_drives_the_panel_with_this_panels_vcom(tmp_path, monkeypatch):
    from typewriter import config
    from typewriter.display import ImageFileDisplay

    made = []

    def fake_panel(vcom):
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

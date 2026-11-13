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


def test_main_rejects_missing_it8951_backend(tmp_path):
    with pytest.raises(SystemExit):
        main(["--dir", str(tmp_path), "--display", "it8951"], events=[])


def test_key_name_handles_evdev_shapes():
    assert key_name("KEY_A") == "KEY_A"
    assert key_name(["KEY_MIN_INTERESTING", "KEY_MUTE"]) == "KEY_MIN_INTERESTING"
    assert key_name(None) is None

from pathlib import Path

from typewriter.modes import NotesMode, mode_for_path


def test_notes_mode_bolds_headings():
    mode = NotesMode()
    assert mode.style_line("# Title").bold is True
    assert mode.style_line("plain text").bold is False


def test_mode_for_path_defaults_to_notes():
    for name in ["x.md", "x.txt", "x.fountain", "x.xyz", "noext"]:
        assert mode_for_path(Path(name)).name == "NOTES"

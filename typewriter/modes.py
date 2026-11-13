from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class LineStyle:
    bold: bool


class Mode(Protocol):
    name: str

    def style_line(self, text: str) -> LineStyle: ...


class NotesMode:
    name = "NOTES"

    def style_line(self, text: str) -> LineStyle:
        return LineStyle(bold=text.startswith("#"))


def mode_for_path(path: Path) -> Mode:
    """Pick the editing mode for a file. v1 has only notes mode."""
    return NotesMode()

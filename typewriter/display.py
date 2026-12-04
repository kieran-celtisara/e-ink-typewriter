from enum import Enum
from pathlib import Path
from typing import Protocol

from PIL import Image

from typewriter import config

Rect = tuple[int, int, int, int]  # left, top, right, bottom


class RefreshMode(Enum):
    FAST = "fast"
    FULL = "full"


class Display(Protocol):
    size: tuple[int, int]
    supports_regions: bool

    def show(
        self,
        image: Image.Image,
        dirty: Rect | None = None,
        mode: RefreshMode = RefreshMode.FULL,
    ) -> None: ...

    def blank(self) -> None: ...

    def close(self) -> None: ...


class ImageFileDisplay:
    """Writes each frame to a PNG file. Used for development and tests."""

    supports_regions = True

    def __init__(self, path: Path, size: tuple[int, int] = config.SCREEN_SIZE) -> None:
        self.path = Path(path)
        self.size = size
        self.calls: list[tuple[Rect | None, RefreshMode]] = []

    def show(
        self,
        image: Image.Image,
        dirty: Rect | None = None,
        mode: RefreshMode = RefreshMode.FULL,
    ) -> None:
        image.convert("L").save(self.path)
        self.calls.append((dirty, mode))

    def blank(self) -> None:
        self.show(Image.new("L", self.size, 255))

    def close(self) -> None:
        pass

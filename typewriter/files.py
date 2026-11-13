import os
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class LoadedFile:
    text: str  # always uses "\n"
    eol: str  # "\r\n" if the file used it, else "\n"


def load(path: Path) -> LoadedFile:
    text = path.read_bytes().decode("utf-8", errors="surrogateescape")
    if "\r\n" in text:
        return LoadedFile(text.replace("\r\n", "\n"), "\r\n")
    return LoadedFile(text, "\n")


def save_atomic(path: Path, text: str, eol: str = "\n") -> None:
    """Write `text` to `path` so a crash or power cut never leaves a partial file."""
    data = text.replace("\n", eol).encode("utf-8", errors="surrogateescape")
    fd, tmp_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
    _fsync_directory(path.parent)


def _fsync_directory(folder: Path) -> None:
    try:
        fd = os.open(folder, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def snapshot_backup(path: Path) -> None:
    if path.exists():
        shutil.copyfile(path, path.with_name(path.name + ".bak"))


def list_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    found = [
        p
        for p in folder.iterdir()
        if p.is_file()
        and not p.name.startswith(".")
        and not p.name.endswith((".bak", ".tmp"))
    ]
    return sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)


def new_file_path(folder: Path, now: datetime) -> Path:
    base = now.strftime("%Y-%m-%d-%H%M")
    candidate = folder / f"{base}.md"
    n = 2
    while candidate.exists():
        candidate = folder / f"{base}-{n}.md"
        n += 1
    return candidate

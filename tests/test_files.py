import os
from datetime import datetime

import pytest

from typewriter import files
from typewriter.files import LoadedFile, list_files, load, new_file_path, save_atomic, snapshot_backup


def test_save_atomic_roundtrip_with_crlf(tmp_path):
    p = tmp_path / "a.md"
    save_atomic(p, "a\nb", "\r\n")
    assert p.read_bytes() == b"a\r\nb"
    assert load(p) == LoadedFile("a\nb", "\r\n")


def test_load_defaults_to_lf(tmp_path):
    p = tmp_path / "a.md"
    p.write_bytes(b"a\nb\n")
    assert load(p) == LoadedFile("a\nb\n", "\n")


def test_non_utf8_bytes_preserved(tmp_path):
    p = tmp_path / "a.txt"
    original = b"caf\xe9\n"
    p.write_bytes(original)
    loaded = load(p)
    save_atomic(p, loaded.text, loaded.eol)
    assert p.read_bytes() == original


def test_utf8_roundtrip(tmp_path):
    p = tmp_path / "a.md"
    save_atomic(p, "café \U0001F600")
    assert load(p).text == "café \U0001F600"


def test_atomic_failure_keeps_original(tmp_path, monkeypatch):
    p = tmp_path / "a.md"
    p.write_text("original")

    def boom(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(files.os, "replace", boom)
    with pytest.raises(OSError):
        save_atomic(p, "new text")
    assert p.read_text() == "original"
    assert sorted(os.listdir(tmp_path)) == ["a.md"]


def test_snapshot_backup_copies_content(tmp_path):
    p = tmp_path / "a.md"
    p.write_text("old")
    snapshot_backup(p)
    assert (tmp_path / "a.md.bak").read_text() == "old"


def test_snapshot_backup_missing_file_is_noop(tmp_path):
    snapshot_backup(tmp_path / "missing.md")
    assert os.listdir(tmp_path) == []


def test_list_files_newest_first_and_ignores_bak(tmp_path):
    old = tmp_path / "old.md"
    new = tmp_path / "new.txt"
    old.write_text("x")
    new.write_text("y")
    (tmp_path / "old.md.bak").write_text("z")
    (tmp_path / ".hidden").write_text("h")
    (tmp_path / ".old.md.abc.tmp").write_text("t")
    (tmp_path / "sub").mkdir()
    os.utime(old, (1000, 1000))
    os.utime(new, (2000, 2000))
    assert [p.name for p in list_files(tmp_path)] == ["new.txt", "old.md"]


def test_list_files_missing_folder_is_empty(tmp_path):
    assert list_files(tmp_path / "nope") == []


def test_new_file_path_name_and_collision(tmp_path):
    now = datetime(2026, 11, 13, 14, 2)
    first = new_file_path(tmp_path, now)
    assert first.name == "2026-11-13-1402.md"
    first.write_text("x")
    second = new_file_path(tmp_path, now)
    assert second.name == "2026-11-13-1402-2.md"
    second.write_text("y")
    assert new_file_path(tmp_path, now).name == "2026-11-13-1402-3.md"


def test_move_to_trash_moves_the_file_into_a_hidden_folder_that_list_files_ignores(tmp_path):
    note = tmp_path / "a.md"
    note.write_text("hello")
    dest = files.move_to_trash(note)
    assert not note.exists()
    assert dest.parent == tmp_path / ".trash" and dest.read_text() == "hello"
    assert list_files(tmp_path) == []


def test_move_to_trash_does_not_overwrite_an_existing_trash_file(tmp_path):
    first = tmp_path / "a.md"
    first.write_text("one")
    files.move_to_trash(first)
    again = tmp_path / "a.md"
    again.write_text("two")
    dest = files.move_to_trash(again)
    texts = sorted(p.read_text() for p in (tmp_path / ".trash").iterdir())
    assert texts == ["one", "two"] and dest.read_text() == "two"


def test_move_to_trash_takes_the_backup_copy_along(tmp_path):
    note = tmp_path / "a.md"
    note.write_text("x")
    (tmp_path / "a.md.bak").write_text("old")
    files.move_to_trash(note)
    assert not (tmp_path / "a.md.bak").exists()
    assert any(p.read_text() == "old" for p in (tmp_path / ".trash").iterdir())

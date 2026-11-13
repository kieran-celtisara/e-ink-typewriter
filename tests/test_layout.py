import time

from typewriter.layout import Row, cursor_row_col, scroll_top, wrap


def slices(lines, rows):
    return [lines[r.line][r.start : r.end] for r in rows]


def test_wrap_breaks_after_space():
    lines = ["hello world foo"]
    assert slices(lines, wrap(lines, 11)) == ["hello ", "world foo"]


def test_wrap_hard_breaks_long_word():
    lines = ["x" * 25]
    assert [r.end - r.start for r in wrap(lines, 10)] == [10, 10, 5]


def test_wrap_very_long_word_is_fast_and_bounded():
    lines = ["y" * 5000]
    start = time.monotonic()
    rows = wrap(lines, 40)
    assert time.monotonic() - start < 1.0
    assert all(r.end - r.start <= 40 for r in rows)
    assert len(rows) == 125


def test_wrap_empty_line_gives_one_row():
    assert wrap([""], 10) == [Row(0, 0, 0)]


def test_wrap_keeps_line_numbers():
    rows = wrap(["ab", "", "cd"], 10)
    assert [r.line for r in rows] == [0, 1, 2]


def test_rows_partition_line():
    lines = ["hello world foo", "a b c d e f g h", "x" * 33, "", "word  with   spaces "]
    rows = wrap(lines, 7)
    for i, line in enumerate(lines):
        assert "".join(slices(lines, [r for r in rows if r.line == i])) == line


def test_cursor_row_col():
    lines = ["hello world foo"]
    rows = wrap(lines, 11)
    assert cursor_row_col(rows, 0, 6) == (1, 0)
    assert cursor_row_col(rows, 0, 15) == (1, 9)
    assert cursor_row_col(rows, 0, 0) == (0, 0)


def test_cursor_on_empty_line():
    rows = wrap(["a", "", "b"], 10)
    assert cursor_row_col(rows, 1, 0) == (1, 0)


def test_scroll_top():
    assert scroll_top(0, 12, 10) == 3
    assert scroll_top(5, 3, 10) == 3
    assert scroll_top(2, 5, 10) == 2


def test_wrap_50k_words_is_fast_enough():
    lines = ["the quick brown fox jumps over the lazy dog again"] * 5500
    start = time.monotonic()
    wrap(lines, 50)
    assert time.monotonic() - start < 1.0

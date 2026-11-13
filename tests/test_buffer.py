from typewriter.buffer import TextBuffer


def test_insert_and_text():
    b = TextBuffer.from_text("")
    b.insert("hi")
    assert b.text() == "hi"
    assert (b.row, b.col) == (0, 2)
    assert b.dirty is True


def test_newline_splits_line():
    b = TextBuffer.from_text("hello")
    b.col = 2
    b.newline()
    assert b.lines == ["he", "llo"]
    assert (b.row, b.col) == (1, 0)


def test_backspace_joins_lines():
    b = TextBuffer.from_text("ab\ncd")
    b.row, b.col = 1, 0
    b.backspace()
    assert b.lines == ["abcd"]
    assert (b.row, b.col) == (0, 2)


def test_backspace_removes_previous_character():
    b = TextBuffer.from_text("abc")
    b.col = 2
    b.backspace()
    assert b.lines == ["ac"]
    assert b.col == 1


def test_backspace_at_start_of_document_does_nothing():
    b = TextBuffer.from_text("abc")
    b.backspace()
    assert b.lines == ["abc"]
    assert b.dirty is False


def test_delete_joins_next_line():
    b = TextBuffer.from_text("ab\ncd")
    b.row, b.col = 0, 2
    b.delete()
    assert b.lines == ["abcd"]
    assert (b.row, b.col) == (0, 2)


def test_delete_removes_character_under_cursor():
    b = TextBuffer.from_text("abc")
    b.col = 1
    b.delete()
    assert b.lines == ["ac"]


def test_move_up_clamps_column():
    b = TextBuffer.from_text("ab\ncdefg")
    b.row, b.col = 1, 5
    b.move("up")
    assert (b.row, b.col) == (0, 2)


def test_move_left_wraps_to_previous_line_end():
    b = TextBuffer.from_text("ab\ncd")
    b.row, b.col = 1, 0
    b.move("left")
    assert (b.row, b.col) == (0, 2)


def test_move_right_wraps_to_next_line_start():
    b = TextBuffer.from_text("ab\ncd")
    b.row, b.col = 0, 2
    b.move("right")
    assert (b.row, b.col) == (1, 0)


def test_move_home_and_end():
    b = TextBuffer.from_text("hello")
    b.move("end")
    assert b.col == 5
    b.move("home")
    assert b.col == 0


def test_word_count():
    assert TextBuffer.from_text("one two\n\nthree").word_count() == 3


def test_trailing_newline_roundtrip():
    assert TextBuffer.from_text("a\n").text() == "a\n"


def test_from_text_is_clean():
    assert TextBuffer.from_text("x").dirty is False


def test_mark_clean():
    b = TextBuffer.from_text("")
    b.insert("x")
    b.mark_clean()
    assert b.dirty is False

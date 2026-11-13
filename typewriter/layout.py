from dataclasses import dataclass


@dataclass(frozen=True)
class Row:
    """A screen row: the slice [start, end) of lines[line]."""

    line: int
    start: int
    end: int


def wrap(lines: list[str], width: int) -> list[Row]:
    """Soft-wrap lines into rows of at most `width` characters.

    A row is the longest prefix that ends just after a space; if there is
    none, the row hard-breaks at `width`. Rows of one line partition it.
    """
    rows: list[Row] = []
    for i, text in enumerate(lines):
        n = len(text)
        if n == 0:
            rows.append(Row(i, 0, 0))
            continue
        start = 0
        while start < n:
            if n - start <= width:
                end = n
            else:
                space = text.rfind(" ", start, start + width)
                end = space + 1 if space >= 0 else start + width
            rows.append(Row(i, start, end))
            start = end
    return rows


def cursor_row_col(rows: list[Row], line: int, col: int) -> tuple[int, int]:
    """Map a buffer position to (row index, column inside that row)."""
    last = None
    for idx, row in enumerate(rows):
        if row.line != line:
            continue
        if row.start <= col < row.end:
            return idx, col - row.start
        last = idx
    if last is None:
        raise ValueError(f"line {line} has no rows")
    return last, col - rows[last].start


def scroll_top(prev_top: int, cursor_row: int, rows_visible: int) -> int:
    """Smallest scroll position that keeps the cursor row visible."""
    if cursor_row < prev_top:
        return cursor_row
    if cursor_row >= prev_top + rows_visible:
        return cursor_row - rows_visible + 1
    return prev_top

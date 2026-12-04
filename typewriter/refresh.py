"""Decide how much of the screen to redraw after each key, and when to clean the whole panel."""

from __future__ import annotations

from typewriter.display import Rect, RefreshMode
from typewriter.render import Geometry, ScreenState


def _row(state: ScreenState, index: int):
    return state.rows[index] if index < len(state.rows) else None


def changed_rects(prev: ScreenState | None, new: ScreenState, geom: Geometry) -> list[Rect] | None:
    """The screen areas that differ between two frames of the same screen.

    Returns [] when nothing needs drawing and None when there is no earlier frame to compare with.
    The first rectangle covers every text row that changed (rows whose text or boldness differ, and the
    rows the cursor left and reached); then the top-right WiFi area if it changed, and the bottom bar when the word count or status changed.
    The title bar is not compared: a different title or mode means a different screen, which the caller redraws whole.
    """
    if prev is None:
        return None
    rows = {
        i for i in range(min(max(len(prev.rows), len(new.rows)), geom.rows))
        if _row(prev, i) != _row(new, i)
    }
    if prev.cursor != new.cursor:
        rows |= {c[0] for c in (prev.cursor, new.cursor) if c is not None and 0 <= c[0] < geom.rows}
    if prev.highlight != new.highlight:
        rows |= {h for h in (prev.highlight, new.highlight) if h is not None and 0 <= h < geom.rows}
    rects: list[Rect] = []
    if rows:
        first, last = geom.row_rect(min(rows)), geom.row_rect(max(rows))
        rects.append((first[0], first[1], last[2], last[3]))
    if (prev.wifi, prev.sync) != (new.wifi, new.sync):
        rects.append(geom.top_rect)
    if (prev.words, prev.status) != (new.words, new.status):
        rects.append(geom.bottom_rect)
    return rects


class RefreshPlanner:
    """Fast updates for typing, with a full refresh to clear ghosting now and then."""

    def __init__(self, full_every_s: float, full_every_n: int) -> None:
        if full_every_s <= 0 or full_every_n <= 0:
            raise ValueError("full_every_s and full_every_n must be positive")
        self._every_s = full_every_s
        self._every_n = full_every_n
        self._last_full: float | None = None
        self._fast = 0
        self._last_update = 0.0

    def plan(
        self, now: float, dirty: Rect | None, scrolled: bool, screen_changed: bool
    ) -> tuple[Rect | None, RefreshMode]:
        full = (
            screen_changed
            or scrolled
            or dirty is None
            or self._last_full is None
            or now - self._last_full >= self._every_s
            or self._fast >= self._every_n
        )
        self._last_update = now
        if full:
            self._last_full, self._fast = now, 0
            return None, RefreshMode.FULL
        self._fast += 1
        return dirty, RefreshMode.FAST

    def idle_clean_due(self, now: float, idle_s: float) -> bool:
        """True when fast updates have left ghosting and nothing has been drawn for `idle_s`."""
        return self._fast > 0 and now - self._last_update >= idle_s

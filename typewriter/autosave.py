from typewriter import config


class AutosavePolicy:
    """Decides when to autosave: after `idle_s` quiet, or `max_s` of typing."""

    def __init__(
        self, idle_s: float = config.AUTOSAVE_IDLE_S, max_s: float = config.AUTOSAVE_MAX_S
    ) -> None:
        self.idle_s = idle_s
        self.max_s = max_s
        self._first_unsaved: float | None = None
        self._last_edit = 0.0

    def note_edit(self, now: float) -> None:
        if self._first_unsaved is None:
            self._first_unsaved = now
        self._last_edit = now

    def note_saved(self, now: float) -> None:
        self._first_unsaved = None

    def should_save(self, now: float) -> bool:
        if self._first_unsaved is None:
            return False
        return (
            now - self._last_edit >= self.idle_s
            or now - self._first_unsaved >= self.max_s
        )

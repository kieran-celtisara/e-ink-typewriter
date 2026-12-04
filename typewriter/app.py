import dataclasses
import queue
import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageChops

from typewriter import config, files, power
from typewriter.autosave import AutosavePolicy
from typewriter.buffer import TextBuffer
from typewriter.display import Display, Rect, RefreshMode
from typewriter.keys import Char, Command, Event
from typewriter.layout import cursor_row_col, scroll_top, wrap
from typewriter.modes import Mode, mode_for_path
from typewriter.refresh import RefreshPlanner, changed_rects
from typewriter.render import ScreenState, render_screen, text_geometry
from typewriter.sync import SyncResult, SyncRunner
from typewriter.wifi import Network, Wifi

_QUIT_ITEMS = ["Back", "Shut down"]
_MOVES = {"left", "right", "home", "end"}


class App:
    """The editor: screens (edit, open, quit, bye = blank screen while halting), saving and autosave."""

    def __init__(
        self,
        folder: Path,
        display: Display,
        font,
        clock: Callable[[], float] = time.monotonic,
        now: Callable[[], datetime] = datetime.now,
        shutdown: Callable[[], None] = power.safe_shutdown,
        splash: list[Image.Image] | None = None,
        wifi_label: Callable[[], str] = lambda: "wifi -",
        wifi: Wifi | None = None,
        sync: SyncRunner | None = None,
    ) -> None:
        self.folder = Path(folder)
        self.display = display
        self.font = font
        self.clock = clock
        self.now = now
        self._shutdown = shutdown
        self._wifi_label = wifi_label
        self._sync = sync
        self._disk_mtime: int | None = None  # the open file's mtime when we last loaded or saved it
        self._disk_text: str | None = None  # ...and its text then, to tell a real change from a touched timestamp
        self.geom = text_geometry(display.size, font)
        self.policy = AutosavePolicy()
        self.screen = "edit"
        self.status = ""
        self.buffer = TextBuffer()
        self.path = self.folder
        self.mode: Mode = mode_for_path(self.path)
        self.eol = "\n"
        self._needs_backup = False
        self._top = 0
        self._menu_index = 0
        self._menu_top = 0
        self._files: list[Path] = []
        self._planner = RefreshPlanner(config.REFRESH_FULL_EVERY_S, config.REFRESH_FULL_EVERY_N)
        self._shown: ScreenState | None = None
        self._shown_screen = ""
        self._shown_top = 0
        self._render_pending = False
        self._wifi = wifi
        self._delete_target: Path | None = None
        self._wifi_networks: list[Network] = []
        self._wifi_scanning = False
        self._wifi_ssid = ""
        self._wifi_password = ""
        self._wifi_epoch = 0  # bumped when the user leaves, so a late scan or connect result is dropped
        self._wifi_results: queue.Queue = queue.Queue()
        self._splash: list[Image.Image] = []
        self._splash_index = 0
        self._splash_at = 0.0

        self.folder.mkdir(parents=True, exist_ok=True)
        for candidate in files.list_files(self.folder):
            if self.open_file(candidate):
                break
        else:
            failure = self.status
            self.new_file()
            self.status = failure
        if splash:
            self._start_splash(splash)
        else:
            self._render()

    # ---- files ----

    def save(self) -> bool:
        ok = self._write()
        if ok:
            # The next write snapshots what was just saved into <name>.bak.
            self._needs_backup = True
        return ok

    def _write(self) -> bool:
        try:
            if self._needs_backup:
                files.snapshot_backup(self.path)
                self._needs_backup = False
            kept = files.preserve_copy(self.path).name if self._external_change() else None
            files.save_atomic(self.path, self.buffer.text(), self.eol)
        except OSError as exc:
            self.status = f"Save failed: {exc.strerror or exc}"
            return False
        self.buffer.mark_clean()
        self.policy.note_saved(self.clock())
        self.status = f"saved {self.now():%H:%M}"
        if kept:
            self.status += f", Drive copy kept as {kept}"
        self._disk_mtime = self._mtime(self.path)
        self._disk_text = self.buffer.text()
        if self._sync is not None:
            self._sync.note_saved()
        return True

    @staticmethod
    def _mtime(path: Path) -> int | None:
        try:
            return path.stat().st_mtime_ns
        except OSError:
            return None

    def _flush_before_switch(self) -> bool:
        return not self.buffer.dirty or self.save()

    def open_file(self, path: Path) -> bool:
        if not self._flush_before_switch():
            return False
        try:
            loaded = files.load(path)
        except OSError as exc:
            self.status = f"Open failed: {path.name}: {exc.strerror or exc}"
            self.screen = "edit"
            return False
        self.buffer = TextBuffer.from_text(loaded.text)
        self.buffer.row = len(self.buffer.lines) - 1
        self.buffer.col = len(self.buffer.lines[-1])
        self.eol = loaded.eol
        self.path = path
        self._disk_mtime = self._mtime(path)
        self._disk_text = loaded.text
        self.mode = mode_for_path(path)
        self.policy = AutosavePolicy()
        self._needs_backup = True
        self._top = 0
        self.status = ""
        self.screen = "edit"
        return True

    def new_file(self) -> None:
        if not self._flush_before_switch():
            return
        self.buffer = TextBuffer()
        self.path = files.new_file_path(self.folder, self.now())
        self._disk_mtime = None
        self._disk_text = ""
        self.mode = mode_for_path(self.path)
        self.eol = "\n"
        self.policy = AutosavePolicy()
        self._needs_backup = False
        self._top = 0
        self.status = ""
        self.screen = "edit"

    # ---- events ----

    def handle(self, event: Event, render: bool = True) -> None:
        """Apply one event. With render=False the redraw waits for flush(),
        so a burst of keystrokes costs one panel update, not one each."""
        if self.screen == "splash":
            self._end_splash()  # the key that skips the splash is not typed
            return
        if self.screen == "edit":
            self._handle_edit(event)
        elif self.screen == "open":
            self._handle_open(event)
        elif self.screen == "quit":
            self._handle_quit(event)
        elif self.screen in ("wifi", "wifi_password", "wifi_connecting"):
            self._handle_wifi(event)
        elif self.screen == "confirm_delete":
            self._handle_confirm_delete(event)
        if render:
            self._render_pending = False
            self._render()
        else:
            self._render_pending = True

    def flush(self) -> None:
        """Draw whatever events handled with render=False changed."""
        if self._render_pending:
            self._render_pending = False
            self._render()

    def tick(self) -> None:
        if self.screen == "bye":
            return
        self._drain_wifi()
        saved = self._autosave()
        if self._sync is not None:
            result = self._sync.tick(self.clock(), self._wifi_connected())
            if result is not None:
                self._after_sync(result)
        if self.screen == "splash":
            self._advance_splash()
            return
        if self.screen != "edit":
            return
        if self._planner.idle_clean_due(self.clock(), config.REFRESH_IDLE_CLEAN_S):
            self._render(force_full=True)
        elif saved or self._top_bar_changed():
            self._render()

    def _wifi_connected(self) -> bool:
        label = self._wifi_label()
        return label.startswith("wifi ") and label not in ("wifi off", "wifi n/a", "wifi ...", "wifi -")

    def _top_bar_changed(self) -> bool:
        if self._shown is None:
            return False
        sync = self._sync.label if self._sync is not None else ""
        return (self._wifi_label(), sync) != (self._shown.wifi, self._shown.sync)

    def _external_change(self) -> bool:
        """True when the open file's text on disk differs from what we last loaded or saved."""
        mtime = self._mtime(self.path)
        if mtime is None or mtime == self._disk_mtime:
            return False
        try:
            return files.load(self.path).text != self._disk_text
        except OSError:
            return False

    def _after_sync(self, result: SyncResult) -> None:
        """Drive may have changed the open file: reload it if clean, otherwise warn and keep ours."""
        if self.screen != "edit":
            return  # the check happens again at the next save, which keeps Drive's version
        if self._mtime(self.path) is None and self._disk_mtime is not None:
            self.status = "Drive conflict: see the Open list"
        elif self._external_change():
            if self.buffer.dirty:
                self.status = "changed on Drive"
            elif self.open_file(self.path):
                self.status = "updated from Drive"
        else:
            self._disk_mtime = self._mtime(self.path)  # only the timestamp changed

    def _autosave(self) -> bool:
        """Write the buffer if the policy says so; True if a save was attempted."""
        if not self.buffer.dirty:
            return False
        now = self.clock()
        if not self.policy.should_save(now):
            return False
        if not self._write():
            self.policy.note_saved(now)
            self.policy.note_edit(now)
        return True

    # ---- splash ----

    def _start_splash(self, frames: list[Image.Image]) -> None:
        self._splash, self._splash_index = frames, 0
        self._splash_at = self.clock()
        self.screen = "splash"
        self.display.show(frames[0], None, RefreshMode.FULL)

    def _advance_splash(self) -> None:
        waited = self.clock() - self._splash_at
        last = self._splash_index == len(self._splash) - 1
        if not last and waited >= config.SPLASH_FRAME_S:
            previous, self._splash_index = self._splash[self._splash_index], self._splash_index + 1
            frame = self._splash[self._splash_index]
            self._splash_at = self.clock()
            box = ImageChops.difference(previous, frame).getbbox()
            if box is not None:
                self.display.show(frame, box, RefreshMode.FAST)
        elif last and waited >= config.SPLASH_HOLD_S:
            self._end_splash()

    def _end_splash(self) -> None:
        self.screen = "edit"
        self._splash = []
        self._render(force_full=True)

    def _handle_edit(self, event: Event) -> None:
        if isinstance(event, Char):
            self.buffer.insert(event.text)
            self.policy.note_edit(self.clock())
            return
        assert isinstance(event, Command)
        name = event.name
        if name == "enter":
            self.buffer.newline()
            self.policy.note_edit(self.clock())
        elif name == "backspace":
            self.buffer.backspace()
            self.policy.note_edit(self.clock())
        elif name == "delete":
            self.buffer.delete()
            self.policy.note_edit(self.clock())
        elif name in _MOVES:
            self.buffer.move(name)
        elif name == "up":
            self._move_rows(-1)
        elif name == "down":
            self._move_rows(1)
        elif name == "pageup":
            self._move_rows(-self.geom.rows)
        elif name == "pagedown":
            self._move_rows(self.geom.rows)
        elif name == "save":
            self.save()
        elif name == "open":
            self._files = files.list_files(self.folder)
            self._menu_index = 0
            self._menu_top = 0
            self.screen = "open"
        elif name == "new":
            self.new_file()
        elif name == "quit":
            self._menu_index = 0
            self.screen = "quit"
        elif name == "wifi":
            self._open_wifi()
        elif name == "sync":
            if self._sync is None:
                self.status = "Sync not available"
            else:
                self._sync.request_now()
                self.status = "syncing..."

    def _move_rows(self, delta: int) -> None:
        """Move the cursor by screen rows, so Up/Down work inside long paragraphs."""
        lines = self.buffer.lines
        rows = wrap(lines, self.geom.cols)
        idx, col_in_row = cursor_row_col(rows, self.buffer.row, self.buffer.col)
        target = min(max(idx + delta, 0), len(rows) - 1)
        if target == idx:
            return
        row = rows[target]
        width = row.end - row.start
        max_col = width if row.end == len(lines[row.line]) else width - 1
        self.buffer.row = row.line
        self.buffer.col = row.start + min(col_in_row, max(max_col, 0))

    def _handle_open(self, event: Event) -> None:
        if not isinstance(event, Command):
            return
        if event.name == "escape":
            self.screen = "edit"
        elif event.name == "up":
            self._menu_index = max(0, self._menu_index - 1)
        elif event.name == "down":
            self._menu_index = min(max(len(self._files) - 1, 0), self._menu_index + 1)
        elif event.name == "trash" and self._files:
            self._delete_target = self._files[self._menu_index]
            self.screen = "confirm_delete"
        elif event.name == "enter":
            if self._files:
                self.open_file(self._files[self._menu_index])
            if self.screen == "open" and not self._files:
                self.screen = "edit"

    # ---- WiFi ----

    def _open_wifi(self) -> None:
        if self._wifi is None:
            self.status = "WiFi not available"
            return
        self._wifi_epoch += 1
        self._wifi_networks, self._wifi_scanning = [], True
        self._menu_index = self._menu_top = 0
        self.screen = "wifi"
        self._run_in_background(self._wifi_epoch, "scan", self._wifi.scan)

    def _run_in_background(self, epoch: int, kind: str, work: Callable) -> None:
        def target() -> None:
            try:
                result = work()
            except Exception as exc:
                result = [] if kind == "scan" else (False, f"wifi failed: {type(exc).__name__}")
            self._wifi_results.put((kind, epoch, result))

        threading.Thread(target=target, daemon=True).start()

    def _drain_wifi(self) -> None:
        while True:
            try:
                kind, epoch, result = self._wifi_results.get_nowait()
            except queue.Empty:
                return
            if epoch != self._wifi_epoch:
                continue  # the user left that screen; drop the late result
            if kind == "scan" and self.screen == "wifi":
                self._wifi_networks, self._wifi_scanning = result, False
                self._render()
            elif kind == "connect" and self.screen == "wifi_connecting":
                self.status = result[1]
                self.screen = "edit"
                self._render()

    def _leave_wifi(self) -> None:
        self._wifi_epoch += 1
        self._wifi_password = ""
        self.screen = "edit"

    def _handle_wifi(self, event: Event) -> None:
        if self.screen == "wifi_connecting":
            if isinstance(event, Command) and event.name == "escape":
                self._leave_wifi()
            return
        if self.screen == "wifi_password":
            self._handle_wifi_password(event)
            return
        if not isinstance(event, Command):
            return
        if event.name == "escape":
            self._leave_wifi()
        elif event.name == "up":
            self._menu_index = max(0, self._menu_index - 1)
        elif event.name == "down":
            self._menu_index = min(max(len(self._wifi_networks) - 1, 0), self._menu_index + 1)
        elif event.name == "enter" and self._wifi_networks:
            net = self._wifi_networks[self._menu_index]
            self._wifi_ssid, self._wifi_password = net.ssid, ""
            if net.secured:
                self.screen = "wifi_password"
            else:
                self._connect()

    def _handle_wifi_password(self, event: Event) -> None:
        if isinstance(event, Char):
            self._wifi_password += event.text
        elif event.name == "backspace":
            self._wifi_password = self._wifi_password[:-1]
        elif event.name == "enter":
            self._connect()
        elif event.name == "escape":
            self._wifi_password = ""
            self.screen = "wifi"

    def _connect(self) -> None:
        ssid, password = self._wifi_ssid, self._wifi_password or None
        self._wifi_password = ""
        self.screen = "wifi_connecting"
        assert self._wifi is not None
        self._run_in_background(self._wifi_epoch, "connect", lambda: self._wifi.connect(ssid, password))

    def _handle_confirm_delete(self, event: Event) -> None:
        if not isinstance(event, Command):
            return
        if event.name == "escape":
            self.screen = "open"
        elif event.name == "enter":
            self._delete_file(self._delete_target)

    def _delete_file(self, target: Path | None) -> None:
        self.screen = "open"
        if target is None:
            return
        if target == self.path and not self._flush_before_switch():
            return  # the unsaved text could not be written, so keep the file
        files.move_to_trash(target)
        if self._sync is not None:
            self._sync.request_now(force=True)  # tell Drive soon; small folders trip the delete safety
        if target == self.path:
            remaining = files.list_files(self.folder)
            if not (remaining and self.open_file(remaining[0])):
                self.new_file()
            self.screen = "open"
        self._files = files.list_files(self.folder)
        self._menu_index = min(self._menu_index, max(len(self._files) - 1, 0))

    def _handle_quit(self, event: Event) -> None:
        if not isinstance(event, Command):
            return
        if event.name == "escape":
            self.screen = "edit"
        elif event.name == "up":
            self._menu_index = max(0, self._menu_index - 1)
        elif event.name == "down":
            self._menu_index = min(len(_QUIT_ITEMS) - 1, self._menu_index + 1)
        elif event.name == "enter":
            if _QUIT_ITEMS[self._menu_index] == "Back":
                self.screen = "edit"
            elif self._flush_before_switch():
                self.screen = "bye"
                power.run_with_timeout(self.display.blank, config.BLANK_TIMEOUT_S)
                try:
                    self._shutdown()
                except Exception as exc:
                    self.screen = "edit"
                    self.status = f"Shutdown failed: {exc}"

    # ---- drawing ----

    def _render(self, force_full: bool = False) -> None:
        if self.screen in ("bye", "splash"):
            return  # bye: the panel was wiped to white; nothing more is drawn before the halt
        state = self._screen_state()
        image = render_screen(state, self.display.size, self.font)
        if not self.display.supports_regions:
            self.display.show(image)
            return
        prev = self._shown
        editing = self.screen == "edit" and self._shown_screen == "edit"
        screen_changed = force_full or prev is None or not editing or (state.title, state.mode_name) != (prev.title, prev.mode_name)
        scrolled = not screen_changed and self._top != self._shown_top
        rects = None if screen_changed or scrolled else changed_rects(prev, state, self.geom)
        self._shown, self._shown_screen, self._shown_top = state, self.screen, self._top
        if rects == []:
            return
        now = self.clock()
        for rect in rects if rects is not None else [None]:
            dirty, mode = self._planner.plan(now, rect, scrolled, screen_changed)
            self.display.show(image, dirty, mode)
            if mode is RefreshMode.FULL:
                break

    def _screen_state(self) -> ScreenState:
        return dataclasses.replace(
            self._build_state(),
            wifi=self._wifi_label(),
            sync=self._sync.label if self._sync is not None else "",
        )

    def _build_state(self) -> ScreenState:
        words = self.buffer.word_count()
        if self.screen == "open":
            names = [p.name for p in self._files] or ["No files"]
            self._menu_top = scroll_top(self._menu_top, self._menu_index, self.geom.rows)
            visible = names[self._menu_top : self._menu_top + self.geom.rows]
            highlight = self._menu_index - self._menu_top if self._files else None
            return ScreenState("Open file", "", [(n, False) for n in visible], None, highlight, words, self.status)
        if self.screen == "wifi":
            if self._wifi_scanning:
                return ScreenState("WiFi", "", [("Scanning...", False)], None, None, words, self.status)
            error = getattr(self._wifi, "last_error", None)
            empty = f"Scan failed: {error}" if error else "No networks"
            names = [n.ssid + ("" if n.secured else " (open)") for n in self._wifi_networks] or [empty]
            self._menu_top = scroll_top(self._menu_top, self._menu_index, self.geom.rows)
            visible = names[self._menu_top : self._menu_top + self.geom.rows]
            highlight = self._menu_index - self._menu_top if self._wifi_networks else None
            return ScreenState("WiFi", "", [(n, False) for n in visible], None, highlight, words, self.status)
        if self.screen == "wifi_password":
            masked = "*" * len(self._wifi_password)
            rows = [(f"Password for {self._wifi_ssid}", False), (masked, False)]
            return ScreenState("WiFi", "", rows, (1, len(masked)), None, words, self.status)
        if self.screen == "wifi_connecting":
            return ScreenState("WiFi", "", [(f"Connecting to {self._wifi_ssid}...", False)], None, None, words, self.status)
        if self.screen == "confirm_delete":
            name = self._delete_target.name if self._delete_target else ""
            rows = [(name, True), ("Enter = delete, Esc = cancel", False)]
            return ScreenState("Delete", "", rows, None, None, words, self.status)
        if self.screen == "quit":
            return ScreenState("Quit", "", [(n, False) for n in _QUIT_ITEMS], None, self._menu_index, words, self.status)
        rows = wrap(self.buffer.lines, self.geom.cols)
        cursor_row, cursor_col = cursor_row_col(rows, self.buffer.row, self.buffer.col)
        self._top = scroll_top(self._top, cursor_row, self.geom.rows)
        visible = rows[self._top : self._top + self.geom.rows]
        lines = self.buffer.lines
        view = [
            (lines[r.line][r.start : r.end], self.mode.style_line(lines[r.line]).bold)
            for r in visible
        ]
        return ScreenState(
            self.path.name, self.mode.name, view,
            (cursor_row - self._top, cursor_col), None, words, self.status,
        )

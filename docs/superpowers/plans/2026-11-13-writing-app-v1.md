# Writing App v1 (notes and prose) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A notes and prose editor for the e-ink typewriter that works and is fully tested with no screen (v1a), then runs on the real panel (v1b).

**Architecture:** A pure-Python editor core (text buffer, wrapping, key decoding, safe file saving, autosave policy) sits behind a `Display` interface. An image-file backend lets everything run and be tested on the Mac or the Pi without the panel. An IT8951 backend is added in v1b. Modes (notes now, screenplay later) plug in through a small `Mode` interface.

**Tech Stack:** Python 3.11+, Pillow, pytest; `evdev` (Linux, Pi only) for the keyboard; the GregDMeyer `IT8951` library for the panel (v1b).

**Spec:** `docs/superpowers/specs/2026-11-13-writing-app-design.md`

## Global Constraints

- Runs on a Pi Zero 2 W: 512 MB RAM, Raspberry Pi OS Lite (64-bit), no desktop. No browser, Electron or large GUI toolkit.
- Screen is 1448 x 1072; fixed single font and size, fixed line height. Markdown headings show with their `#` marks (bold allowed).
- US keyboard layout. Non-ASCII typing is not required in v1.
- Shortcuts: Ctrl+S save, Ctrl+O open, Ctrl+N new, Ctrl+Q quit menu.
- Files live in `~/writing/`. New files are named `YYYY-MM-DD-HHMM.md` (e.g. `2026-11-13-1402.md`). No sub-folders. `.md`, `.txt` and any other extension open in notes mode.
- Autosave: 3 seconds after typing stops, at most every 15 seconds while typing. Writes are atomic (temp file, flush, rename). The version at the last open or explicit save is kept as `<name>.bak`.
- Buffer is a list of lines; documents up to about 50,000 words; the whole file is rewritten on save.
- Safe shutdown: flush saves, show "Safe to unplug", then `shutdown -h now` through a narrow sudo rule.
- All development and tests must work with no screen attached.
- Not in v1: Drive sync, WiFi menu, animation, screenplay mode, rename/delete.
- Commit messages end with the line `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

## Review Focus

- A file with Windows (`\r\n`) line endings or non-UTF-8 bytes opens, edits and saves without changing bytes the user did not touch. Tested in Task 4.
- A save that fails (disk full, permissions) shows an error, keeps the text marked unsaved, and never says "saved". Tested in Task 6.
- One word longer than a whole row (a long URL) wraps by hard breaking and never hangs. Tested in Task 2.
- Two new files in the same minute never overwrite each other. Tested in Task 4.
- First launch with a missing or empty writing folder, and Ctrl+O with no files, do not crash. Tested in Task 6. Text with characters outside ASCII (accents, emoji, undecodable bytes) renders without crashing. Tested in Task 5.

## File Structure

```
pyproject.toml                  package + dev/pi extras
.gitignore
typewriter/__init__.py
typewriter/config.py            constants
typewriter/buffer.py            TextBuffer
typewriter/layout.py            wrap, cursor mapping, scroll
typewriter/keys.py              KeyDecoder (US layout), Char/Command events
typewriter/input_terminal.py    terminal bytes -> events (SSH development)
typewriter/input_evdev.py       Linux keyboard -> events (Pi, manual test)
typewriter/files.py             load, atomic save, backup, listing, new file names
typewriter/autosave.py          AutosavePolicy
typewriter/modes.py             Mode, NotesMode, mode_for_path
typewriter/display.py           Display, RefreshMode, ImageFileDisplay
typewriter/display_it8951.py    IT8951Display (v1b)
typewriter/fonts.py             load_font
typewriter/render.py            ScreenState, Geometry, render_screen
typewriter/refresh.py           RefreshPlanner, changed_rect (v1b)
typewriter/power.py             safe_shutdown
typewriter/app.py               App state machine
typewriter/__main__.py          CLI runner
deploy/typewriter-shutdown.sudoers
tools/panel_spike.py            v1b timing script
docs/panel-measurements.md      v1b results
tests/                          one test file per module
```

---

### Task 1: Scaffold and TextBuffer

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `typewriter/__init__.py`, `typewriter/config.py`, `typewriter/buffer.py`
- Test: `tests/test_buffer.py`

**Interfaces:**
- Produces: `config.SCREEN_SIZE = (1448, 1072)`, `config.FONT_PX = 44`, `config.AUTOSAVE_IDLE_S = 3.0`, `config.AUTOSAVE_MAX_S = 15.0`, `config.WRITING_DIR = Path.home() / "writing"`.
- Produces: `class TextBuffer` with attributes `lines: list[str]`, `row: int`, `col: int`, `dirty: bool`, and
  `from_text(cls, text: str) -> TextBuffer` (splits on `"\n"`; starts clean),
  `text(self) -> str`, `insert(self, s: str) -> None` (no newline in `s`), `newline(self) -> None`, `backspace(self) -> None`, `delete(self) -> None`,
  `move(self, direction: str) -> None` (`left right up down home end`; up/down clamp the column), `word_count(self) -> int`, `mark_clean(self) -> None`. Any edit sets `dirty = True`.

- [ ] **Step 1: Scaffold.** `git init` in the project folder, create a venv, `pyproject.toml` (package `typewriter`, dependency `Pillow`, extras `dev = [pytest]`, `pi = [evdev, IT8951 @ git+https://github.com/GregDMeyer/IT8951]`), `.gitignore` (`.venv`, `__pycache__`, `out.png`). Run `pip install -e ".[dev]"` and `python -m pytest -q`; expected: "no tests ran", exit without import errors.
- [ ] **Step 2: Write the failing tests** in `tests/test_buffer.py`:
  - `test_insert_and_text`: from_text(""), insert("hi") gives `text() == "hi"`, `(row, col) == (0, 2)`, `dirty is True`.
  - `test_newline_splits_line`: "hello", col=2, newline gives `lines == ["he", "llo"]`, `(row, col) == (1, 0)`.
  - `test_backspace_joins_lines`: "ab\ncd" at (1, 0), backspace gives `lines == ["abcd"]`, `(row, col) == (0, 2)`. `test_delete_joins_next_line` likewise at end of line 0.
  - `test_move_up_clamps_column`: "ab\ncdefg" at (1, 5), move("up") gives `(0, 2)`.
  - `test_word_count`: `"one two\n\nthree"` is 3. `test_trailing_newline_roundtrip`: `from_text("a\n").text() == "a\n"`. `test_from_text_is_clean`, `test_mark_clean`.
- [ ] **Step 3: Run** `python -m pytest tests/test_buffer.py -v`; expected FAIL (`ImportError`).
- [ ] **Step 4: Implement** `config.py` and `buffer.py` per Interfaces.
- [ ] **Step 5: Run** the same command; expected all PASS. Commit: `feat: scaffold project and TextBuffer`.

### Task 2: Wrapping, cursor mapping and scrolling

**Files:**
- Create: `typewriter/layout.py`
- Test: `tests/test_layout.py`

**Interfaces:**
- Produces: `@dataclass(frozen=True) class Row: line: int; start: int; end: int` (a slice of `lines[line]`).
- Produces: `wrap(lines: list[str], width: int) -> list[Row]`. A row is the longest prefix of at most `width` characters that ends just after a space; if there is none, it hard-breaks at `width`. Rows of one line partition it exactly. An empty line gives one empty row.
- Produces: `cursor_row_col(rows: list[Row], line: int, col: int) -> tuple[int, int]` (row index, column inside that row). A cursor at a row boundary belongs to the next row, except at the end of the line, where it stays on the last row.
- Produces: `scroll_top(prev_top: int, cursor_row: int, rows_visible: int) -> int` (smallest scroll that keeps the cursor visible).

- [ ] **Step 1: Write the failing tests:**
  - `test_wrap_breaks_after_space`: `wrap(["hello world foo"], 11)` slices are `["hello ", "world foo"]`.
  - `test_wrap_hard_breaks_long_word` (Review Focus): `wrap(["x" * 25], 10)` row lengths are `[10, 10, 5]`; also a 5,000-character word returns promptly with all rows at most `width`.
  - `test_wrap_empty_line_gives_one_row`; `test_rows_partition_line`: joined slices equal the line for several sample lines.
  - `test_cursor_row_col`: for the "hello world foo" wrap, `(0, 6)` maps to `(1, 0)` and `(0, 15)` maps to `(1, 9)`.
  - `test_scroll_top`: `scroll_top(0, 12, 10) == 3`, `scroll_top(5, 3, 10) == 3`, `scroll_top(2, 5, 10) == 2`.
- [ ] **Step 2: Run** `python -m pytest tests/test_layout.py -v`; expected FAIL.
- [ ] **Step 3: Implement** per Interfaces.
- [ ] **Step 4: Run**; expected PASS.
- [ ] **Step 5: Commit** `feat: soft wrap, cursor mapping and scrolling`.

### Task 3: US keyboard decoding

**Files:**
- Create: `typewriter/keys.py`, `typewriter/input_terminal.py`
- Test: `tests/test_keys.py`

**Interfaces:**
- Produces in `keys.py`: `@dataclass(frozen=True) class Char: text: str`; `@dataclass(frozen=True) class Command: name: str` with names `save open new quit enter backspace delete left right up down home end pageup pagedown escape`; `Event = Char | Command`.
- Produces: `class KeyDecoder` with `feed(self, key_name: str, value: int) -> list[Event]`. `key_name` is a Linux key name such as `"KEY_A"`; `value` is 1 press, 0 release, 2 repeat. Tracks Shift, Ctrl and Caps Lock. Repeats produce events for characters, backspace, delete and navigation, never for Ctrl commands. Ctrl+S/O/N/Q give save/open/new/quit; other Ctrl combinations give nothing.
- Produces in `input_terminal.py`: `decode_terminal(data: bytes) -> list[Event]` (printable ASCII to `Char`, `\x7f` backspace, `\r` enter, `\x13 \x0f \x0e \x11` save/open/new/quit, `\x1b[A/B/C/D` up/down/right/left, lone `\x1b` escape) and `read_events() -> Iterator[Event]` (cbreak mode on stdin, flow control disabled so Ctrl+S and Ctrl+Q arrive).

- [ ] **Step 1: Write the failing tests:**
  - `test_letters_and_shift`: `feed("KEY_A", 1) == [Char("a")]`; after `feed("KEY_LEFTSHIFT", 1)`, `feed("KEY_A", 1) == [Char("A")]`; releasing a key gives `[]`.
  - `test_shift_symbols_us_layout`: Shift+`KEY_1` is `"!"`, Shift+`KEY_2` is `"@"`, `KEY_APOSTROPHE` is `"'"`, Shift+`KEY_APOSTROPHE` is `'"'`, Shift+`KEY_MINUS` is `"_"`.
  - `test_ctrl_commands`: Ctrl+`KEY_S` gives `[Command("save")]`, and likewise open/new/quit; Ctrl+`KEY_A` gives `[]`.
  - `test_repeat`: `feed("KEY_BACKSPACE", 2) == [Command("backspace")]`; Ctrl+S with value 2 gives `[]`.
  - `test_capslock_only_affects_letters`; `test_navigation_keys` (`KEY_LEFT`, `KEY_ENTER`, `KEY_ESC`, `KEY_PAGEUP`).
  - `test_decode_terminal`: `b"a\x7f\r"` gives `[Char("a"), Command("backspace"), Command("enter")]`; `b"\x13"` is save; `b"\x1b[D"` is left; `b"\x1b"` is escape.
- [ ] **Step 2: Run** `python -m pytest tests/test_keys.py -v`; expected FAIL.
- [ ] **Step 3: Implement** a key-name table for letters, digits and US punctuation with shifted variants. `read_events` is exercised manually in Task 6.
- [ ] **Step 4: Run**; expected PASS.
- [ ] **Step 5: Commit** `feat: US keyboard decoding and terminal input`.

### Task 4: Safe files and autosave policy

**Files:**
- Create: `typewriter/files.py`, `typewriter/autosave.py`
- Test: `tests/test_files.py`, `tests/test_autosave.py`

**Interfaces:**
- Produces in `files.py`: `@dataclass class LoadedFile: text: str; eol: str` (text uses `"\n"`; `eol` is `"\r\n"` if the file contained it, else `"\n"`);
  `load(path: Path) -> LoadedFile` (decodes UTF-8 with `errors="surrogateescape"`);
  `save_atomic(path: Path, text: str, eol: str = "\n") -> None` (temp file in the same folder, flush + fsync, `os.replace`; encodes UTF-8 with `surrogateescape`; removes the temp file if anything fails and leaves the original untouched);
  `snapshot_backup(path: Path) -> None` (copies `path` to `<name>.bak`; no-op if `path` is missing);
  `list_files(folder: Path) -> list[Path]` (regular files, not hidden, not ending `.bak` or `.tmp`, newest modified first);
  `new_file_path(folder: Path, now: datetime) -> Path` (`YYYY-MM-DD-HHMM.md`, or `...-2.md`, `...-3.md` if it exists).
- Produces in `autosave.py`: `class AutosavePolicy` with `__init__(self, idle_s: float = 3.0, max_s: float = 15.0)`, `note_edit(self, now: float) -> None`, `note_saved(self, now: float) -> None`, `should_save(self, now: float) -> bool`.

- [ ] **Step 1: Write the failing tests:**
  - `test_save_atomic_roundtrip_with_crlf`: `save_atomic(p, "a\nb", "\r\n")` writes bytes `b"a\r\nb"`, and `load(p) == LoadedFile("a\nb", "\r\n")`.
  - `test_non_utf8_bytes_preserved` (Review Focus): a file of `b"caf\xe9\n"` survives load then `save_atomic` byte for byte.
  - `test_atomic_failure_keeps_original`: patch `os.replace` to raise `OSError`; `save_atomic` raises, the original content is unchanged and the folder holds only the original file.
  - `test_snapshot_backup_copies_content`; `test_snapshot_backup_missing_file_is_noop`.
  - `test_list_files_newest_first_and_ignores_bak`.
  - `test_new_file_path_name_and_collision` (Review Focus): for `datetime(2026, 11, 13, 14, 2)` the name is `2026-11-13-1402.md`; after creating it, the next call returns `2026-11-13-1402-2.md`.
  - Autosave: after `note_edit(0)`, `should_save(2.9)` is False and `should_save(3.0)` is True; with edits at 0, 1, 2 … 15, `should_save(15.0)` is True (max interval); after `note_saved`, `should_save` is False until the next edit; with no edit it is always False.
- [ ] **Step 2: Run** `python -m pytest tests/test_files.py tests/test_autosave.py -v`; expected FAIL.
- [ ] **Step 3: Implement** per Interfaces.
- [ ] **Step 4: Run**; expected PASS.
- [ ] **Step 5: Commit** `feat: atomic saves, backups, file listing and autosave policy`.

### Task 5: Modes, display interface and rendering

**Files:**
- Create: `typewriter/modes.py`, `typewriter/display.py`, `typewriter/fonts.py`, `typewriter/render.py`
- Test: `tests/test_modes.py`, `tests/test_display.py`, `tests/test_render.py`

**Interfaces:**
- Produces in `modes.py`: `@dataclass(frozen=True) class LineStyle: bold: bool`; `class Mode(Protocol)` with `name: str` and `style_line(self, text: str) -> LineStyle`; `class NotesMode` (`name = "NOTES"`; bold when the line starts with `#`); `mode_for_path(path: Path) -> Mode` (returns `NotesMode()` for every path in v1).
- Produces in `display.py`: `Rect = tuple[int, int, int, int]` (left, top, right, bottom); `class RefreshMode(Enum)` with `FAST`, `FULL`; `class Display(Protocol)` with `size: tuple[int, int]`, `supports_regions: bool`, `show(self, image: Image.Image, dirty: Rect | None = None, mode: RefreshMode = RefreshMode.FULL) -> None`, `close(self) -> None`; `class ImageFileDisplay(path: Path, size: tuple[int, int] = config.SCREEN_SIZE)` that writes the image as a greyscale PNG to `path`, has `supports_regions = True`, and records every call in `calls: list[tuple[Rect | None, RefreshMode]]`.
- Produces in `fonts.py`: `load_font(px: int) -> ImageFont.FreeTypeFont` (a monospace TTF if one is found on the system, otherwise Pillow's default font at that size).
- Produces in `render.py`: `@dataclass class ScreenState: title: str; mode_name: str; rows: list[tuple[str, bool]]` (visible row text, bold flag)`; cursor: tuple[int, int] | None; highlight: int | None; words: int; status: str`; `@dataclass(frozen=True) class Geometry: cols: int; rows: int; cell_w: int; cell_h: int; text_top: int; text_left: int` with `row_rect(self, visible_row: int) -> Rect`; `text_geometry(size: tuple[int, int], font) -> Geometry`; `render_screen(state: ScreenState, size: tuple[int, int], font) -> Image.Image` (mode `"L"`, white background, black text, a top status line with title and mode name on the left and the literal placeholder text `wifi -  bat -` on the right (real values arrive in later phases), the text area, a bottom line with word count and status, an underline cursor, an inverted row for `highlight`). Surrogate characters are drawn as `?`.

- [ ] **Step 1: Write the failing tests:**
  - `test_notes_mode_bolds_headings`: `"# Title"` bold, `"plain"` not. `test_mode_for_path_defaults_to_notes`: `x.md`, `x.txt`, `x.fountain` and `x.xyz` all give `name == "NOTES"`.
  - `test_image_display_writes_png`: showing a white 1448 x 1072 image creates the PNG with that size and records `[(None, RefreshMode.FULL)]`.
  - `test_text_geometry`: `cols >= 40`, `rows >= 10`, `cols * cell_w <= 1448`, `rows * cell_h` fits below the top line and above the bottom line.
  - `test_render_size_and_ink`: output size is `(1448, 1072)`, mode `"L"`, and darker than white somewhere; two states with different row text render differently; a state with a cursor differs from one without; a `highlight` row renders differently.
  - `test_render_survives_odd_text` (Review Focus): rows containing `"é😀"` and `"\udce9"` render without raising.
- [ ] **Step 2: Run** `python -m pytest tests/test_modes.py tests/test_display.py tests/test_render.py -v`; expected FAIL.
- [ ] **Step 3: Implement** per Interfaces. Use `config.FONT_PX` for cell size; derive `cell_w` from the font's width for `"M"`.
- [ ] **Step 4: Run**; expected PASS.
- [ ] **Step 5: Commit** `feat: modes, display interface, image backend and renderer`.

### Task 6: The app (screens, saving, shutdown)

**Files:**
- Create: `typewriter/power.py`, `typewriter/app.py`
- Test: `tests/test_power.py`, `tests/test_app.py`

**Interfaces:**
- Consumes: `TextBuffer` (Task 1), `wrap`, `cursor_row_col`, `scroll_top` (Task 2), `Char`, `Command`, `Event` (Task 3), `files.*`, `AutosavePolicy` (Task 4), `NotesMode`, `mode_for_path`, `Display`, `render_screen`, `text_geometry`, `ScreenState`, `load_font` (Task 5).
- Produces: `power.safe_shutdown(run: Callable = subprocess.run) -> None` (calls `run(["sudo", "shutdown", "-h", "now"], check=True)`).
- Produces: `class App` with `__init__(self, folder: Path, display: Display, font, clock: Callable[[], float] = time.monotonic, now: Callable[[], datetime] = datetime.now, shutdown: Callable[[], None] = power.safe_shutdown)`; attributes `buffer: TextBuffer`, `path: Path`, `screen: str` (`"edit"`, `"open"`, `"quit"`, `"bye"`), `status: str`; methods `handle(self, event: Event) -> None`, `tick(self) -> None` (autosave if due; redraw), `save(self) -> bool` (explicit; on failure sets `status` to `"Save failed: <reason>"`, keeps `buffer.dirty` True, returns False), `open_file(self, path: Path) -> None`, `new_file(self) -> None`.
- Behaviour: starting creates the folder if missing, opens the most recently modified file or starts a new one. Before the first autosave write after an open or explicit save, `snapshot_backup` runs once; autosave never rewrites `.bak` again until the next open or explicit save. Ctrl+N saves the current file first. Ctrl+O shows the file list (newest first; Up/Down move; Enter opens; Escape returns; "No files" when empty). Ctrl+Q shows a menu with `Back` selected first and `Shut down` second; choosing Shut down saves, shows `Safe to unplug`, then calls `shutdown`. After every event the whole screen is rendered and passed to `display.show(image)`. Status after a successful save is `"saved HH:MM"`.

- [ ] **Step 1: Write the failing tests** (use `ImageFileDisplay` in `tmp_path`, a fake clock and a fake `shutdown`):
  - `test_typing_edits_buffer_and_redraws`: `Char("h")`, `Char("i")` gives `buffer.text() == "hi"` and `len(display.calls)` increased.
  - `test_ctrl_s_saves`: after `Command("save")` the file contains the text, `buffer.dirty` is False, `status` starts with `"saved"`.
  - `test_tick_autosaves_after_idle_and_keeps_bak`: pre-create a file `"old"`, open it, type, advance the clock 3 s, `tick()`; the file holds the new text and `<name>.bak == "old"`; type more and autosave again, `.bak` is still `"old"`.
  - `test_save_failure_keeps_dirty` (Review Focus): patch `files.save_atomic` to raise `OSError("disk full")`; `save()` is False, `buffer.dirty` True, `status` contains `"Save failed"` and does not contain `"saved"`.
  - `test_first_launch_missing_folder` (Review Focus): the folder is created, the buffer is empty, Ctrl+O shows `No files` or only the current file without raising, Escape returns to `"edit"`.
  - `test_new_file_saves_current_first`; `test_open_screen_opens_selected_file`.
  - `test_quit_menu_shutdown_flushes`: type, Ctrl+Q, Down, Enter; the file is saved, `screen == "bye"`, the fake `shutdown` was called once. `test_quit_menu_back_returns_to_edit`.
  - `test_safe_shutdown_command` in `test_power.py`: the injected `run` receives `["sudo", "shutdown", "-h", "now"]`.
- [ ] **Step 2: Run** `python -m pytest tests/test_app.py tests/test_power.py -v`; expected FAIL.
- [ ] **Step 3: Implement** `power.py` and `app.py` per Interfaces. Build `ScreenState` from `wrap` and `scroll_top` for the edit screen, and from plain rows with `highlight` for the open and quit screens.
- [ ] **Step 4: Run** the full suite `python -m pytest -q`; expected all PASS.
- [ ] **Step 5: Commit** `feat: app screens, autosave, backups and safe shutdown`.

### Task 7: Runner, keyboard input and running on the Pi (no screen)

**Files:**
- Create: `typewriter/__main__.py`, `typewriter/input_evdev.py`, `deploy/typewriter-shutdown.sudoers`
- Test: `tests/test_main.py`

**Interfaces:**
- Consumes: `App` (Task 6), `ImageFileDisplay`, `read_events` (Task 3), `KeyDecoder`.
- Produces: `parse_args(argv: list[str]) -> argparse.Namespace` with `--dir` (default `config.WRITING_DIR`), `--display {image,it8951}` (default `image`), `--image-path` (default `out.png`), `--input {terminal,evdev}` (default `terminal`); `main(argv: list[str] | None = None) -> int` (loop: read events, `app.handle`, call `app.tick()` at least every 0.5 s).
- Produces: `input_evdev.read_events() -> Iterator[Event]` (finds the keyboard device, feeds each key event through `KeyDecoder` using `evdev.ecodes.KEY` names).
- Produces: `deploy/typewriter-shutdown.sudoers` allowing the Pi user `kbondy` to run only `/usr/sbin/shutdown -h now` without a password.

- [ ] **Step 1: Write the failing test** `test_parse_args_defaults`: `parse_args([])` gives `display == "image"`, `input == "terminal"`, `image_path == "out.png"`.
- [ ] **Step 2: Run** `python -m pytest tests/test_main.py -v`; expected FAIL.
- [ ] **Step 3: Implement** the runner and evdev input. Keep `evdev` imported only inside `input_evdev.py` so the rest works on the Mac.
- [ ] **Step 4: Run** `python -m pytest -q`; expected all PASS.
- [ ] **Step 5: Verify on the Pi.** Copy the project to the Pi, `pip install -e ".[pi]"` inside a venv (install `python3-dev build-essential` first if `evdev` needs compiling). Check `visudo -cf deploy/typewriter-shutdown.sudoers`, install it to `/etc/sudoers.d/`. Run `python -m typewriter --display image --input terminal`, type, press Ctrl+S, confirm the file in `~/writing/`; then plug in the USB keyboard and run with `--input evdev`. Expected: text typed on the keyboard appears in `out.png`, Ctrl+Q then Shut down shuts the Pi down cleanly. Commit `feat: CLI runner, evdev input and deploy files`. **v1a is complete here.**

### Task 8: Panel spike and IT8951 backend (v1b, needs the working panel)

**Files:**
- Create: `typewriter/display_it8951.py`, `tools/panel_spike.py`, `docs/panel-measurements.md`

**Interfaces:**
- Consumes: `Display`, `RefreshMode`, `Rect` (Task 5).
- Produces: `class IT8951Display(vcom: float)` implementing `Display` for the panel (`size == (1448, 1072)`); `supports_regions` is set from the spike results; `show()` renders the image through the library's full-refresh call for `FULL` and its fastest working partial call for `FAST`.
- Produces: `docs/panel-measurements.md`: a table of refresh mode, region vs full screen, and seconds per update, plus which modes ghost.

- [ ] **Step 1: Install and smoke-test** the `IT8951` Python library on the Pi (`pip install ".[pi]"`), pass `vcom=-2.81`, and draw a white screen then a text image. Expected: the panel shows it. If the library cannot be installed or driven on this Pi's OS, wrap Waveshare's C demo library from Python (subprocess or ctypes) instead and record that decision in the measurements file.
- [ ] **Step 2: Write `tools/panel_spike.py`**, which times 10 updates for each available mode (at least `GC16` and one fast mode) for a full screen and for a one-row region, printing a table. Run it. Expected: a table for at least 3 mode and region combinations.
- [ ] **Step 3: Write results and conclusions** into `docs/panel-measurements.md`, including whether region updates work and how many fast updates before ghosting becomes visible (photo or note).
- [ ] **Step 4: Implement `IT8951Display`** and run `python -m typewriter --display it8951 --input evdev` on the Pi. Expected: typing appears on the panel, Ctrl+S saves, nothing crashes for 10 minutes of typing. Note the observed delay between a keypress and the character appearing.
- [ ] **Step 5: Commit** `feat: IT8951 backend and panel measurements`.

### Task 9: Region updates and refresh planning (v1b, after Task 8 measurements)

**Files:**
- Create: `typewriter/refresh.py`
- Modify: `typewriter/app.py` (use the planner when `display.supports_regions`)
- Test: `tests/test_refresh.py`

**Interfaces:**
- Consumes: `Rect`, `RefreshMode`, `ScreenState`, `Geometry` (Task 5); `App` (Task 6).
- Produces: `changed_rect(prev: ScreenState | None, new: ScreenState, geom: Geometry) -> Rect | None` (bounding rectangle of the rows whose text, bold flag or cursor differ, plus the bottom line if its text changed; `None` means nothing changed).
- Produces: `class RefreshPlanner` with `__init__(self, full_every_s: float, full_every_n: int)` and `plan(self, now: float, dirty: Rect | None, scrolled: bool, screen_changed: bool) -> tuple[Rect | None, RefreshMode]`. Returns `(None, FULL)` when the screen changed (different file or screen), the text scrolled, `full_every_s` seconds have passed since the last full refresh, or `full_every_n` fast updates have happened; otherwise `(dirty, FAST)`. Defaults come from Task 8's measurements; start with 60 s and 40 updates.

- [ ] **Step 1: Write the failing tests:**
  - `test_typed_character_is_one_row_fast`: typing one character on one row gives a `changed_rect` covering only that row's rectangle and `plan(...)` returns that rect with `FAST`.
  - `test_scroll_forces_full`; `test_screen_change_forces_full`; `test_full_every_n_fast_updates`; `test_full_after_interval`.
  - `test_enter_key_changes_rows_below`: after a newline the rect spans from the cursor row to the last changed row, not the whole screen.
- [ ] **Step 2: Run** `python -m pytest tests/test_refresh.py -v`; expected FAIL.
- [ ] **Step 3: Implement** `refresh.py`, and have `App` pass `dirty` and `mode` to `display.show(...)` when `display.supports_regions`, otherwise keep full-screen shows.
- [ ] **Step 4: Run** `python -m pytest -q`; expected all PASS. Then run on the panel and confirm typing no longer flashes the whole screen on every character.
- [ ] **Step 5: Commit** `feat: partial screen updates with periodic full refresh`.

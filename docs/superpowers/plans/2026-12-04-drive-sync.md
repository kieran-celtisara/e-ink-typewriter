# Google Drive Sync Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two-way sync of `~/writing` with Google Drive (`typewriter` folder in My Drive) through rclone bisync, with status in the top bar and safe handling of the open file.

**Architecture:** A thin rclone wrapper (`typewriter/sync.py`) and a background runner with a trigger policy; the app only reads the runner's label and finished results from `tick()`, so sync never touches the typing path. Mac tests use a fake `run`; real rclone behaviour is checked on the Pi.

**Tech Stack:** Python 3.13, rclone 1.66+ (`bisync`), Pillow, pytest.

**Spec:** `docs/superpowers/specs/2026-12-04-drive-sync-design.md` (Kieran's decisions and the designer's calls). Builds on `docs/superpowers/plans/2026-12-04-device-polish.md` (merged).

## Global Constraints

- Run tests with `.venv/bin/python -m pytest -q`; all 210 existing tests keep passing.
- Remote `gdrive:typewriter`; rclone flags exactly: `--drive-skip-gdocs --max-delete 25 --conflict-suffix conflict --resilient --recover --filter-from deploy/rclone-filter.txt`.
- First run is explicit (`python -m typewriter.sync --init` runs `--resync`); the app never runs `--resync` by itself.
- Sync runs only while WiFi is connected and the clock is network-synchronised; it never runs on the typing thread and never blocks a save or the shutdown.
- Triggers: 120 s minimum gap after a save, when WiFi becomes connected, every 600 s while connected, and Ctrl+Y.
- Top bar right side: `wifi <name>  sync <state>`; states exactly `sync 14:02`, `sync ...`, `sync off`, `sync !`, `sync setup`; the `bat -` placeholder is removed and the mode name moves to the middle of the bottom bar.
- Delete: Ctrl+D on the Open screen, confirm with Enter, file moves to `~/writing/.trash/` (excluded from sync).
- Commit messages end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

## Review Focus

- Before `--init` has been run: nothing syncs and the label is `sync setup` (Task 1, 2 tests).
- Drive changes the open file while there are unsaved edits: the buffer is not overwritten or reloaded (Task 4 test).
- Sync while offline, clock not set, or rclone missing: never starts or shows `sync off` / `sync !`, never crashes (Task 1, 2 tests).
- Deleting the open file or the only file leaves a valid editor and a `.trash` copy (Task 5 tests).
- Long titles and network names never overlap the top-right text (Task 3 test).
- A sync still running at shutdown does not delay or block the halt (Task 4 test).

---

### Task 1: rclone wrapper

**Files:**
- Create: `typewriter/sync.py`, `deploy/rclone-filter.txt`, `tests/test_sync.py`
- Modify: `typewriter/config.py`

**Interfaces:**
- Produces: `config.SYNC_REMOTE = "gdrive:typewriter"`; `@dataclass(frozen=True) class SyncResult: state: str; detail: str` with `state` one of `"ok"`, `"conflict"`, `"offline"`, `"setup"`, `"error"`, `"n/a"`; `class Syncer` with `__init__(self, local: Path, remote: str = config.SYNC_REMOTE, filter_file: Path = <repo>/deploy/rclone-filter.txt, run=subprocess.run, clock_ok: Callable[[], bool] = ntp_synchronised)`, `sync() -> SyncResult`, `init() -> SyncResult` (adds `--resync`); `ntp_synchronised(run=subprocess.run) -> bool` (`timedatectl show -p NTPSynchronized --value` prints `yes`); `main(argv=None) -> int` for `python -m typewriter.sync --init`.

- [ ] **Step 1: Write failing tests** (fake `run` returning canned `CompletedProcess`): `test_sync_runs_bisync_with_the_agreed_flags_and_paths` (argv starts `rclone bisync <local> gdrive:typewriter`, contains every flag in Global Constraints, no `--resync`); `test_init_adds_resync`; `test_clean_run_is_ok`; `test_output_mentioning_conflicts_is_a_conflict_result` (exit 0, stderr has `conflict`); `test_resync_required_means_setup` (non-zero exit, output has `Must run --resync`); `test_network_failures_mean_offline` (non-zero, output has `no such host`, then `dial tcp`, then `network is unreachable`); `test_other_failures_are_errors_with_the_first_line_as_detail`; `test_missing_rclone_is_n_a` (`FileNotFoundError`); `test_clock_not_synchronised_means_offline_without_running_rclone` (`clock_ok=lambda: False`, `run` never called); `test_ntp_synchronised_reads_timedatectl` (`yes` true, `no` false, missing command false); `test_filter_file_excludes_backups_hidden_files_and_trash` (file text contains `- *.bak`, `- .*`, `- .trash/**`).
- [ ] **Step 2: Run; expect FAIL.** `.venv/bin/python -m pytest tests/test_sync.py -q`
- [ ] **Step 3: Implement** the above. Classify by lower-cased combined stdout and stderr substrings; use a 600 s subprocess timeout (timeout means `offline`). `main` supports only `--init`, prints the result detail and returns 0 on `ok` or `conflict`, 1 otherwise. Create `deploy/rclone-filter.txt` with the three exclude lines plus a comment. Add a note in the code and in the ledger that the exact rclone message strings must be confirmed on the Pi (Task 6 checklist).
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: rclone bisync wrapper`

### Task 2: Sync policy and background runner

**Files:**
- Modify: `typewriter/sync.py`, `typewriter/config.py`
- Test: `tests/test_sync.py`

**Interfaces:**
- Consumes: `Syncer`, `SyncResult` (Task 1).
- Produces: `config.SYNC_MIN_GAP_S = 120.0`, `config.SYNC_POLL_S = 600.0`; `class SyncRunner` with `__init__(self, syncer, min_gap_s: float = config.SYNC_MIN_GAP_S, poll_s: float = config.SYNC_POLL_S)`; `note_saved() -> None`; `request_now() -> None`; `tick(now: float, wifi_connected: bool) -> SyncResult | None` (starts a background run when one is due; returns a finished result exactly once, from the main thread); `label: str` (`"sync ..."` while running, `"sync 14:02"` style via a `now_hhmm` callable defaulting to `datetime.now`, `"sync off"`, `"sync !"`, `"sync setup"`; initial `"sync off"`).

- [ ] **Step 1: Write failing tests** with a fake syncer and manual times: `test_no_run_without_wifi`; `test_save_triggers_a_run_only_after_the_min_gap` (save at t=0 with last start at t=0: nothing at 100, run at 121); `test_first_save_runs_immediately_when_connected`; `test_wifi_becoming_connected_triggers_a_run` (transition False to True); `test_runs_every_poll_interval_while_connected_even_without_saves`; `test_request_now_ignores_the_gap_but_not_the_wifi_rule`; `test_a_result_is_returned_once_and_sets_the_label` (ok gives `sync 14:02`, conflict and error give `sync !`, setup gives `sync setup`, offline gives `sync off`); `test_only_one_run_at_a_time`; `test_tick_never_blocks_while_the_syncer_is_slow` (syncer sleeps 0.5 s; `tick` returns within 0.1 s).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement** `SyncRunner`: a daemon thread per run, result passed through a `queue.Queue`; "due" = connected and not running and (wifi just connected, or a request, or saved-since-last-start and `now - last_start >= min_gap_s`, or `now - last_start >= poll_s`).
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: background sync runner with trigger policy`

### Task 3: Top and bottom bar layout

**Files:**
- Modify: `typewriter/render.py`, `typewriter/refresh.py`
- Test: `tests/test_render.py`, `tests/test_refresh.py`

**Interfaces:**
- Produces: `ScreenState.sync: str = ""` (appended after `wifi`); the top-right text is `wifi` fitted to 12 characters, then two spaces and `sync` text when non-empty, inside `Geometry.top_rect` of 26 characters; the title is fitted to `cols - 28` characters; the mode name is drawn centred in the bottom bar row; no `bat -` anywhere; `changed_rects` also appends `geom.top_rect` when `prev.sync != new.sync` (once, not twice, if both wifi and sync changed).

- [ ] **Step 1: Write failing tests:** `test_the_top_bar_shows_the_sync_text` (differs from render with other sync text, difference box inside `top_rect`); `test_there_is_no_battery_placeholder` (render with `wifi="wifi -"`, `sync=""`: no black pixels in `top_rect` apart from the wifi text, checked by comparing against a render where `wifi=""` and asserting the difference box width is at most 6 characters); `test_the_mode_name_is_in_the_bottom_bar_middle` (black pixels for `mode_name="NOTES"` appear inside `bottom_rect` near the horizontal centre, none at the top-centre); `test_a_long_title_and_network_name_do_not_overlap_the_top_right_area` (long title render vs short title render differ only left of `top_rect`); `test_a_sync_change_redraws_only_the_top_right_rect` (refresh test); `test_wifi_and_sync_changing_together_give_one_top_rect`.
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement** in `render_screen` and `changed_rects`; update `_RIGHT_CHARS` to 26 and remove `_BATTERY`.
- [ ] **Step 4: Run the full suite; expect all pass** (fix any existing render tests that assumed the old layout).
- [ ] **Step 5: Commit** `feat: sync status in the top bar, mode name moves to the bottom`

### Task 4: App integration

**Files:**
- Modify: `typewriter/app.py`, `typewriter/keys.py`, `typewriter/input_terminal.py`, `typewriter/__main__.py`
- Test: `tests/test_app.py`, `tests/test_keys.py`, `tests/test_main.py`

**Interfaces:**
- Consumes: `SyncRunner` (Task 2), `ScreenState.sync` (Task 3).
- Produces: `App.__init__(..., sync: SyncRunner | None = None)`; command `"sync"` (Ctrl+Y, terminal byte `0x19`) calls `sync.request_now()` and shows status `syncing...`, or `Sync not available` when `sync is None`; every successful `_write()` calls `sync.note_saved()`; `tick()` calls `sync.tick(self.clock(), self._wifi_connected())` where `_wifi_connected()` is true when the WiFi label starts with `wifi ` and is not one of `wifi off`, `wifi n/a`, `wifi ...`, `wifi -`; the top-bar `sync` text is `sync.label`; after a finished result, if the open file's modification time on disk differs from the one recorded at its last load or save: with no unsaved edits reload it (`open_file`) and set status `updated from Drive`, with unsaved edits leave the buffer alone and set status `changed on Drive`.

- [ ] **Step 1: Write failing tests** (fake runner object with `note_saved`, `request_now`, `tick`, `label`): `test_ctrl_y_is_the_sync_command` (keys and terminal byte); `test_ctrl_y_requests_a_sync_and_shows_status`; `test_ctrl_y_without_sync_says_not_available`; `test_saving_tells_the_runner`; `test_tick_passes_the_wifi_state_to_the_runner` (labels `wifi Home` true; `wifi off`, `wifi n/a`, `wifi ...`, `wifi -` false); `test_sync_label_appears_in_the_top_bar_state`; `test_a_clean_open_file_reloads_when_drive_changed_it` (write new content to the file on disk, runner returns a result; buffer text matches, status `updated from Drive`); `test_a_dirty_buffer_is_left_alone_when_drive_changed_the_file` (buffer text unchanged, status `changed on Drive`); `test_a_running_sync_does_not_delay_shutdown` (a runner whose `tick` would block is not called after the screen is `bye`; shutdown path completes).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement.** Record `self._disk_mtime` (use `st_mtime_ns`) in `open_file` and after each successful `_write()`. In `main()`, for `--display it8951` only, build `Syncer(args.dir)` and `SyncRunner(...)` and pass it; plain runs pass `None`.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: wire Drive sync into the editor`

### Task 5: Delete a file from the Open screen

**Files:**
- Modify: `typewriter/files.py`, `typewriter/app.py`, `typewriter/keys.py`, `typewriter/input_terminal.py`
- Test: `tests/test_files.py`, `tests/test_app.py`, `tests/test_keys.py`

**Interfaces:**
- Produces: `files.move_to_trash(path: Path) -> Path` (creates `<folder>/.trash/`, moves the file there, adds a timestamp suffix if the name exists, returns the new path); command `"trash"` (Ctrl+D, terminal byte `0x04`); screen `"confirm_delete"` (title `Delete`, row `<name>`, hint row `Enter = delete, Esc = cancel`).

- [ ] **Step 1: Write failing tests:** `test_move_to_trash_moves_the_file_into_a_hidden_folder_that_list_files_ignores`; `test_move_to_trash_does_not_overwrite_an_existing_trash_file`; `test_ctrl_d_is_the_trash_command`; `test_ctrl_d_on_the_open_screen_asks_before_deleting` (file still there until Enter); `test_escape_cancels_the_delete`; `test_enter_deletes_and_returns_to_the_open_list`; `test_deleting_the_open_file_opens_the_next_one` ; `test_deleting_the_only_file_leaves_a_new_empty_file_ready_to_write` (the editor stays usable, a new date-named file path is set, and the trashed copy exists in `.trash`); `test_unsaved_edits_are_saved_before_the_open_file_is_deleted`.
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement** `move_to_trash` and the screen. Deleting the file that is open: flush the buffer first (so it lands in `.trash` with its latest text), then `open_file` the next most recent, or `new_file()` if none.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: delete files from the Open screen into a local trash`

### Task 6: Setup guide, wiring checks and Pi checklist

**Files:**
- Create: `deploy/setup-drive.md`
- Modify: `docs/pi-acceptance-checklist.md`, `tests/test_deploy.py`

**Interfaces:**
- Produces: `deploy/setup-drive.md`, the one-time steps for Kieran.

- [ ] **Step 1: Write failing tests:** `test_setup_guide_covers_every_step` (the guide text mentions `brew install rclone`, `rclone authorize "drive"`, `rclone config`, the remote name `gdrive`, the `drive` scope, `python -m typewriter.sync --init`, and `apt install rclone` or the install script); `test_checklist_covers_drive` (checklist mentions `sync setup`, a conflict test and a delete test).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Write the guide:** install rclone on the Mac and the Pi (check `rclone version` is 1.66 or newer); on the Mac run `rclone authorize "drive"`; on the Pi run `rclone config` and create remote `gdrive` of type `drive` with scope `drive` and paste the token; create the folder with `rclone mkdir gdrive:typewriter`; run `cd ~/e-ink-typewriter && .venv/bin/python -m typewriter.sync --init`; then restart the service. Add Pi checklist steps: top bar shows `sync setup` before init and `sync HH:MM` after; edit a file on Drive in the browser and watch it arrive (and reload when clean); edit both sides to make a conflict copy and see it in the Open list; delete a file on the Pi and see it vanish from Drive; unplug WiFi and see `sync off`; confirm the exact rclone messages for conflicts, offline and setup match the strings in `typewriter/sync.py` and fix the parser if not.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `docs: Drive setup guide and Pi checklist for sync`

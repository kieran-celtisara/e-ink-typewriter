# Device Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Pi behave like a typewriter: starts by itself, splash on boot, blank screen on shutdown, idle screen cleanup, and a WiFi menu with real WiFi state in the top bar.

**Architecture:** All changes extend the existing single-loop `App` (`typewriter/app.py`) and the `Display` protocol. New screens (`splash`, `wifi`, `wifi_password`) are `App.screen` states. Slow or blocking work (nmcli) runs on background threads and hands results to `App.tick()` through a queue. Everything is testable on the Mac with `ImageFileDisplay` and fakes; hardware-only items are a manual checklist (Task 9).

**Tech Stack:** Python 3.13, Pillow, pytest, evdev, IT8951, NetworkManager (`nmcli`), systemd.

**Spec:** `docs/superpowers/specs/2026-12-04-device-polish-design.md` (read its "Calls made after the builder check" section too). Drive sync is a separate plan: `docs/superpowers/plans/2026-12-04-drive-sync-and-navigation-plan.md` (not built here).

## Global Constraints

- Pi Zero 2 W, 512 MB RAM, Raspberry Pi OS Lite (Debian 13), Python 3.13 (project says `>=3.11`), panel 1448x1072.
- Run tests with `.venv/bin/python -m pytest -q`; all 146 existing tests must keep passing.
- The app must never lose unsaved text: shutdown, WiFi and the splash may not block or discard saves. Autosave (`tick`) keeps running in every state.
- Sudo on the Pi needs a password, so only `deploy/typewriter-shutdown.sudoers` may be relied on; installing anything is a manual `ssh -t` step for Kieran.
- The app grabs the keyboard exclusively (evdev); the splash plays after the main loop starts, so the grab already holds.
- Splash: cat about 50% of screen height, centred; the first key during it only skips it and is not typed; missing or unreadable asset files mean no splash, not a crash.
- Shutdown order: save, white full refresh (time limit about 10 s), panel sleep, halt; halt even if the clear fails or times out; if the halt command fails, return to the editor and show the error.
- WiFi state polled every 30 s on a background thread; the password is never logged or shown (masked `*`), and is passed to `nmcli` as one argument, never through a shell.
- Commit messages end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

## Review Focus

- A key typed while the splash plays is swallowed once and nothing else is lost (Task 5 test).
- Asset files missing or corrupt: editor starts normally (Task 4 and 5 tests).
- The white clear raises or hangs: the Pi still halts, and unsaved text was saved first (Task 2 tests).
- WiFi names or passwords with spaces, colons, quotes or non-ASCII, hidden networks with empty names, and duplicate SSIDs from several access points (Task 6 tests).
- `nmcli` missing (the Mac) or failing: label `wifi n/a`, no crash (Task 6 and 7 tests).
- Idle cleanup never fires on the open, quit or WiFi screens, and never while a fast update is the latest and the planner has nothing fast pending (Task 1 tests).
- A WiFi connect in progress when a key is pressed or Esc leaves the screen: no crash, result is shown or dropped (Task 8 test).

---

### Task 1: Idle cleanup refresh

**Files:**
- Modify: `typewriter/refresh.py`, `typewriter/app.py` (`tick`), `typewriter/config.py`
- Test: `tests/test_refresh.py`, `tests/test_app.py`

**Interfaces:**
- Produces: `config.REFRESH_IDLE_CLEAN_S = 4.0`; `RefreshPlanner.idle_clean_due(now: float, idle_s: float) -> bool` (True when at least one fast update has happened since the last full refresh and `now - last_update >= idle_s`); `RefreshPlanner.plan` records the time of every update it plans.

- [ ] **Step 1: Write failing tests.** In `tests/test_refresh.py`: `test_idle_clean_is_due_after_fast_updates_and_a_quiet_spell` (plan a first FULL at t=0, a FAST at t=1; `idle_clean_due(3, 4)` is False, `idle_clean_due(5.1, 4)` is True); `test_idle_clean_not_due_with_nothing_fast_since_the_last_full` (after only a FULL, False at any time); `test_a_full_refresh_clears_the_idle_clean_need`. In `tests/test_app.py`: `test_the_screen_is_cleaned_after_typing_stops` (type "hi" with the test clock, advance the clock 5 s, call `app.tick()`, last display call is `(None, RefreshMode.FULL)`; a second `tick()` adds no call); `test_no_idle_clean_on_the_quit_screen` (open quit with Command("quit"), advance clock, `tick()` adds no display call).
- [ ] **Step 2: Run them; expect FAIL** (`idle_clean_due` missing). `.venv/bin/python -m pytest tests/test_refresh.py tests/test_app.py -q`
- [ ] **Step 3: Implement** `idle_clean_due` in `RefreshPlanner` (track `_last_update`), then in `App.tick()` after the autosave logic: if `self.screen == "edit"` and `self._planner.idle_clean_due(self.clock(), config.REFRESH_IDLE_CLEAN_S)`, call `self._planner.plan(now, None, False, True)` and `self.display.show(image, None, RefreshMode.FULL)` using a fresh render of the current state. Note `tick()` currently returns early when the buffer is not dirty; the idle check must run before that return.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: clean the screen a few seconds after typing stops`

### Task 2: Blank screen on shutdown

**Files:**
- Modify: `typewriter/app.py` (`_handle_quit`, `_render` bye handling), `typewriter/render.py` (remove the "Safe to unplug" state), `typewriter/display.py` and `typewriter/display_it8951.py` (add `blank()`)
- Test: `tests/test_app.py`, `tests/test_display.py`, `tests/test_display_it8951.py`

**Interfaces:**
- Produces: `Display.blank() -> None` (white full refresh, then the controller is put to sleep); implemented in `ImageFileDisplay` (saves an all-white image, records `(None, RefreshMode.FULL)` in `calls`) and `IT8951Display` (white GC16 whole screen, then `close()`); `typewriter.power.run_with_timeout(fn: Callable[[], None], seconds: float) -> bool` (True if it finished in time; exceptions inside `fn` are swallowed and return False).

- [ ] **Step 1: Write failing tests.** `test_display.py`: `test_image_display_blank_writes_a_white_image` (all pixels 255). `test_display_it8951.py`: `test_blank_clears_to_white_then_sleeps` (FakeEPD sees one full-screen GC16 of white bytes then `sleep()`). `tests/test_power.py`: `test_run_with_timeout_returns_false_when_the_function_hangs` (function sleeps 1 s, timeout 0.05), `..._when_it_raises`, `..._true_when_done`. `test_app.py`: `test_shutdown_saves_blanks_then_halts_in_that_order` (type text, quit via Command("quit") then Command("enter") on "Shut down"; a recording display and shutdown fake log `["save", "blank", "halt"]`; file on disk has the text); `test_shutdown_still_halts_when_blank_raises`; `test_shutdown_still_halts_when_blank_hangs` (blank sleeps longer than the timeout, patched to 0.05 s via a `config.BLANK_TIMEOUT_S`); `test_failed_halt_returns_to_the_editor_with_an_error` (existing behaviour kept).
- [ ] **Step 2: Run them; expect FAIL.**
- [ ] **Step 3: Implement.** Add `config.BLANK_TIMEOUT_S = 10.0`. In `_handle_quit` "Shut down" branch: after `_flush_before_switch()` succeeds, call `power.run_with_timeout(self.display.blank, config.BLANK_TIMEOUT_S)`, set `self.screen = "bye"` without rendering a message, then `self._shutdown()`; keep the existing except that restores `screen = "edit"` and sets the status. `_render()` returns immediately when `screen == "bye"`. Remove the "Shut down" `ScreenState` branch. `run_with_timeout` uses a daemon thread and `join(seconds)`.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: clear the panel to white before the Pi halts`

### Task 3: Boot service and install script

**Files:**
- Create: `deploy/typewriter.service`, `deploy/install.sh`, `tests/test_deploy.py`
- Modify: `deploy/typewriter-shutdown.sudoers` (comment only, if needed)

**Interfaces:**
- Produces: a systemd unit and `deploy/install.sh` that Kieran runs once on the Pi with `ssh -t` (`bash ~/e-ink-typewriter/deploy/install.sh`).

- [ ] **Step 1: Write failing tests** in `tests/test_deploy.py`: `test_service_runs_the_editor_on_the_panel_as_kbondy` (the unit text contains `User=kbondy`, `Restart=on-failure`, `WorkingDirectory=/home/kbondy/e-ink-typewriter`, and an `ExecStart=` line with `.venv/bin/python -m typewriter --display it8951 --input evdev --dir /home/kbondy/writing`, and `WantedBy=multi-user.target`; it must NOT contain `network-online`); `test_install_script_installs_service_and_sudo_rule` (script text mentions copying both files to `/etc/systemd/system/` and `/etc/sudoers.d/`, runs `visudo -cf` on the sudoers file before installing it, uses `chmod 440`, and `systemctl enable --now typewriter`); `test_install_script_is_valid_bash` (`bash -n deploy/install.sh` exits 0).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Create the files.** `install.sh` uses `set -euo pipefail`, must be run as a normal user (it calls `sudo` itself), validates the sudoers file with `visudo -cf` before copying, and prints what it did. Keep `StandardOutput=journal`.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: systemd service and install script for boot start and password-free shutdown`

### Task 4: Splash frames (pure)

**Files:**
- Create: `typewriter/splash.py`
- Test: `tests/test_splash.py`

**Interfaces:**
- Produces: `load_splash(size: tuple[int, int], cat_path: Path, title_path: Path) -> list[Image.Image] | None` (panel-sized `"L"` images, one per GIF frame, black on white; None if either file is missing or unreadable); `config.SPLASH_CAT = Path(__file__).parent.parent / "assets" / "splash-cat.gif"`, `config.SPLASH_TITLE = ... "splash-title.png"`, `config.SPLASH_FRAME_S = 0.8`, `config.SPLASH_HOLD_S = 1.5`.

- [ ] **Step 1: Write failing tests** (use the real files in `assets/`): `test_load_splash_returns_one_panel_sized_frame_per_gif_frame` (5 frames, each `size == (1448, 1072)`, mode `"L"`); `test_frames_are_pure_black_and_white` (`set(frame.getdata()) <= {0, 255}`); `test_cat_is_about_half_the_screen_tall_and_centred` (bounding box of black pixels in the cat region: height between 45% and 55% of 1072 excluding the title, horizontal centre within 10 px of 724); `test_title_sits_below_the_cat_and_is_visible` (black pixels exist below the cat bounding box); `test_missing_assets_give_none` (nonexistent paths); `test_corrupt_asset_gives_none` (write garbage bytes to a tmp file).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement** `load_splash`. Approach: each GIF frame to `"L"`, threshold at 128 (so the grey background becomes white), scale 0.5 with nearest-neighbour (the art's pixel blocks are 24 px, so they become 12 px), title flattened onto white, scaled 2x nearest, then paste cat then title centred horizontally with a 40 px gap, the group centred vertically. Catch `OSError`, `ValueError` and `Image.UnidentifiedImageError` and return None.
- [ ] **Step 4: Run; expect PASS.**
- [ ] **Step 5: Commit** `feat: build splash frames from the cat gif and title image`

### Task 5: Splash screen in the app and main loop

**Files:**
- Modify: `typewriter/app.py` (`App.start_splash`, `handle`, `tick`, `_render`), `typewriter/__main__.py`
- Test: `tests/test_app.py`, `tests/test_main.py`

**Interfaces:**
- Consumes: `load_splash` and the `config.SPLASH_*` values from Task 4.
- Produces: `App.start_splash(frames: list[Image.Image]) -> None` sets `screen = "splash"` and shows frame 0 as a FULL refresh; `tick()` advances to the next frame after `SPLASH_FRAME_S`, and after the last frame plus `SPLASH_HOLD_S` switches to `"edit"` with a FULL render; `handle()` while `screen == "splash"` ends the splash (editor drawn FULL) and swallows that event.

- [ ] **Step 1: Write failing tests** with the test `Clock`: `test_splash_shows_frames_in_order_then_the_editor` (advance the clock and `tick()`; display calls show each frame then the editor); `test_a_key_during_the_splash_skips_it_and_is_not_typed` (after `handle(Char("x"))` the buffer text is `""` and `screen == "edit"`); `test_the_second_key_is_typed` ; `test_autosave_keeps_running_during_the_splash` (a dirty buffer is saved by `tick()` while splashing); `test_main_starts_with_the_splash_when_the_assets_exist_and_without_when_missing` (monkeypatch `config.SPLASH_CAT` to a missing path: first display call is the editor).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement.** `splash_frames` shown through `display.show(frame, None, RefreshMode.FULL)`; in `main()` call `frames = load_splash(display.size, config.SPLASH_CAT, config.SPLASH_TITLE)` and `app.start_splash(frames)` if not None, before the event loop. The splash must not call `_render()` for the editor until it ends.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: boot splash that any key skips`

### Task 6: WiFi backend (nmcli wrapper)

**Files:**
- Create: `typewriter/wifi.py`, `tests/test_wifi.py`

**Interfaces:**
- Produces: `@dataclass(frozen=True) class Network: ssid: str; signal: int; secured: bool`; `class Wifi` with `__init__(self, run=subprocess.run)`; `Wifi.scan() -> list[Network]` (strongest first, duplicates by SSID collapsed to the strongest, empty SSIDs dropped); `Wifi.connect(ssid: str, password: str | None) -> tuple[bool, str]` (ok, message; message never contains the password); `Wifi.state() -> str` returning one of `"wifi off"`, `"wifi <ssid>"`, `"wifi n/a"` (nmcli missing or failing). `class WifiMonitor` with `__init__(self, wifi: Wifi, every_s: float = 30.0)`, `start() -> None`, `stop() -> None`, `label: str` (latest state string, initially `"wifi ..."`).

- [ ] **Step 1: Write failing tests** (a fake `run` returning canned `CompletedProcess`): `test_scan_parses_terse_output_with_escaped_colons` (`'Home\\:2G:78:WPA2'` gives ssid `Home:2G`); `test_scan_collapses_duplicate_ssids_to_the_strongest`; `test_scan_drops_empty_ssids_and_sorts_strongest_first`; `test_scan_marks_open_networks_unsecured` (empty security field); `test_connect_passes_ssid_and_password_as_separate_arguments` (password `my pass:"word"` appears as one argv element, `shell` is not used); `test_connect_failure_message_does_not_contain_the_password`; `test_connect_open_network_omits_the_password_argument`; `test_state_is_wifi_n_a_when_nmcli_is_missing` (`FileNotFoundError`); `test_state_reports_the_active_ssid` and `test_state_is_wifi_off_when_none_active`; `test_monitor_updates_its_label_and_stops` (fake wifi, every_s tiny, label changes, `stop()` joins).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement** with `nmcli -t -f SSID,SIGNAL,SECURITY dev wifi list --rescan auto`, `nmcli -t -f ACTIVE,SSID dev wifi`, and `nmcli dev wifi connect <ssid> password <pw>` (argv list, `capture_output=True, text=True, timeout=30`); unescape `\:` and `\\` in terse fields by splitting on unescaped colons. The monitor thread is a daemon.
- [ ] **Step 4: Run; expect PASS.**
- [ ] **Step 5: Commit** `feat: nmcli wrapper for scanning, connecting and WiFi state`

### Task 7: Real WiFi state in the top bar

**Files:**
- Modify: `typewriter/render.py` (`ScreenState.wifi`, `Geometry.top_rect`, drawing), `typewriter/refresh.py` (`changed_rects`), `typewriter/app.py` (take a `WifiMonitor`), `typewriter/__main__.py`
- Test: `tests/test_render.py`, `tests/test_refresh.py`, `tests/test_app.py`

**Interfaces:**
- Consumes: `WifiMonitor.label` from Task 6.
- Produces: `ScreenState.wifi: str` (default `"wifi -"`); `Geometry.top_rect: Rect` (the top-right area where `wifi ... bat -` is drawn); the top bar now reads `f"{state.wifi}  bat -"`; `changed_rects` appends `geom.top_rect` when `prev.wifi != new.wifi`; `App.__init__(..., wifi_label: Callable[[], str] = lambda: "wifi -")`.

- [ ] **Step 1: Write failing tests:** `test_the_top_bar_shows_the_wifi_label` (render with `wifi="wifi Home"`, pixels inside `top_rect` differ from a render with `wifi="wifi off"`); `test_a_wifi_change_redraws_only_the_top_right_rect` (`changed_rects` returns `[geom.top_rect]`); `test_wifi_change_while_typing_is_a_fast_update_of_the_top_rect` (app test: change the label callable's return, call `tick()`, last call is `(top_rect aligned by the display, RefreshMode.FAST)`); `test_no_redraw_when_wifi_is_unchanged`.
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement.** `App._screen_state()` fills `wifi` from the callable; `tick()` triggers `_render()` in the edit screen when the label changed (cheap: compare with the shown state). `main()` creates `Wifi()`, `WifiMonitor(wifi)`, starts it and stops it in `finally`; the image-file/terminal runs keep the default label.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: show real WiFi state in the top bar`

### Task 8: WiFi menu

**Files:**
- Modify: `typewriter/keys.py` (Ctrl+W), `typewriter/input_terminal.py` (Ctrl+W byte `0x17`), `typewriter/app.py` (screens), `typewriter/__main__.py` (pass the `Wifi` object)
- Test: `tests/test_keys.py`, `tests/test_input_terminal.py` (add if absent via existing decode tests), `tests/test_app.py`

**Interfaces:**
- Consumes: `Wifi`, `Network` from Task 6.
- Produces: command `"wifi"` (Ctrl+W); `App.__init__(..., wifi: Wifi | None = None)`; screens `"wifi"` (list of networks, Up/Down/Enter/Esc, shows "Scanning..." then results; scan on a worker thread) and `"wifi_password"` (masked entry using `Char`/backspace/Enter/Esc; open networks skip it); the connect result (`ok`, `message`) arrives through a `queue.Queue` read by `tick()`, then the app returns to the editor with `status` set to `connected <ssid>` or `wifi failed`.

- [ ] **Step 1: Write failing tests:** `test_ctrl_w_is_the_wifi_command` (KeyDecoder: ctrl+KEY_W gives `Command("wifi")`; and terminal byte 0x17); `test_ctrl_w_opens_the_network_list_and_scans` (fake `Wifi` with canned networks; after waiting for the worker via the queue-draining `tick()`, the rows are the SSIDs, strongest first); `test_picking_a_secured_network_asks_for_a_password_masked_with_stars` (type "abc": the rendered row text is `***`, the real password is not in any `ScreenState.rows`); `test_open_networks_connect_without_a_password`; `test_a_successful_connect_returns_to_the_editor_with_a_status`; `test_a_failed_connect_shows_wifi_failed_and_keeps_the_buffer`; `test_escape_leaves_the_wifi_screen_and_a_late_result_is_ignored_safely`; `test_wifi_screens_never_lose_unsaved_text` (autosave still runs while on the wifi screen); `test_no_wifi_object_means_ctrl_w_shows_wifi_not_available` (status message, stay in editor).
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement.** Reuse the open-menu list rendering (`ScreenState` with `highlight`). Workers are daemon threads that put results on the queue; the app never touches the buffer from them.
- [ ] **Step 4: Run the full suite; expect all pass.**
- [ ] **Step 5: Commit** `feat: WiFi menu (Ctrl+W)`

### Task 9: Latency probe, fast-mode setting and Pi acceptance (manual checkpoint with Kieran)

**Files:**
- Create: `tools/panel_latency.py`, `docs/pi-acceptance-checklist.md`
- Modify: `typewriter/config.py` (`PANEL_FAST_MODE = "DU"`), `typewriter/display_it8951.py` / `__main__.py` (read the setting), `docs/panel-measurements.md`

**Interfaces:**
- Produces: `config.PANEL_FAST_MODE: str` (`"DU"` or `"A2"`), converted in `_make_display` to the matching `IT8951Display(fast_mode=...)` constant; `tools/panel_latency.py` prints median and worst keypress-to-update-finished times for 30 keypresses from the real keyboard.

- [ ] **Step 1: Write failing test:** `test_main_passes_the_configured_fast_mode_to_the_panel` (monkeypatch config to `"A2"` and a fake `IT8951Display`; it receives `fast_mode=6`), plus `test_unknown_fast_mode_is_rejected`.
- [ ] **Step 2: Run; expect FAIL.**
- [ ] **Step 3: Implement** the setting and `tools/panel_latency.py` (reads evdev events like the app, times `display.show`, no editor logic). Write `docs/pi-acceptance-checklist.md` listing the Pi-only checks: run `deploy/install.sh` and reboot (editor and splash start by themselves), Ctrl+Q then Shut down halts with a white screen, `nmcli` works without sudo as `kbondy` (otherwise add a narrow rule to `deploy/` and update `install.sh`), WiFi menu joins a network, the idle cleanup is visible, and compare DU and A2 for delay and ghosting.
- [ ] **Step 4: Run the full suite; expect all pass.** Then, with Kieran at the Pi: deploy (`git pull`), run the checklist together, record the delay and the DU or A2 choice in `docs/panel-measurements.md` (default DU if he is away).
- [ ] **Step 5: Commit** `feat: configurable fast mode, latency probe and Pi acceptance checklist`

# Google Drive two-way sync (design)

Date: 2026-12-04. Builds on `2026-12-04-device-polish-design.md` (WiFi, top bar) and the writing app. Decisions below are Kieran's unless marked "designer's call".

## Intent

Notes written on the device appear on his other computers, and edits made elsewhere come back, with no cable and no laptop in the loop. Writing must never wait on the network.

## Kieran's decisions (2026-12-04)

1. The folder is called `typewriter` and sits in the root of My Drive.
2. Deleting a file on the device also deletes it on Drive (he expects to use this rarely).
3. Sync after saves with a gap of at least 2 minutes between runs.
4. Google Docs files in that folder are ignored.
5. Sync status is shown in the top bar next to WiFi.
6. Approach: **rclone bisync** (chosen earlier over a mounted Drive or our own Google API code).

## Goals

- Two-way sync of `~/writing` with `gdrive:typewriter` through `rclone bisync`.
- Both sides changed, same file: keep both copies (rclone's conflict copies), never overwrite silently.
- A safety net against a bad state wiping the folder (`--max-delete 25`).
- Sync status in the top bar, and the open file reloads when Drive changed it and there are no unsaved edits.

## Non-goals and anti-goals

- No sync of `.bak` snapshots, hidden temp files, `.trash`, or Google Docs.
- No subfolder navigation, rename, or conflict-resolution screen in this round. Conflict copies appear in the Open list as ordinary files.
- Anti-goal: anything that can lose writing. Sync never runs on the typing thread, never blocks a save, and a failed or interrupted sync leaves local files intact.

## Constraints

- Pi Zero 2 W (512 MB), WiFi 2.4 GHz, no battery clock: the time is only right after the network sets it. Bisync compares modification times, so sync must wait until the clock is network-synchronised.
- rclone 1.66 or newer (bisync stable; `--conflict-suffix`, `--recover`, `--resilient`). Install on the Pi with `apt install rclone` if the packaged version qualifies, otherwise rclone's install script.
- Google sign-in needs a browser, so authorisation happens on the Mac (`rclone authorize "drive"`), and the token is pasted into `rclone config` on the Pi. This is a one-time manual step for Kieran, written up in `deploy/setup-drive.md`.
- The remote needs full `drive` scope so edits and files made elsewhere are visible (the narrower `drive.file` scope would not see them).

## Approaches

Settled earlier: rclone bisync (see the polish design). The remaining choices have one sensible way and are designer's calls below.

## Designer's calls

- **First run is explicit.** Bisync needs a first `--resync` that merges both sides. The app never does this on its own: until `python -m typewriter.sync --init` has been run, the status reads `sync setup` and nothing is synced. This stops a wrong remote from wiping local files.
- **Rules file** `deploy/rclone-filter.txt`: excludes `*.bak`, `.*` (hidden temp files), and `.trash/**`. Flags: `--drive-skip-gdocs --max-delete 25 --conflict-suffix conflict --resilient --recover --max-lock 2m --filters-file <rules file>`; the run right after the app deletes a file adds `--force` (small folders would otherwise trip the 25% delete safety) and the first run uses `--resync --resync-mode newer`. Bisync keeps its own state in `~/.cache/rclone/bisync`.
- **When it runs:** (a) 2 minutes or more after the previous start and at least one save since, (b) when WiFi becomes connected, (c) every 10 minutes while connected, so edits from elsewhere arrive, (d) on demand with Ctrl+Y (designer's call; it moves into the settings page when that exists). Only while WiFi shows connected and the clock is synchronised.
- **Open file changed on Drive:** after a sync, if the open file changed on disk and the buffer has no unsaved edits, reload it and show "updated from Drive"; if the buffer is dirty, leave it alone and show "changed on Drive". Correction after review: bisync does not raise a conflict once it has pulled Drive's version, so before every save the app compares the file on disk with what it last loaded or saved and, if the text differs, keeps Drive's version next to the user's as `<name>.drive`. A touched timestamp alone changes nothing.
- **Delete:** on the Open screen, Ctrl+D asks for confirmation, then moves the file into `~/writing/.trash/` (excluded from sync). The next sync deletes it on Drive. Drive's own trash is the recovery.
- **Top bar:** the right side becomes `wifi <name>  sync <state>` with states `sync 14:02` (last good sync), `sync ...` (running), `sync off` (offline or clock not set), `sync !` (error or conflicts), `sync setup`. The `bat -` placeholder is removed until there is a battery to read, and the mode name moves to the middle of the bottom bar to make room.

## Left to the builder

The exact rclone output parsing (to tell conflicts, offline and errors apart), thread and queue details, how the sync timer is driven from `tick()`, and the layout of the new top and bottom bars.

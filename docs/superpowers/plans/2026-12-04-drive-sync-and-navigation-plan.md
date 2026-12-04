# Google Drive Two-Way Sync and File Navigation: Plan

Status: **plan only, nothing built.** Chosen approach (Kieran, 2026-12-04): **rclone bisync** between `~/writing` and a Drive folder. Builds on `docs/superpowers/specs/2026-12-04-device-polish-design.md`. This must be turned into a task-by-task implementation plan (writing-plans) before any code.

## What Kieran wants

Two-way sync, so a note written on the device shows up on other computers and edits made elsewhere come back. Writing must never wait on the network.

## How it works

- `rclone bisync ~/writing gdrive:SophsWriter` (folder name is an open item). rclone keeps its own state between runs, so it can tell which side changed. If a file changed on both sides it keeps both (`name.conflict1` style); nothing is silently overwritten.
- The editor never talks to Drive. A separate small sync runner (`typewriter/sync.py` plus a CLI entry) runs rclone as a subprocess and reports a status string (`synced 14:02`, `syncing`, `offline`, `conflict`, `error`) that the top bar can show next to the WiFi state.
- **When it runs:** after a save (with a minimum gap of about 2 minutes between runs), when WiFi connects, and on demand from a key command. It does nothing offline. Pull happens on the same runs, never mid-typing: if the open file changed on Drive, it is reloaded only when the editor is idle on the open-file screen, or the user is told.
- **First-time setup (one time, from the Mac):** install rclone on the Pi, run `rclone authorize "drive"` on the Mac (the Pi has no browser), paste the token into `rclone config` on the Pi. A small `deploy/setup-drive.md` documents it. Optionally use Kieran's own Google OAuth client id for fewer rate limits.
- **Safety:** first run uses `--resync` after checking both sides, `--max-delete 25%` so a bad state cannot wipe the folder, and `.bak` files from the editor stay local (excluded).

## File navigation (needed so sync stays understandable)

Grows the Open screen:
1. Sync marker per file (synced, changed locally, conflict copy).
2. Conflict copies listed under their file with a clear name and a way to open or discard.
3. Rename and delete (spec said "later"): delete moves to a local `.trash` folder first; deletes propagate to Drive only after the confirm screen, and bisync's delete limit stays on.
4. Optional subfolders: only if sync handles them cleanly; decide after the flat version works.

## Open items for Kieran (answer before the implementation plan)

1. Drive folder name and whether it should sit in "My Drive" root or inside an existing folder.
2. Should deletes on the device remove the file on Drive too (recommended: yes, behind the confirm screen), or only locally?
3. Sync frequency: after every save (default, with the 2 minute gap), or only when he presses a key?
4. Should Google Docs files in that folder be ignored (recommended) or exported?
5. Does he want the sync status in the top bar (recommended) or only in the Open screen?

## Risks to settle in the implementation plan

- rclone bisync on a 512 MB Pi Zero 2 W: confirm memory and time on a real folder.
- Token expiry or revoked access: show `sync: sign in again` and never block saving.
- Clock drift (the Pi has no battery clock): bisync compares modification times; confirm the Pi sets its time from the network before the first sync.
- Large first sync over weak 2.4 GHz WiFi: run in the background, resumable.

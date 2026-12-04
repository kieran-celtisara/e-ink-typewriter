# Device polish: boot, shutdown, splash, WiFi, Drive plan (design)

Date: 2026-12-04. Builds on `2026-11-13-writing-app-design.md` (the editor is built and runs on the real panel).

## Intent

Kieran wants the Pi to behave like a typewriter: power it on and it is ready to write, power it down from the keyboard and the screen goes blank. It should also join WiFi without a laptop, and later keep its notes in step with Google Drive so files can be edited on other computers.

## Goals

1. Typing feels right on the real panel: measured keypress-to-screen delay, a chosen fast mode, and a cleanup refresh a few seconds after typing stops.
2. The editor starts by itself at boot (systemd service, runs as `kbondy`, restarts if it crashes).
3. Ctrl+Q then "Shut down" works with no password (the narrow sudo rule in `deploy/`), and the screen is **cleared to white** before the Pi halts. This replaces the old "Safe to unplug" screen: a white screen is the signal. (Designer's call: e-ink keeps its image with no power, so it has to be wiped first.)
4. Boot splash: Kieran's pixel cat (5-frame GIF, `assets/splash-cat.gif`; title image `assets/splash-title.png`, 607x92 RGBA) over the text "SOPH'S WRITER" in his pixel-font image. The cat is about 50% of the screen height, centred. Frames play slowly like a flip-book, then the editor appears. Designer's call: a few seconds total; never delays editing by more than that, and a keypress skips it.
5. WiFi menu: list networks, pick one, type the password on the device, show connected or failed. Uses NetworkManager (`nmcli`); the Pi's user is already in the `netdev` group, so no sudo is expected (to be confirmed on the Pi). The top bar's `wifi -` placeholder shows the real state.
6. A written **plan** (not code) for Drive two-way sync and file navigation, in the same folder as the implementation plan.

## Non-goals and anti-goals

- No smooth animation: each e-ink update takes about 0.3 to 0.5 s, so the splash is a flip-book, not a video.
- The splash cannot appear before the Pi has booted (about 20 to 40 s after power). Hiding the Pi's own boot text is out of scope.
- Do not build Drive sync, rename/delete or subfolders in this round (plan only).
- Anti-goal: anything that can lose writing. Shutdown, WiFi changes and sync must never block or discard unsaved text.

## Constraints

- Pi Zero 2 W, 512 MB RAM, 2.4 GHz WiFi, Raspberry Pi OS Lite (Debian 13), Python 3.13, panel 1448x1072 (IT8951).
- The panel driver fails with "communication with device failed" after a sudden power loss until the Pi is power-cycled. Shutdown and boot must not leave the controller in that state (clean `epd.sleep()` before halt).
- The app grabs the keyboard exclusively; tools that read the keyboard without grabbing it let keys reach the Pi's console.
- Sudo on the Pi needs a password, so only the narrow shutdown rule may be relied on; installing the service and the rule is a one-time manual step for Kieran (`ssh -t`).

## Approaches

**Drive sync (chosen: rclone bisync).** Three options were weighed:
1. *rclone bisync on a schedule or after saves.* Ready-made, keeps both copies on conflict, runs only when WiFi is up, so writing is never blocked. One-time Google sign-in from the Mac (`rclone authorize`), config copied to the Pi. **Chosen by Kieran.**
2. *rclone mount (Drive as a folder).* Every save waits on the network; a drop could hang or lose work. Rejected.
3. *Own sync via Google's API.* Most control, most code to maintain, little gain for a notes folder. Rejected.

Everything else in this document has one sensible way, so no alternatives were laid out: systemd service for boot, a white full refresh before halt, frames from the GIF for the splash, `nmcli` for WiFi.

## Design notes (what the builder should follow)

- **Typing feel.** Measure with the real keyboard (timestamp keypress in evdev vs. update finished). Compare DU against A2 by eye for ghosting; record both in `docs/panel-measurements.md`. Add an idle timer: once no key has arrived for a few seconds and fast updates have happened since the last full refresh, do one full GC16 refresh. Tune the numbers on the device.
- **Boot.** `deploy/typewriter.service`, `Restart=on-failure`, `User=kbondy`, after `network-online` is NOT required (writing works offline). Logs go to journald.
- **Shutdown.** The quit path flushes saves, clears the panel to white, puts the controller to sleep, then runs the sudo shutdown. If the shutdown command fails, keep the editor usable and show the failure (existing behaviour).
- **Splash.** A pure function turns the GIF frames plus the title image into panel-sized images (title above or below the cat; designer's call: cat centred, title below, both black on white, scaled with nearest-neighbour to keep the pixel look). Shown through the existing `Display` protocol so it is testable with the image-file backend.
- **WiFi.** A new screen alongside Open/Quit, reached by a key command (designer's call: Ctrl+W). Password entry is a masked text field. WiFi work runs without blocking input and never touches the buffer.
- **Plan for Drive and navigation.** Covers: rclone setup steps, the sync command and trigger (after save, with a minimum gap, and when WiFi connects), conflict copies and how the open list shows them, a sync status marker, and the file-navigation growth (subfolders, rename, delete) that must sync cleanly. Open items for that plan: Drive folder name, how often to sync, whether deletes propagate.

## Left to the builder

Exact refresh timings, splash frame timing and layout, key bindings other than the ones named, the systemd unit details, and the order of work inside each item.

## Calls made after the builder check (designer's calls, easy to change)

- **Shutdown order:** save, clear the panel to white (with a time limit of about 10 s), `epd.sleep()`, then halt. If the clear or sleep fails or times out, halt anyway, because a stuck panel must not stop the Pi shutting down; the next boot's power-cycle advice covers a dirty controller. If the halt command itself fails, stay in the editor and show the error (existing behaviour).
- **Splash and keyboard:** the editor loads first, grabs the keyboard, then plays the splash on the already-running main loop. The first key during the splash only skips it and is not typed (so nothing is lost or reordered); later keys go to the editor normally.
- **Splash assets:** both files live in `assets/`. If either is missing or unreadable, skip the splash and start the editor. Frames are converted to greyscale on white (transparency flattened onto white) and thresholded to black/white to keep the pixel look.
- **WiFi without sudo:** try `nmcli` as `kbondy` first. If it is refused, add a second narrow sudo rule in `deploy/` for the specific `nmcli` commands, not polkit. NetworkManager remembers saved networks and auto-connects; the app does not store passwords itself.
- **Top-bar WiFi state:** poll `nmcli` every 30 s on a background thread (idle cost is tiny). States: `wifi off`, `wifi <ssid>`, `wifi ...` while connecting, `wifi failed`. A change redraws only the top-bar rectangle, and only while editing is idle, so it never interrupts typing.
- **Typing target:** a character on screen within about 0.5 s of the keypress. The DU or A2 decision is Kieran's by eye; plan a checkpoint with him, default to DU if he is not available.
- **Idle refresh:** it runs only on the edit screen. A key arriving during a full refresh waits in the queue (the panel call cannot be aborted) and is drawn on the next update. Not started while a menu or the WiFi screen is open.
- **Install and checks:** a `deploy/install.sh` that Kieran runs once with `ssh -t` (service plus sudo rule). Everything except the real panel, `nmcli`, systemd and shutdown is tested on the Mac with the image-file backend and fakes; the rest is a manual checklist in the plan.

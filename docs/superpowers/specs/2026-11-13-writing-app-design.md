# E-ink typewriter: writing app design (v1: notes and prose)

Date: 2026-11-13. Status: draft for approval.

## Intent
Kieran wants a distraction-free e-ink writing device (Raspberry Pi Zero 2 W + Waveshare 6" HD e-paper, 1448x1072, IT8951 driver). This design covers the software that runs on it. First version is a notes and prose editor. A screenplay mode that exports to Final Draft comes later, so the app must be built so a second mode can be added without rewriting the editor.

Hardware state (2026-11-13): Pi boots, SSH works as `kbondy@typewriter.local`, SPI is on, Waveshare's C demo talks to the driver board. The panel does not update yet because the adapter board's connector latch broke; a replacement is being sourced. **Until it arrives, all development must work without the screen.**

## Goals
- Type on a USB keyboard and see text on the e-paper screen with usable latency.
- Save files locally on the Pi (plain text / Markdown), safely: a power cut or crash loses at most a few seconds of typing.
- Open, create and switch between files on the device.
- Two modes designed in, one built: **notes/prose** now, **screenplay (Fountain)** later.
- Later phases (not v1): upload to Google Drive, connect to new WiFi networks from the device, a small animation (boot splash or "saving" indicator), Fountain-to-Final-Draft (.fdx) export and FDX import.

## Non-goals (v1)
Drive sync, WiFi menu, animation, screenplay mode, spell check, formatting beyond plain text with light Markdown, multiple windows, mouse support.

## Anti-goals (failure even if it "works")
- Losing typed text silently.
- A heavy stack (browser, Electron, big GUI toolkit) on a 512 MB Pi.
- Constant full-screen flashing while typing.
- Needing the screen attached to develop or test.

## Constraints
- Pi Zero 2 W: 512 MB RAM, slow CPU, Raspberry Pi OS Lite (Debian, 64-bit), no desktop. Boot about 20-40 s; no sleep, so the device shuts down when not in use.
- E-paper: full refresh is about a second; fast partial updates are black-and-white only and ghost over time. Screen is about 4.8 x 3.5 inches.
- WiFi is 2.4 GHz only; no captive-portal login (later phase).
- SD card must not be corrupted by power loss: atomic writes (temp file, flush, rename), frequent autosave.
- Final Draft cannot import `.fountain`; it imports `.fdx` (XML). Plan is Fountain on device, converted to FDX (later phase).

## Approaches considered
1. **Own small Python app** (Pillow for drawing, a Python IT8951 library for the panel). Full control of modes and later features; testable without the screen. We write text layout and cursor handling ourselves.
2. **Fork ZeroWriter.** Already has a typing-to-screen loop but is written for a different 4.2" screen and driver, and its structure is unread.
3. **Existing terminal editor (nano/micro) shown through a text layer.** Fastest to run, but little control of styling and refresh; screenplay mode would be a hack.

**Chosen: 1** (Kieran's decision). ZeroWriter's source may be read for ideas on batching screen updates.

## Design decisions
(Kieran's decisions are marked; the rest are my calls and can be changed.)

- **Language and libraries (my call):** Python 3 on the Pi, Pillow for rendering text to an image. Panel access through a Python IT8951 library (the research doc names GregDMeyer/IT8951); the builder must verify it installs and works on this Pi's OS and fall back to driving Waveshare's C library if it does not.
- **Display abstraction (my call):** one `Display` interface with two backends: an image-file backend (writes PNG, used on the Mac and on the Pi without a screen, and in tests) and an IT8951 backend. The editor never touches the panel directly.
- **Editor core (my call):** text buffer, cursor, soft wrap, scrolling, load, save, autosave. Independent of display and mode.
- **Mode interface (my call):** a mode decides how each line is styled and how a file is exported. v1 ships only the notes mode (plain text with light Markdown such as headings). The screenplay mode later plugs into the same interface. Do not build the screenplay mode yet.
- **Files (my call):** a `~/writing/` folder on the Pi; notes are `.md` (or `.txt`); screenplays later are `.fountain`. The mode is chosen per file by extension.
- **Input (my call):** read the keyboard directly from the Linux input devices so it works with no console attached. For development over SSH, also accept terminal input. Builder chooses the exact mechanism.
- **Keyboard layout (Kieran's decision):** US layout. Key codes map to US characters. Non-ASCII characters (accents, £) are not required in v1.
- **Refresh strategy (my call):** redraw only the line being typed using a fast mode, with a full refresh on a timer and when the page scrolls or the file changes. Thresholds are tuned on the real panel once it works and are not guessed now.
- **Shortcuts (my call, defaults):** Ctrl+S save, Ctrl+O open, Ctrl+N new, Ctrl+Q quit menu with a safe-shutdown option.
- **Screen layout (my call):** a top status line (file name, mode, battery/WiFi placeholders), the text area, and a bottom line (word count, last saved time).

## Calls added after the builder review (my calls, change any of them)
- **When v1 is "done":** v1 is split in two. **v1a** is the editor, notes mode, local files and autosave, working and tested with the image-file backend, no screen needed. **v1b** is validating on the real panel once the adapter arrives. A missed latency target is logged and tuned, it does not fail v1. Start with the simplest approach (render the page, push it) and add partial updates only after measuring on the panel.
- **Fast updates:** the `Display` interface takes an image plus an optional dirty rectangle and a refresh-mode hint. The first task on real hardware is a short spike to find out which fast modes and region updates work. If the Python IT8951 library can't do region updates, wrap Waveshare's C library from Python (subprocess or ctypes). Full-screen fast refresh only is acceptable for v1 if nothing better works.
- **Autosave:** save 3 seconds after typing stops, and at most every 15 seconds while typing. Autosave writes the real file atomically (temp file, flush, rename). The previous explicitly saved version is kept as `<name>.bak` so an accidental overwrite can be undone.
- **Size target:** documents up to about 50,000 words. A list of lines is acceptable for the buffer; rewrite the whole file on save.
- **Open / New / Quit screens:** the file list is a simple screen sorted by most recently edited. A new file gets a date-based name such as `2026-11-13-1402.md`, and no sub-folders in v1. Rename and delete are later. `.md` and `.txt` open in notes mode, `.fountain` in screenplay mode later, anything else opens as notes.
- **Notes styling:** one fixed font and size, fixed line height. Markdown headings show as normal text with their `#` marks (optionally bold). No variable line heights in v1.
- **Safe shutdown:** Ctrl+Q offers a shutdown. It flushes all saves, shows "Safe to unplug" on the screen, then runs `shutdown -h now`. Allowing the app to run that one command without a password is set up with a narrow sudo rule.

## Phases
1. v1: editor core, notes mode, local files, autosave, image-file backend, IT8951 backend.
2. Google Drive upload (likely rclone, one-way push after save).
3. WiFi menu (list networks, enter password).
4. Small animation.
5. Screenplay mode (Fountain) with FDX export, then FDX import.

## Success for v1
- Write for an hour on the device with no lost text, including after pulling power mid-sentence (at most the last few seconds lost).
- A character typed appears on screen within about a second. This is a target to measure, not a promise.
- The full editor runs and its tests pass with the image-file backend and no screen attached.

## Left to the builder
Project layout and packaging, how the app starts at boot, exact fonts and sizes, text-wrapping details, test approach, how to measure refresh timing on the panel, and the final choice of keyboard input mechanism.

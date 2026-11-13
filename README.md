# E-ink typewriter

A distraction-free writing app for a Raspberry Pi Zero 2 W with a Waveshare 6" HD e-paper screen.
Design: `docs/superpowers/specs/2026-11-13-writing-app-design.md`. Plan: `docs/superpowers/plans/2026-11-13-writing-app-v1.md`.

Status: v1a (editor with no screen needed) is built. The panel backend (v1b) waits for the replacement adapter board.

## Try it on your Mac or the Pi (no screen needed)

```bash
python3.13 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
.venv/bin/python -m typewriter --dir ~/writing --image-path out.png
```

Type in the terminal. Each frame is written to `out.png`. Keys: Ctrl+S save, Ctrl+O open, Ctrl+N new, Ctrl+Q quit menu (Back / Shut down), arrows, PageUp/PageDown, Ctrl+C exits and saves.

## Run it on the Pi with the USB keyboard (no screen yet)

On the Pi (over SSH):

```bash
sudo apt install -y python3-dev build-essential python3-venv fonts-dejavu-core
python3 -m venv .venv
.venv/bin/pip install -e ".[pi]"
.venv/bin/python -m typewriter --input evdev --image-path ~/out.png
```

Plug the keyboard into the Pi's **USB** micro-USB port (with an OTG adapter), type, and check `~/out.png`
(copy it to your Mac with `scp`). `--input evdev` may need your user in the `input` group:
`sudo usermod -aG input $USER`, then log out and in.

### Allow "Shut down" from the quit menu

With `--input evdev` (the keyboard on the Pi), "Shut down" runs `sudo -n /usr/sbin/shutdown -h now`; from a terminal
(`--input terminal`) it only exits the program, so it can never shut down your Mac. If the sudo rule is missing the app
shows "Shutdown failed" and carries on. To allow only that command without a password:

```bash
sudo visudo -cf deploy/typewriter-shutdown.sudoers
sudo cp deploy/typewriter-shutdown.sudoers /etc/sudoers.d/typewriter-shutdown
sudo chmod 440 /etc/sudoers.d/typewriter-shutdown
```

The rule names the user `kbondy`; edit the file if your Pi user differs.

## Files

Notes live in `~/writing/` as `.md` files named like `2026-11-13-1402.md`. Autosave runs 3 seconds after you stop typing
(and at least every 15 seconds while typing). The version at your last open or explicit save is kept as `<name>.bak`.

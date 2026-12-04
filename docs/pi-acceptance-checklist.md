# Pi acceptance checklist (device polish)

Things only the real Pi and panel can prove. Tick them off together at the Pi.

1. **Install (once):** `ssh -t kbondy@typewriter.local 'cd ~/e-ink-typewriter && git pull && bash deploy/install.sh'`, enter the Pi password when asked.
2. **Start at boot:** power-cycle the Pi. After about 30 to 40 s the cat splash appears, then the editor. No `ssh` needed. A key during the splash skips it and is not typed.
3. **Shutdown:** Ctrl+Q, Shut down. The screen goes white and the Pi halts (green LED stops). Nothing is lost: reopen and check the text.
4. **WiFi permissions as the service sees them:** the app runs from systemd, which can be treated differently from an ssh login. Do not trust `nmcli` over ssh alone. Check in the running editor: Ctrl+W must list networks (a scan error is now shown on screen, for example "Scan failed: Not authorized"), and joining one must work. If it is refused, add a narrow sudo rule for the exact nmcli commands to `deploy/` and `install.sh`.
5. **WiFi menu:** Ctrl+W lists networks; join one; the top bar shows `wifi <name>` within about 30 s.
6. **Idle cleanup:** type a line, stop. About 4 s later the screen does one full flash and ghosting fades.
7. **Typing feel:** stop the service (`sudo systemctl stop typewriter`), run `.venv/bin/python tools/panel_latency.py`, write the median and worst time in `docs/panel-measurements.md`. Try `PANEL_FAST_MODE = "A2"` in `typewriter/config.py` and compare delay and ghosting by eye. Keep DU unless A2 is clearly better.
8. **After a crash or reboot:** if the panel says "communication with device failed", unplug and replug the Pi's power.

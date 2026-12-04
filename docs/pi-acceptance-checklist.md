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

## Drive sync (after `deploy/setup-drive.md`)

9. **Before the first sync:** the top bar shows `sync setup` and nothing is uploaded. After `python -m typewriter.sync --init`, it shows `sync HH:MM` within a few minutes (or press Ctrl+Y).
10. **Arrives from Drive:** edit a file in the Drive web page (in the `typewriter` folder), press Ctrl+Y on the Pi. The file updates; if it was the open file with no unsaved edits it reloads and says "updated from Drive".
11. **Conflict:** change the same file on the Pi and on Drive before a sync. After syncing, rclone renames both to `.conflict1` and `.conflict2` (check the exact names), the Open list shows both, and the top bar shows `sync !`. Also edit a file on Drive while it is open with unsaved typing on the Pi, then save: you should get `<name>.drive` holding Drive's version.
12. **Delete:** to delete a file, on the Open screen press Ctrl+D and confirm with Enter. The file leaves the Pi's list, appears in `~/writing/.trash/`, and after the next sync is gone from Drive (and in Drive's trash).
13. **Offline:** turn off the router or move out of range; the top bar shows `sync off` and writing is unaffected. When WiFi returns it syncs again.
14. **rclone messages:** run `rclone bisync ~/writing gdrive:typewriter --dry-run` and compare what it prints for conflicts, a missing first run (`--resync`) and no network against the strings in `typewriter/sync.py` (`_classify`); fix the parser if they differ.

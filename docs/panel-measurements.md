# Panel measurements (Waveshare 6" HD, IT8951, 1448 x 1072)

Measured 2026-12-03 on the Pi Zero 2 W with `tools/panel_spike.py` (10 updates per row, alternating black-on-white and
white-on-black text, 4-bit pixel packing, timed from sending the image until the controller reports ready).
Library: GregDMeyer `IT8951` with `rpi-lgpio`, VCOM -2.81, SPI 24 MHz for data.

| Mode | Full screen | One row (1312 x 64) | One word (224 x 64) |
|---|---|---|---|
| GC16 (16 grey levels) | 0.99 s | 0.51 s | 0.49 s |
| GL16 | 0.99 s | 0.51 s | 0.49 s |
| DU (black and white) | 0.81 s | 0.33 s | 0.30 s |
| DU4 | 0.83 s | 0.35 s | 0.33 s |
| A2 (fastest, black and white) | 0.66 s | 0.19 s | 0.16 s |

## What it means
- Region updates work. A one-row update is 3x faster than a full screen in `DU`, and 5x faster in `A2`.
- Time is dominated by the panel's waveform, not by sending the data, so shrinking the region past one row helps little.
- Every mode has a floor of about 0.16 s per update, so a character cannot appear faster than that.
- The app uses `GC16` for full refreshes and `DU` for typing by default (`fast_mode` in `IT8951Display`); `A2` is faster but
  usually ghosts more. Which looks better is a judgement on the real panel and is not yet recorded here.

## Not yet measured
- How many fast updates before ghosting is visible, and which fast mode ghosts least (needs eyes on the panel).
- The delay from a real keypress to the character on screen with the USB keyboard.

## Setup notes
- The library needs `rpi-lgpio` (the old `RPi.GPIO` does not work on Raspberry Pi OS trixie) and `spidev`; both are in the `pi` extra.
- The app runs as the normal user (it is in the `spi` and `gpio` groups), no `sudo` needed.
- Do not run Waveshare's C demo (`epd`) and then the Python library without rebooting: the C demo leaves the SPI pins
  in a state the Linux driver cannot use, and the controller then answers with all zeros ("communication with device failed").

## Typing latency on the real keyboard (to fill in)

Run `tools/panel_latency.py` on the Pi (see `docs/pi-acceptance-checklist.md`, step 7) and record:

| Fast mode | Median keypress to done | Worst | Ghosting (by eye) |
|---|---|---|---|
| DU | | | |
| A2 | | | |

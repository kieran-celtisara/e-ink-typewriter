# Parts list

One place for what is bought and what the case CAD assumes. Dimensions live in `case/measurements.toml`; each is marked measured or estimated there.
Updated 2026-12-09 (keyboard changed to the MK61; MK61 and Neo60 plate received).

## Purchased (confirmed by Kieran)

| Part | Notes |
|---|---|
| Raspberry Pi Zero 2 W starter kit (piShop), 40-pin header soldered | Running Raspberry Pi OS Lite, hostname `typewriter` |
| Waveshare 6" HD e-Paper kit with IT8951 driver HAT (B) | Panel works (2026-12-03) |
| 6" e-Paper Adapter (B), replacement | Arrived and working |
| MX switches | Owned |
| MK61 hot-swap PCB (MK, SKU MK61-RGB-ANSI) | Received. 61-key ANSI, no arrow keys, Kailh hot-swap sockets, USB-C, QMK/VIA, per-key RGB, 1.6 mm non-flex, PCB-mount stabilisers. Outline, screw holes and USB position still to be measured |
| Neo60 Core plate (Neo) | Received. Made for the Neo60 Core case, so its fit with the MK61 (switch cutouts, stabiliser cutouts, size) is still to be checked |
| KBD67 MKII RGB V3 hot-swap PCB x 1 | Bought earlier. 65% board, 67 keys. Not used in this design |
| DZ60 CNC aluminium/brass 60% plate x 1 | Bought earlier. Has arrow-key cutouts, so it does not match the MK61. Not used in this design |

## Still to buy (not confirmed)

Stabilisers (PCB-mount, screw-in or clip-in, one 6.25u and two 2u), keycaps, battery pack, charger and boost module, power switch (round rocker), shutdown push button, hinges (Reell TI-C5M-0.25-01 x 2 proposed),
M3 and M2 heat-set inserts and screws.

## Plate for the MK61

The Neo60 Core plate was made for a different board, so check it against the MK61 before the case is final: the switch cutouts (including the bottom row)
line up with the MK61's switches, the stabiliser cutouts suit PCB-mount stabilisers, and the plate fits inside the shell (about 287 mm wide inside).
Its screw holes do not matter, because the case does not screw the plate down. The old DZ60 plate has arrow-key cutouts and is not used.

## What the CAD does with the plate

The plate is not modelled as its own part. The case holds the PCB on six standoffs, and `plate_above_pcb` (5 mm, estimated) puts the plate's
top face at a fixed height over the PCB so the keycap clearance is right. There is no plate screw, tray or cutout feature.

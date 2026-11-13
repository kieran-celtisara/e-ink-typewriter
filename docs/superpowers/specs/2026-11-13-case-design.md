# E-ink typewriter: case and hardware design (prototype)

Date: 2026-11-13. Status: approved by Kieran 2026-11-13 (he asked for the build plan, with the bought plate).

## Intent
Kieran is building a distraction-free e-ink writing device and wants a case for it, plus a complete list of the parts still to buy. This is a **prototype**: it has to fit, fold, protect the screen and run on a battery. How it looks does not matter yet.

Related documents:
- Writing app design: `docs/superpowers/specs/2026-11-13-writing-app-design.md`
- Earlier research (parts, hinges, power): https://claude.ai/artifact/WUPBUrFPN9opvipc1kQNPB

## What goes in the case
| Part | Status |
|---|---|
| Raspberry Pi Zero 2 W with soldered 40-pin header | Owned |
| Waveshare 6" HD e-paper panel (138.4 x 101.8 x 1.01 mm outline, 122.4 x 90.6 mm display area) | Owned |
| IT8951 Driver HAT (B), plugged onto the Pi | Owned |
| 6" e-Paper Adapter (B) between HAT and panel | Owned but latch broken; replacement requested from OpenELAB. Panel has not yet shown an image. |
| 60% hot-swap keyboard PCB with the controller and a USB-C port built in, standard GH60 size and screw positions (285 x 94.6 mm) | To buy (Kieran's decision). Chosen by Kieran: KBDfans DZ60RGB V2 hot-swap, 63 keys with arrow keys. |
| MX switches | Owned |
| Battery, charger/boost, switch, button, hinges | To buy (see parts list) |

## Goals
- A folding clamshell: base with the keyboard, lid with the screen. Closed, the lid covers every key and the screen faces the keys.
- The lid holds itself open at any angle up to at least 135 degrees.
- Every printed piece fits an Ender 3 bed (220 x 220 x 250 mm).
- The screen is centred in the lid.
- Runs from an internal rechargeable battery, charged over USB, with a main power switch and a safe-shutdown button.
- The case opens again with screws. Nothing is glued shut.
- The model is parametric: change one measured number and the affected pieces regenerate.

## Non-goals (this prototype)
- Appearance, surface finish, branding.
- The small secondary display (Kieran: leave it out for now).
- Side knobs (rotary encoders), front light, speaker, water or drop resistance.
- A carrying latch or lock. A simple friction close is enough.

## Anti-goals (failure even if it "works")
- Any pressure, twist or point load on the glass e-paper panel, or a seam running behind it.
- The panel's ribbon cable flexing or crossing the hinge. (A connector latch has already broken once.)
- A piece that needs a bigger printer than the Ender 3.
- An unprotected lithium cell, or a battery that can be shorted by the case screws.
- A design that only works if unmeasured dimensions happen to be right.

## Constraints
- Print bed 220 x 220 mm. The case is about 300 mm wide (keyboard PCB 285 mm plus walls), so both halves must be split.
- Most real dimensions are **not yet known**: the driver HAT and adapter board, the height of the Pi + HAT stack, the battery pack, the charger module and the hinges. None of these may be guessed into final geometry.
- The Micro Journal repo's hardware files are licensed CC BY-NC 4.0 (non-commercial). Fine for a personal build; note it if anything is reused.
- Pi Zero 2 W needs a steady 5 V at up to about 2 A.

## Approaches considered
1. **Reuse the Micro Journal Rev.7 printed base, design only a new lid.** The Rev.7 repo publishes an editable case (STEP and Fusion) already split into left, middle and right pieces, with keyboard plates and a battery cover. Fastest, with proven keyboard and battery fit; the shape is theirs, and its hinge was made for a smaller 4.7" screen.
2. **Fully custom clamshell written from scratch.** Exactly the shape wanted; every mount must be measured and test-printed.
3. **Custom case borrowing the Rev.7 keyboard mount geometry** from its STEP file. Custom shape with less measuring, but most of the work of option 2.

**Chosen: 2, fully custom** (Kieran's decision; I recommended 1).

## Design decisions
Kieran's decisions are marked. The rest are my calls and can be changed.

### Shape
- **Folding clamshell** (Kieran).
- **Printed on an Ender 3** (Kieran).
- **Screen centred in the lid, no small display** (Kieran).
- **Lid in three pieces** (Kieran accepted "for now"): a centre piece about 200 mm wide and two side wings of about 50 mm each (the sketch shown to Kieran said 220 and 53; changed after review and the move to a 60% keyboard). The panel, Pi, driver HAT and adapter all mount in the centre piece, so no seam passes behind anything fragile.
- **Base in two halves**, seam down the middle (Kieran accepted "for now"). The keyboard PCB screws into standoffs in both halves and bridges the seam.
- **Plain look** (Kieran: it is a prototype). Flat faces, simple chamfers, whatever prints cleanly.

```
Lid (seen from the front, open)
┌────────┬────────────────┬────────┐
│  wing  │  ┌──────────┐  │  wing  │
│        │  │  screen  │  │        │
│        │  └──────────┘  │        │
└────────┴────────────────┴────────┘
   ~50       ~200 mm         ~50
══ hinge ══ cable barrel ══ hinge ══
┌─────────────────┬────────────────┐
│ battery, charger, power switch   │  rear bay
│─────────────────┼────────────────│
│            keyboard              │
└─────────────────┴────────────────┘
Base (seen from above), seam in the middle
```

### Where the electronics go (my calls)
- **Lid:** panel in a front bezel pocket; behind it the adapter board, driver HAT and Pi. Expect a lid about 16-18 mm thick; the real number comes from measuring the stack. The safe-shutdown button also sits in the lid (it wires to the Pi's GPIO 3 and ground), so it adds no wires across the hinge.
- **Base:** keyboard plate, PCB and switches at the front; a rear bay behind the keyboard for the battery pack, charger/boost module, main power switch and USB charge port.
- **Across the hinge:** only the keyboard's USB connection (the PCB's USB-C port to the Pi's micro-USB data port; the Pi powers the keyboard over it) and a 5 V and ground pair. They run through a hollow printed barrel on the hinge axis.

### Hinges (my call, from the research doc)
- Two small laptop-style friction hinges, hidden inside, one at each lid seam so each hinge screws into both the centre piece and a wing and helps tie them together.
- A printed, friction-free hollow barrel between them for the cable, bore about 10 mm.
- Hinge torque is chosen after the assembled lid is weighed. The research doc's estimate was about 1.8 kgf·cm total for a 220 g lid; with the Pi in the lid it will be more. Buy hinges only after weighing, then model their mounts from the real part.

### Panel mounting (my call)
- The panel sits in a pocket in the lid's centre piece with a small gap all round and is held by a screwed-on front bezel that overlaps only the panel's inactive border. No clamping force on the glass: the bezel stops on printed ledges, not on the panel.
- The ribbon exits through a slot with a generous bend radius straight to the adapter board, which is fixed so the ribbon never moves once assembled.

### Joints and fasteners (my call)
- Printed pieces join with overlapping lap joints and M3 screws into heat-set inserts.
- Keyboard PCB on M2 screws at the standard GH60 positions, checked against the real board before the base is printed.
- The lid's back and the base's underside are removable covers, so every part can be reached.

### Power (my call, from the research doc)
- Protected 18650 pack, two cells in parallel (1S2P), about 6,000 mAh.
- Charger + 5 V boost module rated at least 2 A charge and 2.4 A output, with USB charging.
- Main rocker switch on the 5 V output. Safe-shutdown momentary button on GPIO 3.
- The battery sits in its own walled pocket with no screws passing through it.

### How the model is made (my call)
- A parametric code model in **CadQuery** (Python), exporting STL for printing and STEP for the whole assembly.
- All dimensions live in one parameters file. Every value is tagged **measured** or **estimated**. Final pieces are not exported for printing while any value they depend on is still estimated.
- **Test coupons before full prints:** small pieces that prove one fit each, in this order: panel pocket corner and bezel ledge, a seam joint, a hinge mount, a strip of the keyboard mount with two switches, the battery pocket.

## Calls added after the builder review (my calls, change any of them)
- **Keyboard (Kieran's decision, made after the review):** a 60% hot-swap PCB with its controller built in replaces the Micro Journal Rev.7 board and the separate Pico. Its USB-C port is on the rear edge, so the rear bay needs room for a plug (a right-angle one if space is tight). Turn the PCB's backlight off in its firmware to save battery.
- **Hinge mounts are separate bolt-on carriers.** The lid centre piece and the base halves get a flat, generously sized mounting land with a grid of insert holes at each hinge position. A small printed carrier adapts the real hinge to that land. Choosing or changing the hinge then means reprinting two small carriers, not a main piece.
- **Centre lid piece is about 200 mm wide, not 220**, to leave room for the bed's unusable edge and a skirt. The wings are about 50 mm each. The hinges stay at the seams.
- **Keycap clearance:** design for OEM-profile keycaps, the tallest common profile, and keep the clearance as one parameter. Cherry or lower profiles then fit too. Very tall sculpted sets (SA, MT3) are out. The base's side walls provide the clearance; the lid's inner face stays flat.
- **Lid thickness and weight:** no hard limit for the prototype. The stack may come out over 20 mm; accept it. After the lid is assembled, check that the open device does not tip backwards at 135 degrees. The battery sits at the very rear of the base as ballast. If it still tips, the fallback is to reduce the opening angle with a hinge stop, not to redesign the lid.
- **Cable barrel is printed in two halves** that screw together around the cable, so no plug has to pass through a bore. Cutting and splicing the USB cable, and soldering the 5 V and ground pair to the Pi, are acceptable.

## Parts still to buy
| Part | Qty | Notes |
|---|---|---|
| 60% hot-swap keyboard PCB, controller and USB-C built in | 1 | Chosen by Kieran: KBDfans DZ60RGB V2 hot-swap (63 keys, arrow keys). Any GH60-size hot-swap board works. |
| Keycaps, MX | 1 set | OEM or Cherry profile (not SA or MT3). Must cover the PCB's layout: the arrow-key layout needs a 1.75u right Shift and 6.25u spacebar; check the set lists 60% arrow-layout support |
| Keyboard plate | 1 | Chosen by Kieran: KBDfans DZ60 CNC aluminum 60% plate, **Plate-B (2.25U left shift)**, SKU PJ0057. KBDfans lists Plate-B as compatible with the DZ60RGB V2; Plate-A is not. https://kbdfans.com/collections/60-layout-plate-1/products/dz60-cnc-aluminum-plate |
| Stabilizers | 1 set | One 6.25u for the spacebar and 2u ones for the long keys. The PCB's page lists Cherry screw-in or Cherry PCB-mount stabilizers as compatible. |
| Protected 18650 pack, 1S2P | 1 | Reputable brand, built-in protection board |
| Charger + 5 V boost module | 1 | At least 2 A charge, 2.4 A out |
| 1S battery level indicator | 1 | Optional |
| Rocker switch, 19 mm round | 1 | Main power |
| Momentary push button | 1 | Safe shutdown and wake |
| Friction hinges | 2 | Buy after weighing the lid |
| Thin flexible USB cable or flat ribbon USB extension | 1 | USB-C (keyboard) to micro-USB (the Pi's data port), wired as OTG |
| Heat-set inserts, M2 and M3 | 1 kit | |
| Screws, M2 and M3 assortment | 1 kit | |
| 30 AWG wire | 1 spool | |
| Filament (PETG or PLA) | about 1 kg | |
| Digital calipers | 1 | Needed for every measurement here |
| USB power meter | 1 | Optional; confirms battery life |

Printed, not bought: all case pieces and the cable barrel. The keyboard plate is bought (see above). Plates of this kind normally have no screw holes of their own: the PCB screws down onto standoffs in the base (tray mount) and the plate rides on the switches. Confirm on the real parts; the plate's outline still sets the opening in the base's top.
Still outstanding from before: the replacement 6" e-Paper Adapter (B).

## Order of work
1. Buy the keyboard PCB, battery, charger and calipers. Measure everything that has arrived and record it in the parameters file.
2. Model the lid centre piece and bezel first (all its parts are already owned), print its coupons, then the piece.
3. Model the base around the measured keyboard PCB and power parts. Print coupons, then the halves.
4. Weigh the assembled lid, choose and buy hinges, model the bolt-on hinge carriers from the real hinge, and print the wings.
5. Assemble and wire. Check 5 V with a multimeter before connecting the Pi.

## Success for the prototype
- Every piece printed on the Ender 3 without needing a larger bed.
- The panel sits flat with no visible bowing and the bezel screws down without touching the glass.
- The lid stays at the angle it is put at, and closes over the keycaps without touching them.
- The device boots from the battery, types from the built-in keyboard, charges over USB, and shuts down safely from its button.
- Opening it up to fix something takes a screwdriver, not a knife.

## Left to the builder
Wall thicknesses, exact joint geometry, print orientation and supports, layout inside the rear bay, strain relief for the hinge cable, vent or access holes (SD card, the Pi's USB ports), and the file layout of the CadQuery project.

## Known unknowns
- The panel has not yet displayed an image (adapter board pending). The lid can still be designed, since its size is known.
- Hinge model not chosen.
- The keyboard PCB's outline and screw positions follow the GH60 standard, but the exact position of its USB-C port and the plate cut-outs for its layout must be taken from the real board.

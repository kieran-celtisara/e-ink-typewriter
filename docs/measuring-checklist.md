# Measuring checklist for the case

Every number the case model uses lives in `case/measurements.toml`. A value counts as
**measured** only after you have checked it on the real part. After measuring, edit the
value and change `status` to `"measured"`. The exporter will not write a print file that
depends on a value still marked `"estimated"`.

Tools: digital calipers, a kitchen scale.

## Parts you already own (do these first; they unlock the lid)

| Name in the file | Measure | How |
|---|---|---|
| `panel_w`, `panel_h` | E-paper panel outline | Calipers across the glass, long side then short side. Do not squeeze. |
| `panel_t` | Panel thickness | Calipers at a corner, lightly. |
| `active_w`, `active_h` | Display area | Calipers' inside edges across the lighter display area, or trust the listing and mark measured once the bezel coupon looks right. |
| `ribbon_w` | Panel ribbon width | Across the orange ribbon where it leaves the glass. |
| `adapter_w`, `adapter_d` | 6" e-Paper Adapter (B) board | Board outline. |
| `hat_w`, `hat_d` | IT8951 Driver HAT (B) | Board outline. |
| `hat_hole_dx`, `hat_hole_dy` | Pi Zero mounting holes | Centre to centre: measure inside edge to inside edge of two holes and add one hole diameter. |
| `stack_h` | Driver HAT + Pi, plugged together | From the underside of the lower board to the tallest point on top, plus 2 mm. (The model adds the standoffs itself.) |
| `ribbon_offset_x` | Where the ribbon leaves the panel | From the panel's centre line to the ribbon's centre line; right is positive, seen from the front. |
| `adapter_conn_offset_x` | Adapter's panel connector | From the adapter board's centre line to the connector's centre line. |
| `adapter_y0`, `ribbon_slot_y0`, `ribbon_slot_y1`, `hat_centre_y` | Layout guesses | Lay the panel, adapter and HAT on the draft print with their cables connected. If the ribbon loops without a kink and the HAT's cable reaches, mark them measured; otherwise change them. **These assume the ribbon leaves the panel's hinge-side edge; if it does not, tell Claude before printing.** |
| `button_d` | Shutdown push button | Diameter of its threaded body. |

## Tuned by printing a coupon

| Name | Coupon | Good when |
|---|---|---|
| `panel_gap` | `coupon_panel_corner` | The panel corner drops in with no force and barely moves. |
| `glass_clearance` | `coupon_panel_corner` | A sheet of paper slides between bezel and glass. |
| `insert_m3_d`, `insert_m3_len`, `insert_m2_d`, `insert_m2_len` | `coupon_seam`, `coupon_hat_mount` | Inserts press in straight with the iron and do not pull out by hand. Measure your actual inserts first. |

## Parts still to arrive (unlock the base)

| Name | Measure | How |
|---|---|---|
| `pcb_w`, `pcb_d` | Keyboard PCB outline | Calipers. |
| `pcb_hole_1_x` … `pcb_hole_6_y` | Keyboard PCB screw holes | From the PCB's top-left corner (USB port edge at the top) to each hole centre: x across, y down. |
| `pcb_t` | Keyboard PCB thickness | Calipers at an edge (usually 1.6 mm). |
| `plate_above_pcb` | PCB top to plate top | With the plate seated on the switches: calipers from the PCB's top face to the plate's top face. |
| `standoff_h` | Base standoff height | Not measured: a design choice. Must leave room under the PCB for hot-swap sockets and pins; measure the tallest pin or socket on the PCB's underside, add 1.5 mm, and set this. |
| `pcb_usb_x` | Keyboard USB-C port position | From the PCB's centre line to the USB-C port's centre line; right is positive, seen from the front, USB edge away from you. |
| `keycap_top_h` | Tallest keycap | With keycaps fitted: plate top to the top of the tallest keycap. `keycap_clearance` must be at least this + 2.5 mm (the bezel sticks out of the lid) + 1.5 mm margin; `python -m typecase.assembly` checks it. |
| `keycap_clearance` | Keycap height | With switches and keycaps fitted: plate top to the top of the tallest keycap, plus 2 mm. |
| `battery_w`, `battery_d`, `battery_h` | Battery pack | Outline, including wrap and wires. |
| `charger_w`, `charger_d`, `charger_h` | Charger + boost module | Outline, including the USB socket. |
| `rocker_d` | Rocker switch | Diameter of the body that passes through the panel. |

## After assembly (unlock the hinges and wings)

| Name | Measure | How |
|---|---|---|
| `lid_mass_g` | Assembled lid centre with panel, Pi, HAT, bezel and back | Kitchen scale, then add 40 g for the two wings. |
| `base_mass_g` | Assembled base with keyboard, keycaps, battery | Kitchen scale. |

## Weights for the hinge torque (needed before buying hinges)

| Name | Weigh | How |
|---|---|---|
| `lid_electronics_g` | Panel, Pi Zero 2 W, driver HAT, adapter, wires | Kitchen scale. |
| `base_electronics_g` | Keyboard PCB, plate, switches, keycaps, stabilizers, battery pack, charger | Kitchen scale. |

While `lid_mass_g` and `base_mass_g` are still estimated, `python -m typecase.assembly` works the printed parts' mass out from the
model's volume (nylon, 1.01 g/cm3) and adds these. After assembly, weigh the real lid and base and mark those two measured instead.
The torque to shop for is printed there: total for both hinges, and per hinge.

## Hinge insert (from Reell's TI-C5M sales drawing, not a tape measure)

| Name | Read | Where |
|---|---|---|
| `hinge_housing_d` | Hole diameter to press the insert's housing into (the lid lug) | "Customer installation geometry" table |
| `hinge_shaft_d` | Hole for the shaft end in the base lug (or the keyed slot, for the single-fin variant) | Same table |
| `hinge_insert_len` | Overall insert length | Dimensions on the drawing |

Ask Reell (info@reell.com) for the drawing and samples of the 0.15, 0.25 and 0.30 N.m versions. The lug checks (`check_hinge`) refuse
values that leave under 1.6 mm of plastic round a bore or an insert longer than the two lugs.

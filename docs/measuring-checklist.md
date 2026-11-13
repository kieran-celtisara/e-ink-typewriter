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
| `keycap_clearance` | Keycap height | With switches and keycaps fitted: plate top to the top of the tallest keycap, plus 2 mm. |
| `battery_w`, `battery_d`, `battery_h` | Battery pack | Outline, including wrap and wires. |
| `charger_w`, `charger_d`, `charger_h` | Charger + boost module | Outline, including the USB socket. |
| `rocker_d` | Rocker switch | Diameter of the body that passes through the panel. |

## After assembly (unlock the hinges and wings)

| Name | Measure | How |
|---|---|---|
| `lid_mass_g` | Assembled lid centre with panel, Pi, HAT, bezel and back | Kitchen scale, then add 40 g for the two wings. |
| `base_mass_g` | Assembled base with keyboard, keycaps, battery | Kitchen scale. |

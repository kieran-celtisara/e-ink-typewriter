# Case STL and STEP files (DRAFT)

Generated from the Python in `case/typecase/` on 2026-12-11. Regenerate with `python -m typecase.export <part> --allow-estimated --out stl`.

**Do not send these to a print service yet.** Most dimensions are still estimated (keyboard PCB and plate, electronics, battery, hinge insert), and the
exporter refuses an unprefixed file until they are measured. The `DRAFT_` prefix marks that.

| File | Part |
|---|---|
| `DRAFT_lid_shell` | Lid: screen, Pi and driver HAT, hinge lugs |
| `DRAFT_lid_cover` | Back cover for the lid |
| `DRAFT_bezel` | Front bezel round the screen |
| `DRAFT_base_shell` | Base: keyboard tray, battery and charger bay, hinge lugs |
| `DRAFT_bay_cover` | Cover over the battery and charger bay |

Each part is printed on its own, in MJF nylon. `preview/` holds the whole case closed and open as one mesh and as pictures, for looking at only.
Units are millimetres. Y runs from the hinge (rear) edge to the front.

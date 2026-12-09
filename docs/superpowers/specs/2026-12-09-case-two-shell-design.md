# Case redesign: two shells for an online nylon print

Date: 2026-12-09. Status: Phases 1-3 built except the hinge carriers and cable barrel, which wait for a chosen and measured hinge.
Supersedes the Ender 3, three-piece-lid and two-half-base decisions in `2026-11-13-case-design.md`. Everything else in that
spec (clamshell, parts list, power, anti-goals) still stands.

## Decisions (Kieran, 2026-12-09)
- No printer: parts are ordered from an online service in **nylon MJF/SLS (PA12)**.
- **Prototype first**: functional and plain, cheapest print, easy to revise.
- **Two shells**: one lid shell and one base shell, each 291.8 x 160 mm, instead of a three-piece lid and two-half base.
- **60% keyboard.** Originally the DZ60RGB V2 + Plate-B; changed on 2026-12-09 to the MK61 hot-swap PCB (61 keys, no arrows) with a new plate. The CAD still assumes a GH60-size board (285 x 94.6 mm) until the real one is measured.

## What changed and why
- The 220 mm Ender bed was the only reason for the split pieces. Services list about 370 x 276 x 360 mm for PA12 (JLC3DP),
  and other pages 256 x 340 x 360 mm; `typecase/bed.py` uses a conservative 330 x 246 x 330 mm usable volume. Check the chosen
  service's limit at quote time. The Ender profile is kept for printing test coupons at home.
- Depth went from 150 to 160 mm so the rear bay (56 mm deep) clears the hinge lands, battery and charger.
- The lid is one full-width shell: the proven lid centre features (bezel, ribbon slot, adapter platform, HAT standoffs,
  back-cover posts, hinge lands, button hole) are built into it, with the screen still centred. The back cover is full width
  with extra posts between the corners.
- The base is one open tray: keyboard PCB on six M2 standoffs at the GH60 hole positions (USB edge toward the hinge), a
  divider with a window for the keyboard USB plug, a rear bay with a battery pocket (+X side) and a charger pocket against
  the left wall with a charge-port slot, a rocker switch hole in the right wall, a cable notch for the hinge barrel, and
  hinge lands in the rear corners with insert holes pressed in from the underside.
- Nylon rules used: walls 2.4 mm (2-3 mm recommended), 0.5 mm clearance round pocketed parts, rib walls 1.6 mm.

## Phase 3 (built 2026-12-09)
- Outer edges: floor edge fillet 1.5 mm, rim chamfer 0.6 mm, applied to the plain block before any cut.
- Bay cover (`shells.bay_cover`): 2.4 mm plate on ledges and four M3 posts, countersunk screws, flush with the rim, corners left
  open for the hinge lands, a gap in the rear ledge for the hinge cable.
- `typecase/assembly.py`: masses from the model, closed keycap gap, tip margin when open, hinge torque. First results: lid about
  416 g, base about 986 g, closed gap 1.5 mm, tip margin 36 mm at 135 degrees, hinge torque about 4 kgf.cm total (2 each).
- `keycap_clearance` raised from 22 to 24 mm: the bezel is 2.5 mm proud of the lid front and would have touched 20 mm keycaps.
  Closed case is now about 67 mm thick.
- Total printed volume about 594 cm3 (about 600 g of nylon): lid shell 197, lid cover 93, bezel 23, base 247, bay cover 35.

## Hinge choice (2026-12-09, from datasheet pages read that day)
Need: about 4 kgf.cm total (2.0 each for two hinges, 0.2 N.m each) from `python -m typecase.assembly`, holding at any angle up to 135 degrees.
- **Pick: Reell TI-C5M-0.25-01**, two of them (0.25 N.m = 2.55 kgf.cm each, 5.1 total, 28% over the 4.0 needed). Fixed torque, 360 degree rotation,
  5 mm housing, 3.2 g, mounts by press fit (knurled shaft on the -01 variant), so it goes straight into printed nylon knuckles with no leaf hinge.
  Also request the 0.15 and 0.30 N.m variants as samples to tune. Above about 0.37 N.m each the base would lift when the lid is opened by hand
  (base weighs about 986 g, about 7.9 kgf.cm of resistance), so do not go stiffer.
- **Not chosen:** Sugatsune HG-TB7L (7.1 kgf.cm each, 3.5x too stiff, USD 30.80 at sugatsune.com; the lowest-torque model on the pages read);
  TB20L and TA45HR (20 and 46 kgf.cm); Reell PHA-0.28 (0.28 N.m, quote only, mounts with M2.5 screws, a decent second choice).
- **Unchecked:** LEECO QM7B/QM7C (listing says 0.2 to 1.1 N.m, 7 mm thick, M2.5 or M3 mounting, but dimensions and availability could not be read) and
  PINET 72-1-4136 (30 x 35 x 3 mm, torque not stated). Their DirectIndustry pages returned 403.
- **Open risks:** Reell lists "Request a Quote" and "Request a Sample" only, no price or distributor, so an individual may not be able to buy it.
  The insert's length and the hole geometry for pressing it in were not found (the sales drawing link tried returned 404; download "TI-C5M sales drawing"
  from reell.com or email Reell). Torque tolerance is not stated. Do not model the knuckles until the drawing is in hand.
- **Fallback if Reell will not supply it:** printed knuckles with an M3 axle and wave-spring washers under a screw, so friction can be tuned by hand
  (nylon on nylon, prototype grade). No purchased hinge needed, so it can go in the same print order.
- **Effect on the design (modelled, `typecase/shells.py` knuckles, `tests/test_hinge.py`):** printed knuckles on one shared axis replace the leaf
  hinge and bolt-on carriers. The axis is 7 mm behind the rear face, level with the seam plane, so the lid's rear corner swings clear for the whole
  opening (swept at 0, 5, 45, 90 and 135 degrees, no contact with the base or the bay cover). Each side has a base lug (3 mm shaft bore, nearest the
  centre) and a lid lug (5 mm housing bore, outer) 0.5 mm apart, 9 mm thick, radius 6, joined to the rear wall by a 12 mm web and a 5 mm root pad.
  The old bolt-on lands, their inserts and the rear-wall openings are gone, so the 22 mm height mismatch no longer applies.
  The bay top and divider now stop 3.5 mm below the rim, because the bezel sticks into that space when the lid is shut (1 mm gap checked).
  Cable path: low notch in the lid's rear wall and a high notch in the base's, both next to the axis. A separate hollow barrel was not needed.
  Balance with the axis moved back: both hinges about 4.3 kgf.cm total (2.2 each, against 2.55 from the Reell insert), base about 962 g.
- **Placeholders (estimated, block export):** `hinge_housing_d` 5.0, `hinge_shaft_d` 3.0, `hinge_insert_len` 14.0. Replace from Reell's sales drawing
  before ordering a print; the lug radius, bore wall and length checks in `check_hinge` will then say whether the lugs still work.

## Still to do
- **Hinge carriers and cable barrel**, once a hinge is chosen and measured. Mechanical catch found while checking: the base land top is
  12 mm below the rim, and the lid land top is 10.4 mm above the lid front face, so closed they are about 22 mm apart in height and no
  hinge leaf can touch both. The lands need to move toward the seam plane (thin pads, top within a few mm of the rim on the base and
  within a few mm of the front face on the lid) or the carriers must wrap round behind the rear wall. Decide with the real hinge.
- Cost lever: the lid cover is a 93 cm3 flat plate and each shell floor is 2.4 mm over 292 x 160 mm. Nylon prints are usually priced by
  volume, so thinning these (cover 1.6 mm, floors 2.0 mm with ribs) is the first thing to try if quotes are high.
- Replace every "estimated" value by measuring the real parts. **Do not order a print before the PCB, plate, battery,
  charger and Pi stack are measured**: nylon prints cannot be redone at home.
- Remove the superseded lid centre, wings and old coupons from the export list once the shells are accepted.

## Known caveats
- All PCB hole and USB positions are GH60 estimates from memory; no published coordinates for the DZ60RGB V2 were found.
- Charger and battery sizes are placeholders; the bay layout check (`shells.check_base_layout`) refuses sizes that do not fit.

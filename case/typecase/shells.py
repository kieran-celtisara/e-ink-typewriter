"""Two-shell case for a nylon (MJF/SLS) print service: one lid shell, one base shell.

Both shells share the same outline so the lid closes flat onto the base walls.

Coordinates (both shells): X is left-right with 0 on the centre line, Y runs from the
hinge edge (0) to the front edge (depth), Z=0 is the outside face of the floor.
  * Lid shell: Z=0 is the front face (the screen side); the shell opens toward +Z.
  * Base shell: Z=0 is the underside; the shell opens toward +Z (the keyboard side).
With a print service the orientation is theirs to choose; nothing here needs supports.

Lid shell: the existing lid centre piece features (bezel pocket and screws, ribbon slot,
adapter platform, HAT standoffs, back-cover posts, hinge zones, button hole) built into
a full-width shell, so the proven layout carries over with the screen still centred.

Base shell: keyboard tray at the front (PCB on M2 standoffs), a divider, and a rear bay
with pockets for the battery and the charger module, a rocker switch hole, a charge-port
slot, the keyboard's USB window in the divider, a cable notch for the hinge barrel, and
hinge zones in the rear corners, and ledges and posts for the bay cover. The cover is its own part.
Hinge carriers and the cable barrel wait for a chosen, measured hinge.
"""

from __future__ import annotations

import cadquery as cq

from . import bezel, joints, lid_back, lid_centre
from .joints import box, cyl
from .params import Params

# --- base shell layout (design choices; sizes of the parts come from measurements.toml) ---
RIB_T, RIB_H = 1.6, 8.0          # low walls that hold the battery and charger in place
POCKET_GAP = 0.5                 # clearance each side of a pocketed part
BATTERY_CX = 75.0                # battery pocket centre line, +X side of the bay
USB_CUT_W, USB_CUT_H = 16.0, 10.0   # keyboard USB window in the divider (height above PCB top)
CHARGE_PORT_W = 14.0             # slot in the side wall for the charger's USB socket
CABLE_NOTCH_W, CABLE_NOTCH_H = 12.0, 8.0   # rear-wall notch for the hinge cable barrel
HINGE_AXIS_BACK = 7.0            # hinge axis sits this far behind the rear face, level with the seam plane
LUG_R = 6.0                      # radius of a knuckle lug round the axis (must stay under HINGE_AXIS_BACK)
LUG_T = 9.0                      # thickness of one lug along the axis
LUG_GAP = 0.5                    # axial gap between the base lug and the lid lug
LUG_START = 3.0                  # first lug starts this far in from the hinge zone's inner edge
WEB_H = 12.0                     # height of the web that joins a lug to the shell's rear wall
WEB_FUSE = 1.2                   # how far the web sinks into the rear wall
PAD_D = 5.0                      # depth of the root pad inside the shell behind each lug pair
MIN_LUG_WALL = 1.6               # least plastic round an insert bore
MIN_GAP = 1.0                    # least gap allowed between pockets, hinge zones and holes
FLOOR_FILLET = 1.5               # rounds the outer floor edge (the lid's front face edge, the base underside)
RIM_CHAMFER = 0.6                # small chamfer on the outer top edge of the walls
BEZEL_CLEARANCE = 1.0            # bay top sits this far below the bezel's front when the lid is shut
COVER_CLEARANCE = 0.4            # gap round the bay cover (MJF assembly clearance 0.4 mm)
LEDGE_W, LEDGE_H = 2.0, 2.0      # ledge the bay cover rests on, along the walls and the divider
COVER_POST_XS = (-60.0, 25.0)    # bay cover screw posts: x positions, front and rear row


def outer_w(p: Params) -> float:
    """Shell width: keyboard PCB, a gap each side, and a wall each side."""
    return p["pcb_w"] + 2 * (p["pcb_side_gap"] + p["wall"])


def outer_d(p: Params) -> float:
    """Front-to-back size, shared by lid and base (the existing lid_depth)."""
    return p["lid_depth"]


def lid_h(p: Params) -> float:
    """Front plate, standoffs, then the Pi + driver HAT stack."""
    return lid_centre.height(p)


def plate_top_h(p: Params) -> float:
    """Base underside to the top of the keyboard plate."""
    return p["wall"] + p["standoff_h"] + p["pcb_t"] + p["plate_above_pcb"]


def base_h(p: Params) -> float:
    """Underside to plate top, plus the clearance the keycaps need under the lid."""
    return plate_top_h(p) + p["keycap_clearance"]


def tray_y0(p: Params) -> float:
    """Y of the keyboard tray's rear edge (its front edge is the inside of the front wall)."""
    return outer_d(p) - p["wall"] - 2 * p["pcb_side_gap"] - p["pcb_d"]


def bay_y(p: Params) -> tuple[float, float]:
    """Rear bay from the rear wall's inside face to the divider's rear face."""
    return (p["wall"], tray_y0(p) - p["divider_t"])


def bay_depth(p: Params) -> float:
    y0, y1 = bay_y(p)
    return y1 - y0


def inner_half(p: Params) -> float:
    return outer_w(p) / 2 - p["wall"]


def _rounded_box(
    p: Params,
    height: float,
    floor_fillet: float = FLOOR_FILLET,
    rim_chamfer: float = RIM_CHAMFER,
) -> cq.Workplane:
    """The outer form: rounded vertical corners (largest radius), then the floor edge, then
    the top edge. Edge finishing goes on the plain block, before any cut or boss."""
    body = (
        cq.Workplane("XY")
        .box(outer_w(p), outer_d(p), height, centered=(True, False, False))
        .edges("|Z")
        .fillet(p["shell_corner_r"])
    )
    if floor_fillet:
        body = body.faces("<Z").edges().fillet(floor_fillet)
    if rim_chamfer:
        body = body.faces(">Z").edges().chamfer(rim_chamfer)
    return body


def _shell(p: Params, height: float) -> cq.Workplane:
    """A rounded-corner box, open at the top, with floor and walls of `wall` thickness."""
    w, d, t, r = outer_w(p), outer_d(p), p["wall"], p["shell_corner_r"]
    inside = (
        cq.Workplane("XY")
        .workplane(offset=t)
        .box(w - 2 * t, d - 2 * t, height, centered=(True, False, False))
        .translate((0, t, 0))
        .edges("|Z")
        .fillet(max(0.1, r - t))
    )
    return _rounded_box(p, height).cut(inside)


# ---------------------------------------------------------------- lid

def _wide(p: Params) -> Params:
    """A copy of the parameters in which the lid centre body is as wide as the shell."""
    return p.with_values(lid_centre_w=outer_w(p) + 2 * joints.LAP_OVERLAP)


def lid_shell(p: Params) -> cq.Workplane:
    q = _wide(p)
    part = lid_centre.build(q, shell=_shell(q, lid_h(q)))
    part = part.union(knuckles(q, "lid"))
    p.absorb_used(q)
    return part


def lid_cover(p: Params) -> cq.Workplane:
    """Back cover for the full-width lid, trimmed to the shell's rounded corners."""
    q = _wide(p)
    cover = lid_back.build(q)
    p.absorb_used(q)
    return cover.intersect(_rounded_box(q, lid_back.T, floor_fillet=0))


# ---------------------------------------------------------------- base

def pcb_to_base(p: Params, x: float, y: float) -> tuple[float, float]:
    """A point measured on the PCB (from its top-left corner, USB edge at the top) in
    base coordinates. The PCB's USB edge faces the hinge."""
    return (-p["pcb_w"] / 2 + x, tray_y0(p) + p["pcb_side_gap"] + y)


def pcb_standoff_xy(p: Params) -> list[tuple[float, float]]:
    return [
        pcb_to_base(p, p[f"pcb_hole_{i}_x"], p[f"pcb_hole_{i}_y"]) for i in range(1, 7)
    ]


def hinge_zone_xy(p: Params, side: int) -> tuple[float, float, float, float]:
    """Footprint of the rear corner reserved for one hinge's knuckles and their root pads.
    Pockets, the bay cover and the lid's layout check keep clear of it."""
    outer = inner_half(p)
    xa, xb = sorted((side * outer, side * (outer - lid_centre.LAND_W)))
    return (xa, p["wall"], xb, p["wall"] + lid_centre.LAND_D)


# ---- hinge knuckles: a base lug and a lid lug side by side on one axis behind the rear wall,
# ---- joined by a Reell friction insert (housing pressed into the lid lug, shaft into the base lug)

def lug_x(p: Params, side: int) -> dict[str, tuple[float, float]]:
    """X range of the base lug (nearer the centre) and the lid lug (outer), for one side."""
    x0, _, x1, _ = hinge_zone_xy(p, side)
    start = min(abs(x0), abs(x1)) + LUG_START
    base = (start, start + LUG_T)
    lid = (base[1] + LUG_GAP, base[1] + LUG_GAP + LUG_T)
    return {k: tuple(sorted((side * a, side * b))) for k, (a, b) in (("base", base), ("lid", lid))}


def hinge_axis(p: Params) -> tuple[float, float]:
    """(y, z) of the hinge axis in base coordinates: behind the rear face, level with the rim."""
    return (-HINGE_AXIS_BACK, base_h(p))


def check_hinge(p: Params) -> None:
    """Refuse knuckles that would collide as the lid swings, or leave too little plastic."""
    problems = []
    if HINGE_AXIS_BACK - LUG_R < MIN_GAP:
        problems.append(f"lug radius {LUG_R} leaves under {MIN_GAP} mm to the lid's rear corner as it swings")
    for name in ("hinge_housing_d", "hinge_shaft_d"):
        if LUG_R - p[name] / 2 < MIN_LUG_WALL:
            problems.append(f"{name} leaves under {MIN_LUG_WALL} mm of plastic round the bore")
    if p["hinge_shaft_d"] >= p["hinge_housing_d"]:
        problems.append("the shaft hole is not smaller than the housing hole")
    if p["hinge_insert_len"] > 2 * LUG_T + LUG_GAP - 1.0:
        problems.append("the insert is too long for the two lugs")
    reach = outer_w(p) / 2 - p["shell_corner_r"] - 1.0
    for side in (-1, 1):
        for rng in lug_x(p, side).values():
            if max(abs(rng[0]), abs(rng[1])) > reach:
                problems.append("a lug runs into the shell's rounded corner")
    if problems:
        raise ValueError("hinge does not work: " + "; ".join(problems))


def _lug(x0: float, x1: float, z_axis: float, web_z0: float, web_z1: float, bore_d: float) -> cq.Workplane:
    """A lug: a disc round the axis joined by a web to the rear wall, with the insert bore."""
    ya = -HINGE_AXIS_BACK
    ear = cq.Workplane("YZ").circle(LUG_R).extrude(x1 - x0).translate((x0, ya, z_axis))
    lug = ear.union(box(x0, ya, web_z0, x1, WEB_FUSE, web_z1))
    bore = cq.Workplane("YZ").circle(bore_d / 2).extrude(x1 - x0 + 2).translate((x0 - 1, ya, z_axis))
    return lug.cut(bore)


def _pad(x0: float, x1: float, z0: float, z1: float, wall: float) -> cq.Workplane:
    """Extra thickness inside the shell behind a lug pair, so the lugs do not hang off a 2.4 mm wall."""
    return box(x0, wall - 0.05, z0, x1, wall + PAD_D, z1)


def knuckles(p: Params, which: str) -> cq.Workplane:
    """Both sides' lugs and root pads for the "lid" or the "base" shell, in that shell's own
    coordinates (lid: Z=0 at the front face; base: Z=0 at the underside)."""
    check_hinge(p)
    wall = p["wall"]
    out = None
    for side in (-1, 1):
        x0, x1 = lug_x(p, side)[which]
        if which == "lid":
            z_axis, w0, w1, bore = 0.0, 0.0, WEB_H, p["hinge_housing_d"]
        else:
            z_axis = base_h(p)
            w0, w1, bore = z_axis - WEB_H, z_axis, p["hinge_shaft_d"]
        piece = _lug(x0, x1, z_axis, w0, w1, bore)
        both = lug_x(p, side)
        pad = _pad(min(r[0] for r in both.values()), max(r[1] for r in both.values()), w0, w1, wall)
        piece = piece.union(pad)
        out = piece if out is None else out.union(piece)
    return out


def battery_pocket_xy(p: Params) -> tuple[float, float, float, float]:
    """Inside of the battery pocket (clear space for the pack)."""
    y0, y1 = bay_y(p)
    cy, g = (y0 + y1) / 2, POCKET_GAP
    hw, hd = p["battery_w"] / 2 + g, p["battery_d"] / 2 + g
    return (BATTERY_CX - hw, cy - hd, BATTERY_CX + hw, cy + hd)


def charger_pocket_xy(p: Params) -> tuple[float, float, float, float]:
    """Inside of the charger pocket: its USB socket end rests against the left wall, and
    it sits in front of the left hinge zone."""
    g = POCKET_GAP
    x0 = -inner_half(p)
    y0 = p["wall"] + lid_centre.LAND_D + MIN_GAP + RIB_T
    return (x0, y0, x0 + p["charger_w"] + g, y0 + p["charger_d"] + 2 * g)


def rocker_xy(p: Params) -> tuple[float, float]:
    """Centre (y, z) of the rocker switch hole in the right wall, in front of the right hinge zone."""
    _, y1 = bay_y(p)
    y0 = p["wall"] + lid_centre.LAND_D + MIN_GAP
    return ((y0 + y1) / 2, base_h(p) / 2)


def bay_top_z(p: Params) -> float:
    """Height of the divider and of the bay cover's top face. Below the rim by the bezel's
    thickness plus a gap, because the bezel sticks out of the lid front into this space."""
    return base_h(p) - bezel.thickness(p) - BEZEL_CLEARANCE


def cover_seat_z(p: Params) -> float:
    """Height of the ledges and post tops; the cover sits here and ends flush with the divider."""
    return bay_top_z(p) - p["wall"]


def cover_post_xy(p: Params) -> list[tuple[float, float]]:
    """Two screw posts against the rear wall and two against the divider."""
    y0, y1 = bay_y(p)
    inset = joints.boss_od(p, "m3") / 2 - lid_centre.POST_FUSE   # sunk into the wall so it fuses
    return [(x, y0 + inset) for x in COVER_POST_XS] + [(x, y1 - inset) for x in COVER_POST_XS]


def cover_outline_xy(p: Params) -> tuple[float, float, float, float]:
    y0, y1 = bay_y(p)
    half, c = inner_half(p), COVER_CLEARANCE
    return (-half + c, y0 + c, half - c, y1 - c)


def cover_notch_xy(p: Params, side: int) -> tuple[float, float, float, float]:
    """Corner the cover leaves open so the hinge zone stays reachable from above."""
    x0, y0, x1, y1 = hinge_zone_xy(p, side)
    half = inner_half(p)
    inner = x1 if side < 0 else x0               # the zone's edge nearest the centre line
    xa, xb = sorted((inner - side * MIN_GAP, side * (half + 1)))
    return (xa, y0 - 1.0, xb, y1 + MIN_GAP)


def _ring(rect: tuple[float, float, float, float], z0: float, z1: float) -> cq.Workplane:
    x0, y0, x1, y1 = rect
    outer = box(x0 - RIB_T, y0 - RIB_T, z0, x1 + RIB_T, y1 + RIB_T, z1)
    return outer.cut(box(x0, y0, z0 - 1, x1, y1, z1 + 1))


def check_base_layout(p: Params) -> None:
    """Refuse a bay layout where parts would run into each other, the walls or the hinge zones."""
    y0, y1 = bay_y(p)
    half = inner_half(p)
    lands = [hinge_zone_xy(p, s) for s in (-1, 1)]
    batt, chg = battery_pocket_xy(p), charger_pocket_xy(p)
    ry, rz = rocker_xy(p)
    rocker = (half - 1.0, ry - p["rocker_d"] / 2, half, ry + p["rocker_d"] / 2)
    problems = []
    for name, r in (("battery pocket", batt), ("charger pocket", chg)):
        if r[0] - RIB_T < -half - RIB_T or r[2] + RIB_T > half or r[1] - RIB_T < y0 or r[3] + RIB_T > y1:
            problems.append(f"{name} does not fit in the rear bay")
        for i, land in enumerate(lands):
            if lid_centre._rect_gap(r, land) < MIN_GAP:
                problems.append(f"{name} is within {MIN_GAP} mm of hinge zone {i + 1}")
    if lid_centre._rect_gap(batt, chg) < MIN_GAP + 2 * RIB_T:
        problems.append("battery and charger pockets are too close")
    for i, land in enumerate(lands):
        if lid_centre._rect_gap(rocker, land) < MIN_GAP:
            problems.append(f"rocker hole is within {MIN_GAP} mm of hinge zone {i + 1}")
    if ry + p["rocker_d"] / 2 > y1 - MIN_GAP:
        problems.append("rocker hole does not fit the rear bay")
    if rz - p["rocker_d"] / 2 < p["wall"] + MIN_GAP or rz + p["rocker_d"] / 2 > base_h(p) - MIN_GAP:
        problems.append("rocker hole does not fit the wall height")
    r_post = joints.boss_od(p, "m3") / 2
    for x, y in cover_post_xy(p):
        for name, rect in (("battery", batt), ("charger", chg)):
            ring = (rect[0] - RIB_T, rect[1] - RIB_T, rect[2] + RIB_T, rect[3] + RIB_T)
            if lid_centre._circle_gap(ring, x, y, r_post) < MIN_GAP:
                problems.append(f"a cover post at ({x:.0f}, {y:.0f}) is within {MIN_GAP} mm of the {name} pocket")
        if abs(x) < CABLE_NOTCH_W / 2 + r_post + MIN_GAP:
            problems.append(f"a cover post at ({x:.0f}, {y:.0f}) blocks the cable notch")
    if p["wall"] + max(p["battery_h"], p["charger_h"]) > base_h(p) - p["wall"] - 3.0:
        problems.append("battery or charger is too tall for the base")
    if problems:
        raise ValueError("base layout does not work: " + "; ".join(problems))


def base_shell(p: Params) -> cq.Workplane:
    check_base_layout(p)
    t, top, half = p["wall"], base_h(p), inner_half(p)
    part = _shell(p, top)
    ty = tray_y0(p)
    part = part.union(box(-half, ty - p["divider_t"], 0, half, ty, bay_top_z(p)))   # divider

    for x, y in pcb_standoff_xy(p):                                            # PCB standoffs
        part = part.union(joints.insert_boss(p, "m2", p["standoff_h"]).translate((x, y, t)))

    part = part.union(_ring(battery_pocket_xy(p), t, t + RIB_H))               # pockets
    part = part.union(_ring(charger_pocket_xy(p), t, t + RIB_H))

    seat = cover_seat_z(p)                                                     # bay cover supports
    for x, y in cover_post_xy(p):
        part = part.union(joints.insert_boss(p, "m3", seat - t).translate((x, y, t)))
    by0, by1 = bay_y(p)
    notch_x = [cover_notch_xy(p, side) for side in (-1, 1)]
    rear_x0, rear_x1 = notch_x[0][2], notch_x[1][0]        # cover's rear edge runs between the notches
    ledges = [
        box(-half, by1 - LEDGE_W, seat - LEDGE_H, half, by1 + 0.05, seat),                    # divider
        box(rear_x0, by0 - 0.05, seat - LEDGE_H, -CABLE_NOTCH_W / 2, by0 + LEDGE_W, seat),    # rear wall,
        box(CABLE_NOTCH_W / 2, by0 - 0.05, seat - LEDGE_H, rear_x1, by0 + LEDGE_W, seat),     # gap for cable
    ]
    for side in (-1, 1):                                                       # side walls, past the hinge zones
        ly = notch_x[0][3]
        xa, xb = sorted((side * (half + 0.05), side * (half - LEDGE_W)))
        ledges.append(box(xa, ly, seat - LEDGE_H, xb, by1, seat))
    for ledge in ledges:
        part = part.union(ledge)

    # --- cuts ---
    m3_depth = joints.insert_hole_depth(p, "m3")
    for x, y in cover_post_xy(p):
        part = part.cut(cyl(joints.insert_d(p, "m3"), seat - m3_depth, seat + 1, x, y))

    usb_z0 = t + p["standoff_h"]                     # keyboard USB window through the divider
    ux = p["pcb_usb_x"]
    part = part.cut(box(ux - USB_CUT_W / 2, ty - p["divider_t"] - 1, usb_z0,
                        ux + USB_CUT_W / 2, ty + 1, usb_z0 + p["pcb_t"] + USB_CUT_H))

    cx0, cy0, _, cy1 = charger_pocket_xy(p)          # charge port slot in the left wall
    yc = (cy0 + cy1) / 2
    part = part.cut(box(-outer_w(p) / 2 - 1, yc - CHARGE_PORT_W / 2, t,
                        -half + 0.5, yc + CHARGE_PORT_W / 2, t + p["charger_h"] + 1))

    ry, rz = rocker_xy(p)                            # rocker switch hole in the right wall
    rocker = cq.Workplane("YZ").circle(p["rocker_d"] / 2).extrude(t + 2).translate((half - 1, ry, rz))
    part = part.cut(rocker)

    part = part.cut(box(-CABLE_NOTCH_W / 2, -1, top - CABLE_NOTCH_H,        # hinge cable notch
                        CABLE_NOTCH_W / 2, t + 0.01, top + 1))
    return part.union(knuckles(p, "base"))                                     # after the cuts: a bore must stay a bore


def bay_cover(p: Params) -> cq.Workplane:
    """Flat cover over the battery and charger, printed lying down (top face up).

    Its top ends flush with the divider (below the rim, clear of the bezel) when seated on the ledges at `cover_seat_z`; countersunk
    M3 screws go into the four posts. The rear corners are left open for the hinge zones.
    """
    t = p["wall"]
    x0, y0, x1, y1 = cover_outline_xy(p)
    cover = box(x0, y0, 0, x1, y1, t)
    for side in (-1, 1):
        nx0, ny0, nx1, ny1 = cover_notch_xy(p, side)
        cover = cover.cut(box(nx0, ny0, -1, nx1, ny1, t + 1))
    for x, y in cover_post_xy(p):
        cover = cover.cut(cyl(joints.screw_clearance_d("m3"), -1, t + 1, x, y))
        cone = (
            cq.Workplane("XY").circle(bezel.CSK_D / 2)
            .workplane(offset=bezel.CSK_DEPTH).circle(joints.screw_clearance_d("m3") / 2)
            .loft().translate((x, y, t - bezel.CSK_DEPTH))
        )
        cover = cover.cut(cone.translate((0, 0, 0)))
    return cover

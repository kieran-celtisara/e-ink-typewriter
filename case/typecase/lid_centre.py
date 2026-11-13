"""Lid centre piece: the flat plate the panel rests on, with the electronics bay behind it.

Coordinates (also the print orientation): X is left-right with 0 on the centre line,
Y runs from the hinge edge (0) to the top of the lid, and Z=0 is the front face, which
lies on the print bed. The panel sits in front of this piece (Z < 0) inside the bezel;
the bay for the adapter, driver HAT and Pi rises behind it (Z > 0).
"""

from __future__ import annotations

import cadquery as cq

from . import joints
from .joints import box, cyl
from .params import Params

LAP_T = 8.0              # thickness of the seam rib shared with the wings
BEZEL_BORDER = 15.0      # bezel width outside the panel pocket
LAND_W, LAND_D, LAND_H = 30.0, 20.0, 8.0   # hinge mounting land
LAND_GRID = (20.0, 10.0)                    # insert grid on each land
HAT_BOSS_H = 6.0
HAT_CENTRE_Y = 95.0
ADAPTER_Y0 = 22.0
ADAPTER_RIM_T, ADAPTER_RIM_H = 1.6, 2.0
RIBBON_SLOT_Y = (10.0, 18.0)
WIRE_NOTCH_W, WIRE_NOTCH_H = 12.0, 6.0
BUTTON_X = 60.0


def DEPTH(p: Params) -> float:
    """Front-to-back size of the lid, shared with the wings and the base."""
    return p["lid_depth"]


def body_w(p: Params) -> float:
    """Width of the bay body, without the seam tongues."""
    return p["lid_centre_w"] - 2 * joints.LAP_OVERLAP


def height(p: Params) -> float:
    return p["wall"] + p["stack_h"]


def panel_pocket_box(p: Params) -> tuple[float, float, float, float, float, float]:
    """The panel's own volume as (x0, y0, z0, x1, y1, z1), resting on the front face."""
    y0 = (DEPTH(p) - p["panel_h"]) / 2
    return (-p["panel_w"] / 2, y0, -p["panel_t"], p["panel_w"] / 2, y0 + p["panel_h"], 0.0)


def pocket_xy(p: Params) -> tuple[float, float, float, float]:
    x0, y0, _, x1, y1, _ = panel_pocket_box(p)
    g = p["panel_gap"]
    return (x0 - g, y0 - g, x1 + g, y1 + g)


def bezel_outline_xy(p: Params) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = pocket_xy(p)
    b = BEZEL_BORDER
    return (x0 - b, y0 - b, x1 + b, y1 + b)


def bezel_screw_xy(p: Params) -> list[tuple[float, float]]:
    """Six bezel screws, all in the border outside the panel."""
    x0, y0, x1, y1 = pocket_xy(p)
    off = BEZEL_BORDER / 2
    side = x1 + off
    low, mid, high = y0 - off, (y0 + y1) / 2, y1 + off
    return [(-side, high), (side, high), (-side, mid), (side, mid), (-45.0, low), (45.0, low)]


def ribbon_slot_xy(p: Params) -> tuple[float, float, float, float]:
    half = (p["ribbon_w"] + 4) / 2
    cx = p["ribbon_offset_x"]
    return (cx - half, RIBBON_SLOT_Y[0], cx + half, RIBBON_SLOT_Y[1])


def back_screw_xy(p: Params) -> list[tuple[float, float]]:
    inset = joints.boss_od(p, "m3") / 2
    side = body_w(p) / 2 - p["wall"] - inset
    top = DEPTH(p) - p["wall"] - inset
    return [(-side, top), (side, top), (-40.0, p["wall"] + inset), (40.0, p["wall"] + inset)]


def land_xy(p: Params, side: int) -> tuple[float, float, float, float]:
    """Hinge land footprint for side -1 (left) or +1 (right)."""
    outer = body_w(p) / 2 - p["wall"]
    xa, xb = sorted((side * outer, side * (outer - LAND_W)))
    return (xa, p["wall"], xb, p["wall"] + LAND_D)


def land_insert_xy(p: Params, side: int) -> list[tuple[float, float]]:
    x0, y0, x1, y1 = land_xy(p, side)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    gx, gy = LAND_GRID[0] / 2, LAND_GRID[1] / 2
    return [(cx + sx * gx, cy + sy * gy) for sx in (-1, 1) for sy in (-1, 1)]


def hat_boss_xy(p: Params) -> list[tuple[float, float]]:
    dx, dy = p["hat_hole_dx"] / 2, p["hat_hole_dy"] / 2
    return [(sx * dx, HAT_CENTRE_Y + sy * dy) for sx in (-1, 1) for sy in (-1, 1)]


def build(p: Params) -> cq.Workplane:
    w, d, t, top = body_w(p) / 2, DEPTH(p), p["wall"], height(p)
    m3_depth = joints.insert_hole_depth(p, "m3")
    bezel_boss_top = t + m3_depth

    # --- material ---
    part = box(-w, 0, 0, w, d, t)                                   # front plate
    for x0, x1 in ((-w, -w + t), (w - t, w)):                       # side walls
        part = part.union(box(x0, 0, 0, x1, d, top))
    for y0, y1 in ((0, t), (d - t, d)):                             # hinge-edge and top walls
        part = part.union(box(-w, y0, 0, w, y1, top))

    tongue, _ = joints.lap_pair(p, d, LAP_T)                        # seam tongues, both sides
    seam_x = w + joints.LAP_OVERLAP / 2
    part = part.union(tongue.translate((seam_x, 0, 0)))
    part = part.union(tongue.mirror("YZ").translate((-seam_x, 0, 0)))

    for side in (-1, 1):                                            # hinge lands
        x0, y0, x1, y1 = land_xy(p, side)
        part = part.union(box(x0, y0, 0, x1, y1, t + LAND_H))

    od3 = joints.boss_od(p, "m3")
    for x, y in bezel_screw_xy(p):                                  # bezel screw bosses
        part = part.union(cyl(od3, 0, bezel_boss_top, x, y))
    for x, y in back_screw_xy(p):                                   # back cover posts
        part = part.union(cyl(od3, 0, top, x, y))
    for x, y in hat_boss_xy(p):                                     # HAT / Pi standoffs
        part = part.union(joints.insert_boss(p, "m2", HAT_BOSS_H).translate((x, y, t)))

    ax = p["ribbon_offset_x"]                                       # adapter board rim, open
    aw, ad, r = p["adapter_w"] / 2 + 0.3, p["adapter_d"] + 0.6, ADAPTER_RIM_T  # toward the slot
    rim = box(ax - aw - r, ADAPTER_Y0, t, ax + aw + r, ADAPTER_Y0 + ad + r, t + ADAPTER_RIM_H)
    rim = rim.cut(box(ax - aw, ADAPTER_Y0 - 1, t, ax + aw, ADAPTER_Y0 + ad, t + ADAPTER_RIM_H + 1))
    part = part.union(rim)

    # --- holes ---
    for x, y in bezel_screw_xy(p):          # screw enters from the front, insert sits behind
        part = part.cut(cyl(joints.screw_clearance_d("m3"), -1, t, x, y))
        part = part.cut(cyl(joints.insert_d(p, "m3"), t, bezel_boss_top + 1, x, y))
    for x, y in back_screw_xy(p):
        part = part.cut(cyl(joints.insert_d(p, "m3"), top - m3_depth, top + 1, x, y))
    for side in (-1, 1):
        land_top = t + LAND_H
        for x, y in land_insert_xy(p, side):
            part = part.cut(cyl(joints.insert_d(p, "m3"), land_top - m3_depth, land_top + 1, x, y))
        x0, _, x1, _ = land_xy(p, side)     # opening in the hinge-edge wall for the carrier
        part = part.cut(box(x0, -1, land_top, x1, t + 0.01, top + 1))

    sx0, sy0, sx1, sy1 = ribbon_slot_xy(p)
    part = part.cut(box(sx0, sy0, -1, sx1, sy1, t + 1))
    part = part.cut(box(-WIRE_NOTCH_W / 2, -1, top - WIRE_NOTCH_H, WIRE_NOTCH_W / 2, t + 0.01, top + 1))
    button = (
        cq.Workplane("XZ").circle(p["button_d"] / 2).extrude(-(t + 2))
        .translate((BUTTON_X, d - t - 1, t + p["stack_h"] / 2))
    )
    return part.cut(button)

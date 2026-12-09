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
ADAPTER_PLATFORM_H = 8.0  # lifts the adapter so the ribbon loops round a gentle bend
ADAPTER_RIM_T, ADAPTER_RIM_H = 1.6, 2.0
MIN_RIBBON_RADIUS = 5.0
CLEARANCE = 1.0          # least gap allowed between features that must not merge
CLAMP_W, CLAMP_T = 8.0, 2.4
WIRE_NOTCH_W, WIRE_NOTCH_H = 12.0, 6.0
BUTTON_X = 60.0
POST_FUSE = 0.3          # how far a back-cover post sinks into the wall it stands against
WIDE_COVER_SIDE = 100.0   # back posts sit further out than this only on a full-width lid


def DEPTH(p: Params) -> float:
    """Front-to-back size of the lid, shared with the wings and the base."""
    return p["lid_depth"]


def body_w(p: Params) -> float:
    """Width of the bay body, without the seam tongues."""
    return p["lid_centre_w"] - 2 * joints.LAP_OVERLAP


def height(p: Params) -> float:
    """Front plate, then the standoffs the stack stands on, then the stack itself."""
    return p["wall"] + HAT_BOSS_H + p["stack_h"]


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
    return (cx - half, p["ribbon_slot_y0"], cx + half, p["ribbon_slot_y1"])


def ribbon_bend_radius(p: Params) -> float:
    """Radius of the loop the ribbon makes from the panel, through the slot, to the adapter."""
    return (ADAPTER_PLATFORM_H + p["wall"] + p["panel_t"] / 2) / 2


def adapter_xy(p: Params) -> tuple[float, float, float, float]:
    """Footprint of the adapter platform, rim included."""
    cx = p["ribbon_offset_x"] - p["adapter_conn_offset_x"]
    half = p["adapter_w"] / 2 + 0.3 + ADAPTER_RIM_T
    y0 = p["adapter_y0"]
    return (cx - half, y0, cx + half, y0 + p["adapter_d"] + 0.6 + ADAPTER_RIM_T)


def adapter_top(p: Params) -> float:
    return p["wall"] + ADAPTER_PLATFORM_H + ADAPTER_RIM_H


def adapter_clamp_xy(p: Params) -> list[tuple[float, float]]:
    """Two posts beside the adapter for the bar that holds it down."""
    x0, y0, x1, y1 = adapter_xy(p)
    off = joints.boss_od(p, "m2") / 2 + 0.5
    return [(x0 - off, (y0 + y1) / 2), (x1 + off, (y0 + y1) / 2)]


def adapter_clamp(p: Params) -> cq.Workplane:
    """A flat bar screwed across the adapter board so it cannot lift or shift."""
    (xa, _), (xb, _) = adapter_clamp_xy(p)
    half = (xb - xa) / 2
    bar = box(-half - 5, -CLAMP_W / 2, 0, half + 5, CLAMP_W / 2, CLAMP_T)
    for x in (-half, half):
        bar = bar.cut(cyl(joints.screw_clearance_d("m2"), -1, CLAMP_T + 1, x, 0))
    return bar


def hat_xy(p: Params) -> tuple[float, float, float, float]:
    cy = p["hat_centre_y"]
    return (-p["hat_w"] / 2, cy - p["hat_d"] / 2, p["hat_w"] / 2, cy + p["hat_d"] / 2)


def back_screw_xy(p: Params) -> list[tuple[float, float]]:
    # A post exactly tangent to a wall touches it along a line, which leaves a
    # non-manifold edge in the mesh; sink it 0.3 mm into the wall so it fuses.
    inset = joints.boss_od(p, "m3") / 2 - POST_FUSE
    side = body_w(p) / 2 - p["wall"] - inset
    top = DEPTH(p) - p["wall"] - inset
    posts = [(-side, top), (side, top), (-40.0, p["wall"] + inset), (40.0, p["wall"] + inset)]
    if side > WIDE_COVER_SIDE:      # a wide cover needs posts between the corners too
        posts += [(-side / 2, top), (side / 2, top)]
    return posts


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
    return [(sx * dx, p["hat_centre_y"] + sy * dy) for sx in (-1, 1) for sy in (-1, 1)]


def _rect_gap(a, b) -> float:
    """Gap between two XY rectangles (x0, y0, x1, y1); negative if they overlap."""
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if (dx < 0 and dy < 0) else (max(dx, 0) ** 2 + max(dy, 0) ** 2) ** 0.5


def _circle_gap(rect, x, y, r) -> float:
    dx = max(rect[0] - x, 0, x - rect[2])
    dy = max(rect[1] - y, 0, y - rect[3])
    return (dx * dx + dy * dy) ** 0.5 - r


def check_layout(p: Params) -> None:
    """Refuse a layout where measured parts would cut into, or merge with, each other."""
    r3, r2 = joints.boss_od(p, "m3") / 2, joints.boss_od(p, "m2") / 2
    slot, adapter, hat = ribbon_slot_xy(p), adapter_xy(p), hat_xy(p)
    lands = [land_xy(p, side) for side in (-1, 1)]
    posts = [("bezel screw boss", x, y, r3) for x, y in bezel_screw_xy(p)]
    posts += [("back cover post", x, y, r3) for x, y in back_screw_xy(p)]
    tall_posts = [q for q in posts if q[0] == "back cover post"]
    standoffs = [("HAT standoff", x, y, r2) for x, y in hat_boss_xy(p)]
    problems = []

    def rects(name_a, a, name_b, b):
        if _rect_gap(a, b) < CLEARANCE:
            problems.append(f"{name_a} is within {CLEARANCE} mm of {name_b}")

    def circles(name_a, a, group):
        for name_b, x, y, r in group:
            if _circle_gap(a, x, y, r) < CLEARANCE:
                problems.append(f"{name_a} is within {CLEARANCE} mm of a {name_b} at ({x:.1f}, {y:.1f})")

    circles("ribbon slot", slot, posts + standoffs)
    circles("adapter platform", adapter, posts + standoffs)
    circles("HAT outline", hat, tall_posts)
    rects("adapter platform", adapter, "the HAT outline", hat)
    for land in lands:
        rects("ribbon slot", slot, "a hinge land", land)
        rects("adapter platform", adapter, "a hinge land", land)
        rects("HAT outline", hat, "a hinge land", land)
    _, py0, _, _, _, _ = panel_pocket_box(p)
    if slot[3] > py0 - 1.0:
        problems.append("ribbon slot reaches under the glass")
    if ribbon_bend_radius(p) < MIN_RIBBON_RADIUS:
        problems.append(f"ribbon bend radius is under {MIN_RIBBON_RADIUS} mm")
    half = body_w(p) / 2 - p["wall"]
    for name, rect in (("adapter platform", adapter), ("HAT outline", hat)):
        if rect[0] < -half or rect[2] > half or rect[3] > DEPTH(p) - p["wall"]:
            problems.append(f"{name} does not fit inside the bay")
    if problems:
        raise ValueError("lid layout does not work: " + "; ".join(problems))


def build(p: Params, shell: cq.Workplane | None = None) -> cq.Workplane:
    """The lid centre piece, or, given a hollow `shell` of the right outline and
    height, the same features built into that shell (no seam tongues)."""
    check_layout(p)
    w, d, t, top = body_w(p) / 2, DEPTH(p), p["wall"], height(p)
    m3_depth = joints.insert_hole_depth(p, "m3")
    bezel_boss_top = t + m3_depth

    # --- material ---
    if shell is not None:
        part = shell
    else:
        part = box(-w, 0, 0, w, d, t)                               # front plate
        for x0, x1 in ((-w, -w + t), (w - t, w)):                   # side walls
            part = part.union(box(x0, 0, 0, x1, d, top))
        for y0, y1 in ((0, t), (d - t, d)):                         # hinge-edge and top walls
            part = part.union(box(-w, y0, 0, w, y1, top))

        tongue, _ = joints.lap_pair(p, d, LAP_T)                    # seam tongues, both sides
        seam_x = w + joints.LAP_OVERLAP / 2
        part = part.union(tongue.translate((seam_x, 0, 0)))
        part = part.union(tongue.mirror("YZ").translate((-seam_x, 0, 0)))

    if shell is None:                                               # bolt-on hinge lands; the shell
        for side in (-1, 1):                                        # case has printed knuckles instead
            x0, y0, x1, y1 = land_xy(p, side)
            part = part.union(box(x0, y0, 0, x1, y1, t + LAND_H))

    od3 = joints.boss_od(p, "m3")
    for x, y in bezel_screw_xy(p):                                  # bezel screw bosses
        part = part.union(cyl(od3, 0, bezel_boss_top, x, y))
    for x, y in back_screw_xy(p):                                   # back cover posts
        part = part.union(cyl(od3, 0, top, x, y))
    for x, y in hat_boss_xy(p):                                     # HAT / Pi standoffs
        part = part.union(joints.insert_boss(p, "m2", HAT_BOSS_H).translate((x, y, t)))

    ax0, ay0, ax1, ay1 = adapter_xy(p)                              # adapter platform and rim,
    plat, r = t + ADAPTER_PLATFORM_H, ADAPTER_RIM_T                 # rim open toward the slot
    part = part.union(box(ax0, ay0, t, ax1, ay1, plat + ADAPTER_RIM_H))
    part = part.cut(box(ax0 + r, ay0 - 1, plat, ax1 - r, ay1 - r, plat + ADAPTER_RIM_H + 1))
    for x, y in adapter_clamp_xy(p):                                # posts for the clamp bar
        part = part.union(joints.insert_boss(p, "m2", adapter_top(p) - t).translate((x, y, t)))

    # --- holes ---
    for x, y in bezel_screw_xy(p):          # screw enters from the front, insert sits behind
        part = part.cut(cyl(joints.screw_clearance_d("m3"), -1, t, x, y))
        part = part.cut(cyl(joints.insert_d(p, "m3"), t, bezel_boss_top + 1, x, y))
    for x, y in back_screw_xy(p):
        part = part.cut(cyl(joints.insert_d(p, "m3"), top - m3_depth, top + 1, x, y))
    for side in (-1, 1) if shell is None else ():
        land_top = t + LAND_H               # carrier screws enter from the bay; the insert
        for x, y in land_insert_xy(p, side):    # is pressed in from the front face
            part = part.cut(cyl(joints.insert_d(p, "m3"), -1, m3_depth, x, y))
            part = part.cut(cyl(joints.screw_clearance_d("m3"), m3_depth, land_top + 1, x, y))
        x0, _, x1, _ = land_xy(p, side)     # opening in the hinge-edge wall for the carrier
        part = part.cut(box(x0, -1, land_top, x1, t + 0.01, top + 1))

    sx0, sy0, sx1, sy1 = ribbon_slot_xy(p)
    part = part.cut(box(sx0, sy0, -1, sx1, sy1, t + 1))
    if shell is None:       # old piece: cable notch at the top of the hinge-edge wall
        part = part.cut(box(-WIRE_NOTCH_W / 2, -1, top - WIRE_NOTCH_H, WIRE_NOTCH_W / 2, t + 0.01, top + 1))
    else:                   # shell case: the hinge is level with the front face, so the cable
        part = part.cut(box(-WIRE_NOTCH_W / 2, -1, t, WIRE_NOTCH_W / 2, t + 0.01, t + WIRE_NOTCH_H))  # enters low
    button = (
        cq.Workplane("XZ").circle(p["button_d"] / 2).extrude(-(t + 2))
        .translate((BUTTON_X, d - t - 1, t + p["stack_h"] / 2))
    )
    return part.cut(button)

"""Small test pieces. Each proves one fit before a full piece is printed."""

from __future__ import annotations

import cadquery as cq

from . import bezel, joints, lid_centre
from .params import Params

SEAM_T = 8.0


def seam_coupon(p: Params) -> cq.Workplane:
    """Two 40 x 30 mm plates that screw together through one lap joint.

    Proves the insert hole size and the lap fit. The second plate is printed
    upside down so its tongue lies on the bed.
    """
    length, half = 30.0, joints.LAP_OVERLAP / 2
    a, b = joints.lap_pair(p, length, SEAM_T)
    plate_a = joints.box(-half - 30, 0, 0, -half, length, SEAM_T).union(a)
    plate_b = joints.box(half, 0, 0, half + 30, length, SEAM_T).union(b)
    flipped = plate_b.rotate((0, 0, 0), (0, 1, 0), 180).translate((0, 0, SEAM_T))
    return plate_a.union(flipped.translate((60, 0, 0)), clean=False)


# --- lid coupons -----------------------------------------------------------

CORNER = 50.0
HAT_PLATE_T, HAT_PLATE_MARGIN = 3.0, 8.0


def _corner_window(p: Params) -> tuple[float, float, float, float]:
    """A 50 x 50 mm square over the bezel's top-left corner, panel corner and one screw."""
    ox0, _, _, oy1 = lid_centre.bezel_outline_xy(p)
    return (ox0 - 0.5, oy1 + 0.5 - CORNER, ox0 - 0.5 + CORNER, oy1 + 0.5)


def panel_corner_parts(p: Params) -> tuple[cq.Workplane, cq.Workplane]:
    """(centre-piece corner, bezel corner), both cut from the real parts, in lid coordinates."""
    x0, y0, x1, y1 = _corner_window(p)
    top = p["wall"] + joints.insert_hole_depth(p, "m3")
    centre = lid_centre.build(p).intersect(joints.box(x0, y0, -1, x1, y1, top))
    bez = bezel.build(p).intersect(joints.box(x0, y0, -1, x1, y1, bezel.thickness(p) + 1))
    return centre, bez


def panel_corner(p: Params) -> cq.Workplane:
    """Proves the panel pocket fit, the bezel-to-glass gap and a bezel screw."""
    centre, bez = panel_corner_parts(p)
    return centre.union(bez.translate((CORNER + 10, 0, 0)), clean=False)


def hat_mount(p: Params) -> cq.Workplane:
    """The HAT / Pi standoff pattern on a small plate. Proves hole spacing and M2 inserts."""
    m = HAT_PLATE_MARGIN
    pts = lid_centre.hat_boss_xy(p)
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    part = joints.box(min(xs) - m, min(ys) - m, 0, max(xs) + m, max(ys) + m, HAT_PLATE_T)
    for x, y in pts:
        boss = joints.insert_boss(p, "m2", lid_centre.HAT_BOSS_H)
        part = part.union(boss.translate((x, y, HAT_PLATE_T)))
    return part

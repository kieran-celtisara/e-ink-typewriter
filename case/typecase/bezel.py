"""Front bezel: a frame that locates the panel and screws to the lid centre piece.

The bezel's border is thicker than the panel, so it lands on the centre piece's
front face and leaves `glass_clearance` between its lip and the glass.
"""

from __future__ import annotations

import cadquery as cq

from . import joints, lid_centre
from .joints import box, cyl
from .params import Params

LIP_T = 1.2            # the thin lip in front of the panel's border
WINDOW_MARGIN = 1.0    # window is this much larger than the display area, each side
CSK_D, CSK_DEPTH = 6.4, 1.5


def pocket_depth(p: Params) -> float:
    return p["panel_t"] + p["glass_clearance"]


def thickness(p: Params) -> float:
    return LIP_T + pocket_depth(p)


def assembled(p: Params) -> cq.Workplane:
    """The bezel where it sits on the lid: back face on Z=0, front toward -Z."""
    front = -thickness(p)
    ox0, oy0, ox1, oy1 = lid_centre.bezel_outline_xy(p)
    part = box(ox0, oy0, front, ox1, oy1, 0)

    px0, py0, _, px1, py1, _ = lid_centre.panel_pocket_box(p)
    cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
    hw, hh = p["active_w"] / 2 + WINDOW_MARGIN, p["active_h"] / 2 + WINDOW_MARGIN
    part = part.cut(box(cx - hw, cy - hh, front - 1, cx + hw, cy + hh, 1))      # window

    kx0, ky0, kx1, ky1 = lid_centre.pocket_xy(p)
    part = part.cut(box(kx0, ky0, -pocket_depth(p), kx1, ky1, 1))               # panel pocket

    sx0, sy0, sx1, _ = lid_centre.ribbon_slot_xy(p)                             # ribbon channel
    part = part.cut(box(sx0, sy0, -pocket_depth(p), sx1, ky0 + 0.01, 1))

    for x, y in lid_centre.bezel_screw_xy(p):
        part = part.cut(cyl(joints.screw_clearance_d("m3"), front - 1, 1, x, y))
        cone = (
            cq.Workplane("XY").circle(CSK_D / 2)
            .workplane(offset=CSK_DEPTH).circle(joints.screw_clearance_d("m3") / 2)
            .loft().translate((x, y, front))
        )
        part = part.cut(cone)
    return part


def build(p: Params) -> cq.Workplane:
    """Print orientation: front face on the bed, pocket opening upward."""
    return assembled(p).translate((0, 0, thickness(p)))

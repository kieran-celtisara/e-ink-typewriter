"""Small test pieces. Each proves one fit before a full piece is printed."""

from __future__ import annotations

import cadquery as cq

from . import joints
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

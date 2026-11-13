"""Removable back cover over the lid's electronics bay."""

from __future__ import annotations

import cadquery as cq

from . import joints, lid_centre
from .joints import box, cyl
from .params import Params

T = 2.0


def build(p: Params) -> cq.Workplane:
    w = lid_centre.body_w(p) / 2
    part = box(-w, 0, 0, w, lid_centre.DEPTH(p), T)
    for x, y in lid_centre.back_screw_xy(p):
        part = part.cut(cyl(joints.screw_clearance_d("m3"), -1, T + 1, x, y))
    return part

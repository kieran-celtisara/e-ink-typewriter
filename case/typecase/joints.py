"""Fastener and seam helpers shared by every printed piece.

Heat-set inserts are always seated so that tightening the screw pulls the insert
further into its hole, never out of it.
"""

from __future__ import annotations

import math
from typing import Literal

import cadquery as cq

from .params import Params

Size = Literal["m2", "m3"]

LAP_OVERLAP = 10.0   # how far the two tongues overlap across the seam
FIT_GAP = 0.2        # clearance between mating printed faces
LAP_COVER_T = 2.4    # thickness of the tongue the screw head sits on
INSERT_EXTRA = 1.0   # hole depth beyond the insert, for displaced plastic
MIN_FLOOR = 0.8      # plastic left under a blind insert hole

_CLEARANCE = {"m2": 2.4, "m3": 3.4}


def screw_clearance_d(size: Size) -> float:
    return _CLEARANCE[size]


def insert_d(p: Params, size: Size) -> float:
    return p[f"insert_{size}_d"]


def insert_hole_depth(p: Params, size: Size) -> float:
    return p[f"insert_{size}_len"] + INSERT_EXTRA


def boss_od(p: Params, size: Size) -> float:
    return insert_d(p, size) + 2 * p["wall"]


def box(x0, y0, z0, x1, y1, z1) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )


def cyl(d: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def insert_boss(p: Params, size: Size, height: float) -> cq.Workplane:
    """A post standing on Z=0 with a blind insert hole in its top."""
    depth = insert_hole_depth(p, size)
    if height < depth:
        raise ValueError(f"boss of {height} mm is too short for a {depth} mm insert hole")
    return cyl(boss_od(p, size), 0, height).cut(cyl(insert_d(p, size), height - depth, height))


def through_boss(p: Params, size: Size, height: float) -> cq.Workplane:
    """A post standing on Z=0 for a screw that enters from below (Z=0).

    The insert is pressed in from the top, so the screw pulls it down into its seat.
    """
    depth = insert_hole_depth(p, size)
    if height < depth + MIN_FLOOR:
        raise ValueError(f"boss of {height} mm is too short for a screw-from-below insert")
    return (
        cyl(boss_od(p, size), 0, height)
        .cut(cyl(insert_d(p, size), height - depth, height))
        .cut(cyl(screw_clearance_d(size), 0, height - depth))
    )


def lap_screw_ys(length: float) -> list[float]:
    """Screw positions along a seam: at least two, never more than 40 mm apart."""
    n = max(2, math.ceil(length / 40.0))
    return [length * (i + 0.5) / n for i in range(n)]


def lap_pair(p: Params, length: float, thickness: float) -> tuple[cq.Workplane, cq.Workplane]:
    """Two mating tongues for a seam running along Y from 0 to `length`.

    The seam sits at X=0; the tongues overlap from X=-5 to X=+5 and together fill
    Z=0..thickness. `a` is the lower tongue (on the bed side) and carries the inserts;
    it belongs to the piece on the -X side. `b` is the upper tongue with screw
    clearance holes; it belongs to the piece on the +X side.
    """
    depth = insert_hole_depth(p, "m3")
    h_a = thickness - LAP_COVER_T - FIT_GAP
    if h_a < depth + MIN_FLOOR:
        need = depth + MIN_FLOOR + LAP_COVER_T + FIT_GAP
        raise ValueError(f"lap joint needs at least {need:.1f} mm of thickness, got {thickness}")
    half = LAP_OVERLAP / 2
    a = box(-half, 0, 0, half - FIT_GAP, length, h_a)
    b = box(-half + FIT_GAP, 0, h_a + FIT_GAP, half, length, thickness)
    for y in lap_screw_ys(length):
        a = a.cut(cyl(insert_d(p, "m3"), h_a - depth, h_a, 0, y))
        b = b.cut(cyl(screw_clearance_d("m3"), h_a, thickness + 1, 0, y))
    return a, b

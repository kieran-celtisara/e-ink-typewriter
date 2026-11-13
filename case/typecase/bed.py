"""Ender 3 print bed limits."""

from __future__ import annotations

import cadquery as cq

BED = (220.0, 220.0, 250.0)
USABLE = (210.0, 210.0, 240.0)


def size(shape: cq.Workplane) -> tuple[float, float, float]:
    """Bounding-box size of everything in the workplane, as (x, y, z)."""
    box = cq.Compound.makeCompound(shape.vals()).BoundingBox()
    return (box.xlen, box.ylen, box.zlen)


def fits_bed(shape: cq.Workplane) -> bool:
    """True if the shape fits the usable bed as it stands or turned 90 degrees about Z."""
    x, y, z = size(shape)
    tol = 1e-6
    if z > USABLE[2] + tol:
        return False
    return (x <= USABLE[0] + tol and y <= USABLE[1] + tol) or (
        y <= USABLE[0] + tol and x <= USABLE[1] + tol
    )

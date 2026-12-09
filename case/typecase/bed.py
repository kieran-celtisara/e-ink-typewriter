"""Print volume limits for the printer or print service the parts are made on.

The parts are now ordered from an online nylon (MJF/SLS) service, so the default is a
conservative service volume. Services differ (JLC3DP lists about 370 x 276 x 360 mm for
PA12, other pages about 256 x 340 x 360 mm), so check the service chosen at quote time.
The Ender 3 profile is kept for printing a small test coupon at home.
"""

from __future__ import annotations

import cadquery as cq

# profile: (full build volume, usable volume with a 5 mm margin each side), in mm
PROFILES: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "mjf": ((340.0, 256.0, 340.0), (330.0, 246.0, 330.0)),
    "ender3": ((220.0, 220.0, 250.0), (210.0, 210.0, 240.0)),
}
DEFAULT_PROFILE = "mjf"
BED, USABLE = PROFILES[DEFAULT_PROFILE]


def size(shape: cq.Workplane) -> tuple[float, float, float]:
    """Bounding-box size of everything in the workplane, as (x, y, z)."""
    box = cq.Compound.makeCompound(shape.vals()).BoundingBox()
    return (box.xlen, box.ylen, box.zlen)


def fits_bed(shape: cq.Workplane, profile: str = DEFAULT_PROFILE) -> bool:
    """True if the shape fits the profile's usable volume as it stands or turned 90 degrees about Z."""
    usable = PROFILES[profile][1]
    x, y, z = size(shape)
    tol = 1e-6
    if z > usable[2] + tol:
        return False
    return (x <= usable[0] + tol and y <= usable[1] + tol) or (
        y <= usable[0] + tol and x <= usable[1] + tol
    )

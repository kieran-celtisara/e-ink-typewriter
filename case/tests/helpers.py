import cadquery as cq


def vol(wp: cq.Workplane) -> float:
    """Total solid volume in a workplane; 0 for an empty result."""
    return sum(s.Volume() for s in wp.solids().vals())


def box(x0, y0, z0, x1, y1, z1) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )


def overlap(a: cq.Workplane, b: cq.Workplane) -> float:
    return vol(a.intersect(b))

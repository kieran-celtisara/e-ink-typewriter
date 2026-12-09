"""Whole-case checks that need more than one part: clearance when closed, balance when
open, and the hinge torque to shop for.

Run `python -m typecase.assembly` to print the numbers for the current measurements.

Geometry used (side view, hinge axis along X, `shells.HINGE_AXIS_BACK` behind the base's rear face
and level with its rim):
  * Y runs from the base's rear face (0) toward the front; Z is up, base underside at Z=0.
  * The lid, closed, lies over the base with its front face at Z = base height.
  * Opening by `angle` degrees swings the lid about the axis (the lid's front edge rises).
"""

from __future__ import annotations

import math

from . import bezel, shells
from .params import Params, load

PA12_G_PER_CM3 = 1.01     # typical printed MJF PA12 density; the service's datasheet is the real number
SAFETY = 1.2              # margin on hinge torque, as in the build plan
LEVER_FROM_DEG = 15.0     # below this the lid is nearly shut and may fall the rest of the way
MIN_GAP = 1.0             # least clearance wanted between keycaps and the bezel when closed


def printed_g(shape) -> float:
    """Mass of a printed (solid nylon) part from its CAD volume."""
    return sum(s.Volume() for s in shape.solids().vals()) / 1000.0 * PA12_G_PER_CM3


def masses(p: Params) -> tuple[float, float]:
    """(lid, base) mass in grams. A measured value wins; otherwise the printed parts come
    from the model's volume and the electronics from `lid_electronics_g`/`base_electronics_g`."""
    if p.status("lid_mass_g") == "measured":
        lid = p["lid_mass_g"]
    else:
        lid = (printed_g(shells.lid_shell(p)) + printed_g(bezel.build(p))
               + printed_g(shells.lid_cover(p)) + p["lid_electronics_g"])
    if p.status("base_mass_g") == "measured":
        base = p["base_mass_g"]
    else:
        base = (printed_g(shells.base_shell(p)) + printed_g(shells.bay_cover(p))
                + p["base_electronics_g"])
    return lid, base


def closed_gap(p: Params) -> float:
    """Space between the tallest keycaps and the front of the bezel with the lid shut.
    The bezel sticks out of the lid's front face, into the keyboard space."""
    return p["keycap_clearance"] - p["keycap_top_h"] - bezel.thickness(p)


def lid_com(p: Params) -> tuple[float, float]:
    """Lid centre of mass as (y from the hinge edge, z above the lid's front face):
    mid-depth and mid-thickness."""
    return (shells.outer_d(p) / 2, shells.lid_h(p) / 2)


def lid_lever_mm(p: Params, angle_deg: float) -> float:
    """Horizontal distance from the hinge axis to the lid's centre of mass when open by
    `angle_deg`. Positive is ahead of the axis, negative is behind it. The axis is
    `HINGE_AXIS_BACK` behind the lid's rear face, so the shut lever is that much longer."""
    y, z = lid_com(p)
    a = math.radians(angle_deg)
    return (y + shells.HINGE_AXIS_BACK) * math.cos(a) - z * math.sin(a)


def tip_margin_mm(p: Params, angle_deg: float, masses_g: tuple[float, float] | None = None) -> float:
    """How far ahead of the base's rear edge the combined centre of mass sits with the lid
    open by `angle_deg`. Positive means the device stands; negative means it tips back.
    The base's mass is taken at its mid-depth."""
    lid_g, base_g = masses_g or masses(p)
    base_y = shells.outer_d(p) / 2
    lid_y = lid_lever_mm(p, angle_deg) - shells.HINGE_AXIS_BACK    # from the axis to from the base's rear face
    return (lid_g * lid_y + base_g * base_y) / (lid_g + base_g)


def hinge_torque_total(mass_g: float, depth_mm: float, axis_back_mm: float = 0.0) -> float:
    """Total hinge torque (kgf.cm, both hinges together) to hold a lid of `mass_g` that is
    `depth_mm` deep, with its weight at mid-depth, plus the safety margin. `axis_back_mm` is
    how far the axis sits behind the lid's rear face."""
    return (mass_g / 1000.0) * ((depth_mm / 2 + axis_back_mm) / 10.0) * SAFETY


def worst_lever_mm(p: Params) -> float:
    """Largest |lever| of the lid's weight over the angles it must hold (15 degrees up to the
    widest opening); this is the real worst case behind the simpler formula above."""
    top = int(p["open_angle_deg"])
    return max(abs(lid_lever_mm(p, a)) for a in range(int(LEVER_FROM_DEG), top + 1))


def summary(p: Params) -> dict[str, float]:
    lid_g, base_g = masses(p)
    total = hinge_torque_total(lid_g, shells.outer_d(p), shells.HINGE_AXIS_BACK)
    exact = (lid_g / 1000.0) * (worst_lever_mm(p) / 10.0) * SAFETY
    return {
        "lid_mass_g": lid_g,
        "base_mass_g": base_g,
        "closed_gap_mm": closed_gap(p),
        "tip_margin_mm": tip_margin_mm(p, p["open_angle_deg"], (lid_g, base_g)),
        "hinge_torque_total_kgf_cm": total,
        "hinge_torque_each_kgf_cm": total / 2,
        "worst_case_total_kgf_cm": exact,
    }


def main() -> int:
    p = load()
    s = summary(p)
    estimated = p.estimated(p.used())
    print(f"lid mass            {s['lid_mass_g']:.0f} g")
    print(f"base mass           {s['base_mass_g']:.0f} g")
    print(f"closed keycap gap   {s['closed_gap_mm']:.1f} mm  (want at least {MIN_GAP:.1f})")
    print(f"tip margin at {p['open_angle_deg']:.0f} deg  {s['tip_margin_mm']:.1f} mm  (want above 5)")
    print(f"hinge torque, both  {s['hinge_torque_total_kgf_cm']:.1f} kgf.cm  "
          f"(each hinge {s['hinge_torque_each_kgf_cm']:.1f}); worst-case angle {s['worst_case_total_kgf_cm']:.1f}")
    print(f"inputs still estimated: {', '.join(estimated) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Build a part and write its print files, refusing unmeasured or oversize parts.

Usage: python -m typecase.export <part|all|list> [--allow-estimated] [--out DIR]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable

import cadquery as cq

from . import params as params_mod
from .bed import USABLE, fits_bed, size
from .params import Params

DEFAULT_OUT = Path(__file__).resolve().parent.parent / "out"

from . import bezel, coupons, lid_back, lid_centre, shells  # noqa: E402

PARTS: dict[str, Callable[[Params], cq.Workplane]] = {
    "coupon_seam": coupons.seam_coupon,
    "coupon_panel_corner": coupons.panel_corner,
    "coupon_hat_mount": coupons.hat_mount,
    "lid_centre": lid_centre.build,
    "bezel": bezel.build,
    "lid_back": lid_back.build,
    "adapter_clamp": lid_centre.adapter_clamp,
    "lid_shell": shells.lid_shell,
    "lid_cover": shells.lid_cover,
    "base_shell": shells.base_shell,
    "bay_cover": shells.bay_cover,
}


class EstimatedDimensions(Exception):
    """The part depends on dimensions that have not been measured yet."""

    def __init__(self, part: str, names: list[str]):
        self.part = part
        self.names = names
        super().__init__(
            f"{part} depends on estimated dimensions: {', '.join(names)}. "
            "Measure them, or pass --allow-estimated for a DRAFT file."
        )


def export_part(
    name: str, p: Params, out_dir: Path = DEFAULT_OUT, allow_estimated: bool = False
) -> Path:
    if name not in PARTS:
        raise KeyError(f"no part called {name!r}; known parts: {', '.join(sorted(PARTS))}")
    p.reset_used()
    shape = PARTS[name](p)
    if not fits_bed(shape):
        x, y, z = size(shape)
        raise ValueError(
            f"{name} is {x:.1f} x {y:.1f} x {z:.1f} mm and does not fit the usable "
            f"bed of {USABLE[0]:.0f} x {USABLE[1]:.0f} x {USABLE[2]:.0f} mm"
        )
    estimated = p.estimated(p.used())
    if estimated and not allow_estimated:
        raise EstimatedDimensions(name, estimated)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"DRAFT_{name}" if estimated else name
    stl = out_dir / f"{stem}.stl"
    cq.exporters.export(shape, str(stl))
    cq.exporters.export(shape, str(out_dir / f"{stem}.step"))
    return stl


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Export printable case parts.")
    ap.add_argument("part", help="a part name, 'all', or 'list'")
    ap.add_argument("--allow-estimated", action="store_true")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    if args.part == "list":
        print("\n".join(sorted(PARTS)))
        return 0
    p = params_mod.load()
    names = sorted(PARTS) if args.part == "all" else [args.part]
    failed = False
    for name in names:
        try:
            print(f"wrote {export_part(name, p, args.out, args.allow_estimated)}")
        except (EstimatedDimensions, ValueError, KeyError) as e:
            failed = True
            print(f"NOT written: {e}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

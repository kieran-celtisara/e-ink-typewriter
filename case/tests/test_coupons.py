import pytest

from typecase import bezel, coupons, export, lid_centre
from typecase.bed import size

from helpers import box, overlap


def test_lid_coupons_are_small(p):
    for build in (coupons.panel_corner, coupons.hat_mount):
        x, y, _ = size(build(p))
        assert min(x, y) <= 80 and max(x, y) <= 110, build.__name__


def test_lid_coupons_registered():
    assert {"coupon_panel_corner", "coupon_hat_mount"} <= set(export.PARTS)


def test_panel_corner_is_two_bodies(p):
    assert len(coupons.panel_corner(p).solids().vals()) == 2


def test_panel_corner_bezel_piece_has_the_real_pocket(p):
    _, bz = coupons.panel_corner_parts(p)
    x0, _, _, _, y1, _ = lid_centre.panel_pocket_box(p)
    lip_zone = (x0 + 1, y1 - 20, x0 + 3, y1 - 10)     # over the panel's border
    lip = box(lip_zone[0], lip_zone[1], 0.05, lip_zone[2], lip_zone[3], bezel.LIP_T - 0.05)
    pocket = box(lip_zone[0], lip_zone[1], bezel.LIP_T + 0.01, lip_zone[2], lip_zone[3], bezel.thickness(p))
    assert overlap(bz, lip) == pytest.approx(2 * 10 * (bezel.LIP_T - 0.1), rel=1e-3)
    assert overlap(bz, pocket) == 0
    assert size(bz)[2] == pytest.approx(bezel.LIP_T + p["panel_t"] + p["glass_clearance"])


def test_panel_corner_keeps_a_bezel_screw(p):
    c, bz = coupons.panel_corner_parts(p)
    x, y = lid_centre.bezel_screw_xy(p)[0]
    pin = box(x - 0.5, y - 0.5, -1, x + 0.5, y + 0.5, 20)
    ring = box(x - 4, y - 4, 0, x + 4, y + 4, p["wall"])
    assert overlap(c, ring) > 0 and overlap(c, pin) == 0
    assert overlap(bz, pin) == 0


def test_hat_mount_uses_the_lid_hole_pattern(p):
    x, y, z = size(coupons.hat_mount(p))
    assert z == pytest.approx(coupons.HAT_PLATE_T + lid_centre.HAT_BOSS_H)
    assert x == pytest.approx(p["hat_hole_dx"] + 2 * coupons.HAT_PLATE_MARGIN)
    assert y == pytest.approx(p["hat_hole_dy"] + 2 * coupons.HAT_PLATE_MARGIN)

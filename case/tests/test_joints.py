import math

import pytest

from typecase import coupons, export, joints
from typecase.bed import size

from helpers import overlap, vol


def test_boss_outer_diameter_is_insert_plus_two_walls(p):
    x, y, z = size(joints.insert_boss(p, "m3", 8.0))
    assert x == pytest.approx(p["insert_m3_d"] + 2 * p["wall"])
    assert z == pytest.approx(8.0)


def test_boss_hole_matches_insert(p):
    od = p["insert_m3_d"] + 2 * p["wall"]
    hole = math.pi / 4 * p["insert_m3_d"] ** 2 * (p["insert_m3_len"] + 1)
    expected = math.pi / 4 * od**2 * 8.0 - hole
    assert vol(joints.insert_boss(p, "m3", 8.0)) == pytest.approx(expected, rel=0.01)


def test_boss_too_short_for_insert_rejected(p):
    with pytest.raises(ValueError):
        joints.insert_boss(p, "m3", 3.0)


def test_screw_clearance():
    assert joints.screw_clearance_d("m2") == 2.4
    assert joints.screw_clearance_d("m3") == 3.4


def test_lap_halves_do_not_collide(p):
    a, b = joints.lap_pair(p, 100.0, 8.0)
    assert overlap(a, b) < 1.0


def test_lap_joined_size(p):
    a, b = joints.lap_pair(p, 100.0, 8.0)
    x, y, z = size(a.union(b, clean=False))
    assert (x, y, z) == pytest.approx((joints.LAP_OVERLAP, 100.0, 8.0))


def test_lap_screws_no_more_than_40_apart():
    ys = joints.lap_screw_ys(100.0)
    assert len(ys) >= 2
    assert max(b - a for a, b in zip(ys, ys[1:])) <= 40.0
    assert ys[0] <= 20.0 and 100.0 - ys[-1] <= 20.0


def test_lap_too_thin_rejected(p):
    with pytest.raises(ValueError):
        joints.lap_pair(p, 100.0, 4.0)


def test_seam_coupon_is_small_and_registered(p):
    x, y, z = size(coupons.seam_coupon(p))
    assert x <= 110 and y <= 110
    assert "coupon_seam" in export.PARTS


def test_lap_inserts_are_seated_by_their_screws(p):
    """The screw comes down through the upper tongue; the insert is pressed in from below."""
    a, b = joints.lap_pair(p, 100.0, 8.0)
    depth = joints.insert_hole_depth(p, "m3")
    h_a = 8.0 - joints.LAP_COVER_T - joints.FIT_GAP
    from helpers import box
    for y in joints.lap_screw_ys(100.0):
        assert overlap(a, box(-0.5, y - 0.5, -1, 0.5, y + 0.5, 9)) == 0
        assert overlap(b, box(-0.5, y - 0.5, -1, 0.5, y + 0.5, 9)) == 0
        ring = (1.85, y - 0.2, 2.1, y + 0.2)
        assert overlap(a, box(ring[0], ring[1], 0.1, ring[2], ring[3], depth - 0.1)) == 0
        assert overlap(a, box(ring[0], ring[1], depth + 0.2, ring[2], ring[3], h_a - 0.1)) > 0

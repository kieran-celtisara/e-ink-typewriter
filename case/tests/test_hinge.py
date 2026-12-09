"""Printed hinge knuckles on a shared axis behind the rear wall."""

import pytest

from typecase import bezel, mating, shells
from typecase.bed import size

from helpers import box, overlap

PROBE = 0.4


def solid_at(part, x, y, z) -> bool:
    return overlap(part, box(x - PROBE, y - PROBE, z - PROBE, x + PROBE, y + PROBE, z + PROBE)) > 0


@pytest.fixture(scope="module")
def pm():
    from typecase import params
    return params.load()


@pytest.fixture(scope="module")
def lid(pm):
    return shells.lid_shell(pm)


@pytest.fixture(scope="module")
def base(pm):
    return shells.base_shell(pm)


def test_lugs_sit_side_by_side_with_a_gap_and_clear_the_corners(pm):
    reach = shells.outer_w(pm) / 2 - pm["shell_corner_r"]
    for side in (-1, 1):
        r = shells.lug_x(pm, side)
        b0, b1 = r["base"]
        l0, l1 = r["lid"]
        gap = (l0 - b1) if side > 0 else (b0 - l1)
        assert gap == pytest.approx(shells.LUG_GAP)
        assert max(abs(l0), abs(l1), abs(b0), abs(b1)) < reach


def test_the_axis_is_behind_the_rear_face_and_level_with_the_seam(pm):
    y, z = shells.hinge_axis(pm)
    assert y == pytest.approx(-shells.HINGE_AXIS_BACK) and z == pytest.approx(shells.base_h(pm))


def test_base_lugs_have_a_shaft_bore_and_a_wall_round_it(pm, base):
    y, z = shells.hinge_axis(pm)
    for side in (-1, 1):
        x0, x1 = shells.lug_x(pm, side)["base"]
        xm = (x0 + x1) / 2
        assert not solid_at(base, xm, y, z)                                    # shaft bore
        assert solid_at(base, xm, y - shells.LUG_R + 0.8, z)                   # plastic round it
        assert solid_at(base, xm, y + 4.0, z - shells.WEB_H / 2)               # web to the rear wall


def test_lid_lugs_have_a_housing_bore_and_a_wall_round_it(pm, lid):
    y, _ = shells.hinge_axis(pm)
    for side in (-1, 1):
        x0, x1 = shells.lug_x(pm, side)["lid"]
        xm = (x0 + x1) / 2
        assert not solid_at(lid, xm, y, 0.0)
        assert solid_at(lid, xm, y - shells.LUG_R + 0.8, 0.0)
        assert solid_at(lid, xm, y + 4.0, shells.WEB_H / 2)


def test_each_lug_belongs_to_one_shell_only(pm, lid, base):
    y, z = shells.hinge_axis(pm)
    for side in (-1, 1):
        lid_x = sum(shells.lug_x(pm, side)["lid"]) / 2
        base_x = sum(shells.lug_x(pm, side)["base"]) / 2
        assert not solid_at(base, lid_x, y - 4.0, z)
        assert not solid_at(lid, base_x, y - 4.0, 0.0)


def test_both_shells_still_fit_the_print_service(pm, lid, base):
    from typecase.bed import fits_bed
    assert fits_bed(lid) and fits_bed(base)
    assert size(lid)[1] == pytest.approx(shells.outer_d(pm) + shells.HINGE_AXIS_BACK + shells.LUG_R)


@pytest.mark.parametrize("angle", [0, 5, 45, 90, 135])
def test_lid_swings_open_without_touching_the_base(pm, lid, base, angle):
    top = shells.base_h(pm)
    ya, za = shells.hinge_axis(pm)
    cover = shells.lid_cover(pm).translate((0, 0, shells.lid_h(pm)))
    plate = shells.bay_cover(pm).translate((0, 0, shells.cover_seat_z(pm)))
    for part in (lid, cover, bezel.assembled(pm)):
        moved = part.translate((0, 0, top))
        if angle:
            moved = moved.rotate((0, ya, za), (1, ya, za), angle)
        assert overlap(base, moved) == 0, f"lid collides with the base at {angle} degrees"
        assert overlap(plate, moved) == 0, f"lid collides with the bay cover at {angle} degrees"


def test_closed_lid_leaves_a_gap_over_the_bay_cover(pm):
    plate = shells.bay_cover(pm).translate((0, 0, shells.cover_seat_z(pm)))
    bz = bezel.assembled(pm).translate((0, 0, shells.base_h(pm)))
    assert bz.val().BoundingBox().zmin >= plate.val().BoundingBox().zmax + shells.BEZEL_CLEARANCE - 1e-6


@pytest.mark.parametrize("change", [
    {"hinge_housing_d": 5.0 + 4.0},                 # bore too wide for the lug radius
    {"hinge_shaft_d": 6.0},                         # shaft hole not smaller than the housing hole
    {"hinge_insert_len": 40.0},                     # longer than the two lugs
])
def test_a_hinge_that_does_not_work_is_refused(pm, change):
    with pytest.raises(ValueError, match="hinge does not work"):
        shells.check_hinge(pm.with_values(**change))


def test_a_lug_too_big_for_the_swing_is_refused(pm, monkeypatch):
    monkeypatch.setattr(shells, "LUG_R", shells.HINGE_AXIS_BACK)
    with pytest.raises(ValueError, match="swings"):
        shells.check_hinge(pm)


def test_hinge_values_are_tracked_for_the_estimate_gate(pm, tmp_path):
    from typecase.export import EstimatedDimensions, export_part
    with pytest.raises(EstimatedDimensions) as e:
        export_part("base_shell", pm, tmp_path)
    assert {"hinge_shaft_d"} <= set(e.value.names)

"""The two-shell case: lid shell, back cover and base shell."""

import cadquery as cq
import pytest
import trimesh

from typecase import bezel, export, joints, lid_centre, mating, shells
from typecase.bed import fits_bed, size
from typecase.export import EstimatedDimensions, export_part

from helpers import box, overlap, vol

PROBE = 0.4   # half-size of the little cubes used to ask "is there material here?"


def body(part, pm):
    """The shell proper, without the knuckles that stick out behind its rear face."""
    return part.intersect(box(-300, 0, -50, 300, shells.outer_d(pm), 300))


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


@pytest.fixture(scope="module")
def cover(pm):
    return shells.lid_cover(pm)


# ---- both shells

@pytest.mark.parametrize("name", ["lid_shell", "lid_cover", "base_shell", "bay_cover"])
def test_registered_and_fits_the_print_service(pm, name):
    assert name in export.PARTS
    assert fits_bed(export.PARTS[name](pm))


@pytest.mark.parametrize("name", ["lid_shell", "lid_cover", "base_shell", "bay_cover"])
def test_is_one_watertight_solid(pm, name, tmp_path):
    part = export.PARTS[name](pm)
    assert len(part.solids().vals()) == 1
    path = tmp_path / f"{name}.stl"
    cq.exporters.export(part, str(path), tolerance=0.01, angularTolerance=0.1)
    assert trimesh.load(path).is_watertight, "tangent features leave non-manifold edges"


def test_lid_and_base_share_one_outline(pm, lid, base):
    lx, ly, _ = size(body(lid, pm))
    bx, by, _ = size(body(base, pm))
    assert (lx, ly) == pytest.approx((bx, by))
    assert lx == pytest.approx(shells.outer_w(pm))
    assert ly == pytest.approx(pm["lid_depth"])


def test_heights_follow_the_parts(pm, lid, base):
    assert size(body(lid, pm))[2] == pytest.approx(lid_centre.height(pm))
    assert size(body(base, pm))[2] == pytest.approx(
        shells.plate_top_h(pm) + pm["keycap_clearance"]
    )


def test_estimates_are_tracked_for_the_gate(pm, tmp_path):
    with pytest.raises(EstimatedDimensions) as e:
        export_part("base_shell", pm, tmp_path)
    for name in ("pcb_w", "standoff_h", "pcb_hole_1_x", "pcb_usb_x", "battery_w", "rocker_d"):
        assert name in e.value.names
    with pytest.raises(EstimatedDimensions) as e:
        export_part("lid_shell", pm, tmp_path)
    assert "pcb_w" in e.value.names and "panel_w" in e.value.names


# ---- lid

def test_lid_keeps_the_screen_centred_in_the_whole_width(pm):
    x0, y0, _, x1, y1, _ = lid_centre.panel_pocket_box(pm)
    assert (x0 + x1) / 2 == pytest.approx(0.0)
    assert (y0 + y1) / 2 == pytest.approx(pm["lid_depth"] / 2)


def test_lid_is_solid_behind_the_whole_panel(pm, lid):
    x0, y0, _, x1, y1, _ = lid_centre.panel_pocket_box(pm)
    slab = box(x0, y0, 0, x1, y1, pm["wall"])
    assert overlap(lid, slab) == pytest.approx(vol(slab), rel=1e-6)


def test_bezel_still_matches_the_wide_lid(pm, lid):
    for x, y in lid_centre.bezel_screw_xy(pm):
        ring = joints.insert_d(pm, "m3") / 2 + 1.0     # the boss wall, not the insert hole
        assert solid_at(lid, x + ring, y, pm["wall"] + 1.0), "bezel boss missing"
        assert not solid_at(lid, x, y, pm["wall"] + 1.0), "insert hole missing"
    assert size(bezel.build(pm))[0] < shells.outer_w(pm)


def test_lid_has_no_bolt_on_lands_and_a_low_cable_notch(pm, lid):
    t = pm["wall"]
    x0, y0, x1, y1 = shells.hinge_zone_xy(pm, 1)
    assert not solid_at(lid, (x0 + x1) / 2, (y0 + y1) / 2 + 4, t + 4), "old hinge land should be gone"
    assert not solid_at(lid, 0, t / 2, t + 3)                      # cable notch low in the rear wall
    assert solid_at(lid, 0, t / 2, t + lid_centre.WIRE_NOTCH_H + 2)


def test_cover_sits_on_top_of_the_lid_without_overlap(pm, lid, cover):
    on_top = cover.translate((0, 0, lid_centre.height(pm)))
    assert overlap(lid, on_top) < 1.0
    assert size(cover)[:2] == pytest.approx(size(body(lid, pm))[:2])


def test_wide_cover_has_posts_between_the_corners(pm):
    q = pm.with_values(lid_centre_w=shells.outer_w(pm) + 2 * joints.LAP_OVERLAP)
    xs = sorted(x for x, y in lid_centre.back_screw_xy(q) if y > 100)
    assert len(xs) == 4 and xs[1] == pytest.approx(xs[0] / 2) and xs[2] == pytest.approx(xs[3] / 2)


# ---- base

def test_base_standoffs_sit_at_the_six_pcb_holes_usb_edge_to_the_hinge(pm, base):
    pts = shells.pcb_standoff_xy(pm)
    assert len(pts) == 6
    hole1, hole4 = pts[0], pts[3]            # hole 4 is further from the USB edge than hole 1
    assert hole4[1] > hole1[1]
    ty = shells.tray_y0(pm)
    for x, y in pts:
        assert abs(x) < shells.inner_half(pm)
        assert ty < y < shells.outer_d(pm) - pm["wall"]
        ring = joints.insert_d(pm, "m2") / 2 + 1.0     # the standoff wall, not its insert hole
        assert solid_at(base, x + ring, y, pm["wall"] + pm["standoff_h"] - 0.5)
        assert not solid_at(base, x, y, pm["wall"] + pm["standoff_h"] - 0.5), "insert hole missing"


def test_pcb_edge_lines_up_with_the_tray(pm):
    x, y = shells.pcb_to_base(pm, 0, 0)
    assert x == pytest.approx(-pm["pcb_w"] / 2)
    assert y == pytest.approx(shells.tray_y0(pm) + pm["pcb_side_gap"])
    xr, yf = shells.pcb_to_base(pm, pm["pcb_w"], pm["pcb_d"])
    assert xr + pm["pcb_side_gap"] + pm["wall"] == pytest.approx(shells.outer_w(pm) / 2)
    assert yf + pm["pcb_side_gap"] + pm["wall"] == pytest.approx(shells.outer_d(pm))


def test_divider_has_a_window_for_the_keyboard_usb_plug(pm, base):
    ty, ux = shells.tray_y0(pm), pm["pcb_usb_x"]
    z = pm["wall"] + pm["standoff_h"] + pm["pcb_t"] + 3.0
    assert not solid_at(base, ux, ty - pm["divider_t"] / 2, z)
    assert solid_at(base, ux + shells.USB_CUT_W / 2 + 3, ty - pm["divider_t"] / 2, z)
    assert solid_at(base, ux, ty - pm["divider_t"] / 2, shells.bay_top_z(pm) - 1)   # divider closed above it


def test_rocker_hole_goes_through_the_right_wall(pm, base):
    ry, rz = shells.rocker_xy(pm)
    wall_x = shells.outer_w(pm) / 2 - pm["wall"] / 2
    assert not solid_at(base, wall_x, ry, rz)
    assert solid_at(base, wall_x, ry + pm["rocker_d"] / 2 + 2, rz)


def test_charge_port_slot_goes_through_the_left_wall(pm, base):
    _, y0, _, y1 = shells.charger_pocket_xy(pm)
    wall_x = -shells.outer_w(pm) / 2 + pm["wall"] / 2
    assert not solid_at(base, wall_x, (y0 + y1) / 2, pm["wall"] + 3)


def test_battery_pocket_holds_the_pack_with_clearance(pm, base):
    x0, y0, x1, y1 = shells.battery_pocket_xy(pm)
    assert x1 - x0 >= pm["battery_w"] + shells.POCKET_GAP
    assert y1 - y0 >= pm["battery_d"] + shells.POCKET_GAP
    cx, cy, z = (x0 + x1) / 2, (y0 + y1) / 2, pm["wall"] + 3
    assert not solid_at(base, cx, cy, z)                       # empty inside
    assert solid_at(base, x0 - shells.RIB_T / 2, cy, z)        # rib around it


def test_pockets_and_hole_clear_the_hinge_zones(pm):
    shells.check_base_layout(pm)      # raises if not
    for side in (-1, 1):
        land = shells.hinge_zone_xy(pm, side)
        for rect in (shells.battery_pocket_xy(pm), shells.charger_pocket_xy(pm)):
            assert lid_centre._rect_gap(rect, land) >= shells.MIN_GAP


def test_base_rear_wall_has_only_the_cable_notch(pm, base):
    top = shells.base_h(pm)
    x0, _, x1, _ = shells.hinge_zone_xy(pm, 1)
    assert solid_at(base, (x0 + x1) / 2, pm["wall"] / 2, top - 2)     # no opening where the lands used to be
    assert not solid_at(base, 0, pm["wall"] / 2, top - 2)
    assert solid_at(base, 0, pm["wall"] / 2, top - shells.CABLE_NOTCH_H - 2)


@pytest.mark.parametrize("change", [{"battery_w": 200.0}, {"charger_d": 80.0}, {"rocker_d": 60.0}, {"battery_h": 40.0}])
def test_a_bay_that_does_not_fit_is_refused(pm, change):
    with pytest.raises(ValueError, match="base layout"):
        shells.check_base_layout(pm.with_values(**change))


# ---- edge finishing

def test_outer_edges_are_rounded_and_chamfered(pm, base):
    top, d = shells.base_h(pm), shells.outer_d(pm)
    corner = box(-shells.outer_w(pm) / 2 - 1, -1, 0, -shells.outer_w(pm) / 2 + 0.5, 0.5, 0.5)
    assert overlap(base, corner) == 0, "floor edge should be filleted away at the corner"
    rim = box(-10, d - 0.3, top - 0.3, 10, d + 1, top + 1)     # the chamfered outer top edge
    assert overlap(base, rim) == 0
    assert solid_at(base, 0, d - 1.2, top - 0.5)               # but the rim itself is still there


# ---- bay cover

def test_bay_cover_is_one_flat_plate_inside_the_bay(pm):
    cover = shells.bay_cover(pm)
    x, y, z = size(cover)
    y0, y1 = shells.bay_y(pm)
    assert z == pytest.approx(pm["wall"])
    assert x <= 2 * shells.inner_half(pm) - 2 * shells.COVER_CLEARANCE + 1e-6
    assert y == pytest.approx(y1 - y0 - 2 * shells.COVER_CLEARANCE)


def test_cover_seats_on_its_ledges_flush_with_the_divider(pm, base):
    seat = shells.cover_seat_z(pm)
    placed = shells.bay_cover(pm).translate((0, 0, seat))
    top = placed.val().BoundingBox().zmax
    assert top == pytest.approx(shells.bay_top_z(pm))
    assert top < shells.base_h(pm) - bezel.thickness(pm), "bezel needs room above the cover"
    mating.check_mating(base, placed, clearance=shells.COVER_CLEARANCE, axes=("x", "y"))


def test_cover_rests_on_ledges_all_round(pm, base):
    seat = shells.cover_seat_z(pm)
    x0, y0, x1, y1 = shells.cover_outline_xy(pm)
    for x, y in ((0.0 + 40, y1 - 1.0), (-100.0, y1 - 1.0), (40.0, y0 + 1.0), (x0 + 1.0, 45.0), (x1 - 1.0, 45.0)):
        assert solid_at(base, x, y, seat - 0.8), f"no ledge under the cover at ({x}, {y})"


def test_cover_screws_line_up_with_the_posts(pm, base):
    cover = shells.bay_cover(pm)
    seat = shells.cover_seat_z(pm)
    assert len(shells.cover_post_xy(pm)) == 4
    for x, y in shells.cover_post_xy(pm):
        assert not solid_at(cover, x, y, pm["wall"] / 2)                       # screw hole in the cover
        assert not solid_at(base, x, y, seat - 1.0)                            # insert hole in the post
        ring = joints.insert_d(pm, "m3") / 2 + 1.0
        assert solid_at(base, x + ring, y, seat - 1.0)                         # post wall round it


def test_cover_leaves_the_hinge_zones_and_the_cable_notch_clear(pm):
    placed = shells.bay_cover(pm).translate((0, 0, shells.cover_seat_z(pm)))
    for side in (-1, 1):
        x0, y0, x1, y1 = shells.hinge_zone_xy(pm, side)
        assert overlap(placed, box(x0, y0, 0, x1, y1, 100)) == 0
    assert overlap(placed, box(-shells.CABLE_NOTCH_W / 2, 0, 0, shells.CABLE_NOTCH_W / 2, pm["wall"] + 0.3, 100)) == 0


def test_cable_can_pass_under_the_cover_to_the_notch(pm, base):
    seat = shells.cover_seat_z(pm)
    y = pm["wall"] + 1.0                       # just inside the rear wall, at the notch
    assert not solid_at(base, 0, y, seat - shells.LEDGE_H / 2)   # no ledge across the cable path


def test_a_cover_post_in_the_way_is_refused(pm, monkeypatch):
    monkeypatch.setattr(shells, "COVER_POST_XS", (60.0, 75.0))     # inside the battery pocket's reach
    with pytest.raises(ValueError, match="cover post"):
        shells.check_base_layout(pm)

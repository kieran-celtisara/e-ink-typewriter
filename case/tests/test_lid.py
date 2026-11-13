import pytest

from typecase import bezel, export, lid_back, lid_centre
from typecase.bed import fits_bed, size

from helpers import box, overlap, vol


def panel_box(p, grow_xy=0.0, extra_t=0.0):
    x0, y0, z0, x1, y1, z1 = lid_centre.panel_pocket_box(p)
    return box(x0 - grow_xy, y0 - grow_xy, z0 - extra_t, x1 + grow_xy, y1 + grow_xy, z1)


def test_centre_is_one_solid(p):
    assert len(lid_centre.build(p).solids().vals()) == 1


def test_centre_width(p):
    assert size(lid_centre.build(p))[0] == pytest.approx(p["lid_centre_w"], abs=0.5)


def test_centre_depth(p):
    assert size(lid_centre.build(p))[1] == pytest.approx(lid_centre.DEPTH(p))
    assert lid_centre.DEPTH(p) == 150.0


def test_all_three_fit_bed(p):
    for part in (lid_centre, bezel, lid_back):
        assert fits_bed(part.build(p)), part.__name__


def test_registered_for_export():
    assert {"lid_centre", "bezel", "lid_back"} <= set(export.PARTS)


def test_panel_centred_left_to_right(p):
    x0, _, _, x1, _, _ = lid_centre.panel_pocket_box(p)
    assert (x0 + x1) / 2 == pytest.approx(0.0)
    assert x1 - x0 == pytest.approx(p["panel_w"])


def test_centre_is_solid_behind_the_whole_panel(p):
    """No hole, slot or insert may open behind the glass."""
    x0, y0, _, x1, y1, _ = lid_centre.panel_pocket_box(p)
    slab = box(x0, y0, 0, x1, y1, p["wall"])
    assert overlap(lid_centre.build(p), slab) == pytest.approx(vol(slab), rel=1e-6)


def test_centre_does_not_enter_the_panel_space(p):
    assert overlap(lid_centre.build(p), panel_box(p, grow_xy=p["panel_gap"])) == 0


def test_pocket_clears_panel_by_the_gap(p):
    b = bezel.assembled(p)
    assert overlap(b, panel_box(p, grow_xy=p["panel_gap"] - 0.01)) == 0
    assert overlap(b, panel_box(p, grow_xy=p["panel_gap"] + 0.3)) > 0


def test_bezel_never_touches_thick_glass(p):
    b = bezel.assembled(p)
    assert overlap(b, panel_box(p, extra_t=0.15)) == 0
    assert overlap(b, panel_box(p, extra_t=p["glass_clearance"] + 0.2)) > 0


def test_bezel_rests_on_the_centre_piece_not_the_panel(p):
    _, _, z0, _, _, _ = size_box(bezel.assembled(p))
    lip_top = z0 + bezel.LIP_T
    assert -lip_top == pytest.approx(p["panel_t"] + p["glass_clearance"])


def size_box(wp):
    import cadquery as cq
    bb = cq.Compound.makeCompound(wp.vals()).BoundingBox()
    return bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax


def test_bezel_back_sits_flush_on_the_centre_front(p):
    assert size_box(bezel.assembled(p))[5] == pytest.approx(0.0)


def test_bezel_window_shows_all_of_the_display_and_hides_only_border(p):
    b = bezel.assembled(p)
    x0, y0, z0, x1, y1, z1 = lid_centre.panel_pocket_box(p)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    aw, ah = p["active_w"] / 2, p["active_h"] / 2
    through = (-10, 5)
    display = box(cx - aw, cy - ah, through[0], cx + aw, cy + ah, through[1])
    assert overlap(b, display) == 0
    border = box(x0 + 0.5, cy - 5, through[0], x0 + 2.5, cy + 5, through[1])
    assert overlap(b, border) > 0


def test_bezel_screws_are_outside_the_panel(p):
    x0, y0, _, x1, y1, _ = lid_centre.panel_pocket_box(p)
    clear = p["insert_m3_d"] / 2 + p["wall"]
    pts = lid_centre.bezel_screw_xy(p)
    assert len(pts) >= 6
    for x, y in pts:
        assert x < x0 - clear or x > x1 + clear or y < y0 - clear or y > y1 + clear


def test_bezel_and_centre_share_screw_positions(p):
    b = bezel.assembled(p)
    c = lid_centre.build(p)
    for x, y in lid_centre.bezel_screw_xy(p):
        pin = box(x - 0.5, y - 0.5, -10, x + 0.5, y + 0.5, p["wall"])
        assert overlap(b, pin) == 0, "bezel has no hole here"
        assert overlap(c, pin) == 0, "centre piece has no hole here"


def test_ribbon_has_a_way_through(p):
    c = lid_centre.build(p)
    x0, y0, x1, y1 = lid_centre.ribbon_slot_xy(p)
    slot = box(x0 + 0.1, y0 + 0.1, 0, x1 - 0.1, y1 - 0.1, p["wall"])
    assert overlap(c, slot) == 0
    assert x1 - x0 >= p["ribbon_w"] + 2
    _, py0, _, _, _, _ = lid_centre.panel_pocket_box(p)
    assert y1 <= py0 - 1.0, "slot must sit clear of the glass"
    channel = box(x0 + 0.1, y1, -p["panel_t"], x1 - 0.1, py0, 0)
    assert overlap(bezel.assembled(p), channel) == 0, "bezel must let the ribbon reach the slot"


def test_back_cover_matches_the_centre_body(p):
    bx, by, bz = size(lid_back.build(p))
    assert by == pytest.approx(lid_centre.DEPTH(p))
    assert bx == pytest.approx(lid_centre.body_w(p))


def test_bay_is_deep_enough_for_the_stack(p):
    assert size(lid_centre.build(p))[2] == pytest.approx(p["wall"] + p["stack_h"])

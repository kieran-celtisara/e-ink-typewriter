"""Closed-lid clearance, balance and hinge torque."""

import pytest

from typecase import assembly, bezel, shells


def test_closed_lid_clears_the_keycaps_including_the_bezel(p):
    assert assembly.closed_gap(p) >= assembly.MIN_GAP
    assert assembly.closed_gap(p) == pytest.approx(
        p["keycap_clearance"] - p["keycap_top_h"] - bezel.thickness(p)
    )


def test_the_old_22mm_clearance_would_have_hit_the_bezel(p):
    """Why keycap_clearance is 24: at 22 mm the bezel (2.5 mm proud of the lid) touches 20 mm keycaps."""
    assert assembly.closed_gap(p.with_values(keycap_clearance=22.0)) < 0


def test_base_is_tall_enough_for_the_clearance(p):
    plate = p["wall"] + p["standoff_h"] + p["pcb_t"] + p["plate_above_pcb"]
    assert shells.base_h(p) == pytest.approx(plate + p["keycap_clearance"])


def test_torque_formula_matches_the_plan():
    # 300 g lid, 150 mm deep: 0.3 kg x 7.5 cm x 1.2 = 2.7 kgf.cm
    assert assembly.hinge_torque_total(300.0, 150.0) == pytest.approx(2.7)


def test_axis_offset_lengthens_the_torque_lever():
    # 300 g lid, 150 mm deep, axis 7 mm behind: 0.3 kg x 8.2 cm x 1.2 = 2.952 kgf.cm
    assert assembly.hinge_torque_total(300.0, 150.0, 7.0) == pytest.approx(2.952)


def test_lever_signs_and_size(p):
    d, h = shells.outer_d(p), shells.lid_h(p)
    assert assembly.lid_lever_mm(p, 0) == pytest.approx(d / 2 + shells.HINGE_AXIS_BACK)   # shut: weight ahead of the axis
    assert assembly.lid_lever_mm(p, 90) == pytest.approx(-h / 2)     # upright: just behind it
    assert assembly.lid_lever_mm(p, 135) < 0                         # leaning back


def test_stable_at_the_open_angle(p):
    lid_g, base_g = assembly.masses(p)
    assert assembly.tip_margin_mm(p, p["open_angle_deg"], (lid_g, base_g)) > 5.0


def test_a_light_base_would_tip_back(p):
    assert assembly.tip_margin_mm(p, 135.0, (400.0, 100.0)) < 0


def test_worst_case_torque_is_not_far_above_the_simple_formula(p):
    lid_g, _ = assembly.masses(p)
    simple = assembly.hinge_torque_total(lid_g, shells.outer_d(p), shells.HINGE_AXIS_BACK)
    exact = (lid_g / 1000) * (assembly.worst_lever_mm(p) / 10) * assembly.SAFETY
    assert exact <= simple * 1.15


def test_masses_come_from_the_model_while_unweighed(p):
    lid_g, base_g = assembly.masses(p)
    assert 250 < lid_g < 700 and 600 < base_g < 1500
    assert p.status("lid_mass_g") == "estimated"
    assert "lid_electronics_g" in p.used() and "base_electronics_g" in p.used()

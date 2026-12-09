import cadquery as cq

from typecase.bed import fits_bed


def test_box_within_bed():
    assert fits_bed(cq.Workplane().box(200, 100, 10), "ender3")


def test_box_fits_when_turned():
    assert fits_bed(cq.Workplane().box(100, 205, 10), "ender3")


def test_box_too_wide():
    assert not fits_bed(cq.Workplane().box(220, 100, 10), "ender3")


def test_box_too_tall():
    assert not fits_bed(cq.Workplane().box(50, 50, 245), "ender3")


def test_two_bodies_measured_together():
    two = cq.Workplane().box(100, 50, 5).union(
        cq.Workplane().box(100, 50, 5).translate((150, 0, 0)), clean=False
    )
    assert not fits_bed(two, "ender3")


def test_default_profile_is_the_print_service():
    assert fits_bed(cq.Workplane().box(292, 160, 35))
    assert not fits_bed(cq.Workplane().box(292, 160, 35), "ender3")


def test_service_volume_still_has_a_limit():
    assert not fits_bed(cq.Workplane().box(340, 100, 10))
    assert fits_bed(cq.Workplane().box(240, 325, 10))      # turned 90 degrees

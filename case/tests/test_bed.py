import cadquery as cq

from typecase.bed import fits_bed


def test_box_within_bed():
    assert fits_bed(cq.Workplane().box(200, 100, 10))


def test_box_fits_when_turned():
    assert fits_bed(cq.Workplane().box(100, 205, 10))


def test_box_too_wide():
    assert not fits_bed(cq.Workplane().box(220, 100, 10))


def test_box_too_tall():
    assert not fits_bed(cq.Workplane().box(50, 50, 245))


def test_two_bodies_measured_together():
    two = cq.Workplane().box(100, 50, 5).union(
        cq.Workplane().box(100, 50, 5).translate((150, 0, 0)), clean=False
    )
    assert not fits_bed(two)

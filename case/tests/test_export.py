import cadquery as cq
import pytest

from typecase import export
from typecase.export import EstimatedDimensions, export_part


@pytest.fixture
def dummy(monkeypatch):
    def build(p):
        return cq.Workplane().box(p["panel_w"], 20, 5)

    monkeypatch.setitem(export.PARTS, "dummy", build)


def test_export_refuses_estimates(p, tmp_path, dummy):
    with pytest.raises(EstimatedDimensions) as e:
        export_part("dummy", p, tmp_path)
    assert e.value.names == ["panel_w"]
    assert list(tmp_path.iterdir()) == []


def test_export_draft_is_marked(p, tmp_path, dummy):
    path = export_part("dummy", p, tmp_path, allow_estimated=True)
    assert path.name == "DRAFT_dummy.stl"
    assert path.stat().st_size > 0


def test_export_measured_part_is_not_draft(p, tmp_path, monkeypatch):
    monkeypatch.setitem(
        export.PARTS, "solid", lambda p: cq.Workplane().box(p["lid_centre_w"], 20, 5)
    )
    path = export_part("solid", p, tmp_path)
    assert path.name == "solid.stl"
    assert (tmp_path / "solid.step").exists()


def test_export_refuses_oversize(p, tmp_path, monkeypatch):
    monkeypatch.setitem(export.PARTS, "big", lambda p: cq.Workplane().box(230, 20, 5))
    with pytest.raises(ValueError, match="bed"):
        export_part("big", p, tmp_path, allow_estimated=True)


def test_unknown_part_named_in_error(p, tmp_path):
    with pytest.raises(KeyError, match="nope"):
        export_part("nope", p, tmp_path)

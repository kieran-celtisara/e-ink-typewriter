import pytest

from typecase import params
from typecase.params import UnknownDimension


def test_reads_value_and_status(p):
    assert p["panel_w"] == 138.4
    assert p.status("panel_w") == "estimated"
    assert p.status("lid_centre_w") == "measured"


def test_unknown_name_raises(p):
    with pytest.raises(UnknownDimension):
        p["no_such_thing"]


def test_tracks_what_was_used(p):
    p.reset_used()
    p["wall"]
    p["panel_w"]
    assert p.used() == {"wall", "panel_w"}
    assert p.estimated(p.used()) == ["panel_w"]


def test_bad_status_rejected(tmp_path):
    f = tmp_path / "m.toml"
    f.write_text('[x]\nvalue = 1.0\nstatus = "guess"\nnote = ""\n')
    with pytest.raises(ValueError):
        params.load(f)


def test_every_seeded_dimension_has_a_note(p):
    assert all(p.note(n) for n in p.names())


def test_with_values_makes_a_changed_copy(p):
    q = p.with_values(panel_w=140.0)
    assert q["panel_w"] == 140.0 and p["panel_w"] == 138.4
    assert q.status("panel_w") == "estimated"
    with pytest.raises(UnknownDimension):
        p.with_values(nope=1.0)

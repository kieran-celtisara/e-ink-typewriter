from typewriter.autosave import AutosavePolicy


def test_saves_after_idle():
    p = AutosavePolicy()
    p.note_edit(0)
    assert p.should_save(2.9) is False
    assert p.should_save(3.0) is True


def test_saves_at_max_interval_while_typing():
    p = AutosavePolicy()
    for t in range(0, 15):
        p.note_edit(float(t))
    assert p.should_save(14.9) is False
    p.note_edit(15.0)
    assert p.should_save(15.0) is True


def test_note_saved_resets_until_next_edit():
    p = AutosavePolicy()
    p.note_edit(0)
    p.note_saved(3)
    assert p.should_save(100) is False
    p.note_edit(100)
    assert p.should_save(103) is True


def test_no_edit_never_saves():
    assert AutosavePolicy().should_save(1000) is False


def test_custom_intervals():
    p = AutosavePolicy(idle_s=1.0, max_s=2.0)
    p.note_edit(0)
    assert p.should_save(1.0) is True

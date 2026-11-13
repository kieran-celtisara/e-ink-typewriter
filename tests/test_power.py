from typewriter.power import safe_shutdown


def test_safe_shutdown_command():
    calls = []
    safe_shutdown(run=lambda cmd, check: calls.append((cmd, check)))
    assert calls == [(["sudo", "shutdown", "-h", "now"], True)]

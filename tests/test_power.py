from typewriter.power import safe_shutdown


def test_safe_shutdown_command_never_prompts_for_a_password():
    calls = []
    safe_shutdown(run=lambda cmd, check: calls.append((cmd, check)))
    assert calls == [(["sudo", "-n", "/usr/sbin/shutdown", "-h", "now"], True)]

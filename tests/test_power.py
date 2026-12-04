from typewriter.power import safe_shutdown


def test_safe_shutdown_command_never_prompts_for_a_password():
    calls = []
    safe_shutdown(run=lambda cmd, check: calls.append((cmd, check)))
    assert calls == [(["sudo", "-n", "/usr/sbin/shutdown", "-h", "now"], True)]


def test_run_with_timeout_returns_true_when_done():
    from typewriter.power import run_with_timeout

    assert run_with_timeout(lambda: None, 1.0) is True


def test_run_with_timeout_returns_false_when_the_function_hangs():
    import time

    from typewriter.power import run_with_timeout

    assert run_with_timeout(lambda: time.sleep(1.0), 0.05) is False


def test_run_with_timeout_returns_false_when_the_function_raises():
    from typewriter.power import run_with_timeout

    def fail():
        raise OSError("panel gone")

    assert run_with_timeout(fail, 1.0) is False

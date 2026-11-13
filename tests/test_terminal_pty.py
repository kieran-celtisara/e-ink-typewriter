import os
import select
import signal
import sys
import time

import pytest

pty = pytest.importorskip("pty")

CHILD = """
from typewriter.input_terminal import read_events
print("READY", flush=True)
for e in read_events(timeout=0.2):
    if e is not None:
        print("EVENT", type(e).__name__, getattr(e, "name", getattr(e, "text", "")), flush=True)
        break
"""


def read_until(fd, marker, timeout):
    out = b""
    end = time.time() + timeout
    while time.time() < end and marker not in out:
        if select.select([fd], [], [], 0.1)[0]:
            try:
                chunk = os.read(fd, 4096)
            except OSError:
                break
            out += chunk
    return out


@pytest.mark.parametrize(
    "keys, expected",
    [(b"\x0f", "open"), (b"\x13", "save"), (b"\x0e", "new"), (b"\x11", "quit")],
)
def test_control_keys_reach_the_app_through_a_real_terminal(keys, expected):
    pid, fd = pty.fork()
    if pid == 0:
        os.execv(sys.executable, [sys.executable, "-c", CHILD])
    try:
        assert b"READY" in read_until(fd, b"READY", 15)
        time.sleep(0.5)
        os.write(fd, keys)
        out = read_until(fd, b"EVENT", 5)
        assert f"EVENT Command {expected}".encode() in out
    finally:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
        os.close(fd)

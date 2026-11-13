import subprocess
from collections.abc import Callable


def safe_shutdown(run: Callable = subprocess.run) -> None:
    """Halt the Pi. Needs the narrow sudo rule in deploy/; never asks for a password."""
    run(["sudo", "-n", "/usr/sbin/shutdown", "-h", "now"], check=True)

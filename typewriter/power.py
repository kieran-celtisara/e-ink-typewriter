import subprocess
from collections.abc import Callable


def safe_shutdown(run: Callable = subprocess.run) -> None:
    """Halt the Pi. Needs the narrow sudo rule in deploy/."""
    run(["sudo", "shutdown", "-h", "now"], check=True)

import subprocess
import threading
from collections.abc import Callable


def safe_shutdown(run: Callable = subprocess.run) -> None:
    """Halt the Pi. Needs the narrow sudo rule in deploy/; never asks for a password."""
    run(["sudo", "-n", "/usr/sbin/shutdown", "-h", "now"], check=True)


def run_with_timeout(fn: Callable[[], None], seconds: float) -> bool:
    """Run fn on a helper thread; True if it finished in time without raising."""
    ok: list[bool] = []

    def target() -> None:
        try:
            fn()
        except Exception:
            return
        ok.append(True)

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(seconds)
    return bool(ok)

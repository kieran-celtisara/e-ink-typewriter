"""Two-way Google Drive sync through `rclone bisync`.

The exact rclone message strings used below to tell conflicts, going offline and a missing
first run apart come from rclone's documentation; confirm them against a real run on the Pi
(docs/pi-acceptance-checklist.md) and adjust `_classify` if they differ.
"""

import argparse
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from typewriter import config

_FILTER_FILE = Path(__file__).parent.parent / "deploy" / "rclone-filter.txt"
_TIMEOUT_S = 600
_OFFLINE = ("no such host", "dial tcp", "network is unreachable", "i/o timeout", "temporary failure in name resolution")


@dataclass(frozen=True)
class SyncResult:
    state: str  # "ok", "conflict", "offline", "setup", "error" or "n/a"
    detail: str


def ntp_synchronised(run: Callable = subprocess.run) -> bool:
    """True once the Pi's clock has been set from the network (it has no battery clock)."""
    try:
        result = run(
            ["timedatectl", "show", "-p", "NTPSynchronized", "--value"],
            capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0 and result.stdout.strip() == "yes"


def _classify(code: int, output: str) -> SyncResult:
    text = output.lower()
    first = next((line for line in output.strip().splitlines() if line.strip()), "")
    if code == 0:
        return SyncResult("conflict", first) if "conflict" in text else SyncResult("ok", "")
    if "--resync" in text:
        return SyncResult("setup", first)
    if any(marker in text for marker in _OFFLINE):
        return SyncResult("offline", first)
    return SyncResult("error", first or f"rclone exited {code}")


class Syncer:
    def __init__(
        self,
        local: Path,
        remote: str = config.SYNC_REMOTE,
        filter_file: Path = _FILTER_FILE,
        run: Callable = subprocess.run,
        clock_ok: Callable[[], bool] = ntp_synchronised,
    ) -> None:
        self._local, self._remote, self._filter, self._run = Path(local), remote, filter_file, run
        self._clock_ok = clock_ok

    def _bisync(self, *extra: str) -> SyncResult:
        if not self._clock_ok():
            return SyncResult("offline", "clock not set from the network yet")
        argv = [
            "rclone", "bisync", str(self._local), self._remote,
            "--drive-skip-gdocs", "--max-delete", "25", "--conflict-suffix", "conflict",
            "--resilient", "--recover", "--filter-from", str(self._filter), *extra,
        ]
        try:
            result = self._run(argv, capture_output=True, text=True, timeout=_TIMEOUT_S)
        except FileNotFoundError:
            return SyncResult("n/a", "rclone is not installed")
        except subprocess.TimeoutExpired:
            return SyncResult("offline", "sync timed out")
        except (OSError, subprocess.SubprocessError) as exc:
            return SyncResult("error", type(exc).__name__)
        return _classify(result.returncode, (result.stdout or "") + "\n" + (result.stderr or ""))

    def sync(self) -> SyncResult:
        return self._bisync()

    def init(self) -> SyncResult:
        """The first run: merges both sides. Never run automatically."""
        return self._bisync("--resync")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m typewriter.sync")
    parser.add_argument("--init", action="store_true", required=True, help="first sync: merge ~/writing with Drive")
    parser.add_argument("--dir", type=Path, default=config.WRITING_DIR)
    args = parser.parse_args(argv)
    result = Syncer(args.dir).init()
    print(f"{result.state}: {result.detail}".rstrip(": "))
    return 0 if result.state in ("ok", "conflict") else 1


if __name__ == "__main__":
    sys.exit(main())

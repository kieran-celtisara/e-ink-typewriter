"""Two-way Google Drive sync through `rclone bisync`.

The exact rclone message strings used below to tell conflicts, going offline and a missing
first run apart come from rclone's documentation; confirm them against a real run on the Pi
(docs/pi-acceptance-checklist.md) and adjust `_classify` if they differ.
"""

import argparse
import queue
import subprocess
import sys
import threading
from datetime import datetime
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
    if any(marker in text for marker in _OFFLINE):
        return SyncResult("offline", first)
    if "must run --resync" in text:
        return SyncResult("setup", first)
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
            "--resilient", "--recover", "--max-lock", "2m", "--filters-file", str(self._filter), *extra,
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

    def sync(self, force: bool = False) -> SyncResult:
        """One sync. `force` lifts the delete safety, for the run right after the user deleted a file."""
        return self._bisync("--force") if force else self._bisync()

    def init(self) -> SyncResult:
        """The first run: merges both sides, the newer copy winning. Never run automatically."""
        return self._bisync("--resync", "--resync-mode", "newer")


class SyncRunner:
    """Decides when to sync and runs it on a background thread so typing never waits.

    The app calls `tick()` regularly; it starts a run when one is due and hands back a
    finished result exactly once.
    """

    def __init__(
        self,
        syncer: Syncer,
        min_gap_s: float = config.SYNC_MIN_GAP_S,
        poll_s: float = config.SYNC_POLL_S,
        now_hhmm: Callable[[], str] = lambda: f"{datetime.now():%H:%M}",
    ) -> None:
        self._syncer, self._min_gap, self._poll, self._now_hhmm = syncer, min_gap_s, poll_s, now_hhmm
        self._results: queue.Queue[SyncResult] = queue.Queue()
        self._running = False
        self._saved = False
        self._requested = False
        self._force = False
        self._wifi_was_up = False
        self._last_start: float | None = None
        self.label = "sync off"

    def note_saved(self) -> None:
        self._saved = True

    def request_now(self, force: bool = False) -> None:
        self._requested = True
        self._force = self._force or force

    def tick(self, now: float, wifi_connected: bool) -> SyncResult | None:
        finished = None
        try:
            finished = self._results.get_nowait()
        except queue.Empty:
            pass
        if finished is not None:
            self._running = False
            self.label = self._label_for(finished.state)
            if finished.state in ("offline", "error"):
                self._saved = True  # try again once the gap has passed
        just_connected = wifi_connected and not self._wifi_was_up
        self._wifi_was_up = wifi_connected
        if wifi_connected and not self._running and self._due(now, just_connected):
            self._start(now)
        return finished

    def _due(self, now: float, just_connected: bool) -> bool:
        if just_connected or self._requested:
            return True
        if self._last_start is None:
            return self._saved
        waited = now - self._last_start
        return (self._saved and waited >= self._min_gap) or waited >= self._poll

    def _start(self, now: float) -> None:
        self._running, self._saved, self._requested = True, False, False
        force, self._force = self._force, False
        self._last_start = now
        self.label = "sync ..."

        def work() -> None:
            try:
                result = self._syncer.sync(force=force)
            except Exception as exc:
                result = SyncResult("error", type(exc).__name__)
            self._results.put(result)

        threading.Thread(target=work, daemon=True).start()

    def _label_for(self, state: str) -> str:
        return {
            "ok": f"sync {self._now_hhmm()}",
            "conflict": "sync !",
            "error": "sync !",
            "setup": "sync setup",
        }.get(state, "sync off")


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

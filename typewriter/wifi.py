"""WiFi through NetworkManager's nmcli: scan, connect, and a background state label."""

import subprocess
import threading
from collections.abc import Callable
from dataclasses import dataclass

_TIMEOUT_S = 30


@dataclass(frozen=True)
class Network:
    ssid: str
    signal: int
    secured: bool


def _split_terse(line: str) -> list[str]:
    """Split an nmcli -t line on unescaped colons and unescape \\: and \\\\."""
    fields, current, i = [], [], 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line):
            current.append(line[i + 1])
            i += 2
            continue
        if ch == ":":
            fields.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    fields.append("".join(current))
    return fields


class Wifi:
    def __init__(self, run: Callable = subprocess.run) -> None:
        self._run = run
        self.last_error: str | None = None  # why the latest scan found nothing, if it failed

    def _nmcli(self, *args: str):
        return self._run(["nmcli", *args], capture_output=True, text=True, timeout=_TIMEOUT_S)

    def scan(self) -> list[Network]:
        """Visible networks, strongest first, one per name."""
        self.last_error = None
        try:
            result = self._nmcli("-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes")
        except (OSError, subprocess.SubprocessError) as exc:
            self.last_error = type(exc).__name__
            return []
        if result.returncode != 0:
            lines = (result.stderr or result.stdout or "").strip().splitlines()
            self.last_error = lines[0] if lines else f"nmcli exited {result.returncode}"
            return []
        best: dict[str, Network] = {}
        for line in result.stdout.splitlines():
            fields = _split_terse(line)
            if len(fields) < 3 or not fields[0]:
                continue
            try:
                signal = int(fields[1])
            except ValueError:
                signal = 0
            net = Network(fields[0], signal, bool(fields[2].strip()))
            if net.ssid not in best or net.signal > best[net.ssid].signal:
                best[net.ssid] = net
        return sorted(best.values(), key=lambda n: -n.signal)

    def connect(self, ssid: str, password: str | None) -> tuple[bool, str]:
        """Join a network; the message never contains the password."""
        args = ["dev", "wifi", "connect", ssid]
        if password:
            args += ["password", password]
        try:
            result = self._nmcli(*args)
        except (OSError, subprocess.SubprocessError) as exc:
            return False, f"wifi failed: {type(exc).__name__}"
        if result.returncode == 0:
            return True, f"connected {ssid}"
        reason = (result.stderr or result.stdout or "").strip().splitlines()
        text = reason[0] if reason else "unknown error"
        if password:
            text = text.replace(password, "***")
        return False, f"wifi failed: {text}"

    def state(self) -> str:
        """'wifi <ssid>' when connected, 'wifi off' when not, 'wifi n/a' if nmcli does not work."""
        try:
            result = self._nmcli("-t", "-f", "ACTIVE,SSID", "dev", "wifi", "list", "--rescan", "no")
        except (OSError, subprocess.SubprocessError):
            return "wifi n/a"
        if result.returncode != 0:
            return "wifi n/a"
        for line in result.stdout.splitlines():
            fields = _split_terse(line)
            if len(fields) >= 2 and fields[0] == "yes" and fields[1]:
                return f"wifi {fields[1]}"
        return "wifi off"


class WifiMonitor:
    """Keeps `label` up to date by asking nmcli every `every_s` seconds on a background thread."""

    def __init__(self, wifi: Wifi, every_s: float = 30.0) -> None:
        self._wifi = wifi
        self._every_s = every_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self.label = "wifi ..."

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(2.0)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.label = self._wifi.state()
            except Exception:
                self.label = "wifi n/a"
            self._stop.wait(self._every_s)

import os
import select
import sys
import termios
from collections.abc import Iterator

from typewriter.keys import Char, Command, Event

_CTRL_BYTES = {
    0x13: "save",
    0x0F: "open",
    0x0E: "new",
    0x11: "quit",
    0x17: "wifi",
    0x19: "sync",
    0x04: "trash",
}

_CSI_FINAL = {
    ord("A"): "up",
    ord("B"): "down",
    ord("C"): "right",
    ord("D"): "left",
    ord("H"): "home",
    ord("F"): "end",
}

_CSI_TILDE = {b"3": "delete", b"5": "pageup", b"6": "pagedown"}


def decode_terminal(data: bytes) -> list[Event]:
    """Decode raw terminal bytes (ASCII, control keys, arrow sequences)."""
    events: list[Event] = []
    i = 0
    n = len(data)
    while i < n:
        b = data[i]
        if b == 0x1B:
            if i + 2 < n and data[i + 1] == ord("[") and data[i + 2] in _CSI_FINAL:
                events.append(Command(_CSI_FINAL[data[i + 2]]))
                i += 3
                continue
            if i + 3 < n and data[i + 1] == ord("[") and data[i + 3] == ord("~"):
                name = _CSI_TILDE.get(data[i + 2 : i + 3])
                if name:
                    events.append(Command(name))
                i += 4
                continue
            events.append(Command("escape"))
            i += 1
        elif b in (0x7F, 0x08):
            events.append(Command("backspace"))
            i += 1
        elif b in (0x0D, 0x0A):
            events.append(Command("enter"))
            i += 1
        elif b in _CTRL_BYTES:
            events.append(Command(_CTRL_BYTES[b]))
            i += 1
        elif 0x20 <= b <= 0x7E:
            events.append(Char(chr(b)))
            i += 1
        else:
            i += 1
    return events


def read_events(timeout: float = 0.5) -> Iterator[Event | None]:
    """Yield events typed in the terminal; yield None when idle for `timeout`.

    Puts the terminal in raw-ish mode (no echo, no line buffering, no flow
    control so Ctrl+S and Ctrl+Q arrive) and restores it on exit.
    """
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    raw = termios.tcgetattr(fd)
    raw[0] &= ~(termios.IXON | termios.ICRNL | termios.INLCR)
    raw[3] &= ~(termios.ICANON | termios.ECHO | termios.IEXTEN)
    raw[6][termios.VMIN] = 1
    raw[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSADRAIN, raw)
    try:
        while True:
            ready, _, _ = select.select([fd], [], [], timeout)
            if not ready:
                yield None
                continue
            data = os.read(fd, 64)
            if not data:
                return
            yield from decode_terminal(data)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)

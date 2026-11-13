import select
from collections.abc import Iterator

from typewriter.keys import Event, KeyDecoder


def key_name(entry) -> str | None:
    """evdev gives a name, a list of alias names, or nothing for a key code."""
    if isinstance(entry, (list, tuple)):
        return entry[0] if entry else None
    return entry


def _find_keyboard(evdev):
    from evdev import ecodes

    needed = {ecodes.KEY_A, ecodes.KEY_ENTER, ecodes.KEY_SPACE}
    for path in evdev.list_devices():
        device = evdev.InputDevice(path)
        if needed <= set(device.capabilities().get(ecodes.EV_KEY, [])):
            return device
    raise RuntimeError("no keyboard found")


def read_events(timeout: float = 0.5) -> Iterator[Event | None]:
    """Yield events from the USB keyboard; yield None when idle for `timeout`.

    Linux only (needs the `evdev` package and access to /dev/input). The
    keyboard is grabbed so keystrokes do not also reach the Pi's console.
    """
    import evdev
    from evdev import ecodes

    device = _find_keyboard(evdev)
    decoder = KeyDecoder()
    device.grab()
    try:
        while True:
            ready, _, _ = select.select([device.fd], [], [], timeout)
            if not ready:
                yield None
                continue
            for raw in device.read():
                if raw.type != ecodes.EV_KEY:
                    continue
                name = key_name(ecodes.KEY.get(raw.code))
                if name:
                    yield from decoder.feed(name, raw.value)
    finally:
        device.ungrab()

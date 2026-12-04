import importlib
import select
import time
from collections.abc import Iterator

from typewriter.keys import Event, KeyDecoder


def key_name(entry) -> str | None:
    """evdev gives a name, a list of alias names, or nothing for a key code."""
    if isinstance(entry, (list, tuple)):
        return entry[0] if entry else None
    return entry


def _is_keyboard(device, ecodes) -> bool:
    needed = {ecodes.KEY_A, ecodes.KEY_ENTER, ecodes.KEY_SPACE}
    return needed <= set(device.capabilities().get(ecodes.EV_KEY, []))


def _close(device) -> None:
    for action in (device.ungrab, device.close):
        try:
            action()
        except OSError:
            pass


def _open_keyboard(evdev):
    """Find a keyboard, grab it, and return it; None if there is none right now."""
    ecodes = evdev.ecodes
    for path in evdev.list_devices():
        try:
            device = evdev.InputDevice(path)
        except OSError:
            continue
        try:
            if _is_keyboard(device, ecodes):
                device.grab()
                return device
        except OSError:
            _close(device)
            continue
        try:
            device.close()
        except OSError:
            pass
    return None


def read_events(timeout: float = 0.5, evdev_module=None) -> Iterator[Event | None]:
    """Yield events from the USB keyboard; yield None when idle for `timeout`.

    Linux only (needs the `evdev` package and access to /dev/input). The
    keyboard is grabbed so keystrokes do not also reach the Pi's console.
    If there is no keyboard, or it is unplugged, this keeps yielding None and
    looks for a keyboard again, so the app never has to exit for want of one.
    """
    evdev = evdev_module if evdev_module is not None else importlib.import_module("evdev")
    ecodes = evdev.ecodes
    decoder = KeyDecoder()
    device = None
    try:
        while True:
            if device is None:
                device = _open_keyboard(evdev)
                if device is None:
                    yield None
                    time.sleep(timeout)
                    continue
                decoder = KeyDecoder()
            try:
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
                # Nothing more waiting: tell the app now, not after the idle timeout.
                if not select.select([device.fd], [], [], 0)[0]:
                    yield None
            except BlockingIOError:
                continue
            except OSError:
                _close(device)
                device = None
                yield None
    finally:
        if device is not None:
            _close(device)

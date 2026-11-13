import os
import types

from typewriter.input_evdev import read_events
from typewriter.keys import Char

KEY_A, KEY_ENTER, KEY_SPACE = 30, 28, 57


class Ev:
    def __init__(self, type, code, value):
        self.type, self.code, self.value = type, code, value


class FakeDevice:
    def __init__(self, fail=False, pending=()):
        self.r, self.w = os.pipe()
        self.fd = self.r
        self.fail = fail
        self.pending = list(pending)
        self.grabbed = False
        self.closed = False

    def capabilities(self):
        return {1: [KEY_A, KEY_ENTER, KEY_SPACE]}

    def grab(self):
        self.grabbed = True

    def ungrab(self):
        self.grabbed = False

    def close(self):
        self.closed = True

    def wake(self):
        os.write(self.w, b"x")

    def read(self):
        os.read(self.r, 1)
        if self.fail:
            raise OSError(19, "No such device")
        return self.pending


def fake_evdev(devices):
    ecodes = types.SimpleNamespace(
        EV_KEY=1, KEY_A=KEY_A, KEY_ENTER=KEY_ENTER, KEY_SPACE=KEY_SPACE, KEY={KEY_A: "KEY_A"}
    )
    return types.SimpleNamespace(
        ecodes=ecodes,
        list_devices=lambda: list(devices),
        InputDevice=lambda path: devices[path],
    )


def test_no_keyboard_yields_idle_instead_of_exiting():
    gen = read_events(timeout=0.01, evdev_module=fake_evdev({}))
    assert next(gen) is None
    assert next(gen) is None


def test_keyboard_events_are_decoded_and_released_on_close():
    dev = FakeDevice(pending=[Ev(1, KEY_A, 1)])
    gen = read_events(timeout=0.2, evdev_module=fake_evdev({"/dev/input/event0": dev}))
    dev.wake()
    assert next(gen) == Char("a")
    assert dev.grabbed is True
    gen.close()
    assert dev.grabbed is False
    assert dev.closed is True


def test_unplugged_keyboard_is_survived_and_found_again():
    dead = FakeDevice(fail=True)
    devices = {"/dev/input/event0": dead}
    gen = read_events(timeout=0.2, evdev_module=fake_evdev(devices))
    dead.wake()
    assert next(gen) is None
    assert dead.closed is True
    assert dead.grabbed is False
    back = FakeDevice(pending=[Ev(1, KEY_A, 1)])
    devices["/dev/input/event0"] = back
    back.wake()
    assert next(gen) == Char("a")

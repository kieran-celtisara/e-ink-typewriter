from dataclasses import dataclass


@dataclass(frozen=True)
class Char:
    text: str


@dataclass(frozen=True)
class Command:
    name: str


Event = Char | Command

COMMANDS = {
    "save", "open", "new", "quit", "wifi", "sync", "trash", "enter", "backspace", "delete",
    "left", "right", "up", "down", "home", "end", "pageup", "pagedown",
    "escape",
}

_SHIFTS = {"KEY_LEFTSHIFT", "KEY_RIGHTSHIFT"}
_CTRLS = {"KEY_LEFTCTRL", "KEY_RIGHTCTRL"}

_CTRL_COMMANDS = {
    "KEY_S": "save",
    "KEY_O": "open",
    "KEY_N": "new",
    "KEY_Q": "quit",
    "KEY_W": "wifi",
    "KEY_Y": "sync",
    "KEY_D": "trash",
}

_COMMAND_KEYS = {
    "KEY_ENTER": "enter",
    "KEY_KPENTER": "enter",
    "KEY_BACKSPACE": "backspace",
    "KEY_DELETE": "delete",
    "KEY_LEFT": "left",
    "KEY_RIGHT": "right",
    "KEY_UP": "up",
    "KEY_DOWN": "down",
    "KEY_HOME": "home",
    "KEY_END": "end",
    "KEY_PAGEUP": "pageup",
    "KEY_PAGEDOWN": "pagedown",
    "KEY_ESC": "escape",
}

# US layout: key name -> (plain, shifted)
_SYMBOLS: dict[str, tuple[str, str]] = {
    "KEY_1": ("1", "!"), "KEY_2": ("2", "@"), "KEY_3": ("3", "#"),
    "KEY_4": ("4", "$"), "KEY_5": ("5", "%"), "KEY_6": ("6", "^"),
    "KEY_7": ("7", "&"), "KEY_8": ("8", "*"), "KEY_9": ("9", "("),
    "KEY_0": ("0", ")"),
    "KEY_MINUS": ("-", "_"), "KEY_EQUAL": ("=", "+"),
    "KEY_LEFTBRACE": ("[", "{"), "KEY_RIGHTBRACE": ("]", "}"),
    "KEY_SEMICOLON": (";", ":"), "KEY_APOSTROPHE": ("'", '"'),
    "KEY_GRAVE": ("`", "~"), "KEY_BACKSLASH": ("\\", "|"),
    "KEY_COMMA": (",", "<"), "KEY_DOT": (".", ">"), "KEY_SLASH": ("/", "?"),
    "KEY_SPACE": (" ", " "),
}

_LETTERS = {f"KEY_{c.upper()}": c for c in "abcdefghijklmnopqrstuvwxyz"}


class KeyDecoder:
    """Turns Linux key events (name, value) into Char/Command events.

    value: 1 press, 0 release, 2 auto-repeat. US keyboard layout.
    """

    def __init__(self) -> None:
        self._shift: set[str] = set()
        self._ctrl: set[str] = set()
        self._caps = False

    def feed(self, key_name: str, value: int) -> list[Event]:
        if key_name in _SHIFTS:
            (self._shift.discard if value == 0 else self._shift.add)(key_name)
            return []
        if key_name in _CTRLS:
            (self._ctrl.discard if value == 0 else self._ctrl.add)(key_name)
            return []
        if key_name == "KEY_CAPSLOCK":
            if value == 1:
                self._caps = not self._caps
            return []
        if value == 0:
            return []
        if self._ctrl:
            command = _CTRL_COMMANDS.get(key_name)
            if command and value == 1:
                return [Command(command)]
            return []
        if key_name in _COMMAND_KEYS:
            return [Command(_COMMAND_KEYS[key_name])]
        shift = bool(self._shift)
        if key_name in _LETTERS:
            letter = _LETTERS[key_name]
            return [Char(letter.upper() if shift != self._caps else letter)]
        if key_name in _SYMBOLS:
            plain, shifted = _SYMBOLS[key_name]
            return [Char(shifted if shift else plain)]
        return []

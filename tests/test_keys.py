from typewriter.input_terminal import decode_terminal
from typewriter.keys import Char, Command, KeyDecoder


def press(d, name):
    return d.feed(name, 1)


def test_letters_and_shift():
    d = KeyDecoder()
    assert press(d, "KEY_A") == [Char("a")]
    assert press(d, "KEY_LEFTSHIFT") == []
    assert press(d, "KEY_A") == [Char("A")]
    assert d.feed("KEY_LEFTSHIFT", 0) == []
    assert press(d, "KEY_A") == [Char("a")]


def test_key_release_gives_nothing():
    d = KeyDecoder()
    assert d.feed("KEY_A", 0) == []


def test_shift_symbols_us_layout():
    d = KeyDecoder()
    assert press(d, "KEY_APOSTROPHE") == [Char("'")]
    assert press(d, "KEY_RIGHTSHIFT") == []
    assert press(d, "KEY_1") == [Char("!")]
    assert press(d, "KEY_2") == [Char("@")]
    assert press(d, "KEY_APOSTROPHE") == [Char('"')]
    assert press(d, "KEY_MINUS") == [Char("_")]
    assert press(d, "KEY_SEMICOLON") == [Char(":")]


def test_space_and_digits():
    d = KeyDecoder()
    assert press(d, "KEY_SPACE") == [Char(" ")]
    assert press(d, "KEY_0") == [Char("0")]


def test_ctrl_commands():
    d = KeyDecoder()
    assert press(d, "KEY_LEFTCTRL") == []
    assert press(d, "KEY_S") == [Command("save")]
    assert press(d, "KEY_O") == [Command("open")]
    assert press(d, "KEY_N") == [Command("new")]
    assert press(d, "KEY_Q") == [Command("quit")]
    assert press(d, "KEY_A") == []
    assert d.feed("KEY_LEFTCTRL", 0) == []
    assert press(d, "KEY_A") == [Char("a")]


def test_repeat_events():
    d = KeyDecoder()
    assert d.feed("KEY_BACKSPACE", 2) == [Command("backspace")]
    assert d.feed("KEY_A", 2) == [Char("a")]
    press(d, "KEY_LEFTCTRL")
    assert d.feed("KEY_S", 2) == []


def test_capslock_only_affects_letters():
    d = KeyDecoder()
    assert press(d, "KEY_CAPSLOCK") == []
    assert press(d, "KEY_A") == [Char("A")]
    assert press(d, "KEY_1") == [Char("1")]
    press(d, "KEY_LEFTSHIFT")
    assert press(d, "KEY_A") == [Char("a")]
    d.feed("KEY_LEFTSHIFT", 0)
    press(d, "KEY_CAPSLOCK")
    assert press(d, "KEY_A") == [Char("a")]


def test_navigation_keys():
    d = KeyDecoder()
    assert press(d, "KEY_LEFT") == [Command("left")]
    assert press(d, "KEY_ENTER") == [Command("enter")]
    assert press(d, "KEY_ESC") == [Command("escape")]
    assert press(d, "KEY_PAGEUP") == [Command("pageup")]
    assert press(d, "KEY_DELETE") == [Command("delete")]


def test_unknown_key_gives_nothing():
    d = KeyDecoder()
    assert press(d, "KEY_F13") == []


def test_decode_terminal():
    assert decode_terminal(b"a\x7f\r") == [
        Char("a"),
        Command("backspace"),
        Command("enter"),
    ]
    assert decode_terminal(b"\x13") == [Command("save")]
    assert decode_terminal(b"\x1b[D") == [Command("left")]
    assert decode_terminal(b"\x1b[A\x1b[B") == [Command("up"), Command("down")]
    assert decode_terminal(b"\x1b") == [Command("escape")]
    assert decode_terminal(b"Hi!") == [Char("H"), Char("i"), Char("!")]
    assert decode_terminal(b"\x0f\x0e\x11") == [
        Command("open"),
        Command("new"),
        Command("quit"),
    ]


def test_ctrl_w_is_the_wifi_command():
    decoder = KeyDecoder()
    decoder.feed("KEY_LEFTCTRL", 1)
    assert decoder.feed("KEY_W", 1) == [Command("wifi")]
    assert decode_terminal(b"\x17") == [Command("wifi")]


def test_ctrl_y_is_the_sync_command():
    decoder = KeyDecoder()
    decoder.feed("KEY_LEFTCTRL", 1)
    assert decoder.feed("KEY_Y", 1) == [Command("sync")]
    assert decode_terminal(b"\x19") == [Command("sync")]


def test_ctrl_d_is_the_trash_command():
    decoder = KeyDecoder()
    decoder.feed("KEY_LEFTCTRL", 1)
    assert decoder.feed("KEY_D", 1) == [Command("trash")]
    assert decode_terminal(b"\x04") == [Command("trash")]

import argparse
from collections.abc import Iterable
from pathlib import Path

from typewriter import config
from typewriter.app import App
from typewriter.display import Display, ImageFileDisplay
from typewriter.fonts import load_font


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="typewriter")
    parser.add_argument("--dir", type=Path, default=config.WRITING_DIR)
    parser.add_argument("--display", choices=["image", "it8951"], default="image")
    parser.add_argument("--image-path", default="out.png")
    parser.add_argument("--input", choices=["terminal", "evdev"], default="terminal")
    return parser.parse_args(argv)


def _make_display(args: argparse.Namespace) -> Display:
    if args.display == "it8951":
        try:
            from typewriter.display_it8951 import IT8951Display
        except ImportError:
            raise SystemExit("The IT8951 panel backend is not built yet (v1b).")
        return IT8951Display(vcom=-2.81)
    return ImageFileDisplay(Path(args.image_path))


def _make_events(args: argparse.Namespace) -> Iterable:
    if args.input == "evdev":
        from typewriter.input_evdev import read_events
    else:
        from typewriter.input_terminal import read_events
    return read_events()


def main(argv: list[str] | None = None, events: Iterable | None = None) -> int:
    args = parse_args(argv)
    display = _make_display(args)
    app = App(args.dir, display, load_font(config.FONT_PX))
    source = events if events is not None else _make_events(args)
    try:
        for event in source:
            if event is not None:
                app.handle(event)
            app.tick()
    except KeyboardInterrupt:
        pass
    finally:
        if app.buffer.dirty:
            app.save()
        display.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

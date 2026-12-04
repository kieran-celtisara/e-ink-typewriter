import argparse
import signal
from collections.abc import Iterable
from pathlib import Path

from typewriter import config, power
from typewriter.app import App
from typewriter.display import Display, ImageFileDisplay
from typewriter.fonts import load_font
from typewriter.splash import load_splash
from typewriter.sync import Syncer, SyncRunner
from typewriter.wifi import Wifi, WifiMonitor


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="typewriter")
    parser.add_argument("--dir", type=Path, default=config.WRITING_DIR)
    parser.add_argument("--display", choices=["image", "it8951"], default="image")
    parser.add_argument("--image-path", default="out.png")
    parser.add_argument("--input", choices=["terminal", "evdev"], default="terminal")
    return parser.parse_args(argv)


def _make_display(args: argparse.Namespace) -> Display:
    if args.display == "it8951":
        from typewriter.display_it8951 import A2, DU, IT8951Display

        modes = {"DU": DU, "A2": A2}
        if config.PANEL_FAST_MODE not in modes:
            raise SystemExit(f"PANEL_FAST_MODE must be one of {sorted(modes)}, not {config.PANEL_FAST_MODE!r}")
        try:
            return IT8951Display(vcom=config.PANEL_VCOM, fast_mode=modes[config.PANEL_FAST_MODE])
        except ImportError:
            raise SystemExit('The panel needs the Pi extras: pip install -e ".[pi]"') from None
    return ImageFileDisplay(Path(args.image_path))


def _make_events(args: argparse.Namespace) -> Iterable:
    if args.input == "evdev":
        from typewriter.input_evdev import read_events
    else:
        from typewriter.input_terminal import read_events
    return read_events()


def _raise_interrupt(signum, frame):
    raise KeyboardInterrupt


def _catch_stop_signals() -> dict:
    """Turn SIGTERM/SIGHUP into a clean exit so unsaved text is written first."""
    previous = {}
    for name in ("SIGTERM", "SIGHUP"):
        sig = getattr(signal, name, None)
        if sig is None:
            continue
        try:
            previous[sig] = signal.signal(sig, _raise_interrupt)
        except ValueError:  # not the main thread
            pass
    return previous


def main(argv: list[str] | None = None, events: Iterable | None = None) -> int:
    args = parse_args(argv)
    display = _make_display(args)
    stop: list[bool] = []
    # The real shutdown only runs with the keyboard attached to the Pi.
    # From a terminal, "Shut down" just ends the program.
    shutdown = power.safe_shutdown if args.input == "evdev" else (lambda: stop.append(True))
    # The splash belongs to the real device; scripted and terminal runs start straight in the editor.
    splash = load_splash(display.size, config.SPLASH_CAT, config.SPLASH_TITLE) if args.display == "it8951" else None
    monitor = WifiMonitor(Wifi(), config.WIFI_POLL_S) if args.display == "it8951" else None
    if monitor:
        monitor.start()
    wifi_label = (lambda: monitor.label) if monitor else (lambda: "wifi -")
    app = App(
        args.dir, display, load_font(config.FONT_PX), shutdown=shutdown, splash=splash,
        wifi_label=wifi_label, wifi=Wifi() if monitor else None,
        sync=SyncRunner(Syncer(args.dir)) if monitor else None,
    )
    source = events if events is not None else _make_events(args)
    previous = _catch_stop_signals()
    try:
        for event in source:
            if event is not None:
                app.handle(event, render=False)
            else:
                app.flush()  # input is idle: draw once for the whole burst
            app.tick()
            if stop:
                break
        app.flush()
    except KeyboardInterrupt:
        pass
    finally:
        if monitor:
            monitor.stop()
        if app.buffer.dirty:
            app.save()
        if app.screen != "bye":
            display.close()  # after a shutdown the panel is already blanked and asleep
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Boot splash frames: the pixel cat over the title, black on white, sized for the panel."""

from pathlib import Path

from PIL import Image, ImageSequence

_CAT_HEIGHT_SHARE = 0.5  # the cat is about half the screen tall
_TITLE_SCALE = 2
_GAP = 40


def _to_black_and_white(frame: Image.Image) -> Image.Image:
    return frame.convert("L").point(lambda v: 0 if v < 128 else 255)


def load_splash(size: tuple[int, int], cat_path: Path, title_path: Path) -> list[Image.Image] | None:
    """One panel-sized image per cat frame, or None if either file is missing or unreadable."""
    try:
        with Image.open(cat_path) as gif:
            cats = [_to_black_and_white(f) for f in ImageSequence.Iterator(gif)]
        with Image.open(title_path) as raw:
            rgba = raw.convert("RGBA")
        backdrop = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        title = _to_black_and_white(Image.alpha_composite(backdrop, rgba))
    except (OSError, ValueError):  # Image.UnidentifiedImageError is an OSError
        return None
    if not cats:
        return None

    # Crop every frame to the box that holds the cat in any of them, so it stays put.
    box = None
    for cat in cats:
        found = cat.point(lambda v: 255 if v == 0 else 0).getbbox()
        if found:
            box = found if box is None else (
                min(box[0], found[0]), min(box[1], found[1]), max(box[2], found[2]), max(box[3], found[3])
            )
    if box is None:
        return None
    width, height = size
    factor = _CAT_HEIGHT_SHARE * height / (box[3] - box[1])
    cat_size = (round((box[2] - box[0]) * factor), round((box[3] - box[1]) * factor))
    title = title.resize((title.width * _TITLE_SCALE, title.height * _TITLE_SCALE), Image.NEAREST)

    group_height = cat_size[1] + _GAP + title.height
    top = (height - group_height) // 2
    frames = []
    for cat in cats:
        scaled = cat.crop(box).resize(cat_size, Image.NEAREST)
        canvas = Image.new("L", size, 255)
        canvas.paste(scaled, ((width - cat_size[0]) // 2, top))
        canvas.paste(title, ((width - title.width) // 2, top + cat_size[1] + _GAP))
        frames.append(canvas)
    return frames

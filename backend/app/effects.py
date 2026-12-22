from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np

ASCII_CHARS = " .:-=+*#%@"


def _font(size: int = 12):
    candidates = [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/lucon.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def apply_effect(image: Image.Image, effect: str, strength: int = 55) -> Image.Image:
    """Transform one RGB image. strength is in the range 10..100."""
    strength = max(10, min(100, int(strength)))
    image = ImageOps.exif_transpose(image).convert("RGB")
    if effect == "ascii":
        return ascii_art(image, strength)
    if effect == "pixel":
        return pixel_art(image, strength, color=False)
    if effect == "color":
        return pixel_art(image, strength, color=True)
    if effect == "dither":
        return dither_art(image, strength)
    raise ValueError("Unknown effect. Choose ascii, pixel, color, or dither.")


def pixel_art(image: Image.Image, strength: int, color: bool) -> Image.Image:
    w, h = image.size
    # Higher strength means finer, more detailed blocks.
    block = max(3, int(25 - strength * 0.20))
    small = image.resize((max(1, w // block), max(1, h // block)), Image.Resampling.BILINEAR)
    if not color:
        small = ImageOps.grayscale(small).convert("RGB")
        # Slight contrast boost gives a crisp monochrome mosaic.
        small = ImageOps.autocontrast(small, cutoff=1)
    return small.resize((w, h), Image.Resampling.NEAREST)


def dither_art(image: Image.Image, strength: int) -> Image.Image:
    gray = ImageOps.grayscale(image)
    contrast = 1.0 + strength / 100
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageOps.posterize(gray.convert("RGB"), max(2, min(6, int(2 + strength / 25))))
    gray = ImageOps.grayscale(gray)
    # Floyd-Steinberg dithering creates a classic printed/computer-art texture.
    return gray.convert("1", dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")


def ascii_art(image: Image.Image, strength: int) -> Image.Image:
    w, h = image.size
    # Character count scales with strength; keep cell proportions close to monospace glyphs.
    columns = max(65, int(70 + strength * 1.25))
    font_size = max(8, int(8 + strength * 0.045))
    font = _font(font_size)
    probe = Image.new("L", (font_size * 3, font_size * 3), 0)
    draw_probe = ImageDraw.Draw(probe)
    box = draw_probe.textbbox((0, 0), "M", font=font)
    cell_w = max(5, box[2] - box[0])
    cell_h = max(8, box[3] - box[1] + 2)
    rows = max(1, int(columns * (h / max(1, w)) * (cell_w / cell_h)))
    gray = ImageOps.grayscale(image).resize((columns, rows), Image.Resampling.LANCZOS)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    # Smooth tiny variations to reduce visual noise while preserving facial structure.
    arr = np.asarray(gray, dtype=np.float32)
    arr = np.clip((arr - 112) * (1.0 + strength / 180) + 112, 0, 255)
    indices = np.clip((arr / 255 * (len(ASCII_CHARS) - 1)).astype(np.int32), 0, len(ASCII_CHARS) - 1)
    canvas = Image.new("RGB", (columns * cell_w, rows * cell_h), (5, 5, 7))
    draw = ImageDraw.Draw(canvas)
    for y in range(rows):
        line = "".join(ASCII_CHARS[i] for i in indices[y])
        draw.text((0, y * cell_h - box[1]), line, font=font, fill=(245, 245, 245), spacing=0)
    # Fit output back to source dimensions for predictable downloads.
    return canvas.resize((w, h), Image.Resampling.LANCZOS)

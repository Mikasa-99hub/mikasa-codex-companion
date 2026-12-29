"""Cell registration and transparent compositing."""
import numpy as np
from PIL import Image, ImageDraw

CELL = (192, 208)
BASELINE = 200
CENTER = 96


def cell(atlas, row, column):
    x, y = column * CELL[0], row * CELL[1]
    return atlas.crop((x, y, x + CELL[0], y + CELL[1]))


def over(*layers):
    result = Image.new("RGBA", CELL)
    for layer in layers:
        result.alpha_composite(layer)
    return result


def clean(sprite):
    pixels = np.array(sprite)
    pixels[pixels[:, :, 3] == 0] = 0
    return Image.fromarray(pixels)


def move(sprite, x=0, y=0, sx=1, sy=1, pivot=(CENTER, BASELINE)):
    if (x, y, sx, sy) == (0, 0, 1, 1):
        return sprite.copy()
    return sprite.transform(CELL, Image.Transform.AFFINE, (
        1 / sx, 0, pivot[0] - (pivot[0] + x) / sx,
        0, 1 / sy, pivot[1] - (pivot[1] + y) / sy,
    ), Image.Resampling.BICUBIC)


def span(sprite, top, bottom):
    return sprite.getchannel("A").crop((0, top, 192, bottom)).point(
        lambda alpha: 255 if alpha >= 128 else 0
    ).getbbox()


def center_between(sprite, top, bottom):
    left, _, right, _ = span(sprite, top, bottom)
    return (left + right - 1) / 2


def heart(sprite, x, y, size, opacity=255):
    s = 4
    layer = Image.new("RGBA", (CELL[0] * s, CELL[1] * s))
    draw = ImageDraw.Draw(layer)
    x, y, size = x * s, y * s, size * s
    pink = (231, 118, 145, opacity)
    draw.ellipse((x-size, y-size*.7, x+.06*size, y+.43*size), fill=pink)
    draw.ellipse((x-.06*size, y-size*.7, x+size, y+.43*size), fill=pink)
    draw.polygon(((x-size*.91, y+.1*size), (x+size*.91, y+.1*size), (x, y+size)),
                 fill=pink)
    return over(sprite, layer.resize(CELL, Image.Resampling.LANCZOS))

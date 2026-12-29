"""Supersampled strokes, curves and fabric folds."""
from PIL import Image, ImageDraw
from align_mikasa import CELL

INK = "#25222b"
LIGHT = "#4e4a59"

class Art:
    scale = 4

    def __init__(self):
        self.canvas = Image.new("RGBA", tuple(size * self.scale for size in CELL))
        self.brush = ImageDraw.Draw(self.canvas)

    def path(self, start, *segments, fill=None, outline=INK, width=1.05):
        points = [start]
        for segment in segments:
            if len(segment) == 2:
                points.append(segment)
                continue
            first, second = points[-1]
            a, b, c, d, x, y = segment
            for step in range(1, 13):
                t = step / 12
                s = 1 - t
                points.append((
                    first*s**3 + 3*a*s*s*t + 3*c*s*t*t + x*t**3,
                    second*s**3 + 3*b*s*s*t + 3*d*s*t*t + y*t**3,
                ))
        points = [(round(x * self.scale), round(y * self.scale)) for x, y in points]
        if fill:
            self.brush.polygon(points, fill=fill)
            points.append(points[0])
        if outline:
            self.brush.line(points, fill=outline, width=max(1, round(width * self.scale)), joint="curve")

    def oval(self, box, fill, outline=None, width=1.0):
        self.brush.ellipse(tuple(round(z * self.scale) for z in box), fill, outline,
                           width=max(1, round(width * self.scale)))

    def cloth_line(self, start, *segments, color=LIGHT, width=.85):
        self.path(start, *segments, outline=color, width=width)

    def sprite(self):
        return self.canvas.resize(CELL, Image.Resampling.LANCZOS)

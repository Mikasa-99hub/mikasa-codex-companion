"""Draw four small thought-bubble emotes and a scarf icon. No screenshots required."""
import math
from pathlib import Path

from PIL import Image, ImageDraw


def portrait(expression):
    paper = Image.new("RGBA", (512, 512))
    pen = ImageDraw.Draw(paper)
    ink, hair, skin = "#35232a", "#513a31", "#ffdfbf"

    def shape(points, colour, outline=ink, weight=7):
        pen.polygon(points, fill=colour)
        if outline:
            pen.line(points + [points[0]], fill=outline, width=weight, joint="curve")

    # Soft fringe, emerald eyes, a small tuft and pink cheeks, readable at 42 px.
    shape([(97, 285), (55, 310), (70, 202), (34, 216), (79, 126), (65, 106),
           (131, 80), (176, 47), (215, 51), (261, 14), (281, 52), (373, 57),
           (358, 76), (444, 114), (423, 124), (474, 225), (447, 212),
           (455, 326), (396, 282), (256, 346)], hair)
    for x in (97, 415):
        pen.ellipse((x-34, 252, x+34, 333), skin, ink, 7)
    pen.ellipse((92, 94, 420, 433), skin, ink, 8)
    shape([(66, 219), (114, 125), (182, 75), (286, 63), (366, 94), (430, 175),
           (437, 303), (395, 274), (363, 184), (367, 224), (311, 183), (258, 123),
           (217, 196), (160, 220), (176, 178), (136, 203), (105, 301), (77, 323)], hair)
    shape([(87, 176), (149, 104), (220, 80), (147, 130)], "#7c5944", None)
    shape([(295, 80), (368, 110), (407, 160), (355, 126)], "#705142", None)
    for side in (-1, 1):
        x = 256 + side*71
        pen.ellipse((x-51, 309, x+16, 332), "#f3aca1")
        pen.line([(x-41, 230-side*8), (x+36, 223+side*8)], ink, 10)
        if expression == 1:
            pen.arc((x-35, 249, x+35, 313), 192, 348, ink, 13)
        else:
            pen.ellipse((x-33, 247, x+33, 314), "#fff9ef", ink, 7)
            pen.ellipse((x-21, 249, x+21, 308), "#327575", ink, 6)
            pen.ellipse((x-12, 252, x+12, 287), "#233a40")
            pen.ellipse((x+6, 255, x+19, 268), "white")
            if expression == 3:
                points = []
                for k in range(10):
                    a = math.pi*k/5-math.pi/2
                    size = 28 if k%2==0 else 12
                    points.append((int(x+math.cos(a)*size), int(278+math.sin(a)*size)))
                shape(points, "#ffdf68", "#906328", 3)
    if expression == 0:
        pen.arc((222, 318, 290, 357), 200, 337, ink, 7)
        pen.rounded_rectangle((31, 158, 83, 298), 21, "#fedbb4", ink, 8)
        for j in range(3):
            pen.rounded_rectangle((45+j*21, 134+j*8, 77+j*21, 191+j*8), 13, skin, ink, 5)
        pen.arc((102, 61, 160, 111), 202, 324, "#daa032", 8)
    elif expression == 1:
        shape([(194, 333), (317, 333), (298, 365), (261, 376), (226, 371)], "#fffdf2")
    elif expression == 2:
        pen.ellipse((211, 325, 301, 408), "#742736", ink, 7)
        pen.ellipse((228, 367, 285, 397), "#ed7884")
        for x in (48, 464):
            pen.ellipse((x-37, 271, x+37, 350), skin, ink, 8)
            pen.rounded_rectangle((x-37, 336, x+37, 414), 14, "#e5a85d", ink, 7)
    else:
        pen.arc((219, 316, 293, 372), 17, 163, ink, 8)
    return paper.resize((256, 256), Image.Resampling.LANCZOS)


def scarf():
    paper = Image.new("RGBA", (256, 256))
    pen = ImageDraw.Draw(paper)
    ink = "#492535"
    pen.rounded_rectangle((12, 13, 244, 243), 71, "#ffeed9", ink, 10)
    pen.polygon([(133, 99), (185, 98), (216, 196), (158, 214)], "#902f47", ink, 8)
    pen.rounded_rectangle((37, 66, 212, 153), 34, "#a8354d", ink, 9)
    pen.arc((42, 50, 211, 121), 10, 167, "#e37875", 9)
    for i in range(6):
        pen.line((163+9*i, 199-3*i, 168+9*i, 215-3*i), ink, 6)
    return paper


def create(target):
    strip = Image.new("RGBA", (1024, 256))
    for number in range(4):
        strip.paste(portrait(number), (256*number, 0))
    strip.save(target / "eren-faces.png")
    icon = scarf()
    for name in ("scarf.ico", "tray.ico"):
        icon.save(target / name, sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128)])


if __name__ == "__main__":
    import sys
    create(Path(sys.argv[1]))

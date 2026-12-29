"""Additional interactions for the existing school pet, on its own 192x208 cels."""

import math

import numpy as np
from PIL import Image

from uniform_animation import (
    Art, CELL, X, Y, blush, cell, cutout, cv2, eyes, gesture, mitten, over,
    pose, premultiplied, sleeve, smile, smooth, straight, wave_palm,
)


TAP_COUNT = 52
LUNCH_COUNT = 112


def profile_base(rest, side):
    """Remove just the sliver of the far cuff visible beside the skirt."""
    pixels = np.array(rest)
    if side > 0:
        pixels[137:144, 122:] = 0
        pixels[137:141, 121] = pixels[137:141, 120]
    else:
        for y in range(96, 144):
            edge = round(np.interp(y, [96, 103, 119, 134, 137, 144], [70, 69, 68, 67, 70, 68]))
            pixels[y, :edge] = 0
            if y >= 137:
                pixels[y, edge:71] = pixels[y, 71]
    return Image.fromarray(pixels)


def profile_motion(image, side, advance, bounce):
    """Maintain the face and scarf together, keeping both shoes at the gaze origin."""
    t = np.clip((156 - Y) / 48, 0, 1)
    t = t*t*(3-2*t)
    dx = side * (advance * 2.4 + bounce * 1.9)
    dy = -.95 * advance - 1.65 * bounce
    pixels = cv2.remap(premultiplied(image), X - dx*t, Y - dy*t, cv2.INTER_CUBIC,
                       borderMode=cv2.BORDER_CONSTANT)
    result = straight(pixels)
    result.paste(image.crop((0, 156, *CELL)), (0, 156))
    return result


def spark(side, frame):
    """Three short contact lines open out, then disappear on the recoil."""
    art = Art()
    t = smooth((frame - 20) / 10)
    strength = gesture(frame, 20, 22, 24, 30)
    for degree in (-63, -20, 23):
        angle = math.radians(degree)
        def at(radius):
            return (96 + side * (53.5 + math.cos(angle)*radius),
                    75 + math.sin(angle)*radius)
        origin = 10 + 10*t
        end = origin + 7.4*strength
        art.cloth_line(at(origin), at(end), color=(156, 73, 51, round(220*strength)), width=3)
        art.cloth_line(at(origin), at(end), color=(255, 223, 112, round(255*strength)), width=1.8)
    return art.sprite()


def high_five(animation, gazes, side):
    """Open the far hand into one tap, without swinging or duplicating the close sleeve."""
    assert side in (-1, 1)
    rest = cell(gazes, 6 if side > 0 else 7, 4)
    body = profile_base(rest, side)
    result = [rest]
    for i in range(1, TAP_COUNT - 1):
        # Pivot around the shoulder then the elbow. The fingertips point up
        # before the short outward push, with a single rebound on contact.
        lift = gesture(i, 1, 16, 33, 50)
        push = gesture(i, 16, 22, 23, 31)
        rebound = gesture(i, 23, 28, 29, 34)
        breathe = gesture(i, 0, 16, 31, 51)
        arc = math.sin(math.pi*lift)
        start = 17.5
        ex = 20.5 + 11.2*lift + 2.0*arc + 3.6*push - 1.3*rebound
        ey = 116.6 - 9.2*lift - 4.4*push + .9*rebound
        wx = 22.9 + 19.3*lift + 12.8*arc + 5.5*push - 1.5*rebound
        wy = 134 - 42.8*lift - 4.1*push + 1.1*rebound
        arm = Art()
        sleeve(arm, (96 + side*start, 100), (96 + side*ex, ey),
               (96 + side*wx, wy), 9.35, fabric="#dfac68")
        angle = -163 + 174*lift + 8*arc - 8.5*push
        palm = wave_palm(animation.palm, 96 + wx, wy, angle, .38 + .49*lift + .045*push)
        if side < 0:
            palm = palm.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        # The near arm, shoulder and hair keep their source pixels. No
        # detached cutout is inserted above the face at any time.
        raw = over(arm.sprite(), palm, body)
        if i < 5 or i > 46:
            # The endpoint cuff sits under the identical source contour.
            k = gesture(i, 0, 5, 46, 51)
            raw = straight(premultiplied(rest) * (1-k) + premultiplied(raw) * k)
        sprite = profile_motion(raw, side, breathe, push - .29*rebound)
        if 20 < i < 30:
            sprite = over(sprite, spark(side, i))
        result.append(sprite)
    result.append(rest)
    return tuple(result)


def onigiri(cx, cy, size, bitten):
    """A rice triangle with a strip of nori and a small bite missing from the tip."""
    art = Art()
    def p(x, y):
        return cx + x*size, cy + y*size
    def curve(x1, y1, x2, y2, x3, y3):
        return p(x1, y1) + p(x2, y2) + p(x3, y3)
    top = [curve(-3.1, -10.8, 3.1, -10.8, 5.4, -6.9)]
    if bitten:
        top = [curve(-4.4, -5.6, -3, -5.4, -2.2, -6.2),
               curve(-1.2, -4.6, .3, -4.6, 1.2, -5.9),
               curve(2.6, -4.9, 4.7, -5.6, 5.4, -6.9)]
    art.path(p(-5.4, -6.9), *top, curve(7, -4.9, 11.2, 1.7, 11, 4.5),
             curve(10.9, 8.9, 6.2, 8.7, 0, 8.7), curve(-6.1, 8.7, -11.1, 8.8, -11, 4.5),
             curve(-10.9, 1.6, -7.6, -4.2, -5.4, -6.9),
             fill="#fff9e8", outline="#866353", width=.98)
    art.path(p(-4.5, 8.3), p(-4.3, .8), p(4.2, .8), p(4.5, 8.3),
             fill="#434b40", outline="#383332", width=.77)
    art.cloth_line(p(-2.8, 2), p(-2.9, 6.2), color="#73775e", width=.86)
    for x, y in ((-4, -3.0), (2.2, -2), (6.4, .4), (-6.8, 1.7)):
        art.cloth_line(p(x, y), p(x+.75, y+.48), color="#d8bc96", width=.84)
    return art.sprite()


def lunch_frames(animation):
    """Bring a rice ball out from behind the scarf, bite, chew, and tuck it away."""
    neutral = pose(animation.rest)
    # Trim the last pale fringe of the source fingertips at the two pleats.
    torso = cutout(animation.base, [(0, 0), (192, 0), (192, 136),
        (120.6, 136), (122.3, 143), (123.7, 147), (132, 155), (150, 208),
        (46, 208), (62, 155), (69.2, 147), (70.7, 142), (72.8, 136), (0, 136)])
    result = [neutral]
    for i in range(1, LUNCH_COUNT-1):
        take = gesture(i, 4, 22, 90, 107)
        lift = gesture(i, 25, 40, 47, 61)
        tip = gesture(i, 36, 44, 47, 57)
        pleased = gesture(i, 44, 57, 83, 103)
        enjoy = gesture(i, 39, 44, 62, 68) + gesture(i, 73, 76, 78, 82)
        chew = gesture(i, 50, 55, 75, 84)
        munch = chew * (.5 + .5*math.cos((i-55)*math.tau/12))
        cheeks = .28*take + .42*pleased
        base = blush(smile(eyes(torso, enjoy), .98*pleased), cheeks)
        if munch > 0:
            mouth = Art()
            mouth.oval((94.1, 75.3, 100.2, 80.3), "#fde7cc")
            w = 2.75 - 1.45*munch
            mouth.path((97-w, 77.2+.6*munch), (96, 79, 98, 79, 97+w, 77.2+.6*munch),
                       outline="#915e50", width=1 + .54*munch)
            base = over(base, mouth.sprite())
        y = 121.5 - 11*take - 23.0*lift + .4*munch
        appear = gesture(i, 19, 27, 85, 93)
        x = 97
        prop = onigiri(x, y, .98*appear, i >= 47) if appear else Image.new("RGBA", CELL)
        arms, hands = Art(), Art()
        for side in (-1, 1):
            arc = math.sin(math.pi*take)
            ex = 96 + side * (22.4 - 3.4*take + 4*arc + 1.4*lift)
            ey = 117.4 + 3.1*take - 10*lift
            hx = (96 + side*26.6)*(1-take) + (x + side*(3.4+6.3*appear))*take
            hy = 141.3 + (y + 4.1 - 141.3)*take
            wx = hx + side * (-.75 + 5.8*arc + 4.3*take - 1.4*lift)
            wy = hy - (6.1 - take*(10.3+1.6*lift))
            sleeve(arms, (96+side*19.2, 100.8), (ex,ey), (wx,wy), 8.1 + 1.5*take)
            mitten(hands, (wx,wy), (hx,hy), .69 + .2*take)
        sprite = over(base, arms.sprite(), prop, hands.sprite())
        blend = gesture(i, 0, 4, 107, 111)
        if blend < 1:
            sprite = straight(premultiplied(animation.rest)*(1-blend) + premultiplied(sprite)*blend)
        result.append(pose(sprite, tilt=-2.3*take + 5.3*pleased - .6*munch,
                           lift=-2.7*tip - 1.1*munch + .7*pleased, drift=.9*take))
    result.append(neutral)
    return tuple(result)

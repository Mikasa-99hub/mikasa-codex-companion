"""Animate the installed 2D school-uniform pet at 25 frames per second."""

import math
import numpy as np
from PIL import Image, ImageDraw
import cv2

from align_mikasa import CELL, cell, center_between, heart, move, over
from drawing import Art


FRAME_MS = 40
FRAME_COUNT = 96
PERIODS = (96, 24, 24, 32, 32, 32, 96, 96, 96)
Y, X = np.indices((CELL[1], CELL[0]), dtype=np.float32)
cv2.setNumThreads(2)


def smooth(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def gesture(frame, start, peak, hold, end):
    return smooth((frame-start)/(peak-start)) * (1-smooth((frame-hold)/(end-hold)))


def premultiplied(sprite):
    pixels = np.asarray(sprite, dtype=np.float32) / 255
    pixels[:, :, :3] *= pixels[:, :, 3:]
    return pixels


def straight(pixels):
    rgb = np.divide(pixels[:, :, :3], np.maximum(pixels[:, :, 3:], 1/255))
    rgba = np.concatenate((rgb, pixels[:, :, 3:]), axis=2)
    return Image.fromarray(np.rint(np.clip(rgba, 0, 1) * 255).astype(np.uint8))


# The source already fills 198 of 208 pixels. Reserve space for the entire
# jump in the resting silhouette, using the same scale in every state.
SCALE = .945
BASE_X = 96 + (X-96)/SCALE
BASE_Y = 200 + (Y-200)/SCALE


def pose(sprite, *, tilt=0, lift=0, drift=0, rise=0):
    """Use a single similarity transform for hair, face, scarf and upper body."""
    sy = BASE_Y + rise
    weight = np.clip((165-sy)/62, 0, 1)
    weight = weight*weight*(3-2*weight)
    angle = math.radians(tilt)*weight
    c, s = np.cos(angle), np.sin(angle)
    u = BASE_X-96-drift*weight
    v = sy-97+lift*weight
    x = 96 + c*u + s*v
    y = 97 - s*u + c*v
    pixels = cv2.remap(premultiplied(sprite), x, y, cv2.INTER_CUBIC,
                       borderMode=cv2.BORDER_CONSTANT)
    return straight(pixels)


def cutout(sprite, outline):
    mask = Image.new("L", tuple(n*4 for n in CELL))
    ImageDraw.Draw(mask).polygon([(round(x*4), round(y*4)) for x,y in outline], fill=255)
    result = sprite.copy()
    alpha = np.asarray(sprite.getchannel("A"), dtype=np.uint16)
    opacity = np.asarray(mask.resize(CELL, Image.Resampling.BOX), dtype=np.uint16)
    result.putalpha(Image.fromarray(((alpha*opacity+127)//255).astype(np.uint8)))
    return result


def eyes(sprite, closed):
    """Close both lids in the neutral face's coordinates, inside the fringe."""
    if closed <= 0:
        return sprite
    art = Art()
    for left, right in ((75.6, 89.6), (103.4, 117.4)):
        middle = (left+right)*.5
        level = 57.25 + 7.2*closed
        bend = -1.35 + 3.65*closed
        # Paint over the eye above the descending lid. The two lower
        # corners taper in to clear the hair at the sides of the cheeks.
        art.path((left-.4, 58.4), (left+1.6, 55.1),
                 (middle, 54.15, right-1.6, 54.4, right+.2, 55.9),
                 (right+.2, level+1), (middle, level+bend+1), (left-.4, level+1),
                 fill="#fde7cc", outline=None)
        if closed > .47:
            # The lower lid rises to meet the upper lid at full closure.
            lower = 70.3 - 5.1*smooth((closed-.47)/.53)
            art.path((left+.3, lower), (right-.2, lower), (right-.9, 68.1),
                     (right-2, 70.4), (left+1.9, 70.4), (left+.3, 67.2),
                     fill="#fde7cc", outline=None)
        art.path((left+.55*closed, level),
                 (left+3, level+bend, right-3, level+bend, right-.55*closed, level),
                 outline="#322724", width=1.75-.4*closed)
    return over(sprite, art.sprite())


def smile(sprite, amount):
    if amount <= 0:
        return sprite
    art = Art()
    art.oval((94.5, 75.6, 99.6, 79.9), "#fde7cc")
    w = .65 + 2.8*amount
    art.path((97-w, 77.9-amount), (96.3, 78.2+amount, 97.7, 78.2+amount, 97+w, 77.9-amount),
             outline="#926456", width=.95)
    return over(sprite, art.sprite())


def blush(sprite, amount):
    if amount <= 0:
        return sprite
    rgba = np.array(sprite)
    rgb = rgba[:, :, :3].astype(np.float32)
    r, g, b = np.moveaxis(rgb, -1, 0)
    skin = np.clip((r-b-18)/18, 0, 1) * np.clip((g-147)/55, 0, 1)
    tint = np.zeros_like(r)
    art = Art()
    for cx in (83.4, 110.4):
        cy = 72.8
        radius = ((X-cx)/8.4)**2 + ((Y-cy)/3.9)**2
        tint = np.maximum(tint, np.maximum(0, 1-radius)**1.5)
        for offset in (-2.6, .3, 3.1):
            art.cloth_line((cx+offset-1, cy+1.3), (cx+offset+.5, cy-1.5),
                           color=(206, 94, 109, round(153*amount)), width=.82)
    blend = (.64*amount*tint*skin)[:, :, None]
    rgb = rgb*(1-blend) + np.array((240, 136, 151))*blend
    marks = np.asarray(art.sprite())
    alpha = (marks[:, :, 3]*skin/255)[:, :, None]
    rgba[:, :, :3] = np.rint(rgb*(1-alpha) + marks[:, :, :3]*alpha).astype(np.uint8)
    return Image.fromarray(rgba)


def notebook(frame):
    """A hand-held notebook with a paper turn drawn over the source pose."""
    art = Art()
    page = gesture(frame, 37, 43, 45, 53)
    blue, ink = "#526279", "#4a3940"
    paper, crease = "#fff0d6", "#ae8e7d"
    art.path((79, 112), (84, 111, 91, 111, 96, 115), (102, 111, 109, 110, 114, 111),
             (112, 126), (103, 124, 99, 126, 96, 129),
             (90, 126, 86, 125, 81, 127), fill=blue, outline=ink, width=1.05)
    art.path((79, 111), (86, 111, 92, 111, 96, 114), (96, 127),
             (90, 124, 87, 123, 81, 125), fill=paper, outline=crease, width=.85)
    art.path((96, 114), (100, 111, 109, 110, 114, 110), (111.7, 124.3),
             (106, 123, 101, 124, 96, 127), fill=paper, outline=crease, width=.85)
    for dy in (0, 3.2, 6.5):
        art.cloth_line((83.3, 114+dy), (88, 113.6+dy, 90.3, 114.1+dy, 93, 115.7+dy),
                       color="#bf9c8d", width=.64)
        art.cloth_line((99, 115.4+dy), (103, 112.8+dy, 107.4, 113+dy, 110, 113.3+dy),
                       color="#bf9c8d", width=.64)
    if page > 0:
        peak_x = 115-34*smooth((frame-37)/16)
        peak_y = 110-10*page
        art.path((96.2, 114), (100, 111, peak_x, peak_y, peak_x, peak_y),
                 (peak_x, peak_y+6, 95, 123, 96, 127), (96.2, 114),
                 fill="#fff7e5", outline="#a58475", width=.88)
    return art.sprite()


def sweat(sprite, progress, opacity):
    if not opacity:
        return sprite
    art = Art()
    x, y = 137+3*progress, 39+26*progress
    art.path((x, y-6), (x+.3, y-4, x+6, y+1, x+4, y+4),
             (x+3, y+7, x-4, y+7, x-4, y+2),
             (x-4, y, x-1, y-4, x, y-6),
             fill=(159, 215, 237, round(225*opacity)),
             outline=(66, 104, 131, round(235*opacity)), width=.8)
    return over(sprite, art.sprite())


# Offsets from the jacket centerline. Each pose locates the bend of
# the sleeve, cuff and palm. Both hands move along separate arcs.
REST = (23.7, 117, 26.2, 135, 26.7, 139.6)
HUG = (20.7, 116, 10, 109, 5.1, 102.9)
CHEEK = (19.4, 112.3, 15.7, 91.1, 14.8, 84.3)
CHIN = (17.5, 113.5, 9.0, 96, 6, 89.5)
SUPPORT = (17.8, 117.3, -1.4, 116.5, -7.0, 116.5)
READ = (21.1, 120.6, 19.6, 125.2, 15.4, 122.4)
PRAYER = (19.1, 116.0, 8.0, 108.1, 4.34, 102.6)


def reach(start, end, amount, outward=0):
    ex, ey, wx, wy, hx, hy = (
        a+(b-a)*amount for a,b in zip(start, end, strict=True)
    )
    arc = math.sin(math.pi*amount)*outward
    return ex+arc, ey-.42*arc, wx-.28*arc, wy, hx-.37*arc, hy


def jacket(rest):
    # Remove the two original sleeves once, following the jacket and skirt
    # seams. Keep the scarf, pocket, buttons, skirt and feet of the source.
    return cutout(rest, [
        (0, 0), (192, 0), (192, 95), (119, 95), (119, 110),
        (120.7, 136), (123.8, 145), (128, 147), (140, 208),
        (50, 208), (65, 147), (69.7, 144), (73.8, 135),
        (76.3, 114), (74.7, 95), (0, 95),
    ])


def stroke(art, points, color, width):
    radius = width/2
    art.cloth_line(*points, color=color, width=width)
    for x,y in points:
        art.oval((x-radius, y-radius, x+radius, y+radius), color)


def sleeve(art, shoulder, bend, cuff, width=10.5, fabric="#edbd74"):
    # One continuous outlined sleeve, including its rounded elbow.
    path = (shoulder, bend, cuff)
    stroke(art, path, "#926544", width+1.65)
    stroke(art, path, fabric, width)
    ex, ey = bend
    wx, wy = cuff
    length = math.hypot(wx-ex, wy-ey)
    dx, dy = (wx-ex)/length, (wy-ey)/length
    # A crease separates the forearm from the upper sleeve when it folds.
    if dy < .38:
        inner = -1 if ex < 96 else 1
        if dy < -.4:
            inner = 1 if ex < 96 else -1
        x, y = ex + dx*3 - dy*inner*width*.455, ey + dy*3 + dx*inner*width*.455
        art.cloth_line((x, y), (x+dx*min(8, length*.65), y+dy*min(8, length*.65)),
                       color="#bb8548", width=.78)
    half = width*.44
    for offset, color in ((-2.2, "#fad38b"), (-1.2, "#bf874f")):
        cx, cy = wx+dx*offset, wy+dy*offset
        art.cloth_line((cx-dy*half, cy+dx*half), (cx+dy*half, cy-dx*half),
                       color=color, width=.83)


def mitten(art, cuff, palm, size=1, finger=0):
    wx, wy = cuff
    hx, hy = palm
    length = math.hypot(hx-wx, hy-wy)
    if length < .01:
        return
    ux, uy = (hx-wx)/length, (hy-wy)/length

    def pt(a, b):
        return hx+(a*uy+b*ux)*size, hy+(-a*ux+b*uy)*size

    def curve(a, b, c, d, e, f):
        return pt(a,b)+pt(c,d)+pt(e,f)

    art.path(pt(-3.6, -4.4), curve(-4.4, -2.8, -5.5, 1, -3.9, 3.5),
             curve(-2.6, 5.3, -1.4, 5, -.8, 4.6),
             curve(.4, 5.7+finger*5, 3.1, 5.2+finger*5, 3.7, 3.1),
             curve(5.3, 1.4, 4.4, -2.3, 3.7, -4.5),
             curve(1.9, -5.3, -1.5, -5.3, -3.6, -4.4),
             fill="#feead1", outline="#a28066", width=.89)
    art.cloth_line(pt(-1, 4.5), pt(-1.4, 2.8), color="#d2ad8d", width=.76)
    art.cloth_line(pt(2.7, -2.9), pt(.1, -3.5), color="#f4cba5", width=.9)


def arm(art, side, coords, *, size=1, finger=0, palm=True):
    ex, ey, wx, wy, hx, hy = coords
    sleeve(art, (96+side*18.8, 101.7), (96+side*ex, ey), (96+side*wx, wy), 9.4)
    if palm:
        mitten(art, (96+side*wx, wy), (96+side*hx, hy), size, finger)


def pressed_palm(art, side, amount):
    """Both inner edges meet on the centre line as the fingers straighten."""
    def pt(x, y):
        return 96+side*(x+1.1*(1-amount)), y

    def curve(a, b, c, d, e, f):
        return pt(a, b)+pt(c, d)+pt(e, f)

    tip = 98.1-3.35*amount
    art.path(pt(.24, tip+1.2), curve(.4, tip-.8, 3.1, tip-.3, 5.0, tip+1.5),
             curve(7.6, tip+3.2, 10.7, 102, 9.4, 105.7),
             curve(8.3, 107.9, 5.8, 110.7, 4, 109.5),
             curve(.7, 107.8, .05, 104.5, .24, tip+1.2),
             fill="#feead1", outline="#a28066", width=.84)
    for delta in (2.4, 4.3):
        art.cloth_line(pt(.55, tip+delta), pt(2.4, tip+delta+.8),
                       color="#d4ae8b", width=.71)


def palm_sprite(atlas):
    return cutout(cell(atlas, 3, 1), [
        (129.5, 72.1), (144, 67), (142, 94), (132, 95.4), (127.2, 93.3),
        (122.6, 90.1), (121, 86), (124, 81), (126.8, 78.4),
    ])


def wave_palm(palm, x, y, angle, scale):
    # Rotate the original open palm about its own cuff, away from the fringe.
    matrix = cv2.getRotationMatrix2D((130.1, 93.1), angle, scale)
    matrix[:, 2] += (x-130.1, y-93.1)
    pixels = cv2.warpAffine(premultiplied(palm), matrix, CELL, flags=cv2.INTER_CUBIC)
    return straight(pixels)


def startled_face(base, source):
    # Keep the expressive anime shock lines together with both eyes. The
    # outline of the head and the mouth remain in their neutral coordinates.
    face = cutout(move(source, y=-1), [
        (62, 40), (76, 39), (97, 36), (124, 39), (128, 44),
        (128, 62), (119, 70), (107, 74), (94, 72), (81, 74), (65, 64),
    ])
    return over(base, face)


def planted_turn(sprite, rest, head_x):
    """Turn the complete original cel above the pleats. Lock both shoes."""
    dx = head_x-center_between(sprite, 20, 57)
    hips = 96-center_between(sprite, 145, 153)
    # A rigid translation down to the scarf keeps the face, hair, and jaw
    # registered. Only the jacket bridges the very small difference at the hip.
    t = np.clip((Y-91)/53, 0, 1)
    t = t*t*(3-2*t)
    x = X-(dx+(hips-dx)*t)
    upper = cv2.remap(premultiplied(sprite), x, Y, cv2.INTER_CUBIC,
                      borderMode=cv2.BORDER_CONSTANT)
    # Preserve the contour of each skirt. A dissolve to the standing skirt
    # would leave a second translucent hem at both sides of a profile.
    result = straight(upper)
    cloth = np.array(result)
    hem = cloth[144:153]
    inside = np.maximum.accumulate(hem[:, :, 0] > 141, axis=0)
    hem[inside] = 0
    cloth[153:] = 0
    legs = Image.new("RGBA", CELL)
    legs.paste(rest.crop((0, 160, *CELL)), (0, 160))
    legs.paste(rest.crop((0, 160, 192, 161)).resize((192, 16)), (0, 144))
    return over(legs, Image.fromarray(cloth))


class UniformMotion:
    def __init__(self, atlas):
        self.atlas = atlas
        self.rest = cell(atlas, 0, 6)
        self.base = jacket(self.rest)
        self.shocked = startled_face(self.base, cell(atlas, 5, 1))
        self.palm = palm_sprite(atlas)
        # Keep the original determined eyes and eyebrows joined to the bangs.
        self.focus = cutout(cell(atlas, 6, 2), [
            (68, 43), (119, 43), (122, 59), (119, 71), (102, 73),
            (92, 72), (75, 72), (70, 67),
        ])

    def front(self, *, blink=0, happy=0, pink=0, shock=False):
        face = self.shocked if shock else self.base
        return blush(smile(eyes(face, blink), happy), pink)

    def idle(self, i):
        theta = math.tau*i/96
        # Reproduce the tilted open/closed pair with one registered face.
        # The source pair has a wider stance and would shift the shoes.
        turn = gesture(i, 15, 36, 46, 73)
        blink = gesture(i, 36, 39, 42, 46)
        lean = 6.8*turn+.55*math.sin(theta)
        return pose(eyes(self.rest, blink), tilt=lean,
                    lift=.76*math.sin(2*theta)-2.1*turn, drift=-1.7*turn)

    def wave(self, i):
        lift = gesture(i, 0, 8, 21, 30)
        wag = math.sin(math.tau*(i-7)/13)*lift
        blink = gesture(i, 15, 18, 19, 23)
        sprite = self.front(blink=blink, happy=.86*lift, pink=.47*lift)
        art = Art()
        arm(art, -1, REST, size=.71)
        # Swing the cuff out from the shoulder before rotating the palm.
        arc = math.sin(math.pi*lift)
        ex = 23.7 + 6.2*lift + 3.2*arc
        ey = 117 - 6.8*lift
        wx = 26.2 + 15.4*lift + 12.1*arc + 3*wag
        wy = 135 - 40.7*lift + 1.1*wag
        sleeve(art, (114.8, 101.7), (96+ex, ey), (96+wx, wy), 9.4)
        hand = wave_palm(self.palm, 96+wx, wy, -162*(1-lift)+4-17*wag, .46+.48*lift)
        sprite = over(sprite, art.sprite(), hand)
        return pose(sprite, tilt=-2.1*lift+.52*wag, lift=.96*lift+.5*wag)

    def jump(self, i):
        crouch = gesture(i, 0, 6, 6, 10) + .8*gesture(i, 20, 23, 23, 30)
        charge = gesture(i, 0, 8, 21, 31)
        flight = min(1, max(0, (i-9)/12))
        rise = 37*flight*(1-flight)
        if i in (0,31):
            return pose(self.rest)
        sprite = self.front(blink=gesture(i, 10, 13, 16, 20), happy=charge, pink=.8*charge)
        art = Art()
        for side in (-1,1):
            arm(art, side, reach(REST, HUG, charge, 6), size=.72+.28*charge)
        sprite = over(sprite, art.sprite())
        return pose(sprite, tilt=2.8*math.sin(math.tau*flight), lift=-5.4*crouch, rise=rise)

    def surprised(self, i):
        shock = gesture(i, 0, 5, 13, 26)
        flinch = math.sin(math.tau*i/16)*shock
        blink = max(gesture(i, 0, 2, 2, 4), gesture(i, 20, 22, 23, 27))
        startled = 3 <= i <= 21
        sprite = self.front(shock=startled, blink=0 if startled else blink)
        art = Art()
        for side in (-1, 1):
            arm(art, side, reach(REST, (28, 113, 35, 122, 38, 126.5), shock, 1.6),
                size=.71+.15*shock)
        sprite = pose(over(sprite, art.sprite()), tilt=-3*shock+.8*flinch,
                      lift=2*shock+.55*math.sin(math.tau*i/32), drift=-1.5*shock)
        return sweat(sprite, max(0, (i-5)/20), gesture(i, 4, 9, 17, 26))

    def wait(self, i):
        # Ask with relaxed hands, nuzzle the scarf, then press the palms
        # together with the original furrowed brows.
        up = gesture(i, 1, 15, 79, 94)
        nuzzle = gesture(i, 17, 26, 32, 43)
        press = gesture(i, 38, 49, 72, 82)
        blink = max(gesture(i, 22, 26, 32, 37), gesture(i, 74, 77, 78, 82))
        sprite = self.front(blink=blink, happy=nuzzle, pink=.83*nuzzle)
        if 44 <= i <= 73:
            sprite = over(sprite, self.focus)
        art = Art()
        for side in (-1,1):
            coords = reach(REST, HUG, up, 6)
            coords = reach(coords, (19, 113.5, 10.3, 106, 5.4, 100.3), nuzzle)
            coords = reach(coords, PRAYER, press)
            joined = 15 <= i <= 79
            arm(art, side, coords, size=.72+.28*up, palm=not joined)
            if joined:
                pressed_palm(art, side, press)
        tilt = 5.6*nuzzle - 2.1*press
        sprite = pose(over(sprite, art.sprite()), tilt=tilt,
                      lift=1.1*math.sin(math.tau*i/96)-2.2*nuzzle, drift=.35*tilt)
        tiny_heart = gesture(i, 23, 28, 32, 42)
        return heart(sprite, 147, 65-(i-23), 3.9, round(190*tiny_heart)) if tiny_heart else sprite

    def work(self, i):
        # The desktop plays the work row for a short interval before idle.
        # Bookend the page turn with two long, readable thinking poses.
        up = gesture(i, 0, 11, 84, 95)
        reading = gesture(i, 28, 39, 54, 65)
        blink = max(gesture(i, 23, 26, 27, 30), gesture(i, 56, 59, 60, 64))
        sprite = self.front(blink=blink)
        sleeves, fingers = Art(), Art()
        for side, target in ((-1, SUPPORT), (1, CHIN)):
            coords = reach(reach(REST, target, up, 6), READ, reading, 3.3)
            arm(sleeves, side, coords, palm=False)
            ex, ey, wx, wy, hx, hy = coords
            point = (1-reading)*up if side == 1 else 0
            mitten(fingers, (96+side*wx, wy), (96+side*hx, hy),
                   .72+.26*up-.18*reading, point)
        sprite = over(sprite, sleeves.sprite())
        if reading:
            book = move(notebook(i), y=9*(1-reading),
                        sx=.25+.75*reading, sy=.32+.68*reading, pivot=(96, 124))
            book.putalpha(book.getchannel("A").point(lambda a: round(a*reading)))
            sprite = over(sprite, book)
        sprite = over(sprite, fingers.sprite())
        return pose(sprite, tilt=-2.6*up+3.7*reading, lift=-2.4*reading+.6*math.sin(math.tau*i/48),
                    drift=1.2*math.sin(math.tau*i/96))

    def review(self, i):
        from salute_action import render_salute
        return render_salute(self, i)

    def rows(self):
        from uniform_directions import direction_rows

        right, left, *other_headings = direction_rows(self.atlas)
        poses = (self.wave, self.jump, self.surprised, self.wait, self.work, self.review)
        idle = [self.idle(i) for i in range(PERIODS[0])]
        actions = [[action(i) for i in range(count)]
                   for action, count in zip(poses, PERIODS[3:], strict=True)]
        return [idle, right, left, *actions, *other_headings]

    def gaze(self, index):
        # Keep the directional shoulders, scarf and arms of the supplied poses.
        # At the two near-vertical duplicates use the opposite oblique view.
        donor = {7: 9, 15: 1}.get(index, index)
        original = cell(self.atlas, 9+donor//8, donor%8)
        if donor != index:
            original = original.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        head_x = 95.5+.42*(center_between(original, 20, 57)-95.5)
        # Distinguish the near-vertical pair from its neighbours using a
        # small downward/upward nod. The feet and blazer stay registered.
        tilt = {5: -2.5, 6: .7, 7: 4.2, 9: -4.2, 10: -.7, 11: 2.5,
                1: -3.7, 2: -.6, 3: 1.6, 13: -1.6, 14: .6, 15: 3.7}
        return pose(planted_turn(original, self.rest, head_x), tilt=tilt.get(index, 0))

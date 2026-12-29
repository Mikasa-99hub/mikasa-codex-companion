"""Eight running headings from the school-uniform cels."""

import math

from PIL import Image

from uniform_animation import (
    Art, CELL, cell, cutout, jacket, mitten, move, over, pose, sleeve, stroke,
)


def body_region(sprite, top, bottom, left=0, right=192):
    piece = Image.new("RGBA", CELL)
    piece.paste(sprite.crop((left, top, right, bottom)), (left, top))
    return piece


def coat_back(three_quarters=False):
    art = Art()
    offset = 1 if three_quarters else 0
    # Blazer and collar shown from behind. The skirt and shoes come from
    # the source sheet and keep their original plaid and line weight.
    art.path((82+offset, 101), (88+offset, 97, 105+offset, 97, 110+offset, 101),
             (112+offset, 102, 113+offset, 117, 112+offset, 128),
             (111+offset, 143), (92+offset, 148, 83+offset, 145, 80+offset, 141),
             (78+offset, 126), (78+offset, 107, 80+offset, 102, 82+offset, 101),
             fill="#edbd73", outline="#8f634d", width=1.15)
    art.path((79+offset, 105), (82+offset, 113), (86+offset, 142),
             (81+offset, 142), (78+offset, 123), fill="#d9a764", outline=None)
    art.cloth_line((104+offset, 105), (103+offset, 118, 103+offset, 134, 104+offset, 144),
                   color="#c9995f", width=.85)
    art.path((76+offset, 97), (78+offset, 91, 113+offset, 91, 117+offset, 96),
             (117+offset, 103), (103+offset, 108, 85+offset, 105, 77+offset, 102),
             (76+offset, 97), fill="#713644", outline="#472b36", width=1.05)
    art.cloth_line((78+offset, 97), (90+offset, 101, 110+offset, 101, 117+offset, 97),
                   color="#955060", width=1.2)
    return art.sprite()


def rear_hair(three_quarters=False):
    art = Art()
    shift = 5 if three_quarters else 0

    def p(x, y):
        return (x+shift, y)

    def c(a, b, d, e, x, y):
        return p(a,b)+p(d,e)+p(x,y)

    art.path(p(61, 74), c(55, 54, 63, 32, 76, 24), c(87, 16, 104, 15, 115, 24),
             c(130, 34, 136, 54, 132, 75), c(131, 83, 125, 90, 121, 92),
             p(119, 85), p(114, 94), p(108, 93), p(105, 95), p(99, 92), p(95, 95),
             p(89, 92), p(87, 95), p(80, 90), p(77, 93), p(74, 84), p(72, 89),
             c(69, 86, 63, 82, 61, 74), fill="#363837", outline="#242525", width=1.25)
    art.path(p(64, 46), c(73, 18, 117, 15, 130, 44), c(121, 32, 113, 29, 103, 31),
             c(86, 31, 75, 40, 64, 46), fill="#4c4e4c", outline=None)
    art.path(p(132, 56), c(137, 77, 127, 84, 121, 92), p(119, 85), p(114, 94),
             p(108, 93), c(119, 82, 128, 66, 132, 56), fill="#292b2b", outline=None)
    for start, tip in ((70, 80), (76, 88), (84, 94), (106, 104), (116, 111), (124, 118)):
        art.cloth_line(p(start, 51), c(start-2, 63, tip-3, 82, tip, 89),
                       color="#282a2a", width=.9)
    art.cloth_line(p(63, 41), c(75, 33, 104, 36, 129, 46),
                   color="#696962", width=1.35)
    return move(art.sprite(), sx=1.045, sy=1.12, pivot=(96+shift, 94))


def scarf_tail(phase, diagonal=False):
    art = Art()
    x = 78 if diagonal else 104
    swing = 5.4*math.sin(phase)
    art.path((x, 101), (x-9, 105, x-9+swing, 121, x-16+swing, 128),
             (x-12+swing, 129), (x-11+swing, 133),
             (x-3+swing, 125, x+2, 112, x+6, 103),
             fill="#743848", outline="#542b39", width=1)
    art.cloth_line((x+1, 106), (x-5, 116, x-6+swing, 121, x-11+swing, 128),
                   color="#9e5160", width=.95)
    return art.sprite()


# In a side view the recovering shoe passes above the planted one. Each
# drawing uses just two solid legs, sampled on opposite halves of the loop.
# Entries are knee, ankle and the clockwise angle of the original shoe.
STRIDE = (
    (109, 172, 112, 191, 3),
    (105, 174, 100, 191, 6),
    (103, 174, 93, 191, 12),
    (82, 172, 72, 188, 28),
    (79, 171, 65, 185, 46),
    (77, 169, 59, 178, 65),
    (79, 167, 59, 169, 79),
    (83, 165, 62, 162, 89),
    (88, 164, 69, 160, 100),
    (112, 159, 100, 167, 43),
    (116, 158, 109, 172, 29),
    (116, 163, 115, 183, 14),
)


def stride_sample(keys, frame):
    segment, part = divmod(frame, 2)
    t = part/2
    # Periodic cubic interpolation preserves the velocity across frame zero.
    def interpolate(a, b, c, d):
        return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))

    neighbors = [keys[(segment+offset) % len(keys)] for offset in (-1, 0, 1, 2)]
    return tuple(interpolate(*values) for values in zip(*neighbors, strict=True))


def stride_at(frame):
    # At the pass, fold the recovering heel high while the other leg
    # plants below it. These cels keep both shoe silhouettes readable.
    if frame % 24 == 5:
        return (95, 173, 84, 190, 19)
    if frame % 24 == 17:
        return (98, 163, 82, 162, 88)
    return stride_sample(STRIDE, frame)


def side_leg(shoe, frame, bob, near):
    kx, ky, ax, ay, angle = stride_at(frame)
    art = Art()
    hip = (93 + (2 if near else -2), 149+bob)
    knee = (kx, ky)
    ankle = (ax, ay+1.7)
    sock = (kx+.21*(ax-kx), ky+.21*(ay-ky))
    stroke(art, (hip, knee, sock), "#ac826d", 14.8)
    stroke(art, (hip, knee, sock), "#ffe8d0" if near else "#f0ceb5", 13.4)
    # A straight sock opening and one solid shoe preserve their silhouette
    # in profile even when a leg is nearly horizontal.
    art.cloth_line(sock, ankle, color="#393946" if near else "#30303b", width=11.8)
    art.oval((ax-5, ay-3, ax+5, ay+6), "#353440")
    foot = shoe.rotate(-angle, resample=Image.Resampling.BICUBIC, center=(106, 192),
                       translate=(ax-106, ay-192))
    return over(art.sprite(), foot)


def runner_body(source):
    # Trace the existing hem and shoulder seams, excluding both previous
    # arms, legs and scarf tails before drawing the moving parts.
    return cutout(cell(source, 1, 2), [
        (0, 0), (192, 0), (192, 112), (118, 112), (116, 120),
        (111, 126), (109, 134), (109, 145), (115, 153),
        (108, 155), (101, 157.5), (92, 160), (86, 160),
        (76, 158), (68, 154), (60, 147), (69, 133),
        (76, 118), (78, 108), (82, 99), (74, 97), (0, 92),
    ])


def running_rows(source):
    torso = runner_body(source)
    shoe = cutout(cell(source, 1, 0), [
        (100, 192), (109, 191), (112, 189), (128, 191), (128, 207), (99, 207)
    ])
    right, legs, torsos = [], [], []
    for frame in range(24):
        phase = math.tau*frame/24
        bob = -3.3*math.sin(phase-math.pi/6)**2
        swing = -math.cos(phase+.24)
        far = side_leg(shoe, frame+12, bob, False)
        near = side_leg(shoe, frame, bob, True)
        lower = over(far, near)
        legs.append(lower)
        front, rear = Art(), Art()
        cuff = (88+18*swing, 128-6.5*swing)
        palm = (cuff[0]+4+2.6*swing, cuff[1]+2.5-3.2*swing)
        sleeve(front, (84.4, 106), (76+10*swing, 118-2.8*swing*swing), cuff, 11.1)
        mitten(front, cuff, palm, 1.03)
        other = (112-19*swing, 121+5*swing)
        sleeve(rear, (100, 108), (107-8*swing, 123), other, 10.8, "#dea75f")
        mitten(rear, other, (other[0]+5.7, other[1]-1.8), .99)
        tail = scarf_tail(phase, diagonal=True)
        tail = move(tail, x=-4, y=-4, sx=1.24, pivot=(80, 98))
        upper = over(tail, rear.sprite(), torso, front.sprite())
        torsos.append(upper)
        right.append(pose(over(lower, move(upper, y=bob))))
    return right, legs, torsos


# Twelve drawings describe one foot's cycle. Frame 0 is contact, frames
# 2-6 load and push off, and frames 8-22 are the folded and reaching swing.
# The values are knee X/Y, ankle X/Y and shoe angle. The other foot uses
# the same cycle twelve frames later. The two views have their own foreshortening.
FRONT_STEP = (
    (.0, 167, .7, 191.8, 1),
    (.6, 171, .9, 192.0, 0),
    (.1, 173, .8, 190.3, -1),
    (-.4, 172, 1.4, 186.6, 2),
    (-.1, 169, 2.9, 181.5, 9),
    (1.0, 164, 3.8, 176.6, 12),
    (2.9, 160, 1.0, 171.8, 6),
    (3.2, 159, -1.7, 172.6, 0),
    (2.1, 160, -2.3, 176.7, -7),
    (1.1, 162, -1.2, 182.1, -6),
    (.4, 164, -.3, 187.3, -4),
    (.0, 166, .3, 191.0, -1),
)
BACK_STEP = (
    (.2, 166, .1, 184.8, 1),
    (-.3, 170, .2, 188.0, 0),
    (-.6, 172, -.3, 191.4, -2),
    (.1, 172, .3, 192.5, -8),
    (1.4, 172, 2.5, 189.5, -17),
    (3.1, 170, 3.6, 181.2, -21),
    (4.0, 167, 1.6, 174.5, -14),
    (3.2, 163, -.7, 173.8, -6),
    (1.7, 161, -1.7, 176.2, 2),
    (.9, 162, -1.1, 179.2, 5),
    (.4, 164, -.6, 181.5, 4),
    (.2, 165, -.2, 183.2, 2),
)
AWAY_STEP = (
    (13, 162, 19, 182.0, -10),
    (11, 166, 15, 186.9, -6),
    (5, 170, 6, 190.2, 0),
    (-2, 170, -6, 191.2, 13),
    (-7, 169, -17, 188.2, 38),
    (-10, 166, -24, 180, 56),
    (-8, 163, -23, 172.3, 66),
    (-1, 159, -17, 165.8, 55),
    (7, 157.5, -7, 164.4, 32),
    (14, 156.7, 4, 166.9, 13),
    (16, 158, 13, 172.9, -3),
    (16, 160, 18, 179.0, -10),
)


def heel_shoe():
    """Use the uniform's loafer palette for the heel seen from behind."""
    art = Art()
    art.path((83, 192), (86, 190, 91, 190, 93, 192),
             (94.5, 195, 95, 200, 92.5, 202.3),
             (90, 203.4, 85, 203.4, 83, 201.8),
             (80.8, 200, 81.7, 193.5, 83, 192),
             fill="#644736", outline="#372b27", width=1.1)
    art.cloth_line((82.7, 198.7), (85, 200.8, 91.2, 201.1, 94, 199),
                   color="#49342a", width=1.2)
    art.cloth_line((84, 194.5), (86, 193.4, 90.6, 193.4, 92.4, 194.7),
                   color="#87634b", width=1.1)
    return art.sprite()


def shoe_at(shoe, origin, ankle, angle, sx, sy):
    shoe = move(shoe, sx=sx, sy=sy, pivot=origin)
    return shoe.rotate(-angle, resample=Image.Resampling.BICUBIC, center=origin,
                       translate=(ankle[0]-origin[0], ankle[1]-origin[1]))


def running_leg(hip, knee, ankle, foot, shade):
    art = Art()
    # The short skin segment ends at the sock opening just below the knee.
    # The sock tapers into the loafer as the shin folds during recovery.
    kx, ky = knee
    ax, ay = ankle
    dx, dy = ax-kx, ay-ky
    ln = max(.1, math.hypot(dx, dy))
    nx, ny = dy/ln, -dx/ln
    sx, sy = kx+.19*dx, ky+.19*dy
    tx, ty = ax+.7*dx/ln, ay+.7*dy/ln
    light = "#ffe8cf" if shade else "#edc9ae"
    edge = "#b48d73" if shade else "#a07e6b"
    stroke(art, (hip, knee, (sx, sy)), edge, 14.1)
    stroke(art, (hip, knee, (sx, sy)), light, 12.4)
    art.path((sx-5.65*nx, sy-5.65*ny), (sx+5.65*nx, sy+5.65*ny),
             (tx+4.25*nx, ty+4.25*ny), (tx-4.25*nx, ty-4.25*ny),
             fill="#393946" if shade else "#2e2e3a", outline="#35333e", width=.8)
    art.cloth_line((sx-5.4*nx, sy-5.4*ny), (sx+5.4*nx, sy+5.4*ny),
                   color="#51515d" if shade else "#44424f", width=.86)
    art.cloth_line((sx+3.55*nx+1, sy+3.55*ny+1), (tx+2.9*nx, ty+2.9*ny),
                   color="#464655" if shade else "#373742", width=.75)
    return over(art.sprite(), foot)


def arm_swing(frame):
    return -math.cos(math.tau*frame/24+.12)


def body_bounce(frame):
    phase = math.tau*frame/24
    # The torso lowers just after each contact and rises into each float.
    return -2+1.9*math.cos(2*(phase-.6))


def cardinal_arm(side, swing):
    art = Art()
    shoulder = (96+side*17.5, 105)
    bend = (96+side*(24.2-1.2*swing), 123-2*swing)
    cuff = (96+side*(20-5.3*swing), 123-9*swing)
    palm = (cuff[0]-side*2.2, cuff[1]-2.3-2.4*swing)
    sleeve(art, shoulder, bend, cuff, 10.25)
    mitten(art, cuff, palm, .94+.05*swing)
    return art.sprite()


def rear_sleeve(side, swing, diagonal=False):
    """The viewer sees the elbow. The forearm folds forward behind the jacket."""
    art = Art()
    shoulder = (96+side*15.1, 105)
    depth = (swing+1)/2
    width = 10.6-1.1*depth
    elbow = (96+side*(25.2-5.9*depth), 126.2-11.3*depth)
    cuff = (96+side*(10.7-2.7*depth), 118.6-10*depth)
    if diagonal:
        # The far arm is foreshortened and disappears behind the chest.
        elbow = (72.9+8.7*depth, 124.4-10.5*depth)
        cuff = (87.5+8.1*depth, 118-11*depth)
        width -= .6
    sleeve(art, shoulder, elbow, cuff, width, "#deab65" if diagonal else "#eab96e")
    # No exposed fingers on the back. The cuff ends inside the opaque torso.
    return art.sprite()


def vertical_step(shoes, upper, frame, back):
    phase = math.tau*frame/24
    lean = 1.1*math.sin(phase+.1)
    bob = body_bounce(frame)
    layers, arms, feet = [], [], []
    for side in (-1, 1):
        step = frame+(12 if side == 1 else 0)
        kx, ky, ax, ay, angle = stride_sample(BACK_STEP if back else FRONT_STEP, step)
        lane = 96+side*11
        if back:
            ky, ay = ky-1.1, ay-3
        knee, ankle = (lane+side*kx, ky), (lane+side*ax, ay)
        hips = (96+lean+side*8.4, 148+bob)
        lift = max(0, 1-abs(step%24-13)/6)
        shoe = shoes[0 if back else 1]
        foot = shoe_at(shoe, (87.7, 192.5), ankle,
                       side*angle, (1.0 if back else 1.04)-.06*lift, 1-.08*lift)
        feet.append(foot)
        layers.append(running_leg(hips, knee, ankle, foot, not back or side == -1))
        swing = arm_swing(step)
        arms.append(rear_sleeve(side, swing) if back else cardinal_arm(side, swing))
    if back:
        body = over(*arms, upper, scarf_tail(phase-.25))
    else:
        body = over(upper, *arms)
    return pose(over(*layers, move(body, x=lean, y=bob))), feet


def away_arm(swing):
    """Near arm in a rear three-quarter view, with the fist ahead of the seam."""
    art = Art()
    lift = .5*(swing+1)
    shoulder = (110.8, 105.5)
    bend = (109.2+11.2*lift, 124-7.5*lift)
    cuff = (119.3+10.4*lift, 121.2-13.6*lift)
    palm = (cuff[0]+4.6-1.3*lift, cuff[1]-1.1-2.1*lift)
    sleeve(art, shoulder, bend, cuff, 10.15, "#edbd74")
    mitten(art, cuff, palm, .9-.06*lift)
    return art.sprite()


def away_step(shoe, skirt, upper, frame):
    phase = math.tau*frame/24
    lean = .7*math.sin(phase+.15)
    bob = body_bounce(frame)
    layers, arms, feet = [], [], []
    for side in (-1, 1):
        step = frame+(12 if side == 1 else 0)
        kx, ky, ax, ay, angle = stride_sample(AWAY_STEP, step)
        lane = 95+side*10.8
        depth = 1.7*side
        knee = (lane+.71*kx, ky+depth)
        ankle = (lane+.71*ax, ay+depth)
        hips = (95+lean+side*8.3, 148+bob+side*.85)
        foot = shoe_at(shoe, (106, 192), ankle, angle, .73+.04*side, .89+.04*side)
        feet.append(foot)
        layers.append(running_leg(hips, knee, ankle, foot, side == 1))
        swing = arm_swing(step)
        arms.append(rear_sleeve(side, swing, diagonal=True) if side == -1 else away_arm(swing))
    tail = move(scarf_tail(phase-.35, diagonal=True), x=.5, y=-2)
    # Keep the near elbow at the edge of the coat. Only the forward fist
    # can emerge past the outline. Neither hand can land on the back.
    body = over(*arms, skirt, upper, tail)
    # During this crossing the high, folded foot passes in front of the
    # supporting calf. Switch the order before their outlines meet.
    if 17 <= frame < 23:
        layers.reverse()
    return pose(over(*layers, move(body, x=lean, y=bob))), feet


def direction_rows(source):
    rest = cell(source, 0, 6)
    front = body_region(jacket(rest), 0, 156)
    rear = over(body_region(front, 137, 156), coat_back(), rear_hair())
    diagonal = over(coat_back(three_quarters=True), rear_hair(three_quarters=True))
    # Keep the full down-right face and its own scarf. A second collar
    # from the side view would split the hair at the neckline.
    looking_down = cutout(cell(source, 9, 5), [
        (0, 0), (192, 0), (192, 89), (115, 92), (111, 94),
        (91, 91), (78, 87), (73, 94), (0, 94),
    ])
    looking_down = move(looking_down, x=5.5, y=8, sx=1.04, sy=1.07, pivot=(96, 80))
    skirt = body_region(front, 137, 156)
    loafer = cutout(rest, [(80, 190.7), (87, 190.7), (94, 191),
                            (96, 204), (81, 204)])
    side_shoe = cutout(cell(source, 1, 0), [
        (100, 192), (109, 191), (112, 189), (128, 191), (128, 207), (99, 207)
    ])
    shoes = (heel_shoe(), loafer)
    right, lower, torsos = running_rows(source)
    up, down, up_right, down_right = [], [], [], []
    for i, (legs, torso) in enumerate(zip(lower, torsos, strict=True)):
        phase = math.tau*i/len(right)
        up.append(vertical_step(shoes, rear, i, True)[0])
        down.append(vertical_step(shoes, front, i, False)[0])
        bob = -3.3*math.sin(phase-math.pi/6)**2
        narrow = move(legs, sx=.89, pivot=(95, 147))
        up_right.append(away_step(side_shoe, skirt, diagonal, i)[0])
        forward = move(body_region(torso, 96, 163), sx=.91, pivot=(95, 147))
        toward = over(forward, looking_down)
        down_right.append(pose(over(narrow, move(toward, y=bob))))

    def mirror(frames):
        return [frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for frame in frames]

    return right, mirror(right), up, down, up_right, mirror(up_right), down_right, mirror(down_right)

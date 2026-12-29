"""Draw the school-uniform pet's Survey Corps salute on its existing cels."""

import math

from uniform_animation import (
    Art, cutout, eyes, gesture, over, pose, premultiplied, sleeve, straight,
)


# The sprite faces the viewer. Her right shoulder is on the left of the cel.
RIGHT_REST = ((76.9, 100.0), (73.3, 118.0), (70.2, 135.6), (69.1, 141.0))
RIGHT_SALUTE = ((76.4, 99.6), (73.9, 113.0), (102.1, 105.8), (108.7, 105.4))
LEFT_REST = ((115.3, 100.0), (118.7, 117.5), (122.0, 135.6), (122.8, 141.0))
LEFT_SALUTE = ((116.5, 99.8), (122.0, 115.8), (113.0, 124.0), (108.8, 126.0))


def arm_pose(rest, target, amount, reach):
    """The elbows guide the cuffs along different outward arcs."""
    arc = math.sin(math.pi * amount) * reach
    return tuple(
        (x + (tx - x) * amount + arc * fraction, y + (ty - y) * amount)
        for (x, y), (tx, ty), fraction in zip(rest, target, (0, .55, 1, 1), strict=True)
    )


def fist(art, cuff, center, amount):
    """One clenched hand. Knuckles stay at the end of the rotating forearm."""
    dx, dy = center[0] - cuff[0], center[1] - cuff[1]
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    size = .71 + .19 * amount

    def p(across, forward):
        return (center[0] + size * (-across * uy + forward * ux),
                center[1] + size * (across * ux + forward * uy))

    art.path(
        p(-3.4, -4.2), p(-4.7, -1.3), p(-4.4, 3.5),
        p(-2.5, 4.9) + p(2.0, 5) + p(3.7, 3.7),
        p(4.7, 3.0) + p(4.9, .2) + p(3.6, -1.3),
        p(4.2, -3.1) + p(2.1, -4.3) + p(.3, -4.5),
        fill="#feead1", outline="#9b785f", width=.87,
    )
    art.cloth_line(p(-3.2, 2.9), p(-.7, 2.5), color="#d4aa89", width=.72)
    art.cloth_line(p(3.3, -1.2), p(1.3, -.6), p(1.1, 1.1), color="#bd9578", width=.71)


def render_salute(animation, frame):
    """Render frame 0–95 at 25 fps, shoulders and shoes in their usual place."""
    if frame in (0, 95):
        return pose(animation.rest)

    salute = gesture(frame, 1, 18, 68, 94)
    tucks = gesture(frame, 1, 15, 69, 94)
    nod = gesture(frame, 60, 69, 71, 83)
    blink = gesture(frame, 63, 67, 70, 75)

    # Clear the original sleeve and knuckle tips outside the seams. The arm
    # behind her reaches into the covered area as it bends, so its fist is
    # hidden by the opaque torso instead of dissolving or changing hands.
    base = cutout(animation.rest, [
        (0, 0), (192, 0), (192, 97), (117, 97), (117.5, 107),
        (117.7, 135), (120.1, 138), (122.7, 146), (132, 155), (146, 208),
        (48, 208), (64, 155), (69.6, 146), (71.6, 140), (72.8, 136),
        (75.4, 116), (76.3, 106), (76.6, 97), (0, 97),
    ])
    # Keep the original brow and open-eye pixels registered with the fringe.
    base = eyes(base, blink)

    far, near = Art(), Art()
    shoulder, elbow, cuff, hand = arm_pose(LEFT_REST, LEFT_SALUTE, tucks, 2.7)
    sleeve(far, shoulder, elbow, cuff, 8.1 + tucks, fabric="#d8a665")
    fist(far, cuff, hand, .18)

    shoulder, elbow, cuff, hand = arm_pose(RIGHT_REST, RIGHT_SALUTE, salute, -3.5)
    sleeve(near, shoulder, elbow, cuff, 8.1 + 1.9*salute, fabric="#edbd74")
    fist(near, cuff, hand, salute)

    sprite = over(far.sprite(), base, near.sprite())
    # Hand the original cuffs over while their silhouettes are still aligned.
    redraw = gesture(frame, 0, 4, 90, 95)
    if redraw < 1:
        sprite = straight(premultiplied(animation.rest) * (1 - redraw)
                          + premultiplied(sprite) * redraw)

    # A small nod follows the hold, while the hands are still in position.
    breathing = math.sin(frame * math.tau / 78)
    return pose(sprite,
                tilt=-.55 * salute + .16 * breathing * redraw + 1.65 * nod,
                lift=.91 * salute + .35 * breathing * redraw - 2.75 * nod,
                drift=(.22 * math.sin(frame * math.tau / 101) + .004 * frame) * redraw)

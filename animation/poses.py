"""Generate registered pointer poses and jacket samples."""
from PIL import Image
import numpy as np

STEPS = 4

def offset(view, number, reach):
    # Balance the different head centres of the source poses at the scarf.
    # Keep every sleeve, cuff and hand on one rigid whole-pixel translation.
    angle = np.pi * number / 8
    centre = np.nonzero(view[22:76, :, 3] > 160)[1].mean()
    bias = int(round((95.5-centre)*.39))
    dx = bias + round(reach*np.sin(angle))
    dy = round(-reach*np.cos(angle))
    return dx, dy


def complete(view, number, reach):
    dx, dy = offset(view, number, reach)
    # Keep the entire upper cel intact. The pleated skirt ends at a
    # different height in each direction. Remove only the leg pixels that
    # start below it and restore the same original, unshifted stance.
    torso = view.copy()
    edge = torso[148:156]
    below = np.maximum.accumulate(edge[:,:,0] > 149, axis=0)
    edge[below] = 0
    torso[156:] = 0
    torso = np.roll(torso, (dy,dx), axis=(0,1))
    legs = view.copy()
    legs[:148+dy] = 0
    legs[148+dy:158] = view[158][None,:,:]
    joined = Image.fromarray(legs)
    joined.alpha_composite(Image.fromarray(torso))
    dest = np.array(joined)
    assert np.array_equal(np.roll(dest,-dx,axis=1)[10+dy:147+dy], view[10:147])
    assert np.array_equal(dest[159:],view[159:])
    return joined


def generate(dest, idle, looks):
    dest.mkdir(exist_ok=True,parents=True)
    rests=[np.asarray(x) for x in idle]
    turns=[np.asarray(x) for x in looks]
    assert (len(rests),len(turns))==(96,16)
    assert all(np.array_equal(r[167:],rests[0][167:]) for r in rests+turns)
    sprites=Image.new('RGBA',(192*8,208*2*STEPS))
    for step in range(STEPS):
        for n,pose in enumerate(turns):
            art=complete(pose,n,step)
            sprites.paste(art,(n%8*192,(2*step+n//8)*208))
            assert 10<=art.getbbox()[1]<19 and art.getbbox()[3]==203
    sprites.save(dest/'poses.png',compress_level=7)
    cloth=Image.new('RGBA',(64,56*96))
    for n,fr in enumerate(rests):
        cloth.paste(Image.fromarray(fr[104:160,64:128]),(0,n*56))
    cloth.save(dest/'pose_cloth.png',compress_level=7)
    print('Verified',16*STEPS,'upper-body cels, original cuffs, planted shoes',sprites.size)

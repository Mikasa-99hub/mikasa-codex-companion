"""Two diagonally seated poses. The same finger traces each mark on the ground."""
import math

import numpy as np
from PIL import Image

from uniform_animation import (
    Art, CELL, cell, cutout, cv2, gesture, mitten, over, pose, premultiplied,
    sleeve, smooth, straight, stroke,
)


SQUAT_FRAMES = 176
DRAW_START, DRAW_END = 47, 125


def mix(a, b, t):
    return tuple(u+(v-u)*t for u,v in zip(a, b, strict=True))


def rigid(image, pivot, dx, dy, clockwise):
    transform = cv2.getRotationMatrix2D(pivot, -clockwise, 1.)
    transform[:, 2] += (dx, dy)
    return straight(cv2.warpAffine(premultiplied(image), transform, CELL,
                                   flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT))


def head_layers(animation):
    """Each orientation uses one whole, unscaled, painted face and collar."""
    rest = cutout(animation.rest, [(0,0), (192,0), (192,95), (117,95), (110,99.7),
                                    (96,101), (82,99.7), (75,95), (0,95)])
    bowed = cutout(cell(animation.atlas,9,7), [(0,0),(192,0),(192,88),(119,88),
                    (114,92),(105,94.8),(92,95.6),(80,93.1),(72,88),(0,88)])
    side = cutout(cell(animation.atlas,9,6), [(0,0),(192,0),(192,86),(118,86),
                  (116,92.3),(112,94.5),(101,95.3),(94,93.6),(78,88),(74,91),(0,91)])
    # Keep the gold of the old collar out of the side view after the turn.
    px=np.asarray(side).copy()
    lining=(px[:,:,1]>65)&(px[:,:,3]>0)
    px[85:,:,:3][lining[85:]]=(91,40,51)
    return rest, bowed, Image.fromarray(px)


# Corresponding contours in the supplied cels: silhouette, part, temple,
# fringe, eyelids, chin and scarf. Move each contour once, in head space.
_FORWARD = (
    ( 0, 48, 76, 84,  90,  96, 101, 107, 114, 121, 141),
    ( 7, 81, 86, 89,  92,  96, 100, 105, 108, 111, 114),
    (29, 61, 76, 85,  90,  95,  99, 105, 112, 120, 130),
    (38, 59, 83, 89,  92,  95, 101, 104, 110, 120, 133),
    (48, 58, 81, 86,  90,  94, 101, 108, 112, 120, 134),
    (57.6,58,75, 79,  83,  89, 94.2,99, 109.5,118, 134),
    (62, 58, 75, 79,  83,  89,  94,  97, 110, 118, 133),
    (68, 59, 76, 79,  83,  88,  91,  93, 110, 117, 132),
    (72, 60, 78, 82,  87,  89,  91,  97, 110, 116, 131),
    (81.5,66,78, 83,  88,  93,  98, 104, 110, 116, 127),
    (90, 74, 80, 85,  89,  94,  98, 104, 110, 116, 119),
    (101,74, 80, 85,  89,  94,  98, 104, 110, 116, 119),
)
_SIDE = (
    ( 0, 48, 76, 84,  90,  96, 101, 107, 114, 121, 141),
    ( 7, 80, 85, 89,  92,  94,  99, 103, 106, 109, 112),
    (31, 59, 76, 87,  98, 108, 113, 118, 122, 126, 131),
    (40, 57, 97,107, 112, 115, 118, 124, 126, 128, 133),
    (49, 56,107,109, 112, 114, 118, 124, 126, 128, 133),
    (59.5,56,101,104,108, 114, 119, 124, 126, 128, 132),
    (63, 57,100,104, 108, 114, 119, 122, 125, 127, 131),
    (67, 58,100,104, 108, 114, 117, 119, 124, 126, 130),
    (71, 60,100,104, 109, 113, 115, 120, 123, 125, 129),
    (79.5,68,92,100,103, 107, 112, 115, 118, 121, 126),
    (87, 74, 80, 85,  89,  94,  98, 104, 110, 115, 118),
    (95, 74, 80, 85,  89,  94,  98, 104, 110, 115, 118),
)


def inbetween(first, last, amount, *, reverse=False, bow=False):
    """Resample at common landmarks before changing cels, keeping one eye line."""
    if amount<=0:
        return first
    if amount>=1:
        return last
    a=np.array(_FORWARD,dtype=np.float32)
    b=np.array(_SIDE,dtype=np.float32)
    if reverse:
        # The starting hair part is asymmetric in the opposite view.
        a[2:,1:]=191-a[2:,:0:-1]
        a[5:9,1:]=((57,73,77,81.5,87,92,97,108,116,133),
                   (58,73,77,81,87,94,97,108,116,133),
                   (59,74,78,81,88,98,100,108,116,132),
                   (60,75,81,87,94,100,102,108,114,131))
        a[3:5,1:]=((58,76,82,86,88,90,96,99,107,132),
                   (57,79,83,86,89,90,97,106,110,133))
    if bow:
        b=a.copy()
        b[:,0]=(0,7,36,45,55,63.5,67.5,71.5,76,81.5,87,95.5)
        b[5:10,2:-1]-=1
    target=a+(b-a)*amount
    if not bow:
        target[2:10,0]+=np.array([.4,.9,1.3,1.65,1.65,1.5,1.2,.3])*math.sin(amount*math.pi)
    y=np.arange(106,dtype=np.float32)
    x=np.arange(192,dtype=np.float32)
    def guides(keys):
        return np.stack([np.interp(y,target[:,0],col) for col in keys.T],axis=1)
    mid=guides(target)
    def sample(head,keys):
        mapped=guides(keys)
        sy=np.repeat(mapped[:,:1],192,axis=1).astype(np.float32)
        sy+=np.maximum(0,y-target[-1,0])[:,None]
        if not bow:
            arc=np.exp(-((y[:,None]-target[2,0])/8)**2)
            sy+=arc*np.clip((x[None,:]-90)/12,-3.6,1.6)*((1 if keys is b else 0)-amount)
        sx=np.array([np.interp(x,[0,*row[1:],191],[0,*col[1:],191])
                     for row,col in zip(mid,mapped,strict=True)],dtype=np.float32)
        return cv2.remap(premultiplied(head),sx,sy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
    pixels=np.zeros((208,192,4),np.float32)
    texture=smooth((amount-.14)/.72)
    if not bow:
        # The far eye is occluded last. Delay the change of texture until
        # its visible width has narrowed behind the fringe.
        def ramp(t):
            t=np.clip(t,0,1)
            return t*t*(3-2*t)
        far=ramp((x[None,:]-mid[:,6:7])/4)*ramp((y[:,None]-40)/13)*ramp((79-y[:,None])/10)
        wipe=ramp((amount-.58)/.2+(x[None,:]-mid[:,8:9])*.13)
        texture=((1-far)*texture+far*wipe)[:,:,None]
    pixels[:len(y)]=sample(first,a)*(1-texture)+sample(last,b)*texture
    return straight(pixels)


def side_blink(head, level):
    if level<=0:
        return head
    lids=Art()
    # Stay inside the skin bordered by the bangs. The far lid is mostly hidden.
    y=59.7+5.3*level
    lids.path((100,58),(104,56,110,56,114.4,58.4),
              (114,y+1.5),(108,y+2.5),(101,y+1.3),fill="#fce6cc",outline=None)
    if level>.3:
        bottom=69.7-4.45*smooth((level-.3)/.7)
        lids.path((101,bottom),(113,bottom),(112,68.5),(105,69),(102,68),
                  fill="#fce6cc",outline=None)
    lids.path((100.5,y-.6),(105,y+2.1*level,110,y+.35+2*level,113.8,y+.25),
              outline="#352a2a",width=1.53)
    return over(head,lids.sprite())


def profile(head, pull):
    if pull == 0:
        return head
    top = 80 - 12*pull
    art = Art()
    art.path((85,81), (89,79,93,top+1,99,top+.8),
             (105,top,116,top+1,121,top+3.5), (125,top+6,119,88,116,90),
             (110,93,96,89,88,85), fill="#753844",outline="#552834",width=1)
    art.cloth_line((93,top+6.5), (101,top+2,113,top+5,120,top+6),
                   color="#954b5b",width=1.1)
    art.cloth_line((101,top+9.4), (107,top+7.9,116,top+11.1,119,top+9.4),
                   color="#632c38",width=.95)
    cloth = art.sprite()
    cloth.putalpha(cloth.getchannel("A").point(lambda v: round(v*smooth(pull*3))))
    return over(head,cloth)


def bent_leg(side, depth, swing):
    # From a front stance the hips travel back while the knees fold forward.
    # The ankles are the common pivot for the two independent shins.
    art=Art()
    ankle=(96+side*8.4,190.5)
    hip=(96+side*8.4-depth*(11+side*1.2), 147 + depth*26)
    knee=(96+side*8.4+17.2*swing+1.4*side*depth, 169 + 5.1*swing - 10.4*depth - 1.9*side*depth + 2.25*math.sin(math.pi*depth))
    sock=mix(knee,ankle,.23)
    stroke(art,(hip,knee,sock),"#b28d76",14.3)
    stroke(art,(hip,knee,sock),"#ffe8cf" if side<0 else "#f3d5bc",12.9)
    pivot=(ankle[0]+.55*depth,187)
    art.cloth_line(sock,pivot,ankle,color="#393a47" if side<0 else "#31313a",width=11.7)
    art.oval((pivot[0]-5.7,181.2,pivot[0]+5.7,192.6),"#393a47" if side<0 else "#31313a")
    return art.sprite()


def uniform(depth, turn, sway):
    # The front of the skirt rises over both knees as the back pools at the heels.
    art=Art()
    def p(x,y,u,v):
        return (x+(u-x)*depth+sway, y+(v-y)*depth)
    hem=[p(68,154,57,183),p(78,156,71,185),p(90,157,87,182),
         p(104,157,97,174),p(115,155,103,165),p(124,153,108,158)]
    top=[p(75+8.35*i,134,69+6.6*i,161-2*i) for i in range(6)]
    art.path(*top,*reversed(hem),fill="#44434a",outline="#332f37",width=1.15)
    for j in range(5):
        art.path(top[j],top[j+1],hem[j+1],hem[j],
                 fill=("#414047","#4a4951","#393940","#47464d","#3c3b43")[j],
                 outline="#302f36",width=.73)
    art.cloth_line(*[mix(a,b,.87) for a,b in zip(top,hem)],color="#55545b",width=.78)
    # Collar centre and waist diverge, making the body lean over the drawing hand.
    def u(x,y):
        level=(y-93)/46
        return (96+(x-96)*(1-.13*turn)+depth*(4.3-16*level)+sway,
                y+depth*(44-13*level-.28*(x-96)))
    art.path(u(75,93),u(117,93),u(118,133),u(120,139),u(99,141),u(96,138),
             u(93,141),u(72,139),u(74,131),fill="#edbd73",outline="#925f44",width=1)
    art.path(u(75,96),u(76,126),u(74,136),u(81,137),u(82,100),
             fill="#dba863",outline=None)
    centre=96+7*turn
    art.path(u(centre-13,94),u(centre+12,94),u(centre,113),
             fill="#fef8e7",outline="#9c7144",width=1)
    for side in (-1,1):
        art.path(u(centre,99),u(centre+side*9,98),u(centre+side*6,106),u(centre+side*1,104),
                 fill="#586b8b",outline="#383542",width=.78)
    art.cloth_line(u(centre-15,99),u(centre-16,104),u(centre,114),
                   u(centre,138),color="#ae7d46",width=.94)
    for y in (119,131):
        x,y1=u(centre-1,y)
        art.oval((x-2.4,y1-2.4,x+2.4,y1+2.4),"#e1d9c9","#895d3b",.89)
    art.cloth_line(u(77,124),u(85,124),u(85,126),u(77,126),color="#bf8852",width=.85)
    return art.sprite()


def scarf_ends(depth, turn, sway, direction, flutter):
    back, front = Art(), Art()
    if turn>0:
        x,y=81+sway,84+44*depth
        back.path((x,y),(x-4,y+5,x-21*turn+flutter*.4,y+20,x-24*turn+flutter,y+35),
                  (x-15*turn+flutter,y+38),(x+3,y+20),(x+8,y+1),
                  fill="#713546",outline="#552632",width=1)
    x,y=96+direction*15+sway,89+42*depth
    u,v=96+direction*18-12*depth+sway,137+17*depth
    if direction < 0:
        x+=10*depth
        u+=8*depth
    w=7-3.7*turn
    front.path((x-w,y),(x+w,y),(u+w,v),(u-w,v),fill="#723545",outline="#562933",width=.9)
    for j in range(4):
        xx=u-w+j*w*.59
        front.cloth_line((xx,v-3),(xx+.3,v+1),color="#522331",width=.8)
    # Join the rear scarf to the lifted collar behind the hair.
    if turn>0:
        a=80+sway+3*depth
        b=87+43*depth
        front.path((a-1,b-6), (a+9,b-10),(a+34,b+2),(a+30,b+11),
                   (a+21,b+12,a+10,b+9,a-2,b+8),(a-2,b+2),
                   fill="#703442",outline="#572535",width=.94)
        front.cloth_line((a+3,b+5),(a+12,b+7,a+18,b+9,a+27,b+9),
                         color="#893f4d",width=1.15)
    tail,collar=back.sprite(),front.sprite()
    tail.putalpha(tail.getchannel("A").point(lambda p: round(p*smooth(turn*4))))
    return tail,collar


def circle(frame):
    # Integrate a cosine velocity ramp. The finger glides at an even pace
    # between contact and lift-off instead of braking at every revolution.
    elapsed=max(0,min(DRAW_END-DRAW_START,frame-DRAW_START))
    length=DRAW_END-DRAW_START
    ramp=7
    def distance(t):
        return (t-ramp/math.pi*math.sin(t*math.pi/ramp))/2
    if elapsed<ramp:
        span=distance(elapsed)
    elif elapsed>length-ramp:
        span=length-ramp-distance(length-elapsed)
    else:
        span=elapsed-ramp/2
    angle=2*math.tau*span/(length-ramp)
    def at(a):
        shift=smooth((a-math.tau)/math.tau)
        return (141+8.95*math.cos(a+2.12)+1.05*shift,
                193.3+3.4*math.sin(a+2.12)+.48*shift)
    mark=Art()
    alpha=smooth((151-frame)/18)
    if angle>0 and alpha>0:
        pts=[at(t) for t in np.linspace(0,min(angle,math.tau),66)]
        mark.cloth_line(*pts,color=(93,68,68,round(alpha*186)),width=1.08)
        if angle>math.tau:
            pts=[at(t) for t in np.linspace(math.tau,angle,66)]
            mark.cloth_line(*pts,color=(126,83,74,round(alpha*137)),width=.86)
    return at(angle),mark.sprite(),angle+2.12


def limbs(depth, brace, reach, finger, tip, sway):
    rear,near=Art(),Art()
    tx,ty=tip
    # Rotate the forearm about a flexing elbow as the near hand braces.
    # Keep its length while the palm changes from vertical to horizontal.
    a=(77+9*depth+sway,100.3+42.7*depth)
    e=(a[0]-3.4-.2*depth-5.6*math.sin(math.pi*brace),a[1]+16.9+3.9*depth)
    angle=math.radians(-11+108*brace)
    along=(math.sin(angle),math.cos(angle))
    c=tuple(k+(18.4-1.85*brace)*u for k,u in zip(e,along))
    h=tuple(k+(4.6+1.25*brace)*u for k,u in zip(c,along))
    sleeve(near,a,e,c,8.1+1.5*depth)
    mitten(near,c,h,.68+.24*depth)
    # The far fingertip leads. Follow it from the wrist, then the elbow.
    a=(115+2*depth+sway,100.3+43.8*depth)
    lift=math.sin(math.pi*reach)
    bend=math.radians(17.5+.72*(tx-141))
    dx,dy=math.sin(bend),math.cos(bend)
    end=(tx-8.12*dx-1.38*dy,ty-8.12*dy+1.38*dx)
    c=mix((122+6*depth,135.4+35*depth),(end[0]-6.2*dx,end[1]-6.2*dy),reach)
    h=mix((122.6+7*depth,140+36*depth),end,reach)
    c=(c[0]+3.5*lift,c[1]-2.5*lift)
    h=(h[0]+3.5*lift,h[1]-2.5*lift)
    e=(a[0]+(c[0]-a[0])*.53+3.7*depth+2.4*lift,
       a[1]+(c[1]-a[1])*.48+.8*depth)
    sleeve(rear,a,e,c,8.1+1.5*depth,fabric="#deaa65")
    mitten(rear,c,h,.68+.24*depth,finger)
    return rear.sprite(),near.sprite()


def squat_pose(animation,heads,direction,frame):
    if frame==0 or frame==SQUAT_FRAMES-1:
        return pose(animation.rest)
    tip,ground,phase=circle(frame)
    # Separate anticipation, weight transfer, kneeling, contact and recoil.
    turn=gesture(frame,2,30,145,173)
    torso=gesture(frame,5,35,139,170)
    flex=gesture(frame,6,37,139,168)
    weight=gesture(frame,5,40,137,169)
    recoil=gesture(frame,29,40,40.1,51)-.75*gesture(frame,157,167,167.1,174)
    breath=gesture(frame,38,52,122,137)*math.sin(math.tau*(frame-48)/61)
    depth=weight+.031*recoil+.012*breath
    swing=flex+.11*math.sin(math.pi*flex)
    brace=gesture(frame,12,40,139,164)
    pull=gesture(frame,20,43,136,155)
    reach=gesture(frame,27,DRAW_START,DRAW_END,145)
    finger=gesture(frame,33,46,126,138)
    motion=gesture(frame,39,53,121,135)
    sway=motion*1.38*math.cos(phase-.36)-1.32*math.sin(math.pi*weight)
    nod=.93*motion*math.sin(phase-.7)+.45*breath
    start=heads[0] if direction>0 else heads[0].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    head=inbetween(start,heads[2],turn,reverse=direction<0)
    head=profile(side_blink(head,gesture(frame,80,85,87,94)),pull)
    settle=gesture(frame,30,42,42.1,54)-.9*gesture(frame,155,166,166.1,175)
    head=rigid(head,(96,88), 4.7*depth+sway+2.3*turn+.55*nod,
               43.5*weight+1.8*turn+2.5*settle+nod-.85*gesture(frame,2,7,7.1,16),
               4.5*turn+11.5*weight+1.8*settle+.87*nod)
    flutter=(-4.6*math.sin(math.pi*weight)+2.8*settle+1.5*breath+.72*nod)
    back,front=scarf_ends(depth,torso,sway,direction,flutter)
    rear,near=limbs(depth,brace,reach,finger,tip,sway)
    jacket=uniform(depth,torso,sway)
    image=over(ground,back,rear,bent_leg(1,depth,swing),bent_leg(-1,depth,swing),
               jacket,front,near,head)
    if direction<0:
        image=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    # Both sides return to the identical neutral cel, with fixed shoe pixels.
    image.paste(animation.rest.crop((77,189,115,208)),(77,189))
    transition=gesture(frame,0,5,170,175)
    if transition<1:
        image=straight(premultiplied(animation.rest)*(1-transition)+premultiplied(image)*transition)
    return pose(image)


def squat_frames(animation, direction):
    if direction not in (-1,1):
        raise ValueError("Expected left or right")
    heads=head_layers(animation)
    return tuple(squat_pose(animation,heads,direction,f) for f in range(SQUAT_FRAMES))

"""A quiet, downward look at the scarf, with a small cloud off the fringe."""
import math
from functools import lru_cache

import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

from uniform_animation import (
    Art, CELL, blush, cutout, eyes, gesture, mitten, over, pose, premultiplied,
    sleeve, smooth, straight,
)
from squat_action import head_layers, inbetween, rigid


THOUGHT_COUNT = 144
MOTIFS = ("挠头", "咧嘴笑", "欢呼", "星星眼")
CLOUD_SIZE = (64,80)


def bowed_lids(head, level):
    """The chin-down source has its own eye line, below the forward-facing eyes."""
    if level <= 0:
        return head
    art = Art()
    for lx,rx,side in ((74.5,88.4,-1),(102.3,116.65,1)):
        mid=(lx+rx)/2
        y=62.6+6*level
        def at(x,dy):
            return x, y+dy-(x-mid)*side*.13
        art.path((lx,61.25),(mid,60,rx-2,61,rx+.25,62.9),
                 at(rx+.15,1.6),at(mid,2.4),at(lx-.2,1.35),
                 fill="#fde7cd",outline=None)
        if level>.36:
            cover=73.2-5.4*smooth((level-.36)/.64)
            art.path((lx+.4,cover),(rx-.4,cover),(rx-1.4,72.9),
                     (mid,74.7),(lx+2.8,73),(lx+.6,70.3),fill="#fde7cd",outline=None)
        art.path(at(lx+.2,0), at(lx+3,1.9*level)+at(rx-3,1.9*level)+at(rx-.5,0),
                 outline="#392829", width=1.55)
    return over(head,art.sprite())


def bare_coat(animation):
    core=cutout(animation.base,[(0,89),(192,89),(192,135),(120,135),(122,143),
                      (124,147),(134,154),(144,208),(48,208),(63,154),(69,146),
                      (71.2,141),(73,136),(0,136)])
    rgba=np.asarray(core).copy()
    # Reuse the unoccluded half of the jacket behind the moving end of the scarf.
    for y in range(99,139):
        for x in range(103,120):
            r,g,b,a=map(int,rgba[y,x])
            if a and (r<164 and r>g+15 or x>=105 and x<119 and b>=g+2 and r>65):
                rgba[y,x]=rgba[y,192-x]
    return Image.fromarray(rgba)


def held_scarf(gather, close, breath):
    # The edge of the wool runs continuously from the collar to the two fists.
    x=113-14*gather-1.4*close
    y=131-13*gather-24*close+breath
    art=Art()
    w=7.6+2.1*gather+1.5*close
    art.path((104,92),(120,92),(119,99,117,101,x+w,y-3),
             (x+w+.6,y+5),(x+4,y+7,x-2,y+7.7,x-w,y+5.8),
             (x-w,y-3),(x-w*.86,y-9,103,101,104,92),
             fill="#7b394a",outline="#592734",width=1)
    art.cloth_line((116,98),(113,104,x+w-3,y-6,x+w-2,y+3),
                   color="#9e5362",width=1.05)
    art.cloth_line((107,99),(107,105,x-w+1.5,y-6,x-w+2,y+4),
                   color="#642d3a",width=1.04)
    for j in range(7):
        u=x-w+1.1+j*(2*w-2.2)/6
        art.cloth_line((u,y+2.2),(u+.35,y+7-.64*abs(j-3)),color="#522531",width=.86)
    return art.sprite(),(x,y)


def hold(animation, coat, heads, i):
    if i in (0,THOUGHT_COUNT-1):
        return pose(animation.rest)
    lean=gesture(i,4,27,112,140)
    gather=gesture(i,20,44,103,126)
    reach=gesture(i,7,31,113,136)
    close=gesture(i,47,65,84,105)
    blink=max(gesture(i,9,13,16,21),gesture(i,59,65,82,90),gesture(i,122,127,130,136))
    breath=math.sin((i-30)*math.tau/48)*.66*lean
    bow=gesture(i,7,23,121,137)
    head=inbetween(eyes(heads[0],blink),bowed_lids(heads[1],blink),bow,bow=True)
    head = blush(head,.16*gather+.15*close)
    dx = 1.7*lean+1.2*close
    dy = 5.4*lean+.6*breath+1.25*close
    head = rigid(head,(96,87),dx,dy,2.2*lean-6.4*close)
    scarf,(cx,cy)=held_scarf(gather,close,breath)
    sleeves, hands=Art(),Art()
    for side in (-1,1):
        u=reach if side>0 else gesture(i,16,41,106,130)
        tx=cx+side*(7.5+1.2*gather)
        ty=cy-.4+side*1.15
        x0=96+side*26.7
        hx=x0+(tx-x0)*u
        hy=141+(ty-141)*u
        wx=hx+side*(-.7+5.6*u-2*close+4.3*math.sin(u*math.pi))
        wy=hy-5.9+8.8*u+2.3*close
        ex=96+side*(22.6-3.2*u+3.6*math.sin(math.pi*u)+.45*close)
        ey=117.4+8.5*u-10.7*close+breath*.36
        sleeve(sleeves,(96+side*19.1,100.8+.8*lean),(ex,ey),(wx,wy),8.15+1.4*u)
        mitten(hands,(wx,wy),(hx,hy),.69+.22*u)
    cowl=Art()
    cowl.path((75,88),(117,88),(119,98),(112,101.4,87,103,75,96.5),
              fill="#713444",outline="#532635",width=1.05)
    if close>.015:
        # The folded tip lies against the cheek. Its outer edge stays between both hands.
        fold=Art()
        y=100-13.6*close+breath
        fold.path((cx-10.5,102),(cx-11,y+2,cx-7,y-2,cx+1,y+.3),
                  (cx+4,y+1,cx+10.3,y-.7,cx+10.6,102),
                  (cx+4,103,cx-6,103,cx-10.5,102),fill="#814051",outline="#5a2734",width=.86)
        fold.cloth_line((cx-8,y+3),(cx-3,y+6,cx+4,y+2,cx+8,y+4),color="#aa5b6c",width=1)
        tip=fold.sprite()
        tip.putalpha(tip.getchannel("A").point(lambda p: round(p*smooth(close*4))))
    else:
        tip=Image.new("RGBA",CELL)
    sprite=over(coat, sleeves.sprite(), scarf, cowl.sprite(), head, tip, hands.sprite())
    blend=gesture(i,0,6,137,143)
    if blend<1:
        sprite=straight(premultiplied(animation.rest)*(1-blend)+premultiplied(sprite)*blend)
    return pose(sprite,tilt=.22*lean,lift=-.73*lean-.43*breath,drift=-.22*lean)


@lru_cache(maxsize=len(MOTIFS))
def cloud_art(variant):
    """A single clean portrait from the supplied frames. Never include the phone UI."""
    with Image.open(Path(__file__).resolve().parents[1] / "inputs" / "eren-faces.png") as strip:
        if strip.size!=(256*len(MOTIFS),256):
            raise ValueError("Portrait strip does not match the expression list")
        head=strip.crop((variant*256,0,variant*256+256,256))
    size=4
    face=Image.new("RGBA",(56*size,52*size))
    d=ImageDraw.Draw(face)
    blobs=[(13,24,10,11),(18,15,10,10),(30,13,11,11),(42,18,9,10),
           (43,28,10.5,10.5),(37,37,11,10),(26,39,11,11),(14,34,10,10),(28,26,18,18)]
    for pad,c in ((1.45,"#714053"),(0,"#fffaf0")):
        for x,y,w,h in blobs:
            d.ellipse(((x-w-pad)*size,(y-h-pad)*size,(x+w+pad)*size,(y+h+pad)*size),fill=c)
    edge=(44 if variant == 0 else 42)*size
    portrait=head.resize((edge,edge),Image.Resampling.LANCZOS)
    face.alpha_composite(portrait,((face.width-edge)//2,(face.height-edge)//2))
    return face


def cloud(i,variant):
    # Translate in quarter-pixel increments so the bubble doesn't click up or down.
    show=gesture(i,25,39,103,119)
    if i<=15 or i>=127:
        return Image.new("RGBA",CLOUD_SIZE)
    frame=Image.new("RGBA",(CLOUD_SIZE[0]*4,CLOUD_SIZE[1]*4))
    pen=ImageDraw.Draw(frame)
    for k,(x,y,r) in enumerate(((56,70,2.35),(50,65,3.1),(44,59,3.85))):
        scale=gesture(i,15+k*3,20+k*3,118-k*3,127-k*3)
        if scale>.09:
            z=r*scale
            pen.ellipse(((x-z)*4,(y-z)*4,(x+z)*4,(y+z)*4),"#fff9ef","#734052",4)
    if show:
        art=cloud_art(variant)
        pop=gesture(i,33,39,39.1,47)
        scale=.48+.52*show+.026*pop
        pic=art.resize((round(art.width*scale),round(art.height*scale)),Image.Resampling.LANCZOS)
        pic.putalpha(pic.getchannel("A").point(lambda p: round(p*show)))
        x=round((31.5+(1-show)*7)*4-pic.width/2)
        y=round((35.5+(1-show)*15+1.05*math.sin((i-19)*math.tau/72))*4-pic.height/2)
        frame.alpha_composite(pic,(x,y))
    tile=frame.resize(CLOUD_SIZE,Image.Resampling.LANCZOS)
    detail=tile.convert("RGB").filter(ImageFilter.UnsharpMask(radius=.85,percent=75,threshold=4))
    tile.paste(detail.crop((12,15,51,53)),(12,15))
    alpha=frame.getchannel("A").resize(CLOUD_SIZE,Image.Resampling.LANCZOS)
    tile.putalpha(alpha.point(lambda p: p if p>=6 else 0))
    return tile


def thought_layers(animation):
    """Keep only one set of body cels. Each visit uses one cloud strip."""
    coat=bare_coat(animation)
    heads=head_layers(animation)
    body=tuple(hold(animation,coat,heads,i) for i in range(THOUGHT_COUNT))
    clouds=tuple(tuple(cloud(i,v) for i in range(THOUGHT_COUNT)) for v in range(len(MOTIFS)))
    return body,clouds


def with_cloud(body,tile):
    frame=body.copy()
    frame.alpha_composite(tile)
    return frame


def thought_frames(animation):
    body,clouds=thought_layers(animation)
    return tuple(tuple(with_cloud(sprite,tile) for sprite,tile in zip(body,row,strict=True))
                 for row in clouds)

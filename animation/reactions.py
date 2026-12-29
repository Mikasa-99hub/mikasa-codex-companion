"""New cels for the existing school uniform. All points are in the original 192 x 208 space."""
from functools import lru_cache
import math
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from uniform_animation import (
    Art, CELL, X, Y, over, cutout, eyes, arm, gesture, smooth, wave_palm, pose, reach, sleeve,
    mitten, REST, SUPPORT, CHIN, PRAYER, pressed_palm, premultiplied, straight,
)
from align_mikasa import clean

# Keep all effects inside the cell, leaving the upper-right badge alone.
@lru_cache(None)
def balloon(words):
    box = Art()
    if words == "艾伦！":
        box.path((7,21),(14,15),(63,14),(69,21),(67,41),(59,46),(61,55),(48,47),
                 (13,47),(6,39),fill="#fff9eb",outline="#2d1c29",width=1.75)
        size,center=17.5,40
    else:
        box.path((53,47),(32,50,6,47,6,31),(5,16,18,12,37,12),
                 (57,12,70,16,70,30),(70,37,66,42,61,44),
                 (62,49,64,51,66,54),(58,51,56,49,53,47),
                 fill="#fffbf3",outline="#473040",width=1.55)
        size,center=14,38
    default = Path(os.environ.get("WINDIR", ".")) / "Fonts" / "msyhbd.ttc"
    font_path = os.environ.get("MIKASA_FONT", str(default))
    try:
        font = ImageFont.truetype(font_path, round(size*4))
    except OSError as exc:
        raise ValueError("Set MIKASA_FONT to a local CJK font for the speech bubbles") from exc
    box.brush.text((4*center,4*30),words,font=font,anchor='mm',fill='#201721')
    return box.sprite()


def speak(sprite,words,value,offset):
    if value<=0: return sprite
    scale=.68+.32*value+.035*math.sin(value*math.pi)
    from align_mikasa import move
    tile=move(balloon(words),y=offset+2*(1-value),sx=scale,sy=scale,pivot=(61,53))
    tile.putalpha(tile.getchannel('A').point(lambda a: round(a*value)))
    return over(sprite,tile)


def wash(image, level):
    result=image.copy()
    result.putalpha(image.getchannel("A").point(lambda n: round(n*level)))
    return result


def shade(sprite,level,angry,frame):
    if level<=0: return sprite
    # The forehead shadow follows the face, its intensity stays fixed while the ink flickers.
    shadow=np.clip((Y-29)/15,0,1)*np.clip((77-Y)/(13 if angry else 17),0,1)
    shadow*=np.clip((34-np.abs(X-96))/10,0,1)
    shadow*= (.91 if angry else .77)*level
    raw=np.array(sprite)
    raw[:,:,:3]=np.rint(raw[:,:,:3]*(1-shadow[:,:,None])+shadow[:,:,None]*np.array([40,27,48]))
    ink=Art()
    pattern=frame//2%5
    incline=(-.66,.06,.64,-.49,.24)[pattern]
    for column in range(18):
        x=72+2.8*column
        d=abs(x-96)
        top=39+.43*d+1.8*math.sin(6.6*column+pattern)
        end=(64 if angry else 58)-.14*d+math.sin(column*2.66+pattern)*2
        ink.cloth_line((x-incline*4,top),(x+incline*6,end),color=(19,13,23,214),width=1.15)
        if pattern in (0,3) or angry:
            ink.cloth_line((x+incline*3,top+2),(x-incline*6,end-1),color=(16,11,23,190),width=.88)
    if angry:
        for side in (-1,1):
            def p(x,y):
                return 96+side*x,y
            ink.path(p(6,65),p(22,59),p(21,69)+p(16,72)+p(6,65),
                     fill='#fffdf2',outline='#211820',width=1.23)
            ink.cloth_line(p(5,64.8),p(23,57.6),color='#17131d',width=2.1)
        ink.oval((93,75,101,80),'#fde7cc')
        ink.path((93,78.8),(96,76.8,98,76.8,101,78.8),outline='#6d3938',width=1.2)
    return over(Image.fromarray(raw),wash(ink.sprite(),level))


def dark(a,i,angry):
    length=68 if angry else 92
    weight=gesture(i,2,10 if angry else 19,length-18,length-4)
    breath=math.sin(math.tau*i/(length-1))
    tense=gesture(i,0,12,length-17,length-1)
    pinch=gesture(i,1,5,6,11) if angry else gesture(i,4,10,11,18)
    body=eyes(a.rest,max(pinch,weight*(1 if angry else .34)))
    body=shade(body,weight,angry,i)
    sprite=pose(body,tilt=(-1.3 if angry else 3.1)*tense,
                lift=tense*(.74*breath-2.6)+pinch*(3.5 if angry else -.8),
                drift=tense*(.35 if angry else -1.9))
    return speak(sprite,"艾伦！",gesture(i,7,12,49,57),0) if angry else sprite


def coat(a):
    # Trim both old cuffs along the hem before articulating either arm.
    return cutout(a.base,[(0,0),(192,0),(192,136),(120.6,136),(122.3,143),(123.7,147),
        (132,155),(150,208),(46,208),(62,155),(69.2,147),(70.7,142),(72.8,136),(0,136)])


def endcaps(a,body,i,n):
    # Change the sleeve drawing only at rest, before any hand leaves its side.
    u=gesture(i,0,4,n-5,n-1)
    return body if u>=1 else straight(premultiplied(a.rest)*(1-u)+premultiplied(body)*u)


def folded(a,base,i):
    up=gesture(i,4,21,81,95)
    press=gesture(i,16,23,30,38)
    tight=gesture(i,28,44,70,85)
    blink=max(gesture(i,6,9,10,14),gesture(i,73,76,77,82))
    brow=gesture(i,16,22,70,74)
    # Keep the hairline and bang intact and narrow each upper eyelid inward.
    brows=Art()
    for side in (-1,1):
        def p(x,y): return 96.5+side*x,y
        brows.path(p(6,60.8),p(12,59.4)+p(16,57.4)+p(21,55.2),
                   p(18,54.2),p(8.1,54.3),fill='#fde7cc',outline=None)
        brows.cloth_line(p(6.8,60.5),p(12.6,59.5)+p(16,57)+p(21,55.4),
                         color='#332526',width=1.94)
        brows.cloth_line(p(6.9,55),p(18.2,49),color='#554038',width=1.35)
    face=over(eyes(base,blink),wash(brows.sprite(),brow))
    # The back arm slides under the opposite sleeve first. The front cuff
    # comes across a little later, hiding the far hand between both elbows.
    behind,front=Art(),Art()
    for side,art in ((1,behind),(-1,front)):
        cross=gesture(i,29 if side>0 else 33,43 if side>0 else 49,70 if side>0 else 67,83)
        target=(18.3,119,-9.8,114,-14.2,111.7) if side>0 else (18.2,117.6,-8,110.4,-13.4,108.5)
        bent=reach(REST,PRAYER,up,6.5)
        coords=list(reach(bent,target,cross,2.6))
        coords[3]+=math.sin(cross*math.pi)*(5 if side>0 else -1.3)
        coords[5]+=math.sin(cross*math.pi)*(5 if side>0 else -1.3)
        praying=21<=i<=30
        arm(art,side,coords,size=.71+.2*up,palm=not praying)
        if praying: pressed_palm(art,side,press)
    sprite=endcaps(a,over(face,behind.sprite(),front.sprite()),i,100)
    return pose(sprite,tilt=1.3*press-3.7*tight, lift=-1.8*press+1.2*tight+.68*math.sin(math.tau*i/99),
                drift=-.68*tight)


def scarf(a,base,i):
    up=gesture(i,6,30,86,109)
    tug=gesture(i,26,44,72,92)
    sigh=gesture(i,36,51,62,85)
    blink=max(gesture(i,9,12,13,17),gesture(i,33,43,69,80))
    face=eyes(base,blink)
    arms,fold,grip=Art(),Art(),Art()
    arm(arms,-1,REST,size=.71)
    # Grip the upper edge first and lift it as a single connected fold.
    x=110.6-1.6*tug
    y=87-14.7*tug+.8*sigh
    ex,ey,wx,wy,hx,hy=reach(REST,(23.7,111-6*tug,x-91.8,y+6,x-96,y),up,8.4)
    wx+=9*math.sin(math.pi*up)
    hx+=10*math.sin(math.pi*up)
    sleeve(arms,(114.8,101.7),(96+ex,ey),(96+wx,wy),9.45)
    mitten(grip,(96+wx,wy),(96+hx,hy),.71+.28*up)
    if tug:
        fold.path((73,88),(82,85-7.4*tug,94,y+.6,x,y),(113,y+5),(117,90),
                  (108,94,83,94,73,88),fill='#80384b',outline='#4b202e',width=1.04)
        fold.cloth_line((78,88),(90,91-6*tug,99,y+7,x-1,y+4),color='#a65163',width=1.13)
        fold.cloth_line((84,91),(95,93,102,89,110,85),color='#652b3a',width=.97)
    body=endcaps(a,over(face,arms.sprite(),wash(fold.sprite(),smooth(tug*4)),grip.sprite()),i,116)
    breathe=.8*math.sin(math.tau*i/56)*up
    sprite=pose(body,tilt=4.3*up+1.2*sigh,lift=breathe-2.4*tug-2*sigh,drift=-1.8*up)
    return speak(sprite,"艾伦……",gesture(i,38,49,72,86),.75*sigh)


def calm(a,base,i,think):
    # One open palm rolls up from the outside of the cuff. No extra fingers
    # are added to the closed fist that supports the chin.
    n=84 if think else 48
    start=32 if think else 4
    opening=gesture(i,start,start+14,n-18,n-5)
    intent=gesture(i,4,15,29,44) if think else 0
    blink=gesture(i,24,27,29,33) if think else gesture(i,3,6,7,11)
    face=eyes(base,blink)
    hands=Art()
    arm(hands,-1,reach(REST,SUPPORT,intent,6),size=.71+.26*intent)
    rest=reach(REST,CHIN,intent,5)
    nod=gesture(i,start+10,start+17,n-21,n-10)
    tgt=(26.5,109.8,35.0+1.2*nod,93.1-1.3*nod,0,0)
    ex,ey,wx,wy,hx,hy=reach(rest,tgt,opening,4.3)
    arc=math.sin(math.pi*opening)
    wx+=(4 if intent else 13)*arc
    if intent: wy+=8.2*arc
    sleeve(hands,(114.8,101.7),(96+ex,ey),(96+wx,wy),9.4)
    palm=Image.new("RGBA",CELL)
    if intent and opening<.1:
        mitten(hands,(96+wx,wy),(96+hx,hy),.72+.24*intent,intent)
    else:
        angle=(24*(1-opening) if intent else -163*(1-opening))+4-4*nod
        palm=wave_palm(a.palm,96+wx,wy,angle,.41+.51*opening)
    sprite=endcaps(a,over(face,hands.sprite(),palm),i,n)
    return pose(sprite,tilt=-2.4*intent+1.7*nod,lift=-1.25*nod+.63*math.sin(math.tau*i/(n-1)))


def blink_run(frame,idx,left):
    # One 133 ms blink per six strides. Preserve every pixel below the cheek.
    if not 61<=idx<=65: return frame
    closed=(.28,.83,1,.72,.21)[idx-61]
    k=idx%24
    bob=-3.3*math.sin(math.tau*k/24-math.pi/6)**2*.945
    c=Art()
    y=67.4+bob
    level=y+7.8*closed
    c.path((110.3,y-1.6),(114,y-3,121.2,y-2.7,124.5,y+.5),
           (123.6,y+6),(119,y+13),(114,y+11),(111,y+6),
           fill='#fee7cd',outline=None)
    if closed<.9:
        c.path((111.6,level),(123,level+1.3),(121.2,y+11,115.3,y+14,111.6,level),
               fill='#fffdf9',outline=None)
        c.path((115.1,level+.2),(122,level+1.1),(121.4,y+11.4,115.8,y+13,115.1,level+.2),
               fill='#352c30',outline='#2b2426',width=.72)
    c.path((110.9,level),(114,level+3.2*closed-1.3,120,level+2.9*closed,123.1,level+.9),
           outline='#302527',width=1.65)
    patch=c.sprite()
    return over(frame,patch.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if left else patch)


def failure(frame,i):
    if not 3<=i<=21: return frame
    # The existing shock eyes and sweat drop stay anchored. Add changing
    # cross strokes only across the fringe, stopping short of the pupils.
    ink=Art()
    slope=(-.8,-.51,.18,.74,.33,-.19,-.77,.69)[((i-3)//2)%8]
    for j in range(20):
        x=65+j*3.1
        y=50+.017*(x-95)**2/5+1.3*math.sin(j*3.5+i//2)
        end=62+.02*(x-95)**2/6+.7*math.sin(j)
        ink.cloth_line((x-5*slope,y),(x+4.5*slope,end),
                       color=(19,13,20,232),width=1.03)
        if j%2==0: ink.cloth_line((x+5*slope,y-1),(x-4*slope,end-2),
                                     color=(28,17,29,219),width=.92)
    return over(frame,ink.sprite())


def sequences(animation):
    c=coat(animation)
    return {
        'angry': [clean(dark(animation,i,True)) for i in range(68)],
        'gloom': [clean(dark(animation,i,False)) for i in range(92)],
        'fold': [clean(folded(animation,c,i)) for i in range(100)],
        'sigh': [clean(scarf(animation,c,i)) for i in range(116)],
        'calm': [clean(calm(animation,c,i,False)) for i in range(48)],
        'chin': [clean(calm(animation,c,i,True)) for i in range(84)],
    }

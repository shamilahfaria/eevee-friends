"""Glaceon's ice crystal trick, animated in stages using its existing illustrated rig."""
from pathlib import Path
import math
import plistlib
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFilter,ImageChops
import numpy as np
from family_animate import specs,parts,ref_pose,bpose,register

out=Path('work/specials')
spec=specs['Glaceon']
def smoothstep(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def interpolate(points,t):
    if t<=points[0][0]:return points[0][1]
    for (ta,va),(tb,vb) in zip(points,points[1:]):
        if t<=tb:return va+(vb-va)*smoothstep((t-ta)/(tb-ta))
    return points[-1][1]

@lru_cache(None)
def face(shiny,closed):
    raw=parts('Glaceon',shiny)[0]
    if closed==0:return raw
    im=raw.copy()
    # Both eyes face to the left in the mirrored artwork.
    for poly in [[(115,212),(118,207),(123,207),(125,214),(125,226),(120,225),(116,221)],
                 [(147,228),(152,222),(163,216),(172,214),(173,218),(171,229),(166,235),(156,237),(150,234)]]:
        dark=(42,62,68,255) if not shiny else (44,67,87,255)
        skin=raw.getpixel((138,224))
        d=ImageDraw.Draw(im)
        d.polygon(poly,fill=skin)
        if closed>=.85:
            a,b=(poly[0][0],poly[0][1]),(poly[2][0],poly[2][1])
            if poly[0][0]<120:
                line=[(117,216),(119,218),(122,219)]
            else:
                line=[(149,228),(155,230),(162,230),(169,225)]
            d.line(line,fill=dark,width=2)
        else:
            # Original colored eyes compress onto their natural lid line.
            mask=Image.new('L',raw.size);ImageDraw.Draw(mask).polygon(poly,fill=255)
            e=raw.copy();e.putalpha(ImageChops.multiply(raw.getchannel('A'),mask))
            bounds=mask.getbbox()
            eye=e.crop(bounds)
            h=max(2,round(eye.height*(1-closed)))
            im.alpha_composite(eye.resize((eye.width,h),Image.Resampling.LANCZOS),(bounds[0],bounds[1]+(eye.height-h)//2))
    return im

@lru_cache(None)
def torso(shiny):
    color=parts('Glaceon',shiny)[2]
    dark=(57,106,131) if not shiny else (70,118,150)
    f,poly,neck,_,root,_,_=ref_pose('Stand',0)
    body=bpose(f,poly,color,[(0,116,170,129)],dark)
    # Preserve her shoulder diamonds even where the lower head uncovers her back.
    painter=ImageDraw.Draw(body)
    left,top=neck; right,back=root
    line=[]
    for t in np.linspace(0,1,25):
        line.append((left+(right-left)*t,(1-t)**2*top+2*(1-t)*t*(min(top,back)-5)+t*t*back))
    painter.polygon(line+[(right-1,back+8),(left+4,top+9)],fill=(*color,255))
    painter.line(line,fill=(59,52,56),width=1)
    for t in (.42,.68):
        x=left+(right-left)*t;y=top+(back-top)*t+1
        painter.polygon([(x-4,y-1),(x+1,y-2),(x+6,y+1),(x+2,y+5)],fill=dark)
    return body

def clean(layer):
    a=layer.getchannel('A')
    mask=a.point(lambda p:255 if p>32 else 0)
    ImageDraw.floodfill(mask,(112,117),128)
    core=mask.point(lambda p:255 if p==128 else 0).filter(ImageFilter.MaxFilter(5))
    layer.putalpha(ImageChops.multiply(a,core))
    return layer

def pose(shiny,t):
    # At first she dips to taste the air, then lifts her chin and extends her
    # neck on the exhale. A slow upward gaze follows the arc of the crystal.
    tilt=interpolate([(0,0),(.12,12),(.19,8),(.25,-9),(.40,-18),(.54,-24),(.64,-22),(.76,-12),(.84,-7),(.88,0),(.91,2),(1,0)],t)
    lean=interpolate([(0,0),(.12,-1),(.19,1),(.25,-3),(.45,-4),(.63,-3),(.84,-2),(.88,1),(1,0)],t)
    rise=interpolate([(0,0),(.12,2),(.19,-1),(.25,-3),(.48,-5),(.64,-5),(.84,-1),(.88,1),(1,0)],t)
    wag=interpolate([(0,-7),(.15,3),(.24,18),(.4,4),(.61,-14),(.81,-7),(.89,10),(1,-7)],t)
    close=0
    for lo,hi,v in [(.127,.15,.58),(.15,.18,1),(.18,.194,.58),(.197,.246,1),(.246,.258,.58),(.861,.881,.58),(.881,.914,1),(.914,.932,.58)]:
        if lo<=t<hi:close=v;break
    body=torso(shiny)
    # Stretch the shoulders just above the ankles during the breath. Everything
    # below the ankle line is sampled from its original pixel coordinates.
    x0,y0=18,22
    def source(x,y):
        w=np.clip((116-y)/37,0,1)*np.clip((119-x)/39,0,1)
        return float(x-w*lean*.55),float(y-w*rise*.55)
    mesh=[]
    for y in range(0,body.height,8):
        for x in range(0,body.width,8):
            b=min(body.height,y+8);r=min(body.width,x+8)
            mesh.append(((x,y,r,b),sum((source(u,v) for u,v in [(x,y),(x,b),(r,b),(r,y)]),())))
    body=body.transform(body.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
    canvas=Image.new('RGBA',(226,160))
    hd=face(shiny,close);tail=parts('Glaceon',shiny)[1]
    register(canvas,tail,(132,106),spec['root'],spec['tw'],wag)
    canvas.alpha_composite(body,(x0,y0))
    neck=(91+lean,102+rise)
    register(canvas,hd,neck,spec['neck'],spec['w'],tilt)
    # The dark nostril on the portrait, mapped by the same crop/rotation as
    # the head. This is also the landing point of the crystal.
    scale=spec['w']/(hd.getbbox()[2]-hd.getbbox()[0])
    delta=np.array([127-spec['neck'][0],234-spec['neck'][1]])*scale
    a=math.radians(tilt);rot=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
    nose=np.array(neck)+rot@delta
    return clean(canvas),nose

def crystal_layer(p,size,angle,opacity,breath,t):
    k=4
    fx=Image.new('RGBA',(226*k,160*k));d=ImageDraw.Draw(fx)
    def at(x,y):return (round(x*k),round(y*k))
    def stroke(points,c,w):
        d.line([at(*pt) for pt in points],fill=c,width=max(1,round(k*w)))
    # Two fine icy curls briefly bridge the breath and the initial nucleation.
    if breath is not None:
        x,y=breath
        puff=math.sin(math.pi*(t-.19)/.13)
        for j in range(2):
            pts=[]
            for u in np.linspace(0,1,29):
                pts.append((x-3-20*u*puff,y-2-j*2-3*u-3*puff*math.sin(u*math.pi*(1.1+.1*j))))
            stroke(pts,(124,202,219,round(120*puff)),1.6)
            stroke(pts,(237,255,255,round(215*puff)),.65)
    if size>0:
        cx,cy=p
        ca=math.radians(angle)
        strokes=[]
        for branch in range(6):
            a=ca+branch*math.pi/3
            v=np.array([math.cos(a),math.sin(a)])
            center=np.array([cx,cy])
            strokes.append((center,center+v*size))
            for side in [-1,1]:
                aa=a+side*math.pi/3
                v2=np.array([math.cos(aa),math.sin(aa)])
                st=center+v*size*.54
                strokes.append((st,st+v2*size*.36))
        for col,width in [((47,111,148,opacity),1.85),((200,251,255,opacity),.90)]:
            for line in strokes:stroke(line,col,width)
        r=size*.18
        d.ellipse([at(cx-r,cy-r),at(cx+r,cy+r)],fill=(255,255,255,opacity))
    return fx.resize((226,160),Image.Resampling.LANCZOS)

def sample(i,n):
    return i/(n-1)
def build(shiny):
    name='Glaceon'+('_Shiny' if shiny else '')
    pet=out/name
    frames=[]
    count=37
    board=Image.new('RGB',(226*4,160*3),'#ebe9e4')
    shown=[0,4,7,9,11,13,17,21,25,29,32,36]
    for i in range(count):
        t=sample(i,count)
        canvas,nose=pose(shiny,t)
        def axis(axis):
            # Follows a cold puff out and up, wafts back across the brow and
            # settles on the near edge of the nose before melting.
            return interpolate([(.19,nose[axis]-[1,2][axis]),(.30,[53,81][axis]),(.43,[47,55][axis]),(.55,[60,45][axis]),(.64,[78,51][axis]),(.71,[69,65][axis]),(.78,[66,75][axis]),(.852,nose[axis]-[1.8,3.2][axis])],t)
        pos=np.array([axis(0),axis(1)])
        r=interpolate([(.19,0),(.24,2.4),(.36,6.6),(.50,7),(.74,5.5),(.85,4.4),(.93,3.9),(.98,0)],t)
        angle=interpolate([(.19,-25),(.42,32),(.59,92),(.72,153),(.85,187),(.99,187)],t)
        opacity=round(interpolate([(.19,0),(.23,255),(.94,255),(.98,0)],t))
        if .19<t<.98:
            canvas.alpha_composite(crystal_layer(pos,r,angle,opacity,nose if t<.32 else None,t))
        file=f'Special/Crystal{i:02d}.png'
        canvas.save(pet/file)
        ticks=2 if 0<i<count-1 else (8 if i==0 else 12)
        if i in [6,19,31,32]:ticks+=3
        frames.append(dict(file=file,x=102,y=150,ticks=ticks,speed=0))
        if i in shown:
            k=shown.index(i)
            board.paste(canvas,(226*(k%4),160*(k//4)),canvas)
    (pet/'actions.plist').write_bytes(plistlib.dumps({'Play':frames},fmt=plistlib.FMT_BINARY))
    board.save(out/(name+'-check.png'))
if __name__=='__main__':
    for shiny in [False,True]:build(shiny)

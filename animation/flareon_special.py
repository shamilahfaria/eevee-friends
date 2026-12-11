"""Flareon takes a breath, blows a curling flame, and watches an ember drift."""
from pathlib import Path
from functools import lru_cache
import math
import plistlib
import numpy as np
from PIL import Image, ImageDraw
from family_animate import parts,specs,bpose,register,ref_pose

ROOT=Path('work/specials')
SIZE=(226,160)
# Duration in desktop animation ticks. After the slow anticipation, the puff
# gets new drawings every 80 ms and then hangs briefly as Flareon watches.
# Each entry gives ticks, throat-x offset, throat-y offset, pitch, tail and stage.
POSES=[
    (12,0,0,0,-5,'ready'),
    (4,1,-1,-4,0,'inhale'),
    (5,2,-2,-8,7,'inhale'),
    (4,3,-3,-11,13,'inhale'),
    (3,-1,-1,6,17,'glow'),
    (2,-3,0,10,19,'jet1'),
    (2,-4,1,11,15,'jet2'),
    (2,-4,1,10,11,'curl1'),
    (2,-3,0,7,7,'curl2'),
    (2,-2,0,5,3,'cut'),
    (3,-1,-1,0,-3,'float1'),
    (3,0,-1,-5,-9,'float2'),
    (3,0,-2,-11,-12,'float3'),
    (4,1,-2,-16,-10,'spark1'),
    (5,1,-3,-19,-5,'spark2'),
    (6,1,-2,-15,2,'gone'),
    (4,0,-1,-8,8,'blink'),
    (5,0,0,-3,2,'settle'),
    (10,0,0,0,-5,'ready'),
]

def transformed(point,neck,attachment,scale,angle):
    theta=math.radians(angle)
    x,y=(np.array(point)-np.array(attachment))*scale
    return (neck[0]+math.cos(theta)*x+math.sin(theta)*y,
            neck[1]-math.sin(theta)*x+math.cos(theta)*y)

@lru_cache(None)
def torso(shiny):
    _,_,fur=parts('Flareon',shiny)
    file,poly,neck,_,root,_,_=ref_pose('Stand',0)
    trunk=bpose(file,poly,fur,None,None)
    cover=ImageDraw.Draw(trunk)
    dorsal=[(73,80),(82,77),(95,78),(108,82),(114,84)]
    cover.polygon([*dorsal,(113,91),(78,89)],fill=(*fur,255))
    cover.line(dorsal,fill=(59,52,56),width=1)
    return trunk

def arc(points):
    """Sample a chain of cubic curves for the edge of a hand-drawn flame."""
    pts=[points[0]]
    for j in range(1,len(points),3):
        a,b,c,d=np.array([pts[-1],*points[j:j+3]],float)
        for t in np.linspace(0,1,10)[1:]:
            pts.append(tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d))
    return pts

def effects(stage,mouth):
    """Draw in desk-point coordinates, supersampled to keep the flame outline soft."""
    k=4; buf=Image.new('RGBA',(SIZE[0]*k,SIZE[1]*k));d=ImageDraw.Draw(buf)
    def path(shape,fill):d.polygon([(round(x*k),round(y*k)) for x,y in shape],fill=fill)
    def dot(x,y,r,fill):
        d.ellipse(tuple(k*v for v in (x-r,y-r,x+r,y+r)),fill=fill)
    def bean(x,y,s,rot):
        # Asymmetric, tapered outer contour with one curved, forked tongue.
        outer=[(0,0),(-4,-1),(-7,-4),(-5,-8),(-5,-6),(-4,-5),(-3,-5),
               (-4,-9),(-1,-11),(1,-14),(1,-9),(6,-8),(5,-4),
               (8,-5),(8,-7),(8,-8),(10,-3),(6,0),(0,0)]
        inner=[(1,-1),(-3,-2),(-4,-5),(-1,-7),(-1,-5),(1,-4),(2,-4),
               (1,-6),(3,-7),(4,-9),(5,-6),(6,-2),(1,-1)]
        cs,sn=math.cos(rot),math.sin(rot)
        def apply(cont):
            return [(x+s*(cs*u-sn*v),y+s*(sn*u+cs*v)) for u,v in arc(cont)]
        path(apply(outer),'#e05b36');path(apply(inner),'#ffbf4f')
        dot(x+s*1.7,y-s*2.3,max(.55,s*.85),'#fff3ae')
    mx,my=mouth
    # The exhale follows this continuous path; its first sample sits on the lip.
    # After release, subsequent keyframes use world positions for the floating flame.
    jet={'jet1':(8,1.3,1),'jet2':(15,2,1),'curl1':(23,3,3),'curl2':(30,3,6)}
    if stage=='glow':
        dot(mx-.7,my+.2,1.45,'#ffa54d');dot(mx-1.2,my+.2,.65,'#ffe49a')
    if stage in jet:
        length,thick,lift=jet[stage]
        endx=mx-length; endy=my-lift
        outside=arc([(mx,my-.85),(mx-length*.25,my+1),(mx-length*.52,my+1.8),(endx+3,endy-1),
                     (endx+1.3,endy-1.3),(endx-1,endy-2.5),(endx-1.8,endy-4),
                     (endx-4,endy+.4),(endx,endy+thick+1),(endx+4,endy+thick),
                     (mx-length*.5,my+thick+1),(mx-length*.24,my+2.8),(mx,my+.75)])
        path(outside,'#d96536')
        path(arc([(mx-.8,my),(mx-length*.28,my+1.8),(mx-length*.56,my+1.7),(endx+1,endy+.3),
                  (endx+5,endy+thick+1),(mx-length*.34,my+3.3),(mx-.8,my+.7)]),'#ffd261')
        if stage in ('curl1','curl2'):
            bean(endx-1,endy+1,.58 if stage=='curl1' else .83,-.6)
    detached={
        'cut':(33,98,.91,-.42),'float1':(28,92,.89,-.15),
        'float2':(26,86,.76,.20),'float3':(28,78,.57,.39),
        'spark1':(33,69,.32,.5),'spark2':(36,62,.19,.28)}
    if stage in detached:
        x,y,s,r=detached[stage]
        bean(x,y,s,r)
        if stage in ('cut','float1','float2'):
            dot(x+7,y+3,1.1,'#ef9443');dot(x+11,y+4,.6,'#ffc364')
        if stage in ('float3','spark1'):
            dot(x-3,y+5,.8,'#ef9443')
    return buf.resize(SIZE,Image.Resampling.LANCZOS)

def paint(shiny,frame):
    ticks,dx,dy,angle,tail_angle,stage=POSES[frame]
    hd,tail,fur=parts('Flareon',shiny,stage=='blink')
    spec=specs['Flareon']
    neck=(91+dx,102+dy)
    seat=Image.new('RGBA',SIZE)
    register(seat,tail,(132,106),spec['root'],spec['tw'],tail_angle)
    seat.alpha_composite(torso(shiny),(18,22))
    width=spec['w']+(2 if stage=='inhale' and dx>=2 else 0)
    register(seat,hd,neck,spec['neck'],width,angle)
    scale=width/(hd.getbbox()[2]-hd.getbbox()[0])
    # The pink lower lip on the approved portrait lies at (78,294).
    mouth=transformed((76,294),neck,spec['neck'],scale,angle)
    seat.alpha_composite(effects(stage,mouth))
    return seat

if __name__=='__main__':
    sheet=Image.new('RGB',(5*SIZE[0],4*SIZE[1]),'#f1ece2')
    for shiny in [False,True]:
        dest=ROOT/('Flareon_Shiny' if shiny else 'Flareon')
        (dest/'Special').mkdir(parents=True,exist_ok=True)
        records=[]
        for i,(ticks,*_) in enumerate(POSES):
            im=paint(shiny,i);name=f'Special/Play{i:02}.png';im.save(dest/name)
            records.append(dict(file=name,ticks=ticks,speed=0,x=102,y=150))
            if not shiny:sheet.paste(im,((i%5)*SIZE[0],(i//5)*SIZE[1]),im)
        (dest/'actions.plist').write_bytes(plistlib.dumps(dict(Play=records)))
    sheet.save('work/flareon-fire-check.png')

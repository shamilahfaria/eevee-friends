from pathlib import Path
import math
from PIL import Image,ImageDraw
from functools import lru_cache
import numpy as np
out=Path('work/es-actions')
def bez(points,t):
    a,b,c,d=map(np.array,points)
    return a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
@lru_cache(None)
def autumn_leaf(width,ang,flip):
    # A curled, loose golden leaf. Paint the vein on both faces.
    unit=Image.new('RGBA',(80,56))
    draw=ImageDraw.Draw(unit)
    top=[bez([(9,41),(10,18),(46,7),(70,9)],t) for t in np.linspace(0,1,25)]
    bottom=[bez([(70,9),(59,36),(34,48),(9,41)],t) for t in np.linspace(0,1,25)]
    draw.polygon([tuple(x) for x in top+bottom],fill=('#d99c43' if flip else '#e6b250'))
    draw.line([tuple(x) for x in top+bottom],fill='#715639',width=4)
    draw.line([(2,48),(12,41),(33,32),(52,20),(65,12)],fill='#795738',width=4)
    draw.line([(31,33),(32,24)],fill='#b68036',width=3)
    return unit.resize((width,10),Image.Resampling.LANCZOS).rotate(ang,Image.Resampling.BICUBIC,expand=True)
def play(nose):
    rest=np.array([max(28,nose[0]-14),146])
    # The crouch brings the muzzle to the grounded leaf. On the exhale the leaf
    # rises abruptly and then flutters in a slower, shallower spiral.
    p1=np.array([max(13,rest[0]-27),rest[1]-62])
    peak=np.array([rest[0]+5,rest[1]-82])
    points=[(0,rest),(0.29,p1),(0.48,peak),(0.67,rest+[-11,-57]),(0.80,rest+[3,-36]),(0.91,rest+[-9,-15]),(1,rest)]
    from bisect import bisect_right
    times=[x[0] for x in points]
    def position(t):
        j=max(0,min(len(points)-2,bisect_right(times,t)-1))
        a,b=points[j][1],points[j+1][1]
        before=points[max(0,j-1)][1]; after=points[min(len(points)-1,j+2)][1]
        return bez([a,a+(b-before)/6,b-(after-a)/6,b],(t-times[j])/(times[j+1]-times[j]))
    # Set up, lower, hold an inhale, then rise and track the departing leaf.
    seq=[(0,12),(1,5),(2,4),(3,4),(4,3),(5,5)]
    poses=[(body,rest,14,0,False,duration) for body,duration in seq]
    for j in range(25):
        t=j/24
        body=5 if j<=1 else 4 if j<4 else 3 if j<7 else 2 if j<10 else 0 if j<18 else 2 if j<21 else 1 if j<23 else 0
        turn=math.sin(2.5*math.pi*t)
        w=round(5+9*abs(math.cos(math.pi*2.5*t))) if j not in (0,24) else 14
        poses.append((body,position(t),w,round(135*turn),math.cos(t*math.pi*3)<0,2))
    poses.append((0,rest,14,0,False,9))
    ticks=[]
    for i,(body,pt,w,angle,flip,duration) in enumerate(poses):
        part='Track' if i>=len(seq) else 'Stretch'
        im=Image.open(out/f'{part}{body}.png').convert('RGBA')
        leaf=autumn_leaf(w,angle,flip)
        im.alpha_composite(leaf,(round(pt[0]-leaf.width/2),round(pt[1]-leaf.height/2)))
        im.save(out/f'Play{i}.png')
        ticks.append(duration)
    return ticks

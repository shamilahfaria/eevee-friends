from pathlib import Path
import math,plistlib
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from functools import lru_cache
from family_animate import paint
# Forepaws brace and the head recoils as the charge leaves the ruff.
# tick, drawing, head tilt, tail tilt, blink.
keys=[(0,0,0,0,0),(8,0,-8,2,0),(14,1,-13,6,0),(20,2,-5,13,0),(26,3,3,20,0),
      (32,3,6,24,1),(37,2,-7,17,0),(39,1,-22,-6,0),(45,1,-19,-9,0),
      (50,1,-15,-4,0),(56,0,-13,7,0),(65,0,-9,3,0),(73,0,-5,0,1),(76,0,-3,0,0),(82,0,0,0,0)]
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def arc(points,t):
    # Reveal a single branching stroke progressively.
    if t<=0:return []
    u=min(1,t)*(len(points)-1);n=int(u)
    if n==len(points)-1:return points
    a,b=points[n:n+2]
    return points[:n+1]+[(a[0]+(b[0]-a[0])*(u-n),a[1]+(b[1]-a[1])*(u-n))]
def effects(t):
    k=4; size=(226*k,160*k)
    art=Image.new('RGBA',size)
    def line(points,color,width):
        if len(points)>1: ImageDraw.Draw(art).line([(round(x*k),round(y*k)) for x,y in points],fill=color,width=round(width*k),joint='curve')
    cloud=Image.new('RGBA',(160,100));d=ImageDraw.Draw(cloud)
    # One outlined cloud silhouette with a cool underside and a warm reflected rim.
    for fill,delta in [('#60566b',0),('#bcb4c5',5)]:
        for a,b,c,e in [(9,44,65,81),(32,18,94,78),(69,27,123,77),(98,43,143,79)]:
            d.ellipse((a+delta,b+delta,c-delta,e-delta),fill=fill)
        d.rounded_rectangle((24+delta,50+delta,129-delta,83-delta),radius=13,fill=fill)
    d.arc((34,24,90,72),191,269,fill='#e7e2eb',width=4)
    opacity=smooth((t-5)/15)*(1-smooth((t-58)/15))
    if opacity:
        grow=.56+.44*smooth((t-6)/16)
        c=cloud.resize((round(36*k*grow),round(23*k*grow)),Image.Resampling.LANCZOS)
        c.putalpha(c.getchannel('A').point(lambda x:round(x*opacity)))
        cx=32+4*math.sin(t*.055);cy=48-4*math.sin(t*.064)
        art.alpha_composite(c,(round(cx*k-c.width/2),round(cy*k-c.height/2)))
    def spark(x,y,r,opacity):
        a=round(255*opacity)
        line([(x-r,y),(x,y-.8),(x,y-r),(x+.7,y),(x+r,y),(x,y+.6),(x,y+r)],(219,154,40,a),1)
    if 20<=t<39:
        for i,(x,y) in enumerate([(69,101),(110,95),(80,110)]):
            v=max(0,math.sin((t-20)*.20-i*.7))
            if v:spark(x,y,2.7*v,v)
    if 37<=t<=51:
        fade=1-smooth((t-45)/7)
        main=[(72,96),(58,81),(63,80),(47,64),(52,65),(35,52)]
        branches=[[(59,82),(47,78),(50,75),(40,70)],[(47,64),(43,59),(47,58),(44,54)]]
        segments=[arc(main,(t-36)/4)]+[arc(b,(t-39)/4) for b in branches]
        for pts in segments:
            line(pts,(183,117,26,round(230*fade)),3.1)
            line(pts,(255,218,73,round(255*fade)),2.1)
            line(pts,(255,251,201,round(255*fade)),.85)
    if 44<=t<65:
        u=(t-44)/21
        for angle in (-2.4,-1.1,.25,2.6):
            spark(34+math.cos(angle)*(8+u*12),48+math.sin(angle)*(7+u*9)+4*u,2.3*(1-u),1-u)
    return art.resize((226,160),Image.Resampling.LANCZOS)
def build(shiny):
    name='Jolteon'+('_Shiny' if shiny else '')
    root=Path('work/specials')/name
    (root/'Special').mkdir(parents=True,exist_ok=True)
    poses=[]
    for t in sorted(set(range(0,84,2))|{37,39,45,51}):
        a=next((i for i in range(len(keys)-1) if keys[i][0]<=t<keys[i+1][0]),len(keys)-1)
        t0,pose,tilt,tail,blink=keys[a]
        t1,_,h2,tail2,_=keys[min(a+1,len(keys)-1)]
        q=smooth((t-t0)/max(1,t1-t0))
        im=paint('Jolteon',shiny,'Play',pose,tilt+(h2-tilt)*q,tail+(tail2-tail)*q,blink)
        im.alpha_composite(effects(t))
        file=f'Special/Thunder{t}.png'; im.save(root/file)
        if poses:poses[-1]['ticks']=t-last
        poses.append(dict(file=file,ticks=8,x=102,y=150,speed=0));last=t
    (root/'actions.plist').write_bytes(plistlib.dumps({'Play':poses},fmt=plistlib.FMT_BINARY))
if __name__=='__main__':
    build(False);build(True)

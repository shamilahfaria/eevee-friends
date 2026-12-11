"""Render the original-series profile against the family poses and animate bubble play."""
from pathlib import Path
from functools import lru_cache
import math, plistlib
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops
import family_animate as rig
root=Path('work/specials')
frame_dir=Path('work/family-src')
original_parts=rig.parts
orig_pose=rig.ref_pose
spec=rig.specs['Vaporeon']
spec['neck']=(101,107)
spec['w']=70
@lru_cache(None)
def profile(shiny,closed=False):
    im=Image.open(frame_dir/'vap-OS_anime_2.png').convert('RGBA')
    im=rig.layer(im,[(53,0),(157,0),(154,90),(131,96),(124,104),(119,108),(113,115),(99,114),(89,118),(80,115),(74,112),(72,103),(68,102),(66,100),(64,90),(62,81)])
    px=np.asarray(im).copy();r,g,b=np.moveaxis(px[:,:,:3].astype(float),2,0)
    cyan=(b>r+24)&(g>r+10)&(b>45)
    dark=cyan&(r<55)
    if shiny:
        px[:,:,0]=np.where(cyan,np.clip(.77*b+.24*r,0,255),r)
        px[:,:,1]=np.where(cyan,np.clip(.50*g+.28*r,0,255),g)
        px[:,:,2]=np.where(cyan,np.clip(.86*b+.11*r,0,255),b)
    if closed:
        # Paint local cheek color inside the eyelid patch, then lower the lid.
        pts=[(71,77),(76,70),(86,67),(90,69),(89,75),(85,82),(77,85),(70,84)]
        mask=Image.new('L',im.size); ImageDraw.Draw(mask).polygon(pts,fill=255)
        coat=px[85,88,:3].copy()
        px[np.asarray(mask)>0,:3]=coat
    im=Image.fromarray(px)
    if closed:ImageDraw.Draw(im).line([(72,80),(77,81),(82,80),(87,75)],fill=(43,44,53),width=2)
    return im
def new_parts(name,shiny,blink=False):
    h,t,c=original_parts(name,shiny,False)
    return profile(shiny,blink),t,c
rig.parts=new_parts
def Vaporeon(shiny,action,i):
    return rig.paint('Vaporeon',shiny,action,i)
def register_point(img,at,root,width,ang,point):
    scale=width/(img.getbbox()[2]-img.getbbox()[0]); x=(point[0]-root[0])*scale;y=(point[1]-root[1])*scale
    theta=math.radians(ang)
    return (at[0]+x*math.cos(theta)+y*math.sin(theta),at[1]-x*math.sin(theta)+y*math.cos(theta))
def bubble(pic,x,y,r,squash=1,burst=0):
    canvas=Image.new('RGBA',(pic.width*4,pic.height*4)); d=ImageDraw.Draw(canvas)
    x*=4;y*=4;r*=4
    if burst:
        for j in range(6):
            t=j*math.pi/3+.34
            dist=r*(1.1+.65*burst)
            ax=x+dist*math.cos(t);ay=y+dist*math.sin(t)
            d.line((ax,ay,ax+(6-4*burst)*math.cos(t),ay+(6-4*burst)*math.sin(t)),fill=(112,202,223,round(220*(1-burst*.6))),width=4)
    else:
        box=(x-r*squash,y-r/squash,x+r*squash,y+r/squash)
        d.ellipse(box,fill=(112,211,238,39),outline=(66,150,184,222),width=4)
        if r>12:
            d.arc(box,201,284,fill=(139,237,249,250),width=5)
            d.arc(box,8,92,fill=(187,147,215,235),width=4)
            d.arc(box,95,137,fill=(145,219,221,230),width=4)
            sx=x-r*.32;sy=y-r*.43
            d.ellipse((sx-r*.19,sy-r*.09,sx+r*.19,sy+r*.09),fill=(252,255,255,246))
            d.ellipse((x+r*.42,y+r*.35,x+r*.52,y+r*.45),fill=(235,251,255,230))
    pic.alpha_composite(canvas.resize(pic.size,Image.Resampling.LANCZOS))
# Neck position, head rotation relative to the upper body, tail stroke, bubble travel.
stages=[
 ( 0, 0,  0,0,0,0,0,12), ( 2, 3,  7,1,0,0,0,4), ( 4, 3,  9,1,3,0,0,3),
 ( 3, 3,  8,2,5,0,0,3), ( 1, 1,  3,2,8,0,0,3), ( 0, 0, -2,3,9,3,-1,3),
 (-2,-1, -7,3,9,9,-3,3), (-3,-1,-12,2,9,15,-6,3), (-3,-2,-17,2,9,18,-11,3),
 (-2,-3,-23,1,9,18,-18,4), (-5,-4,-26,1,9,17,-24,6),
 (-8,-4,-25,0,9,13,-26,3), (-8,-4,-24,0,8,14,-29,3),
 (-7,-3,-19,1,7,17,-31,3), (-4,-1,-10,2,0,0,0,5), ( 0, 0,0,0,0,0,0,13)]
def play(shiny):
    sequence=[]
    f,poly,neck,default_angle,base,tail_angle,_=orig_pose('Sit',0)
    for i,(shift,dy,angle,ti,r,drift,up,duration) in enumerate(stages):
        def shifted(action,idx):
            pose=orig_pose(action,idx)
            if action!='Sit':return pose
            return (pose[0],pose[1],(neck[0]+shift,neck[1]+dy),angle,pose[4],[-10,0,7,-3][ti],pose[6])
        rig.ref_pose=shifted
        scene=Vaporeon(shiny,'Sit',0)
        hd=profile(shiny)
        n=register_point(hd,(neck[0]+27+shift,neck[1]+22+dy),spec['neck'],spec['w'],angle,(70,83))
        if r:
            # Pin to the nose while it grows, then let it drift free of the muzzle.
            bx=n[0]-r-drift
            by=n[1]+up
            bubble(scene,bx,by,r,.95 if i==10 else 1, .3 if i==12 else .8 if i==13 else 0)
        sequence.append((scene,duration))
    rig.ref_pose=orig_pose
    return sequence
def main():
    ref=plistlib.loads(Path('work/family-output/Family.plist').read_bytes());board=Image.new('RGB',(6*226,4*160),'#f2efe8')
    for shiny in [False,True]:
        pet='Vaporeon'+('_Shiny' if shiny else '')
        folder=root/pet/'Profile';folder.mkdir(parents=True,exist_ok=True)
        acts={}
        for old,new in [('Walk','Walk'),('Run','Run'),('Stand','Stand'),('Sit','Sit'),('Play','Stretch')]:
            seq=[(Vaporeon(shiny,old,i),p['ticks']) for i,p in enumerate(ref[pet][old])]
            acts[new]=[]
            for i,(im,ticks) in enumerate(seq):
                file=f'{new}{i}.png';im.save(folder/file)
                acts[new].append(dict(file='Profile/'+file,ticks=ticks,x=102,y=150,speed=ref[pet][old][i]['speed']))
        acts['Play']=[]
        for i,(im,t) in enumerate(play(shiny)):
            file=f'Play{i}.png';im.save(folder/file);acts['Play'].append(dict(file='Profile/'+file,ticks=t,x=102,y=150,speed=0))
        for j,(ac,ids) in enumerate([('Run',range(6)),('Play',[0,3,6,10,12,15])]):
            for i,key in enumerate(ids):
                im=Image.open(folder/f'{ac}{key}.png'); board.paste(im,(i*226,(j+int(shiny)*2)*160),im)
        (root/pet/'actions.plist').write_bytes(plistlib.dumps(acts,fmt=plistlib.FMT_BINARY))
    board.save('work/family-bubble-proof.png')
if __name__=='__main__':main()

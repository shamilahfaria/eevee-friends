"""Seated official-art Leafeon. Local image layers share the walk's 475 px scale."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import gait_v2 as rig
import gait_tail
from gait_legs import NEAR_HIND, FAR
from functools import lru_cache

FLOOR = 452
CANVAS_Y = 38
# A quiet breath, eyelids down, brief closure, then open. 25 ticks/second.
TICKS = (26, 27, 24, 3, 4, 3, 17)

def cubic(points,t):
    return ((1-t)**3*points[0]+3*(1-t)**2*t*points[1]+3*(1-t)*t*t*points[2]+t**3*points[3])


@lru_cache(None)
def eye_patch(factor):
    """Paint fur behind the eyelids then replace each iris at its closing height."""
    body = gait_tail.body
    if factor>=1:return body.copy()
    params=[
        ([(95,214),(100,211),(106,214),(113,225),(117,237),(115,246),(101,243),(96,235),(93,224)],
         [(96,226),(100,226),(108,236),(114,236)],.69),
        ([(145,246),(146,233),(150,219),(157,211),(166,210),(176,211),(182,216),(181,229),(176,237),(168,245),(154,248)],
         [(148,237),(157,234),(169,233),(179,224)],.05)]
    base=np.array(body)
    for points,curve,slope in params:
        m=rig.mask(points,0)
        box=m.getbbox()
        x0,y0,x1,y1=box
        box=(x0-3,y0-3,x1+3,y1+3)
        m=np.asarray(m.crop(box))>0
        tile=base[box[1]:box[3],box[0]:box[2]].copy()
        colors=tile[:,:,:3].astype(float)
        # Smooth interpolation of actual surrounding fur through the eye region.
        colors[m]=np.median(colors[~m],axis=0)
        for _ in range(220):
            avg=sum(np.roll(colors,shift,axis=axis) for axis in [0,1] for shift in [-1,1])*.25
            colors[m]=avg[m]
        tile[:,:,:3]=np.round(colors)
        patch=Image.fromarray(tile)
        if factor>.1:
            pix=np.asarray(body.crop(box)).copy()
            pix[:,:,3]=np.asarray(Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.GaussianBlur(.45)))
            iris=Image.fromarray(pix)
            # Close vertically onto an inclined axis so the far eye foreshortens.
            cx=(x1-x0)/2+3; cy=(y1-y0)*.61+3
            k=1/factor
            matrix=(1,0,0,slope*(1-k),k,(1-k)*(cy-slope*cx))
            patch.alpha_composite(iris.transform(patch.size,Image.Transform.AFFINE,matrix,Image.Resampling.BICUBIC))
        else:
            pts=np.array(curve,dtype=float)-[box[0],box[1]]
            # Draw the eyelid in a four-times supersampled local patch.
            k=4;high=Image.new('RGBA',(patch.width*k,patch.height*k))
            draw=ImageDraw.Draw(high)
            stroke=[tuple(cubic(pts,t)*k) for t in np.linspace(0,1,28)]
            draw.line(stroke,fill=(64,47,38,255),width=12)
            patch.alpha_composite(high.resize(patch.size,Image.Resampling.LANCZOS))
        base[box[1]:box[3],box[0]:box[2]]=np.asarray(patch)
    return Image.fromarray(base)


def smooth(x):
    x=min(1,max(0,x)); return x*x*(3-2*x)


def sit_shift(x,y,breath):
    # The pelvis settles behind the upright shoulders. Weight transfer
    # fades above the neck, to keep the silhouette and facial proportions.
    w=smooth((x-166)/146)*smooth((y-214)/50)
    return -17*w, 17+64*w+breath*(1-w)


def sit_body(blink,breath):
    source=eye_patch(blink)
    @lru_cache(None)
    def dest(x,y):
        u,v=x,y
        for _ in range(5):
            dx,dy=sit_shift(u,v,breath)
            u=x-dx
            low,high=y-86,y-10
            for _ in range(12):
                mid=(low+high)/2
                if mid+sit_shift(u,mid,breath)[1]<y: low=mid
                else: high=mid
            v=(low+high)/2
        return u,v
    return rig.warp(source,lambda x,y:dest(x,y)[0],lambda x,y:dest(x,y)[1])


def limb_pose(im,source_rows,dy,dx):
    rows=np.arange(476)
    dest_y=np.array(source_rows)+dy
    src_y=np.interp(rows,dest_y,source_rows)
    src_y[rows<dest_y[0]]=rows[rows<dest_y[0]]-dy[0]
    src_y[rows>dest_y[-1]]=rows[rows>dest_y[-1]]-dy[-1]
    shift=np.interp(src_y,source_rows,dx)
    return rig.warp(im,lambda x,y:x-shift[y],lambda x,y:src_y[y])


def contour(start, segments):
    pts=[start]
    for a,b,c in segments:
        controls=np.array([pts[-1],a,b,c])
        pts.extend([tuple(cubic(controls,t)) for t in np.linspace(0,1,26)[1:]])
    return pts

@lru_cache(None)
def folded_hind():
    # The original standing paw rotates forward under the belly. Its toes
    # and outlines stay at full thickness through the pose change.
    toes=rig.layer([(306,396),(318,392),(337,390),(338,405),(328,430),
                    (320,439),(299,443),(293,438),(293,424),(300,413)])
    toes=toes.rotate(-53,Image.Resampling.BICUBIC,center=(309,437))
    toes=rig.moved(toes,-48,8)
    # A seated haunch exposes fur previously hidden by the standing pose.
    # Paint that small connecting surface with the thigh's actual sampled tones.
    profile=contour((268,352),[
        ((286,350),(296,360),(304,374)),
        ((319,387),(330,402),(330,418)),
        ((330,431),(323,439),(313,441)),
        ((301,443),(287,442),(277,439)),
        ((271,431),(259,431),(254,427)),
        ((243,422),(237,413),(237,403)),
        ((238,398),(243,395),(247,392)),
        ((252,380),(257,360),(268,352))])
    def area(points):
        aa=3;m=Image.new('L',(475*aa,475*aa))
        ImageDraw.Draw(m).polygon([(x*aa,y*aa) for x,y in points],fill=255)
        return m.resize((475,475),Image.Resampling.LANCZOS)
    rgb=np.asarray(rig.src)
    light=rgb[319,287,:3].astype(float)
    deep=rgb[354,329,:3].astype(float)
    f=np.clip((rig.Y-417+(rig.X-275)*.18)/23,0,1)[:,:,None]
    pixels=np.uint8(np.clip((1-f)*light+f*deep,0,255))
    haunch=Image.fromarray(pixels).convert('RGBA');haunch.putalpha(area(profile))
    # A few visible crease lines; the upper left joins the underlying fur.
    ink=Image.new('RGBA',(1425,1425))
    d=ImageDraw.Draw(ink)
    for pts in [profile[9:140],profile[143:190]]:
        d.line([(3*x,3*y) for x,y in pts],fill=(61,48,39,245),width=5)
    haunch.alpha_composite(ink.resize(haunch.size,Image.Resampling.LANCZOS))
    im=Image.new('RGBA',rig.src.size)
    im.alpha_composite(toes)
    im.alpha_composite(haunch)
    return im

def render(i):
    breath=(0,-1.8,0,.65,.9,.7,0)[i]
    blink=(1,1,1,.48,0,.55,1)[i]
    # Tilt the author's actual tail about its root as the haunch lowers.
    tail=gait_tail.tail.rotate(-10-breath*.25,Image.Resampling.BICUBIC,center=(307,277))
    tail=rig.moved(tail,-16,80)
    fore=limb_pose(rig.fore,[318,349,382,417,452],
                   np.array([17+breath,14,9,5,0]),[1,4,6,8,10])
    farfore=limb_pose(FAR,[329,344,361,391,419],
                      np.array([19+breath,20,21,24,27]),[-74,-82,-92,-92,-91])
    # The upward-facing stifle stays near the body while the hock folds back
    # and the paw comes forward, tucking beneath its haunch.
    hind=folded_hind()
    farhind=rig.moved(hind,-14,-5)
    pix=np.array(farhind)
    pix[:,:,:3]=(pix[:,:,:3]*np.array([.65,.62,.58])).astype('uint8')
    farhind=Image.fromarray(pix)
    scene=Image.new('RGBA',(475,520))
    for part in (tail,farhind,farfore,hind,sit_body(blink,breath),fore):
        scene.alpha_composite(part,(0,CANVAS_Y))
    return scene


if __name__=='__main__':
    directory=Path('work/leafeon-actions');directory.mkdir(exist_ok=True)
    frames=[render(i) for i in range(len(TICKS))]
    sheet=Image.new('RGB',(4*175,2*200),'#f1ede1')
    for i,im in enumerate(frames):
        im.save(directory/f'Sit{i}.png')
        p=im.resize((166,182),Image.Resampling.LANCZOS)
        sheet.paste(p,(i%4*175,i//4*200),p)
    sheet.save('work/gait-frames/sit-check.png')

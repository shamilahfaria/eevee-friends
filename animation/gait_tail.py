from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageChops
import gait_v2 as old

# Split along the ink line between the haunch and the base of the leaf.
tail_mask=old.mask([(275,0),(475,0),(475,278),(329,286),(313,283),(305,278),(306,270),(282,254)])
tail=old.src.copy()
tail.putalpha(ImageChops.multiply(tail.getchannel('A'),tail_mask))
body=old.body.copy()
body.putalpha(ImageChops.subtract(body.getchannel('A'),tail.getchannel('A')))
# Each pose sets the lean of the stem, the blade, and the curl at the tip.
poses=[((-6,-10,19),(.99,.86)),((7,13,26),(1.00,1.04)),
       ((8,-13,-29),(.97,.95)),((-14,-30,-48),(.91,.72))]
def leaf_pose(index,bob):
    angles,widths=poses[index]
    ys=np.linspace(286,0,73)
    xc=np.interp(ys,[0,24,65,115,178,225,265,286],[424,409,355,348,379,367,320,307])
    a=np.radians(np.interp(ys,[0,53,138,218,286],[angles[2],angles[2],angles[1],angles[0],0]))
    width=np.interp(ys,[0,130,245,286],[widths[1],widths[1],widths[0],1])
    centers=np.array([xc,ys]).T
    bent=[np.array([xc[0],ys[0]+bob])]
    for i,delta in enumerate(np.diff(centers,axis=0)):
        theta=(a[i]+a[i+1])/2
        c,s=math.cos(theta),math.sin(theta)
        bent.append(bent[-1]+np.array([c*delta[0]-s*delta[1],s*delta[0]+c*delta[1]]))
    xs=(272,474)
    strips=[]
    for i,y in enumerate(ys):
        offsets=np.array(xs)-xc[i]
        dst=bent[i]+np.array([offsets*width[i]*np.cos(a[i]),offsets*width[i]*np.sin(a[i])]).T
        strips.append((np.array([[xs[0],y],[xs[1],y]]),dst))
    # Inverse-map each deformed triangle once, in premultiplied color.
    src=np.asarray(tail.convert('RGBa')).astype(float)
    img=np.zeros((475,475,4),dtype=np.uint8)
    for (s0,d0),(s1,d1) in zip(strips,strips[1:]):
        for inds in [(0,1,2),(1,3,2)]:
            source=np.vstack([s0,s1])[list(inds)]
            dest=np.vstack([d0,d1])[list(inds)]
            left,top=np.maximum(np.floor(dest.min(0)).astype(int),0)
            right,bottom=np.minimum(np.ceil(dest.max(0)).astype(int)+1,475)
            if right<=left or bottom<=top:continue
            gy,gx=np.mgrid[top:bottom,left:right]
            xy=np.stack([gx.ravel(),gy.ravel()])
            uv=np.linalg.solve((dest[1:]-dest[0]).T,xy-dest[0,:,None])
            valid=(uv.min(0)>=-1e-7)&(uv.sum(0)<=1+1e-7)
            uv=uv[:,valid]
            xx,yy=np.clip(source[0,:,None]+(source[1:]-source[0]).T@uv,0,473.99)
            x,y=xx.astype(int),yy.astype(int)
            u,v=(xx-x)[:,None],(yy-y)[:,None]
            color=((1-u)*src[y,x]+u*src[y,x+1])*(1-v)+((1-u)*src[y+1,x]+u*src[y+1,x+1])*v
            # Transparent padding on a curled strip must not erase lower strips.
            visible=color[:,3]>0
            img[gy.ravel()[valid][visible],gx.ravel()[valid][visible]]=color[visible].round().astype(np.uint8)
    return Image.fromarray(img,'RGBa').convert('RGBA')

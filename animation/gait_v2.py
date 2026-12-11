"""Rig the approved official illustration as independently composited limbs."""
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
src=Image.open('work/leafeon-art.png').convert('RGBA')
folder=Path('work/gait-frames')
X,Y=np.meshgrid(np.arange(475),np.arange(475))
def mask(points,blur=0):
    m=Image.new('L',src.size)
    ImageDraw.Draw(m).polygon(points,fill=255)
    return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m
def layer(points,blur=0):
    im=src.copy()
    im.putalpha(Image.fromarray((np.asarray(im.getchannel('A')).astype(float)*np.asarray(mask(points,blur))/255).astype('uint8')))
    return im
def warp(im,fx,fy):
    mesh=[]
    for y in range(0,475,10):
        b=min(475,y+10)
        for x in range(0,475,10):
            r=min(475,x+10)
            mesh.append(((x,y,r,b),sum(((fx(x0,y0),fy(x0,y0)) for x0,y0 in [(x,y),(x,b),(r,b),(r,y)]),())))
    return im.transform(src.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
def moved(im,dx,dy):
    return im.transform(src.size, Image.Transform.AFFINE,(1,0,-dx,0,1,-dy),Image.Resampling.BICUBIC)
# The near legs overlap the original belly and retain their ankle leaves and toes.
fore=layer([(147,314),(172,310),(201,319),(203,329),(191,347),(184,367),(180,382),(184,398),(197,410),(193,414),(168,406),(159,421),(149,439),(141,454),(117,455),(117,438),(129,414),(138,386),(116,396),(113,383),(143,372),(149,349)],.5)
hind=layer([(249,312),(262,288),(302,285),(325,302),(346,334),(345,367),(368,385),(371,395),(339,395),(329,419),(321,438),(303,442),(292,435),(295,419),(306,401),(312,379),(316,358),(308,351),(287,344),(269,337),(259,326)],.4)
# Preserve the far hind leg's source shading. Extend its root behind the belly.
farhind=layer([(242,329),(273,327),(299,345),(298,364),(286,387),(278,411),(267,423),(246,422),(240,408),(253,388),(269,359),(259,347)],.4)
pix=np.asarray(farhind).copy()
# The visible far hock is entirely in shade. Eliminate tiny strips of the
# bright near thigh captured at the occluded joint.
pix[:,:,3]=np.where((pix[:,:,0]>190)&(Y>329),0,pix[:,:,3])
farhind=Image.fromarray(pix)
# Reuse the shadow paw for the largely occluded foreleg. It sits forward
# under the shoulder with a different neutral angle from the near forepaw.
farfore=farhind.copy()
# Keep the head, shoulders, trunk, and tail in one undeformed silhouette.
# Hidden shoulder/hip seams are feathered only below the torso.
body=layer([(0,0),(475,0),(475,310),(324,310),(324,323),(313,332),(299,339),(288,341),(273,334),(259,328),(247,332),(235,334),(213,340),(195,344),(182,352),(157,350),(148,343),(145,331),(98,341),(0,337)],.75)
# Root displacement falls off towards the shoulder; hinged elbow/hock bends
# into the recovery phase while the stance paw keeps its height.
def limb(im,root,knee,sole,dx,lift,bob,side=1,base_x=0,base_y=0):
    def offset(y):
        fraction=min(1,max(0,(y-root)/(sole-root)))
        bent=math.sin(math.pi*fraction)
        bend=side*bent*(lift*.44+abs(dx)*.085)
        return base_x+dx*fraction+bend,base_y+bob*(1-fraction)-lift*fraction
    # The vertical map is monotone; solve for source y for the inverse transform.
    def sample_y(y):
        guess=y
        for _ in range(4): guess=y-offset(guess)[1]
        return guess
    from functools import lru_cache
    sample_y=lru_cache(None)(sample_y)
    return warp(im,lambda x,y:x-offset(sample_y(y))[0],lambda x,y:sample_y(y))
def render(phase):
    phi=phase*2*math.pi
    b=-2*math.cos(2*phi)
    layers=[]
    def foot(im,root,knee,sole,offset,side,base_x=0,base_y=0,amp=42):
        a=phi+offset
        t=(a/(2*math.pi)-.25)%1
        if t<.5:
            # During stance the paw moves back by exactly the travel of the pet.
            sweep=amp*(4*t-1)
            lift=0
        else:
            swing=(t-.5)*2
            sweep=amp*math.cos(math.pi*swing)
            lift=19*math.sin(math.pi*swing)**1.35
        return limb(im,root,knee,sole,sweep,lift,b,side,base_x,base_y)
    # In the original image the far paws already sit higher in perspective.
    layers.append(foot(farfore,330,362,414,math.pi,-1,-95,4,38))
    layers.append(foot(farhind,332,362,414,0,1,-1,0,37))
    def smooth(value):
        v=min(1,max(0,value))
        return v*v*(3-2*v)
    def secondary(x,y):
        # Follow-through fades to zero at the neck and at the tail root.
        tail=smooth((x-295)/29)*smooth((275-y)/220)
        head=smooth((290-y)/100)*smooth((300-x)/52)
        ear=smooth((170-y)/110)*head
        return (8.5*math.sin(phi-.65)*tail+1.6*math.sin(phi-.35)*head
                +3.8*math.sin(phi-.7)*ear,
                3.2*math.cos(phi-.65)*tail+
                (2.3*math.sin(phi-.3)+1.2*math.cos(2*phi))*head+b)
    layers.append(warp(body,lambda x,y:x-secondary(x,y)[0],
                       lambda x,y:y-secondary(x,y)[1]))
    layers.append(foot(hind,298,350,434,math.pi,1,0,0,41))
    layers.append(foot(fore,319,374,450,0,-1,0,0,36))
    im=Image.new('RGBA',src.size)
    for item in layers: im.alpha_composite(item)
    return im
if __name__=='__main__':
    folder.mkdir(exist_ok=True)
    board=Image.new('RGB',(4*200,205),'#e8e5db')
    for i in range(24):
        im=render(i/24)
        small=im.resize((136,136),Image.Resampling.LANCZOS)
        small.save(folder/f'walk-{i:02}.png')
        if i%6==0:
            p=im.resize((197,197),Image.Resampling.LANCZOS)
            board.paste(p,(i//6*200,0),p)
    board.save(folder/'check.png')

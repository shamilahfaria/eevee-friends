"""Transfer the six poses of Espeon's stretch to Leafeon, with a registered muzzle."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops, ImageFilter
import numpy as np
from es_parts import head,leaf,base,paste_at

out=Path('work/es-actions')
# Original shoulder line, rump and planted feet. The source head covers the
# withers near full extension, hence each frame has a different upper contour.
top=[
 [(37,75),(64,75),(69,78),(78,75),(88,76),(96,81),(100,85),(106,92),(118,112)],
 [(37,75),(64,75),(69,78),(78,75),(88,76),(96,81),(100,85),(106,92),(118,112)],
 [(33,78),(53,78),(65,81),(74,81),(83,82),(92,80),(98,84),(106,94),(120,112)],
 [(31,87),(52,84),(67,86),(73,85),(84,86),(92,80),(98,84),(106,96),(120,111)],
 [(17,105),(49,101),(63,96),(74,90),(79,85),(89,82),(96,84),(102,91),(120,110)],
 [(17,106),(47,103),(62,97),(74,91),(81,85),(90,82),(96,84),(102,91),(120,110)]]
# Shoulder anchor in source coordinates, head angle, closure, tail root, and tail tilt.
poses=[
 ((54,77),0,0,(98,84),-7),
 ((54,77),1,.84,(98,84),-6),
 ((53,82),5,1,(99,85),-4),
 ((52,88),9,1,(99,86),1),
 ((50,105),19,1,(95,87),12),
 ((47,108),23,1,(95,87),15)]
# Proximal limit of the russet sock at each sole; originals keep the toes fixed.
socks=[
 [(49,65,120),(61,82,119),(80,98,120),(98,114,120)],
 [(49,65,120),(61,82,119),(80,98,120),(98,114,120)],
 [(40,59,120),(55,78,119),(80,101,118),(103,121,120)],
 [(30,52,121),(48,72,120),(81,101,118),(102,121,120)],
 [(27,49,122),(43,72,123),(80,100,120),(101,121,121)],
 [(16,40,122),(36,65,123),(80,100,120),(101,121,121)]]
# Anchor relative to the head crop in the unrotated frame; rotate the same
# way Pillow does, keeping the connection at the shoulder through the bow.
def at(width,deg,img,xy):
    a=math.radians(deg); c,s=math.cos(a),math.sin(a)
    w=width;h=round(w*228/225)
    dx,dy=(xy[0]-50)*w/225-w/2,(xy[1]-40)*h/228-h/2
    return (img.width/2+c*dx+s*dy,img.height/2-s*dx+c*dy)

def cover_shoulders(body,i):
    # The original head tufts overlap the torso. Restore the exposed nape and
    # back when the rounded Espeon head is replaced by Leafeon's leaf ears.
    curves=[
      ((41,81),(56,80),(66,72),(79,75),(95,73),(99,83),(103,92)),
      ((41,81),(56,80),(66,72),(79,75),(95,73),(99,83),(103,92)),
      ((42,85),(58,84),(73,79),(84,78),(96,77),(101,85),(107,94)),
      ((39,91),(56,90),(72,85),(84,80),(97,77),(101,84),(108,97)),
      ((45,107),(57,105),(70,93),(82,84),(96,76),(100,86),(107,96)),
      ((43,109),(57,109),(69,94),(82,84),(96,78),(102,89),(107,98))][i]
    low=[[(92,93),(64,90),(48,88)],[(92,93),(64,90),(48,88)],
         [(95,95),(72,92),(46,92)],[(96,99),(75,99),(45,99)],
         [(102,106),(95,111),(75,106),(57,112),(43,112)],
         [(102,107),(95,112),(75,109),(57,114),(43,114)]][i]
    c=np.array(curves)
    def bezier(s,t):
        p0,p1,p2,p3=c[s:s+4]
        return tuple((1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3)
    arc=[bezier(k,t) for k in (0,3) for t in np.linspace(0,1,24)]
    # Clip every stray source-head pixel above the restored silhouette.
    mask=Image.new('L',body.size)
    ImageDraw.Draw(mask).polygon([(0,curves[0][1]+8)]+arc+[(149,119),(149,129),(0,129)],fill=255)
    body.putalpha(ImageChops.multiply(mask,body.getchannel('A')))
    paint=Image.new('RGBA',(body.width*4,body.height*4))
    d=ImageDraw.Draw(paint)
    def pts(arr):return [(round(x*4),round(y*4)) for x,y in arr]
    d.polygon(pts(arc+low),fill=(249,222,165,255))
    d.line(pts(arc),fill=(59,48,41,255),width=6)
    body.alpha_composite(paint.resize(body.size,Image.Resampling.LANCZOS))
    return body

def clean_head(layer, angle):
    # The cropping ridge under the right cheek leaves isolated color from
    # the old neck. Retain the connected head and a one-pixel antialias rim.
    alpha=layer.getchannel('A')
    mask=alpha.point(lambda a: 255 if a>34 else 0)
    seed=at(78,angle,layer,(142,216))
    ImageDraw.floodfill(mask,tuple(round(v) for v in seed),128)
    core=mask.point(lambda v:255 if v==128 else 0).filter(ImageFilter.MaxFilter(3))
    layer=layer.copy()
    layer.putalpha(ImageChops.multiply(alpha,core))
    return layer

def make(i,tracking=False):
    shoulder,ang,blink,root,tail_ang=poses[i]
    upper=top[i]
    body=base('stretch'+str(i+1),upper+[(149,128),(0,128),(0,upper[0][1]+4)])
    body=cover_shoulders(body,i)
    px=np.array(body);x,y=np.meshgrid(np.arange(body.width),np.arange(body.height))
    mask=np.zeros(y.shape,dtype=bool)
    for left,right,cut in socks[i]:
        mask|=(x>=left)&(x<=right)&(y>=cut-.13*(x-left))
    # Retain the source ink/antialiasing where the brown paw meets the toe tips.
    ratio=np.array([174,113,52])/np.array([249,222,165]);px[mask,:3]=(px[mask,:3]*ratio).round()
    body=Image.fromarray(px)
    board=Image.new('RGBA',(210,160))
    ox,oy=29,22
    tail,tx,ty=leaf(42,tail_ang)
    paste_at(board,tail,ox+root[0]-tx,oy+root[1]-ty)
    paste_at(board,body,ox,oy)
    if tracking:
        # During the 5→0 recovery she opens her eyes as the leaf lifts,
        # then keeps watching while the shoulders rise and paws retract.
        blink=(0,0,0,.14,.44,.79)[i]
    h=clean_head(head(78,ang,blink),ang)
    joint=at(78,ang,h,(163,247))
    lx,ly=round(ox+shoulder[0]-joint[0]),round(oy+shoulder[1]-joint[1])
    paste_at(board,h,lx,ly)
    nose=at(78,ang,h,(130,256))
    return board,(round(lx+nose[0]),round(ly+nose[1]))

if __name__=='__main__':
    for prefix in ('Stretch','Track'):
        board=Image.new('RGB',(630,320),'#f2f0e9')
        for i in range(len(poses)):
            im,nose=make(i,tracking=prefix=='Track')
            print(prefix,i,'muzzle',nose,'alpha',im.getbbox())
            im.save(out/f'{prefix}{i}.png')
            order=5-i if prefix=='Track' else i
            board.paste(im,(order%3*210,order//3*160),im)
        board.save(out/(prefix.lower()+'-check.png'))

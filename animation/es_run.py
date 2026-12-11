"""Render Leafeon's run with the six stances and air times of Espeon's Shimeji."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from es_parts import head, leaf, base, paste_at, src

OUT=Path('work/es-actions')
# Left edge of the neck, top edge of the shoulders, then the cut across the
# original tail root. All leg contours below these points are Espeon's own.
POSES=[
 ('shime3',[(61,70),(77,65),(85,70),(106,72),(113,77),(121,88)],
  (66,72,83,13),(116,82,35,-52),[(40,87,54,97),(59,96,77,108),(104,119,128,129)]),
 ('shime3b',[(56,78),(78,71),(91,75),(104,77),(109,78),(115,84),(121,87)],
  (62,80,79,4),(113,78,37,-49),[(47,109,61,123),(59,107,71,119),(108,107,123,118),(128,108,143,120)]),
 ('shime3c',[(56,87),(78,80),(92,81),(104,86),(111,83),(115,86),(119,90)],
  (62,88,78,-2),(111,80,36,-24),[(55,111,70,122),(69,117,80,129),(100,114,112,123),(119,113,133,126)]),
 ('shime3d',[(53,95),(73,85),(87,82),(99,80),(103,76),(108,80),(111,83)],
  (59,96,79,-7),(104,75,36,-45),[(57,119,82,129),(88,113,103,124)]),
 ('shime3e',[(53,99),(76,92),(90,87),(100,87),(104,83),(107,79),(110,82)],
  (58,100,79,-10),(104,79,37,-59),[(66,119,88,129),(83,106,97,115)]),
 ('shime3f',[(54,81),(74,79),(89,79),(101,80),(107,80),(111,85),(112,89)],
  (59,82,83,10),(106,84,38,-57),[(46,117,60,129),(79,120,108,129)]),
]
# The Shimeji's long cheek tufts covered the withers in the crouch poses.
# Reconstruct the small occluded section; retain all visible foot drawings.
BACKS=[
 ([(59,74),(73,67),(87,69),(103,75),(113,79),(120,87)],[(112,88),(94,84),(75,82),(61,81)]),
 ([(57,79),(70,71),(84,69),(97,70),(111,76),(119,86)],[(111,89),(93,85),(75,84),(57,86)]),
 ([(56,88),(70,78),(83,75),(99,75),(108,78),(117,88)],[(111,93),(99,93),(87,89),(70,90),(58,94)]),
 ([(51,95),(67,82),(82,75),(94,71),(101,72),(107,77),(110,85)],[(106,94),(98,96),(87,93),(72,95),(56,100)]),
 ([(54,100),(67,87),(81,78),(92,74),(99,75),(106,79),(110,86)],[(107,98),(95,99),(83,96),(69,99),(57,103)]),
 ([(54,82),(69,76),(84,75),(98,78),(106,81),(111,88)],[(108,92),(92,89),(76,89),(57,88)])]
def smooth(points):
    pts=np.array([points[0],*points,points[-1]],float);out=[]
    for i in range(len(pts)-3):
        a,b,c,d=pts[i:i+4]
        for t in np.linspace(0,1,8):
            xy=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
            out.append(tuple(xy*3))
    return out
def neck_cap(im,i):
    top,bottom=BACKS[i]
    outline=smooth(top)
    img=Image.new('RGBA',(im.width*3,im.height*3))
    pen=ImageDraw.Draw(img)
    pen.polygon(outline+[(x*3,y*3) for x,y in bottom],fill=(249,222,165,255))
    pen.line(outline,fill=(42,33,27,255),width=5)
    im.alpha_composite(img.resize(im.size,Image.Resampling.LANCZOS))
    return im
def running_head(width,angle,flatten):
    initial=head(width)
    h=initial.height
    wide=round(width*(1+flatten*.55))+4
    # The face keeps the artist's proportions. The ears splay on reach poses.
    mesh=[]
    def inv(x,y):
        h0=h*.67
        yy=h0+(y-h0)/(1-flatten) if y<h0 else y
        k=max(0,min(1,(h0-yy)/h0))
        return width/2+(x-wide/2)/(1+flatten*.55*k),yy
    for y in range(0,h,4):
        b=min(h,y+4)
        for x in range(0,wide,4):
            r=min(wide,x+4)
            mesh.append(((x,y,r,b),sum((inv(k,l) for k,l in [(x,y),(x,b),(r,b),(r,y)]),())))
    im=initial.transform((wide,h),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
    return im.rotate(angle,Image.Resampling.BICUBIC,expand=True)
def chest_leaf():
    original=Image.open('work/leafeon-art.png').convert('RGBA').crop((97,289,163,342))
    a=np.array(original)
    green=(a[:,:,1].astype(float)>a[:,:,0].astype(float)*1.13)
    m=Image.fromarray((green*255).astype('uint8')).filter(ImageFilter.MaxFilter(3))
    a[:,:,3]=np.minimum(a[:,:,3],np.asarray(m))
    return Image.fromarray(a).resize((17,14),Image.Resampling.LANCZOS)
def color_toes(im,boxes):
    zone=Image.new('L',im.size); d=ImageDraw.Draw(zone)
    for x0,y0,x1,y1 in boxes:
        # Shallow curved top edge follows each paw instead of a horizontal band.
        d.polygon([(x0-1,y0+1),(x0+(x1-x0)*.4,y0+1),(x1,y0-2),(x1,y1),(x0-1,y1)],fill=255)
    a=np.asarray(im).copy()
    coverage=np.asarray(zone.filter(ImageFilter.GaussianBlur(.32)))[:,:,None]/255
    buff=np.asarray(a[:,:,:3],dtype=float)
    a[:,:,:3]=np.rint(buff*(1-coverage)+buff*np.array([.70,.49,.31])*coverage).astype('uint8')
    return Image.fromarray(a)
def render(i):
    name,points,face,tail,paws=POSES[i]
    polygon=[*points,(170,128),(0,128),(0,points[0][1]+2)]
    im=color_toes(neck_cap(base(name,polygon),i),paws)
    scene=Image.new('RGBA',(210,160))
    ax,ay,w,ang=tail
    blade,rx,ry=leaf(w,ang)
    origin=(14,22)
    paste_at(scene,blade,origin[0]+ax-rx,origin[1]+ay-ry)
    paste_at(scene,im,*origin)
    x,y,w,ang=face
    faceimg=running_head(w,ang,[.43,.03,0,.09,.17,.48][i])
    tuft=chest_leaf().rotate(ang,Image.Resampling.BICUBIC,expand=True)
    paste_at(scene,tuft,origin[0]+x-18,origin[1]+y+2)
    theta=math.radians(ang)
    # Locate the throat in the rotated crop, keeping the face attached as it dips.
    dx,dy=w*(.42-.5),w*228/225*(.97-.5)
    anchor_x=faceimg.width*.5+dx*math.cos(theta)+dy*math.sin(theta)
    anchor_y=faceimg.height*.5-dx*math.sin(theta)+dy*math.cos(theta)
    paste_at(scene,faceimg,origin[0]+x-anchor_x,origin[1]+y-anchor_y)
    return scene
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    board=Image.new('RGB',(3*210,2*160),'#f2efe7')
    for i in range(6):
        im=render(i);im.save(OUT/f'Run{i}.png')
        board.paste(im,(i%3*210,i//3*160),im)
    board.save('work/es-actions/run-review.png')

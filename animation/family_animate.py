"""Composite smooth official illustrations onto the supplied Shimeji's actual poses."""
from pathlib import Path
from functools import lru_cache
import plistlib,math
import numpy as np
from PIL import Image,ImageChops,ImageDraw,ImageOps,ImageFilter
from es_ref import src as reference
from es_run import POSES
from es_stretch import top as stretch_top, poses as stretch_poses
out=Path('work/family-output')
specs={
'Vaporeon':dict(id=134,head=[(30,0),(400,0),(400,210),(327,211),(306,244),(288,246),(275,258),(267,261),(257,258),(239,261),(221,275),(202,264),(176,257),(168,245),(154,238),(139,238),(135,264),(30,245)],neck=(221,248),w=97,tail=[(42,385),(62,394),(95,400),(133,396),(169,383),(180,365),(209,360),(237,346),(276,333),(311,329),(345,326),(352,287),(453,290),(455,460),(282,461),(292,370),(284,360),(270,371),(230,397),(195,426),(143,455),(42,463)],root=(51,390),tw=88,color=(205,285)),
'Jolteon':dict(id=135,head=[(0,0),(330,0),(329,146),(282,152),(310,154),(296,173),(256,195),(302,198),(294,206),(305,213),(260,223),(247,222),(261,238),(233,232),(254,253),(231,246),(253,292),(202,258),(216,299),(202,284),(211,320),(183,287),(174,278),(169,302),(149,279),(139,333),(130,342),(114,279),(75,320),(87,277),(65,272),(79,243),(62,236),(75,218),(39,214)],neck=(133,244),w=76,tail=[(268,208),(294,168),(290,194),(329,156),(316,216),(411,166),(357,224),(439,208),(358,260),(412,274),(359,280),(396,319),(372,306),(384,329),(285,296),(262,264)],root=(276,251),tw=40,color=(211,300)),
'Flareon':dict(id=136,head=[(20,0),(278,0),(281,118),(260,163),(241,201),(241,232),(248,269),(240,291),(252,285),(235,313),(246,306),(223,327),(236,320),(203,344),(176,355),(147,364),(126,356),(116,359),(110,341),(99,350),(96,339),(76,340),(69,321),(55,304),(50,284),(29,277)],neck=(147,286),w=67,tail=[(231,197),(229,179),(253,134),(274,106),(277,134),(302,83),(305,115),(315,95),(321,130),(341,107),(341,118),(375,117),(412,116),(421,94),(399,24),(461,33),(471,291),(351,303),(337,268),(319,237),(294,216),(270,202)],root=(332,271),tw=61,color=(287,244)),
'Glaceon':dict(id=471,head=[(8,36),(331,36),(326,197),(298,210),(251,210),(209,199),(203,209),(199,232),(189,251),(182,268),(174,283),(170,298),(154,311),(92,325),(100,291),(118,269),(145,248),(124,241),(92,219),(10,304)],neck=(167,232),w=106,tail=[(301,273),(347,260),(380,229),(393,192),(420,169),(465,144),(466,231),(429,267),(374,287),(318,288)],root=(309,277),tw=67,color=(234,280))}
def layer(im,pts):
    m=Image.new('L',im.size);ImageDraw.Draw(m).polygon(pts,fill=255)
    im=im.copy();im.putalpha(ImageChops.multiply(im.getchannel('A'),m))
    return im
def register(canvas,img,at,root,w,ang):
    bbox=img.getbbox()
    if not bbox:return
    scale=w/(bbox[2]-bbox[0]); crop=img.crop(bbox)
    crop=crop.resize((int(round(crop.width*scale)),int(round(crop.height*scale))),Image.Resampling.LANCZOS)
    ox=(root[0]-bbox[0])*scale;oy=(root[1]-bbox[1])*scale
    side=2*int(max(crop.size)+10)
    pad=Image.new('RGBA',(side,side)); p=side//2
    pad.alpha_composite(crop,(int(p-ox),int(p-oy)))
    if ang:pad=pad.rotate(ang,Image.Resampling.BICUBIC,center=(p,p))
    canvas.alpha_composite(pad,(round(at[0]-p),round(at[1]-p)))
@lru_cache(None)
def parts(name,shiny,blink=False):
    spec=specs[name]; im=Image.open('work/family-src/'+str(spec['id'])+('-shiny' if shiny else '')+'.png').convert('RGBA')
    if name=='Glaceon':im=ImageOps.mirror(im)
    # Use the actual eyelid positions in the smooth portraits on the rest loop.
    if blink:
        eyes={'Jolteon':[(83,148,132,181)],'Flareon':[(79,237,127,275),(43,243,52,269)],
              'Vaporeon':[(180,152,218,189),(247,137,280,175)],
              'Glaceon':[(149,205,174,231),(115,201,124,218)]}[name]
        pix=np.asarray(im).copy()
        for x0,y0,x1,y1 in eyes:
            tile=pix[y0:y1,x0:x1].copy(); yy,xx=np.indices(tile.shape[:2])
            u=(xx+.5)/(x1-x0);v=(yy+.5)/(y1-y0)
            zone=((u-.5)/.55)**2+((v-.52)/.52)**2<1
            fur=np.median(pix[y0-3:y0,x0:x1,:3],axis=(0,1))
            tile[zone,:3]=fur
            pix[y0:y1,x0:x1]=tile
        im=Image.fromarray(pix); d=ImageDraw.Draw(im)
        for x0,y0,x1,y1 in eyes:
            w=x1-x0;h=y1-y0
            line=[(x0+w*t,y0+h*(.5+.13*math.sin(math.pi*t)-.13*t)) for t in np.linspace(.09,.94,25)]
            d.line(line,fill=(54,46,49,255),width=3)
    return layer(im,spec['head']),layer(im,spec['tail']),im.getpixel(spec['color'])[:3]
def bpose(file,poly,color,mark,shade):
    im=Image.open(reference/(file+'.png')).convert('RGBA'); im=layer(im,poly)
    pix=np.array(im); l=np.clip(pix[:,:,0].astype(float)/208,0,1)
    # Taper the ink to the source illustration's warm outlines.
    ink=np.array([53,49,52])*.85
    rgb=ink+l[:,:,None]*(np.array(color)-ink)
    yy,xx=np.indices(l.shape)
    corporeal=(yy>np.mean([p[1] for p in poly[:3]])) & (l>.75)
    rgb[corporeal]*=(1-.085*np.clip((yy[corporeal]-103)/25,0,1)[:,None])
    if mark:
        grid=np.zeros_like(l,dtype=bool)
        y,x=np.indices(l.shape)
        for x0,y0,x1,y1 in mark:grid|=(x>=x0)&(y>=y0)&(x<x1)&(y<y1)
        rgb[grid]=l[grid,None]*np.array(shade)
    pix[:,:,:3]=np.rint(rgb).astype('uint8')
    return Image.fromarray(pix)
def ref_pose(action,i):
    # In each tuple coordinates use that Espeon drawing's own source canvas.
    if action=='Run':
        f,pts,h,t,paws=POSES[i];return (f,[*pts,(169,128),(0,128),(0,pts[0][1]+2)],(h[0],h[1]),h[3],(t[0],t[1]),[-13,-6,13,24,6,-19][i],paws)
    if action=='Play':
        h,a,_,rt,ta=stretch_poses[i]
        return 'stretch'+str(i+1),stretch_top[i]+[(149,128),(0,128),(0,stretch_top[i][0][1]+4)],h,a,rt,ta,None
    if action=='Sit':
        return 'shime11',[(55,75),(70,73),(79,84),(90,89),(100,111),(98,124),(95,128),(45,128),(48,107),(52,83)],(64,78),[0,2,0,-2,0,1][i],(94,119),[-15,10,25,8,-20,-15][i],None
    if action=='Walk':
        f=['shime2','shime2b','shime2','shime2c'][i]
        return f,[(36,77),(55,73),(63,76),(74,76),(84,80),(90,85),(98,97),(112,107),(112,128),(25,128)],(46,80),[0,-3,0,3][i],(88,85),[1,-11,5,15][i],None
    return 'shime1',[(63,77),(84,73),(90,76),(102,76),(112,80),(119,88),(132,105),(140,128),(53,128)],(73,80),[0,-1,2,0][i],(114,84),[-7,5,17,1][i],None
def paint(name,shiny,action,i,head_tilt=0,tail_tilt=0,blink=False):
    spec=specs[name];hd,tail,color=parts(name,shiny,blink or (action=='Sit' and i==5))
    f,poly,neck,head_angle,root,tail_angle,paws=ref_pose(action,i)
    head_angle+=head_tilt
    tail_angle+=tail_tilt
    # Align all steps to a stable torso registration, with a shared floor.
    ofs={'Walk':(44,22),'Run':(24,22),'Play':(36,22),'Stand':(18,22),'Sit':(27,22)}[action]
    def loc(pos):return (pos[0]+ofs[0],pos[1]+ofs[1])
    canvas=Image.new('RGBA',(226,160)); dark=(57,106,131) if not shiny else (70,118,150)
    if name=='Glaceon' and not paws:paws=[(0,116,170,129)]
    body=bpose(f,poly,color,paws if name=='Glaceon' else None,dark)
    # Joined tail and chest segments overlap at occluded source-art attachment points.
    if action=='Sit':
        root=(root[0]-2, {'Jolteon':98,'Vaporeon':110,'Glaceon':116,'Flareon':111}[name])
        tail_angle += {'Jolteon':2,'Vaporeon':14,'Glaceon':2,'Flareon':7}[name]
    tail_width=spec['tw']-(9 if name=='Vaporeon' and action=='Run' else 0)
    register(canvas,tail,loc(root),spec['root'],tail_width,tail_angle+(5 if name=='Vaporeon' else 0))
    # Close the withers line truncated by Espeon's original cheek tuft. This
    # short upper contour is occluded at both ends by the official head/tail.
    if action in ('Run','Walk','Stand','Play'):
        left,top=neck;right,back=root
        dorsal=Image.new('RGBA',body.size)
        d=ImageDraw.Draw(dorsal)
        control=((left+right)*.5,min(top,back)-5)
        line=[]
        for t in np.linspace(0,1,22):
            line.append(((1-t)**2*left+2*(1-t)*t*control[0]+t*t*right,(1-t)**2*top+2*(1-t)*t*control[1]+t*t*back))
        d.polygon([*line,(right-1,back+8),(left+4,top+9)],fill=(*color,255))
        d.line(line,fill=(59,52,56),width=1)
        if name=='Glaceon':
            for t in [.42,.68]:
                cx=left+(right-left)*t;cy=top+(back-top)*t+1
                d.polygon([(cx-4,cy-1),(cx+1,cy-2),(cx+6,cy+1),(cx+2,cy+5)],fill=dark)
        if name=='Vaporeon':
            for t in [.38,.56,.73,.87]:
                cx,cy=line[int(t*21)]
                d.polygon([(cx-4,cy+1),(cx+2,cy-3),(cx+4,cy+1)],fill=(57,100,132) if not shiny else (105,76,126))
        body.alpha_composite(dorsal)
    canvas.alpha_composite(body,ofs)
    if action=='Play' and i>=4:
        # In a deep bow the long fringe and Glaceon's lappets brush the floor.
        # Draw the neck back slightly instead of letting these pieces pass through.
        neck=(neck[0]+2,neck[1]-{'Glaceon':21,'Jolteon':9,'Flareon':6,'Vaporeon':2}[name])
    register(canvas,hd,loc(neck),spec['neck'],spec['w'],head_angle)
    # Trim isolated pixels from the template head/tail cut line.
    alpha=canvas.getchannel('A')
    binary=alpha.point(lambda v:255 if v>22 else 0)
    while True:
        box=binary.getbbox()
        if not box:break
        y=box[1]; x=next(x for x in range(box[0],box[2]) if binary.getpixel((x,y)))
        ImageDraw.floodfill(binary,(x,y),128)
        part=binary.point(lambda v:255 if v==128 else 0)
        if part.histogram()[255]<11:
            alpha=ImageChops.subtract(alpha,part.filter(ImageFilter.MaxFilter(3)))
        binary=ImageChops.subtract(binary,part)
    canvas.putalpha(alpha)
    return canvas
def build():
    timing={'Walk':([6]*4,2),'Run':([3]*6,6),'Sit':([48,5,5,5,8,5],0),'Stand':([45,5,5,12],0),'Play':([10,4,4,4,4,20],0)}
    catalog={};sheet=Image.new('RGB',(4*226,5*160),'#f4f0e6')
    for col,name in enumerate(specs):
        for shiny in [False,True]:
            pet=name+('_Shiny' if shiny else '');folder=out/pet/'Illustrated';folder.mkdir(parents=True,exist_ok=True)
            actions={}
            for row,(act,(ticks,speed)) in enumerate(timing.items()):
                poses=[]
                for i,t in enumerate(ticks):
                    pic=paint(name,shiny,act,i);file=f'{act}{i}.png';pic.save(folder/file)
                    poses.append(dict(file='Illustrated/'+file,x=102,y=150,ticks=t,speed=speed))
                    if not shiny and i==min(2,len(ticks)-1):sheet.paste(pic,(col*226,row*160),pic)
                actions[act]=poses
            catalog[pet]=actions
    (out/'Family.plist').write_bytes(plistlib.dumps(catalog,fmt=plistlib.FMT_BINARY))
    sheet.save('work/family-proof.png')
if __name__=='__main__':build()

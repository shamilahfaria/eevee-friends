from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageChops
from functools import lru_cache
from leafeon_rest import eye_patch
import gait_tail
from es_ref import src
def paste_at(canvas,img,x,y):
    canvas.alpha_composite(img,(round(x),round(y)))
def base(name,polygon):
    name=name.removesuffix('.png')
    im=Image.open(src/(name+'.png')).convert('RGBA')
    px=np.array(im); light=np.clip(px[:,:,0].astype(float)/208,0,1)
    px[:,:,:3]=np.rint(light[:,:,None]*np.array([249,222,165])).astype('uint8')
    im=Image.fromarray(px)
    m=Image.new('L',im.size); ImageDraw.Draw(m).polygon(polygon,fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel('A'),m))
    return im
@lru_cache(None)
def head(width,angle=0,blink=0):
    im=eye_patch(1-blink).copy()
    mask=Image.new('L',im.size)
    ImageDraw.Draw(mask).polygon([(0,0),(285,0),(285,212),(240,215),(229,222),(215,232),(203,235),(187,243),(176,249),(168,255),(155,260),(145,264),(137,267),(0,267)],fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel('A'),mask))
    im=im.crop((50,40,275,268))
    im=im.resize((round(width),round(width*228/225)),Image.Resampling.LANCZOS)
    return im.rotate(angle,Image.Resampling.BICUBIC,expand=True)
@lru_cache(None)
def leaf(width,angle=0):
    # Rotate about the attachment and crop afterwards to preserve its registration.
    crop=gait_tail.tail.crop((299,18,425,286))
    scale=width/crop.width
    crop=crop.resize((width,round(crop.height*scale)),Image.Resampling.LANCZOS)
    side=2*max(crop.size)+20
    p=side//2
    board=Image.new('RGBA',(side,side))
    paste_at(board,crop,p-8*scale,p-259*scale)
    board=board.rotate(angle,Image.Resampling.BICUBIC,center=(p,p))
    box=board.getbbox()
    return board.crop(box),p-box[0],p-box[1]

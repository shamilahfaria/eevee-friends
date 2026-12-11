from PIL import Image,ImageChops,ImageDraw
import numpy as np
from es_parts import base,head,leaf,paste_at
from pathlib import Path
from gait_v2 import src as illustration
out=Path('work/es-actions')
def seat(i):
    canvas=Image.new('RGBA',(210,160))
    # Chest and paws follow the original held sit drawing throughout the tail swish.
    body=base('shime11',[(56,76),(70,73),(78,83),(91,89),(99,112),(98,124),(95,127),(48,127),(48,107),(52,83)])
    a=np.array(body)
    y,x=np.indices(a.shape[:2]); k=np.clip((y-119+.12*(x-68))/3,0,1)*.89
    a[:,:,:3]=(a[:,:,:3]*(1-k[:,:,None]*np.array([.37,.58,.78]))).astype('uint8')
    body=Image.fromarray(a)
    # Keep the tail's base stationary as the blade folds, opens and settles.
    angles=[-12,22,0,-46,-29,-12]
    blade,bx,by=leaf([24,16,22,29,26,24][i],angles[i])
    paste_at(canvas,blade,114-bx,min(142-by,149-blade.height))
    paste_at(canvas,body,20,22)
    # Leafeon's own leafy chest tuft and ankle leaves.
    for box,w,pos in [((99,285,154,337),17,(69,101)),((117,367,154,395),10,(69,129)),((168,376,197,415),9,(86,132))]:
        img=illustration.crop(box); arr=np.array(img); keep=(arr[:,:,1].astype(float)>arr[:,:,0]*1.02)
        arr[:,:,3]*=keep
        img=Image.fromarray(arr);sz=(w,round(img.height*w/img.width));paste_at(canvas,img.resize(sz,Image.Resampling.LANCZOS),*pos)
    h=head(76,0,1 if i==5 else 0)
    paste_at(canvas,h,49,25)
    return canvas
if __name__=='__main__':
    for i in range(6):seat(i).save(out/f'Sit{i}.png')

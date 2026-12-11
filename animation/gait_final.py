from pathlib import Path
import math
from PIL import Image,ImageDraw
import gait_v2 as old
import gait_tail as tail
from gait_legs import legs

folder=Path('work/revised')
folder.mkdir(exist_ok=True)
names=[]
for i in range(4):
    phase=i/4
    bob=[-2,3,-2,3][i]
    ff,fh,nh,nf=legs(phase,bob)
    leaf=tail.leaf_pose(i,bob)
    frame=Image.new('RGBA',old.src.size)
    for part in [leaf,ff,fh,old.moved(tail.body,0,bob),nh,nf]:
        frame.alpha_composite(part)
    frame.save(folder/f'full-{i}.png')
    file=folder/f'pose-{i}.png'
    frame.save(file)
    names.append(file)

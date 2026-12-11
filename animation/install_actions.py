from pathlib import Path
import plistlib
import shutil
import numpy as np
from PIL import Image
from es_play import play
from es_stretch import make
from es_parts import head
from es_ref import src as original_espeon
src=Path('work/es-actions')
res=Path('outputs/Eevee Friends.app/Contents/Resources')
catalog=plistlib.loads((res/'Pets.plist').read_bytes())
def palette():
    a=np.array(Image.open('work/leafeon-art.png').convert('RGBA')).astype(int)
    b=np.array(Image.open('work/leafeon-shiny-art.png').convert('RGBA').resize((a.shape[1],a.shape[0]))).astype(int)
    good=(a[:,:,3]>252)&(b[:,:,3]>252)
    rgb=a[good,:3]
    keys=(rgb//16)@np.array([256,16,1])
    colors=[];offsets=[]
    for k in np.unique(keys):
        mask=keys==k
        if mask.sum()<30:continue
        colors.append(np.median(rgb[mask],axis=0))
        offsets.append(np.median(b[good,:3][mask]-rgb[mask],axis=0))
    centers=np.indices((16,16,16)).reshape(3,-1).T*16+8
    nn=((centers[:,None,:]-np.array(colors))**2).sum(2).argmin(1)
    return np.array(offsets)[nn]
table=palette()
def shiny(im):
    arr=np.array(im).astype(int)
    rgb=arr[:,:,:3]
    idx=(rgb//16)@np.array([256,16,1])
    arr[:,:,:3]=np.clip(rgb+table[idx],0,255)
    return Image.fromarray(arr.astype('uint8'))
play_ticks=play(make(5)[1])
for pet in ['Leafeon','Leafeon_Shiny']:
    target=res/pet/'Leaf';target.mkdir(parents=True,exist_ok=True)
    actions={}
    def pack(action,images,seq,ticks,anchor,speed):
        frames=[]
        for i,im in enumerate(images):
            if pet.endswith('_Shiny'):im=shiny(im)
            im.save(target/f'{action}{i}.png')
        for frame,duration in zip(seq,ticks):
            frames.append(dict(file=f'Leaf/{action}{frame}.png',ticks=duration,x=anchor[0],y=anchor[1],speed=speed))
        actions[action]=frames
    def get(k,count):return [Image.open(src/f'{k}{i}.png').convert('RGBA') for i in range(count)]
    imgs=[]
    for i in range(4):
        full=Image.open(f'work/revised/pose-{i}.png').convert('RGBA')
        full=full.resize((132,132),Image.Resampling.LANCZOS)
        sole=full.getchannel('A').point(lambda v:255 if v>=170 else 0).getbbox()[3]
        board=Image.new('RGBA',(210,160));board.alpha_composite(full,(37,150-sole));imgs.append(board)
    pack('Walk',imgs,range(4),[6]*4,(92,150),2)
    pack('Run',get('Run',6),range(6),[3]*6,(92,150),6)
    seq=[0,1,2,3,4,0,5,0]
    pack('Sit',get('Sit',6),seq,[50,4,4,4,4,34,5,34],(92,150),0)
    pack('Stand',get('Stretch',2),[0,1,0],[48,5,32],(92,150),0)
    pack('Play',get('Play',len(play_ticks)),range(len(play_ticks)),play_ticks,(92,150),0)
    catalog[pet]=actions
(res/'Pets.plist').write_bytes(plistlib.dumps(catalog,fmt=plistlib.FMT_BINARY))
(res/'Smooth companion credits.txt').write_text('Personal-use animation adaptations. Original Shimeji drawings and underlying Espeon motion references by Cachomon and team. Pokémon official illustrations via https://github.com/PokeAPI/sprites/tree/master/sprites/pokemon/other/official-artwork . Leafeon uses custom motion, timing and loose-leaf animation. See cachoteam_readme.txt for the original pack credit and terms.\n')

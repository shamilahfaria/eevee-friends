from pathlib import Path
import plistlib, shutil, math
import xml.etree.ElementTree as ET
from PIL import Image,ImageDraw
pack=Path('pack/img')
res=Path('outputs/Eevee Friends.app/Contents/Resources')
live=Path('outputs/Eevee Friends.app/Contents/Resources')
catalog=plistlib.loads((live/'Pets.plist').read_bytes())
def poses(pet,action):
    xml=ET.parse(pack/pet/'conf/actions.xml')
    frames=[]
    for p in xml.findall(f".//{{*}}Action[@Name='{action}']/{{*}}Animation/{{*}}Pose"):
        filename=p.get('Image').lstrip('/')
        if Path(filename).name != filename or not filename.endswith('.png') or (pack/pet/filename).is_symlink():
            raise ValueError('Unexpected trick filename')
        x,y=map(int,p.get('ImageAnchor').split(','))
        dest=res/pet/'OriginalPlay'/filename
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(pack/pet/filename,dest)
        frames.append(dict(file='OriginalPlay/'+filename,ticks=int(p.get('Duration')),x=x,y=y,speed=0))
    assert frames
    return frames
def berry_image(angle):
    k=4
    im=Image.new('RGBA',(18*k,20*k))
    d=ImageDraw.Draw(im)
    def xy(points):return [tuple(round(k*v) for v in pair) for pair in points]
    d.ellipse((3*k,6*k,15*k,18*k), fill='#cd5880', outline='#67344d',width=3)
    d.arc((4*k,7*k,14*k,17*k),10,103,fill='#ac3969',width=5)
    d.ellipse((5*k,8*k,7*k,10*k),fill='#ffd5db')
    d.polygon(xy([(9,7),(4,5),(3,3),(7,3),(10,5),(12,2),(15,2),(13,6)]),fill='#658652',outline='#506747',width=2)
    return im.rotate(angle,Image.Resampling.BICUBIC).resize((18,20),Image.Resampling.LANCZOS)
def floating_berry(pet,frames):
    # Each segment retains its complete source hold while the berry follows a separate track.
    result=[]; clock=0
    for f in frames:
        remain=f['ticks']
        while remain:
            ticks=min(2,remain)
            rise=max(0,min(1,(clock-6)/23,(60-clock)/22))
            rise=rise*rise*(3-2*rise)
            x=-96+round(8*rise+4*math.sin(clock*.14)*rise)
            y=-1+round(66*rise+2*math.sin(clock*.26)*rise)
            tilt=round(24*math.sin(clock*.15)*rise/4)*4
            icon=f'OriginalPlay/Berry{tilt}.png'
            berry_image(tilt).save(res/pet/icon)
            result.append(dict(f,ticks=ticks,prop=dict(file=icon,x=x,y=y)))
            clock+=ticks;remain-=ticks
    return result
for pet,actions in catalog.items():
    species=pet.split('_')[0]
    if species not in ['Eevee','Sylveon','Espeon','Umbreon']:continue
    if species=='Eevee':
        trick=poses(pet,'WaveAtCameraAction')
    elif species=='Sylveon':
        trick=poses(pet,'JumpFrontToBackAction')+poses(pet,'ButtTailWag')[:6]+poses(pet,'JumpBackToFrontAction')
    elif species=='Espeon':
        trick=floating_berry(pet,poses(pet,'SitAndSpinHeadAction'))
    else:
        trick=poses(pet,'SitAndSpinHeadAction')
    for p in trick:
        assert (res/pet/p['file']).read_bytes()==(pack/pet/Path(p['file']).name).read_bytes()
    actions['Play']=trick
(res/'Pets.plist').write_bytes(plistlib.dumps(catalog,fmt=plistlib.FMT_BINARY))

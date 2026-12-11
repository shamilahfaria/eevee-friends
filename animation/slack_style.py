from pathlib import Path
from PIL import Image,ImageSequence
import plistlib
res=Path('outputs/Eevee Friends.app/Contents/Resources')
icons=Path('work/pixel-icons')
original=plistlib.loads((res/'Pets.plist').read_bytes())
assets=Path('work/poke')
numbers=dict(Eevee=133,Vaporeon=134,Jolteon=135,Flareon=136,Espeon=196,Umbreon=197,Leafeon=470,Glaceon=471,Sylveon=700)
catalog={}
for pet in original:
    if pet.endswith('ShinyGold'):
        catalog[pet]={key:value for key,value in original[pet].items() if key != 'Play'}
        continue
    name=pet.split('_')[0]
    number=numbers[name]
    shiny=pet.endswith('_Shiny')
    form='shiny' if shiny else 'normal'
    idle=Image.open(assets/f'{number}-shiny.png' if shiny else icons/(name.lower()+'.png')).convert('RGBA')
    dest=res/pet/'Slack'
    dest.mkdir(exist_ok=True)
    def save(im,box,filename,ticks):
        crop=im.crop(box)
        ratio=100/max(crop.size)
        size=tuple(max(1,round(n*ratio)) for n in crop.size)
        crop.resize(size,Image.Resampling.NEAREST).save(dest/filename)
        return dict(file='Slack/'+filename,ticks=ticks,speed=0,x=size[0]//2,y=size[1])
    stand=save(idle,idle.getbbox(),'idle.png',20)
    gif=assets/f'{number}-{form}.gif'
    if number!=700:
        g=Image.open(gif)
        frames=[(f.convert('RGBA'),max(1,round(f.info.get('duration',100)/40))) for f in ImageSequence.Iterator(g)]
        boxes=[f.getbbox() for f,t in frames]
        box=(min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
        walk=[save(f,box,f'{i}.png',t) for i,(f,t) in enumerate(frames)]
    else:
        walk=[dict(stand,y=stand['y']+dy,ticks=3) for dy in (0,2,3,2)]
    catalog[pet]=dict(Stand=[stand],Sit=[stand],Walk=[dict(p,speed=2) for p in walk],Run=[dict(p,speed=4,ticks=max(1,p['ticks']//2)) for p in walk])
(res/'Slack.plist').write_bytes(plistlib.dumps(catalog,fmt=plistlib.FMT_BINARY))
(res/'Slack sprite credits.txt').write_text('Pokémon sprite art via https://github.com/PokeAPI/sprites\nRegular portraits reused from the local Slackmoji collection. Animation frames extracted from the Black and White animated sprite set; Sylveon uses the portrait with a small hop.\n')

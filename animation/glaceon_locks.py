"""Add two independent follow-through curves to the approved Glaceon desktop poses."""
import math
import plistlib
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageChops
import family_animate as family
import special_glaceon as snow

res=Path('outputs/Eevee Friends.app/Contents/Resources')
release=Path('work/hair-release')
qa=Path('work/hair-qa')
register_original=family.register
catalog=plistlib.loads((res/'Pets.plist').read_bytes())

# Trace only the two hanging lappets from the regular/shiny portraits. The
# short length nearest the helmet stays fixed and covers the articulated joint.
farpoly=[(119,198),(120,207),(117,215),(102,224),(91,238),(56,279),(19,299),(12,277),(43,229),(77,210)]
nearpoly=[(179,207),(190,205),(186,228),(183,246),(177,266),(169,285),(164,298),(151,311),(145,317),(99,326),(94,307),(104,279),(131,263),(149,255),(157,250),(165,240),(174,226),(179,216)]
# The original head extraction included a strip of torso behind the near lock.
# It is replaced by the actual underlying torso when the lock swings aside.
neckstrip=[(188,208),(208,201),(209,259),(180,303),(164,312),(149,312),(165,296),(169,284),(177,265),(183,246),(187,226)]

def polygon(shape):
    m=Image.new('L',(475,475))
    ImageDraw.Draw(m).polygon(shape,fill=255)
    return m
far_mask=polygon(farpoly);near_mask=polygon(nearpoly);strip_mask=polygon(neckstrip)
def remove_alpha(im,mask):
    im=im.copy();im.putalpha(ImageChops.subtract(im.getchannel('A'),mask))
    return im
def cut(im,mask):
    im=im.copy();im.putalpha(ImageChops.multiply(im.getchannel('A'),mask))
    return im

def anchored_register(dst,im,at,root,w,angle,ref_box):
    # Keep the same quantization and skull registration as the shipped head.
    scale=w/(ref_box[2]-ref_box[0])
    h=round((ref_box[3]-ref_box[1])*scale)
    p=max(h,w)+10
    tile=Image.new('RGBA',(p*2,p*2))
    # Hair art uses its own expanded crop; face and ears are registered exactly
    # as in the original renderer via the fixed original crop.
    ox=(root[0]-ref_box[0])*scale
    oy=(root[1]-ref_box[1])*scale
    part=im.crop(ref_box).resize((w,h),Image.Resampling.LANCZOS)
    tile.alpha_composite(part,(int(p-ox),int(p-oy)))
    if angle:tile=tile.rotate(angle,Image.Resampling.BICUBIC,center=(p,p))
    dst.alpha_composite(tile,(round(at[0]-p),round(at[1]-p)))

# Independent inverse angle fields around each temple. Radius is invariant
# under a planar rotation, so the inverse has no holes even at fast reversal.
# The near and far terminal diamonds pass through the same rotation as rigid
# shapes; flexibility is confined to their thin connecting length.
def bent_layer(img,mask,pivot,region,start,flex,mid,tip):
    lx,ty,rx,by=region
    pad=64
    arr=np.asarray(cut(img,mask).convert('RGBa'),dtype=float)
    yy,xx=np.mgrid[ty:by,lx:rx]
    dx=xx-pivot[0];dy=yy-pivot[1]
    r=np.hypot(dx,dy)
    def ease(v):
        v=np.clip(v,0,1)
        return v*v*(3-2*v)
    joints=np.radians(mid*ease((r-start)/(flex-start))+(tip-mid)*ease((r-flex*.62)/(flex*.67)))
    c=np.cos(joints);s=np.sin(joints)
    sx=np.clip(pivot[0]+dx*c+dy*s,0,473.99)
    sy=np.clip(pivot[1]-dx*s+dy*c,0,473.99)
    x=sx.astype(int);y=sy.astype(int)
    u=(sx-x)[...,None];v=(sy-y)[...,None]
    gc=(1-u)*(1-v)*arr[y,x]+u*(1-v)*arr[y,x+1]+u*v*arr[y+1,x+1]+(1-u)*v*arr[y+1,x]
    rgba=Image.fromarray(gc.round().astype('uint8'),'RGBa').convert('RGBA')
    tile=Image.new('RGBA',(475+2*pad,475+2*pad))
    tile.alpha_composite(rgba,(lx+pad,ty+pad))
    return tile

def curved_register(dst,im,at,root,w,angle):
    if root != family.specs['Glaceon']['neck']:
        return register_original(dst,im,at,root,w,angle)
    box=im.getbbox()
    clean=remove_alpha(im,ImageChops.lighter(ImageChops.lighter(far_mask,near_mask),strip_mask))
    angle_far,angle_near=curve_values
    far=bent_layer(im,far_mask,(117,204),(-50,156,154,341),7,76,*angle_far)
    near=bent_layer(im,near_mask,(185,207),(52,174,258,377),12,72,*angle_near)
    # Use the identical scale on both separate enlarged lock layers. Premultiplied
    # filtering preserves the fresh transparent edge of a lifted ribbon.
    def add_lock(image):
        scale=w/(box[2]-box[0]);h=round((box[3]-box[1])*scale);p=max(w,h)+10
        tile=Image.new('RGBA',(2*p,2*p))
        ox=(root[0]-box[0])*scale;oy=(root[1]-box[1])*scale
        l=int(p-ox);t=int(p-oy)
        # Map destination sprite pixels straight to source pixels including the
        # extra border, so a leftward flick can clear the original head bounds.
        sx=(box[2]-box[0])/w;sy=(box[3]-box[1])/h
        ss=3
        co=(sx/ss,0,64+box[0]-l*sx,0,sy/ss,64+box[1]-t*sy)
        large=image.transform((tile.width*ss,tile.height*ss),Image.Transform.AFFINE,co,Image.Resampling.BICUBIC)
        tile=large.resize(tile.size,Image.Resampling.LANCZOS)
        if angle:tile=tile.rotate(angle,Image.Resampling.BICUBIC,center=(p,p))
        dst.alpha_composite(tile,(round(at[0]-p),round(at[1]-p)))
    add_lock(far)
    anchored_register(dst,clean,at,root,w,angle,box)
    add_lock(near)

def values(action,elapsed,period):
    fraction=elapsed/period
    phase=fraction*2*math.pi
    # Each tip settles later than the thinner segment half way down. Both are
    # delayed from the pose change. Different lag on the far side keeps the
    # two from acting like rigid matching windshield wipers.
    waves={'Walk':(24,0.6), 'Run':(32,.3), 'Stand':(9,1.2),'Sit':(8,.8),'Stretch':(15,.2),'Play':(13,.2)}
    amp,offset=waves[action]
    if action=='Play':
        pulse=math.exp(-((fraction-.31)/.16)**2)*math.sin((fraction-.20)*23)
        recoil=math.exp(-((fraction-.83)/.13)**2)*math.sin((fraction-.76)*28)
        phase=phase*1.4+offset
        near=(12*math.sin(phase)+12*pulse+5*recoil,16*math.sin(phase-.75)+14*pulse+8*recoil)
        far=(-10*math.sin(phase+.4)-9*pulse,-13*math.sin(phase-.62)-9*pulse-5*recoil)
    else:
        near=(amp*.61*math.sin(phase+offset),amp*math.sin(phase+offset-.75))
        far=(-amp*.61*math.sin(phase+offset+.65),-amp*.91*math.sin(phase+offset-.15))
    if action=='Run':
        # As the lowered chest passes over the support paw, the near diamond
        # brushes the floor; its tip sweeps forward and releases on lift-off.
        rebound=np.interp(fraction, np.arange(19)/18,
                          [0,0,0,0,0,0,0,0,0,0,2,7,22,32,37,24,11,3,0])
        near=(near[0]+.57*rebound,near[1]+rebound)
    return far,near

def body(act,shiny,i):
    return family.paint('Glaceon',shiny,'Play' if act=='Stretch' else act,i) if act!='Play' else snow.pose(shiny,i/36)[0]

def save_pet(shiny):
    name='Glaceon'+('_Shiny' if shiny else '')
    folder=release/name
    (folder/'Hair').mkdir(parents=True,exist_ok=True)
    actions={}
    stats={}
    for act,original in catalog[name].items():
        rendered=[]
        period=sum(row['ticks'] for row in original)
        elapsed=0
        proof=[]
        for i,row in enumerate(original):
            # Read the actual installed pose; its original effects and all pixels
            # outside the changed hair are authoritative.
            frozen=Image.open(res/name/row['file']).convert('RGBA')
            basis=body(act,shiny,i)
            # Reapply live-only overlays (the snow crystal/icy breath). In the
            # rare overlap, the existing effect stays exactly registered.
            B=np.array(basis);F=np.array(frozen)
            if act!='Play':
                assert np.array_equal(B,F),(name,act,i,'Shimeji pose drift')
            ticks=row['ticks']
            parts_count=max(1,math.ceil(ticks/({'Walk':2,'Run':1,'Play':3,'Stand':4,'Sit':4,'Stretch':3}[act])))
            for j in range(parts_count):
                start=j*ticks//parts_count
                end=(j+1)*ticks//parts_count
                global curve_values
                curve_values=values(act,elapsed+start,period)
                family.register=snow.register=curved_register
                try: new=np.array(body(act,shiny,i))
                finally: family.register=snow.register=register_original
                final=F.copy()
                changed=np.any(new!=B,axis=2)
                final[changed]=new[changed]
                if act=='Play':
                    # For effects crossing the hair decode the overlay from the
                    # same generator as the live pose so there is no afterimage.
                    t=i/36
                    if .19<t<.98:
                        if changed.any():
                            _,nose=snow.pose(shiny,t)
                            def coord(ax):
                                return snow.interpolate([(.19,nose[ax]-[1,2][ax]),(.30,[53,81][ax]),(.43,[47,55][ax]),(.55,[60,45][ax]),(.64,[78,51][ax]),(.71,[69,65][ax]),(.78,[66,75][ax]),(.852,nose[ax]-[1.8,3.2][ax])],t)
                            r=snow.interpolate([(.19,0),(.24,2.4),(.36,6.6),(.5,7),(.74,5.5),(.85,4.4),(.93,3.9),(.98,0)],t)
                            ang=snow.interpolate([(.19,-25),(.42,32),(.59,92),(.72,153),(.85,187),(.99,187)],t)
                            op=round(snow.interpolate([(.19,0),(.23,255),(.94,255),(.98,0)],t))
                            fx=snow.crystal_layer([coord(0),coord(1)],r,ang,op,nose if t<.32 else None,t)
                            compare=Image.alpha_composite(basis,fx)
                            assert np.array_equal(np.asarray(compare),F)
                            newfx=np.asarray(Image.alpha_composite(Image.fromarray(new),fx))
                            final[changed]=newfx[changed]
                pic=Image.fromarray(final)
                file=f'Hair/{act}{len(rendered):03}.png'
                pic.save(folder/file)
                rendered.append({**row,'file':file,'ticks':end-start})
                proof.append((pic,row['speed'],end-start))
            elapsed+=ticks
        assert sum(r['ticks'] for r in rendered)==period
        actions[act]=rendered
        if not shiny:stats[act]=proof
    (folder/'actions.plist').write_bytes(plistlib.dumps(actions,fmt=plistlib.FMT_BINARY))
    if not shiny:proofs(stats)
    print(name,{a:len(s) for a,s in actions.items()})

def proofs(stats):
    for a in ('Walk','Run','Stretch','Play','Sit','Stand'):
        seq=stats[a];grid=Image.new('RGB',(4*226,2*160),'#e7e5df')
        gif=[]
        for j,(pic,speed,ticks) in enumerate(seq):
            bg=Image.new('RGB',pic.size,'#e7e5df');bg.paste(pic,mask=pic.getchannel('A'));gif.append(bg)
        for j in range(8):
            grid.paste(gif[round(j*(len(gif)-1)/7)],(j%4*226,j//4*160))
        grid.save(qa/f'glaceon-{a}.png')
        gif[0].save(qa/f'glaceon-{a}.gif',save_all=True,append_images=gif[1:],duration=[40*q[2] for q in seq],loop=0,disposal=2)

if __name__=='__main__':
    for shiny in [False,True]:save_pet(shiny)

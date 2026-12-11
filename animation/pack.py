from pathlib import Path
import plistlib, shutil, xml.etree.ElementTree as ET
root=Path('pack')
app=Path('outputs/Eevee Friends.app/Contents')
resources=app/'Resources'
(app/'MacOS').mkdir(parents=True,exist_ok=True)
resources.mkdir(exist_ok=True)
catalog={}
for d in sorted((root/'img').iterdir()):
    if not d.is_dir() or d.is_symlink(): continue
    if d.name.split('_')[0] not in ('Eevee','Espeon','Sylveon','Umbreon') or d.name=='Eevee_Egg': continue
    actions={}
    dest=resources/d.name
    dest.mkdir(exist_ok=True)
    for action in ET.parse(d/'conf/actions.xml').findall('.//{*}Action'):
        name=action.get('Name')
        if name not in ('Walk','Run','Stand','Sit','EvolvedAction'): continue
        poses=[]
        for p in action.find('{*}Animation').findall('{*}Pose'):
            file=p.get('Image').lstrip('/')
            if Path(file).name != file or not file.endswith('.png') or (d/file).is_symlink():
                raise ValueError('Unexpected sprite filename')
            shutil.copyfile(d/file,dest/file)
            x,y=map(int,p.get('ImageAnchor').split(','))
            poses.append(dict(file=file,x=x,y=y,ticks=int(p.get('Duration')),speed=abs(int(p.get('Velocity').split(',')[0]))))
        assert poses
        actions[name]=poses
    assert {'Sit','Run','Walk','Stand'} <= actions.keys()
    catalog[d.name]=actions
(resources/'Pets.plist').write_bytes(plistlib.dumps(catalog))
for f in ['cachoteam_readme.txt','licence.txt']: shutil.copyfile(root/f,resources/f)
(app/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleExecutable='EeveeFriends',CFBundleIdentifier='local.eeveefriends.desktop',CFBundleName='Eevee Friends',CFBundlePackageType='APPL',CFBundleVersion='1',CFBundleShortVersionString='1.0',LSUIElement=True,LSMinimumSystemVersion='12.0')))
print(list(catalog))

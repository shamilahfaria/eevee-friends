"""Build the Mac player locally from an extracted pack and optional portrait art."""
import argparse
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('pack', type=Path, help='Extracted Evolvable Eevee Shimeji folder')
parser.add_argument('--art-dir', type=Path, help='Additional local artwork (see ARTWORK.md)')
parser.add_argument('--output', type=Path, default=Path('build/Eevee Friends.app'))
options = parser.parse_args()
pack = options.pack.resolve()
art = options.art_dir.resolve() if options.art_dir else None
output = options.output.resolve()
if not (pack/'img/Eevee_Female/conf/actions.xml').is_file():
    parser.error('Select the extracted pack folder containing img/Eevee_Female.')
if output.exists():
    parser.error('The output already exists. Choose a new --output path.')
output.parent.mkdir(parents=True, exist_ok=True)

def run(script):
    subprocess.run([sys.executable, ROOT/'animation'/f'{script}.py'], check=True)

def merge(resources, tree, manifest, preserve_stretch=False):
    path = resources/'Pets.plist'
    catalog = plistlib.loads(path.read_bytes())
    for pet, actions in manifest.items():
        dest = catalog.setdefault(pet, {})
        if preserve_stretch and 'Play' in dest:
            dest['Stretch'] = dest['Play']
        for frames in actions.values():
            for pose in frames:
                filename = pose['file']
                target = resources/pet/filename
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(tree/pet/filename, target)
        dest.update(actions)
    path.write_bytes(plistlib.dumps(catalog, fmt=plistlib.FMT_BINARY))

with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
    os.chdir(tmp)
    Path('pack').symlink_to(pack, target_is_directory=True)
    run('pack')
    app = Path('outputs/Eevee Friends.app')
    resources = app/'Contents/Resources'
    run('original_plays')
    if art:
        for sub in ('es-actions','hair-qa','specials/Glaceon/Special','specials/Glaceon_Shiny/Special'):
            (Path('work')/sub).mkdir(parents=True,exist_ok=True)
        for name in ('family-src','leafeon-art.png','leafeon-shiny-art.png'):
            if not (art/name).exists(): parser.error(f'Missing local artwork: {art/name}')
            (Path('work')/name).symlink_to(art/name)
        for script in ('gait_final','es_run','es_sit','es_stretch','install_actions','family_animate'):
            run(script)
        family = Path('work/family-output')
        merge(resources, family, plistlib.loads((family/'Family.plist').read_bytes()))
        for script in ('jolteon_special','flareon_special','family_vaporeon','special_glaceon'):
            run(script)
        for tree in ('specials','hair-release'):
            if tree == 'hair-release': run('glaceon_locks')
            folder = Path('work')/tree
            manifests = {p.parent.name: plistlib.loads(p.read_bytes()) for p in folder.glob('*/actions.plist')}
            merge(resources, folder, manifests, preserve_stretch=tree=='specials')
        if (art/'pixel-icons').is_dir() and (art/'poke').is_dir():
            for name in ('pixel-icons','poke'): (Path('work')/name).symlink_to(art/name)
            run('slack_style')
    subprocess.run(['swiftc','-O',ROOT/'Sources/main.swift',ROOT/'Sources/Pack.swift','-o',app/'Contents/MacOS/EeveeFriends'],check=True)
    subprocess.run(['codesign','--force','--sign','-',app],check=True)
    subprocess.run([app/'Contents/MacOS/EeveeFriends','--check'],check=True)
    app.rename(output)
    os.chdir(ROOT)
print(output)

"""Build the iron-basin dash crystals (general skin IronBasinRefill) from the Nano Banana sheets.

usage: build_refill.py <results dir> [<mod root> [<preview.png>]]      (default mod root: mod)

Sheets from docs/refill_kit/plan.json (tools/make_refill_kit.py). The idle frames are read back to
pixels (tools/snap_sheets.py) with one palette, at the guide's own frame size and place. The
flash frames (white glints) are vanilla copies; outline.png (shown while the crystal respawns) is
traced from our idle00 silhouette in white, like vanilla's.
Writes <mod>/Graphics/Atlases/Gameplay/IronBasin/{refill,refillTwo}/ and
<mod>/Graphics/IronBasin/xml/Sprites.xml (SMH+'s refill/refillTwo ids, root path changed).
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snap_sheets as snap  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAN = os.path.join(ROOT, 'vanilla', 'objects')
OUT = 'IronBasin'
XML = '''<?xml version="1.0" encoding="utf-8" ?>
<Sprites>
  <refill path="IronBasin/refill/" start="idle">
    <Justify x="0.5" y="0.5"/>
    <Loop id="idle" path="idle" delay="0.1"/>
    <Anim id="flash" path="flash" delay="0.05"/>
    <Loop id="oneuse_idle" path="idle" delay="0.1"/>
  </refill>

  <refillTwo path="IronBasin/refillTwo/" copy="refill"/>
</Sprites>
'''


def outline(fr):
    m = fr[..., 3] > 0
    ring = snap.grow(m, np.logical_or) & ~m
    out = np.zeros_like(fr)
    out[ring] = (255, 255, 255, 255)
    return out


def main():
    res = sys.argv[1]
    mod = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'mod')
    preview = sys.argv[3] if len(sys.argv) > 3 else None
    plan = json.load(open(os.path.join(ROOT, 'docs', 'refill_kit', 'plan.json')))
    raw, folder_of = {}, {}
    for sh in plan['sheets']:
        a = np.array(Image.open(os.path.join(res, sh['sheet'] + '.png')).convert('RGB'))
        w, h = sh['size']
        for name, c in zip(sh['frames'], snap.cells(a, len(sh['frames']), w, h)):
            key = sh['folder'] + '/' + name
            raw[key] = snap.frame(a, c, w, h)
            folder_of[key] = sh['folder']
    # The second refillTwo sheet came back darker and smaller than the first; its frames are the
    # rest between shines anyway, so reuse the first sheet's resting frame (idle01) for them.
    for i in range(7, 13):
        raw.pop('refillTwo/idle%02d' % i, None)
    frames = snap.quantise(raw, 16, keep=[(255, 255, 255)])
    for i in range(7, 13):
        frames['refillTwo/idle%02d' % i] = frames['refillTwo/idle01']
    for folder in ('refill', 'refillTwo'):
        d = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', OUT, folder)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        for f in os.listdir(os.path.join(VAN, folder)):
            if f.startswith('flash'):
                shutil.copy(os.path.join(VAN, folder, f), os.path.join(d, f))
    for key, fr in frames.items():
        folder, name = key.split('/')
        Image.fromarray(fr).save(os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', OUT, folder, name + '.png'))
    for folder in ('refill', 'refillTwo'):
        d = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', OUT, folder)
        Image.fromarray(outline(np.asarray(Image.open(os.path.join(d, 'idle00.png')).convert('RGBA')))).save(
            os.path.join(d, 'outline.png'))
    xd = os.path.join(mod, 'Graphics', OUT, 'xml')
    os.makedirs(xd, exist_ok=True)
    open(os.path.join(xd, 'Sprites.xml'), 'w').write(XML)
    print(len(frames), 'idle frames, flash copied, outlines traced')
    if preview:
        Z = 8
        rows = []
        for folder in ('refill', 'refillTwo'):
            d = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', OUT, folder)
            rows.append([Image.open(os.path.join(d, f)).convert('RGBA') for f in sorted(os.listdir(d))])
        s = Image.new('RGBA', (max(len(r) for r in rows) * 18 * Z, len(rows) * 18 * Z), (60, 70, 90, 255))
        for y, r in enumerate(rows):
            for x, im in enumerate(r):
                s.alpha_composite(im.resize((16 * Z, 16 * Z), Image.NEAREST), (x * 18 * Z, y * 18 * Z))
        s.save(preview)


if __name__ == '__main__':
    main()

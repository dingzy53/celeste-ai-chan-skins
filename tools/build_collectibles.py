"""Build the rice-bowl collectibles (general skin RiceBowlBerries) from the Nano Banana sheets.

usage: build_collectibles.py <vanilla dir> <results dir> <mod root> [<preview.png>]

<results>/<sheet>.png are the downloads for the sheets in docs/collectibles_kit/plan.json
(tools/make_collectibles_kit.py). Each frame is read back to pixels (tools/snap_sheets.py), all
frames share one palette, and they are written to
  <mod>/Graphics/Atlases/Gameplay/RiceBowl/strawberry/{normal00-11,wings00-09,seed00-01}.png
The golden, ghost and golden-ghost bowls are recoloured from those by lightness (mechanical, the
way vanilla's ghost berry is a recolour); the white flash frames stay as drawn.
<mod>/Graphics/RiceBowl/xml/Sprites.xml copies the vanilla blocks. The score pop-ups (normal12-61,
wow/) are not redrawn: those anims keep pointing at the vanilla textures, so the blocks use an
empty root path and full anim paths.
"""
import json, os, re, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snap_sheets as snap  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, 'docs', 'collectibles_kit', 'plan.json')
OUT = 'RiceBowl'
IDLE_FROM = 'normal00'   # the cleanest idle cell of the approved sheet (None: use each cell)
FLASH = {'normal07', 'normal08', 'normal10', 'normal11', 'wings09', 'seed01'}
hexs = lambda *c: [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in c]
RAMPS = {   # dark -> light, the vanilla variants' own colours
    'goldberry': hexs('755716', '8a760f', 'dec02a', 'ffee42', 'fff7b8'),
    'ghostberry': hexs('563375', '6569b4', '8290c6', '94ccd1', 'c2f7ff'),
    'ghostgoldberry': hexs('563375', '6569b4', '818fc5', '94ccd1', '61f9ff'),
}
# vanilla Sprites.xml id -> (vanilla folder, our folder)
IDS = {'strawberry': 'strawberry', 'goldberry': 'goldberry', 'ghostberry': 'ghostberry',
       'goldghostberry': 'ghostgoldberry', 'strawberrySeed': 'strawberry', 'ghostberrySeed': 'ghostberry',
       'goldberrySeed': 'goldberry'}


def recolour(a, ramp):
    out = a.copy()
    m = a[..., 3] > 0
    lum = a[..., :3].astype(float) @ [0.299, 0.587, 0.114]
    edges = [70, 120, 165, 210]
    idx = np.digitize(lum, edges)
    keep = lum < 45                                   # outline stays
    sel = m & ~keep
    out[sel, :3] = np.array(ramp)[idx[sel]]
    return out


def xml(vanilla_xml):
    src = open(vanilla_xml, encoding='utf-8-sig').read()
    blocks = []
    for sid, folder in IDS.items():
        b = re.search(rf'^\s*<{sid} path="collectables/[^"]*/"[^>]*>.*?</{sid}>', src, re.M | re.S).group(0)
        root = re.search(r'path="(collectables/[^"]*/)"', b).group(1)
        b = b.replace(f'path="{root}"', 'path=""', 1)

        def anim(m):
            p = m.group(1)
            ours = not (p.startswith('wow/') or re.match(r'fade', m.group(0).split('id="')[1]))
            return m.group(0).replace(f'path="{p}"', f'path="{OUT}/{folder}/{p}"' if ours else f'path="{root}{p}"')
        b = re.sub(r'<(?:Loop|Anim)[^>]*?path="([^"]*)"[^>]*/>', anim, b)
        blocks.append(b.strip())
    return '<?xml version="1.0" encoding="utf-8" ?>\n<Sprites>\n  ' + '\n\n  '.join(blocks) + '\n</Sprites>\n'


def main():
    vanilla, res, mod = sys.argv[1:4]
    preview = sys.argv[4] if len(sys.argv) > 4 else None
    sprites = xml(os.path.join(vanilla, 'Sprites.xml'))
    with open(PLAN) as f:
        plan = json.load(f)
    raw = {}
    for sh in plan['sheets']:
        a = np.array(Image.open(os.path.join(res, sh['sheet'] + '.png')).convert('RGB'))
        w, h = sh['size']
        for name, c in zip(sh['frames'], snap.cells(a, len(sh['frames']), w, h)):
            raw[name] = snap.frame(a, c, w, h)
    frames = snap.quantise(raw, 16, keep=[(255, 255, 255)])
    if IDLE_FROM:   # vanilla idle 0-6 differ only in a small shine; one clean frame avoids flicker
        for i in range(7):
            frames[f'normal{i:02d}'] = frames[IDLE_FROM]
    base = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', OUT)
    written = {}
    for name, fr in frames.items():
        for folder, ramp in [('strawberry', None)] + list(RAMPS.items()):
            n = name if folder == 'strawberry' or not name.startswith('normal') else 'idle' + name[6:]
            img = fr if ramp is None or name in FLASH else recolour(fr, ramp)
            d = os.path.join(base, folder)
            os.makedirs(d, exist_ok=True)
            Image.fromarray(img).save(os.path.join(d, n + '.png'))
            written.setdefault(folder, []).append(n)
    xd = os.path.join(mod, 'Graphics', OUT, 'xml')
    os.makedirs(xd, exist_ok=True)
    with open(os.path.join(xd, 'Sprites.xml'), 'w', encoding='utf-8') as f:
        f.write(sprites)
    print({k: len(v) for k, v in written.items()})
    if preview:
        Zp = 6
        rows = sorted(written)
        cols = max(len(v) for v in written.values())
        sheet = Image.new('RGBA', (cols * 42 * Zp, len(rows) * 26 * Zp), (40, 40, 56, 255))
        for y, folder in enumerate(rows):
            for x, n in enumerate(sorted(written[folder])):
                im = Image.open(os.path.join(base, folder, n + '.png')).convert('RGBA')
                sheet.alpha_composite(im.resize((im.width * Zp, im.height * Zp), Image.NEAREST), (x * 42 * Zp, y * 26 * Zp))
        sheet.save(preview)


if __name__ == '__main__':
    main()

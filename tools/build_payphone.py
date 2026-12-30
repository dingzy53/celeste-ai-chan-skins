"""Build DeepSeek-chan's Chapter 2 payphone cutscene sprite from the Nano Banana sheets.

usage: build_payphone.py <vanilla payphone dir> <mod root> <results dir> [<results dir> ...] [--preview FILE]
    the first results dir that has a sheet wins (put picked re-rolls first)

The sheets are those of docs/payphone_kit/plan.json (tools/make_payphone_kit.py). Each frame is
read back to pixels (tools/snap_sheets.py), all share one palette (plus the vanilla lamp post and
phone colours), and is pasted over the vanilla frame at its crop box: her new pixels replace the
box, vanilla pixels outside her stay, and Madeline's leftover pixels in the box are cleared.
Frames without her (the monster alone) and repeats are vanilla or copies. Writes
  <mod>/Graphics/Atlases/Gameplay/DeepSeekChan/payphone/phone*.png
and the vanilla payphone block, path= changed, into <mod>/Graphics/DeepSeekChan/xml/Sprites.xml
(applied with the DeepSeek-chan player skin). Her pixels alone go to build/payphone_girl/.
"""
import json, os, re, shutil, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_output import frame_output  # noqa: E402
import snap_sheets as snap  # noqa: E402
from make_payphone_kit import MAD  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, 'docs', 'payphone_kit')
OUT = 'DeepSeekChan/payphone'
GIRL = os.path.join(ROOT, 'build', 'payphone_girl')   # her pixels alone, per frame (tools/build_payphone_monster.py)
# vanilla colours that must survive quantising: outline, white, lamp post, phone, snow shade
KEEP = ['000000', 'ffffff', '663931', '45283c', '696a6a', '9badb7', '222034', 'cbdbfc']
hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def guide_cells(a, n, w, h):
    """cell rectangles from the guide's own layout (make_boss_kit.sheet) scaled to the result; for
    sheets where snap.cells loses a cell to the dark lamp post along its edge"""
    from make_boss_kit import COLS, LH, Z
    cols = min(COLS, n)
    rows = -(-n // cols)
    gw, gh = max(cols * (w * Z + 16) + 16, 1100), rows * (h * Z + LH + 16) + 60
    sx, sy = a.shape[1] / gw, a.shape[0] / gh
    out = []
    for k in range(n):
        r, c = divmod(k, cols)
        x, y = 16 + c * (w * Z + 16), 60 + r * (h * Z + LH + 16) + LH
        out.append((round(x * sx), round(y * sy), round((x + w * Z) * sx), round((y + h * Z) * sy)))
    return out


def main():
    args = sys.argv[1:]
    preview = None
    if '--preview' in args:
        i = args.index('--preview'); preview = args[i + 1]; del args[i:i + 2]
    van, mod, *res_dirs = args
    plan = json.load(open(os.path.join(KIT, 'plan.json')))
    find = lambda s: next((p for d in res_dirs for p in [os.path.join(d, s + '.png')] if os.path.exists(p)), None)
    missing = [s['sheet'] for s in plan['sheets'] if not find(s['sheet'])]
    if missing:
        raise SystemExit(f'{len(missing)} sheets missing (first: {missing[0]})')
    raw, box_of = {}, {}
    for sh in plan['sheets']:
        a = np.array(Image.open(find(sh['sheet'])).convert('RGB'))
        x0, y0, x1, y1 = sh['box']
        try:
            cs = snap.cells(a, len(sh['frames']), x1 - x0, y1 - y0)
        except SystemExit as e:
            print(sh['sheet'], e, '- using the guide layout')
            cs = guide_cells(a, len(sh['frames']), x1 - x0, y1 - y0)
        for name, c in zip(sh['frames'], cs):
            raw[name] = snap.frame(a, c, x1 - x0, y1 - y0)
            box_of[name] = sh['box']
    frames = snap.quantise(raw, 20, keep=[hexrgb(h) for h in KEEP])
    dst = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', OUT)
    with frame_output(dst) as stage, frame_output(GIRL) as girl:
        generate(stage, girl, van, mod, plan, frames, box_of, preview)


def generate(dst, girl, van, mod, plan, frames, box_of, preview):
    W, H = plan['size']
    mad = np.array([hexrgb(h) for h in MAD])
    for f in sorted(os.listdir(van)):
        if f.startswith('phone') and f.endswith('.png'):
            Image.open(os.path.join(van, f)).save(os.path.join(dst, f))   # frames without her stay vanilla
    low = []
    for name, fr in frames.items():
        v = np.array(Image.open(os.path.join(van, name + '.png')).convert('RGBA'))
        x0, y0, x1, y1 = box_of[name]
        vb = np.zeros_like(v)
        vb[y0:y1, x0:x1] = v[y0:y1, x0:x1]
        placed, (score, _, _) = snap.place(fr, box_of[name], vb, (W, H))
        if score < .35:
            low.append(f'{name}:{score:.2f}')
        out = v.copy()
        region = np.zeros((H, W), bool)
        region[y0:y1, x0:x1] = True
        is_mad = (np.abs(v[..., None, :3].astype(int) - mad[None, None]).max(-1) == 0).any(-1) & (v[..., 3] > 0)
        out[region & is_mad] = 0
        new = placed[..., 3] > 0
        out[new] = placed[new]
        Image.fromarray(out).save(os.path.join(dst, name + '.png'))
        Image.fromarray(placed).save(os.path.join(girl, name + '.png'))
    for name, first in plan['repeats'].items():
        # same girl over a different background: paste her pixels from the first frame's result
        v = np.array(Image.open(os.path.join(van, name + '.png')).convert('RGBA'))
        vf = np.array(Image.open(os.path.join(van, first + '.png')).convert('RGBA'))
        nf = np.array(Image.open(os.path.join(dst, first + '.png')).convert('RGBA'))
        changed = (nf != vf).any(-1)
        out = v.copy()
        out[changed] = nf[changed]
        Image.fromarray(out).save(os.path.join(dst, name + '.png'))
        shutil.copy(os.path.join(girl, first + '.png'), os.path.join(girl, name + '.png'))
    src = open(os.path.join(ROOT, 'vanilla', 'Sprites.xml'), encoding='utf-8-sig').read()
    block = re.search(r'^\s*<payphone path="[^"]*"[^>]*>.*?</payphone>', src, re.M | re.S).group(0).strip()
    block = block.replace('path="cutscenes/payphone/"', f'path="{OUT}/"', 1)
    xp = os.path.join(mod, 'Graphics', 'DeepSeekChan', 'xml', 'Sprites.xml')
    xml = open(xp, encoding='utf-8').read()
    xml = re.sub(r'\n  <!-- payphone -->.*?</payphone>\n', '\n', xml, flags=re.S)
    xml = xml.replace('</Sprites>', '  <!-- payphone -->\n  ' + block + '\n</Sprites>')
    open(xp, 'w', encoding='utf-8').write(xml)
    print(len(os.listdir(dst)), 'frames;', len(frames), 'redrawn; low overlap:', low or 'none')
    if preview:
        names = sorted(n for n in os.listdir(dst) if n.startswith('phone'))
        Z, C = 3, 12
        img = Image.new('RGBA', (C * W * Z, -(-len(names) // C) * H * Z), (60, 60, 80, 255))
        for k, f in enumerate(names):
            im = Image.open(os.path.join(dst, f)).convert('RGBA').resize((W * Z, H * Z), Image.NEAREST)
            img.alpha_composite(im, ((k % C) * W * Z, (k // C) * H * Z))
        img.save(preview)


if __name__ == '__main__':
    main()

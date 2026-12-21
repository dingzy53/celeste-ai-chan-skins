"""Build the Chapter 2 payphone monster (the orange mascot) from the Nano Banana sheets.

usage: build_payphone_monster.py <vanilla payphone dir> <mod root> <results dir> [<results dir> ...] [--preview FILE]
    the first results dir that has a sheet wins (put picked re-rolls first)
Run tools/build_payphone.py first: it writes DeepSeek-chan's frames and her pixels alone
(build/payphone_girl/), which this lays back on top.

The sheets are those of docs/payphone_monster_kit/plan.json (tools/make_payphone_monster_kit.py), one
whole 112x80 frame per cell. Each frame is read back to pixels (tools/snap_sheets.py) with no nudge
(the cell is the whole frame), all share one palette plus the vanilla effect colours. Then:
  - the snow along the bottom comes back from vanilla where the result left it empty;
  - around DeepSeek-chan, only the monster's warm colours of the result are kept, and her own
    pixels from build/payphone_girl/ go on top, so she is exactly the approved sprite.
Writes the frames over <mod>/Graphics/Atlases/Gameplay/DeepSeekChan/payphone/phone*.png.
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snap_sheets as snap  # noqa: E402
from build_payphone import OUT, GIRL, guide_cells, hexrgb  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, 'docs', 'payphone_monster_kit')
# outline, white, blue sparks and flash, snow shade: effects that keep their vanilla colours
KEEP = ['000000', 'ffffff', '67bdff', 'cbdbfc', '9badb7']
SNOW = [hexrgb(h) for h in ('ffffff', 'cbdbfc')]


def main():
    args = sys.argv[1:]
    preview = None
    if '--preview' in args:
        i = args.index('--preview'); preview = args[i + 1]; del args[i:i + 2]
    van, mod, *res_dirs = args
    plan = json.load(open(os.path.join(KIT, 'plan.json')))
    W, H = plan['size']
    find = lambda s: next((p for d in res_dirs for p in [os.path.join(d, s + '.png')] if os.path.exists(p)), None)
    missing = [s['sheet'] for s in plan['sheets'] if not find(s['sheet'])]
    if missing:
        raise SystemExit(f'{len(missing)} sheets missing (first: {missing[0]})')
    raw = {}
    for sh in plan['sheets']:
        a = np.array(Image.open(find(sh['sheet'])).convert('RGB'))
        try:
            cs = snap.cells(a, len(sh['frames']), W, H)
        except SystemExit as e:
            print(sh['sheet'], e, '- using the guide layout')
            cs = guide_cells(a, len(sh['frames']), W, H)
        for name, c in zip(sh['frames'], cs):
            raw[name] = snap.frame(a, c, W, H)
    frames = snap.quantise(raw, 28, keep=[hexrgb(h) for h in KEEP])
    dst = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', OUT)
    for name, fr in frames.items():
        out = fr.copy()
        v = np.array(Image.open(os.path.join(van, name + '.png')).convert('RGBA'))
        snow = (v[..., 3] > 0) & np.isin(v[..., :3].astype(int) @ [65536, 256, 1],
                                         [r * 65536 + g * 256 + b for r, g, b in SNOW])
        snow[:H - 8] = False
        fill = snow & (out[..., 3] == 0)
        out[fill] = v[fill]
        gp = os.path.join(GIRL, name + '.png')
        if os.path.exists(gp):
            g = np.array(Image.open(gp).convert('RGBA'))
            ys, xs = np.nonzero(g[..., 3])
            if len(ys):
                y0, y1, x0, x1 = max(ys.min() - 1, 0), ys.max() + 2, max(xs.min() - 1, 0), xs.max() + 2
                sub = out[y0:y1, x0:x1]
                warm = sub[..., 0].astype(int) - sub[..., 2] > 40     # the mascot's orange, brown, red
                sub[~warm] = 0
                on = g[..., 3] > 0
                out[on] = g[on]
        Image.fromarray(out).save(os.path.join(dst, name + '.png'))
    print(len(frames), 'monster frames written to', dst)
    if preview:
        names = [f'phone{i:02d}' for i in range(88)]
        Z, C = 3, 12
        img = Image.new('RGBA', (C * W * Z, -(-len(names) // C) * H * Z), (60, 60, 80, 255))
        for k, f in enumerate(names):
            im = Image.open(os.path.join(dst, f + '.png')).convert('RGBA').resize((W * Z, H * Z), Image.NEAREST)
            img.alpha_composite(im, ((k % C) * W * Z, (k // C) * H * Z))
        img.save(preview)


if __name__ == '__main__':
    main()

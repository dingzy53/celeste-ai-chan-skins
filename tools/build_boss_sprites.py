"""Build Proxy-chan's boss sprite (`badeline_boss`, Chapter 6) from the Nano Banana sheets.

usage: build_boss_sprites.py <vanilla characters dir> <plan.json> <results dir> <mod dir> [preview.png]

  <results>/NN.png   the downloads, one per sheet of docs/boss_kit/sheets (tools/make_boss_kit.py)
  writes <mod>/Graphics/Atlases/Gameplay/DeepSeekChan/badelineBoss/*.png (96x96, like vanilla)

Per sheet: the cells are found from their dark borders, the sprite-pixel pitch is the cell size
over the frame size in plan.json, every sprite pixel is the median of the middle of its square,
and it is snapped to a fixed palette (Proxy-chan + the vanilla effect colours). The light grey
grid background becomes transparent. Each frame is pasted back at the sheet's crop box and
nudged (up to 3 px) to best overlap the vanilla frame, so the boss floats where Badeline did.
Repeats take their first frame; the frames without her body (`vanilla` in plan.json) are copied
from the game.
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_output import frame_output  # noqa: E402

PALETTE = [
    # outline and darks
    '000000', '171114', '231b20', '2e2428', '4a3a3e',
    # orange hair
    'e47e36', 'bd6335', 'a7472d', '7a3322',
    # blue tips, tail, eyes
    '30428f', '8fb4ff', '243272', '3e6ee0', '5b7fd6',
    # skin, white, sunflower
    'eec39a', 'd9a066', 'f6f7ff', 'c3c9ea', 'f2b335',
    # vanilla effects: sparks, energy ball, lightning, rings, falling specks
    'ff00b0', 'ff6fd2', '960bdb', 'cf68ff', 'd77bba', 'fd8b2f', 'fdf72f', 'ff0000', 'ffffff',
    'cbdbfc', '23152e',
]
PAL = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in PALETTE], float)


def runs(mask):
    """Longest run of True along each row."""
    best = np.zeros(mask.shape[0], int)
    cur = np.zeros(mask.shape[0], int)
    for col in mask.T:
        cur = np.where(col, cur + 1, 0)
        best = np.maximum(best, cur)
    return best


def groups(idx, gap=3):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= gap:
            out[-1].append(i)
        else:
            out.append([i])
    return [(g[0], g[-1]) for g in out]


def find_cells(a, n, min_w, min_h):
    """Cells = light grey areas framed by dark border lines, read row by row."""
    dark = a.sum(2) < 250
    ys = groups(np.nonzero(runs(dark) > min_w * .8)[0])
    rows = [(ys[i][1] + 1, ys[i + 1][0]) for i in range(len(ys) - 1) if ys[i + 1][0] - ys[i][1] > min_h * .8]
    cells = []
    for y0, y1 in rows:
        band = dark[y0:y1]
        xs = groups(np.nonzero(runs(band.T) > (y1 - y0) * .8)[0])
        cells += [(xs[i][1] + 1, y0, xs[i + 1][0], y1) for i in range(len(xs) - 1)
                  if xs[i + 1][0] - xs[i][1] > min_w * .8]
    if len(cells) != n:
        raise SystemExit(f'found {len(cells)} cells, expected {n}')
    return cells


def sample(a, cell, w, h):
    x0, y0, x1, y1 = cell
    c = a[y0:y1, x0:x1].astype(float)
    pw, ph = (x1 - x0) / w, (y1 - y0) / h
    corners = np.concatenate([c[2:8, 2:8].reshape(-1, 3), c[-8:-2, -8:-2].reshape(-1, 3),
                              c[2:8, -8:-2].reshape(-1, 3), c[-8:-2, 2:8].reshape(-1, 3)])
    bg = np.median(corners, 0)
    out = np.zeros((h, w, 4), np.uint8)
    for j in range(h):
        for i in range(w):
            ya, yb = int((j + .25) * ph), int((j + .75) * ph) + 1
            xa, xb = int((i + .25) * pw), int((i + .75) * pw) + 1
            px = np.median(c[ya:yb, xa:xb].reshape(-1, 3), 0)
            if np.abs(px - bg).max() < 14 and px.max() - px.min() < 16:
                continue
            k = ((PAL - px) ** 2).sum(1).argmin()
            out[j, i, :3], out[j, i, 3] = PAL[k], 255
    return out


def place(frame, box, vanilla):
    """Paste at the crop box, nudged up to 3 px to best overlap the vanilla frame's mask."""
    va = vanilla[..., 3] > 0
    best = None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            x, y = box[0] + dx, box[1] + dy
            if x < 0 or y < 0 or x + frame.shape[1] > 96 or y + frame.shape[0] > 96:
                continue
            m = np.zeros((96, 96), bool)
            m[y:y + frame.shape[0], x:x + frame.shape[1]] = frame[..., 3] > 0
            score = (m & va).sum() / max((m | va).sum(), 1) - .002 * (abs(dx) + abs(dy))
            if best is None or score > best[0]:
                best = (score, x, y)
    out = np.zeros((96, 96, 4), np.uint8)
    _, x, y = best
    out[y:y + frame.shape[0], x:x + frame.shape[1]] = frame
    return out, best


def main():
    van, plan_path, res, mod = sys.argv[1:5]
    preview = sys.argv[5] if len(sys.argv) > 5 else None
    van = os.path.join(van, 'badelineBoss')
    with open(plan_path) as f:
        plan = json.load(f)
    dst = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan', 'badelineBoss')
    with frame_output(dst) as stage:
        generate(stage, van, plan, res, preview)


def generate(dst, van, plan, res, preview):
    built, report = {}, []
    for n, sh in enumerate(plan['sheets'], 1):
        a = np.array(Image.open(os.path.join(res, f'{n:02d}.png')).convert('RGB'))
        box = sh['box']
        w, h = box[2] - box[0], box[3] - box[1]
        # a cell is w*8 px in a guide at least 1100 px wide; scale to the download
        cols = min(3, len(sh['frames']))
        gw = max(cols * (w * 8 + 16) + 16, 1100)
        s = a.shape[1] / gw
        cells = find_cells(a, len(sh['frames']), w * 8 * s * .9, h * 8 * s * .9)
        for name, cell in zip(sh['frames'], cells):
            v = np.array(Image.open(os.path.join(van, name + '.png')).convert('RGBA'))
            fr, (score, x, y) = place(sample(a, cell, w, h), box, v)
            built[name] = fr
            report.append((name, round(score, 2), x - box[0], y - box[1]))
            Image.fromarray(fr).save(os.path.join(dst, name + '.png'))
    for name, first in plan['repeats'].items():
        if first in built:
            Image.fromarray(built[first]).save(os.path.join(dst, name + '.png'))
        else:  # a repeat of a frame kept vanilla
            shutil.copy(os.path.join(van, first + '.png'), os.path.join(dst, name + '.png'))
    for name in plan['vanilla']:
        shutil.copy(os.path.join(van, name + '.png'), os.path.join(dst, name + '.png'))
    # Celeste numbers an animation's frames by position in the sorted list of boss*, scared*, ...
    # textures, so every vanilla slot must exist even if Sprites.xml never plays it (boss37-39,
    # boss46-116, scared31-34): fill it with the nearest earlier frame of the same path.
    filled = []
    for f in sorted(os.listdir(van)):
        p = os.path.splitext(f)[0].rstrip('0123456789')
        if p not in ('boss', 'charge', 'hit', 'scared') or os.path.exists(os.path.join(dst, f)):
            continue
        i = int(f[len(p):-4])
        src = next(os.path.join(dst, f'{p}{j:02d}.png') for j in range(i, -1, -1)
                   if os.path.exists(os.path.join(dst, f'{p}{j:02d}.png')))
        shutil.copy(src, os.path.join(dst, f))
        filled.append(f[:-4])
    print('unplayed slots filled:', len(filled))
    low = [r for r in report if r[1] < .35]
    print(len(built), 'frames drawn,', len(plan['repeats']), 'repeats,', len(plan['vanilla']), 'vanilla;',
          'low overlap with vanilla (<0.35):', low or 'none')
    shifts = [r for r in report if r[2] or r[3]]
    print('nudged:', ' '.join(f'{r[0]}({r[2]:+d},{r[3]:+d})' for r in shifts) or 'none')

    if preview:
        names = sorted(os.listdir(dst))
        Z, C = 3, 16
        rows = -(-len(names) // C)
        img = Image.new('RGBA', (C * 96 * Z, rows * 96 * Z), (34, 32, 52, 255))
        for k, f in enumerate(names):
            im = Image.open(os.path.join(dst, f)).convert('RGBA').resize((96 * Z, 96 * Z), Image.NEAREST)
            img.alpha_composite(im, ((k % C) * 96 * Z, (k // C) * 96 * Z))
        img.save(preview)


if __name__ == '__main__':
    main()

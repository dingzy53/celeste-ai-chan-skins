"""Build DeepSeek-chan's redrawn in-game frames from the Nano Banana sheets (docs/player_sprite_kit).

usage: build_player_sprites.py <vanilla characters dir> <vanilla Sprites.xml> <results dir> <mod root> [preview.png]

  <results dir> = portrait_kit/sprites/results (NN.png, one per sheet in plan.json)

1. Finds the cells of each sheet (boxes with a dark border; empty extra boxes are dropped) and
   samples the 32x32 sprite pixels on the fitted grid (build_theo_sprites.grid_fit).
2. Magenta (#FF00FF and its shade) = the hair the game draws. Every other pixel snaps to one shared
   palette (k-means seeded with DeepSeek-chan's recolour colours, SEED).
3. Aligns the frame to its guide (Madeline's body + the magenta game hair, as in the kit) and
   scores the overlap. A frame that does not match its pose (IoU < MIN_IOU, or a sheet whose cells
   cannot be read) is skipped: the current recolour from build_skin.py stays.
4. Magenta where the game draws hair, and the outline around it, becomes transparent, so the game
   hair shows through exactly as with Madeline. Magenta anywhere else (long hair on the back, frames
   without game hair) is baked in as DeepSeek-chan's navy hair.
5. Overwrites the frame in DeepSeekChan/player_NB/ and player/ (DeepSeek-chan has no backpack, so
   both use the same frame); exact repeats from plan.json reuse their canonical frame. Frames of
   Badeline's own animations (sheets 42-44) go to <results dir>/../built/badeline/ for Harness-chan.
   Everything not redrawn (feather, bubble, carry-Theo, ...) is left as build_skin.py wrote it.
6. The shapes she turns into inside a dream block (dreamDash02-18) are vanilla's in her colours, and
   1-2 px groups left over from the hair cut are cleared (vanilla_effects.py).
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_output import frame_output  # noqa: E402
import build_theo_sprites as bt                                    # noqa: E402
from build_skin import load_hair_meta                              # noqa: E402
from build_badeline_sprites import hair_meta                       # noqa: E402
import make_player_sprite_kit as kit                               # noqa: E402
import vanilla_effects as fx                                       # noqa: E402

N = 32
K = 18
MIN_IOU = 0.45
MIN_ANIM = 0.7
WHITE = (246, 247, 255, 255)   # white the sampler drops as background: enclosed holes get it
SEED = [0xf6f7ff, 0x2a2f63, 0x1c1f45, 0x3a3d66, 0x8fb4ff, 0xeec39a,   # build_skin.py idle00
        0x1a1b2e, 0x30428f, 0x243272, 0x33397a, 0xd9a066, 0x040000]
# frames whose hair metadata sits under another <Frames> path: faint10 is the `fainted` loop
HAIR_ALIAS = {('faint', 10): ('fainted', 0)}
# Nano Banana leftovers in a placed frame: (frame, row, colour) pixels cleared
FIXES = [('swim08', 31, (0x91, 0x6c, 0x70))]
HAIR = np.array([[0x34, 0x50, 0x9f], [0x24, 0x36, 0x78], [0x5e, 0x86, 0xe2]], float)  # baked hair: mid, shade, tip


def find_cells(a, n):
    """Like build_theo_sprites.find_cells, but drops boxes without a drawn grid (extra empty cells)."""
    dark = a.sum(2) < 250
    side = a.shape[1] / 5.4
    ys = bt.groups(np.nonzero(bt.runs(dark, 1) > side * .7)[0])
    rows = [(ys[i][1] + 1, ys[i + 1][0]) for i in range(len(ys) - 1) if ys[i + 1][0] - ys[i][1] > side * .4]
    cells = []
    for y0, y1 in rows:
        band = dark[y0:y1]
        xs = bt.groups(np.nonzero(bt.runs(band, 0) > (y1 - y0) * .8)[0])
        for i in range(len(xs) - 1):
            x0, x1 = xs[i][1] + 1, xs[i + 1][0]
            if x1 - x0 < side * .6:
                continue
            c = a[y0 + 8:y1 - 8, x0 + 8:x1 - 8]
            fg = ~((c.max(2) - c.min(2) < 30) & (c.min(2) > 150))
            if fg.mean() < .01:   # an empty box (with or without a grid): Gemini added it
                continue
            cells.append((x0, y0, x1, y1))
    return cells


def classify(blocks):
    """-> {(j,i): median colour}, set of magenta pixels"""
    med, mag = {}, set()
    for k, b in blocks.items():
        m = np.median(b, 0)
        med[k] = m
        r, g, bl = m
        if r > 120 and bl > 90 and g < 0.55 * min(r, bl) and abs(r - bl) < 110:
            mag.add(k)
    return med, mag


def guide_path(van, name):
    bad = name.startswith('badeline/')
    for d in (['badeline'] if bad else ['player_no_backpack', 'player']):
        p = os.path.join(van, d, name.split('badeline/')[-1] + '.png')
        if os.path.exists(p):
            break
    return p


def guide(van, name, meta, bmeta):
    """(rgba of the guide frame, game-hair mask) exactly as drawn in the kit"""
    bad = name.startswith('badeline/')
    base = name.split('badeline/')[-1]
    p = guide_path(van, name)
    a, i = kit.split(base)
    m = bmeta if bad else meta
    a, i = HAIR_ALIAS.get((a, i), (a, i))
    hm = m.get(a)
    hm = hm[i] if hm and i < len(hm) else None
    g = np.array(kit.guide_frame(p, hm))
    body = np.zeros((N, N), bool)
    v = np.array(Image.open(p).convert('RGBA'))
    body[:v.shape[0], :v.shape[1]] = v[..., 3] > 0
    hair = (g[..., 3] > 0) & ~body   # magenta + its outline, where the body does not cover it
    return g, hair, hm is not None


def iou(a, b):
    return (a & b).sum() / max((a | b).sum(), 1)


def main():
    van, sprites_xml, res, mod = sys.argv[1:5]
    preview = sys.argv[5] if len(sys.argv) > 5 else None
    kit_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'player_sprite_kit')
    plan = json.load(open(os.path.join(kit_dir, 'plan.json')))
    meta = load_hair_meta(sprites_xml)['player_no_backpack']
    bmeta = hair_meta(sprites_xml, 'badeline')
    gp = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan')

    # 1. sample every cell (Gemini sometimes adds cells or swaps labels: matched to frames in 3)
    sheets, report = [], []
    for n, sh in enumerate(plan['sheets'], 1):
        a = np.array(Image.open(os.path.join(res, f'{n:02d}.png')).convert('RGB')).astype(float)
        cells = find_cells(a, len(sh['frames']))
        if len(cells) < len(sh['frames']) // 2:
            report.append(f'sheet {n:02d}: {len(cells)} readable cells for {len(sh["frames"])} frames -> skipped')
            continue
        if len(cells) != len(sh['frames']):
            report.append(f'sheet {n:02d}: {len(cells)} cells for {len(sh["frames"])} frames, matched by pose')
        sheets.append((n, sh['frames'], [bt.sample_blocks(a, box)[0] for box in cells]))

    # 2. palette from the non-magenta pixels, seeded with the recolour skin's colours
    #    (fixed here: player_NB/idle00.png is overwritten by this script, so reading it would drift)
    seed = np.array([[(c >> 16) & 255, (c >> 8) & 255, c & 255] for c in SEED], float)
    allpx = []
    for n, names, cells in sheets:
        for blocks in cells:
            med, mag = classify(blocks)
            allpx += [v for k, v in med.items() if k not in mag]
    pal = bt.kmeans(np.array(allpx), max(K, len(seed) + 4), seed=seed)
    pal = np.clip(np.round(pal), 0, 255)
    pal[pal.sum(1) < 120] = 0          # one pure black for the outline
    black = {int(i) for i in np.nonzero(pal.sum(1) == 0)[0]}

    def quantise(blocks):
        med, mag = classify(blocks)
        idx = np.full((N, N), -1)
        for k, b in blocks.items():
            if k in mag:
                idx[k] = -2
            else:
                lab = ((b[:, None] - pal[None]) ** 2).sum(2).argmin(1)
                idx[k] = np.bincount(lab, minlength=len(pal)).argmax()
        keep = idx >= 0
        idx[keep] = bt.despeckle(np.where(keep, idx, -1), black, pal)[keep]
        idx[~bt.clean(idx != -1)] = -1
        return idx

    def fit(idx, gsil):
        """best (IoU, dx, dy) of this cell's silhouette against a guide silhouette"""
        m = idx != -1
        best = (-1, 0, 0)
        for dy in range(-6, 7):
            for dx in range(-6, 7):
                s = bt.shift(m, dx, dy)
                if s.sum() < m.sum():
                    continue
                sc = iou(s, gsil) - 0.002 * (abs(dx) + abs(dy))
                if sc > best[0]:
                    best = (sc, dx, dy)
        return best

    # 3-4. match cells to frames by pose, align, cut the game hair
    done, skipped = {}, []
    for n, names, cells in sheets:
        idxs = [quantise(b) for b in cells]
        guides = [guide(van, name, meta, bmeta) for name in names]
        score = {}
        for f, (g, _, _) in enumerate(guides):
            for c, idx in enumerate(idxs):
                if abs(c - f) <= 3:   # a swapped or extra cell is never far from its place
                    sc, dx, dy = fit(idx, g[..., 3] > 0)
                    score[f, c] = (sc + (0.08 if c == f else 0), sc, dx, dy)
        used_f, used_c = set(), set()
        for (f, c), (key, sc, dx, dy) in sorted(score.items(), key=lambda kv: -kv[1][0]):
            if f in used_f or c in used_c:
                continue
            used_f.add(f); used_c.add(c)
            name = names[f]
            if sc < MIN_IOU:
                skipped.append(f'{name} (sheet {n:02d}, IoU {sc:.2f})')
                continue
            g, hair, has_hair = guides[f]
            idx = bt.shift(idxs[c] + 3, dx, dy) - 3          # shift() pads with 0 -> -3 = empty
            idx[idx == -3] = -1
            cut = hair if has_hair else np.zeros_like(hair)
            rgba = np.zeros((N, N, 4), np.uint8)
            for j in range(N):
                for i in range(N):
                    v = idx[j, i]
                    if v != -1:
                        rgba[j, i] = (list(HAIR[0]) if v == -2 else list(pal[v])) + [255]
            rgba = bt.fill_holes(rgba, WHITE)     # before the cut, so the game-hair hole stays open
            rgba[cut & ((idx == -2) | np.isin(idx, list(black)))] = 0
            done[name] = (rgba, sc)
        for f, name in enumerate(names):
            if f not in used_f:
                skipped.append(f'{name} (sheet {n:02d}, no cell)')

    # 5. per animation: a mix of redrawn and recoloured frames would flicker between two styles.
    #    >= MIN_ANIM of its unique frames redrawn: the gaps take the nearest redrawn frame;
    #    fewer: the whole animation keeps the build_skin.py recolour.
    canon = {r: c for r, c in plan['repeats'].items()}
    anims = {}
    for sh in plan['sheets']:
        for f in sh['frames']:
            anims.setdefault(kit.split(f)[0], []).append(f)
    dropped = []
    for a, fs in anims.items():
        ok = [f for f in fs if f in done]
        if len(ok) < MIN_ANIM * len(fs):
            for f in ok:
                del done[f]
            dropped.append(f'{a} ({len(ok)}/{len(fs)})')
            continue
        for f in fs:
            if f not in done:
                near = min(ok, key=lambda o: abs(kit.split(o)[1] - kit.split(f)[1]))
                done[f] = done[near]

    # 5b. frames that only `player` has (its idle, idleB and launchRecover are longer than
    #     player_no_backpack's, and the kit was drawn from the latter): the redrawn frame of the
    #     same animation whose vanilla body matches best
    def alpha(d, f):
        p = os.path.join(van, d, f + '.png')
        if not os.path.exists(p):
            return None
        m = np.zeros((N, N), bool)
        v = np.array(Image.open(p).convert('RGBA'))[..., 3] > 0
        m[:v.shape[0], :v.shape[1]] = v
        return m
    extra = []
    for a in anims:
        if '/' in a or not any(f in done for f in anims[a]):
            continue
        for f in sorted(os.listdir(os.path.join(van, 'player'))):
            n = f[:-4]
            if kit.split(n)[0] != a or n in done or alpha('player_no_backpack', n) is not None:
                continue
            m = alpha('player', n)
            best = max((o for o in anims[a] if o in done),
                       key=lambda o: iou(m, alpha('player', o) if alpha('player', o) is not None
                                         else alpha('player_no_backpack', o)))
            done[n] = done[best]
            extra.append(f'{n}<-{best}')
    print('player-only frames:', ', '.join(extra) or 'none')

    # 5c. Nano Banana leftovers
    for name, row, col in FIXES:
        if name in done:
            rgba = done[name][0].copy()
            rgba[row][(rgba[row][:, :3] == col).all(1)] = 0
            done[name] = (rgba, done[name][1])

    # 5d. the dream-block shapes are effects (the sampler loses their white); specks from the hair cut
    for name in fx.DREAM_SYMBOLS:
        if name in done:
            done[name] = (fx.dream_symbol(os.path.join(van, 'player', name + '.png')), 1.0)
    for name, (rgba, sc) in done.items():
        if name not in fx.DREAM_SYMBOLS:
            path = guide_path(van, name)
            done[name] = (fx.drop_orphans(rgba, fx.load(path)), sc)

    # 6. write
    built = os.path.join(os.path.dirname(os.path.abspath(res)), 'built')
    written = 0
    items = list(done.items()) + [(r, done[c]) for r, c in canon.items() if c in done]
    print('kept as recolour (too few frames matched):', ', '.join(dropped) or 'none')
    with frame_output(built, ('player', 'badeline')) as stage:
        for sub in ('player', 'badeline'):
            os.makedirs(os.path.join(stage, sub))
        for name, (rgba, _) in items:
            im = Image.fromarray(rgba, 'RGBA')
            if name.startswith('badeline/'):
                im.save(os.path.join(stage, name + '.png'))
                continue
            im.save(os.path.join(stage, 'player', name.replace('/', '__') + '.png'))
            for sub in ('player_NB', 'player'):
                out = os.path.join(gp, sub, name + '.png')
                if os.path.exists(out):
                    im.save(out)
                    written += 1

    # animations kept as the build_skin.py recolour: `player` takes the player_no_backpack
    # recolour (DeepSeek-chan wears no backpack in any redrawn frame)
    for a in anims:
        if any(f in done for f in anims[a]):
            continue
        for f in anims[a]:
            src, dst = os.path.join(gp, 'player_NB', f + '.png'), os.path.join(gp, 'player', f + '.png')
            if '/' not in f and os.path.exists(src) and os.path.exists(dst):
                shutil.copy(src, dst)

    for line in report:
        print(line)
    print(f'{len(done)} frames drawn ({written} files written), {len(skipped)} skipped for a poor match:')
    for s in skipped:
        print('  ', s)

    if preview:
        names = [f for sh in plan['sheets'] for f in sh['frames']]
        cols, Z = 16, 4
        rows = -(-len(names) // cols)
        sheet = Image.new('RGB', (cols * 34 * Z, rows * 34 * Z), (40, 44, 60))
        d = ImageDraw.Draw(sheet)
        for k, name in enumerate(names):
            r, c = divmod(k, cols)
            x, y = c * 34 * Z, r * 34 * Z
            g, hair, _ = guide(van, name, meta, bmeta)
            bg = Image.new('RGBA', (N, N), (200, 205, 215, 255))
            hl = np.zeros((N, N, 4), np.uint8)
            hl[hair & (g[..., 0] > 100)] = (62, 92, 200, 255)   # game hair in DeepSeek-chan blue
            hl[hair & (g[..., 0] <= 100) & (g[..., 3] > 0)] = (0, 0, 0, 255)
            bg.alpha_composite(Image.fromarray(hl, 'RGBA'))
            if name in done:
                bg.alpha_composite(Image.fromarray(done[name][0], 'RGBA'))
            else:
                bg = Image.new('RGBA', (N, N), (120, 40, 40, 255))
            sheet.paste(bg.resize((N * Z, N * Z), Image.NEAREST), (x, y))
            d.text((x + 2, y + N * Z), name.split('/')[-1][:14], fill=(255, 255, 255))
        sheet.save(preview)
        print('preview:', preview)


if __name__ == '__main__':
    main()

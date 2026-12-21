"""Build 奶鲸 (Milk Whale)'s in-game Badeline frames from the Nano Banana sheets.

usage: build_naijing_sprites.py <vanilla characters dir> <vanilla Sprites.xml> <results dir> <mod root> [preview.png]

  <results dir> = portrait_kit/sprites/nj_results (NN.png, one per sheet in
  docs/naijing_sprite_kit/plan.json)

奶鲸 is a round upright whale with no legs, so nothing can be recoloured from Badeline: every
`badeline` frame is redrawn. Each cell of a sheet is sampled on its fitted 32x32 grid, snapped to
her palette, scaled to Badeline's silhouette (body + game hair, the red box of the kit's cell 1) and
set with her bottom on Badeline's feet row, then written to DeepSeekChan/badeline/ (the vanilla
frame names, so every animation lines up). Her `badeline` entry in DeepSeekChan/xml/Sprites.xml has
every hair value set to x: the game draws no hair, the sprite is the whole character.

1. Finds the cells of each sheet (boxes with a dark border; empty extra boxes are dropped).
2. Samples the 32x32 sprite pixels on the drawn grid (build_theo_sprites.sample_blocks) and snaps
   every pixel to one shared palette seeded with her design colours.
3. Scales her silhouette to Badeline's (body + hair) box, bottom-aligned on the feet row and
   centred on Badeline's body, and drops frames that do not match their pose (IoU < MIN_IOU).
4. Exact repeats from plan.json reuse their canonical frame; an animation with too few matched
   frames keeps its vanilla Badeline art (the recolour build_badeline_sprites.py wrote).
"""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_theo_sprites as bt                                    # noqa: E402
import make_player_sprite_kit as kit                               # noqa: E402
from build_badeline_sprites import hair_meta                       # noqa: E402
import make_naijing_sprite_kit as nk                               # noqa: E402

N = 32
K = 14
MIN_IOU = 0.40
MIN_ANIM = 0.6
SEED = [0x4D6BFE, 0x2E44B8, 0x8FA6FF, 0xF7F8FC, 0xD5DBEE, 0x1B1F4A,
        0x3A1420, 0xF27A93, 0x2B2B33, 0x040000]


def find_cells(a):
    """Cells of a sheet: boxes with a dark border; empty extra boxes are dropped."""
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
            if fg.mean() < .01:
                continue
            cells.append((x0, y0, x1, y1))
    return cells


def sample_cell(a, box):
    """Every sprite cell of the block grid, including the paper (dropped later by a flood fill).

    The sheets' paper (~233,234,245) and 奶鲸's pale belly (~247,248,252) are only a dozen levels
    apart, so a colour test cannot separate them: instead the whole cell is sampled and the paper
    touching the cell's border is cleared afterwards, which keeps the enclosed belly."""
    (xs, pw), (ys, ph) = bt.grid_fit(a, box)
    c = a[box[1]:box[3], box[0]:box[2]].reshape(-1, 3)
    light = c[c.min(1) > 215]
    paper = np.median(light, 0) if len(light) else np.array([235.0, 235.0, 246.0])
    blocks, pmask = {}, np.zeros((N, N), bool)
    H, W = a.shape[:2]
    for j, cy in enumerate(ys):
        for i, cx in enumerate(xs):
            if not (box[0] <= cx < box[2] and box[1] <= cy < box[3]):
                continue    # grid_fit pads centres outside the cell; never sample the cell border
            ya, yb = int(cy - ph * .35), int(cy + ph * .35) + 1
            xa, xb = int(cx - pw * .35), int(cx + pw * .35) + 1
            if ya < 0 or xa < 0 or yb > H or xb > W:
                continue
            b = a[ya:yb, xa:xb].reshape(-1, 3)
            blocks[j, i] = b
            if np.sqrt(((np.median(b, 0) - paper) ** 2).sum()) < 14:
                pmask[j, i] = True
    return blocks, paper, pmask


def flood_paper(idx, pmask):
    """Clear the paper connected to the cell border; the belly is enclosed by the outline."""
    from collections import deque
    m = pmask | (idx == -1)
    seen = np.zeros_like(m, bool)
    dq = deque()
    for j in range(N):
        for i in (0, N - 1):
            if m[j, i] and not seen[j, i]:
                seen[j, i] = True; dq.append((j, i))
    for i in range(N):
        for j in (0, N - 1):
            if m[j, i] and not seen[j, i]:
                seen[j, i] = True; dq.append((j, i))
    while dq:
        j, i = dq.popleft()
        for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            y, x = j + dj, i + di
            if 0 <= y < N and 0 <= x < N and m[y, x] and not seen[y, x]:
                seen[y, x] = True; dq.append((y, x))
    out = idx.copy()
    out[seen] = -1
    return out


def vote(blocks, pal):
    idx = np.full((N, N), -1)
    for (j, i), b in blocks.items():
        lab = ((b[:, None] - pal[None]) ** 2).sum(2).argmin(1)
        idx[j, i] = np.bincount(lab, minlength=len(pal)).argmax()
    return idx


def iou(a, b):
    return (a & b).sum() / max((a | b).sum(), 1)


def main():
    van, sprites_xml, res, mod = sys.argv[1:5]
    preview = sys.argv[5] if len(sys.argv) > 5 else None
    kit_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'naijing_sprite_kit')
    plan = json.load(open(os.path.join(kit_dir, 'plan.json')))
    meta = hair_meta(sprites_xml, 'badeline')
    gp = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan')
    outdir = os.path.join(gp, 'badeline')
    os.makedirs(outdir, exist_ok=True)

    def guide(name):
        a, i = kit.split(name)
        hm = meta.get(a)
        hm = hm[i] if hm and i < len(hm) else None
        return np.array(nk.guide_frame(os.path.join(van, 'badeline', name + '.png'), hm, van))

    # 1-2. sample every cell
    sheets = []
    for n, sh in enumerate(plan['sheets'], 1):
        p = os.path.join(res, f'{n:02d}.png')
        if not os.path.exists(p):
            print(f'sheet {n:02d}: missing {p} -> skipped')
            continue
        a = np.array(Image.open(p).convert('RGB')).astype(float)
        cells = find_cells(a)
        if not cells:
            print(f'sheet {n:02d}: no cells -> skipped')
            continue
        if len(cells) != len(sh['frames']):
            print(f'sheet {n:02d}: {len(cells)} cells for {len(sh["frames"])} frames, matched by pose')
        sheets.append((n, sh['frames'], [sample_cell(a, box) for box in cells]))

    # palette from all cells
    allpx = []
    for n, names, cells in sheets:
        for blocks, _, _ in cells:
            for k, b in blocks.items():
                allpx.append(np.median(b, 0))
    seed = np.array([[(c >> 16) & 255, (c >> 8) & 255, c & 255] for c in SEED], float)
    pal = bt.kmeans(np.array(allpx), max(K, len(seed) + 2), seed=seed)
    pal = np.clip(np.round(pal), 0, 255)

    def quantise(blocks, pmask):
        idx = vote(blocks, pal)
        idx = flood_paper(idx, pmask)
        keep = idx >= 0
        idx[keep] = bt.despeckle(np.where(keep, idx, -1), set(), pal)[keep]
        idx[~bt.clean(idx != -1)] = -1
        return idx

    def to_rgba(idx):
        rgba = np.zeros((N, N, 4), np.uint8)
        for j, i in zip(*np.nonzero(idx >= 0)):
            rgba[j, i] = list(pal[idx[j, i]]) + [255]
        return bt.fill_holes(rgba, (255, 255, 255, 255))

    # 3-4. place every cell at Badeline's size, then match cells to frames by silhouette
    dark = pal[pal.sum(1).argmin()]

    def downscale(crop, nw, nh):
        """Area-majority downscale of a quantised sprite crop (keeps the shape solid)."""
        h, w = crop.shape[:2]
        out = np.zeros((nh, nw, 4), np.uint8)
        for j in range(nh):
            ya, yb = int(j * h / nh), max(int((j + 1) * h / nh), int(j * h / nh) + 1)
            for i in range(nw):
                xa, xb = int(i * w / nw), max(int((i + 1) * w / nw), int(i * w / nw) + 1)
                block = crop[ya:yb, xa:xb].reshape(-1, 4)
                opaque = block[block[:, 3] > 0]
                if len(opaque) == 0:
                    continue
                cols, counts = np.unique(opaque[:, :3], axis=0, return_counts=True)
                out[j, i, :3] = cols[counts.argmax()]
                out[j, i, 3] = 255
        return out

    def place(rgba, g):
        gy, gx = np.nonzero(g[..., 3] > 0)
        if len(gx) == 0:
            return None
        gb = (gx.min(), gx.max() + 1, gy.min(), gy.max() + 1)   # x0,x1,y0,y1
        ys, xs = np.nonzero(rgba[..., 3])
        if len(xs) == 0:
            return None
        bb = (xs.min(), xs.max() + 1, ys.min(), ys.max() + 1)
        tw, th = gb[1] - gb[0], gb[3] - gb[2]
        sw, sh = bb[1] - bb[0], bb[3] - bb[2]
        fit = min(tw / sw, th / sh)
        nw, nh = max(1, round(sw * fit)), max(1, round(sh * fit))
        small = downscale(rgba[bb[2]:bb[3], bb[0]:bb[1]], nw, nh)
        frame = Image.new('RGBA', (N, N))
        bx = gb[0] + (tw - nw) // 2
        by = gb[3] - nh
        frame.alpha_composite(Image.fromarray(small, 'RGBA'), (max(0, bx), max(0, by)))
        arr = np.array(frame)
        m = arr[..., 3] > 0
        p1 = np.pad(m, 1)
        edge = (p1[:-2, 1:-1] | p1[2:, 1:-1] | p1[1:-1, :-2] | p1[1:-1, 2:]) & ~m
        arr[edge] = list(dark) + [255]
        return arr

    def best_shift(m, gsil):
        best = (-1, 0, 0)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                s = bt.shift(m, dx, dy)
                sc = iou(s, gsil) - 0.01 * (abs(dx) + abs(dy))
                if sc > best[0]:
                    best = (sc, dx, dy)
        return best

    done, skipped = {}, []
    for n, names, cells in sheets:
        idxs = [quantise(b, pmask) for b, _, pmask in cells]
        gs = [guide(name) for name in names]
        place_cache = [to_rgba(i) for i in idxs]
        score = {}
        for f, g in enumerate(gs):
            gsil = g[..., 3] > 0
            for c, rgba in enumerate(place_cache):
                if abs(c - f) <= 3:
                    pl = place(rgba, g)
                    if pl is None:
                        continue
                    m = pl[..., 3] > 0
                    sc, dx, dy = best_shift(m, gsil)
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
            pl = place(place_cache[c], gs[f])
            if pl is None:
                skipped.append(f'{name} (sheet {n:02d}, empty)')
                continue
            done[name] = bt.shift(pl, dx, dy)
        for f, name in enumerate(names):
            if f not in used_f:
                skipped.append(f'{name} (sheet {n:02d}, no cell)')

    # 5. all-or-nothing per animation, exact repeats reuse the canonical frame
    canon = plan['repeats']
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
    for r_, c_ in canon.items():
        if c_ in done:
            done[r_] = done[c_]

    # 6. write frames (vanilla names) + Sprites.xml with hair="x"
    written = 0
    for name, arr in done.items():
        im = Image.fromarray(arr, 'RGBA')
        im.save(os.path.join(outdir, name + '.png'))
        written += 1
    src_xml = open(sprites_xml, encoding='utf-8-sig').read()
    block = re.search(r'  <badeline path="characters/badeline/">.*?</badeline>', src_xml, re.S).group(0)
    block = block.replace('path="characters/badeline/"', 'path="DeepSeekChan/badeline/"', 1)
    block = re.sub(r'hair="[^"]*"', 'hair="x"', block)
    xml = ('<?xml version="1.0" encoding="utf-8" ?>\n<Sprites>\n'
           '  <!-- Badeline -> 奶鲸: every hair turned off (tools/build_naijing_sprites.py) -->\n'
           + block + '\n</Sprites>\n')
    open(os.path.join(gp, 'xml', 'Sprites.xml'), 'w').write(xml)
    os.makedirs(os.path.join(outdir, 'skinConfig'), exist_ok=True)
    open(os.path.join(outdir, 'skinConfig', 'HairConfig.yaml'), 'w').write('# 奶鲸: the game draws no hair for her\n')

    print('kept vanilla Badeline (too few frames matched):', ', '.join(dropped) or 'none')
    print(f'{len(done)} frames drawn, {len(skipped)} skipped for a poor match')
    for s in skipped:
        print('  ', s)
    if preview:
        names = [f for sh in plan['sheets'] for f in sh['frames']]
        cols, Z = 16, 4
        rows = -(-len(names) // cols)
        sheet_im = Image.new('RGB', (cols * 34 * Z, rows * 34 * Z), (40, 44, 60))
        d = ImageDraw.Draw(sheet_im)
        for k, name in enumerate(names):
            r, c = divmod(k, cols)
            x, y = c * 34 * Z, r * 34 * Z
            g = guide(name)
            bg = Image.new('RGBA', (N, N), (200, 205, 215, 255))
            ghost = np.zeros((N, N, 4), np.uint8)
            ghost[(g[..., 3] > 0)] = (170, 120, 200, 110)
            bg.alpha_composite(Image.fromarray(ghost, 'RGBA'))
            if name in done:
                bg.alpha_composite(Image.fromarray(done[name], 'RGBA'))
            else:
                bg = Image.new('RGBA', (N, N), (120, 40, 40, 255))
            sheet_im.paste(bg.resize((N * Z, N * Z), Image.NEAREST), (x, y))
            d.text((x + 2, y + N * Z), name.split('/')[-1][:14], fill=(255, 255, 255))
        sheet_im.save(preview)
        print('preview:', preview)


if __name__ == '__main__':
    main()

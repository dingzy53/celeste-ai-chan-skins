"""Build Claude-chan's in-game frames (replacing Theo) from the Nano Banana sheets.

usage: build_theo_sprites.py <vanilla characters dir> <kit dir, e.g. docs/sprite_kit/anim> <mod root>

1. Finds every cell of results/result_NN.jpg (cells are boxes with a dark border; rows may be partial).
2. Fits the light grey grid Nano Banana drew in each cell (its pitch and offset), and takes the
   pixels in the middle of each of the 32x32 sprite pixels; the grid background is dropped.
3. One shared palette (k-means seeded with Claude-chan's design colours); each sprite pixel takes
   the palette colour most of its pixels vote for, and lone stray pixels take their neighbours'
   colour (outline black and the eye colour are kept).
4. Aligns each frame to Theo's frame (the 2D shift that best overlaps the two silhouettes), so the
   animation sits where the game expects it and does not jitter.
5. Writes Graphics/Atlases/Gameplay/ClaudeChan/theo/<frame>.png for every vanilla frame name
   (exact repeats reuse their canonical frame, as listed in plan.json).
6. Writes ClaudeChan/theoCrystal/: the vanilla Chapter 5 crystal with Theo recoloured as Claude-chan.
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celeste_data import image_files  # noqa: E402

N = 32
K = 20


def runs(mask, axis):
    """Longest run of True along `axis` for every line."""
    m = mask if axis == 0 else mask.T
    best = np.zeros(m.shape[1], int); cur = np.zeros(m.shape[1], int)
    for row in m:
        cur = np.where(row, cur + 1, 0); best = np.maximum(best, cur)
    return best


def groups(idx):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= 3:
            out[-1].append(i)
        else:
            out.append([i])
    return [(g[0], g[-1]) for g in out]


def find_cells(a, n):
    dark = a.sum(2) < 250
    H, W = dark.shape
    side = W / 5.2  # a cell is a bit under a quarter of the sheet width
    ys = groups(np.nonzero(runs(dark, 1) > side * .8)[0])  # horizontal borders
    rows = [(ys[i][1] + 1, ys[i + 1][0]) for i in range(len(ys) - 1) if ys[i + 1][0] - ys[i][1] > side * .6]
    cells = []
    for y0, y1 in rows:
        band = dark[y0:y1]
        xs = groups(np.nonzero(runs(band, 0) > (y1 - y0) * .8)[0])
        cells += [(xs[i][1] + 1, y0, xs[i + 1][0], y1) for i in range(len(xs) - 1) if xs[i + 1][0] - xs[i][1] > side * .6]
    assert len(cells) == n, f'found {len(cells)} cells, expected {n}'
    return cells


def grid_fit(a, box):
    """Pitch and offset of the light grey pixel grid Nano Banana drew in one cell.

    The drawn grid is ~1% larger than cell/32 and its offset varies, so fixed
    cell/32 steps drift up to half a sprite pixel by the far side of a frame.
    Returns the 32 centre x's and 32 centre y's (bottom-anchored: the floor)."""
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]
    bgm = (c.max(2) - c.min(2) < 30) & (c.min(2) > 170)
    lum = c.mean(2)
    out = []
    for axis, length in ((0, x1 - x0), (1, y1 - y0)):
        m, l = (bgm, lum) if axis == 0 else (bgm.T, lum.T)
        cnt = m.sum(0)
        prof = np.where(cnt > 10, (l * m).sum(0) / np.maximum(cnt, 1), np.nan)
        prof = -(np.nan_to_num(prof, nan=np.nanmean(prof)) - np.nanmean(prof))  # grid lines are darker
        t = np.arange(len(prof))
        guess = (x1 - x0) / N
        best = None
        for p in np.arange(guess * .95, guess * 1.06, .01):
            z = (prof * np.exp(2j * np.pi * t / p)).sum()
            if best is None or abs(z) > best[0]:
                best = (abs(z), p, np.angle(z))
        p = best[1]
        # The sprite's own pixels are often offset from the grey grid (up to half a square),
        # so take the phase from the colour edges inside the sprite, at the grid's pitch.
        cc = c if axis == 0 else c.transpose(1, 0, 2)
        fg = ~m
        g = (np.abs(np.diff(cc, axis=1)).sum(2) * (fg[:, 1:] & fg[:, :-1])).sum(0)
        z = (g * np.exp(2j * np.pi * (np.arange(len(g)) + .5) / p)).sum()
        edge0 = (np.angle(z) / (2 * np.pi) * p) % p  # first pixel boundary
        centres = np.arange(edge0 + p / 2 - p, length, p)
        centres = centres[(centres - p * .35 >= 0) & (centres + p * .35 <= length)]
        if axis == 0:  # centre the 32 columns in the cell (align() fixes the x position later)
            extra = len(centres) - N
            centres = centres[max(extra, 0) // 2:][:N] if extra >= 0 else np.concatenate(
                [centres[0] - p * np.arange(-extra, 0, -1), centres])
        else:  # anchor to the floor; rows missing at the top stay empty
            centres = centres[-N:] if len(centres) >= N else np.concatenate(
                [centres[0] - p * np.arange(N - len(centres), 0, -1), centres])
        out.append((centres + (x0 if axis == 0 else y0), p))
    return out


def sample_blocks(a, box):
    """Pixels of the inner 60% of every sprite pixel, on the fitted grid."""
    (xs, pw), (ys, ph) = grid_fit(a, box)
    H, W = a.shape[:2]
    blocks, bg = {}, np.ones((N, N), bool)
    for j, cy in enumerate(ys):
        for i, cx in enumerate(xs):
            ya, yb = int(cy - ph * .3), int(cy + ph * .3) + 1
            xa, xb = int(cx - pw * .3), int(cx + pw * .3) + 1
            if ya < box[1] or ya < 0 or yb > H or xa < 0 or xb > W:
                continue
            b = a[ya:yb, xa:xb].reshape(-1, 3)
            isbg = (b.max(1) - b.min(1) < 30) & (b.min(1) > 170)
            if WARM_WHITE:  # the white dress is warm (R > B); the grey grid is not
                isbg &= b[:, 0] - b[:, 2] < 5
            if isbg.mean() > .5:
                continue
            bg[j, i] = False
            blocks[j, i] = b[~isbg]
    return blocks, bg


# Claude-chan's design colours from the prompts; k-means starts from these
DESIGN = ['000000', 'F2A05A', 'D97A35', 'A5501F', 'F8D6BD', 'DCA58A', '2A2222', 'EADCB8',
          'D97757', 'FFF0D0', '3B1D10']
# white-dress redraw (2026-12-16): set THEO_DESIGN=dress; the eye colour stays at index 10
if os.environ.get('THEO_DESIGN') == 'dress':
    DESIGN = ['000000', 'F2A05A', 'D97A35', 'A5501F', 'F8D6BD', 'DCA58A', '2A2222', 'F7F1E6',
              'E07A3A', 'F5A623', '3B1D10', 'D9CDBB']
WARM_WHITE = os.environ.get('THEO_DESIGN') == 'dress'


def vote(blocks, bg, pal):
    """Each sprite pixel takes the palette colour most of its block's pixels are closest to."""
    idx = np.full((N, N), -1)
    for (j, i), b in blocks.items():
        lab = ((b[:, None] - pal[None]) ** 2).sum(2).argmin(1)
        idx[j, i] = np.bincount(lab, minlength=len(pal)).argmax()
    return idx


def despeckle(idx, protect, pal, near=80):
    """A pixel whose colour no 8-neighbour shares, and that is a near shade of its neighbours'
    most common colour, takes that colour (JPEG shading noise). Contrasting single pixels are
    details and stay: the 1-pixel eye, the flower centre. Outline black and the eye (`protect`)
    are always kept."""
    out = idx.copy()
    for j in range(N):
        for i in range(N):
            v = idx[j, i]
            if v < 0 or v in protect:
                continue
            nb = [idx[y, x] for y in range(max(j - 1, 0), min(j + 2, N)) for x in range(max(i - 1, 0), min(i + 2, N))
                  if (y, x) != (j, i) and idx[y, x] >= 0]
            if nb and v not in nb:
                m = np.bincount(nb).argmax()
                if np.sqrt(((pal[v] - pal[m]) ** 2).sum()) < near:
                    out[j, i] = m
    return out


def kmeans(x, k, it=40, seed=None):
    rng = np.random.default_rng(0)
    c = x[rng.choice(len(x), k, replace=False)]
    if seed is not None:  # start from the design colours, fill the rest with random samples
        c[:len(seed)] = seed
    for _ in range(it):
        lab = ((x[:, None] - c[None]) ** 2).sum(2).argmin(1)
        fixed = 0 if seed is None else len(seed)  # design colours stay exact; only the rest move
        c = np.array([c[i] if i < fixed or not (lab == i).any() else x[lab == i].mean(0) for i in range(k)])
    return c


def clean(mask):
    """Drop isolated foreground pixels (JPEG specks)."""
    p = np.pad(mask, 1)
    nb = sum(np.roll(np.roll(p, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
             if dy or dx)[1:-1, 1:-1]
    return mask & (nb >= 2)


def shift(img, dx, dy):
    out = np.zeros_like(img)
    h, w = img.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = img[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def align(ours, theo, r=8):
    """Shift that best overlaps our silhouette with Theo's (IoU), ties -> smallest move."""
    m, t = ours[..., 3] > 0, theo[..., 3] > 0
    best = None
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            s = shift(m, dx, dy)
            if s.sum() < m.sum():  # never push pixels off the frame
                continue
            iou = (s & t).sum() / max((s | t).sum(), 1)
            score = (iou, -abs(dx) - abs(dy))
            if best is None or score > best[0]:
                best = (score, dx, dy)
    return best[1], best[2]


# Theo's colours in the Chapter 5 crystal frames -> Claude-chan's palette (hair, skin, dress);
# his shirt and trousers -> her white dress (2026-12-17)
CRYSTAL = {'2a140e': 'a8462c', '331e16': 'e37b33', '45283c': 'b45c33', '873724': 'fcc4a2',
           '37946e': 'f7f1e6', 'df7126': 'e37b33', '306082': 'd9cdbb', '3f3f74': '474265',
           '42505f': 'b45c33', '677788': 'e5823a'}


def crystal(van, out_dir):
    """Theo is only a few pixels in the crystal and lying beside it, so recolour him in place."""
    src, dst = os.path.join(van, 'theoCrystal'), os.path.join(out_dir, 'theoCrystal')
    os.makedirs(dst, exist_ok=True)
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    for f in image_files(src):
        a = np.array(Image.open(os.path.join(src, f)).convert('RGBA'))
        todo = {} if f == 'pedestal.png' else CRYSTAL  # no Theo in the pedestal; copy it as is
        inside = f == 'idle00.png' or f < 'shatter09.png'  # Theo still inside the crystal
        for old, new in todo.items():
            if inside and old == '3f3f74':  # also the crystal's own shading
                continue
            a[(a[..., :3] == rgb(old)).all(2) & (a[..., 3] > 0), :3] = rgb(new)
        Image.fromarray(a, 'RGBA').save(os.path.join(dst, f))


def fill_holes(img, colour=(255, 255, 255, 255)):
    """Make transparent pixels that the border can't reach (enclosed holes) opaque."""
    h, w = img.shape[:2]
    out = img[..., 3] == 0
    seen = np.zeros_like(out)
    stack = [(y, x) for y in range(h) for x in (0, w - 1)] + [(y, x) for x in range(w) for y in (0, h - 1)]
    while stack:
        y, x = stack.pop()
        if 0 <= y < h and 0 <= x < w and out[y, x] and not seen[y, x]:
            seen[y, x] = True
            stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    img = img.copy()
    img[out & ~seen] = colour
    return img


# frames whose white parts the sheet sampler dropped as background:
# theo132 is the selfie flash, where the phone screen is white
FLASH = ['theo132']


def main():
    van, kit, mod = sys.argv[1:]
    plan = json.load(open(os.path.join(kit, 'plan.json')))
    frames = {}  # name -> (blocks, bg)
    for n, sh in enumerate(plan['sheets'], 1):
        res = os.path.join(kit, 'results', f'result_{n:02d}.jpg')
        alts = [os.path.join(kit, 'results', f'clean_{n:02d}.{e}') for e in ('jpg', 'png')]
        res = next((c for c in alts if os.path.exists(c)), res)  # Nano Banana clean-up, if any
        a = np.array(Image.open(res).convert('RGB')).astype(float)
        for name, box in zip(sh['frames'], find_cells(a, len(sh['frames']))):
            if '/' in name:  # sheet 20 (crystal) came back off-scale; the crystal is recoloured instead
                continue
            frames[name] = sample_blocks(a, box)
        print(f'sheet {n:02d}: {len(sh["frames"])} cells')
    # palette: k-means over block medians, seeded with the design colours
    allpx = np.array([np.median(b, 0) for bl, _ in frames.values() for b in bl.values()])
    green = (allpx[:, 1] > allpx[:, 0] + 60) & (allpx[:, 1] > allpx[:, 2] + 60)  # phone screen
    seed = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in DESIGN], float)
    c = kmeans(allpx[~green], K, seed=seed)
    if green.any():
        c = np.vstack([c, np.median(allpx[green], 0)])
    c = np.clip(np.round(c), 0, 255)
    c[c.sum(1) < 150] = 0  # near-black -> one pure black outline colour
    eye = int(((c - seed[10]) ** 2).sum(1).argmin())
    protect = {int(i) for i in np.nonzero(c.sum(1) == 0)[0]} | {eye}
    out_dir = os.path.join(mod, 'Graphics/Atlases/Gameplay/ClaudeChan')
    done = {}
    for name, (blocks, bg) in frames.items():
        idx = despeckle(vote(blocks, bg, c), protect, c)
        q = np.where(idx[..., None] >= 0, c[np.maximum(idx, 0)], 0)
        rgba = np.dstack([q, np.where(clean(idx >= 0), 255, 0)]).astype(np.uint8)
        rgba[rgba[..., 3] == 0] = 0
        theo = np.array(Image.open(os.path.join(van, 'theo', name + '.png')).convert('RGBA'))
        dx, dy = align(rgba, theo)
        done[name] = shift(rgba, dx, dy)
    for name in FLASH:
        done[name] = fill_holes(done[name])
    os.makedirs(os.path.join(out_dir, 'theo'), exist_ok=True)
    for name, img in done.items():
        if '/' not in name:
            Image.fromarray(img, 'RGBA').save(os.path.join(out_dir, 'theo', name + '.png'))
    for name, canon in plan['repeats'].items():
        Image.fromarray(done[canon], 'RGBA').save(os.path.join(out_dir, 'theo', name + '.png'))
    crystal(van, out_dir)
    print(len(done), 'drawn,', len(plan['repeats']), 'repeats,', len(np.unique(c, axis=0)), 'colours')


if __name__ == '__main__':
    main()

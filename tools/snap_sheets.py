"""Shared by build_collectibles.py and build_npc_sprites.py: read a Nano Banana sheet drawn on the
guide of make_boss_kit.sheet() (labelled cells, 8x pixel grid) back into sprite frames.

cells(a, n, w, h): finds the n cells (dark borders, as build_boss_sprites.find_cells) for frames of
w x h px; frame(a, cell, w, h): every sprite pixel is the median of the middle of its square, the
light grey grid background becomes transparent (unquantised RGB). quantise(frames, k): one shared
palette for all frames of a character (k-means), so the colours don't flicker between frames.
place(fr, box, vanilla, size): paste at the guide's crop box, nudged up to 3 px to overlap vanilla.
"""
import numpy as np

from build_boss_sprites import find_cells
from build_theo_sprites import kmeans

COLS, Z = 3, 8


def cells(a, n, w, h):
    cols = min(COLS, n)
    gw = max(cols * (w * Z + 16) + 16, 1100)     # the guide's width (make_boss_kit.sheet)
    s = a.shape[1] / gw
    dark = a.sum(2) < 250
    out = []
    for x0, y0, x1, y1 in find_cells(a, n, w * Z * s * 1.1, h * Z * s * .9):
        # find_cells stops inside the cell's border line, which the guide draws on the cell's own
        # outer pixels: grow each side by that line's measured thickness
        def thick(get, lim):
            k = 0
            while k < lim and get(k).mean() > .6:
                k += 1
            return k
        lim = int(4 * s) + 2
        l = thick(lambda k: dark[y0:y1, max(x0 - 1 - k, 0)], lim)
        r = thick(lambda k: dark[y0:y1, min(x1 + k, a.shape[1] - 1)], lim)
        t = thick(lambda k: dark[max(y0 - 1 - k, 0), x0:x1], lim)
        b = thick(lambda k: dark[min(y1 + k, a.shape[0] - 1), x0:x1], lim)
        out.append((x0 - l, y0 - t, x1 + r, y1 + b))
    return out


def grow(x, op):
    """3x3 dilation (op=logical_or) or erosion (op=logical_and) of a bool mask"""
    p = np.pad(x, 1, constant_values=op is np.logical_and)
    out = p[1:-1, 1:-1].copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out = op(out, p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx])
    return out


def phase(a, cell, w, h):
    """offset (dy, dx) of the drawing's own pixel grid within the cell: the shift that makes the
    squares most uniform (the model does not always draw exactly on the guide's grid lines)"""
    x0, y0, x1, y1 = cell
    pw, ph = (x1 - x0) / w, (y1 - y0) / h
    g = a.astype(float).sum(2)
    best = None
    for dy in range(-int(ph // 2), int(ph // 2) + 1, 2):
        for dx in range(-int(pw // 2), int(pw // 2) + 1, 2):
            tot = 0.0
            for j in range(h):
                ya, yb = y0 + dy + int((j + .1) * ph), y0 + dy + int((j + .9) * ph)
                if ya < 0 or yb > g.shape[0]:
                    continue
                for i in range(w):
                    xa, xb = x0 + dx + int((i + .1) * pw), x0 + dx + int((i + .9) * pw)
                    if xa < 0 or xb > g.shape[1]:
                        continue
                    tot += g[ya:yb, xa:xb].var()
            if best is None or tot < best[0]:
                best = (tot, dy, dx)
    return best[1], best[2]


def sample(a, cell, w, h):
    """Plain read-back of an opaque picture: the median of the middle of each grid square (RGB)."""
    x0, y0, x1, y1 = cell
    pw, ph = (x1 - x0) / w, (y1 - y0) / h
    oy, ox = phase(a, cell, w, h)
    c = np.pad(a.astype(float), ((40, 40), (40, 40), (0, 0)), mode='edge')[
        y0 + 40 + oy:y1 + 40 + oy, x0 + 40 + ox:x1 + 40 + ox]
    px = np.zeros((h, w, 3))
    for j in range(h):
        for i in range(w):
            ya, yb = int((j + .25) * ph), int((j + .75) * ph) + 1
            xa, xb = int((i + .25) * pw), int((i + .75) * pw) + 1
            px[j, i] = np.median(c[ya:yb, xa:xb].reshape(-1, 3), 0)
    return px


def frame(a, cell, w, h):
    """Background = pixels reachable from the frame edge through light, low-saturation pixels (the
    grey/lavender grid), so a white object inside its dark outline stays even if it is as light as
    the grid."""
    x0, y0, x1, y1 = cell
    pw, ph = (x1 - x0) / w, (y1 - y0) / h
    oy, ox = phase(a, cell, w, h)
    c = np.pad(a.astype(float), ((40, 40), (40, 40), (0, 0)), mode='edge')[
        y0 + 40 + oy:y1 + 40 + oy, x0 + 40 + ox:x1 + 40 + ox]
    px = np.zeros((h, w, 3))
    for j in range(h):
        for i in range(w):
            ya, yb = int((j + .25) * ph), int((j + .75) * ph) + 1
            xa, xb = int((i + .25) * pw), int((i + .75) * pw) + 1
            px[j, i] = np.median(c[ya:yb, xa:xb].reshape(-1, 3), 0)
            whole = c[int(j * ph):int((j + 1) * ph), int(i * pw):int((i + 1) * pw)].reshape(-1, 3)
            dark = whole.sum(1) < 220
            edge = j in (0, h - 1) or i in (0, w - 1)   # those squares touch the cell's border line
            if not edge and dark.mean() > .3 and px[j, i].sum() >= 220:   # a thin outline off centre
                px[j, i] = np.median(whole[dark], 0)
    ring = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    bg = np.median(ring[ring.sum(1) > 300], 0) if (ring.sum(1) > 300).any() else np.median(ring, 0)
    like = (np.abs(px - bg).max(2) < 40) & (px.max(2) - px.min(2) < 40) & (px.min(2) > bg.min() - 45)
    dark = px.sum(2) < 220
    wall = grow(dark, np.logical_or)            # the outline grown by 1 px: no flood through gaps
    cand = like.copy()
    like &= ~wall
    seen = np.zeros((h, w), bool)
    stack = [(j, i) for j in range(h) for i in (0, w - 1)] + [(j, i) for i in range(w) for j in (0, h - 1)]
    while stack:
        j, i = stack.pop()
        if 0 <= j < h and 0 <= i < w and not seen[j, i] and like[j, i]:
            seen[j, i] = True
            stack += [(j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)]
    for _ in range(2):   # grid pixels just outside the outline (the wall kept the flood off them)
        seen |= cand & ~dark & grow(seen, np.logical_or)
    out = np.zeros((h, w, 4), float)
    out[..., :3] = px
    out[..., 3] = np.where(seen, 0, 255)
    return out


def quantise(frames, k=24, keep=()):
    """frames: {name: HxWx4 float}; keep: exact colours that must survive (e.g. vanilla effects)"""
    px = np.concatenate([f[f[..., 3] > 0][:, :3] for f in frames.values()])
    pal = kmeans(px, min(k, len(np.unique(px.round(), axis=0))))
    if keep:
        pal = np.concatenate([pal, np.array(keep, float)])
    out = {}
    for name, f in frames.items():
        q = np.zeros(f.shape, np.uint8)
        m = f[..., 3] > 0
        idx = ((f[m][:, None, :3] - pal[None]) ** 2).sum(-1).argmin(1)
        q[m, :3] = pal[idx].round().astype(np.uint8)
        q[m, 3] = 255
        out[name] = q
    return out


def place(fr, box, vanilla, size):
    W, H = size
    va = vanilla[..., 3] > 0
    best = None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            x, y = box[0] + dx, box[1] + dy
            if x < 0 or y < 0 or x + fr.shape[1] > W or y + fr.shape[0] > H:
                continue
            m = np.zeros((H, W), bool)
            m[y:y + fr.shape[0], x:x + fr.shape[1]] = fr[..., 3] > 0
            score = (m & va).sum() / max((m | va).sum(), 1) - .002 * (abs(dx) + abs(dy))
            if best is None or score > best[0]:
                best = (score, x, y)
    out = np.zeros((H, W, 4), np.uint8)
    _, x, y = best
    out[y:y + fr.shape[0], x:x + fr.shape[1]] = fr
    return out, best

"""Build the checkpoint pictures (Checkpoints atlas) from the Nano Banana sheets into mod_story/.

usage: build_checkpoints.py <results dir> [<preview.png>] [--plan <plan file in docs/checkpoint_kit>]

Sheets and pictures from docs/checkpoint_kit/plan.json (tools/make_checkpoint_kit.py). Each cell
is read back to 120x80 pixels. Only what the redraw changed clearly is taken (connected areas of
at least MIN_AREA pixels that differ from vanilla, grown by one pixel): that is the swapped
characters. Everything else, and the alpha (the rounded mask), stays vanilla. Taken pixels snap
to the picture's own colours plus our cast's sprite colours.
A plan sheet may list "boxes" per picture (tools/make_checkpoint_fix_kit.py): then only changes
inside those boxes are taken.
Writes mod_story/Graphics/Atlases/Checkpoints/<name>.png.
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celeste_data import image_files  # noqa: E402
import snap_sheets as snap  # noqa: E402
from make_boss_kit import Z, COLS, LH  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAN = os.path.join(ROOT, 'vanilla', 'story', 'Checkpoints')
OUT = os.path.join(ROOT, 'mod_story', 'Graphics', 'Atlases', 'Checkpoints')
GP = os.path.join(ROOT, 'mod', 'Graphics', 'Atlases', 'Gameplay')
CAST = ['DeepSeekChan/player', 'DeepSeekChan/badeline', 'ClaudeChan/theo', 'GPTChan/oldlady', 'GeminiChan/oshiro']
HAIR = [(38, 52, 120), (62, 95, 190), (120, 170, 230), (233, 128, 50), (196, 92, 34)]   # navy/sky, orange
DIFF, MIN_AREA = 60, 6


def cast_palette():
    cols = set(HAIR)
    for d in CAST:
        for f in image_files(os.path.join(GP, d))[:40]:
            a = np.asarray(Image.open(os.path.join(GP, d, f)).convert('RGBA'))
            cols |= {tuple(c) for c in a[a[..., 3] > 0][:, :3]}
    return cols


def components(m):
    h, w = m.shape
    lab = np.zeros((h, w), int)
    n = 0
    for y in range(h):
        for x in range(w):
            if m[y, x] and not lab[y, x]:
                n += 1
                st = [(y, x)]
                lab[y, x] = n
                while st:
                    j, i = st.pop()
                    for jj in range(j - 1, j + 2):
                        for ii in range(i - 1, i + 2):
                            if 0 <= jj < h and 0 <= ii < w and m[jj, ii] and not lab[jj, ii]:
                                lab[jj, ii] = n
                                st.append((jj, ii))
    return lab, n


def merge(van, ours, extra, boxes=None):
    rgb = van[..., :3].astype(int)
    solid = snap.grow(van[..., 3] >= 250, np.logical_and)   # not the rounded mask edge
    solid[[0, -1], :] = solid[:, [0, -1]] = False           # nor the cell's border line
    diff = (np.abs(ours - rgb).max(2) > DIFF) & solid
    if boxes:
        inside = np.zeros_like(diff)
        for x0, y0, x1, y1 in boxes:
            inside[y0:y1, x0:x1] = True
        solid &= inside
        diff &= inside
    lab, n = components(diff)
    keep = np.zeros_like(diff)
    for k in range(1, n + 1):
        if (lab == k).sum() >= MIN_AREA:
            keep |= lab == k
    keep = snap.grow(keep, np.logical_or) & solid
    pal = np.array(sorted({tuple(c) for c in rgb.reshape(-1, 3)} | extra), float)
    out = van.copy()
    if keep.any():
        p = ours[keep]
        idx = ((p[:, None, :] - pal[None]) ** 2).sum(2).argmin(1)
        out[keep, :3] = pal[idx].astype(np.uint8)
    return out, keep.mean()


def opaque_cells(a, n, w, h):
    """Cells of opaque pictures: from the guide's layout (make_boss_kit.sheet) scaled to the
    result, each refined to the non-white box around its expected place."""
    W, H = w * Z, h * Z
    cols = min(COLS, n)
    rows = (n + cols - 1) // cols
    gw, gh = max(cols * (W + 16) + 16, 1100), rows * (H + LH + 16) + 60
    sx, sy = a.shape[1] / gw, a.shape[0] / gh
    ink = a.min(2) < 225
    out = []
    for k in range(n):
        r, c = divmod(k, cols)
        x0, y0 = (16 + c * (W + 16)) * sx, (60 + r * (H + LH + 16) + LH) * sy
        x1, y1 = x0 + W * sx, y0 + H * sy
        m = int(12 * max(sx, sy))
        X0, Y0 = max(int(x0) - m, 0), max(int(y0) - m, 0)
        win = ink[Y0:int(y1) + m, X0:int(x1) + m]
        cs, rs = win.mean(0) > .5, win.mean(1) > .5   # columns/rows mostly covered by the picture
        xs, ys = np.nonzero(cs)[0], np.nonzero(rs)[0]
        if len(xs) and len(ys):
            out.append((X0 + xs[0], Y0 + ys[0], X0 + xs[-1] + 1, Y0 + ys[-1] + 1))
        else:
            out.append((int(x0), int(y0), int(x1), int(y1)))
    return out


def main():
    args = sys.argv[1:]
    plan_name = 'plan.json'
    if '--plan' in args:
        i = args.index('--plan'); plan_name = args[i + 1]; del args[i:i + 2]
    res = args[0]
    preview = args[1] if len(args) > 1 else None
    plan = json.load(open(os.path.join(ROOT, 'docs', 'checkpoint_kit', plan_name)))
    extra = cast_palette()
    os.makedirs(OUT, exist_ok=True)
    done, tiles = [], []
    for sh in plan['sheets']:
        f = os.path.join(res, sh['sheet'] + '.png')
        if not os.path.exists(f):
            print('missing', sh['sheet'])
            continue
        a = np.array(Image.open(f).convert('RGB'))
        w, h = sh['size']
        for name, c in zip(sh['frames'], opaque_cells(a, len(sh['frames']), w, h)):
            big = np.array(Image.open(os.path.join(VAN, name + '.png')).convert('RGBA'))
            k = big.shape[1] // w                      # 1, or 6 for the four 720x480 pictures
            van = big[k // 2::k, k // 2::k][:h, :w]
            out, frac = merge(van, snap.sample(a, c, w, h), extra, sh.get('boxes', {}).get(name))
            if k > 1:   # back to 6x; unchanged pixels and the alpha stay the stored ones
                up = out.repeat(k, 0).repeat(k, 1)
                changed = (np.abs(out.astype(int) - van).max(2) > 0).repeat(k, 0).repeat(k, 1)
                big[changed, :3] = up[changed, :3]
                out = big
            Image.fromarray(out).save(os.path.join(OUT, name + '.png'))
            done.append((name, round(float(frac), 3)))
            tiles.append((van, out[k // 2::k, k // 2::k] if k > 1 else out))
    print(len(done), 'pictures;', 'changed fraction:', done)
    if preview and tiles:
        Z, cols = 3, 6
        rows = (len(tiles) + cols - 1) // cols
        s = Image.new('RGBA', (cols * 250 * Z // 2, rows * 85 * Z), (30, 30, 36, 255))
        for k, (v, o) in enumerate(tiles):
            x, y = (k % cols) * 250 * Z // 2, (k // cols) * 85 * Z
            for j, im in enumerate((v, o)):
                s.alpha_composite(Image.fromarray(im).resize((120 * Z // 2 * 1, 80 * Z // 2), Image.NEAREST),
                                  (x + j * (122 * Z // 2), y))
        s.save(preview)


if __name__ == '__main__':
    main()

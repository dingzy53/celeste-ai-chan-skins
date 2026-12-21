"""Contact sheet approximating in-game look: hair chain + bangs (tinted) behind the body.
usage: preview.py <frames dir> <Sprites.xml> <out.png> <hex colour> anim [anim...]"""
import sys, os, glob
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from build_skin import load_hair_meta

d, sx, out, col, *anims = sys.argv[1:]
col = tuple(int(col[i:i + 2], 16) for i in (0, 2, 4))
meta = load_hair_meta(sx)['player']
bangs = Image.open(os.path.join(d, 'bangs00.png')).convert('RGBA')
hair = Image.open(os.path.join(d, 'hair00.png')).convert('RGBA')
S, L = 6, 6


def tint(im, c, black=False):
    px = im.load(); im = im.copy(); q = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                q[x, y] = (0, 0, 0, a) if black else (r * c[0] // 255, g * c[1] // 255, b * c[2] // 255, a)
    return im


def head(canvas, ox, oy, ax, ay):
    layers = []
    for i in range(L - 1, 0, -1):
        s = 1 - 0.75 * i / (L - 1)
        sz = max(2, round(10 * s))
        hm = hair.resize((sz, sz), Image.NEAREST)
        layers.append((hm, ax - i * 1.2 - sz / 2, ay + i * 0.9 - sz / 2 + 1))
    layers.append((bangs, ax - 7, ay - 8))
    for im, x, y in layers:  # outline pass
        k = tint(im, None, True)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            canvas.alpha_composite(k, (int(ox + x + dx), int(oy + y + dy)))
    for im, x, y in layers:
        canvas.alpha_composite(tint(im, col), (int(ox + x), int(oy + y)))


rows = [sorted(glob.glob(os.path.join(d, a + '[0-9][0-9].png'))) or sorted(glob.glob(os.path.join(d, a + '.png'))) for a in anims]
W = max(len(r) for r in rows) * 34
sheet = Image.new('RGBA', (W, 34 * len(rows)), (120, 132, 160, 255))
for j, (a, r) in enumerate(zip(anims, rows)):
    for i, f in enumerate(r):
        hm = meta.get(a)
        if hm and i < len(hm) and hm[i]:
            head(sheet, i * 34, j * 34, 16 + hm[i][0], 23 + hm[i][1])
        sheet.alpha_composite(Image.open(f).convert('RGBA'), (i * 34, j * 34))
sheet.resize((sheet.width * S, sheet.height * S), Image.NEAREST).save(out)

"""Mom on the phone (general skin LiangMomPhone): a dark silhouette instead of a face.

usage: build_mom_silhouette.py <silhouette png> [<mod root>] [--preview FILE]
  <silhouette png>  black figure on flat green; white lines trace the "shh" hand and the microphones
                    (Nano Banana from the user's pose photo with docs/mom_kit/prompt.txt; kept in ref/mom/,
                    not committed). A plain black-on-green outline works too.
Writes the 14 frames vanilla's portrait_mom_phone uses (normal00-06, concerned00-06, 160x160,
opaque like vanilla) and LiangMom/xml/Portraits.xml (vanilla's timing, path changed). No face,
so blink and talk frames are the same picture; the game's phone static still plays over it.
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = 160
BG_TOP, BG_BOTTOM = (58, 72, 104), (34, 40, 62)   # dusk-blue phone screen, darker at the bottom
FIGURE = (14, 16, 24)
RIM = (96, 114, 156)                               # 1 px light edge so the head reads on the dark screen
INNER = (50, 60, 88)                               # the hand and microphone heads, a shade lighter than the figure

XML = """<?xml version="1.0" encoding="utf-8" ?>
<Sprites>
  <portrait_mom_phone path="LiangMom/momph/" sfx="mom" phonestatic="mom" glitchy="true">
    <Center />

    <sfxs>
      <normal index="1"/>
      <concerned index="2"/>
    </sfxs>

    <Anim id="idle_normal" path="normal" delay="0.1" frames="0*6" goto="idle_normal:5,idle_normal_blink"/>
    <Anim id="idle_normal_blink" path="normal" delay="0.08" frames="0-1,2*2,3" goto="idle_normal"/>
    <Loop id="talk_normal" path="normal" delay="0.2" frames="4,6,5,0" />

    <Anim id="idle_concerned" path="concerned" delay="0.1" frames="0*6" goto="idle_concerned:5,idle_concerned_blink"/>
    <Anim id="idle_concerned_blink" path="concerned" delay="0.08" frames="0-1,2*2,3" goto="idle_concerned"/>
    <Loop id="talk_concerned" path="concerned" delay="0.2" frames="4,6,5,0" />
  </portrait_mom_phone>
</Sprites>
"""


def components(m):
    """4-connected components of a bool mask (no scipy here): list of index arrays, largest first."""
    h, w = m.shape
    lab = np.full(m.shape, -1, int)
    comps = []
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0] >= 0:
            continue
        k = len(comps)
        stack, pts = [(y0, x0)], []
        lab[y0, x0] = k
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and lab[yy, xx] < 0:
                    lab[yy, xx] = k
                    stack.append((yy, xx))
        comps.append(np.array(pts))
    return sorted(comps, key=len, reverse=True)


def masks(path):
    """Figure, outline and inner-part masks at portrait size from a green / black / white mask image.
    Black = figure; white lines trace the hand and the microphones. The lines and the black areas they cut
    off from the body (inside the hand, the microphone heads) become one shape per part, drawn a shade
    lighter with a single outline."""
    im = Image.open(path).convert('RGB')
    work = 4 * SIZE / max(im.size) * 1.6        # ~4 working pixels per portrait pixel after the crop
    im = im.resize((round(im.width * work), round(im.height * work)), Image.BOX)
    a = np.asarray(im).astype(int)
    green = (a[..., 1] > 150) & (a[..., 0] < 110) & (a[..., 2] < 110)
    white = (a.min(-1) > 120) & ~green          # BOX-averaged lines stay grey-white: keep them as barriers
    black = ~green & ~white
    parts = components(black)
    body = np.zeros(black.shape, bool)
    body[tuple(parts[0].T)] = True
    inner = white.copy()                         # the traced shapes: their lines plus what the lines enclose
    for c in parts[1:]:
        inner[tuple(c.T)] = True
    fig = ~green
    # a head-and-shoulders close-up like vanilla's framing: as wide as the body (the stands reaching the
    # edges don't count), from just above the head; whatever is below the picture continues as figure
    ys, xs = np.nonzero(body)
    x0, x1 = xs.min(), xs.max() + 1
    side = x1 - x0
    y0 = max(0, ys.min() - side // 14)

    def square(m):
        c = np.zeros((side, side), bool)
        part = m[y0:y0 + side, x0:x1]
        c[:part.shape[0]] = part
        if part.shape[0] < side:
            c[part.shape[0]:] = part[-1:]
        return c

    def shrink(m, thr):
        f = np.asarray(Image.fromarray((m * 255).astype('uint8')).resize((SIZE, SIZE), Image.BOX)) / 255
        return f > thr
    return shrink(square(fig), 0.5), shrink(square(inner), 0.35)


def frame(fig, inner):
    t = np.linspace(0, 1, SIZE)[:, None, None]
    bg = (np.array(BG_TOP) * (1 - t) + np.array(BG_BOTTOM) * t).repeat(SIZE, 1)
    img = bg.copy()
    img[fig] = FIGURE
    img[inner & fig] = INNER

    def edge(m):
        return m & ~np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MinFilter(3))).astype(bool)
    img[edge(fig) | edge(inner & fig)] = RIM
    return Image.fromarray(img.round().astype('uint8')).convert('RGBA')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    preview = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
    if preview in args:
        args.remove(preview)
    src = args[0]
    mod = args[1] if len(args) > 1 else os.path.join(ROOT, 'mod')
    img = frame(*masks(src))
    d = os.path.join(mod, 'Graphics', 'Atlases', 'Portraits', 'LiangMom', 'momph')
    os.makedirs(d, exist_ok=True)
    for kind in ('normal', 'concerned'):
        for i in range(7):
            img.save(os.path.join(d, f'{kind}{i:02d}.png'))
    x = os.path.join(mod, 'Graphics', 'LiangMom', 'xml')
    os.makedirs(x, exist_ok=True)
    with open(os.path.join(x, 'Portraits.xml'), 'w', encoding='utf-8') as fh:
        fh.write(XML)
    if preview:
        img.resize((SIZE * 3, SIZE * 3), Image.NEAREST).save(preview)
    print(f'14 frames -> {os.path.relpath(d, ROOT)}')


if __name__ == '__main__':
    main()

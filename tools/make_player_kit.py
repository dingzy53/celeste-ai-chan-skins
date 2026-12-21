"""Render 12 player poses with the code-drawn hair (approximation) as an 8x pixel-grid sheet.

usage: make_player_kit.py <out dir>
Writes 01_madeline_poses.png (vanilla) and 02_current_deepseek_skin.png (our skin), used as
references for an AI redraw of the player skin.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from build_skin import load_hair_meta
from PIL import Image, ImageDraw, ImageFont
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from celeste_data import font as load_font  # noqa: E402

POSES = [('idle', 'idle', 0), ('walk', 'walk', 3), ('run', 'runFast', 3), ('jump', 'jumpFast', 0),
         ('fall', 'fall', 2), ('dash', 'dash', 1), ('climb', 'climb', 3), ('duck', 'duck', None),
         ('wall slide', 'slide', 0), ('push', 'push', 4), ('look up', 'lookUp', 3), ('edge (balancing)', 'edge', 2)]
meta = load_hair_meta('vanilla/Sprites.xml')['player']
font = load_font(22)


def tint(im, c, black=False):
    im = im.copy(); q = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = q[x, y]
            if a:
                q[x, y] = (0, 0, 0, a) if black else (r * c[0] // 255, g * c[1] // 255, b * c[2] // 255, a)
    return im


def render(d, anim, i, col, boff):
    bangs = Image.open(f'{d}/bangs00.png').convert('RGBA'); hair = Image.open(f'{d}/hair00.png').convert('RGBA')
    c = Image.new('RGBA', (32, 32))
    hm = meta.get(anim); j = i or 0
    if hm and j < len(hm) and hm[j]:
        ax, ay = 16 + hm[j][0], 23 + hm[j][1]; layers = []
        for k in range(5, 0, -1):
            s = 1 - 0.75 * k / 5; sz = max(2, round(10 * s))
            layers.append((hair.resize((sz, sz), Image.NEAREST), ax - k * 1.2 - sz / 2, ay + k * 0.9 - sz / 2 + 1))
        layers.append((bangs, ax - boff[0], ay - boff[1]))
        for im, x, y in layers:
            k = tint(im, None, True)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.alpha_composite(k, (int(x + dx), int(y + dy)))
        for im, x, y in layers:
            c.alpha_composite(tint(im, col), (int(x), int(y)))
    name = f'{anim}{i:02d}.png' if i is not None else f'{anim}.png'
    c.alpha_composite(Image.open(f'{d}/{name}').convert('RGBA'))
    return c


def sheet(d, col, boff, title, path, box=False):
    Z, W, LH, cols = 8, 256, 34, 4
    s = Image.new('RGB', (cols * (W + 16) + 16, 3 * (W + LH + 16) + 60), (255, 255, 255)); dr = ImageDraw.Draw(s)
    dr.text((16, 16), title, fill=(0, 0, 0), font=font)
    for k, (lab, a, i) in enumerate(POSES):
        r, cc = divmod(k, cols); x = 16 + cc * (W + 16); y = 60 + r * (W + LH + 16)
        dr.text((x, y), f'{k + 1}. {lab}', fill=(0, 0, 0), font=font)
        g = Image.new('RGBA', (W, W), (236, 236, 240, 255)); gd = ImageDraw.Draw(g)
        for t in range(0, W + 1, Z):
            gd.line([(t, 0), (t, W)], fill=(210, 210, 220, 255)); gd.line([(0, t), (W, t)], fill=(210, 210, 220, 255))
        fr = render(d, a, i, col, boff)
        g.alpha_composite(fr.resize((W, W), Image.NEAREST)); gd = ImageDraw.Draw(g)
        if k == 0 and box:
            bb = fr.getbbox(); gd.rectangle([bb[0] * Z, bb[1] * Z, bb[2] * Z - 1, bb[3] * Z - 1], outline=(230, 30, 30, 255), width=3)
            print('idle size', bb[2] - bb[0], 'x', bb[3] - bb[1])
        gd.rectangle([0, 0, W - 1, W - 1], outline=(60, 60, 70, 255), width=2)
        s.paste(g, (x, y + LH))
    s.save(path)


if __name__ == '__main__':
    O = sys.argv[1]
    sheet('vanilla/characters/player', (0xac, 0x32, 0x32), (2, 3), 'Madeline (Celeste): 32x32 px frames at 8x. Red box = her size.',
          f'{O}/01_madeline_poses.png', box=True)
    sheet('mod/Graphics/Atlases/Gameplay/DeepSeekChan/player', (0x3e, 0x5c, 0xc8), (7, 8),
          'Current DeepSeek-chan skin (to improve): same frames.', f'{O}/02_current_deepseek_skin.png')

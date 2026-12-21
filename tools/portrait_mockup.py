"""Approximate Celeste dialogue mockups to compare portrait candidates (not in-game rendering).
usage: portrait_mockup.py <out.png>"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from celeste_data import font as load_font  # noqa: E402

FONT = load_font(46, 'cjk')
SMALL = load_font(34, 'cjk')
TB = 'vanilla/portraits/textbox/'
W, H, P = 1695, 272, 240
P_ = 'src/deepseek-chan-meme-pack/previews/'
COMIC = 'ref/moegirl/DeepSeek娘与Claude娘.webp'


def crop(path, box):
    return Image.open(path).convert('RGBA').crop(box)


def box(textbox, portrait, text, right):
    tb = Image.open(TB + textbox).convert('RGBA').resize((W, H), Image.LANCZOS)
    por = portrait.resize((P, P), Image.LANCZOS)
    if right:  # Celeste mirrors portraits shown on the right
        por = ImageOps.mirror(por)
    x = W - P - 24 if right else 24
    frame = Image.new('RGBA', (P + 6, P + 6), (10, 10, 20, 255))
    tb.alpha_composite(frame, (x - 3, (H - P) // 2 - 3))
    tb.alpha_composite(por, (x, (H - P) // 2))
    d = ImageDraw.Draw(tb)
    tx = 60 if right else P + 70
    d.text((tx, 100), text, font=FONT, fill=(255, 255, 255))
    return tb


def row(label, theo, mad):
    r = Image.new('RGBA', (W, 2 * H + 90), (24, 22, 34, 255))
    ImageDraw.Draw(r).text((10, 10), label, font=SMALL, fill=(255, 220, 120))
    r.alpha_composite(box('theo.png', theo, '你好，小旅行家！', False), (0, 60))
    r.alpha_composite(box('madeline.png', mad, '噢...你好。', True), (0, 60 + H + 20))
    return r


rows = [
    row('Vanilla (current game)',
        Image.open('vanilla/portraits/theo/normal00.png').convert('RGBA'),
        Image.open('vanilla/portraits/madeline/distracted00.png').convert('RGBA')),
    # comic you picked: Claude faces left -> mirror so she faces the text from the left
    row('Option A: crops from the comic you picked (one angry face each)',
        ImageOps.mirror(crop(COMIC, (440, 150, 740, 450))),
        crop(COMIC, (80, 120, 380, 420))),
    row('Option B: calm faces from other community art (Claude ref sheet + meme #007)',
        crop('ref/moegirl/Claude娘.jpg', (900, 250, 1700, 1050)),
        crop(P_ + '007.webp', (0, 0, 512, 509))),
]
out = Image.new('RGBA', (W, sum(r.height for r in rows)))
y = 0
for r in rows:
    out.alpha_composite(r, (0, y)); y += r.height
out.convert('RGB').save(sys.argv[1])

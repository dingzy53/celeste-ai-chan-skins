"""Build the files to upload to ChatGPT when generating dialogue portraits.

usage: make_portrait_kit.py <Celeste Content/Graphics/Atlases/Portraits> <out dir>

Writes (all gitignored: they contain vanilla game art and third-party fan art):
  refs/deepseek_board.png, refs/claude_board.png   character reference boards
  guides/<sheet>.png                               vanilla frames laid out in the SAME grid
                                                   the prompt asks for (expression guide only)
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from celeste_data import font as load_font  # noqa: E402
sys.path.insert(0, os.path.dirname(__file__))
from unpack_atlas import read_data

FONT = load_font(26)
STD = [0, 1, 2, 4, 5, 6]          # eyes open / half / closed, talk mouths 1-3
# sheet id -> (vanilla dir, emotion, [frame per grid cell, row-major]; None = empty cell)
SHEETS = {
    # DeepSeek-chan  <- Madeline
    'ds_normal':        ('madeline', 'normal', STD),
    'ds_distracted':    ('madeline', 'distracted', STD),
    'ds_sad':           ('madeline', 'sad', STD),
    'ds_sadder':        ('madeline', 'sadder', STD),
    'ds_deadpan':       ('madeline', 'deadpan', [0, 1, 2, 4, 5, 8]),
    'ds_determined':    ('madeline', 'determined', STD),
    'ds_determinedclosed': ('madeline', 'determined', [7, 8, 9, 10]),
    'ds_surprised':     ('madeline', 'surprised', STD),
    'ds_upset':         ('madeline', 'upset', STD),
    'ds_angry':         ('madeline', 'angry', STD),
    'ds_panic':         ('madeline', 'panic', [0, 1, 2, 3, 4, None]),
    'ds_peaceful':      ('madeline', 'peaceful', [0, 1, 2, 3]),
    'ds_together':      ('madeline', 'together', STD),
    # DeepSeek-chan on the phone <- madelineph
    'dsph_normal':      ('madelineph', 'normal', STD),
    'dsph_distracted':  ('madelineph', 'distracted', STD),
    'dsph_sad':         ('madelineph', 'sad', STD),
    'dsph_surprised':   ('madelineph', 'surprised', STD),
    'dsph_upset':       ('madelineph', 'upset', STD),
    'dsph_angry':       ('madelineph', 'angry', STD),
    # Claude-chan <- Theo
    'cl_normal':        ('theo', 'normal', STD),
    'cl_normal_glance': ('theo', 'normal', [7, 8, 9, 0]),
    'cl_excited':       ('theo', 'excited', STD),
    'cl_thinking':      ('theo', 'thinking', STD),
    'cl_worried':       ('theo', 'worried', STD),
    'cl_wtf':           ('theo', 'wtf', STD),
    'cl_serious':       ('theo', 'serious', STD),
    'cl_nailedit':      ('theo', 'nailedit', [0, 1, 2, 3]),
    'cl_yolo':          ('theo', 'yolo', [0, 1, 2, 3]),
}


def guide(atlas, d, emo, frames):
    cols = 3 if len(frames) == 6 else 2
    rows = (len(frames) + cols - 1) // cols
    S = 340
    g = Image.new('RGB', (cols * S, rows * S), (255, 255, 255))
    dr = ImageDraw.Draw(g)
    for k, f in enumerate(frames):
        x, y = (k % cols) * S, (k // cols) * S
        if f is None:
            continue
        im = read_data(os.path.join(atlas, d, f'{emo}{f:02d}.data')).resize((320, 320), Image.NEAREST)
        g.paste(im, (x + 10, y + 10), im)
        dr.rectangle((x + 10, y + 10, x + 76, y + 44), fill=(0, 0, 0))
        dr.text((x + 16, y + 12), f'{k + 1}', font=FONT, fill=(255, 255, 255))
    return g


def board(parts, out, h=1024):
    ims = []
    for path, box in parts:
        im = Image.open(path).convert('RGB')
        if box:
            im = im.crop(box)
        ims.append(ImageOps.contain(im, (4000, h)))
    b = Image.new('RGB', (sum(i.width for i in ims) + 20 * (len(ims) - 1), h), (255, 255, 255))
    x = 0
    for i in ims:
        b.paste(i, (x, 0)); x += i.width + 20
    b.save(out)


def main():
    atlas, out = sys.argv[1:]
    os.makedirs(os.path.join(out, 'guides'), exist_ok=True)
    os.makedirs(os.path.join(out, 'refs'), exist_ok=True)
    for sid, (d, emo, frames) in SHEETS.items():
        guide(atlas, d, emo, frames).save(os.path.join(out, 'guides', sid + '.png'))
    comic = 'ref/moegirl/DeepSeek娘与Claude娘.webp'
    board([(comic, (40, 135, 410, 590)),
           ('ref/community/deepseek/TreapGoGo-mature-sheet.png', None),
           ('ref/community/deepseek/TreapGoGo-chibi-sheet.png', (0, 0, 1448, 1086))],
          os.path.join(out, 'refs', 'deepseek_board.png'))
    board([(comic, (400, 140, 690, 590)),
           ('ref/community/claude/zengas7-三视图.png', None),
           ('ref/community/claude/kmaj-idle.webp', None)],
          os.path.join(out, 'refs', 'claude_board.png'))


if __name__ == '__main__':
    main()

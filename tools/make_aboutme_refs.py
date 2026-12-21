"""Full-body DeepSeek-chan reference images for the sprite sheets Gemini got wrong.

usage: make_aboutme_refs.py [out dir]   (default portrait_kit/refs/aboutme, gitignored)

The frames come from hunmer/aboutme-pets (pets/dsh, pets/dsh1: the same maid whale-chan design, drawn
as chibi desktop-pet animations; artwork from PC2005-cloud/dsh-pet: no commercial use, credit
that repo when shared). They are reference images only: nothing from them is shipped or committed.
make_player_sprite_kit.py copies <out>/NN.png into sheet NN's folder as 4_ds_fullbody.png.

Each sheet gets the poses Gemini could not imagine from the concept alone: lying, rolling, back and
side views, crouching, sitting.
"""
import io, os, sys, urllib.parse, urllib.request
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BASE = 'https://raw.githubusercontent.com/hunmer/aboutme-pets/main/pets/{}/spritesheet/{}.webp'
FW, FH, COLS = 640, 360, 8
ROLL = ('dsh1', '打滚-原地')
RUN = ('dsh', '原地左转奔跑')          # frame 68: lying flat on the ground
SPIN = ('dsh', '小幅度原地360度旋转展示')  # 17/34/51: three-quarter, side, back
# sheet number -> [(pack, action, frame), ...]
REFS = {
    13: [(*ROLL, 51), (*ROLL, 76), (*ROLL, 102), (*ROLL, 127)],             # dream dash: curled, spinning
    20: [(*SPIN, 34), (*SPIN, 51), ('dsh', '原地重力下蹲压缩', 51),        # climb (back/side), duck,
         ('dsh', '原地重力下蹲压缩', 68), ('dsh', '工作状态-垂头叹气冒汗', 33)],  # tired
    28: [(*ROLL, 76), (*ROLL, 127), (*RUN, 68)],                            # swim: horizontal body
    29: [(*ROLL, 76), (*ROLL, 127), (*RUN, 68)],
    30: [(*RUN, 68), (*ROLL, 76), (*ROLL, 127)],                            # faint, dead: lying
    35: [('dsh1', '沙发打瞌睡', 25), ('dsh1', '沙发打瞌睡', 102),           # sit down, hug, shaking
         ('dsh', '原地小憩沉眠', 51), ('dsh1', '紧张搓手抖', 51)],
    38: [(*ROLL, 51), (*ROLL, 76), (*ROLL, 102), (*ROLL, 127)],             # roll
}
SCALE, PAD = 1.5, 24


def frames(pack, action, cache={}):
    """Non-empty frames of one action, in order."""
    if (pack, action) not in cache:
        url = BASE.format(pack, urllib.parse.quote(action))
        im = Image.open(io.BytesIO(urllib.request.urlopen(url).read())).convert('RGBA')
        out = []
        for r in range(im.height // FH):
            for c in range(COLS):
                f = im.crop((c * FW, r * FH, c * FW + FW, r * FH + FH))
                if f.getbbox():
                    out.append(f)
        cache[(pack, action)] = out
    return cache[(pack, action)]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'portrait_kit', 'refs', 'aboutme')
    os.makedirs(out, exist_ok=True)
    for n, picks in REFS.items():
        crops = []
        for pack, action, k in picks:
            f = frames(pack, action)[k]
            f = f.crop(f.getbbox())
            crops.append(f.resize((int(f.width * SCALE), int(f.height * SCALE)), Image.LANCZOS))
        h = max(c.height for c in crops) + 2 * PAD
        w = sum(c.width for c in crops) + PAD * (len(crops) + 1)
        sheet = Image.new('RGBA', (w, h), (255, 255, 255, 255))
        x = PAD
        for c in crops:
            sheet.alpha_composite(c, (x, h - PAD - c.height))   # all standing on one ground line
            x += c.width + PAD
        sheet.convert('RGB').save(os.path.join(out, f'{n:02d}.png'))
        print(f'{n:02d}.png', sheet.size)


if __name__ == '__main__':
    main()

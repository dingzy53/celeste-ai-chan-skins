"""Nano Banana job: the 78 checkpoint pictures (Checkpoints atlas, 120x80) with our cast.

usage: make_checkpoint_kit.py [<job dir>]      default ~/Downloads/nano-banana-checkpoints

Sheets of 6 pictures. Per sheet: 1_guide.png (the vanilla pictures at 8x, labelled), 2_cast.png
(our in-game sprites at 8x: DeepSeek-chan from an in-game shot, since the player frames have no
hair; Claude-chan, GPT-chan and Gemini-chan from mod/), prompt.txt
(docs/checkpoint_kit/prompt.txt). Plan in docs/checkpoint_kit/plan.json for
tools/build_checkpoints.py. mask.png and polaroid.png (the frame) stay vanilla. Four pictures are
stored at 6x (720x480); they go into the kit at 120x80.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from make_boss_kit import cell, sheet  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAN = os.path.join(ROOT, 'vanilla', 'story', 'Checkpoints')
GP = os.path.join(ROOT, 'mod', 'Graphics', 'Atlases', 'Gameplay')
DS_SHOT = os.path.join(ROOT, 'build', 'test', '20261213-211725', 'rice_berry', 'room.png')
PER = 6


def cast_sheet(font):
    items = []
    shot = Image.open(DS_SHOT).convert('RGBA')
    W, H = shot.size
    # the window shows the 320x180 game scaled; crop DeepSeek-chan and bring her to 8x
    crop = shot.crop((int(W * .035), int(H * .78), int(W * .1), int(H * .95)))
    s = 8 * 320 / W
    items.append(('DeepSeek-chan', crop.resize((int(crop.width * s * 1.0), int(crop.height * s)), Image.NEAREST)))
    for name, p in [('Claude-chan', 'ClaudeChan/theo/theo00.png'), ('GPT-chan', 'GPTChan/oldlady/idle00.png'),
                    ('Gemini-chan', 'GeminiChan/oshiro/oshiro31.png')]:
        im = Image.open(os.path.join(GP, p)).convert('RGBA')
        im = im.crop(im.getbbox())
        items.append((name, im.resize((im.width * 8, im.height * 8), Image.NEAREST)))
    w = sum(i.width for _, i in items) + 40 * (len(items) + 1)
    h = max(i.height for _, i in items) + 90
    out = Image.new('RGB', (w, h), (236, 236, 240))
    d = ImageDraw.Draw(out)
    x = 40
    for name, im in items:
        d.text((x, 20), name, fill=(0, 0, 0), font=font)
        out.paste(im, (x, 70), im)
        x += im.width + 40
    return out


def load(name):
    """The picture at 120x80: four are stored at 6x (720x480); take each 6x6 block's centre."""
    im = Image.open(os.path.join(VAN, name + '.png')).convert('RGBA')
    if im.size != (120, 80):
        k = im.width // 120
        im = Image.fromarray(np.asarray(im)[k // 2::k, k // 2::k][:80, :120])
    return im


def main():
    job = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/Downloads/nano-banana-checkpoints')
    font = load_font(22)
    names = sorted(f[:-4] for f in os.listdir(VAN) if f.endswith('.png') and f[:-4] not in ('mask', 'polaroid'))
    text = open(os.path.join(ROOT, 'docs', 'checkpoint_kit', 'prompt.txt'), encoding='utf-8').read()
    cast = cast_sheet(font)
    with kit_output(job) as stage:
        generate(stage, job, names, font, text, cast)


def generate(stage, job, names, font, text, cast):
    plan = []
    for n, k in enumerate(range(0, len(names), PER), 1):
        group = names[k:k + PER]
        d = os.path.join(stage, f'{n:02d}_checkpoints')
        os.makedirs(d)
        cells = [(g, cell(load(g))) for g in group]
        sheet(cells, 'Celeste checkpoint pictures, 120x80 px at 8x.', font).save(os.path.join(d, '1_guide.png'))
        cast.save(os.path.join(d, '2_cast.png'))
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(text)
        plan.append({'sheet': os.path.basename(d), 'size': [120, 80], 'frames': group})
    json.dump({'sheets': plan}, open(os.path.join(ROOT, 'docs', 'checkpoint_kit', 'plan.json'), 'w'), indent=1)
    print(len(plan), 'sheets,', len(names), 'pictures ->', job)


if __name__ == '__main__':
    main()

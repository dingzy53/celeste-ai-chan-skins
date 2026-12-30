"""Build the Nano Banana job that redraws Madeline in the Chapter 2 payphone cutscene as DeepSeek-chan.

usage: make_payphone_kit.py <payphone frames dir> lock|rest [<job dir>]
    <payphone frames dir>   vanilla Gameplay cutscenes/payphone/ (tools/unpack_atlas.py ... cutscenes/payphone)
    lock   the first sheet (picking up the phone): approve it first
    rest   the other sheets; each gets the approved first sheet as image 4
           (portrait_kit/cast/sprites/payphone_lock.png)
default job dir: ~/Downloads/nano-banana-payphone-<lock|rest>

The payphone sprite (112x80 frames phone00-87) draws the street lamp, the phone, Madeline using it
and, in the dream, the phone turning into a monster that eats her. Only Madeline changes, so each
sheet shows just the box around her (found from her colours, union over the sheet's frames) at 8x on
a labelled pixel grid; frames without her stay vanilla. docs/payphone_kit/plan.json records sheets,
boxes, frames and repeats (frames whose girl part equals an earlier one's) for tools/build_payphone.py.
"""
import hashlib, json, os, shutil, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from make_boss_kit import cell, sheet  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, 'docs', 'payphone_kit')
LOCK = os.path.join(ROOT, 'portrait_kit', 'cast', 'sprites', 'payphone_lock.png')
DS_SPRITE = os.path.join(ROOT, 'portrait_kit', 'cast', 'step1', '05_rice_design', '3_ds_sprite.png')
DS_TURN = os.path.join(ROOT, 'ref', 'community', 'deepseek', 'iphsiibl-03-long-skirt-maid.webp')
MAXN = 9
# Madeline's own colours in these frames (hair, dark hair, skin, shirt, trousers); the lamp post,
# phone and monster use none of them
MAD = ['ac3535', 'ac3232', '5a1c1c', 'd9a066', 'eec39a', '5b6ee1', '3f3f74']
r = lambda a, b: list(range(a, b + 1))
GROUPS = [   # (label, frames, what happens), from the vanilla payphone sprite in Sprites.xml
    ('pick up', r(1, 11), 'she walks up to the payphone on the lamp post, lifts the receiver and talks'),
    ('jump back', r(12, 17), 'startled, she jumps back from the phone'),
    ('scare', r(18, 21), 'she stands frightened, looking at the phone'),
    ('transform', r(22, 45), 'she stands still and watches the phone turn into a monster beside her'),
    ('eat', r(46, 87), 'she stands still, then the monster swallows her and she is gone'),
]


def mad_box(a, i):
    """her box in frame i: she stands at the bottom, left of the phone (x < 60) until she steps back
    at frame 15 (x < 46); the monster's tongue and mouth share her reds, so they are masked out"""
    a = a.copy()
    a[:58] = 0
    a[:, 60 if i < 15 else 46:] = 0
    hx = np.array(['%02x%02x%02x' % tuple(p[:3]) for p in a.reshape(-1, 4)]).reshape(a.shape[:2])
    m = np.isin(hx, MAD) & (a[..., 3] > 0)
    if m.sum() < 6:
        return None
    ys, xs = np.nonzero(m)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def main():
    src, mode = sys.argv[1:3]
    job = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser(f'~/Downloads/nano-banana-payphone-{mode}')
    font = load_font(22)
    with kit_output(job) as stage:
        generate(stage, job, src, mode, font)


def generate(stage, job, src, mode, font):
    os.makedirs(KIT, exist_ok=True)
    seen, repeats, plan = {}, {}, []
    for label, frames, what in GROUPS:
        new, boxes = [], []
        for i in frames:
            name = f'phone{i:02d}'
            a = np.array(Image.open(os.path.join(src, name + '.png')).convert('RGBA'))
            b = mad_box(a, i)
            if b is None:
                continue
            # the same girl over a changing monster is one drawing: key on her part of the frame only
            k = hashlib.md5(a[58:, :60 if i < 15 else 46].tobytes()).hexdigest()
            if k in seen:
                repeats[name] = seen[k]
                continue
            seen[k] = name
            new.append(name)
            boxes.append(b)
        if not new:
            continue
        parts = -(-len(new) // MAXN)
        n = -(-len(new) // parts)
        for s in range(0, len(new), n):
            bs = boxes[s:s + n]
            box = (max(min(b[0] for b in bs) - 2, 0), max(min(b[1] for b in bs) - 2, 0),
                   min(max(b[2] for b in bs) + 2, 112), min(max(b[3] for b in bs) + 1, 80))
            plan.append({'sheet': f'pp_{len(plan) + 1:02d}_' + label.replace(' ', '_') +
                         ('' if parts == 1 else f'_{s // n + 1}of{parts}'),
                         'label': label + ('' if parts == 1 else f' ({s // n + 1}/{parts})'),
                         'what': what, 'box': box, 'frames': new[s:s + n]})
    head = open(os.path.join(KIT, 'prompt.txt'), encoding='utf-8').read().strip()
    for k, sh in enumerate(plan, 1):
        if (mode == 'lock') != (k == 1):
            continue
        d = os.path.join(stage, sh['sheet'])
        os.makedirs(d)
        box = sh['box']
        ims = [Image.open(os.path.join(src, f + '.png')).convert('RGBA').crop(box) for f in sh['frames']]
        sheet([(f, cell(im)) for f, im in zip(sh['frames'], ims)],
              f'Madeline at the payphone (Celeste), "{sh["label"]}": {box[2] - box[0]}x{box[3] - box[1]} px '
              f'frames at 8x, in animation order.', font).save(os.path.join(d, '1_guide.png'))
        shutil.copy(DS_SPRITE, os.path.join(d, '2_ds_sprite.png'))
        Image.open(DS_TURN).convert('RGB').save(os.path.join(d, '3_ds_turnaround.png'))
        text = head
        if mode == 'rest':
            if not os.path.exists(LOCK):
                raise SystemExit(f'missing {LOCK}: approve the lock job first')
            shutil.copy(LOCK, os.path.join(d, '4_lock.png'))
            text += ('\n\nImage 4 is our approved first sheet: DeepSeek-chan must look EXACTLY like that in '
                     'every cell (same hair, headdress, face, clothes, colours, outline and pixel size).')
        text += f'\n\nThis sheet: {sh["label"]}, {len(sh["frames"])} frames. What happens: {sh["what"]}.\n'
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(text)
    json.dump({'size': [112, 80], 'sheets': plan, 'repeats': repeats},
              open(os.path.join(KIT, 'plan.json'), 'w'), indent=1)
    print(len(plan), 'sheets,', sum(len(s['frames']) for s in plan), 'frames,', len(repeats), 'repeats ->', job)


if __name__ == '__main__':
    main()

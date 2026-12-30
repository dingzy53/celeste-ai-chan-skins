"""Build the Nano Banana job that redraws the Chapter 2 payphone monster as the orange mascot.

usage: make_payphone_monster_kit.py <built payphone dir> lock|rest [<job dir>]
    <built payphone dir>   mod/Graphics/Atlases/Gameplay/DeepSeekChan/payphone (tools/build_payphone.py:
                           vanilla monster, DeepSeek-chan already in)
    lock   the first sheet (the monster's idle loop): approve it first
    rest   the other sheets; each gets the approved idle sheet as image 5
           (portrait_kit/cast/sprites/payphone_monster_lock.png)
default job dir: ~/Downloads/nano-banana-payphone-monster-<lock|rest>

The cutscene is frames 22-87 of the payphone sprite (transform, eat, monsterIdle). Every unique frame
is drawn whole (112x80) at 8x on a labelled grid, up to 6 per sheet. Images 2-4 are the mascot
reference (ref/monster/, local only). docs/payphone_monster_kit/plan.json records sheets, frames and
repeats for tools/build_payphone_monster.py.
"""
import hashlib, json, os, shutil, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from make_boss_kit import cell, sheet  # noqa: E402
from celeste_data import font as load_font, image_files  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, 'docs', 'payphone_monster_kit')
REF = os.path.join(ROOT, 'ref', 'monster')
LOCK = os.path.join(ROOT, 'portrait_kit', 'cast', 'sprites', 'payphone_monster_lock.png')
MAXN = 6
r = lambda a, b: list(range(a, b + 1))
GROUPS = [   # (label, frames, what happens); the lock (idle) first
    ('idle', r(83, 87), 'the monster stands after its meal, breathing, mouth shut (looping)'),
    ('wake', r(19, 27), 'the lamp flickers and the lamp post wakes up: eyes open on it'),
    ('grow', r(28, 39), 'the post bends and swells into the monster, its tongue lashes at the phone'),
    ('rise', r(40, 45), 'the monster stands up full size, opens its mouth towards the girl'),
    ('lunge', r(46, 52), 'a flash, then the monster screams with its mouth wide open and lunges at the girl'),
    ('swallow', r(53, 60), 'it has swallowed her and lies flat on the ground where she stood'),
    ('get up', r(61, 73), 'it gets up from the ground, chewing'),
    ('chew', r(74, 82), 'it stands chewing, mouth shut, licking its lips'),
]


def main():
    src, mode = sys.argv[1:3]
    job = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser(f'~/Downloads/nano-banana-payphone-monster-{mode}')
    font = load_font(22)
    with kit_output(job) as stage:
        generate(stage, job, src, mode, font)


def generate(stage, job, src, mode, font):
    with open(os.path.join(KIT, 'prompt.txt'), encoding='utf-8') as f:
        head = f.read().strip()
    refs = image_files(REF, ('.jpg', '.jpeg', '.png', '.webp'))
    if len(refs) != 3:
        raise ValueError(f'expected three mascot images in {REF}')
    seen, repeats, plan = {}, {}, []
    for label, frames, what in GROUPS:
        new = []
        for i in frames:
            name = f'phone{i:02d}'
            k = hashlib.md5(Image.open(os.path.join(src, name + '.png')).convert('RGBA').tobytes()).hexdigest()
            if k in seen:
                repeats[name] = seen[k]
                continue
            seen[k] = name
            new.append(name)
        if not new:
            continue
        parts = -(-len(new) // MAXN)
        n = -(-len(new) // parts)
        for s in range(0, len(new), n):
            plan.append({'sheet': f'pm_{len(plan) + 1:02d}_' + label.replace(' ', '_') +
                         ('' if parts == 1 else f'_{s // n + 1}of{parts}'),
                         'label': label + ('' if parts == 1 else f' ({s // n + 1}/{parts})'),
                         'what': what, 'box': [0, 0, 112, 80], 'frames': new[s:s + n]})
    for k, sh in enumerate(plan, 1):
        if (mode == 'lock') != (k == 1):
            continue
        d = os.path.join(stage, sh['sheet'])
        os.makedirs(d)
        ims = [Image.open(os.path.join(src, f + '.png')).convert('RGBA') for f in sh['frames']]
        sheet([(f, cell(im)) for f, im in zip(sh['frames'], ims)],
              f'Payphone cutscene (Celeste), "{sh["label"]}": 112x80 px frames at 8x, in animation order.',
              font).save(os.path.join(d, '1_guide.png'))
        for i, ref in enumerate(refs, 2):
            shutil.copy(os.path.join(REF, ref), os.path.join(d, f'{i}_mascot_{ref.split("_", 1)[-1]}'))
        text = head
        if mode == 'rest':
            if not os.path.exists(LOCK):
                raise SystemExit(f'missing {LOCK}: approve the lock job first')
            shutil.copy(LOCK, os.path.join(d, '5_lock.png'))
            text += ('\n\nImage 5 is our approved idle sheet: the monster must look EXACTLY like that in every '
                     'cell where it is fully formed (same colours, hair, glasses, belly, outline and pixel size).')
        text += f'\n\nThis sheet: {sh["label"]}, {len(sh["frames"])} frames. What happens: {sh["what"]}.\n'
        with open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8') as f:
            f.write(text)
    with open(os.path.join(KIT, 'plan.json'), 'w') as f:
        json.dump({'size': [112, 80], 'sheets': plan, 'repeats': repeats}, f, indent=1)
    print(len(plan), 'sheets,', sum(len(s['frames']) for s in plan), 'frames,', len(repeats), 'repeats ->', job)


if __name__ == '__main__':
    main()

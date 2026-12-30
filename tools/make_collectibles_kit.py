"""Build the Nano Banana job that redraws the strawberry frames as the approved rice bowl.

usage: make_collectibles_kit.py <vanilla dir> [<job dir>]      default ~/Downloads/nano-banana-rice

Only the strawberry's own frames are drawn: normal00-11 (idle bob, then the collect flash and
squash), wings00-09 (the flap), seed00-01. normal12-61 and wow/ are the score pop-ups ("1000",
"1UP") and stay vanilla. The golden, ghost and golden-ghost berries are recoloured from these by
tools/build_collectibles.py (mechanical, like vanilla's own ghost berry).

Per sheet: 1_guide.png (vanilla frames at 8x on a pixel grid, labelled, as make_boss_kit.py does),
2_rice_design.png (the approved design, portrait_kit/rice/rice_design.png), 3_ds_sprite.png (our
player sprite at 8x), prompt.txt. Writes plan.json next to the sheets (and in
docs/collectibles_kit/plan.json) for the builder.
"""
import hashlib, json, os, shutil, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from make_boss_kit import cell, sheet  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESIGN = os.path.join(ROOT, 'portrait_kit', 'rice', 'rice_design.png')
DS_SPRITE = os.path.join(ROOT, 'portrait_kit', 'cast', 'step1', '05_rice_design', '3_ds_sprite.png')
PLAN = os.path.join(ROOT, 'docs', 'collectibles_kit', 'plan.json')
PROMPT = os.path.join(ROOT, 'docs', 'collectibles_kit', 'prompt.txt')

SHEETS = [
    # (slug, label, frames, what happens)
    ('idle', 'idle', [f'normal{i:02d}' for i in range(0, 7)],
     'the collectible floating in place: it bobs by one pixel and a small shine runs over it'),
    ('collect', 'collect', [f'normal{i:02d}' for i in range(7, 12)],
     'it is collected: it flashes white, turns pale, squashes flat and becomes a thin white line'),
    ('wings_1', 'winged (1/2)', [f'wings{i:02d}' for i in range(0, 5)],
     'the winged version flapping: the berry stays still, only the wings move'),
    ('wings_2', 'winged (2/2)', [f'wings{i:02d}' for i in range(5, 10)],
     'the winged version flapping (continued); the last frame is a white flash before it flies off'),
    ('seed', 'seed', ['seed00', 'seed01'],
     'a seed: small pick-ups that turn into the collectible; frame 2 is its white flash'),
]


def main():
    van = os.path.join(sys.argv[1], 'collectables', 'strawberry')
    job = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/Downloads/nano-banana-rice')
    font = load_font(22)
    head = open(PROMPT, encoding='utf-8').read().strip()
    with kit_output(job) as stage:
        generate(stage, job, van, font, head)


def generate(stage, job, van, font, head):
    plan, seen = [], {}
    for n, (slug, label, frames, what) in enumerate(SHEETS, 1):
        d = os.path.join(stage, f'{n:02d}_{slug}')
        os.makedirs(d)
        ims = [Image.open(os.path.join(van, f + '.png')).convert('RGBA') for f in frames]
        w, h = ims[0].size
        for f, im in zip(frames, ims):
            seen.setdefault(hashlib.md5(im.tobytes()).hexdigest(), f)
        cells = [(f, cell(im)) for f, im in zip(frames, ims)]
        sheet(cells, f'Strawberry (Celeste), "{label}": {w}x{h} px frames at 8x, in animation order.',
              font).save(os.path.join(d, '1_guide.png'))
        shutil.copy(DESIGN, os.path.join(d, '2_rice_design.png'))
        shutil.copy(DS_SPRITE, os.path.join(d, '3_ds_sprite.png'))
        text = head + f'\n\nThis sheet: {label}, {len(frames)} frames of {w}x{h} px. What happens: {what}.\n'
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(text)
        plan.append({'sheet': os.path.basename(d), 'size': [w, h], 'frames': frames})
    os.makedirs(os.path.dirname(PLAN), exist_ok=True)
    json.dump({'sheets': plan}, open(PLAN, 'w'), indent=1)
    print(len(plan), 'sheets,', sum(len(p['frames']) for p in plan), 'frames ->', job)


if __name__ == '__main__':
    main()

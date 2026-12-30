"""Nano Banana jobs for the dash crystals (refill, refillTwo) as DeepSeek-chan's iron basin (铁盆).

usage: make_refill_kit.py design [<job dir>]    default ~/Downloads/nano-banana-refill-design
       make_refill_kit.py frames [<job dir>]    default ~/Downloads/nano-banana-refill

design: one sheet. 1_crystals.png (vanilla refill idle00 and refillTwo idle00 at 8x),
        2_ds_sprite.png (our player sprite), prompt.txt. Save the approved result as
        portrait_kit/refill/basin_design.png.
frames: the idle frames, 1_guide.png (vanilla frames at 8x on the pixel grid), 2_basin_design.png,
        3_ds_sprite.png, prompt.txt; plan in docs/refill_kit/plan.json for tools/build_refill.py.
The flash frames (white glints) stay vanilla; the outline is made from our idle silhouette.
"""
import json, os, shutil, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from make_boss_kit import cell, sheet  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAN = os.path.join(ROOT, 'vanilla', 'objects')
DESIGN = os.path.join(ROOT, 'portrait_kit', 'refill', 'basin_design.png')
DS_SPRITE = os.path.join(ROOT, 'portrait_kit', 'cast', 'step1', '05_rice_design', '3_ds_sprite.png')
PLAN = os.path.join(ROOT, 'docs', 'refill_kit', 'plan.json')
PROMPT = os.path.join(ROOT, 'docs', 'refill_kit', 'prompt.txt')
SHEETS = [   # (slug, folder, frames, which basin)
    ('refill_idle', 'refill', [f'idle{i:02d}' for i in range(5)], 'the ONE-bowl basin, green rim band'),
    ('refillTwo_idle_1', 'refillTwo', [f'idle{i:02d}' for i in range(7)], 'the DOUBLE basin, pink rim bands'),
    ('refillTwo_idle_2', 'refillTwo', [f'idle{i:02d}' for i in range(7, 13)], 'the DOUBLE basin, pink rim bands'),
]


def section(name):
    t = open(PROMPT, encoding='utf-8').read()
    return t.split(f'=== {name}\n')[1].split('\n=== ')[0].strip()


def main():
    mode = sys.argv[1]
    font = load_font(22)
    if mode == 'design':
        job = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/Downloads/nano-banana-refill-design')
        with kit_output(job) as stage:
            d = os.path.join(stage, '01_basin_design')
            os.makedirs(d)
            cells = [(f, cell(Image.open(os.path.join(VAN, f, 'idle00.png')).convert('RGBA'))) for f in ('refill', 'refillTwo')]
            sheet(cells, 'Dash crystals (Celeste): one-dash and two-dash, 16x16 px at 8x.', font).save(os.path.join(d, '1_crystals.png'))
            shutil.copy(DS_SPRITE, os.path.join(d, '2_ds_sprite.png'))
            open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(section('DESIGN') + '\n')
        print('design job ->', job)
        return
    job = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/Downloads/nano-banana-refill')
    if not os.path.exists(DESIGN):
        sys.exit('approve the design first: ' + DESIGN)
    with kit_output(job) as stage:
        generate(stage, job, font)


def generate(stage, job, font):
    plan = []
    for n, (slug, folder, frames, which) in enumerate(SHEETS, 1):
        d = os.path.join(stage, f'{n:02d}_{slug}')
        os.makedirs(d)
        ims = [Image.open(os.path.join(VAN, folder, f + '.png')).convert('RGBA') for f in frames]
        w, h = ims[0].size
        sheet([(f, cell(im)) for f, im in zip(frames, ims)],
              f'Dash crystal (Celeste) "{folder}" idle: {w}x{h} px frames at 8x, in animation order.',
              font).save(os.path.join(d, '1_guide.png'))
        shutil.copy(DESIGN, os.path.join(d, '2_basin_design.png'))
        shutil.copy(DS_SPRITE, os.path.join(d, '3_ds_sprite.png'))
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(section('FRAMES').replace('{WHICH}', which) + '\n')
        plan.append({'sheet': os.path.basename(d), 'folder': folder, 'size': [w, h], 'frames': frames})
    json.dump({'sheets': plan}, open(PLAN, 'w'), indent=1)
    print(len(plan), 'sheets ->', job)


if __name__ == '__main__':
    main()

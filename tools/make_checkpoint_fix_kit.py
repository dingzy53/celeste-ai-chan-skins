"""Nano Banana job: redo single checkpoint pictures that the sheet runs got wrong.

usage: make_checkpoint_fix_kit.py [<job dir>]      default ~/Downloads/nano-banana-checkpoint-fix

docs/checkpoint_kit/fix.json lists the pictures, a note on each (what is in it, what must stay) and
the boxes around its characters. Each picture gets a sheet of its own (one cell, so more pixels per
game pixel), 2_cast.png (our sprites, as in make_checkpoint_kit.py), 3_crystal.png (Claude-chan's
Chapter 5 crystal at 8x) and the main prompt plus its note. Plan: docs/checkpoint_kit/plan_fix.json;
tools/build_checkpoints.py <results> --plan plan_fix.json keeps changes only inside the boxes.
"""
import json, os, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from make_boss_kit import cell, sheet  # noqa: E402
from make_checkpoint_kit import cast_sheet, load, ROOT, GP  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

KIT = os.path.join(ROOT, 'docs', 'checkpoint_kit')


def main():
    job = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/Downloads/nano-banana-checkpoint-fix')
    font = load_font(22)
    fix = json.load(open(os.path.join(KIT, 'fix.json')))
    text = open(os.path.join(KIT, 'prompt.txt'), encoding='utf-8').read().strip()
    text = text.replace('Redraw EVERY cell', 'Redraw the cell')
    cast = cast_sheet(font)
    cr = Image.open(os.path.join(GP, 'ClaudeChan', 'theoCrystal', 'idle00.png')).convert('RGBA')
    with kit_output(job) as stage:
        generate(stage, job, fix, font, text, cast, cr)


def generate(stage, job, fix, font, text, cast, cr):
    plan = []
    for name, spec in fix.items():
        sid = 'fix_' + name.replace('-', '_')
        d = os.path.join(stage, sid)
        os.makedirs(d)
        sheet([(name, cell(load(name)))], 'Celeste checkpoint picture, 120x80 px at 8x.', font).save(
            os.path.join(d, '1_guide.png'))
        cast.save(os.path.join(d, '2_cast.png'))
        sheet([('Claude-chan in the crystal', cell(cr))], 'Our Chapter 5 crystal sprite at 8x.', font).save(
            os.path.join(d, '3_crystal.png'))
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(
            text + '\n\nImage 3 is our in-game crystal with Claude-chan frozen inside.\n\nThis picture: ' + spec['note'] + '\n')
        plan.append({'sheet': sid, 'size': [120, 80], 'frames': [name], 'boxes': {name: spec['boxes']}})
    json.dump({'sheets': plan}, open(os.path.join(KIT, 'plan_fix.json'), 'w'), indent=1)
    print(len(plan), 'sheets ->', job)


if __name__ == '__main__':
    main()

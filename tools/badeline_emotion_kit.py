"""Shared step 3 for the Badeline replacements (奶鲸, Harness-chan): one Nano Banana chat per
emotion sheet, covering Badeline's 14 sets besides `normal`.

write() makes <out>/NN_<prefix>_<sheet>/ with 1_<prefix>_master.png, 2_<prefix>_normal.png,
3_guide.png (Badeline's vanilla frames for that sheet, numbered) and prompt.txt. The prompt file
holds a HEADER, a FOOTER and one "=== <prefix>_<sheet>" block per sheet; lines starting with # are
notes. The grid line (6 panels 3x2, or 4 panels 2x2) goes before each sheet block.
"""
import os
import shutil

from make_portrait_kit import guide
from kit_output import kit_output

STD = [0, 1, 2, 4, 5, 6]
# sheet -> Badeline ("ghost") emotion and the vanilla frame drawn in each panel (row-major;
# None = empty panel). Frames not listed are derived from these by the portrait builder.
SHEETS = {
    'upset': ('upset', STD), 'angry': ('angry', STD), 'angryAlt': ('angryAlt', STD),
    'yell': ('yell', STD), 'worried': ('worried', STD), 'worriedAlt': ('worriedAlt', STD),
    'concerned': ('concerned', STD), 'sad': ('sad', [0, 1, 2, 3, 4, None]),
    'scoff': ('scoff', STD), 'scoff_laugh': ('scoff', [7, 8, 9, 10, 11, 12]),
    'sigh': ('sigh', STD), 'sigh_close': ('sigh', [7, 8, 9, 10, 11, 12]),
    'freakA': ('freakA', STD), 'freakA_giggle': ('freakA', [7, 8, 9, 10]),
    'freakB': ('freakB', STD), 'freakB_giggle': ('freakB', [7, 8, 9, 10]),
    'freakB_begin': ('freakB', [11, 12, 13, 14, 15, 16]),
    'freakC': ('freakC', [0, 1, 2, 6, 7, 10]), 'freakC_begin': ('freakC', [11, 12, 13, 14, 15, 16]),
    'serious': ('serious', [13, 28, 29, 14, 15, 16]),
    'serious_alt': ('serious', [21, 25, 26, 22, 23, 24]),
    'serious_begin': ('serious', [0, 3, 5, 7, 11, 12]),
}
GRID = {6: 'Make ONE 1536x1024 image: a 3-column x 2-row grid of six equal square panels (512x512 each), '
           'with no gaps, borders or numbers, laid out like image 2. Panel order is left to right, top to bottom.',
        4: 'Make ONE 1024x1024 image: a 2-column x 2-row grid of four equal square panels (512x512 each), '
           'with no gaps, borders or numbers. Panel order is left to right, top to bottom.'}


def prompts(path, prefix):
    """-> {sheet id: prompt}"""
    blocks, cur = {}, None
    for line in open(path, encoding='utf-8'):
        if line.startswith('#'):
            continue
        if line.startswith('=== '):
            cur = line[4:].strip()
            blocks[cur] = []
        elif cur:
            blocks[cur].append(line)
    text = {k: ''.join(v).strip() for k, v in blocks.items()}
    return {f'{prefix}_{s}': '\n\n'.join([text['HEADER'], GRID[len(fr)], text[f'{prefix}_{s}'], text['FOOTER']]) + '\n'
            for s, (_, fr) in SHEETS.items()}


def write(atlas, prompt_file, prefix, master, normal, out):
    ps = prompts(prompt_file, prefix)
    with kit_output(out) as stage:
        generate(stage, atlas, prefix, ps, master, normal)


def generate(out, atlas, prefix, ps, master, normal):
    for n, (s, (emo, frames)) in enumerate(SHEETS.items(), 1):
        sid = f'{prefix}_{s}'
        d = os.path.join(out, f'{n:02d}_{sid}')
        os.makedirs(d)
        shutil.copy(master, os.path.join(d, f'1_{prefix}_master.png'))
        shutil.copy(normal, os.path.join(d, f'2_{prefix}_normal.png'))
        guide(atlas, 'ghost', emo, frames).save(os.path.join(d, '3_guide.png'))
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(ps[sid])

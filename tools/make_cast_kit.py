"""Build the Nano Banana job for v1.6 step 1: the masters of the new cast and the rice-bowl design.

usage: make_cast_kit.py [<job dir>]           step 1, default ~/Downloads/nano-banana-cast-step1
       make_cast_kit.py step2 [<job dir>]     step 2, default ~/Downloads/nano-banana-cast-step2

Step 2 (expression sheets, docs/cast_kit/step2_sheets.txt, frames in tools/cast_data.py) needs the
approved masters in portrait_kit/generated/ (gpt_master.png, gm_master.png, lw_master.png). Each
sheet gets 1_<char>_master.png, 2_layout_example.png (our DeepSeek-chan sheet with the same grid)
and 3_guide.png (the vanilla frames, numbered).

Prompts: docs/cast_kit/prompts.txt (one "=== <sheet>" block per Gemini chat). The attachments
include third-party reference images from ref/community/ (gitignored), so the job is written
only to the job dir (outside the repo) plus a local copy in portrait_kit/cast/step1/ (gitignored).
Each sheet folder holds its numbered attachments and prompt.txt, nothing else:

  01_gpt_master/     1_gpt_turnaround  2_style_ds_master  3_style_cl_master  4_framing_vanilla_granny
  02_gemini_master/  1_gemini_turnaround  2_style_ds_master  3_style_cl_master  4_framing_vanilla_oshiro
  03_qwen_phone/     1_qwen_turnaround  2_qwen_face  3_style_ds_master  4_framing_vanilla_exph
  04_liang_phone/    1_liang_traits  2_style_ds_master  3_framing_vanilla_momph
  05_rice_design/    1_rice_ref  2_vanilla_collectibles  3_ds_sprite

Run the job with tools/nano_banana (./nb check <job>, ./nb run <job>).
"""
import os, shutil, sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celeste_data import font as load_font  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPTS = os.path.join(ROOT, 'docs', 'cast_kit', 'prompts.txt')
REF = os.path.join(ROOT, 'ref', 'community')
V = os.path.join(ROOT, 'vanilla')
DS_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'ds_master.png')
CL_MASTER = os.path.join(ROOT, 'portrait_kit', 'sheets', 'cl_master.png')
DS_SPRITE = os.path.join(ROOT, 'mod', 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan', 'player')
LOCAL = os.path.join(ROOT, 'portrait_kit', 'cast', 'step1')


def prompts():
    blocks, cur = {}, None
    for line in open(PROMPTS, encoding='utf-8'):
        if line.startswith('#'):
            continue
        if line.startswith('=== '):
            cur = line[4:].strip()
            blocks[cur] = []
        elif cur:
            blocks[cur].append(line)
    return {k: ''.join(v).strip() + '\n' for k, v in blocks.items()}


def png(src, size=None):
    im = Image.open(src).convert('RGBA')
    if size:   # vanilla 160 px portraits: enlarge smoothly, they are paintings, not pixel art
        im = im.resize((size, size), Image.LANCZOS)
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def pixel_cell(path, z=8):
    im = Image.open(path).convert('RGBA')
    w, h = im.width * z, im.height * z
    g = Image.new('RGBA', (w, h), (236, 236, 240, 255))
    d = ImageDraw.Draw(g)
    for t in range(0, w + 1, z):
        d.line([(t, 0), (t, h)], fill=(210, 210, 220, 255))
    for t in range(0, h + 1, z):
        d.line([(0, t), (w, t)], fill=(210, 210, 220, 255))
    g.alpha_composite(im.resize((w, h), Image.NEAREST))
    return g


def strip(items, title):
    """Labelled 8x cells side by side on white."""
    font = load_font(24)
    cells = [(label, pixel_cell(p)) for label, p in items]
    W = sum(c.width for _, c in cells) + 24 * (len(cells) + 1)
    H = max(c.height for _, c in cells) + 110
    s = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(s)
    d.text((24, 12), title, fill=(0, 0, 0), font=font)
    x = 24
    for label, c in cells:
        d.text((x, 50), label, fill=(0, 0, 0), font=font)
        s.paste(c, (x, 90), c)
        x += c.width + 24
    return s


def sheets():
    col = os.path.join(V, 'collectables')
    return {
        '01_gpt_master': [
            ('1_gpt_turnaround.png', png(os.path.join(REF, 'gpt', 'gpt_turnaround.webp'))),
            ('2_style_ds_master.png', png(DS_MASTER)),
            ('3_style_cl_master.png', png(CL_MASTER)),
            ('4_framing_vanilla_granny.png', png(os.path.join(V, 'portraits', 'granny', 'normal00.png'), 640))],
        '02_gemini_master': [
            ('1_gemini_turnaround.png', png(os.path.join(REF, 'gemini', 'gemini_turnaround.webp'))),
            ('2_style_ds_master.png', png(DS_MASTER)),
            ('3_style_cl_master.png', png(CL_MASTER)),
            ('4_framing_vanilla_oshiro.png', png(os.path.join(V, 'portraits', 'oshiro', 'normal00.png'), 640))],
        '03_qwen_phone': [
            ('1_qwen_turnaround.png', png(os.path.join(REF, 'qwen', 'qwen_turnaround.webp'))),
            ('2_qwen_face.png', png(os.path.join(REF, 'qwen', 'qwen_face.png'))),
            ('3_style_ds_master.png', png(DS_MASTER)),
            ('4_framing_vanilla_exph.png', png(os.path.join(V, 'portraits', 'exph', 'normal00.png'), 640))],
        '04_liang_phone': [
            ('1_liang_traits.png', png(os.path.join(REF, 'liang', 'liang_4020.png'))),
            ('2_style_ds_master.png', png(DS_MASTER)),
            ('3_framing_vanilla_momph.png', png(os.path.join(V, 'portraits', 'momph', 'normal00.png'), 640))],
        '05_rice_design': [
            ('1_rice_ref.png', png(os.path.join(REF, 'rice', 'rice_009.webp'))),
            ('2_vanilla_collectibles.png', strip([
                ('strawberry', os.path.join(col, 'strawberry', 'normal00.png')),
                ('winged', os.path.join(col, 'strawberry', 'wings00.png')),
                ('golden', os.path.join(col, 'goldberry', 'idle00.png')),
                ('ghost', os.path.join(col, 'ghostberry', 'idle00.png'))],
                'Vanilla collectibles at 8x (one grey square = one game pixel)')),
            ('3_ds_sprite.png', strip([('idle', os.path.join(DS_SPRITE, 'idle00.png')),
                                       ('run', os.path.join(DS_SPRITE, 'runFast00.png'))],
                                      'Our player sprite at 8x'))],
    }


ATLAS = os.path.expanduser('~/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app'
                           '/Contents/Resources/Content/Graphics/Atlases/Portraits')
MASTERS = {'gp': 'gpt_master.png', 'gm': 'gm_master.png', 'lw': 'lw_master.png'}
GRID = {6: 'Make ONE 1536x1024 image: a 3-column x 2-row grid of six equal square panels (512x512 each), '
           'with no gaps, borders or numbers, laid out like image 2. Panel order is left to right, top to bottom.',
        4: 'Make ONE 1024x1024 image: a 2-column x 2-row grid of four equal square panels (512x512 each), '
           'with no gaps, borders or numbers, laid out like image 2. Panel order is left to right, top to bottom.'}


def step2():
    from make_portrait_kit import guide
    from cast_data import SHEETS
    global PROMPTS
    PROMPTS = os.path.join(ROOT, 'docs', 'cast_kit', 'step2_sheets.txt')
    t = prompts()
    texts, sh = {}, {}
    for n, (sid, (d, emo, frames)) in enumerate(SHEETS.items(), 1):
        pre = sid.split('_')[0]
        key = f'{n:02d}_{sid}'
        texts[key] = '\n\n'.join([t['HEADER_' + pre].strip(), GRID[len(frames)], t[sid].strip(), t['FOOTER'].strip()]) + '\n'
        layout = 'ds_normal.png' if len(frames) == 6 else 'ds_peaceful.png'
        sh[key] = [(f'1_{pre}_master.png', png(os.path.join(ROOT, 'portrait_kit', 'generated', MASTERS[pre]))),
                   ('2_layout_example.png', png(os.path.join(ROOT, 'portrait_kit', 'sheets', layout))),
                   ('3_guide.png', guide(ATLAS, d, emo, [f for f in frames]).convert('RGB'))]
    return texts, sh


def main():
    global LOCAL
    args = sys.argv[1:]
    if args[:1] == ['step2']:
        job = args[1] if len(args) > 1 else os.path.expanduser('~/Downloads/nano-banana-cast-step2')
        LOCAL = os.path.join(ROOT, 'portrait_kit', 'cast', 'step2')
        texts, sh = step2()
        write(job, texts, sh)
        return
    job = args[0] if args else os.path.expanduser('~/Downloads/nano-banana-cast-step1')
    write(job, prompts(), sheets())


def write(job, texts, sh):
    assert set(texts) == set(sh), (sorted(texts), sorted(sh))
    for out in (job, LOCAL):
        for sid, files in sh.items():
            d = os.path.join(out, sid)
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d)
            for name, im in files:
                im.save(os.path.join(d, name))
            with open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8') as f:
                f.write(texts[sid])
    print('job written to', job, 'and', LOCAL)


if __name__ == '__main__':
    main()

"""Build the Nano Banana kit for redrawing Badeline's boss sprite (`badeline_boss`, Chapter 6) as
Proxy-chan. One chat per folder; nothing but the numbered attachments and prompt.txt in each.

usage: make_boss_kit.py <vanilla characters dir> <out dir>

  <out>/NN_<label>/  1_guide.png  2_px_master.png  3_px_sprite.png  [4_px_boss_idle.png]  prompt.txt
  <out>/plan.json    sheet -> cells -> frame names, crop box, repeats, frames kept as vanilla

Why it looks like this:
- Unlike the player and the `badeline` NPC, the boss has her hair baked into the frames: the big
  floating tentacle hair is part of the sprite, so it is redrawn (orange, Claude-chan's colour,
  with DeepSeek-chan's blue at the tips), not cut out as magenta.
- Only the frames the vanilla Sprites.xml plays are drawn (boss 0-36 and 40-45, charge 0-45,
  hit 0-19, scared 0-30 and 35), each unique frame once. Frames without her body (the hit flash:
  black silhouette, white star, pink ring, stars) keep the vanilla art. beam, beamStart and
  projectile are attacks: out of scope.
- Frames are 96x96 but she fills about 58x62 of it; every sheet is cropped to the union box of
  its frames (the same box for every cell, stored in plan.json) and shown at 8x on a pixel grid.
- Sheet 01 (idle) is drawn first; once approved and saved as portrait_kit/sprites/px_boss_idle.png,
  re-run this script and every other sheet gets it as image 4, which locks her look.
"""
import hashlib, json, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PROMPTS = os.path.join(ROOT, 'docs', 'boss_kit', 'prompts.txt')
PX_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'px_master.png')
PX_PREVIEW = os.path.join(ROOT, 'docs', 'boss_kit', 'badeline-proxy.png')   # bottom row = her in-game sprite
IDLE = os.path.join(ROOT, 'portrait_kit', 'sprites', 'px_boss_idle.png')

Z, COLS, MAXN, LH = 8, 3, 9, 34
BODY = {0x672141, 0x23152e, 0x3e111a, 0x45283c, 0x47365d}   # her hair, dress and face shadow
# (label, [(path, frames)], what happens). Sprites.xml order; every unique frame is drawn once.
GROUPS = [
    ('idle', [('boss', range(0, 24))],
     'floating in the air, her tentacle hair slowly waving around her (a looping animation)'),
    ('attack1', [('boss', range(24, 37))],
     'raises her power and fires a small orb: a purple-pink spark gathers at her head, then flies'),
    ('attack1 recoil', [('boss', range(40, 46))], 'recoils after firing and settles back into idle'),
    ('attack2 begin', [('charge', range(0, 18))],
     'charges a big laser: a purple spark grows above her head and an orange energy ball forms'),
    ('attack2 aim + lock', [('charge', range(18, 40))],
     'holds the glowing orange energy ball and aims it; white lightning crackles around it'),
    ('attack2 recoil', [('charge', range(40, 46))], 'the laser fires; she recoils and settles'),
    ('hit', [('hit', range(0, 20))],
     'she is hit by the player and bursts, then pulls herself together again'),
    ('scared', [('scared', list(range(0, 20)))],
     'no longer a boss: she sits curled up on the ground, hugging herself, trembling'),
    ('scared transition', [('scared', list(range(20, 31)) + [35])],
     'calms down: her hair sinks down until she is a small sitting figure, then looks up'),
]


def rgba(path):
    return np.array(Image.open(path).convert('RGBA'))


def has_body(a):
    c = a[a[..., 3] > 0][:, :3].astype(int)
    return np.isin((c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2], list(BODY)).sum() >= 40


def cell(im, bg=(236, 236, 240), line=(210, 210, 220)):
    """bg/line: a mid grey-blue grid (e.g. (120, 130, 155)/(140, 150, 175)) lets a white character
    read against it"""
    w, h = im.width * Z, im.height * Z
    g = Image.new('RGBA', (w, h), bg + (255,))
    d = ImageDraw.Draw(g)
    for t in range(0, w + 1, Z):
        d.line([(t, 0), (t, h)], fill=line + (255,))
    for t in range(0, h + 1, Z):
        d.line([(0, t), (w, t)], fill=line + (255,))
    g.alpha_composite(im.resize((w, h), Image.NEAREST))
    ImageDraw.Draw(g).rectangle([0, 0, w - 1, h - 1], outline=(60, 60, 70, 255), width=2)
    return g


def sheet(cells, title, font):
    W, H = cells[0][1].size
    cols = min(COLS, len(cells))
    rows = (len(cells) + cols - 1) // cols
    s = Image.new('RGB', (max(cols * (W + 16) + 16, 1100), rows * (H + LH + 16) + 60), (255, 255, 255))
    d = ImageDraw.Draw(s)
    d.text((16, 16), title, fill=(0, 0, 0), font=font)
    for k, (label, im) in enumerate(cells):
        r, c = divmod(k, cols)
        x, y = 16 + c * (W + 16), 60 + r * (H + LH + 16)
        d.text((x, y), f'{k + 1}. {label}', fill=(0, 0, 0), font=font)
        s.paste(im, (x, y + LH))
    return s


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
    return {k: ''.join(v).strip() for k, v in blocks.items()}


def px_sprite(out):
    """Her in-game Proxy-chan sprite: the bottom row of docs/boss_kit/badeline-proxy.png, on light grey."""
    im = Image.open(PX_PREVIEW).convert('RGBA')
    row = im.crop((0, 215, im.width, im.height))
    bg = np.array(row)
    dark = (np.abs(bg[..., :3].astype(int) - bg[0, 0, :3].astype(int)).sum(-1) < 12)
    bg[dark] = (236, 236, 240, 255)
    Image.fromarray(bg).save(out)


def main():
    van, out = sys.argv[1:]
    van = os.path.join(van, 'badelineBoss')
    font = load_font(22)
    with kit_output(out) as stage:
        generate(stage, van, font)


def generate(out, van, font):
    P = prompts()
    idle_ok = os.path.exists(IDLE)

    seen, repeats, vanilla, chunks = {}, {}, [], []
    for label, srcs, what in GROUPS:
        new = []
        for path, frames in srcs:
            for i in frames:
                name = f'{path}{i:02d}'
                a = rgba(os.path.join(van, name + '.png'))
                k = hashlib.md5(a.tobytes()).hexdigest()
                if k in seen:
                    repeats[name] = seen[k]
                    continue
                seen[k] = name
                if has_body(a):
                    new.append(name)
                else:
                    vanilla.append(name)
        if not new:
            continue
        parts = -(-len(new) // MAXN)
        size = -(-len(new) // parts)
        for s in range(0, len(new), size):
            chunks.append({'label': label + ('' if parts == 1 else f' ({s // size + 1}/{parts})'),
                           'what': what, 'frames': new[s:s + size]})

    plan = []
    for n, ch in enumerate(chunks, 1):
        slug = ch['label'].replace(' + ', '_').replace(' ', '_').replace('(', '').replace(')', '') \
            .replace('/', 'of')
        d = os.path.join(out, f'{n:02d}_{slug}')
        os.makedirs(d)
        ims = [Image.open(os.path.join(van, f + '.png')).convert('RGBA') for f in ch['frames']]
        box = None
        for im in ims:
            b = im.getbbox()
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        box = (max(box[0] - 1, 0), max(box[1] - 1, 0), min(box[2] + 1, 96), min(box[3] + 1, 96))
        cells = [(f, cell(im.crop(box))) for f, im in zip(ch['frames'], ims)]
        sheet(cells, f'Badeline boss (Celeste), "{ch["label"]}": {box[2] - box[0]}x{box[3] - box[1]} px '
                     f'frames at 8x, in animation order.', font).save(os.path.join(d, '1_guide.png'))
        shutil.copy(PX_MASTER, os.path.join(d, '2_px_master.png'))
        px_sprite(os.path.join(d, '3_px_sprite.png'))
        lock = n > 1 and idle_ok
        if lock:
            shutil.copy(IDLE, os.path.join(d, '4_px_boss_idle.png'))
        text = [P['HEADER_LOCK' if lock else 'HEADER'],
                f'This sheet: {ch["label"]}, {len(ch["frames"])} frames. What happens: {ch["what"]}.',
                P['FOOTER']]
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write('\n\n'.join(text) + '\n')
        plan.append({'sheet': os.path.basename(d), 'label': ch['label'], 'box': box, 'frames': ch['frames']})
    json.dump({'sheets': plan, 'repeats': repeats, 'vanilla': vanilla,
               'not_redrawn': 'beam, beamStart, projectile (attacks); boss 37-39 and 46-116, scared 31-34 '
                              '(not played by Sprites.xml)'},
              open(os.path.join(out, 'plan.json'), 'w'), indent=1)
    print(len(chunks), 'sheets,', sum(len(c['frames']) for c in chunks), 'frames to draw,',
          len(repeats), 'repeats,', len(vanilla), 'kept vanilla:', ' '.join(vanilla),
          '| idle lock:', 'yes' if idle_ok else 'no (do sheet 01 first)')


if __name__ == '__main__':
    main()

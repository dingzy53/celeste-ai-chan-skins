"""Build the Nano Banana kit for 奶鲸's in-game sprite (the "for fun" Badeline option).

usage: make_naijing_sprite_kit.py <vanilla characters dir> <vanilla Sprites.xml> <out dir>

  <out>/step1_concept/  1_badeline_poses.png  2_nj_master.png  3_nj_normal.png
                        4_pixel_style_claude_sprite.jpg  prompt.txt
  <out>/step2_sheets/NN_<label>/  1_guide.png  2_nj_concept.png  [3_nj_idle.png]  prompt.txt
  <out>/plan.json

Unlike Harness-chan, 奶鲸 is not Madeline-shaped (a round upright whale, no legs), so every
`badeline` frame is redrawn: the guides are Badeline's own frames, with her game-drawn purple
hair shown so the silhouette reads, and 奶鲸 replaces the whole figure. In game her hair is
switched off (every hair="x" in the `badeline` entry; tested in Ch.2 room 3), so the sprite is
the whole character. Images 2/3 of step 2 are copied in once they exist in portrait_kit/sprites/
(gitignored): nj_sprite_concept.png and nj_sprite_idle.png.
"""
import json, os, shutil, sys
from PIL import Image, ImageFont
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from celeste_data import font as load_font  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_player_sprite_kit import frames_of, key, split, cell, sheet, MAXN  # noqa: E402
from build_badeline_sprites import hair_meta  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PROMPTS = os.path.join(ROOT, 'docs', 'naijing_sprite_kit')
NJ_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'nj_master.png')
NJ_NORMAL = os.path.join(ROOT, 'portrait_kit', 'generated', 'nj_normal.png')
PIXEL_STYLE = os.path.join(ROOT, 'docs', 'sprite_kit', 'anim', '00_claude_concept.jpg')
CONCEPT = os.path.join(ROOT, 'portrait_kit', 'sprites', 'nj_sprite_concept.png')
IDLE = os.path.join(ROOT, 'portrait_kit', 'sprites', 'nj_sprite_idle.png')
PURPLE, PURPLE_SH = (0x9b, 0x3f, 0xb5), (0x6e, 0x2a, 0x82)

# Badeline's `badeline` sprite, in Sprites.xml order
ANIMS = [
    ('idle', ['idle'], 'standing idle, gentle breathing'),
    ('look up + walk', ['lookUp', 'walk'], 'tilts up to look up; walking to the right'),
    ('push', ['push'], 'pushing hard against something in front of her'),
    ('run', ['runSlow', 'runFast'], 'running to the right (slow start, then full speed)'),
    ('run stumble', ['runStumble'], 'stumbling while running'),
    ('dash + slide + jump', ['dash', 'slide', 'jumpSlow', 'jumpFast'],
     'the mid-air dash pose; sliding down a wall; jumping'),
    ('dream dash', ['dreamDash'], 'curled up, spinning through a dream block'),
    ('climb + duck + tired', ['climb', 'duck', 'tired'], 'climbing a wall on the right; crouching; exhausted'),
    ('edge', ['edge'], 'at a ledge edge, flailing to keep her balance'),
    ('edge back', ['edge_back'], 'at a ledge edge with her back to the drop'),
    ('front edge', ['frontedge'], 'at a ledge, facing the viewer'),
    ('flip + spin', ['flip', 'spin'], 'a somersault; spinning around'),
    ('dangling', ['dangling'], 'hanging from her hands'),
    ('faint + hug', ['faint', 'hug'], 'fainting onto the ground; a hug'),
    ('sleep', ['sleep'], 'asleep, breathing slowly'),
    ('laugh + angry', ['laugh', 'angry'], 'laughing mockingly; angry and stomping'),
    ('boost', ['boost'], 'gathering power and flinging someone upward'),
    ('spawn', ['spawn'], 'appearing out of a burst of dark red magic'),
]
SKIPPED = ['orb']   # the boss orb is an attack: out of scope


def guide_frame(path, hm, van):
    """Badeline's frame with her game hair (vanilla bangs + trail) in her purple, 32x32"""
    c = Image.new('RGBA', (32, 32))
    if hm:
        ax, ay = 16 + hm[0], 23 + hm[1]
        bangs = Image.open(os.path.join(van, 'player', 'bangs00.png')).convert('RGBA')
        hair = Image.open(os.path.join(van, 'player', 'hair00.png')).convert('RGBA')
        layers = []
        for k in range(5, 0, -1):
            s = 1 - 0.75 * k / 5
            sz = max(2, round(10 * s))
            layers.append((hair.resize((sz, sz), Image.NEAREST), ax - k * 1.2 - sz / 2, ay + k * 0.9 - sz / 2 + 1,
                           PURPLE_SH))
        layers.append((bangs, ax - 5, ay - 5, PURPLE))   # vanilla bangs: 10x10, drawn centred
        for im, x, y, _ in layers:
            k = Image.new('RGBA', im.size, (0, 0, 0, 255))
            k.putalpha(im.getchannel('A'))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.alpha_composite(k, (int(x + dx), int(y + dy)))
        for im, x, y, col in layers:
            m = Image.new('RGBA', im.size, col + (255,))
            m.putalpha(im.getchannel('A'))
            c.alpha_composite(m, (int(x), int(y)))
    c.alpha_composite(Image.open(path).convert('RGBA'))
    return c


def prompts():
    blocks, cur = {}, None
    for line in open(os.path.join(PROMPTS, 'step2_sheets.txt'), encoding='utf-8'):
        if line.startswith('#'):
            continue
        if line.startswith('=== '):
            cur = line[4:].strip()
            blocks[cur] = []
        elif cur:
            blocks[cur].append(line)
    return {k: ''.join(v).strip() for k, v in blocks.items()}


def main():
    van, sprites_xml, out = sys.argv[1:]
    font = load_font(22)
    meta = hair_meta(sprites_xml, 'badeline')
    for d in ('step1_concept', 'step2_sheets'):
        shutil.rmtree(os.path.join(out, d), ignore_errors=True)

    def frame(name):
        a, i = split(name)
        hm = meta.get(a)
        return guide_frame(os.path.join(van, 'badeline', name + '.png'), hm[i] if hm and i < len(hm) else None, van)

    # ---- step 1: 12-pose concept
    s1 = os.path.join(out, 'step1_concept')
    os.makedirs(s1)
    poses = [('idle', 'idle00'), ('walk', 'walk03'), ('run', 'runFast03'), ('jump', 'jumpFast00'),
             ('dash', 'dash01'), ('climb', 'climb03'), ('duck', 'duck'), ('wall slide', 'slide00'),
             ('push', 'push04'), ('look up', 'lookUp03'), ('laugh', 'laugh02'), ('angry', 'angry02')]
    cells = []
    for k, (lab, name) in enumerate(poses):
        im = frame(name)
        bb = im.getbbox() if k == 0 else None
        cells.append((lab, cell(im, bb)))
    sheet(cells, 'Badeline (Celeste), 32x32 px frames at 8x, with her hair. Red box = her size.',
          font).save(os.path.join(s1, '1_badeline_poses.png'))
    shutil.copy(NJ_MASTER, os.path.join(s1, '2_nj_master.png'))
    shutil.copy(NJ_NORMAL, os.path.join(s1, '3_nj_normal.png'))
    shutil.copy(PIXEL_STYLE, os.path.join(s1, '4_pixel_style_claude_sprite.jpg'))
    shutil.copy(os.path.join(PROMPTS, 'step1_concept.txt'), os.path.join(s1, 'prompt.txt'))

    # ---- step 2: every unique frame once
    seen, repeats, chunks = {}, {}, []
    for label, anims, what in ANIMS:
        new = []
        for a in anims:
            for name, path, _ in frames_of(van, 'badeline', a):
                k = key(path)
                if k in seen:
                    repeats[name] = seen[k]
                else:
                    seen[k] = name
                    new.append(name)
        parts = -(-len(new) // MAXN)
        size = -(-len(new) // parts)
        for s in range(0, len(new), size):
            chunks.append({'label': label + ('' if parts == 1 else f' ({s // size + 1}/{parts})'),
                           'what': what, 'frames': new[s:s + size]})
    P = prompts()
    s2 = os.path.join(out, 'step2_sheets')
    plan = []
    for n, ch in enumerate(chunks, 1):
        slug = ch['label'].replace(' + ', '_').replace(' ', '_').replace('(', '').replace(')', '').replace('/', 'of')
        d = os.path.join(s2, f'{n:02d}_{slug}')
        os.makedirs(d)
        sheet([(f, cell(frame(f))) for f in ch['frames']],
              f'Sheet {n}: {ch["label"]}. Badeline, 32x32 frames at 8x.', font).save(os.path.join(d, '1_guide.png'))
        if os.path.exists(CONCEPT):
            shutil.copy(CONCEPT, os.path.join(d, '2_nj_concept.png'))
        if n > 1 and os.path.exists(IDLE):
            shutil.copy(IDLE, os.path.join(d, '3_nj_idle.png'))
        body = [P['HEADER_IDLE' if n == 1 else 'HEADER'],
                f'This sheet: {ch["label"]}, {len(ch["frames"])} cells.\nWhat happens: {ch["what"]}.']
        if ch['label'].startswith('spawn'):
            body.append(P['SPAWN'])
        body.append(P['FOOTER'])
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write('\n\n'.join(body) + '\n')
        plan.append({'sheet': os.path.basename(d), 'label': ch['label'], 'frames': ch['frames']})
    json.dump({'sheets': plan, 'repeats': repeats, 'skipped_anims': SKIPPED},
              open(os.path.join(out, 'plan.json'), 'w'), indent=1)
    print(len(plan), 'sheets,', sum(len(p['frames']) for p in plan), 'frames,', len(repeats), 'repeats')
    for p in plan:
        print(' ', p['sheet'], len(p['frames']))


if __name__ == '__main__':
    main()

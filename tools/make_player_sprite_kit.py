"""Build the Nano Banana kit for redrawing the in-game sprites of DeepSeek-chan (Madeline) and,
from the same frames, Harness-chan (Badeline). One chat per folder; nothing but the numbered
attachments and prompt.txt in each folder.

usage: make_player_sprite_kit.py <vanilla characters dir> <vanilla Sprites.xml> <out dir>

  <out>/step1_concept/   1_madeline_poses.png  2_ds_master.png  3_ds_normal.png
                         4_current_skin.png  prompt.txt
  <out>/step2_sheets/NN_<label>/  1_guide.png  2_ds_concept.png  [3_ds_idle.png]
                                  [4_ds_fullbody.png: re-roll sheets, tools/make_aboutme_refs.py]  prompt.txt
  <out>/plan.json        sheet -> cells -> frame names, repeats, derived frames

Why it looks like this:
- In Celeste the player's hair is NOT part of the sprite: the game draws bangs + a trail of
  circles at a per-frame anchor and recolours them every dash. The guides show that hair
  (DeepSeek-chan's own bangs with fins and ahoge) as a flat magenta (#FF00FF) shape, and the
  redraw keeps it magenta, so the builder can cut it out and the game hair fits exactly.
- The body has to stay where Madeline's is (same size, feet row, head spot), or the game hair
  floats off her head. Hence 8x pixel grids and the red size box, as for Claude-chan.
- Every unique frame is drawn once. player_no_backpack frames are used where they exist
  (DeepSeek-chan has no backpack), so `player` and `player_NB` share the redraw.
- Badeline's frames are Madeline's poses, so Harness-chan = these frames recoloured
  (tools/build_badeline_sprites.py). Only Badeline's own animations get extra sheets, drawn as
  DeepSeek-chan too and recoloured the same way.
The images 2/3 (approved concept, approved idle sheet) are copied in once they exist in
portrait_kit/sprites/ (gitignored): ds_sprite_concept.png and ds_sprite_idle.png.
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_skin import load_hair_meta      # noqa: E402
from build_badeline_sprites import hair_meta  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PROMPTS = os.path.join(ROOT, 'docs', 'player_sprite_kit')
DS_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'ds_master.png')
DS_NORMAL = os.path.join(ROOT, 'portrait_kit', 'sheets', 'ds_normal.png')
CONCEPT = os.path.join(ROOT, 'portrait_kit', 'sprites', 'ds_sprite_concept.png')
IDLE = os.path.join(ROOT, 'portrait_kit', 'sprites', 'ds_sprite_idle.png')
REFS = os.path.join(ROOT, 'portrait_kit', 'refs', 'aboutme')   # tools/make_aboutme_refs.py
DS_HAIR = os.path.join(ROOT, 'mod', 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan', 'player_NB')
DS_BANGS_ORIGIN = (7, 8)
MAGENTA, MAGENTA_SH = (255, 0, 255), (176, 0, 176)

Z, COLS, LH, MAXN = 8, 4, 34, 12
# (sheet label, source, anims, what happens). source: 'player' = player_no_backpack, else player;
# 'badeline' = Badeline's own animations. In Sprites.xml order.
ANIMS = [
    ('idle', 'player', ['idle'], 'standing idle, gentle breathing'),
    ('idle fidgets', 'player', ['idleA', 'idleB', 'idleC'],
     'three short idle fidgets (looking around, stretching, scratching her head)'),
    ('look up', 'player', ['lookUp'], 'tilts her head back to look up'),
    ('walk', 'player', ['walk'], 'walking cycle to the right'),
    ('push', 'player', ['push'], 'pushing hard against a wall or block in front of her'),
    ('run', 'player', ['runSlow', 'runFast'], 'running cycle (slow start, then full speed)'),
    ('run stumble + wind', 'player', ['runStumble', 'run_wind'],
     'stumbling while running; running bent forward into strong wind'),
    ('dash + slide', 'player', ['dash', 'slide'], 'the mid-air dash pose; sliding down a wall'),
    ('dream dash', 'player', ['dreamDash'], 'curled up spinning through a dream block'),
    ('jump + fall', 'player', ['jumpSlow', 'jumpFast', 'fall'], 'jumping up, then falling'),
    ('big fall', 'player', ['bigfall', 'fallPose'], 'a long fall and the hard landing; the fall pose'),
    ('climb', 'player', ['climb'], 'climbing a wall (she faces the wall on the right)'),
    ('tired + duck', 'player', ['tired', 'duck'], 'exhausted while holding on to a wall; crouching'),
    ('edge', 'player', ['edge'], 'standing at a ledge edge, arms waving to keep her balance'),
    ('edge back', 'player', ['edge_back'], 'at a ledge edge with her back to the drop'),
    ('flip + spin', 'player', ['flip', 'spin'], 'a somersault; spinning around'),
    ('dangling', 'player', ['dangling'], 'hanging from her hands, legs dangling'),
    ('swim', 'player', ['swim', 'Swim'], 'swimming in water'),
    ('faint + dead', 'player', ['faint', 'deadside', 'deadup', 'deaddown'],
     'fainting and lying on the ground; death poses'),
    ('sleep', 'player', ['sleep'], 'sitting asleep, breathing slowly'),
    ('wake up', 'player', ['wakeUp/', 'halfWakeUp'], 'waking up from lying down and getting up'),
    ('sit down', 'player', ['sitDown'], 'sitting down on the ground'),
    ('hug + shaking', 'player', ['hug', 'shaking'], 'hugging someone; shaking with fear'),
    ('launch + roll', 'player', ['launch', 'launchRecover', 'roll'],
     'thrown through the air, recovering; rolling on the ground'),
    ('carry', 'player', ['idle_carry', 'run_carry', 'jump_carry', 'pickup', 'throw'],
     'holding an object above her head while standing, running and jumping; picking it up; throwing it'),
    ('Badeline: laugh + angry', 'badeline', ['laugh', 'angry'], 'laughing mockingly; angry'),
    ('Badeline: boost', 'badeline', ['boost'], 'gathering power and launching the player upward'),
    ('Badeline: front edge', 'badeline', ['frontedge'], 'standing at a ledge facing the viewer'),
]
# kept as the current recolour (effects, props, other characters): build_skin.py / recolor_carry_theo.py
SKIPPED = ['death_h', 'startStarFly', 'startStarFlyWhite', 'starFly', 'starMorph', 'bubble',
           'tentacle/', 'sweat/', 'levelUp/', 'walk_carry_theo', 'carrytheo_collapse',
           'badeline/orb', 'badeline/spawn']   # spawn: a dark red burst and silhouettes, recoloured


def frames_of(van, src, anim):
    """-> [(frame name, png path, folder)] for one animation"""
    dirs = ['badeline'] if src == 'badeline' else ['player_no_backpack', 'player']
    for d in dirs:
        base = os.path.join(van, d)
        sub = anim if anim.endswith('/') else ''
        folder = os.path.join(base, sub)
        if not os.path.isdir(folder):
            continue
        pre = '' if sub else anim
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith('.png') and f[:-4].rstrip('0123456789') == pre)
        if names:
            return [(sub + f[:-4], os.path.join(folder, f), d) for f in names]
    return []


def key(path):
    a = np.array(Image.open(path).convert('RGBA'))
    a[a[..., 3] == 0] = 0
    return a.tobytes()


def split(name):
    b = name.split('/')[-1]
    a = b.rstrip('0123456789')
    return (name[:-len(b)] if '/' in name else a), int(b[len(a):] or 0)


def guide_frame(path, hm):
    """vanilla body + DeepSeek-chan's game hair (bangs + trail) in magenta, 32x32"""
    c = Image.new('RGBA', (32, 32))
    if hm:
        ax, ay = 16 + hm[0], 23 + hm[1]
        bangs = Image.open(os.path.join(DS_HAIR, 'bangs00.png')).convert('RGBA')
        hair = Image.open(os.path.join(DS_HAIR, 'hair00.png')).convert('RGBA')
        layers = []
        for k in range(5, 0, -1):   # approximation of the trail behind the head (facing right)
            s = 1 - 0.75 * k / 5
            sz = max(2, round(10 * s))
            layers.append((hair.resize((sz, sz), Image.NEAREST), ax - k * 1.2 - sz / 2, ay + k * 0.9 - sz / 2 + 1,
                           MAGENTA_SH))
        layers.append((bangs, ax - DS_BANGS_ORIGIN[0], ay - DS_BANGS_ORIGIN[1], MAGENTA))
        for im, x, y, _ in layers:      # 1 px black outline, like the game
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


def cell(im, box=None):
    W = 32 * Z
    g = Image.new('RGBA', (W, W), (236, 236, 240, 255))
    d = ImageDraw.Draw(g)
    for t in range(0, W + 1, Z):
        d.line([(t, 0), (t, W)], fill=(210, 210, 220, 255))
        d.line([(0, t), (W, t)], fill=(210, 210, 220, 255))
    g.alpha_composite(im.resize((W, W), Image.NEAREST))
    d = ImageDraw.Draw(g)
    if box:
        d.rectangle([box[0] * Z, box[1] * Z, box[2] * Z - 1, box[3] * Z - 1], outline=(230, 30, 30, 255), width=3)
    d.rectangle([0, 0, W - 1, W - 1], outline=(60, 60, 70, 255), width=2)
    return g


def sheet(cells, title, font):
    W = 32 * Z
    rows = (len(cells) + COLS - 1) // COLS
    s = Image.new('RGB', (COLS * (W + 16) + 16, rows * (W + LH + 16) + 60), (255, 255, 255))
    d = ImageDraw.Draw(s)
    d.text((16, 16), title, fill=(0, 0, 0), font=font)
    for k, (label, im) in enumerate(cells):
        r, c = divmod(k, COLS)
        x, y = 16 + c * (W + 16), 60 + r * (W + LH + 16)
        d.text((x, y), f'{k + 1}. {label}', fill=(0, 0, 0), font=font)
        s.paste(im, (x, y + LH))
    return s


def prompts():
    """docs/player_sprite_kit/step2_sheets.txt -> {'HEADER', 'FOOTER', 'BADELINE', <label>: text}"""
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
    meta = load_hair_meta(sprites_xml)['player_no_backpack']
    bmeta = hair_meta(sprites_xml, 'badeline')
    with kit_output(out) as stage:
        generate(stage, van, meta, bmeta, font)


def generate(out, van, meta, bmeta, font):
    # ---- step 1: the 12-pose concept (re-roll of docs/sprite_kit/player_try with the hair as magenta)
    s1 = os.path.join(out, 'step1_concept')
    os.makedirs(s1)
    poses = [('idle', 'idle', 0), ('walk', 'walk', 3), ('run', 'runFast', 3), ('jump', 'jumpFast', 0),
             ('fall', 'fall', 2), ('dash', 'dash', 1), ('climb', 'climb', 3), ('duck', 'duck', None),
             ('wall slide', 'slide', 0), ('push', 'push', 4), ('look up', 'lookUp', 3), ('edge', 'edge', 2)]
    cells, cur = [], []
    for k, (lab, a, i) in enumerate(poses):
        name = a if i is None else f'{a}{i:02d}'
        p = os.path.join(van, 'player_no_backpack', name + '.png')
        p = p if os.path.exists(p) else os.path.join(van, 'player', name + '.png')
        hm = meta.get(a)
        im = guide_frame(p, hm[i or 0] if hm and (i or 0) < len(hm) else None)
        bb = im.getbbox() if k == 0 else None
        if k == 0:
            print('idle size incl. hair', bb[2] - bb[0], 'x', bb[3] - bb[1])
        cells.append((lab, cell(im, bb)))
        cur.append((lab, cell(Image.open(os.path.join(ROOT, 'mod/Graphics/Atlases/Gameplay/DeepSeekChan/player',
                                                       name + '.png')).convert('RGBA'))))
    sheet(cells, 'Madeline (Celeste), 32x32 px frames at 8x. Magenta = the hair the game draws. Red box = her size.',
          font).save(os.path.join(s1, '1_madeline_poses.png'))
    shutil.copy(DS_MASTER, os.path.join(s1, '2_ds_master.png'))
    shutil.copy(DS_NORMAL, os.path.join(s1, '3_ds_normal.png'))
    sheet(cur, 'Current DeepSeek-chan sprite (the one to replace), same frames, without the game hair.',
          font).save(os.path.join(s1, '4_current_skin.png'))
    shutil.copy(os.path.join(PROMPTS, 'step1_concept.txt'), os.path.join(s1, 'prompt.txt'))

    # ---- step 2: one sheet per animation group, every unique frame once
    seen, repeats, chunks = {}, {}, []
    for label, src, anims, what in ANIMS:
        new = []
        for a in anims:
            for name, path, folder in frames_of(van, src, a):
                k = key(path)
                full = ('badeline/' if src == 'badeline' else '') + name
                if k in seen:
                    repeats[full] = seen[k]
                else:
                    seen[k] = full
                    new.append((full, path, folder))
        if not new:
            continue
        parts = -(-len(new) // MAXN)
        size = -(-len(new) // parts)
        for s in range(0, len(new), size):
            part = {'label': label + ('' if parts == 1 else f' ({s // size + 1}/{parts})'),
                    'what': what, 'source': src, 'frames': new[s:s + size]}
            prev = chunks[-1] if chunks else None
            if (prev and parts == 1 and prev['source'] == src and len(prev['frames']) + len(new) <= MAXN
                    and prev['label'] != 'idle'):
                # pack a short animation into the previous sheet (never into the idle sheet)
                prev['label'] += ' + ' + label.replace('Badeline: ', '')
                prev['what'] += '; then ' + what
                prev['frames'] += part['frames']
            else:
                chunks.append(part)
    P = prompts()
    s2 = os.path.join(out, 'step2_sheets')
    plan = []
    for n, ch in enumerate(chunks, 1):
        slug = ch['label'].replace('Badeline: ', 'badeline_').replace(' + ', '_').replace(' ', '_') \
            .replace('(', '').replace(')', '').replace('/', 'of')
        d = os.path.join(s2, f'{n:02d}_{slug}')
        os.makedirs(d)
        cells = []
        for full, path, folder in ch['frames']:
            a, i = split(full.split('badeline/')[-1])
            hm = (bmeta if ch['source'] == 'badeline' else meta).get(a)
            cells.append((full, cell(guide_frame(path, hm[i] if hm and i < len(hm) else None))))
        who = 'Badeline (Madeline\'s dark reflection)' if ch['source'] == 'badeline' else 'Madeline'
        sheet(cells, f'Sheet {n}: {ch["label"]}. {who}, 32x32 frames at 8x. Magenta = game hair.'
              if len(ch['label']) < 30 else f'Sheet {n}: {ch["label"]}. 32x32 frames at 8x.', font).save(os.path.join(d, '1_guide.png'))
        if os.path.exists(CONCEPT):
            shutil.copy(CONCEPT, os.path.join(d, '2_ds_concept.png'))
        if n > 1 and os.path.exists(IDLE):
            shutil.copy(IDLE, os.path.join(d, '3_ds_idle.png'))
        ref = os.path.join(REFS, f'{n:02d}.png')
        has_ref = n > 1 and os.path.exists(IDLE) and os.path.exists(ref)
        if has_ref:
            shutil.copy(ref, os.path.join(d, '4_ds_fullbody.png'))
        body = [P['HEADER_IDLE' if n == 1 else 'HEADER'],
                f'This sheet: {ch["label"]}, {len(ch["frames"])} cells.\nWhat happens: {ch["what"]}.']
        if ch['source'] == 'badeline':
            body.append(P['BADELINE'])
        if has_ref:
            body.append(P['REFS'])
        body.append(P['FOOTER'])
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write('\n\n'.join(body) + '\n')
        plan.append({'sheet': os.path.basename(d), 'label': ch['label'], 'source': ch['source'],
                     'frames': [f for f, _, _ in ch['frames']]})
    json.dump({'sheets': plan, 'repeats': repeats, 'skipped_anims': SKIPPED},
              open(os.path.join(out, 'plan.json'), 'w'), indent=1)
    print(len(plan), 'sheets,', sum(len(p['frames']) for p in plan), 'frames,', len(repeats), 'repeats')
    for p in plan:
        print(' ', p['sheet'], len(p['frames']))


if __name__ == '__main__':
    main()

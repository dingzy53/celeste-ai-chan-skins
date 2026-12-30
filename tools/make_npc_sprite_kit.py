"""Build the Nano Banana jobs that redraw Granny's and Oshiro's in-game sprites as GPT-chan and Gemini-chan.

usage: make_npc_sprite_kit.py <vanilla characters dir> lock|rest [<job dir>]
    lock   the first sheet of each character (its idle): approve these first
    rest   every other sheet; each gets the approved idle sheet of its character as image 4
           (portrait_kit/cast/sprites/<char>_lock.png, copied from the lock job's results)
default job dir: ~/Downloads/nano-banana-npc-<lock|rest>

Same scheme as make_boss_kit.py: every unique vanilla frame is drawn once, at 8x on a labelled pixel
grid, up to 9 per sheet, cropped to the union of the group's bounding boxes. plan.json (in the job
dir and docs/npc_sprite_kit/plan_<char>.json) records sheets, boxes, frames and repeats for
tools/build_npc_sprites.py. oshiro_boss_lightning (an effect) stays vanilla.
"""
import hashlib, json, os, shutil, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from make_boss_kit import cell, sheet  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, 'docs', 'npc_sprite_kit')
GEN = os.path.join(ROOT, 'portrait_kit', 'generated')
LOCKS = os.path.join(ROOT, 'portrait_kit', 'cast', 'sprites')
DS_SPRITE = os.path.join(ROOT, 'portrait_kit', 'cast', 'step1', '05_rice_design', '3_ds_sprite.png')
MAXN = 9
DARK = set()   # characters drawn on a mid grey-blue grid (e.g. {'gpt'}); the approved GPT lock used the light grid
DARK_GRID = {'bg': (120, 130, 155), 'line': (140, 150, 175)}
r = lambda a, b: list(range(a, b + 1))
CHARS = {
    # char: (vanilla dir, frame size, master portrait, [(label, [(path, frames)], what happens)])
    'gpt': ('oldlady', 32, 'gpt_master.png', [
        ('idle', [('idle', r(0, 11))], 'standing, leaning on her staff, breathing (looping)'),
        ('walk', [('walk', r(0, 7))], 'walking slowly to the right with her staff (looping)'),
        ('laugh', [('laugh', r(0, 3))], 'laughing, shoulders shaking (looping)'),
        ('air quotes', [('quotes', r(0, 11))], 'raises both hands and makes sarcastic "air quotes"'),
        ('point staff', [('quotes', r(12, 28))], 'points her staff forward at the climber and holds it'),
    ]),
    'gemini': ('oshiro', 96, 'gm_master.png', [
        ('idle', [('oshiro', r(31, 41))], 'the ghost hotel host floating in place, bobbing (looping)'),
        ('appear', [('oshiro', r(0, 30))], 'appears: a cyan spirit swirl gathers and she materialises'),
        ('move', [('oshiro', r(42, 52))], 'floating forward (looping)'),
        ('transform', [('oshiro', r(53, 72))],
         'she loses control and swells into her giant shadow form, cyan energy swirling around'),
        ('fall + ground', [('oshiro', r(73, 86))], 'faints and falls to the ground, then lies there dazed'),
        ('side + recover', [('oshiro', r(87, 101))], 'turned sideways; then gets up again'),
        ('sweep', [('sweep', r(0, 18))], 'sweeping the floor with a broom, then putting the broom away'),
    ]),
    'gemini_boss': ('oshiro', 96, 'gm_master.png', [
        ('boss idle', [('boss', r(13, 20))],
         'the giant shadow-cat boss form floats, chasing the climber (looping)'),
        ('boss respawn', [('boss', r(0, 12))],
         'the boss form re-forms out of a cyan spirit blob and a small ghost, growing into the giant head'),
        ('boss charge + dash', [('boss', r(21, 37))], 'the boss winds up, then dashes forward'),
        ('boss transform back', [('boss', r(38, 67))], 'the boss form shrinks back into the small host'),
        ('boss hurt', [('boss', r(68, 72))], 'the boss is hurt and flashes'),
    ]),
}
WHO = {
    'gpt': ('GPT-chan', 'Granny, an old lady with white hair, a green jacket and a cane',
            'image 2 is GPT-chan (white dragon girl): long white hair, two small white horns, pointed '
            'ears, a white dress, small white dragon wings and a white dragon tail; she holds a white '
            'staff with a dragon head where Granny holds her cane. Use ONLY these flat colours, no '
            'dithering, no checkerboard, no noise: outline #1A1620, hair and dress #F4F2FA, their shade '
            '#B9B4CC, horns #E6E0D0 with shade #A89F8A, skin #F6D9C8, eyes #6E66A0, staff #D8D2E8 '
            'with a blue eye #4A7BD8. Large calm areas of one colour, like image 3. At this tiny size simplify: the hair is one '
            'solid white shape with a few grey shade pixels, the horns are two small pale bumps, the wings '
            'are hidden behind her'),
    'gemini': ('Gemini-chan', 'Oshiro, a small ghost hotel host with black hair and a green suit',
               'image 2 is Gemini-chan (cat girl): blue-to-violet-pink curly hair, cat ears, a cat tail, '
               'a navy-purple top and a white skirt; like Oshiro she is a ghost who floats (no feet on '
               'the ground) and her colours are a little translucent at the bottom'),
    'gemini_boss': ('Gemini-chan\'s boss form', 'Oshiro\'s boss form: a giant white ghost face with red '
                    'eyes and fangs over his small body',
                    'image 2 is Gemini-chan (cat girl). Her boss form is a giant SHADOW CAT head: '
                    'dark violet-black (#2A1E4A, shade #1A1230, outline #0C0818), pointed cat ears, '
                    'glowing red-pink eyes (#FF3A6E), white fangs, with her small cat-girl body below it '
                    'exactly where Oshiro\'s small body is. Same size and shape of the head as Oshiro\'s '
                    'ghost face so the hitbox reads the same'),
}


def main():
    van_root, mode = sys.argv[1:3]
    job = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser(f'~/Downloads/nano-banana-npc-{mode}')
    font = load_font(22)
    head = open(os.path.join(KIT, 'prompt.txt'), encoding='utf-8').read().strip()
    with kit_output(job) as stage:
        generate(stage, job, van_root, mode, font, head)


def generate(stage, job, van_root, mode, font, head):
    os.makedirs(KIT, exist_ok=True)
    for char, (vdir, size, master, groups) in CHARS.items():
        van = os.path.join(van_root, vdir)
        seen, repeats, chunks = {}, {}, []
        for label, srcs, what in groups:
            new = []
            for path, frames in srcs:
                for i in frames:
                    name = f'{path}{i:02d}'
                    k = hashlib.md5(Image.open(os.path.join(van, name + '.png')).convert('RGBA').tobytes()).hexdigest()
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
                chunks.append({'label': label + ('' if parts == 1 else f' ({s // n + 1}/{parts})'),
                               'what': what, 'frames': new[s:s + n]})
        plan = []
        lock = os.path.join(LOCKS, f'{char}_lock.png')
        name, was, design = WHO[char]
        for k, ch in enumerate(chunks, 1):
            sid = f'{char}_{k:02d}_' + ch['label'].replace(' + ', '_').replace(' ', '_').replace('(', '') \
                .replace(')', '').replace('/', 'of')
            ims = [Image.open(os.path.join(van, f + '.png')).convert('RGBA') for f in ch['frames']]
            box = None
            for im in ims:
                b = im.getbbox() or (0, 0, 1, 1)
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            box = (max(box[0] - 1, 0), max(box[1] - 1, 0), min(box[2] + 1, size), min(box[3] + 1, size))
            plan.append({'sheet': sid, 'label': ch['label'], 'box': box, 'frames': ch['frames']})
            if (mode == 'lock') != (k == 1):
                continue
            d = os.path.join(stage, sid)
            os.makedirs(d)
            grid = DARK_GRID if char in DARK else {}
            sheet([(f, cell(im.crop(box), **grid)) for f, im in zip(ch['frames'], ims)],
                  f'{was.split(",")[0]} (Celeste), "{ch["label"]}": {box[2] - box[0]}x{box[3] - box[1]} px '
                  f'frames at 8x, in animation order.', font).save(os.path.join(d, '1_guide.png'))
            shutil.copy(os.path.join(GEN, master), os.path.join(d, '2_master.png'))
            shutil.copy(DS_SPRITE, os.path.join(d, '3_ds_sprite.png'))
            text = head.replace('{NAME}', name).replace('{WAS}', was).replace('{DESIGN}', design)
            if mode == 'rest':
                if not os.path.exists(lock):
                    raise SystemExit(f'missing {lock}: approve the lock job first')
                shutil.copy(lock, os.path.join(d, '4_lock.png'))
                text += ('\n\nImage 4 is our approved first sheet of ' + name + ': she must look EXACTLY like '
                         'that in every cell (same hair, face, clothes, colours, outline and pixel size).')
            text += f'\n\nThis sheet: {ch["label"]}, {len(ch["frames"])} frames. What happens: {ch["what"]}.\n'
            open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(text)
        out = {'char': char, 'vanilla': vdir, 'size': size, 'sheets': plan, 'repeats': repeats}
        json.dump(out, open(os.path.join(KIT, f'plan_{char}.json'), 'w'), indent=1)
        print(char, len(chunks), 'sheets,', sum(len(c['frames']) for c in chunks), 'frames,', len(repeats), 'repeats')
    print('job ->', job)


if __name__ == '__main__':
    main()

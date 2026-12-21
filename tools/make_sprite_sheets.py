"""Make the per-animation reference sheets for redrawing Theo as Claude-chan (Nano Banana).

usage: make_sprite_sheets.py <vanilla characters dir> <out dir>
Every unique Theo frame appears once (exact repeats are listed in plan.json and reuse the
redrawn frame). Frames are grouped by animation, at most 12 per sheet, laid out exactly like
the approved concept sheet (4x3 cells, 32x32 frames drawn at 8x on a pixel grid). Writes
sheet_NN.png, plan.json (sheet -> cells -> frame names, plus repeats) and PROMPTS.md.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from celeste_data import font as load_font  # noqa: E402

Z, COLS, ROWS, LH = 8, 4, 3, 34
# (label, folder, prefix, frames, what happens) in Sprites.xml order
ANIMS = [
    ('idle', 'theo', 'theo', range(0, 10), 'standing idle, gentle breathing / weight shift'),
    ('yolo', 'theo', 'theo', range(10, 18), 'raises one arm high in excitement ("YOLO!"), then lowers it'),
    ('think', 'theo', 'theo', range(18, 34), 'hand to chin, thinking, then back to idle'),
    ('lookBack', 'theo', 'theo', range(34, 50), 'turns her head to look back over her shoulder, then turns back'),
    ('walk', 'theo', 'theo', range(50, 60), 'walking cycle to the right'),
    ('duck + crawl', 'theo', 'theo', range(60, 75), 'crouches down, then crawls forward on hands and knees (crawl loop)'),
    ('givePhone', 'theo', 'theo', range(75, 86), 'hands her phone forward to someone, then back to idle'),
    ('getPhone + usePhone', 'theo', 'theo', range(86, 101), 'takes out the phone, then looks at it and taps it (loop)'),
    ('vent', 'theo', 'theo', range(101, 124), 'walks to a wall vent, pulls hard on the vent cover, it pops off and she falls on her back, then gets up'),
    ('selfie', 'theo', 'theo', range(124, 140), 'holds the phone out at arm\'s length and takes a selfie'),
    ('idleEdge + falling', 'theo', 'theo', range(140, 148), 'standing at a ledge edge (balancing), then falling through the air'),
    ('hitGround + ground', 'theo', 'theo', range(148, 168), 'lands hard on the ground, lies there (talking while lying), then recovers and stands up'),
    ('comfort', 'theo', 'theo', range(168, 176), 'sitting and comforting / hugging someone beside her (loop)'),
    ('sitDown + sleep', 'theo', 'theo', range(176, 189), 'sits down against something, falls asleep; reversed for waking up'),
    ('run', 'theo', 'run', range(0, 8), 'running cycle to the right'),
    ('tired', 'theo', 'tired', range(0, 6), 'exhausted, bent over and panting (loop)'),
    ('alert', 'theo', 'alert', range(0, 9), 'startled: jumps a little in surprise'),
]


def key(path):
    a = np.array(Image.open(path).convert('RGBA'))
    a[a[..., 3] == 0] = 0
    return a.tobytes()


def cell(im, font, label):
    g = Image.new('RGBA', (32 * Z, 32 * Z), (236, 236, 240, 255))
    d = ImageDraw.Draw(g)
    for i in range(0, 32 * Z + 1, Z):
        d.line([(i, 0), (i, 32 * Z)], fill=(210, 210, 220, 255))
        d.line([(0, i), (32 * Z, i)], fill=(210, 210, 220, 255))
    g.alpha_composite(im.convert('RGBA').resize((32 * Z, 32 * Z), Image.NEAREST))
    ImageDraw.Draw(g).rectangle([0, 0, 32 * Z - 1, 32 * Z - 1], outline=(60, 60, 70, 255), width=2)
    return g


def main():
    src, out = sys.argv[1:]
    os.makedirs(out, exist_ok=True)
    font = load_font(22)
    seen, repeats, chunks = {}, {}, []
    for label, folder, prefix, rng, what in ANIMS:
        new = []
        for i in rng:
            name = f'{prefix}{i:02d}'
            k = key(os.path.join(src, folder, name + '.png'))
            if k in seen:
                repeats[name] = seen[k]
            else:
                seen[k] = name; new.append(name)
        parts = -(-len(new) // 12)
        size = -(-len(new) // parts)          # split long animations evenly
        for s in range(0, len(new), size):
            chunks.append([(label, what, new[s:s + size], f'{s // size + 1}/{parts}')])
    merged = []                                # pack short neighbours into one sheet
    for ch in chunks:
        if merged and sum(len(p[2]) for p in merged[-1]) + len(ch[0][2]) <= 12:
            merged[-1] += ch
        else:
            merged.append(ch)
    chunks = []
    for m in merged:
        chunks.append({'anims': [{'anim': l, 'what': w, 'part': pt, 'frames': f} for l, w, f, pt in m],
                       'frames': [n for _, _, f, _ in m for n in f]})
    # Chapter 5 crystal: only Claude-chan herself is redrawn; the crystal and shards stay vanilla
    crys = {'anims': [{'anim': 'crystal (Ch.5)', 'part': '1/1', 'frames': ['theoCrystal/idle00', 'theoCrystal/shatter16'],
                       'what': '1: curled up asleep inside a floating crystal (draw only her, small, same size and spot); '
                               '2: lying unconscious on the ground after the crystal shatters'}],
            'frames': ['theoCrystal/idle00', 'theoCrystal/shatter16'], 'crop': [16, 16]}
    chunks.append(crys)
    W = 32 * Z
    for n, ch in enumerate(chunks, 1):
        rows = (len(ch['frames']) + COLS - 1) // COLS
        sheet = Image.new('RGB', (COLS * (W + 16) + 16, rows * (W + LH + 16) + 60), (255, 255, 255))
        d = ImageDraw.Draw(sheet)
        names = ' + '.join(a['anim'] + ('' if a['part'] == '1/1' else f" ({a['part']})") for a in ch['anims'])
        d.text((16, 16), f"Sheet {n}: {names}. 32x32 frames at 8x, in animation order.", fill=(0, 0, 0), font=font)
        for k, name in enumerate(ch['frames']):
            r, c = divmod(k, COLS); x = 16 + c * (W + 16); y = 60 + r * (W + LH + 16)
            d.text((x, y), f'{k + 1}. {name}', fill=(0, 0, 0), font=font)
            path = os.path.join(src, name if '/' in name else 'theo/' + name) + '.png'
            im = Image.open(path)
            if 'crop' in ch:
                cx, cy = ch['crop']; im = im.crop((cx, cy, cx + 32, cy + 32))
            sheet.paste(cell(im, font, name), (x, y + LH))
        sheet.save(os.path.join(out, f'sheet_{n:02d}.png'))
        ch['sheet'] = f'sheet_{n:02d}.png'
    json.dump({'sheets': chunks, 'repeats': repeats}, open(os.path.join(out, 'plan.json'), 'w'), indent=1)
    print(len(chunks), 'sheets,', sum(len(c['frames']) for c in chunks), 'frames,', len(repeats), 'repeats')
    for c in chunks:
        print(c['sheet'], ' + '.join(a['anim'] + ' ' + a['part'] for a in c['anims']), len(c['frames']))


if __name__ == '__main__':
    main()

"""Build GPT-chan's (Granny) and Gemini-chan's (Oshiro, boss form) in-game sprites from the Nano Banana sheets.

usage: build_npc_sprites.py <vanilla dir> <mod root> <results dir> [<results dir> ...] [--preview DIR] [--require-all]
    the first dir that has a sheet wins: put portrait_kit/cast/sprites/approved (picked re-rolls) first
    --require-all fails before writing any character if sheets are missing

The sheets are those of docs/npc_sprite_kit/plan_<char>.json (tools/make_npc_sprite_kit.py);
<results>/<sheet>.png is looked up in each results dir (the lock job and the rest job). Per
character: every frame is read back to pixels (tools/snap_sheets.py), all share one palette, each
is pasted at its guide crop box nudged onto the vanilla frame, repeats copy their first frame.
A character is built only when all its sheets are there. Writes
  <mod>/Graphics/Atlases/Gameplay/GPTChan/oldlady/*.png        (granny)
  <mod>/Graphics/Atlases/Gameplay/GeminiChan/oshiro/*.png      (oshiro, oshiro_boss)
and the vanilla Sprites.xml blocks with only path= changed into <mod>/Graphics/<Folder>/xml/Sprites.xml.
oshiro_boss_lightning (an effect) keeps the vanilla textures.
"""
import json, os, re, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snap_sheets as snap  # noqa: E402
import vanilla_effects as fx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, 'docs', 'npc_sprite_kit')
# folder -> (plans, out dir in Gameplay, sprite ids whose path= points there)
TARGETS = {
    'GPTChan': (['gpt'], 'GPTChan/oldlady', ['granny']),
    'GeminiChan': (['gemini', 'gemini_boss'], 'GeminiChan/oshiro', ['oshiro', 'oshiro_boss']),
}


def find(res_dirs, sheet):
    for d in res_dirs:
        p = os.path.join(d, sheet + '.png')
        if os.path.exists(p):
            return p
    return None


def main():
    args = sys.argv[1:]
    require_all = '--require-all' in args
    if require_all:
        args.remove('--require-all')
    preview = None
    if '--preview' in args:
        i = args.index('--preview'); preview = args[i + 1]; del args[i:i + 2]
    vanilla, mod, *res_dirs = args
    gp = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay')
    ready = []
    for folder, (chars, out, ids) in TARGETS.items():
        plans = []
        for c in chars:
            with open(os.path.join(KIT, f'plan_{c}.json')) as f:
                plans.append(json.load(f))
        missing = [s['sheet'] for p in plans for s in p['sheets'] if not find(res_dirs, s['sheet'])]
        if missing:
            reason = f'{folder}: skipped, {len(missing)} sheets missing (first: {missing[0]})'
            if require_all:
                raise SystemExit(reason)
            print(reason)
            continue
        ready.append((folder, plans, out, ids))
    for folder, plans, out, ids in ready:
        raw, meta = {}, {}
        for p in plans:
            van = os.path.join(vanilla, 'characters', p['vanilla'])
            for sh in p['sheets']:
                a = np.array(Image.open(find(res_dirs, sh['sheet'])).convert('RGB'))
                x0, y0, x1, y1 = sh['box']
                for name, c in zip(sh['frames'], snap.cells(a, len(sh['frames']), x1 - x0, y1 - y0)):
                    fr = snap.frame(a, c, x1 - x0, y1 - y0)
                    # the kit pads each crop box by 1 px, so its outer ring is empty in vanilla; there the
                    # sampler mostly picks up the cell's border line
                    fr[0, :, 3] = fr[-1, :, 3] = fr[:, 0, 3] = fr[:, -1, 3] = 0
                    raw[name] = fr
                    meta[name] = (sh['box'], os.path.join(van, name + '.png'), p['size'])
        frames = snap.quantise(raw, 32, keep=[(255, 255, 255), (0, 0, 0)])
        dst = os.path.join(gp, out)
        os.makedirs(dst, exist_ok=True)
        low, restored = [], []
        for name, fr in frames.items():
            box, vpath, size = meta[name]
            v = np.array(Image.open(vpath).convert('RGBA'))
            img, (score, _, _) = snap.place(fr, box, v, (size, size))
            if score < .35:
                low.append(f'{name}:{score:.2f}')
            img, n = fx.restore_white(img, v)   # flashes and sparks the sampler took for background
            if n:
                restored.append(name)
            Image.fromarray(img).save(os.path.join(dst, name + '.png'))
        print(folder, 'white effects put back:', ', '.join(restored) or 'none')
        for p in plans:
            for name, first in p['repeats'].items():
                Image.open(os.path.join(dst, first + '.png')).save(os.path.join(dst, name + '.png'))
        # Sprites.xml: vanilla blocks, only the root path changed
        src = open(os.path.join(vanilla, 'Sprites.xml'), encoding='utf-8-sig').read()
        blocks = []
        for sid in ids:
            b = re.search(rf'^\s*<{sid} path="[^"]*"[^>]*>.*?</{sid}>', src, re.M | re.S).group(0).strip()
            blocks.append(re.sub(r'path="characters/[^"]*/"', f'path="{out}/"', b, count=1))
        xd = os.path.join(mod, 'Graphics', folder, 'xml')
        os.makedirs(xd, exist_ok=True)
        open(os.path.join(xd, 'Sprites.xml'), 'w').write(
            '<?xml version="1.0" encoding="utf-8" ?>\n<Sprites>\n  ' + '\n\n  '.join(blocks) + '\n</Sprites>\n')
        print(folder, len(os.listdir(dst)), 'frames; low overlap with vanilla:', low or 'none')
        if preview:
            os.makedirs(preview, exist_ok=True)
            names = sorted(os.listdir(dst))
            size = Image.open(os.path.join(dst, names[0])).width
            Zp, C = (3 if size > 64 else 6), 16
            img = Image.new('RGBA', (C * size * Zp, -(-len(names) // C) * size * Zp), (40, 40, 56, 255))
            for k, f in enumerate(names):
                im = Image.open(os.path.join(dst, f)).convert('RGBA').resize((size * Zp, size * Zp), Image.NEAREST)
                img.alpha_composite(im, ((k % C) * size * Zp, (k // C) * size * Zp))
            img.save(os.path.join(preview, folder + '_sprites.png'))


if __name__ == '__main__':
    main()

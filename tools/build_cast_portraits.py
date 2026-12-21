"""Build the v1.6 cast's dialogue portraits (GPT-chan, Gemini-chan, the dad, Qwen-chan) + their Portraits.xml.

usage: build_cast_portraits.py <sheets dir> <vanilla dir> <mod root> [<preview dir>]

<sheets dir> holds the approved Nano Banana results named by sheet id (gp_normal.png, ...,
qw_phone.png); see tools/cast_data.py for which vanilla frames each sheet covers. A character is
built only when all its sheets are there. Alignment, keying, background and crop reuse
build_portraits.py; each character gets its own general-skin folder:
  mod/Graphics/Atlases/Portraits/<Folder>/<dir>/<emotion>NN.png
  mod/Graphics/<Folder>/xml/Portraits.xml   (the vanilla block, only path= and textbox= changed)
"""
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_portraits as bp  # noqa: E402
from cast_data import SHEETS, FRAMES, EXTRA, CHARS  # noqa: E402

BOX = {'gp': (70, 40, 700), 'gm': (70, 40, 700), 'lw': (40, 20, 780), 'qw': (40, 20, 780)}
TEXTBOX = {'gp': {'granny': 'GPTChan/granny'}, 'gm': {'oshiro': 'GeminiChan/oshiro'}}


def single(path):
    """a one-image sheet (Qwen-chan's phone portrait) -> {0: aligned RGBA panel}"""
    im = Image.open(path).convert('RGB').resize((bp.P, bp.P), Image.LANCZOS)
    rgb, a = bp.key(np.asarray(im, dtype=np.float32) / 255)
    return {0: Image.fromarray((np.clip(np.dstack([rgb, a]), 0, 1) * 255).astype(np.uint8), 'RGBA')}


def fill(d, emo, frames):
    extra = EXTRA.get((d, emo), {})
    out = {}
    for i in FRAMES[d][emo]:
        if i in frames:
            out[i] = frames[i]
        elif i in extra:
            out[i] = frames[extra[i]]
        elif i == 3 and 1 in frames:
            out[i] = frames[1]
        else:
            out[i] = frames[0]
    return out


def main():
    sheets, vanilla, mod = sys.argv[1:4]
    preview = sys.argv[4] if len(sys.argv) > 4 else None
    have = {os.path.splitext(f)[0]: os.path.join(sheets, f) for f in os.listdir(sheets)}
    atlas = os.path.join(mod, 'Graphics', 'Atlases', 'Portraits')
    total = 0
    for pre, (folder, pid, dirs, refsid, bgc) in CHARS.items():
        mine = [s for s in SHEETS if s.startswith(pre + '_')] or [pre + '_phone']
        if not all(s in have for s in mine):
            print(f'{folder}: skipped, missing', [s for s in mine if s not in have])
            continue
        bg = bp.background(*bgc)
        built = {}
        if refsid is None:   # Qwen-chan: one frame
            (d,) = dirs
            built[(d, 'normal')] = {0: bp.finish(single(have[mine[0]])[0], bg, BOX[pre], False)}
        else:
            ref = bp.panels(have[refsid], len(SHEETS[refsid][2]))[0]
            per = {}
            for sid in mine:
                d, emo, frames = SHEETS[sid]
                fr = bp.sheet_frames(have[sid], frames, None if sid == refsid else ref, min_peak=0.2)
                per.setdefault((d, emo), {}).update({f: bp.finish(im, bg, BOX[pre], False) for f, im in fr.items()})
            for (d, emo), fr in per.items():
                built[(d, emo)] = fill(d, emo, fr)
        for (d, emo), fr in built.items():
            bp.save(os.path.join(atlas, dirs[d]), emo, fr)
            total += len(fr)
        xd = os.path.join(mod, 'Graphics', folder, 'xml')
        os.makedirs(xd, exist_ok=True)
        with open(os.path.join(xd, 'Portraits.xml'), 'w') as f:
            f.write(bp.xml_blocks(os.path.join(vanilla, 'Portraits.xml'), [pid], dirs, TEXTBOX.get(pre, {})))
        print(folder, sum(len(v) for v in built.values()), 'frames')
        if preview:
            os.makedirs(preview, exist_ok=True)
            rows = sorted(built.items())
            W = max(len(fr) for _, fr in rows) * (bp.OUT + 4)
            sheet = Image.new('RGB', (W, len(rows) * (bp.OUT + 4)), (30, 30, 40))
            for y, (_, fr) in enumerate(rows):
                for x, i in enumerate(sorted(fr)):
                    sheet.paste(fr[i], (x * (bp.OUT + 4), y * (bp.OUT + 4)))
            sheet.save(os.path.join(preview, folder + '.png'))
    print('frames:', total)


if __name__ == '__main__':
    main()

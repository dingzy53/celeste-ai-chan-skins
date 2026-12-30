"""Turn the generated portrait sheets into Celeste dialogue portraits + Portraits.xml.

usage: build_portraits.py <sheets dir> <vanilla Content/Graphics> <mod root> [<preview dir>]

<sheets dir> holds one image per sheet id (ds_normal.png, cl_wtf.png, ...): a grid of panels on
a flat #00FF00 background (3x2 for 5-6 panels, 2x2 for 4), panel order = the sheet's frame list.

Per character, every panel is aligned to panel 1 of its sheet, and panel 1 is aligned (scale +
offset, matched on the silhouette) to panel 1 of the character's `normal` sheet, so frames don't
jitter within an emotion and the head stays put when the emotion changes. Then: green key ->
soft background -> vanilla-like tight crop -> 160x160 (Claude-chan is mirrored to face right,
like vanilla). Frame numbers/counts follow vanilla exactly, so all vanilla animations, timings
and sfx indexes keep working. Mirror (ch.5) and togetherZoom frames are derived.
"""
import os, sys, re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_output import frame_output  # noqa: E402
from badeline_emotion_kit import SHEETS as BADELINE_SHEETS

P = 840                      # working panel size
OUT = 160
STD = [0, 1, 2, 4, 5, 6]

# sheet id -> frame number of each panel (row-major)
SHEETS = {
    'ds_normal': STD, 'ds_distracted': STD, 'ds_sad': STD, 'ds_sadder': STD,
    'ds_deadpan': [0, 1, 2, 4, 5, 8], 'ds_determined': STD, 'ds_determinedclosed': [7, 8, 9, 10],
    'ds_surprised': STD, 'ds_upset': STD, 'ds_angry': STD, 'ds_panic': [0, 1, 2, 3, 4],
    'ds_peaceful': [0, 1, 2, 3], 'ds_together': STD,
    'dsph_normal': STD, 'dsph_distracted': STD, 'dsph_sad': STD, 'dsph_surprised': STD,
    'dsph_upset': STD, 'dsph_angry': STD,
    'cl_normal': STD, 'cl_normal_glance': [7, 8, 9, 0], 'cl_excited': STD, 'cl_thinking': STD,
    'cl_worried': STD, 'cl_wtf': STD, 'cl_serious': STD, 'cl_nailedit': [0, 1, 2, 3],
    'cl_yolo': [0, 1, 2, 3],
}
# Badeline candidates (hc = Harness-chan, nj = 奶鲸, px = Proxy-chan): normal + the 22 step 3 sheets
BADELINE = ('hc', 'nj', 'px')
for _pre in BADELINE:
    SHEETS[f'{_pre}_normal'] = STD
    for _s, (_emo, _fr) in BADELINE_SHEETS.items():
        SHEETS[f'{_pre}_{_s}'] = _fr
# Badeline sheet -> ghost emotion
BADELINE_EMO = {s: emo for s, (emo, _) in BADELINE_SHEETS.items()}
BADELINE_EMO['normal'] = 'normal'
# sheets whose panels are a movement (lean in, crawl in, turn): no alignment at all
MOTION = {'freakB_begin', 'freakC_begin', 'serious_begin'}
# sheets in a different framing from `normal` (peeking from the edge): align panels to panel 1 only
FREE = {'freakB', 'freakB_giggle', 'freakC'}
# frames not drawn in any sheet: frame <- source frame
BADELINE_EXTRA = {
    'scoff': {13: 0}, 'sigh': {13: 7}, 'freakB': {17: 16, 18: 0},
    'freakC': {3: 2, 4: 1, 5: 0, 8: 6, 9: 7, 17: 0},
    'serious': {1: 0, 2: 0, 4: 3, 6: 5, 8: 7, 9: 7, 10: 7, 17: 7, 18: 21, 19: 21, 20: 21, 27: 25},
}
# vanilla frame counts per atlas dir / emotion
COUNTS = {
    'madeline': dict(angry=7, deadpan=9, determined=11, distracted=10, normal=7, panic=5, peaceful=4,
                     sad=7, sadder=7, surprised=7, together=7, upset=7),
    'madelineph': dict(angry=7, distracted=10, normal=7, sad=7, surprised=7, upset=7),
    'theo': dict(excited=7, nailedit=4, normal=10, serious=7, thinking=7, worried=7, wtf=7, yolo=4),
    'ghost': dict(angry=7, angryAlt=7, concerned=7, freakA=11, freakB=19, freakC=18, normal=7, sad=5,
                  scoff=14, serious=30, sigh=14, upset=7, worried=7, worriedAlt=7, yell=7),
}
MIRROR = {'madelinemirror': ('madeline', ['angry', 'deadpan', 'determined', 'distracted', 'normal',
                                          'panic', 'sad', 'surprised', 'upset']),
          'theomirror': ('theo', list(COUNTS['theo']))}
CHAR = {
    # prefix: (mod folder, reference sheet, background top/bottom, crop box in aligned panel, mirror)
    'ds': ('DeepSeekChan', 'ds_normal', ((168, 214, 255), (88, 140, 226)), (70, 40, 700), False),
    'cl': ('ClaudeChan', 'cl_normal', ((255, 240, 214), (240, 180, 118)), (70, 40, 700), True),
    # Badeline: only the candidate picked with --badeline=hc|nj|px is built (default px, Proxy-chan, the one that ships)
    'hc': ('DeepSeekChan', 'hc_normal', ((112, 40, 64), (34, 14, 30)), (70, 40, 700), False),
    'nj': ('DeepSeekChan', 'nj_normal', ((214, 236, 255), (120, 170, 232)), (70, 40, 700), False),
    # Proxy-chan: Claude-chan's warm cream on top fading into DeepSeek-chan's blue (the disguise)
    'px': ('DeepSeekChan', 'px_normal', ((255, 232, 204), (88, 140, 226)), (70, 40, 700), False),
}


# ---------- image helpers ----------
def panels(path, n):
    im = Image.open(path).convert('RGB')
    cols, rows = (3, 2) if n > 4 else (2, 2)
    W, H = im.size
    out = []
    for k in range(n):
        c, r = k % cols, k // cols
        box = (round(c * W / cols), round(r * H / rows), round((c + 1) * W / cols), round((r + 1) * H / rows))
        out.append(np.asarray(im.crop(box).resize((P, P), Image.LANCZOS), dtype=np.float32) / 255)
    return out


def key(rgb):
    """green screen -> (despilled rgb, alpha)"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gm = g - np.maximum(r, b)
    a = 1 - np.clip((gm - 0.12) / 0.30, 0, 1)
    out = rgb.copy()
    out[..., 1] = np.where(gm > 0, np.maximum(r, b) + 0.15 * gm * a, g)
    return out, a


def shift_corr(a, b, lim):
    """integer (dy, dx) to apply to b so it best matches a (phase correlation)"""
    F = np.fft.fft2(a - a.mean()) * np.conj(np.fft.fft2(b - b.mean()))
    c = np.real(np.fft.ifft2(F / (np.abs(F) + 1e-6)))
    c = np.fft.fftshift(c)
    h, w = c.shape
    cy, cx = h // 2, w // 2
    win = c[cy - lim:cy + lim + 1, cx - lim:cx + lim + 1]
    dy, dx = np.unravel_index(np.argmax(win), win.shape)
    return dy - lim, dx - lim


def edges(rgb, n):
    """gradient-magnitude image (line art) at n x n"""
    g = np.asarray(Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).convert('L')
                   .resize((n, n), Image.LANCZOS), dtype=np.float32)
    gy, gx = np.gradient(g)
    e = np.hypot(gx, gy)
    return e / (e.std() + 1e-6)


def match_scale(ref_rgb, rgb, n=200):
    """find (score, s, dy, dx) mapping image `rgb` onto `ref_rgb` (both PxP): for each scale,
    normalised cross-correlation of the line art over the overlap; best score wins"""
    R = edges(ref_rgb, n); R = R - R.mean()
    best = (-1, 1, 0, 0)
    for s in np.arange(0.70, 1.31, 0.01):
        m = int(round(n * s)); T = edges(rgb, m); N = 2 * (n + m)
        pad = lambda X, k: np.pad(X, ((0, N - k), (0, N - k)))
        fA, fW = np.fft.fft2(pad(R, n)), np.fft.fft2(pad(np.ones((n, n)), n))
        corr = lambda F, X: np.real(np.fft.ifft2(F * np.conj(np.fft.fft2(pad(X, m)))))
        num, cnt = corr(fA, T), corr(fW, np.ones((m, m)))
        s1, s2 = corr(fW, T), corr(fW, T * T)
        var = s2 - s1 ** 2 / np.maximum(cnt, 1)
        score = num / np.sqrt(np.maximum(var, 1e-6) * (R * R).sum())
        score[cnt < 0.6 * n * n] = -1          # require mostly-overlapping placements
        oy, ox = np.unravel_index(np.argmax(score), score.shape)
        if score[oy, ox] > best[0]:
            sc = score[oy, ox]
            oy = oy - N if oy > N // 2 else oy
            ox = ox - N if ox > N // 2 else ox
            best = (sc, s, oy * P / n, ox * P / n)
    return best


# ---------- frames ----------
def sheet_frames(path, frames, ref, intra=True, min_peak=None):
    """-> {frame: (rgb, alpha)} aligned to the reference silhouette (frame None = empty panel)"""
    ps = panels(path, len(frames))
    keyed = [key(p) for p in ps]
    keep = [k for k, f in enumerate(frames) if f is not None]
    frames, ps, keyed = [frames[k] for k in keep], [ps[k] for k in keep], [keyed[k] for k in keep]
    base_a = keyed[0][1]
    s, dy, dx = 1, 0, 0
    if ref is not None:
        score, s, dy, dx = match_scale(ref, ps[0])
        print(f'  {os.path.basename(path)}: scale {s:.2f} offset ({dy:+.0f},{dx:+.0f}) peak {score:.3f}')
        if min_peak is not None and score < min_peak:   # no reliable match (e.g. a side view): keep as drawn
            print('    peak too low, kept unaligned')
            s, dy, dx = 1, 0, 0
    out = {}
    for f, (rgb, a) in zip(frames, keyed):
        ddy, ddx = shift_corr(base_a, a, 40) if intra and f != frames[0] else (0, 0)
        rgba = np.dstack([rgb, a])
        pil = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA')
        t = pil.transform((P, P), Image.AFFINE,
                          (1 / s, 0, -(dx + ddx * s) / s, 0, 1 / s, -(dy + ddy * s) / s), Image.BICUBIC)
        out[f] = t
    return out


def background(top, bot):
    g = np.linspace(0, 1, P)[:, None, None]
    arr = (np.array(top)[None, None] * (1 - g) + np.array(bot)[None, None] * g) * np.ones((1, P, 1))
    return Image.fromarray(arr.astype(np.uint8), 'RGB').convert('RGBA')


def finish(rgba, bg, box, mirror, zoom=1.0):
    im = bg.copy(); im.alpha_composite(rgba)
    x, y, w = box
    if zoom != 1:   # zoom toward the eyes (upper middle of the crop)
        cx, cy = x + w * 0.5, y + w * 0.42
        w2 = w / zoom
        x, y, w = cx - w2 * 0.5, cy - w2 * 0.42, w2
    im = im.crop((round(x), round(y), round(x + w), round(y + w))).resize((OUT, OUT), Image.LANCZOS)
    if mirror:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im.convert('RGB')


def fill(frames, count, extra=None):
    """complete a vanilla frame list: 3 <- 1 (half blink), unknown <- 0"""
    out = {}
    for i in range(count):
        if i in frames:
            out[i] = frames[i]
        elif extra and i in extra:
            out[i] = frames[extra[i]]
        elif i == 3 and 1 in frames:
            out[i] = frames[1]
        else:
            out[i] = frames[0]
    return out


def mirror_tint(im):
    a = np.asarray(im, dtype=np.float32)
    a = a * np.array([0.80, 0.72, 0.92]) + np.array([30, 14, 40])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def shine(im, t):
    """diagonal light band (vanilla mirror 'shine'), t = band centre along the diagonal 0..1"""
    im = im.copy()
    d = ImageDraw.Draw(im)
    c = t * 2 * OUT
    w = 34 if 0.2 < t < 0.8 else 18
    d.polygon([(c - w, 0), (c + w, 0), (c + w - OUT, OUT), (c - w - OUT, OUT)], fill=(232, 238, 255))
    return im


def save(d, emo, frames):
    os.makedirs(d, exist_ok=True)
    for i, im in frames.items():
        im.save(os.path.join(d, f'{emo}{i:02d}.png'))


# ---------- xml ----------
def xml_blocks(vanilla_xml, ids, path_map, textbox_map):
    src = open(vanilla_xml, encoding='utf-8-sig').read()
    out = []
    for pid in ids:
        m = re.search(rf'  <{pid} .*?</{pid}>', src, re.S)
        block = m.group(0)
        block = re.sub(r'path="([^"]*)/"', lambda mm: f'path="{path_map[mm.group(1)]}/"', block, count=1)
        block = re.sub(r'textbox="([^"]*)"', lambda mm: f'textbox="{textbox_map[mm.group(1)]}"', block, count=1)
        out.append(block)
    return '<?xml version="1.0" encoding="utf-8" ?>\n<Sprites>\n' + '\n\n'.join(out) + '\n</Sprites>\n'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--badeline=')]
    pick = next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--badeline=')), 'px')
    assert pick in BADELINE + ('none',), pick
    sheets, graphics, mod = args[:3]
    preview = args[3] if len(args) > 3 else None
    find = lambda sid: next(os.path.join(sheets, f) for f in os.listdir(sheets) if os.path.splitext(f)[0] == sid)
    atlas = os.path.join(mod, 'Graphics', 'Atlases', 'Portraits')
    built = {}   # (dir, emotion) -> {frame: Image}
    for pre, (folder, refsid, bgc, box, mirror) in CHAR.items():
        if pre in BADELINE and pre != pick:
            continue
        print(folder, pre)
        bg = background(*bgc)
        ref = panels(find(refsid), len(SHEETS[refsid]))[0]
        per, jobs = {}, {}
        for sid, frames in SHEETS.items():
            if sid.split('_')[0] not in (pre, pre + 'ph'):
                continue
            base = sid.split('_', 1)[1]
            if pre in BADELINE and base in MOTION:
                jobs[sid] = (find(sid), frames, None, False)
            elif pre in BADELINE and base in FREE:
                jobs[sid] = (find(sid), frames, None)
            else:
                jobs[sid] = (find(sid), frames, None if sid == refsid else ref)
        with ProcessPoolExecutor(4) as pool:   # aligning the panels is the slow part
            results = {sid: pool.submit(sheet_frames, *a) for sid, a in jobs.items()}
        for sid, res in results.items():
            fr = res.result()
            per[sid] = {f: finish(im, bg, box, mirror) for f, im in fr.items()}
            if sid == 'ds_together':   # togetherZoom: 0-9 zoom in, 10 idle, 11-13 talk, 14-16 blink
                zs = [1 + 0.3 * (1 - (1 - k / 9) ** 2) for k in range(10)]
                src = [2, 2, 1] + [0] * 7
                z = {k: finish(fr[src[k]], bg, box, mirror, zs[k]) for k in range(10)}
                for k, f in zip(range(10, 17), [0, 4, 5, 6, 1, 2, 1]):
                    z[k] = finish(fr[f], bg, box, mirror, 1.3)
                built[('madeline', 'togetherZoom')] = z
        if pre == 'ds':
            for d in ('madeline', 'madelineph'):
                p = 'ds_' if d == 'madeline' else 'dsph_'
                for emo, n in COUNTS[d].items():
                    fr = dict(per[p + emo])
                    if emo == 'determined':
                        fr.update(per['ds_determinedclosed'])
                    extra = {7: 1, 8: 0, 9: 1} if emo == 'distracted' else None
                    built[(d, emo)] = fill(fr, n, extra)
        elif pre in BADELINE:
            for emo, n in COUNTS['ghost'].items():
                fr = {}
                for s, e in BADELINE_EMO.items():
                    if e == emo:
                        fr.update(per[f'{pre}_{s}'])
                built[('badeline', emo)] = fill(fr, n, BADELINE_EXTRA.get(emo))
        else:
            for emo, n in COUNTS['theo'].items():
                fr = dict(per['cl_' + emo])
                if emo == 'normal':
                    fr.update({k: v for k, v in per['cl_normal_glance'].items() if k != 0})
                built[('theo', emo)] = fill(fr, n)
    for md, (base, emos) in MIRROR.items():
        for emo in emos:
            fr = {k: mirror_tint(v) for k, v in built[(base, emo)].items()}
            n = len(fr)
            for j, t in enumerate([None, 0.12, 0.5, 0.95]):   # like vanilla: plain, enter, full, leave
                fr[n + j] = fr[0] if t is None else shine(fr[0], t)
            built[(md, emo)] = fr
    banks = {}
    vx = os.path.join(graphics, 'Portraits.xml')
    ds_ids = ['portrait_madeline', 'portrait_madeline_phone', 'portrait_madeline_mirror']
    if pick != 'none':   # in DeepSeekChan's file, so she follows the player skin (OtherSprite_Path)
        ds_ids.append('portrait_badeline')
    for folder, ids, pm, tb in [
        ('DeepSeekChan', ds_ids,
         {'madeline': 'DeepSeekChan/madeline', 'madelineph': 'DeepSeekChan/madelineph',
          'madelinemirror': 'DeepSeekChan/madelinemirror', 'ghost': 'DeepSeekChan/badeline'},
         {'madeline': 'DeepSeekChan/madeline', 'badeline': 'DeepSeekChan/badeline'}),
        ('ClaudeChan', ['portrait_theo', 'portrait_webcam_theo', 'portrait_theo_mirror'],
         {'theo': 'ClaudeChan/theo', 'theomirror': 'ClaudeChan/theomirror'},
         {'theo': 'ClaudeChan/theo'})]:
        banks[folder] = xml_blocks(vx, ids, pm, tb)

    if any(d == 'badeline' for d, _ in built):   # no stale frames from the other candidate
        with frame_output(os.path.join(atlas, 'DeepSeekChan', 'badeline')) as stage:
            for (d, emo), fr in built.items():
                if d == 'badeline':
                    save(stage, emo, fr)
    for (d, emo), fr in built.items():
        if d == 'badeline':
            continue
        folder = 'ClaudeChan' if d.startswith('theo') else 'DeepSeekChan'
        save(os.path.join(atlas, folder, d), emo, fr)
    for folder, text in banks.items():
        d = os.path.join(mod, 'Graphics', folder, 'xml')
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'Portraits.xml'), 'w', encoding='utf-8') as f:
            f.write(text)
    if preview:
        os.makedirs(preview, exist_ok=True)
        for d in ['madeline', 'madelineph', 'madelinemirror', 'theo', 'theomirror', 'badeline']:
            rows = [(e, fr) for (dd, e), fr in sorted(built.items()) if dd == d]
            if not rows:
                continue
            W = max(len(fr) for _, fr in rows) * (OUT + 4)
            sheet = Image.new('RGB', (W, len(rows) * (OUT + 4)), (30, 30, 40))
            for y, (_, fr) in enumerate(rows):
                for x, i in enumerate(sorted(fr)):
                    sheet.paste(fr[i], (x * (OUT + 4), y * (OUT + 4)))
            sheet.save(os.path.join(preview, d + '.png'))
    print('frames:', sum(len(f) for f in built.values()))


if __name__ == '__main__':
    main()

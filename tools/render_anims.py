"""Render every animation of the mod next to vanilla, offline, from the real sprite banks.

usage: render_anims.py [--only ID[,ID]] [--anim SUBSTR] [--dashes 0|1|2] [--scale N] [--out DIR] [--no-gif]
  e.g. render_anims.py --only DeepSeekChanMaid --anim dash      render_anims.py --only portrait_theo

Writes to build/render/ (default):
  <sprite>/sheet.png        first frame of every anim, vanilla | mod (one image to look at per sprite)
  <sprite>/<anim>.png       every frame of the anim, vanilla row above mod row (for agents / review)
  <sprite>/<anim>.gif       the anim playing with its real frame delays, vanilla | mod (for people)
  <portrait>/dialogue.png   each emotion's portrait on the mod's textbox (layout approximate)
  index.html                all of it on one page

Faithful: frames, frame order (frames="…", copy=…), delays, origins / Justify, per-frame hair offsets
and bangs frames, HairConfig colours, lengths and BangsOrigin.
Approximate: hair is drawn at rest (no physics), facing right; dialogue box layout.
"""
import os, sys, html
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celeste_data import (ROOT, MOD, VANILLA, GAMEPLAY, PORTRAITS, Atlas, load_bank, resolve, read_yaml)

BG = (52, 62, 92, 255)          # dark blue-grey, close to Celeste's night rooms
VANILLA_HAIR = {0: ('44B7FF', 4), 1: ('AC3232', 4), 2: ('FF6DEF', 5)}
BADELINE_HAIR = '9B3FB5'     # BadelineOldsite.HairColor
FONT = ImageFont.load_default()
_img = {}


def img(p):
    if p not in _img:
        _img[p] = Image.open(p).convert('RGBA')
    return _img[p]


def hexrgb(h):
    h = str(h).lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tint(im, rgb):
    a = np.array(im, dtype=np.uint16)
    a[..., :3] = a[..., :3] * np.array(rgb, dtype=np.uint16) // 255
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def black(im):
    a = np.array(im)
    a[..., :3] = 0
    return Image.fromarray(a, 'RGBA')


class Hair:
    """Hair look for one side: colours per segment, segment count, bangs origin."""

    def __init__(self, cfg, dashes, vanilla=None):
        self.colors, self.count, self.bangs_origin, self.scale = None, 4, (5, 5), (1.0, 1.0)
        if cfg:
            for h in cfg.get('HairAttrWithDashes') or []:
                if h.get('Dashes') == dashes:
                    self.count = int(h.get('Length', 4))
                    base = hexrgb(h['Color'])
                    self.colors = [base] * self.count
                    for s in h.get('SegmentAttrs') or []:
                        try:
                            i = int(s['Segment'])
                        except (TypeError, ValueError):
                            continue   # SMH+ special segments (Trail, Flash, Outline, DashPtcl): not drawn here
                        if not -self.count <= i < self.count:
                            continue
                        self.colors[i if i >= 0 else self.count + i] = hexrgb(s['Color'])
            if cfg.get('Scale'):
                self.scale = tuple(float(v) for v in str(cfg['Scale']).split(','))[:2]
            if cfg.get('BangsOrigin'):
                self.bangs_origin = tuple(int(v) for v in str(cfg['BangsOrigin']).split(','))
        if self.colors is None:
            col, self.count = VANILLA_HAIR.get(dashes, VANILLA_HAIR[1])
            self.colors = [hexrgb(vanilla or col)] * self.count


class Side:
    """One sprite as the game would build it (vanilla or mod)."""

    def __init__(self, sd, atlas, hair=None):
        self.sd, self.atlas, self.hair = sd, atlas, hair

    def frames(self, aid):
        a = self.sd.anims.get(aid) if self.sd else None
        if not a:
            return [], 0.1, None
        if a.frames is not None:
            frames = [(self.atlas.at(a.key, i) if i >= 0 else None, i) for i in a.frames]
        else:
            frames = [(p, i) for i, p in enumerate(self.atlas.frames(a.key))]
        return frames, a.delay or 0.1, a

    def layers(self, path, idx, a):
        """[(image, (x, y))] relative to the sprite's position, back to front, plus outline flag."""
        body = img(path)
        ox, oy = self.sd.anchor(*body.size)
        out = []
        meta = self.sd.hair.get(a.key.lower()) if self.hair else None
        m = meta[idx] if meta and idx < len(meta) else None
        if m:
            bangs = self.atlas.frames(self.sd.path + 'bangs')
            hair_tex = self.atlas.get(self.sd.path + 'hair00')
            h = self.hair
            nodes = [(m[0], -9 + m[1])]
            for i in range(1, h.count):  # rest pose of PlayerHair: StepPerSegment (0,2), facing right
                px, py = nodes[-1]
                nodes.append((px - (1.0 if i == 1 else 0.5), py + 2))
            parts = []
            for i in range(h.count - 1, -1, -1):
                if i == 0:
                    if not bangs:
                        continue
                    tex, s, org = img(bangs[min(m[2], len(bangs) - 1)]), 1.0, h.bangs_origin
                else:
                    if not hair_tex:
                        continue
                    s = 0.25 + (1 - i / h.count) * 0.75
                    tex, org = img(hair_tex), (5, 5)
                    tex = tex.resize((max(1, round(tex.width * s * h.scale[0])),
                                      max(1, round(tex.height * s * h.scale[-1]))), Image.NEAREST)
                x, y = nodes[i]
                parts.append((tint(tex, h.colors[i]), (round(x - org[0] * s), round(y - org[1] * s))))
            out = parts
        out.append((body, (-round(ox), -round(oy))))
        return out, bool(m)


def compose(layers, outline, canvas, anchor):
    """Draw layers onto a transparent canvas at anchor; outline = PlayerHair's 1px black border."""
    c = Image.new('RGBA', canvas, (0, 0, 0, 0))
    ax, ay = anchor
    if outline:
        for im, (x, y) in layers:
            k = black(im)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.alpha_composite(k, (ax + x + dx, ay + y + dy))
    for im, (x, y) in layers:
        c.alpha_composite(im, (ax + x, ay + y))
    return c


def frame_box(sides, aids):
    """Canvas size and anchor that fit every frame of every anim on both sides (+ hair margin)."""
    l = t = r = b = 0
    for side in sides:
        if not side.sd:
            continue
        for aid in aids:
            fr, _, a = side.frames(aid)
            for p, i in fr:
                if p is None:
                    continue
                for im, (x, y) in side.layers(p, i, a)[0]:
                    l, t = min(l, x - 1), min(t, y - 1)
                    r, b = max(r, x + im.width + 1), max(b, y + im.height + 1)
    return (r - l, b - t), (-l, -t)


def label(im, text):
    d = ImageDraw.Draw(im)
    d.text((3, 2), text, fill=(255, 255, 255), font=FONT, stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def tile(frame, canvas, scale):
    bg = Image.new('RGBA', canvas, BG)
    if frame is not None:
        bg.alpha_composite(frame)
    return bg.resize((canvas[0] * scale, canvas[1] * scale), Image.NEAREST)


def preview_path(folder, name):
    if not name or name in ('.', '..') or any(ch in name for ch in ('/', '\\', ':')):
        raise ValueError(f'invalid preview name: {name!r}')
    p = os.path.join(folder, name)
    if os.path.islink(folder) or os.path.islink(p):
        raise ValueError(f'linked preview path: {p}')
    return p


def render_sprite(name, van, mod, out, scale, anim_filter, gifs, pages):
    aids = sorted(set(mod.sd.anims) | (set(van.sd.anims) if van.sd else set()))
    if anim_filter:
        aids = [a for a in aids if anim_filter.lower() in a.lower()]
    if not aids:
        return
    d = preview_path(out, name)
    os.makedirs(d, exist_ok=True)
    cells, entries = [], []
    base_scale = scale
    for aid in aids:
        canvas, anchor = frame_box([van, mod], [aid])  # per anim: a few anims (tentacles) are huge
        scale = 1 if canvas[0] > 400 else base_scale
        seqs = []
        for side in (van, mod):
            fr, delay, a = side.frames(aid)
            imgs = []
            for p, i in fr:
                if p is None:
                    imgs.append(None)
                    continue
                layers, outline = side.layers(p, i, a)
                imgs.append(compose(layers, outline, canvas, anchor))
            seqs.append((imgs, delay))
        (vi, vd), (mi, md) = seqs
        w, h = canvas[0] * scale, canvas[1] * scale
        # strip: vanilla row above mod row
        n = max(len(vi), len(mi), 1)
        strip = Image.new('RGBA', (n * (w + 2) + 2, 2 * (h + 2) + 16), (20, 20, 28, 255))
        label(strip, f'{name} {aid}   top: vanilla ({len(vi)})   bottom: mod ({len(mi)})')
        for row, seq in enumerate((vi, mi)):
            for k, f in enumerate(seq):
                strip.paste(tile(f, canvas, scale), (2 + k * (w + 2), 16 + row * (h + 2)))
        strip.convert('RGB').save(preview_path(d, f'{aid}.png'))
        # overview cell
        cell = Image.new('RGBA', (2 * w + 6, h + 16), (20, 20, 28, 255))
        cell.paste(tile(vi[0] if vi else None, canvas, scale), (2, 14))
        cell.paste(tile(mi[0] if mi else None, canvas, scale), (w + 4, 14))
        cells.append(label(cell, aid))
        if gifs:
            frames, durs = [], []
            for k in range(max(len(vi), len(mi))):
                f = Image.new('RGBA', (2 * w + 6, h + 4), (20, 20, 28, 255))
                f.paste(tile(vi[k % len(vi)] if vi else None, canvas, scale), (2, 2))
                f.paste(tile(mi[k % len(mi)] if mi else None, canvas, scale), (w + 4, 2))
                frames.append(f.convert('RGB'))
                durs.append(max(20, int(1000 * (md if mi else vd))))
            frames[0].save(preview_path(d, f'{aid}.gif'), save_all=True, append_images=frames[1:],
                           duration=durs, loop=0, disposal=1)
        entries.append(aid)
    # flow layout: cells differ in size, rows wrap at ~2200 px
    pos, x, y, rowh, width = [], 0, 18, 0, max(2200, max(c.width for c in cells))
    for c in cells:
        if x and x + c.width > width:
            x, y, rowh = 0, y + rowh + 4, 0
        pos.append((x, y))
        x, rowh = x + c.width + 4, max(rowh, c.height)
    sheet = Image.new('RGBA', (width, y + rowh + 4), (12, 12, 18, 255))
    label(sheet, f'{name}: first frame of each anim, left vanilla / right mod')
    for c, p in zip(cells, pos):
        sheet.paste(c, p)
    sheet.convert('RGB').save(preview_path(d, 'sheet.png'))
    pages.append((name, entries, gifs))
    print(f'{name}: {len(entries)} anims -> {os.path.relpath(d, ROOT)}/')


def render_dialogue(name, sd, patlas, out):
    """Each emotion's idle portrait on the mod's textbox (approximate Textbox layout)."""
    tb = sd.attrs.get('textbox')
    tbf = patlas.get('textbox/' + tb) if tb else None
    if not tbf:
        return
    emos = [a[len('idle_'):] for a in sorted(sd.anims) if a.startswith('idle_') and not a.endswith(('_blink', '_blink1', '_blink2'))]
    W, H, P = 1695, 272, 240
    rows = []
    for e in emos:
        a = sd.anims['idle_' + e]
        files = patlas.frames(a.key)
        if not files:
            continue
        box = img(tbf).resize((W, H), Image.LANCZOS)
        por = img(files[(a.frames or [0])[0] if (a.frames or [0])[0] < len(files) else 0]).resize((P, P), Image.NEAREST)
        box.alpha_composite(por, (24, (H - P) // 2))
        d = ImageDraw.Draw(box)
        d.text((P + 70, 110), f'{name}  [{e}]', fill=(255, 255, 255), font=ImageFont.load_default(size=36))
        rows.append(box.resize((W // 2, H // 2), Image.LANCZOS))
    if not rows:
        return
    sheet = Image.new('RGB', (rows[0].width, sum(r.height + 4 for r in rows)), (12, 12, 18))
    for k, r in enumerate(rows):
        sheet.paste(r.convert('RGB'), (0, k * (r.height + 4)))
    d = preview_path(out, name)
    os.makedirs(d, exist_ok=True)
    sheet.save(preview_path(d, 'dialogue.png'))


def write_index(out, pages):
    h = ['<!doctype html><meta charset=utf-8><title>DeepSeek-chan renders</title>',
         '<style>body{background:#111;color:#ddd;font:14px sans-serif}img{image-rendering:pixelated;margin:4px}'
         'figure{display:inline-block;margin:6px}figcaption{font-size:12px}</style>',
         '<h1>Offline renders (left vanilla, right mod)</h1>']
    for name, anims, gifs in pages:
        h.append(f'<h2 id="{html.escape(name)}">{html.escape(name)}</h2><p><a href="{name}/sheet.png">sheet</a>'
                 + (f' · <a href="{name}/dialogue.png">dialogue</a>' if os.path.exists(os.path.join(out, name, 'dialogue.png')) else '') + '</p>')
        for a in anims:
            src = f'{name}/{a}.gif' if gifs else f'{name}/{a}.png'
            h.append(f'<figure><img src="{html.escape(src)}" loading=lazy><figcaption>{html.escape(a)}</figcaption></figure>')
    with open(preview_path(out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(h))


def targets():
    """(name, mod bank, mod id, vanilla bank, vanilla id, atlas kind, hair config) for every skinned sprite."""
    _, vs = load_bank(os.path.join(VANILLA, 'Sprites.xml'))
    _, vp = load_bank(os.path.join(VANILLA, 'Portraits.xml'))
    _, main = load_bank(os.path.join(MOD, 'Graphics/Sprites.xml'))
    smh = read_yaml(os.path.join(MOD, 'SkinModHelperConfig.yaml')) or []
    out, dirs = [], []
    for s in smh:
        cid = s.get('Character_ID')
        if cid in main:
            sd = resolve(cid, main, vs)
            hc = os.path.join(MOD, GAMEPLAY, sd.path, 'skinConfig', 'HairConfig.yaml')
            out.append((cid, main, cid, vs, main[cid].get('copy') or cid, 'g', read_yaml(hc) if os.path.exists(hc) else None))
        for k in ('OtherSprite_Path', 'OtherSprite_ExPath'):
            if s.get(k) and s[k] not in dirs:
                dirs.append(s[k])
    for d in dirs:
        for f, vb, kind in (('Sprites.xml', vs, 'g'), ('Portraits.xml', vp, 'p')):
            p = os.path.join(MOD, 'Graphics', d, f)
            if os.path.exists(p):
                _, bank = load_bank(p)
                for sid in bank:     # OtherSprite sprites with their own skinConfig (Proxy-chan's badeline)
                    hc = None
                    if kind == 'g':
                        hp = os.path.join(MOD, GAMEPLAY, resolve(sid, bank, vb).path, 'skinConfig', 'HairConfig.yaml')
                        hc = read_yaml(hp) if os.path.exists(hp) else None
                    out.append((sid, bank, sid, vb, sid, kind, hc))
    return out


def main():
    a = sys.argv[1:]

    def opt(name, default=None):
        return a[a.index(name) + 1] if name in a else default
    only = set(opt('--only').split(',')) if opt('--only') else None
    anim = opt('--anim')
    dashes = int(opt('--dashes', 1))
    scale = int(opt('--scale', 4))
    out = os.path.abspath(opt('--out', os.path.join(ROOT, 'build', 'render')))
    gifs = '--no-gif' not in a
    if not os.path.exists(os.path.join(VANILLA, 'Portraits.xml')):
        sys.exit('vanilla/ is missing: run tools/fetch_vanilla.sh first')
    ga, gv = Atlas(os.path.join(MOD, GAMEPLAY), VANILLA), Atlas(VANILLA)
    pa, pv = Atlas(os.path.join(MOD, PORTRAITS), os.path.join(VANILLA, 'portraits')), Atlas(os.path.join(VANILLA, 'portraits'))
    pages = []
    for name, bank, sid, vbank, vid, kind, hc in targets():
        if only and name not in only:
            continue
        msd = resolve(sid, bank, vbank)
        vsd = resolve(vid, vbank) if vid in vbank else None
        ma, va = (ga, gv) if kind == 'g' else (pa, pv)
        player_like = bool(msd.hair)
        mod = Side(msd, ma, Hair(hc, dashes) if player_like else None)
        van = Side(vsd, va, Hair(None, dashes, BADELINE_HAIR if vid.startswith('badeline') else None)
                   if player_like else None)
        render_sprite(name, van, mod, out, scale if kind == 'g' else 1, anim, gifs, pages)
        if kind == 'p' and not anim:
            render_dialogue(name, msd, pa, out)
    write_index(out, pages)
    print(f'open {os.path.relpath(os.path.join(out, "index.html"), os.getcwd())}')


if __name__ == '__main__':
    main()

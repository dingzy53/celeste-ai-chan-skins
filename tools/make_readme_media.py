"""Turn in-game recordings and screenshots (tools/ingame_test.py, the readme_* scenarios) into the README's
GIFs and PNGs in docs/readme/.

usage: make_readme_media.py NAME=SOURCE [NAME=SOURCE ...]
       make_readme_media.py --galleries      sprite / hair / portrait galleries from mod/ (needs vanilla/)
  SOURCE is a .mp4 or .png from build/test/<run>/<scenario>/; NAME must be in CLIPS below.

Each clip is cut, cropped and scaled down by a whole factor with nearest-neighbour sampling: the game draws
every pixel as a 6x6 block at window scale 3 (1920 px wide), so 1/3 gives crisp 2x pixel art.
"""
import os, subprocess, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'docs', 'readme')
# name: (start s, length s, crop x, y, w, h in recording pixels (multiples of 6), scale divisor, fps)
CLIPS = {
    'run':        (2.3, 5.2, 0, 456, 684, 624, 2, 30),
    'otherself':  (2.3, 5.2, 0, 456, 684, 624, 3, 30),
    'boss':       (0.5, 6.0, 0, 384, 1404, 696, 3, 30),
    'ghost':      (0.5, 7.5, 360, 420, 1320, 480, 3, 30),
    # stills: (_, _, crop..., divisor, _)
    'proxy-dialogue':  (0, 0, 0, 0, 1920, 1080, 2, 0),
    'crystal':         (0, 0, 0, 0, 1920, 1080, 2, 0),
    'campfire-claude': (0, 0, 0, 0, 1920, 1080, 2, 0),
    'campfire-ds':     (0, 0, 0, 0, 1920, 1080, 2, 0),
    'no-backpack':     (0, 360, 0, 540, 960, 540, 2, 0),
    # the v1.6 cast (tests/scenarios_cast.toml, scenarios_story.toml), whole frame at 1/3
    'gpt-granny':       (0, 0, 0, 0, 1920, 1080, 3, 0),
    'gemini-oshiro':    (0, 0, 0, 0, 1920, 1080, 3, 0),
    'qwen-phone':       (0, 0, 0, 0, 1920, 1080, 3, 0),
    'mom-phone':        (0, 0, 0, 0, 1920, 1080, 3, 0),
    'payphone-monster': (0, 0, 0, 0, 1920, 1080, 3, 0),
    'complete-gondola': (0, 0, 0, 0, 1920, 1080, 3, 0),
    'farewell-photo':   (0, 0, 0, 0, 1920, 1080, 3, 0),
}


def gif(src, dst, start, length, x, y, w, h, div, fps):
    f = (f'fps={fps},crop={w}:{h}:{x}:{y},scale=iw/{div}:ih/{div}:flags=neighbor,'
         'split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(length), '-i', src,
                    '-filter_complex', f, '-loop', '0', dst], check=True)


def still(src, dst, x, y, w, h, div):
    from PIL import Image
    im = Image.open(src).convert('RGB')
    W, H = im.size
    top = H - round(W * 9 / 16)   # window screenshots include the title bar
    im = im.crop((0, top, W, H)).crop((x, y, x + w, y + h))
    im.resize((w // div, h // div), Image.LANCZOS).save(dst, optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for arg in sys.argv[1:]:
        name, src = arg.split('=', 1)
        start, length, x, y, w, h, div, fps = CLIPS[name]
        if src.endswith('.mp4'):
            dst = os.path.join(OUT, name + '.gif')
            gif(src, dst, start, length, x, y, w, h, div, fps)
        else:
            dst = os.path.join(OUT, name + '.png')
            still(src, dst, x, y, w, h, div)
        print(f'{dst}: {os.path.getsize(dst) // 1024} KB')




# ---------------------------------------------------------------- galleries from the mod's own frames

SPRITE_ROWS = [   # (label, sprite id, anims, dashes)
    ('DeepSeek-chan', 'DeepSeekChanMaid',
     ['idle', 'runFast', 'jumpFast', 'dash', 'climbup', 'dreamDashLoop', 'spin', 'sleep'], 1),
    ('Proxy-chan, playing as Badeline', 'ProxyChanOtherself',
     ['idle', 'runFast', 'jumpFast', 'dash', 'climbup', 'dreamDashLoop', 'spin', 'sleep'], 1),
    ('Claude-chan (Theo)', 'theo', ['idle', 'walk', 'run', 'usePhone', 'takeSelfie', 'think', 'sleep', 'yolo'], 1),
    ('Proxy-chan (Badeline)', 'badeline', ['idle', 'runFast', 'laugh', 'angry', 'boost', 'flip', 'dreamDashLoop', 'sleep'], 1),
    ('Proxy-chan, Chapter 6 boss', 'badeline_boss',
     ['idle', 'attack1Loop', 'attack2Aim', 'attack2Recoil', 'scaredIdle'], 1),
]
PORTRAIT_ROWS = [
    ('DeepSeek-chan', 'portrait_madeline', ['normal', 'determined', 'surprised', 'sad', 'angry', 'upset', 'panic', 'deadpan']),
    ('Claude-chan', 'portrait_theo', ['normal', 'excited', 'thinking', 'worried', 'serious', 'wtf', 'yolo', 'nailedit']),
    ('Proxy-chan', 'portrait_badeline', ['normal', 'scoff', 'serious', 'worried', 'angry', 'yell', 'freakA', 'sad']),
]
BG = (24, 26, 40)


def _setup():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import render_anims as r
    from celeste_data import MOD, GAMEPLAY, PORTRAITS, VANILLA, Atlas, resolve
    ga = Atlas(os.path.join(MOD, GAMEPLAY), VANILLA)
    pa = Atlas(os.path.join(MOD, PORTRAITS), os.path.join(VANILLA, 'portraits'))
    t = {x[0]: x for x in r.targets()}
    return r, resolve, ga, pa, t


def sprite_gallery(dst, cell=(40, 44), scale=3, secs=2.4, tick=0.05):
    from PIL import Image, ImageDraw
    from celeste_data import font
    r, resolve, ga, pa, t = _setup()
    rows = []
    for title, sid, anims, dashes in SPRITE_ROWS:
        _, bank, _, vbank, _, _, hc = t[sid]
        sd = resolve(sid, bank, vbank)
        side = r.Side(sd, ga, r.Hair(hc, dashes) if sd.hair else None)
        cw, ch = (64, 64) if sid == 'badeline_boss' else cell
        cells = []
        for aid in anims:
            fr, delay, a = side.frames(aid)
            canvas, anchor = r.frame_box([side], [aid])
            imgs = [r.compose(*side.layers(p, i, a), canvas, anchor) if p else None for p, i in fr]
            cells.append((aid, imgs, delay or 0.1, canvas, anchor))
        rows.append((title, cw, ch, cells))
    lab = 22
    W = max(sum(cw * scale + 8 for _ in cells) for _, cw, _, cells in rows) + 8
    H = sum(lab + ch * scale + 18 for _, _, ch, _ in rows) + 8
    f_title, f_anim = font(16), font(11)
    frames = []
    for k in range(int(secs / tick)):
        im = Image.new('RGB', (W, H), BG)
        d = ImageDraw.Draw(im)
        y = 6
        for title, cw, ch, cells in rows:
            d.text((8, y), title, fill=(235, 235, 245), font=f_title)
            y += lab
            x = 8
            for aid, imgs, delay, canvas, anchor in cells:
                d.rectangle((x, y, x + cw * scale - 1, y + ch * scale - 1), fill=(34, 38, 58))
                fimg = imgs[int(k * tick / delay) % len(imgs)] if imgs else None
                if fimg is not None:
                    # the sprite origin (feet) sits at the cell's bottom centre
                    ox, oy = cw // 2 - anchor[0], ch - 4 - anchor[1]
                    c = Image.new('RGBA', (cw, ch))
                    c.alpha_composite(fimg, (max(-fimg.width, ox), oy) if oy >= -fimg.height else (ox, 0))
                    c = c.resize((cw * scale, ch * scale), Image.NEAREST)
                    im.paste(c, (x, y), c)
                d.text((x + 2, y + ch * scale + 2), aid, fill=(150, 155, 180), font=f_anim)
                x += cw * scale + 8
            y += ch * scale + 18
        frames.append(im)
    frames[0].save(dst, save_all=True, append_images=frames[1:], duration=int(tick * 1000), loop=0, optimize=True)
    print(f'{dst}: {os.path.getsize(dst) // 1024} KB, {len(frames)} frames')


def hair_strip(dst, scale=6):
    """DeepSeek-chan's idle frame with 0, 1 and 2 dashes (pale, navy, pink), as the game colours the hair."""
    from PIL import Image, ImageDraw
    from celeste_data import font
    r, resolve, ga, pa, t = _setup()
    out = []
    for sid in ('DeepSeekChanMaid',):
        _, bank, _, vbank, _, _, hc = t[sid]
        sd = resolve(sid, bank, vbank)
        for dashes in (2, 1, 0):
            side = r.Side(sd, ga, r.Hair(hc, dashes))
            fr, _, a = side.frames('idle')
            canvas, anchor = r.frame_box([side], ['idle'])
            out.append((sid, dashes, r.compose(*side.layers(fr[0][0], fr[0][1], a), canvas, anchor)))
    cw, ch = max(o[2].width for o in out), max(o[2].height for o in out)
    im = Image.new('RGB', (len(out) * (cw * scale + 10) + 10, ch * scale + 34), BG)
    d = ImageDraw.Draw(im)
    for k, (sid, dashes, f) in enumerate(out):
        x = 10 + k * (cw * scale + 10)
        c = f.resize((f.width * scale, f.height * scale), Image.NEAREST)
        im.paste(c, (x, 6), c)
        d.text((x + 4, ch * scale + 10), {2: '2 dashes', 1: '1 dash', 0: '0 dashes'}[dashes], fill=(200, 205, 225), font=font(14))
    im.save(dst, optimize=True)
    print(f'{dst}: {os.path.getsize(dst) // 1024} KB')


def portrait_gallery(dst, size=128):
    from PIL import Image, ImageDraw
    from celeste_data import font
    r, resolve, ga, pa, t = _setup()
    lab = 24
    im = Image.new('RGB', (8 + 8 * (size + 8), len(PORTRAIT_ROWS) * (lab + size + 22) + 6), BG)
    d = ImageDraw.Draw(im)
    y = 6
    for title, pid, emotions in PORTRAIT_ROWS:
        _, bank, _, vbank, _, _, _ = t[pid]
        sd = resolve(pid, bank, vbank)
        side = r.Side(sd, pa)
        d.text((8, y), title, fill=(235, 235, 245), font=font(16))
        y += lab
        for k, e in enumerate(emotions):
            fr, _, _ = side.frames('idle_' + e)
            if not fr or fr[0][0] is None:
                continue
            p = r.img(fr[0][0])
            p = p.resize((size, round(p.height * size / p.width)), Image.LANCZOS)
            x = 8 + k * (size + 8)
            im.paste(p, (x, y), p)
            d.text((x + 2, y + size + 3), e, fill=(150, 155, 180), font=font(12))
        y += size + 22
    im.save(dst, optimize=True)
    print(f'{dst}: {os.path.getsize(dst) // 1024} KB')


def galleries():
    os.makedirs(OUT, exist_ok=True)
    sprite_gallery(os.path.join(OUT, 'sprites.gif'))
    hair_strip(os.path.join(OUT, 'hair-colours.png'))
    portrait_gallery(os.path.join(OUT, 'portraits.png'))


if __name__ == '__main__':
    galleries() if sys.argv[1:] == ['--galleries'] else main()

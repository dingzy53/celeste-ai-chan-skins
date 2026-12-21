"""Build the optional DeepSeekChanStoryArt mod (mod_story/) from the Nano Banana results.

usage: build_story_art.py <story results dir> <selfie dir> [<preview dir>]
       build_story_art.py --picture <chosen 21-picture png>   (only the Farewell old photo)
    <story results>/<sheet>.png   the chapter-end layers (docs/story_kit/plan.json), and
                                  tf_05b5.png from the rim pass
    <selfie dir>/<name>.png       our selfie, selfieCampfire, selfieGondola, selfieFilter

Chapter-end layers: each result is keyed off its flat background colour, scaled to the crop box it
was drawn from and pasted into a transparent canvas of the vanilla layer's full size, then stored
trimmed to the vanilla image's rectangle (the game keeps vanilla's draw offset for overrides).
Mechanical layers (tools/story_data.DERIVED): TheFall 05b0-4 are our 05b5 (the rim-lit 06, second pass: make_story_kit.py rim) faded to 0-80 %. SummitEnd's flying hair strands are recoloured to DeepSeek-chan's navy.
Farewell: portrait_kit/farewell/<frame>.png (approved results, tools/make_farewell_kit.py) are
scaled into the frame's box of the 1920x1080 canvas; a patch frame is cropped from its redrawn base.
Selfies are 800x800 and replace Portraits/selfie*.png as they are (resized if needed).
Writes mod_story/Graphics/Atlases/<Atlas>/<layer>.png and .../Portraits/<selfie>.png; with a
preview dir, also composites every changed screen (tools/complete_screens.py) there.
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from story_data import DERIVED, HAIR_RAMP, FAREWELL_LOCK, FAREWELL_REST  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'mod_story', 'Graphics', 'Atlases')
VAN = os.path.join(ROOT, 'vanilla', 'story')


def key(rgb, colour):
    """flat key colour -> (despilled rgb, alpha), rgb float 0..1"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if colour == 'green':
        d = g - np.maximum(r, b)
    else:  # magenta
        d = np.minimum(r, b) - g
    a = 1 - np.clip((d - 0.12) / 0.30, 0, 1)
    out = rgb.copy()
    if colour == 'green':
        out[..., 1] = np.where(d > 0, np.maximum(r, b), g)
    else:
        lim = g + np.maximum(d, 0) * (1 - a)
        out[..., 0], out[..., 2] = np.where(d > 0, np.minimum(r, lim), r), np.where(d > 0, np.minimum(b, lim), b)
    return out, a


def layer_from_result(path, spec):
    x0, y0, x1, y1 = spec['box']
    im = Image.open(path).convert('RGB').resize((x1 - x0, y1 - y0), Image.LANCZOS)
    rgb, a = key(np.asarray(im, np.float32) / 255, spec['key'])
    rgba = (np.dstack([rgb, a]) * 255 + .5).clip(0, 255).astype(np.uint8)
    canvas = Image.new('RGBA', tuple(spec['size']), (0, 0, 0, 0))
    canvas.paste(Image.fromarray(rgba, 'RGBA'), (x0, y0))
    return canvas


def fade(src, k):
    """premultiplied fade to k (0..1), as vanilla 05b0-4 are of 05b5"""
    a = np.asarray(src, np.float32)
    a[..., :4] *= k
    return Image.fromarray((a + .5).clip(0, 255).astype(np.uint8), 'RGBA')


def hair(path):
    a = np.asarray(Image.open(path).convert('RGBA'), np.float32)
    lum = a[..., :3] @ [0.299, 0.587, 0.114]
    m = a[..., 3] > 0
    lo, hi = np.percentile(lum[m], 2), np.percentile(lum[m], 98)
    t = ((lum - lo) / max(hi - lo, 1)).clip(0, 1) * (len(HAIR_RAMP) - 1)
    i = np.floor(t).astype(int).clip(0, len(HAIR_RAMP) - 2)
    f = (t - i)[..., None]
    ramp = np.array(HAIR_RAMP, np.float32)
    out = a.copy()
    out[..., :3] = ramp[i] * (1 - f) + ramp[i + 1] * f
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


ATLASES = os.environ.get('CELESTE_ATLASES', os.path.expanduser(
    '~/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources/Content/Graphics/Atlases'))
PADDED = os.path.join(ROOT, 'build', 'story_padded')   # full-frame copies, for the previews
_frames = {}


def trim_rect(atlas, layer, size):
    """The stored (trimmed) rectangle of a vanilla loose image inside its full frame, or None.

    The game keeps the vanilla image's draw offset when a mod overrides it, so a replacement that
    is padded to the full frame is drawn shifted by that offset (off screen for most chapter-end
    layers). Overrides must be stored trimmed exactly like the vanilla image."""
    import unpack_atlas
    if atlas not in _frames:
        _frames[atlas] = unpack_atlas.loose_frames(ATLASES, atlas)
    fr = _frames[atlas].get(layer)
    if fr is None:
        return None
    w, h, fx, fy, fw, fh = fr
    if size != (fw, fh) or (w, h) == (fw, fh):
        return None
    return (-fx, -fy, -fx + w, -fy + h)


def save(img, atlas, layer):
    pd = os.path.join(PADDED, atlas)
    os.makedirs(pd, exist_ok=True)
    img.save(os.path.join(pd, layer + '.png'))
    r = trim_rect(atlas, layer, img.size)
    d = os.path.join(OUT, atlas)
    os.makedirs(d, exist_ok=True)
    (img.crop(r) if r else img).save(os.path.join(d, layer + '.png'))


def build_picture(p):
    """21-picture (old photo, docs/story_kit/picture_prompt.txt): keeps vanilla's torn-edge alpha."""
    v = Image.open(os.path.join(VAN, 'Farewell', '21-picture.png')).convert('RGBA')
    bx = v.getbbox()
    art = Image.open(p).convert('RGBA').resize((bx[2] - bx[0], bx[3] - bx[1]), Image.LANCZOS)
    art.putalpha(v.crop(bx).getchannel('A'))
    full = Image.new('RGBA', v.size, (0, 0, 0, 0))
    full.paste(art, bx[:2])
    save(full, 'Farewell', '21-picture')


def main():
    if sys.argv[1:2] == ['--picture']:   # rebuild only the old photo from one chosen result
        build_picture(sys.argv[2])
        return
    res, selfies = sys.argv[1:3]
    preview = sys.argv[3] if len(sys.argv) > 3 else None
    plan = json.load(open(os.path.join(ROOT, 'docs', 'story_kit', 'plan.json')))
    done, missing = [], []
    for sid, spec in plan.items():
        p = os.path.join(res, spec['sheet'] + '.png')
        if not os.path.exists(p):
            missing.append(sid)
            continue
        save(layer_from_result(p, spec), spec['atlas'], spec['layer'])
        done.append((spec['atlas'], spec['layer']))
    rim = os.path.join(res, 'tf_05b5.png')
    if os.path.exists(rim):
        spec = dict(plan['tf_06']); spec['key'] = 'green'
        save(layer_from_result(rim, spec), 'TheFall', '05b5')
        done.append(('TheFall', '05b5'))
    for (atlas, layer), (how, src) in DERIVED.items():
        if how == 'fade':
            ours = os.path.join(PADDED, atlas, src + '.png')   # full frame, written by save() above
            if not os.path.exists(ours):
                continue
            save(fade(Image.open(ours).convert('RGBA'), int(layer[-1]) / 5), atlas, layer)
        else:
            save(hair(os.path.join(VAN, atlas, layer + '.png')), atlas, layer)
        done.append((atlas, layer))
    fw = os.path.join(ROOT, 'portrait_kit', 'farewell')
    for n in list(FAREWELL_LOCK) + list(FAREWELL_REST):
        p = os.path.join(fw, n + '.png')
        if not os.path.exists(p):
            continue
        base = FAREWELL_REST.get(n, (None, None))[1]
        van = lambda f: Image.open(os.path.join(VAN, 'Farewell', f + '.png')).convert('RGBA')
        v = van(n)
        bx = van(base).getbbox() if base else v.getbbox()
        full = Image.new('RGBA', v.size, (0, 0, 0, 0))
        full.paste(Image.open(p).convert('RGBA').resize((bx[2] - bx[0], bx[3] - bx[1]), Image.LANCZOS), bx[:2])
        if base:
            pb = v.getbbox()
            patch = Image.new('RGBA', v.size, (0, 0, 0, 0))
            patch.paste(full.crop(pb), pb[:2])
            full = patch
        save(full, 'Farewell', n)
        done.append(('Farewell', n))
    p = os.path.join(fw, '21-picture.png')
    if os.path.exists(p):
        build_picture(p)
        done.append(('Farewell', '21-picture'))
    n_selfie = 0
    for name in ['selfie', 'selfieCampfire', 'selfieGondola', 'selfieFilter']:
        p = os.path.join(selfies, name + '.png')
        if os.path.exists(p):
            im = Image.open(p).convert('RGBA')
            if im.size != (800, 800):
                im = im.resize((800, 800), Image.LANCZOS)
            save(im, 'Portraits', name)
            n_selfie += 1
    print(len(done), 'layers written;', n_selfie, 'selfies; missing results:', missing or 'none')
    if preview:   # composite every screen from vanilla layers overlaid with ours
        import shutil
        import complete_screens as cs
        merged = os.path.join(ROOT, 'build', 'story_merged')
        shutil.rmtree(merged, ignore_errors=True)
        shutil.copytree(VAN, merged)
        for atlas, layer in done:
            shutil.copy(os.path.join(PADDED, atlas, layer + '.png'), os.path.join(merged, atlas, layer + '.png'))
        cs.main(['--story', merged, '--out', preview])

if __name__ == '__main__':
    main()

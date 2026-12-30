"""Is this picture on that screenshot? Used by ingame_test.py for the pictures of DeepSeekChanStoryArt.

usage: find_art.py <screenshot.png> <atlas path> [<atlas path> ...]
   e.g. find_art.py build/test/<run>/cp_2A/start.png Checkpoints/2 Checkpoints/2_3

An atlas path is the file below Graphics/Atlases without .png. The picture is taken from mod_story/, or from
vanilla/story/ when the mod keeps Celeste's own. The game shows checkpoints as tilted polaroids and selfies
upright, each at one fixed size, so the search is a normalised cross-correlation over position and tilt. The place it finds is then compared with
every other picture of the folder, and with Celeste's own version of the same picture.
"""
import functools, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from celeste_data import ROOT  # noqa: E402

STORY = os.path.join(ROOT, 'mod_story', 'Graphics', 'Atlases')
VANILLA = os.path.join(ROOT, 'vanilla', 'story')
W, H = 320, 180                  # the search works on the 1920x1080 picture at 1/6
# folder: (width of the picture on the 1920x1080 screen, tilts to try in degrees, share of it that is compared)
KINDS = {'Checkpoints': (540, range(-12, 13), 0.8), 'Portraits': (800, (0,), 0.86)}
FOUND = 0.85                     # right picture: 0.93 and up; any other one: 0.70 at most


def source(art, vanilla=False):
    p = os.path.join(STORY, art + '.png')
    if vanilla or not os.path.exists(p):
        p = os.path.join(VANILLA, art.replace('Portraits/', 'selfie/') + '.png')
    return p


def screen(path):
    """The game's 16:9 picture (without the window's title bar) as a W x H x 3 array, from a file or an image."""
    im = (path if isinstance(path, Image.Image) else Image.open(path)).convert('RGB')
    w, h = im.size
    top = max(0, h - round(w * 9 / 16))
    return np.asarray(im.crop((0, top, w, h)).resize((W, H), Image.BOX), dtype=np.float32) / 255


@functools.lru_cache(maxsize=256)  # recent rivals at nearby tilts
def tilted(art, tilt, vanilla=False):
    """The picture as the game draws it at 1/6: (h x w x 3 array, h x w weights: 1 where it is compared)."""
    width, _, part = KINDS[art.split('/')[0]]
    im = Image.open(source(art, vanilla)).convert('RGB')
    big = im.resize((width, round(width * im.height / im.width)), Image.NEAREST if im.width < width else Image.LANCZOS)
    dx, dy = round(big.width * (1 - part) / 2), round(big.height * (1 - part) / 2)
    mask = Image.new('L', big.size, 0)
    mask.paste(255, (dx, dy, big.width - dx, big.height - dy))
    r = big.rotate(tilt, Image.BICUBIC, expand=True)
    m = mask.rotate(tilt, Image.BICUBIC, expand=True)
    size = (round(r.width * W / 1920), round(r.height * W / 1920))
    a = np.asarray(r.resize(size, Image.BOX), dtype=np.float32) / 255
    return a, (np.asarray(m.resize(size, Image.BOX), dtype=np.float32) > 250).astype(np.float32)


# Keep two pictures' worth for repeated checks. All 77 checkpoints cost over 1.6 GiB.
@functools.lru_cache(maxsize=2 * len(KINDS['Checkpoints'][1]))
def spectrum(art, tilt):
    a, w = tilted(art, tilt)
    n = w.sum()
    z = (a - (a * w[..., None]).sum((0, 1)) / n) * w[..., None]
    return n, np.fft.rfft2(w, (H, W)).conj(), np.fft.rfft2(z, (H, W), axes=(0, 1)).conj(), float(np.sqrt((z ** 2).sum()))


def locate(scr, art):
    """(best correlation -1..1, tilt, y, x) of the picture on the screen."""
    F = np.fft.rfft2(scr, axes=(0, 1))
    F2 = np.fft.rfft2((scr ** 2).sum(2))
    best = (-1.0, 0, 0, 0)
    for t in KINDS[art.split('/')[0]][1]:
        n, fw, fz, norm = spectrum(art, t)
        h, w = tilted(art, t)[1].shape
        cross = np.fft.irfft2((F * fz).sum(2), (H, W))
        mean = np.fft.irfft2(F * fw[..., None], (H, W), axes=(0, 1))
        var = np.fft.irfft2(F2 * fw, (H, W)) - (mean ** 2).sum(2) / n
        c = (cross / (norm * np.sqrt(np.maximum(var, 1e-3 * n))))[:H - h + 1, :W - w + 1]
        y, x = np.unravel_index(int(c.argmax()), c.shape)
        best = max(best, (float(c[y, x]), t, int(y), int(x)))
    return best


def score_at(scr, art, tilt, y, x, vanilla=False):
    """Correlation of a picture with one known place."""
    a, w = tilted(art, tilt, vanilla)
    h, k = w.shape
    s = scr[y:y + h, x:x + k]
    if s.shape != a.shape:
        return -1.0
    s, a = s[w > 0], a[w > 0]
    s, a = s - s.mean(0), a - a.mean(0)
    return float((s * a).sum() / max(np.sqrt((s ** 2).sum() * (a ** 2).sum()), 1e-6))


def ours_share(scr, art, tilt, y, x):
    """About 1 when the place shows our picture, about 0 when it shows Celeste's own; None when they are the same."""
    if not os.path.exists(source(art, True)):   # no vanilla/ here (GitHub)
        return None
    (a, w), (v, _) = tilted(art, tilt), tilted(art, tilt, True)
    if a.shape != v.shape or np.abs(a - v)[w > 0].max() < 0.02:
        return None
    s = scr[y:y + w.shape[0], x:x + w.shape[1]][w > 0].ravel()
    v, d = v[w > 0].ravel(), (a - v)[w > 0].ravel()
    k = np.linalg.lstsq(np.stack([v, d, np.ones_like(v)], 1), s, rcond=None)[0]
    return float(k[1] / max(k[0], 1e-6))


def siblings(art):
    """The other pictures of the same chapter side: Checkpoints/2_3 -> 2, 2_end_3."""
    folder, name = art.split('/')
    return [f'{folder}/{f[:-4]}' for f in sorted(os.listdir(os.path.join(STORY, folder)))
            if f.endswith('.png') and f[:-4].split('_')[0] == name.split('_')[0] and f[:-4] != name]


def check(path, art):
    """(what was seen, problem or None): is `art` on the screenshot, in our version, and not another picture?"""
    scr = screen(path)
    best, tilt, y, x = locate(scr, art)
    folder = art.split('/')[0]
    if best < FOUND:
        near = [r for r in siblings(art) if locate(scr, r)[0] >= FOUND]   # another one of the chapter?
        return f'{art} {best:.2f}', (f'{art} is not on the screenshot (best match {best:.2f}, needs {FOUND})'
                                     + (f'; {near[0]} is' if near else ''))
    rivals = [f'{folder}/{f[:-4]}' for f in os.listdir(os.path.join(STORY, folder)) if f.endswith('.png')]
    top = max((score_at(scr, r, tilt, y, x), r) for r in rivals + [art])
    if top[1] != art and top[0] > score_at(scr, art, tilt, y, x) + 0.002:
        return f'{top[1]} {top[0]:.2f}', f'the screenshot shows {top[1]}, not {art}'
    share = ours_share(scr, art, tilt, y, x) if os.path.exists(os.path.join(STORY, art + '.png')) else None
    if share is not None and share < 0.5:
        return f'vanilla {art}', f'{art} shows Celeste\'s own picture, not ours (share {share:.2f})'
    return f'{art} {best:.2f}' + ('' if share is None else f' ours {share:.2f}'), None


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    bad = 0
    for art in sys.argv[2:]:
        seen, problem = check(sys.argv[1], art)
        bad += bool(problem)
        print(problem or f'ok: {seen}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())

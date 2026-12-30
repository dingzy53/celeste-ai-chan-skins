"""tools/find_art.py on made-up screenshots: it finds each story picture, tells it from every other one and from
Celeste's own version of the same picture."""
import filecmp, os, random, sys, unittest
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import find_art as F  # noqa: E402

ALL = [f'{d}/{f[:-4]}' for d in F.KINDS for f in sorted(os.listdir(os.path.join(F.STORY, d))) if f.endswith('.png')]


def shot(art, tilt, vanilla=False):
    """A 1920x1136 window with a noisy background and the picture on it, as the chapter panel draws it."""
    rnd = random.Random(art)
    im = Image.new('RGB', (48, 27))
    im.putdata([tuple(rnd.randrange(256) for _ in range(3)) for _ in range(48 * 27)])
    im = im.resize((1920, 1080), Image.BICUBIC).convert('RGBA')
    pic = Image.open(F.source(art, vanilla)).convert('RGBA')
    w = F.KINDS[art.split('/')[0]][0]
    pic = pic.resize((w, round(w * pic.height / pic.width)), Image.NEAREST if pic.width < w else Image.LANCZOS)
    im.alpha_composite(pic.rotate(tilt, Image.BICUBIC, expand=True), (1003, 137))
    out = Image.new('RGB', (1920, 1136), (40, 40, 40))
    out.paste(im.convert('RGB'), (0, 56))
    return out


def problem(job):
    i, art, vanilla = job
    tilt = 0 if art.startswith('Portraits') else (-8.4, 8.6)[i % 2]
    return art, F.check(shot(art, tilt, vanilla), art)[1]


def problems(arts, vanilla):
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        return dict(pool.map(problem, [(i, a, vanilla) for i, a in enumerate(arts)], chunksize=8))


class FindArt(unittest.TestCase):
    def test_spectrum_cache_does_not_retain_every_previous_chapter(self):
        from unittest.mock import patch
        import numpy as np
        self.addCleanup(F.spectrum.cache_clear)
        data = (np.zeros((4, 4, 3), np.float32), np.ones((4, 4), np.float32))
        angles = F.KINDS['Checkpoints'][1]
        with patch.object(F, 'tilted', return_value=data), patch.multiple(F, W=8, H=8):
            for chapter in range(3):
                for tilt in angles:
                    F.spectrum(f'fixture{chapter}', tilt)
        self.assertLessEqual(F.spectrum.cache_info().currsize, 2 * len(angles))

    def test_every_picture_is_found(self):
        self.assertEqual({a: p for a, p in problems(ALL, False).items() if p}, {})

    def test_other_picture(self):
        self.assertIn('not', F.check(shot('Checkpoints/2', 8), 'Checkpoints/2_3')[1])
        self.assertIn('not', F.check(shot('Portraits/selfie', 0), 'Portraits/selfieFilter')[1])

    def test_no_picture(self):
        self.assertIn('not on the screenshot', F.check(Image.new('RGB', (1920, 1136)), 'Checkpoints/5')[1])

    @unittest.skipUnless(os.path.isdir(F.VANILLA), 'needs vanilla/ (tools/fetch_vanilla.sh)')
    def test_vanilla_version_is_refused(self):
        same = [a for a in ALL if filecmp.cmp(F.source(a), F.source(a, True), shallow=False)]
        self.assertEqual(len(same), 8, 'checkpoints with nobody on them: the mod ships them as they are')
        missed = [a for a, p in problems([a for a in ALL if a not in same], True).items() if not p]
        self.assertEqual(missed, [])


if __name__ == '__main__':
    unittest.main()

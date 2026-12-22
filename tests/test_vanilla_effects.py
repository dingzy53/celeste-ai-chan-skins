"""White effects that the sheet samplers lose must be in the shipped frames (tools/vanilla_effects.py)."""
import os, sys, unittest
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import vanilla_effects as fx  # noqa: E402

GP = os.path.join(ROOT, 'mod', 'Graphics', 'Atlases', 'Gameplay')
VAN = os.path.join(ROOT, 'vanilla', 'characters')


class Helpers(unittest.TestCase):
    def test_drop_orphans(self):
        a = np.zeros((8, 8, 4), np.uint8)
        a[2:6, 2:5] = 255
        a[0, 7] = 255
        empty = np.zeros_like(a)
        self.assertEqual(fx.drop_orphans(a, empty)[0, 7, 3], 0)
        self.assertEqual((fx.drop_orphans(a, empty)[..., 3] > 0).sum(), 12)
        self.assertEqual(fx.drop_orphans(a, a)[0, 7, 3], 255)      # vanilla has the speck too

    def test_loose_white_group_comes_back(self):
        v = np.zeros((16, 16, 4), np.uint8)
        v[4:12, 4:12] = (10, 10, 10, 255)
        body = v.copy()
        v[1, 1:4] = 255
        out, n = fx.restore_white(body, v)
        self.assertEqual(n, 3)
        self.assertTrue((out[1, 1:4] == 255).all())


@unittest.skipUnless(os.path.isdir(VAN), 'run tools/fetch_vanilla.sh')
class ShippedFrames(unittest.TestCase):
    def test_dream_shapes_fill_vanillas_outline(self):
        for folder, van in (('player', 'player'), ('player_NB', 'player'), ('playback', 'player'),
                            ('badeline', 'badeline'), ('player_badeline', 'player_badeline')):
            for name in sorted(fx.DREAM_SYMBOLS):
                a = fx.load(os.path.join(GP, 'DeepSeekChan', folder, name + '.png'))[..., 3]
                b = fx.load(os.path.join(VAN, van, name + '.png'))[..., 3]
                self.assertTrue(((a > 0) == (b > 0)).all(), f'{folder}/{name}')

    def test_oshiro_white_effects(self):
        d = os.path.join(GP, 'GeminiChan', 'oshiro')
        for f in sorted(os.listdir(d)):
            _, missing = fx.restore_white(fx.load(os.path.join(d, f)), fx.load(os.path.join(VAN, 'oshiro', f)))
            self.assertEqual(missing, 0, f)


if __name__ == '__main__':
    unittest.main()

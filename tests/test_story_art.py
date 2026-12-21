"""Story art unpacking: loose images padded to the frame the game places them in, and the chapter-end
screens composited from CompleteScreens.xml. A wrong pad shows up as a missing image, a wrong size,
or a screen with holes.

run: .venv/bin/python -I -m unittest discover -s tests      (needs vanilla/, see tools/fetch_vanilla.sh)
"""
import os, sys, unittest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import complete_screens as cs  # noqa: E402
import unpack_atlas  # noqa: E402

STORY = os.path.join(ROOT, 'vanilla', 'story')
XML = os.path.join(ROOT, 'vanilla', 'CompleteScreens.xml')
ATLASES = os.environ.get('CELESTE_ATLASES', os.path.expanduser(
    '~/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources/Content/Graphics/Atlases'))


@unittest.skipUnless(os.path.exists(XML) and os.path.isdir(STORY), 'run tools/fetch_vanilla.sh')
class CompleteScreens(unittest.TestCase):
    def test_every_layer_image_exists(self):
        for name, atlas, _, layers in cs.screens(XML):
            for img in cs.image_names(layers):
                with self.subTest(screen=name, img=img):
                    self.assertTrue(os.path.exists(os.path.join(STORY, atlas, img + '.png')))

    @unittest.skipUnless(os.path.isdir(ATLASES), 'game not installed')
    def test_padded_to_meta_frame(self):
        for _, atlas, _, layers in cs.screens(XML):
            frames = unpack_atlas.loose_frames(ATLASES, atlas)
            for img in cs.image_names(layers):
                fw, fh = frames[img][4:]
                with self.subTest(atlas=atlas, img=img), Image.open(os.path.join(STORY, atlas, img + '.png')) as im:
                    self.assertEqual(im.size, (fw, fh))

    def test_screens_have_no_holes(self):
        # The back layers cover the whole 1920x1080 screen; a mis-placed one leaves bare black.
        for name, atlas, center, layers in cs.screens(XML):
            with self.subTest(screen=name):
                n = max(len(l['imgs']) for l in layers)
                for frame in sorted({0, n // 2}):
                    img = cs.composite(STORY, atlas, center, layers, frame).convert('L')
                    black = img.histogram()[0]
                    self.assertLess(black, 1920 * 1080 * 0.01, f'frame {frame}: {black} bare pixels')


@unittest.skipUnless(os.path.isdir(ATLASES), 'game not installed')
class StoryModFiles(unittest.TestCase):
    def test_stored_like_vanilla(self):
        # The game keeps a vanilla image's draw offset when a mod replaces it, so each replacement
        # must have the vanilla image's stored (trimmed) size; a full-frame one is drawn off screen.
        root = os.path.join(ROOT, 'mod_story', 'Graphics', 'Atlases')
        for atlas in sorted(os.listdir(root)):
            frames = unpack_atlas.loose_frames(ATLASES, atlas)
            for d, _, files in os.walk(os.path.join(root, atlas)):
                for f in files:
                    key = os.path.relpath(os.path.join(d, f), os.path.join(root, atlas))[:-4].replace(os.sep, '/')
                    with self.subTest(atlas=atlas, img=key), Image.open(os.path.join(d, f)) as im:
                        self.assertIn(key, frames)
                        self.assertEqual(im.size, frames[key][:2])


if __name__ == '__main__':
    unittest.main()

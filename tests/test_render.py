"""Offline renderer and sprite-bank checks with tiny synthetic frames."""
import sys, tempfile, unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import celeste_data as data  # noqa: E402
import render_anims as render  # noqa: E402


class Sprites(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / 'out'
        self.out.mkdir()
        for i in [0, 4, 5]:
            Image.new('RGBA', (2, 2), (i, 50, 60, 255)).save(self.root / f'run{i:02d}.png')
        self.atlas = data.Atlas(self.root)

    def side(self, aid='run', frames='0,4-5,4'):
        el = ET.Element('test')
        ET.SubElement(el, 'Loop', id=aid, path='run', frames=frames)
        return render.Side(data.resolve('test', {'test': el}), self.atlas)

    def test_explicit_frames_after_a_numbering_gap(self):
        frames, _, _ = self.side().frames('run')
        self.assertEqual([p and Path(p).name for p, _ in frames],
                         ['run00.png', 'run04.png', 'run05.png', 'run04.png'])
        self.assertEqual(self.side(frames='-1').frames('run')[0], [(None, -1)])

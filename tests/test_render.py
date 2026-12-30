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

    def test_animation_ids_cannot_overwrite_files_outside_the_sprite(self):
        other = self.root / 'other.png'
        other.write_bytes(b'keep')
        mod = self.side('../../other')
        with self.assertRaises(ValueError):
            render.render_sprite('test', render.Side(None, self.atlas), mod, self.out, 1, None, False, [])
        self.assertEqual(other.read_bytes(), b'keep')

    def test_preview_links_never_redirect_file_writes(self):
        keep = self.root / 'other'
        keep.mkdir()
        (self.out / 'test').symlink_to(keep, target_is_directory=True)
        with self.assertRaises(ValueError):
            render.render_sprite('test', render.Side(None, self.atlas), self.side(), self.out, 1, None, False, [])
        self.assertEqual(list(keep.iterdir()), [])

    def test_copy_cycle_is_a_data_error(self):
        bank = {'a': ET.Element('a', copy='b'), 'b': ET.Element('b', copy='a')}
        with self.assertRaisesRegex(ValueError, 'cycle'):
            data.resolve('a', bank)

    def test_copy_with_a_vanilla_parent_keeps_the_new_path(self):
        source = ET.Element('base', path='base/')
        ET.SubElement(source, 'Loop', id='run', path='run')
        result = data.resolve('skin', {'skin': ET.Element('skin', copy='base', path='new/')}, {'base': source})
        self.assertEqual(result.anims['run'].key, 'new/run')

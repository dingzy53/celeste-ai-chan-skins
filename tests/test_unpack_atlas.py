"""Tiny synthetic atlas files, independent of a Celeste installation."""
import struct, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import unpack_atlas as U  # noqa: E402


def string(s):
    data = s.encode()
    return bytes([len(data)]) + data


def data():
    return struct.pack('<iiB', 1, 1, 1) + bytes([1, 255, 3, 2, 1])


class Atlas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / 'atlases'
        self.src.mkdir()
        (self.src / 'sheet.data').write_bytes(data())
        self.dest = self.base / 'out'
        self.dest.mkdir()

    def unpack(self, name, sheet='sheet', rect=(0, 0, 1, 1, -1, 0, 2, 1)):
        meta = (struct.pack('<i', 1) + string('') + struct.pack('<ih', 0, 1) +
                string(sheet) + struct.pack('<h', 1) + string(name) + struct.pack('<8h', *rect))
        (self.src / 'Tiny.meta').write_bytes(meta)
        with patch.object(sys, 'argv', ['test', str(self.src), 'Tiny', str(self.dest)]):
            U.main()

    def test_packed_frame_keeps_offset_and_subfolder(self):
        self.unpack(r'folder\frame')
        with Image.open(self.dest / 'folder/frame.png') as im:
            self.assertEqual(im.size, (2, 1))
            self.assertEqual(im.getpixel((1, 0)), (1, 2, 3, 255))
            self.assertEqual(im.getpixel((0, 0)), (0, 0, 0, 0))

    def test_frame_path_cannot_leave_destination(self):
        for name in ('../other', r'..\other', str(self.base / 'other')):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.unpack(name)
        self.assertFalse((self.base / 'other.png').exists())

    def test_sheet_path_cannot_leave_source(self):
        (self.base / 'other.data').write_bytes(data())
        with self.assertRaises(ValueError):
            self.unpack('pixel', '../other')

    def test_loose_and_packed_output_links_are_rejected(self):
        (self.dest / 'folder').symlink_to(self.base)
        with self.assertRaises(ValueError):
            self.unpack('folder/test')
        (self.src / 'folder').mkdir()
        (self.src / 'folder/test.data').write_bytes(data())
        with self.assertRaises(ValueError):
            U.loose(self.src, self.dest, ['folder/'])

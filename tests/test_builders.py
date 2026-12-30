"""Exercise the builders with temporary mod folders and synthetic inputs."""
import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import build_names  # noqa: E402


class Builder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / 'vanilla'
        self.src.mkdir()
        self.mod = self.base / 'mod'
        self.mod.mkdir()

    def run_tool(self, tool, *args):
        with patch.object(sys, 'argv', ['test', *map(str, args)]):
            tool.main()


class Names(Builder):
    def setUp(self):
        super().setUp()
        self.dialog = self.mod / 'Dialog'
        self.dialog.mkdir()
        self.text = 'THEO= Theo\nTHEO_UNDER_STARS= TheoUnderStars\nMIXMASTER_THEO= Mix Master Theo\nHI= {+THEO}\n'
        (self.src / 'english.txt').write_text(self.text)

    def test_regeneration_preserves_unrelated_files(self):
        other = self.dialog / 'notes.txt'
        other.write_text('mine')
        self.run_tool(build_names, self.src, self.mod)
        self.assertEqual(other.read_text(), 'mine')
        out = (self.dialog / 'english.txt').read_text()
        self.assertIn('THEO= Claude', out)
        self.assertIn('HI= {+THEO}', out)

    def test_invalid_language_does_not_replace_other_languages(self):
        self.run_tool(build_names, self.src, self.mod)
        before = (self.dialog / 'english.txt').read_bytes()
        (self.src / 'english.txt').write_text(self.text + 'EXTRA= {+THEO}\n')
        (self.src / 'russian.txt').write_text('incomplete')
        with self.assertRaises((ValueError, KeyError)):
            self.run_tool(build_names, self.src, self.mod)
        self.assertEqual((self.dialog / 'english.txt').read_bytes(), before)

    def test_refuse_to_rebuild_in_the_source_folder(self):
        (self.dialog / 'english.txt').write_text(self.text)
        with self.assertRaises(ValueError):
            self.run_tool(build_names, self.dialog, self.mod)
        self.assertEqual((self.dialog / 'english.txt').read_text(), self.text)

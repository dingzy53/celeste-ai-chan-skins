"""Proves check_mod.py catches the mistakes it is meant to catch: each test breaks a copy of mod/.

run: .venv/bin/python -I -m unittest discover -s tests      (needs vanilla/, see tools/fetch_vanilla.sh)
"""
import os, sys, shutil, tempfile, unittest, contextlib, io
import json, zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import check_mod  # noqa: E402

G = 'Graphics/Atlases/Gameplay'
P = 'Graphics/Atlases/Portraits'
with open(os.path.join(ROOT, 'mod', 'everest.yaml'), encoding='utf-8') as _f:
    VERSION = next(line.strip() for line in _f if line.startswith('  Version:'))


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, 'vanilla', 'Portraits.xml')), 'run tools/fetch_vanilla.sh')
class BrokenMod(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.mod = os.path.join(self.tmp, 'mod')
        shutil.copytree(os.path.join(ROOT, 'mod'), self.mod)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_check(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = check_mod.main(['--mod', self.mod])
        return code, [m for m in check_mod.msgs if m['level'] == 'ERROR']

    def edit(self, rel, old, new):
        p = os.path.join(self.mod, rel)
        with open(p, encoding='utf-8') as f:
            s = f.read()
        self.assertIn(old, s)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(s.replace(old, new, 1))

    def assertError(self, area, needle):
        code, errs = self.run_check()
        self.assertEqual(code, 1, 'expected a failing exit code')
        self.assertTrue(any(e['area'] == area and needle in e['text'] for e in errs),
                        f'no {area} error mentioning "{needle}" in: ' + '\n'.join(e['text'] for e in errs))

    def test_clean_copy_passes(self):
        code, errs = self.run_check()
        self.assertEqual(errs, [])
        self.assertEqual(code, 0)

    def test_missing_frame(self):
        os.remove(os.path.join(self.mod, G, 'ClaudeChan/theo/theo183.png'))
        self.assertError('sprites', 'ClaudeChan/theo/theo183 does not exist')

    def test_resized_player_frame(self):
        p = os.path.join(self.mod, G, 'DeepSeekChan/player/idle00.png')
        Image.open(p).resize((33, 32)).save(p)
        self.assertError('sprites', 'canvas size')

    def test_path_typo(self):
        self.edit('Graphics/ClaudeChan/xml/Sprites.xml', 'path="ClaudeChan/theoCrystal/"', 'path="ClaudeChan/theoCrystl/"')
        self.assertError('sprites', 'theo_crystal')

    def test_portraits_root(self):
        self.edit('Graphics/ClaudeChan/xml/Portraits.xml', '<Sprites>', '<Portraits>')
        self.edit('Graphics/ClaudeChan/xml/Portraits.xml', '</Sprites>', '</Portraits>')
        self.assertError('config', 'needs <Sprites>')

    def test_missing_anim(self):
        self.edit('Graphics/ClaudeChan/xml/Sprites.xml', '<Loop id="tired"', '<Loop id="tiredTypo"')
        self.assertError('sprites', 'tired')

    def test_bad_hair_colour(self):
        self.edit(G + '/DeepSeekChan/player/skinConfig/HairConfig.yaml', '"3E5CC8"', '"3E5CC"')
        self.assertError('hair', 'not RRGGBB')

    def test_missing_textbox(self):
        os.remove(os.path.join(self.mod, P, 'textbox/ClaudeChan/theo.png'))
        self.assertError('textbox', 'textbox/ClaudeChan/theo')

    def test_wrong_mod_name(self):
        self.edit('SkinModHelperConfig.yaml', 'Mod: DeepSeekChanMaidSkin', 'Mod: DeepSeekChanMaid')
        self.assertError('config', 'is not the everest.yaml name')

    def test_bad_hair_colour_othersprite(self):     # Proxy-chan's badeline: not a Character_ID skin
        self.edit(G + '/DeepSeekChan/badeline/skinConfig/HairConfig.yaml', '"E47E36"', '"E47E3"')
        self.assertError('hair', 'badeline/skinConfig')

    def warns(self, area, needle):
        self.run_check()
        return any(m['level'] == 'WARN' and m['area'] == area and needle in m['text'] for m in check_mod.msgs)

    def test_bangs_origin_outside(self):
        self.edit(G + '/DeepSeekChan/player/skinConfig/HairConfig.yaml', 'BangsOrigin: 7, 8', 'BangsOrigin: 30, 8')
        self.assertTrue(self.warns('hair', 'outside bangs00.png'))

    def test_translation_key_not_in_english(self):
        with open(os.path.join(self.mod, 'Dialog', 'Simplified Chinese.txt'), 'a', encoding='utf-8') as f:
            f.write('\nSkinModHelper_Player__Typo= x\n')
        self.assertTrue(self.warns('dialog', 'SkinModHelper_Player__Typo'))

    def test_version_not_semver(self):
        self.edit('everest.yaml', VERSION, 'Version: 1.6')
        self.assertError('package', 'is not MAJOR.MINOR.PATCH')

    def test_stray_file_in_package(self):
        with open(os.path.join(self.mod, 'notes.md'), 'w') as f:
            f.write('x')
        self.assertError('package', 'notes.md: not part of a mod')

    def test_dependency_not_met(self):
        story = os.path.join(self.tmp, 'mod_story')
        os.makedirs(story)
        with open(os.path.join(story, 'everest.yaml'), 'w') as f:
            f.write('- Name: StoryTest\n  Version: 1.0.0\n  Dependencies:\n'
                    '    - Name: Everest\n      Version: 1.4677.0\n'
                    '    - Name: DeepSeekChanMaidSkin\n      Version: 2.0.0\n')
        with contextlib.redirect_stdout(io.StringIO()):
            code = check_mod.main(['--mod', self.mod, '--story', story])
        errs = [m['text'] for m in check_mod.msgs if m['level'] == 'ERROR']
        self.assertEqual(code, 1)
        self.assertTrue(any('Everest will not load it' in e for e in errs), errs)

    def test_globals_restored(self):
        before = check_mod.MOD
        self.run_check()
        self.assertEqual(check_mod.MOD, before)


class NoVanilla(unittest.TestCase):
    """--no-vanilla (CI has no game files) still runs the packaging checks."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.mod = os.path.join(self.tmp, 'mod')
        shutil.copytree(os.path.join(ROOT, 'mod'), self.mod)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def errors(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = check_mod.main(['--no-vanilla', '--mod', self.mod])
        return code, [m['text'] for m in check_mod.msgs if m['level'] == 'ERROR']

    def test_clean_mod_passes(self):
        self.assertEqual(self.errors(), (0, []))

    def test_bad_version_fails(self):
        p = os.path.join(self.mod, 'everest.yaml')
        with open(p, encoding='utf-8') as f:
            s = f.read()
        with open(p, 'w', encoding='utf-8') as f:
            f.write(s.replace(VERSION, 'Version: 1.6', 1))
        code, errs = self.errors()
        self.assertEqual(code, 1)
        self.assertTrue(any('MAJOR.MINOR.PATCH' in e for e in errs), errs)


class LocalPackage(unittest.TestCase):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.mod = self.root / 'mod'
        (self.mod / 'Graphics').mkdir(parents=True)
        (self.mod / 'Dialog').mkdir()
        (self.mod / 'Graphics' / 'Sprites.xml').write_text('<Sprites/>')
        (self.mod / 'SkinModHelperConfig.yaml').write_text('- SkinName: Test\n  Mod: Test\n')
        self.manifest = self.mod / 'everest.yaml'
        self.base = ('- Name: Test\n  Version: 1.0.0\n  Dependencies:\n'
                     '    - Name: Everest\n      Version: 1.0.0\n'
                     '    - Name: SkinModHelperPlus\n      Version: 1.0.0\n')
        self.manifest.write_text(self.base)
        (self.root / 'dist').mkdir()
        self.archive = self.root / 'dist' / 'Test-1.0.0.zip'

    def errors(self, *args):
        with patch.object(check_mod, 'ROOT', str(self.root)), contextlib.redirect_stdout(io.StringIO()) as buf:
            code = check_mod.main(['--no-vanilla', '--json', '--mod', str(self.mod), *args])
        data = json.loads(buf.getvalue())
        self.assertEqual(code, int(bool(data['errors'])))
        return [m['text'] for m in data['messages'] if m['level'] == 'ERROR']

    def test_frame_size_is_rechecked_after_a_rebuild(self):
        frame = self.mod / 'Graphics' / 'frame.png'
        for dims in [(8, 8), (8, 12)]:
            Image.new('RGBA', dims).save(frame)
            self.assertEqual(self.errors(), [])
            self.assertEqual(check_mod.size(frame), dims)

    def test_invalid_directory_options_cannot_check_the_wrong_mod(self):
        for args in [('--names',), ('--story', '--quiet'), ('--mods', 'other'), ('--mod', 'other')]:
            with self.subTest(args=args):
                self.assertTrue(self.errors(*args))

    def test_invalid_metadata_returns_json_instead_of_crashing(self):
        for manifest in ('Name: Test\n', '', '- Name: Test\n  Dependencies: bad\n',
                         self.base.replace('1.0.0', 'wrong', 1) + '    - Name: Test\n      Version: 1.0.0\n',
                         self.base + '    - Name: Test\n      Version: broken\n'):
            with self.subTest(manifest=manifest):
                self.manifest.write_text(manifest)
                self.assertTrue(self.errors())

    def test_missing_sibling_manifest_is_not_silently_ignored(self):
        other = self.root / 'story'
        other.mkdir()
        self.assertTrue(self.errors('--story', str(other)))

    def make_archive(self):
        with zipfile.ZipFile(self.archive, 'w', zipfile.ZIP_STORED) as archive:
            for p in self.mod.rglob('*'):
                if p.is_file():
                    archive.write(p, p.relative_to(self.mod))

    def test_corrupt_zip_payload_is_not_trusted_by_its_declared_crc(self):
        self.make_archive()
        self.assertEqual(self.errors(), [])
        data = self.archive.read_bytes().replace(b'<Sprites/>', b'<Damaged/>')
        self.archive.write_bytes(data)
        self.assertTrue(self.errors())

    def test_invalid_zip_has_a_json_diagnostic(self):
        self.archive.write_bytes(b'incomplete')
        self.assertTrue(self.errors())

    def test_multiple_root_manifests_are_rejected(self):
        self.make_archive()
        with self.assertWarns(UserWarning), zipfile.ZipFile(self.archive, 'a') as archive:
            archive.write(self.manifest, 'everest.yaml')
        self.assertTrue(self.errors())

    def test_unsafe_or_colliding_archive_names_are_errors(self):
        for extra in ('../outside.png', 'Graphics\\..\\..\\file', '/absolute.png',
                      'EVEREST.yaml', 'Graphics/.cache/notes.txt'):
            with self.subTest(extra=extra):
                self.make_archive()
                with zipfile.ZipFile(self.archive, 'a') as archive:
                    archive.writestr(extra, 'unexpected')
                self.assertTrue(self.errors())

    def test_no_duplicate_keys_or_silently_discarded_yaml(self):
        for extra in ('  Version: 2.0.0\n', '      Version: 9.9.9\n',
                      '   DLL: ignored.dll\n', '  Broken entry\n', '  Title: "unterminated\n'):
            with self.subTest(extra=extra):
                self.manifest.write_text(self.base + extra)
                self.assertTrue(self.errors())

    def test_invalid_xml_and_skin_config_return_json(self):
        for p, text in [('Graphics/Sprites.xml', '<Sprites>'), ('Graphics/Sprites.xml', '<Wrong/>'),
                        ('SkinModHelperConfig.yaml', 'bad: entry\n'),
                        ('SkinModHelperConfig.yaml', '')]:
            with self.subTest(p=p, text=text):
                path = self.mod / p
                before = path.read_text()
                path.write_text(text)
                try:
                    self.assertTrue(self.errors())
                finally:
                    path.write_text(before)

    def test_checker_rejects_linked_files_and_external_sprite_paths(self):
        external = self.root / 'separate'
        external.mkdir()
        (external / 'frame.png').touch()
        for target in (external, external / 'frame.png'):
            with self.subTest(target=target):
                link = self.mod / 'Graphics' / target.name
                link.symlink_to(target, target_is_directory=target.is_dir())
                try:
                    self.assertTrue(self.errors())
                finally:
                    link.unlink()
        config = self.mod / 'SkinModHelperConfig.yaml'
        config.write_text(config.read_text() + '  OtherSprite_Path: ../../separate\n')
        self.assertTrue(self.errors())

    def test_atlas_does_not_read_frames_through_directory_links(self):
        art = self.mod / 'Graphics'
        (art / 'frame.png').touch()
        (art / 'loop').symlink_to(art, target_is_directory=True)
        atlas = check_mod.Atlas(art)
        self.assertEqual(list(atlas.files), ['frame'])


if __name__ == '__main__':
    unittest.main()

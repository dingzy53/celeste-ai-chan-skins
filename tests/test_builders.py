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


class Kits(Builder):
    def setUp(self):
        super().setUp()
        self.sheet = self.mod / '01_old'
        self.sheet.mkdir()
        (self.sheet / '1_old.png').write_bytes(b'old')
        (self.sheet / 'prompt.txt').write_text('keep')
        (self.mod / 'job.json').write_text('{}')

    def test_missing_source_preserves_job_and_previous_sheets(self):
        import make_boss_kit, make_payphone_kit
        with patch.object(make_payphone_kit, 'KIT', str(self.base / 'kit')), patch.object(make_boss_kit, 'prompts', return_value={}):
            for tool, args in [(make_boss_kit, []), (make_payphone_kit, ['lock'])]:
                with self.subTest(tool=tool.__name__):
                    with self.assertRaises((OSError, ValueError)):
                        self.run_tool(tool, self.src, *args, self.mod)
                    self.assertTrue((self.mod / 'job.json').is_file())
                    self.assertEqual((self.sheet / 'prompt.txt').read_text(), 'keep')

    def test_cast_update_keeps_notes_and_removes_stale_attachments(self):
        import make_cast_kit
        from PIL import Image
        (self.sheet / 'notes.md').write_text('mine')
        with patch.object(make_cast_kit, 'LOCAL', str(self.base / 'local')):
            make_cast_kit.write(str(self.mod), {'01_old': 'new'}, {
                '01_old': [('1_new.png', Image.new('RGB', (1, 1)))]})
        self.assertTrue((self.sheet / 'notes.md').is_file())
        self.assertTrue((self.sheet / '1_new.png').is_file())
        self.assertFalse((self.sheet / '1_old.png').exists())
        self.assertEqual((self.sheet / 'prompt.txt').read_text(), 'new')

    def test_attachment_failure_preserves_previous_messages(self):
        import make_chatgpt_messages
        for subdir, func in [('send', make_chatgpt_messages.main),
                             ('send_gemini', lambda: make_chatgpt_messages.gemini(str(self.mod), self.base / 'out.md'))]:
            with self.subTest(subdir=subdir):
                folder = self.mod / subdir
                folder.mkdir()
                old = folder / '01_board.png'
                old.write_bytes(b'previous')
                with self.assertRaises(OSError), patch.object(sys, 'argv', ['test', str(self.mod), str(self.base / 'out.md')]):
                    func()
                self.assertTrue(old.exists())

    def test_nested_job_is_checked_before_installing_any_sheet(self):
        from kit_output import kit_output
        (self.mod / '02_link').symlink_to(self.src, target_is_directory=True)
        with self.assertRaises(ValueError), kit_output(self.mod) as stage:
            for name in ('01_old', '02_link'):
                sub = Path(stage) / name
                sub.mkdir()
                (sub / 'prompt.txt').write_text('new')
                (sub / '1_new.png').write_bytes(b'new')
        self.assertEqual((self.sheet / 'prompt.txt').read_text(), 'keep')
        self.assertEqual(list(self.src.iterdir()), [])

    def test_nested_job_keeps_config_and_replaces_numbered_inputs(self):
        from kit_output import kit_output
        with kit_output(self.mod) as stage:
            sub = Path(stage) / self.sheet.name
            sub.mkdir()
            (sub / 'prompt.txt').write_text('new')
            (sub / '1_new.png').write_bytes(b'new')
        self.assertEqual((self.mod / 'job.json').read_text(), '{}')
        self.assertEqual(sorted(p.name for p in self.sheet.iterdir()), ['1_new.png', 'prompt.txt'])


class Pixels(Builder):
    def test_only_recolor_eyes_between_two_visible_skin_pixels(self):
        from PIL import Image
        import build_badeline_sprites as b
        skin = b.rgb(b.REDRAW_SKIN[0])
        for alpha in (0, 255):
            with self.subTest(alpha=alpha):
                im = Image.new('RGBA', (3, 1))
                im.putdata([skin + (255,), b.rgb(0x1c1f45) + (255,), skin + (alpha,)])
                result = b.recolor_redraw(im).getpixel((1, 0))
                self.assertEqual(result[:3] == b.EYE, bool(alpha))


class FrameInputs(Builder):
    def setUp(self):
        super().setUp()
        from PIL import Image
        d = self.src / 'theoCrystal'
        d.mkdir()
        (d / '.DS_Store').write_bytes(b'metadata')
        (d / '._copy.png').write_bytes(b'metadata')
        (d / '00.png').mkdir()
        Image.new('RGB', (2, 1), (1, 2, 3)).save(d / 'pedestal.png')

    def test_crystal_frames_skip_finder_metadata_and_directories(self):
        import build_theo_sprites
        build_theo_sprites.crystal(self.src, self.mod)
        self.assertEqual([p.name for p in (self.mod / 'theoCrystal').iterdir()], ['pedestal.png'])

    def test_checkpoint_palette_samples_only_visible_png_files(self):
        import build_checkpoints as b
        with patch.object(b, 'GP', self.src), patch.object(b, 'CAST', ['theoCrystal']):
            self.assertIn((1, 2, 3), b.cast_palette())

    def test_player_conversion_skips_resource_forks_in_both_sources(self):
        import build_skin
        empty = self.base / 'empty'
        empty.mkdir()
        for src, fallback in [(self.src, None), (empty, self.src)]:
            with self.subTest(src=src):
                self.assertEqual(build_skin.convert_dir(src, self.mod, {}, fallback), 1)


class MonsterSheets(Builder):
    def setUp(self):
        super().setUp()
        from PIL import Image
        self.ref = self.base / 'ref'
        self.ref.mkdir()
        (self.src / 'prompt.txt').write_text('test')
        for p in ['phone00.png', 'phone01.png']:
            Image.new('RGB', (112, 80), (1, 2, 3)).save(self.src / p)
        for i in range(1, 4):
            (self.ref / f'{i}_ref.png').write_bytes(b'fixture')

    def generate(self, groups):
        import make_payphone_monster_kit as b
        with patch.multiple(b, KIT=str(self.src), REF=str(self.ref), GROUPS=groups):
            self.run_tool(b, self.src, 'lock', self.mod)

    def test_attach_only_reference_images(self):
        (self.ref / '.DS_Store').write_bytes(b'metadata')
        (self.ref / 'extra_notes.txt').write_text('personal notes')
        self.generate([('idle', [0], 'test')])
        sheet, = self.mod.iterdir()
        self.assertEqual(sorted(p.name for p in sheet.iterdir()),
                         ['1_guide.png', '2_mascot_ref.png', '3_mascot_ref.png', '4_mascot_ref.png', 'prompt.txt'])

    def test_wholly_repeated_animation_needs_no_new_sheet(self):
        import json
        self.generate([('idle', [0], 'test'), ('repeat', [1], 'same')])
        plan = json.loads((self.src / 'plan.json').read_text())
        self.assertEqual(len(plan['sheets']), 1)
        self.assertEqual(plan['repeats'], {'phone01': 'phone00'})


class FrameOutputs(Builder):
    def setUp(self):
        super().setUp()
        self.gp = self.mod / 'Graphics' / 'Atlases' / 'Gameplay' / 'DeepSeekChan'
        self.gp.mkdir(parents=True)
        self.xml = self.src / 'Sprites.xml'
        self.xml.write_text('<Sprites><player><Metadata/></player>'
                            '<player_no_backpack><Metadata/></player_no_backpack>'
                            '<badeline><Metadata/></badeline></Sprites>')

    def old(self, sub):
        folder = self.gp / sub
        folder.mkdir()
        old = folder / 'idle00.png'
        old.write_bytes(b'before')
        (folder / 'notes.txt').write_text('notes')
        return old

    def test_unavailable_player_input_keeps_both_modes(self):
        import build_skin
        p, nb = self.old('player'), self.old('player_NB')
        with self.assertRaises((ValueError, OSError)):
            self.run_tool(build_skin, self.src, self.xml, self.mod)
        for f in (p, nb):
            with self.subTest(f=f):
                self.assertTrue(f.exists())
                self.assertEqual(f.read_bytes(), b'before')

    def test_missing_boss_sheet_keeps_last_build(self):
        import build_boss_sprites
        old = self.old('badelineBoss')
        plan = self.src / 'plan.json'
        plan.write_text('{"sheets":[{}]}')
        with self.assertRaises((ValueError, OSError)):
            self.run_tool(build_boss_sprites, self.src, plan, self.src, self.mod)
        self.assertTrue(old.exists())

    def test_missing_playback_source_keeps_last_build(self):
        import build_player_modes
        old = self.old('playback')
        with self.assertRaises((ValueError, OSError)):
            build_player_modes.ghost(self.src, self.gp)
        self.assertTrue(old.exists())

    def test_completed_build_replaces_frames_but_keeps_notes(self):
        import build_player_modes
        from PIL import Image
        old = self.old('playback')
        p = self.gp / 'player'
        (p / 'skinConfig').mkdir(parents=True)
        (p / 'skinConfig' / 'HairConfig.yaml').write_text('config')
        Image.new('RGBA', (1, 1), (99, 99, 99, 255)).save(p / 'run00.png')
        build_player_modes.ghost(self.src, self.gp)
        self.assertFalse(old.exists())
        self.assertTrue((old.parent / 'run00.png').is_file())
        self.assertTrue((old.parent / 'notes.txt').is_file())

    def test_regenerate_only_the_two_player_sets_and_keep_configs(self):
        from PIL import Image
        import build_skin
        other = self.old('playback')
        for d in ('player', 'player_NB'):
            old = self.old(d)
            (old.parent / 'skinConfig').mkdir()
            (old.parent / 'skinConfig' / 'HairConfig.yaml').write_text('custom')
        for d in ('player', 'player_no_backpack'):
            (self.src / d).mkdir()
            for name in ['bangs00', 'bangs01', 'bangs02', 'hair00', 'run00']:
                Image.new('RGBA', (8, 8), (1, 2, 3, 255)).save(self.src / d / (name + '.png'))
        self.run_tool(build_skin, self.src, self.xml, self.mod)
        self.assertEqual(other.read_bytes(), b'before')
        for d in ('player', 'player_NB'):
            self.assertTrue((self.gp / d / 'run00.png').is_file())
            self.assertFalse((self.gp / d / 'idle00.png').exists())
            self.assertEqual((self.gp / d / 'skinConfig' / 'HairConfig.yaml').read_text(), 'custom')

    def test_refuse_linked_mode_before_editing_its_target(self):
        import build_skin
        old = self.src / 'idle00.png'
        old.write_bytes(b'before')
        (self.gp / 'player').symlink_to(self.src, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.run_tool(build_skin, self.src, self.xml, self.mod)
        self.assertEqual(old.read_bytes(), b'before')


class XmlOutputs(Builder):
    def previous(self, folder, name):
        p = self.mod / 'Graphics' / folder / 'xml' / (name + '.xml')
        p.parent.mkdir(parents=True)
        p.write_text('<Sprites/>')
        return p

    def test_missing_source_preserves_collectibles_xml(self):
        import build_collectibles as b
        old = self.previous(b.OUT, 'Sprites')
        plan = self.src / 'plan.json'
        plan.write_text('{"sheets":[]}')
        with patch.multiple(b, PLAN=str(plan), IDLE_FROM=None), patch.object(b.snap, 'quantise', return_value={}):
            with self.assertRaises(FileNotFoundError):
                self.run_tool(b, self.src, self.src, self.mod)
        self.assertEqual(old.read_text(), '<Sprites/>')

    def test_validate_both_portrait_banks_before_replacing_either(self):
        import build_portraits as b
        deep = self.previous('DeepSeekChan', 'Portraits')
        theo = self.previous('ClaudeChan', 'Portraits')
        with patch.multiple(b, CHAR={}, MIRROR={}), patch.object(b, 'xml_blocks', side_effect=['new', ValueError()]):
            with self.assertRaises(ValueError):
                self.run_tool(b, self.src, self.src, self.mod)
        self.assertEqual(theo.read_text(), '<Sprites/>')
        self.assertEqual(deep.read_text(), '<Sprites/>')

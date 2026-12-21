"""The parts of ingame_test.py that do not need the game: validation, settings edits, backup/restore, compare.
All file work happens in a temporary Saves folder, never the real one."""
import os, sys, json, shutil, tempfile, unittest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'tools'))
import ingame_test as T  # noqa: E402

BINDINGS = {'Talk': ['Q'], 'Dash': ['K'], 'Up': ['W'], 'Confirm': ['J']}
HAVE_MAPS = os.path.isdir(os.path.join(T.RES, 'Content', 'Maps'))


class Validate(unittest.TestCase):
    def test_scenarios_file_is_valid(self):
        _, scen = T.load_scenarios()
        self.assertTrue(scen)
        names = [s['name'] for s in scen]
        self.assertEqual(len(names), len(set(names)), 'scenario names must be unique')

    def test_key_codes(self):
        self.assertEqual(T.key_codes('Up+Dash', BINDINGS), [T.MAC_KEYS['W'], T.MAC_KEYS['K']])
        self.assertEqual(T.key_codes('key:Space', BINDINGS), [49])
        with self.assertRaises(ValueError):
            T.key_codes('Grab', BINDINGS)

    def test_bad_steps(self):
        s = {'name': 'x', 'area': 'Celeste/2-OldSite', 'level': 'end_2',
             'steps': ['jump', 'press Grab', 'shot bad name!', 'wait soon']}
        errs = T.validate(s, BINDINGS)
        self.assertEqual(len(errs), 4, errs)

    def test_no_console_to_file_select(self):
        # `console overworld` reaches the file select, where a key press could load the player's slot 1
        s = {'name': 'x', 'area': 'Celeste/2-OldSite', 'level': 'end_2',
             'steps': ['console overworld', 'console complete 2']}
        errs = T.validate(s, BINDINGS)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn('save slot 1', errs[0])

    def test_all_scenario_files_are_valid(self):
        for f in ('scenarios.toml', 'scenarios_cast.toml', 'scenarios_story.toml'):
            _, scen = T.load_scenarios(os.path.join(HERE, f))
            self.assertTrue(scen, f)
            for sc in scen:
                self.assertEqual([e for e in T.validate(sc, BINDINGS) if 'not in' not in e and 'not bound' not in e
                                  and 'binding' not in e], [], f'{f} {sc["name"]}')

    def test_unknown_area(self):
        self.assertTrue(T.validate({'name': 'x', 'area': 'Celeste/2-Oldsite', 'steps': []}, BINDINGS))

    @unittest.skipUnless(HAVE_MAPS, 'Celeste not installed')
    def test_missing_room(self):
        errs = T.validate({'name': 'x', 'area': 'Celeste/2-OldSite', 'level': 'end_99', 'steps': []}, BINDINGS)
        self.assertTrue(any('end_99' in e for e in errs), errs)
        self.assertEqual(T.validate({'name': 'x', 'area': 'Celeste/2-OldSite', 'level': 'end_2', 'steps': []},
                                    BINDINGS), [])


class RoomMatch(unittest.TestCase):
    SES = 'Area: Celeste/1-ForsakenCity\nSide: A\nLevel: 10z\nMapBin: 1-ForsakenCity\nX: 1\nY: 160\n'

    def test_whole_values(self):
        self.assertTrue(T.in_room(self.SES, '10z', '1-ForsakenCity'))
        self.assertFalse(T.in_room(self.SES, '1', '1-ForsakenCity'))      # "1" is in the text, not the room
        self.assertFalse(T.in_room(self.SES, '0', '1-ForsakenCity'))
        self.assertFalse(T.in_room(self.SES, '10z', '0-Intro'))


class SavesSafety(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saves = os.path.join(self.tmp, 'Saves')
        os.makedirs(self.saves)
        self.old = T.SAVES
        T.SAVES = self.saves
        self.w('modsettings-Everest.celeste', 'DebugModeInEverest: false\nDebugRCPort: 32270\n')
        self.w('modsettings-SkinModHelperPlus.celeste',
               'SelectedPlayerSkin: Default\nExtraXmlList:\n  Other: true\nBackpack: Default\n')
        self.w('0.celeste', '<SaveData>main</SaveData>')
        self.w('1.celeste', '<SaveData>test</SaveData>')
        self.w('settings.celeste', '<Settings/>')
        self.run_dir = os.path.join(self.tmp, 'run')

    def tearDown(self):
        T.SAVES = self.old
        shutil.rmtree(self.tmp)

    def w(self, f, s):
        with open(os.path.join(self.saves, f), 'w') as fh:
            fh.write(s)

    def r(self, f):
        with open(os.path.join(self.saves, f)) as fh:
            return fh.read()

    def test_apply_and_restore(self):
        T.backup(self.run_dir)
        before = {f: self.r(f) for f in os.listdir(self.saves)}
        T.apply_settings({'player_skin': 'DeepSeekChanMaid', 'general_skins': ['ClaudeChanTheo']})
        self.assertIn('DebugModeInEverest: true', self.r('modsettings-Everest.celeste'))
        smh = self.r('modsettings-SkinModHelperPlus.celeste')
        self.assertIn('SelectedPlayerSkin: DeepSeekChanMaid', smh)
        self.assertIn('ExtraXmlList:\n  ClaudeChanTheo: true\nBackpack: Default', smh)
        self.assertEqual(T.debug_port(), 32270)
        # the game would rewrite settings on quit and might touch a slot
        self.w('0.celeste', '<SaveData>overwritten</SaveData>')
        notes = T.restore(self.run_dir)
        self.assertEqual({f: self.r(f) for f in os.listdir(self.saves)}, before)
        self.assertTrue(any('0.celeste' in n for n in notes), notes)

    def test_restore_removes_created_settings(self):
        os.remove(os.path.join(self.saves, 'modsettings-SkinModHelperPlus.celeste'))
        T.backup(self.run_dir)
        T.apply_settings({'player_skin': 'DeepSeekChanMaid'})
        self.assertTrue(os.path.exists(os.path.join(self.saves, 'modsettings-SkinModHelperPlus.celeste')))
        T.restore(self.run_dir)
        self.assertFalse(os.path.exists(os.path.join(self.saves, 'modsettings-SkinModHelperPlus.celeste')))
        self.assertIn('DebugModeInEverest: false', self.r('modsettings-Everest.celeste'))

    def test_backup_covers_slots(self):
        hashes = T.backup(self.run_dir)
        self.assertIn('0.celeste', hashes)
        self.assertIn('1.celeste', hashes)
        self.assertNotIn('settings.celeste', hashes)
        with open(os.path.join(self.run_dir, 'backup', 'hashes.json')) as f:
            self.assertEqual(json.load(f), hashes)


class Compare(unittest.TestCase):
    def test_compare(self):
        tmp = tempfile.mkdtemp()
        try:
            a = Image.new('RGB', (100, 50), (40, 50, 90))
            b = a.copy()
            b.paste((255, 255, 255), (0, 0, 10, 50))  # 10 % of the pixels
            pa, pb = os.path.join(tmp, 'a.png'), os.path.join(tmp, 'b.png')
            a.save(pa)
            b.save(pb)
            ratio, ok = T.compare(pa, pa, os.path.join(tmp, 'd.png'), 0.03)
            self.assertEqual((ratio, ok), (0.0, True))
            a.resize((200, 100)).save(pa)  # Retina capture at 2x still matches
            ratio, ok = T.compare(pa, os.path.join(tmp, 'b.png'), os.path.join(tmp, 'd.png'), 0.03)
            self.assertAlmostEqual(ratio, 0.10, places=2)
            self.assertFalse(ok)
        finally:
            shutil.rmtree(tmp)


if __name__ == '__main__':
    unittest.main()

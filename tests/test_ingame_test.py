"""The parts of ingame_test.py that do not need the game: validation, settings edits, backup/restore, compare.
All file work happens in a temporary Saves folder, never the real one."""
import glob, os, sys, json, shutil, tempfile, unittest
from unittest.mock import patch, Mock, call
from pathlib import Path
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'tools'))
import ingame_test as T  # noqa: E402

BINDINGS = {'Talk': ['Q'], 'Dash': ['K'], 'Up': ['W'], 'Confirm': ['J'], 'MenuDown': ['S']}
HAVE_MAPS = os.path.isdir(os.path.join(T.RES, 'Content', 'Maps'))


class CommandLine(unittest.TestCase):
    def test_duplicate_scenarios_cannot_hide_an_invalid_step(self):
        scen = dict(area='Celeste/1-ForsakenCity', name='same', steps=['wait 1'])
        with patch.object(sys, 'argv', ['test', '--dry-run']), \
                patch.object(T, 'load_scenarios', return_value=({}, [dict(scen, steps=['unknown']), scen])), \
                patch.object(T, 'installed_versions', return_value={}), patch.object(T, 'read_bindings', return_value={}):
            self.assertEqual(T.main(), 1)

    def test_malformed_options_stop_before_a_run_or_restore(self):
        for args in (['--install', '--dry-run'], ['--player-skin', '--dry-run'], ['--scenarios'],
                     ['--restore', 'old', '--dry-run'], ['--install', 'unknown'],
                     ['--full', '--general-skins', ''], ['--full', '--silhouette-skin', 'Default']):
            with self.subTest(args=args), patch.object(sys, 'argv', ['test', *args]), \
                    patch.object(T, 'restore') as restore, patch.object(T, 'load_scenarios') as load, \
                    patch.object(T, 'load_all') as load_all:
                with self.assertRaises(SystemExit):
                    T.main()
                restore.assert_not_called()
                load.assert_not_called()
                load_all.assert_not_called()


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

    def test_scenario_paths_are_single_names(self):
        s = dict(name='x', area='Celeste/2-OldSite', level='end_2', steps=[])
        for change in (dict(name='../outside'), dict(name=''), dict(player_skin='x/../../outside'),
                       dict(steps=['checkpoints 2_a/../../bad']), dict(steps=['shot x Portraits/../../other']),
                       dict(steps=['seek x Checkpoints 1']), dict(steps=['shot x', 'shot x'])):
            with self.subTest(change=change):
                self.assertTrue(T.validate({**s, **change}, BINDINGS))

    def test_invalid_steps_fail_in_validation(self):
        for step in ('', 'wait NaN', 'wait -1', 'wait 100 extra', 'breathe inf', 'press Talk -2',
                     'press Talk 0.1 extra', 'record test -3', 'seek img Portraits/selfie 0',
                     'tp end_2 x y', 'console', 'respawn extra'):
            with self.subTest(step=step):
                sc = dict(name='x', area='Celeste/2-OldSite', steps=[step])
                self.assertTrue(T.validate(sc, BINDINGS))
                self.assertIsInstance(T.expected_art(sc), list)

    def test_implicit_bindings_are_checked_before_play(self):
        for step in ('breathe 30', 'checkpoints 2 2_3'):
            with self.subTest(step=step):
                sc = dict(name='x', area='Celeste/2-OldSite', steps=[step])
                self.assertTrue(T.validate(sc, {}))

    def test_no_console_to_file_select(self):
        # `console overworld` reaches the file select, where a key press could load the player's slot 1
        s = {'name': 'x', 'area': 'Celeste/2-OldSite', 'level': 'end_2',
             'steps': ['console overworld', 'console complete 2']}
        errs = T.validate(s, BINDINGS)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn('save slot 1', errs[0])

    def test_all_scenario_files_are_valid(self):
        files = sorted(glob.glob(os.path.join(HERE, 'scenarios*.toml')))
        self.assertGreaterEqual(len(files), 4)
        for f in files:
            _, scen = T.load_scenarios(f)
            self.assertTrue(scen, f)
            for sc in scen:
                self.assertEqual([e for e in T.validate(sc, BINDINGS) if 'not in' not in e and 'not bound' not in e
                                  and 'binding' not in e], [], f'{f} {sc["name"]}')

    def test_checkpoints_belong_to_the_side(self):
        s = {'name': 'x', 'area': 'Celeste/2-OldSite', 'side': 'B', 'steps': ['checkpoints 2H 2_3']}
        errs = T.validate(s, BINDINGS)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn('2_3', errs[0])

    def test_unknown_area(self):
        self.assertTrue(T.validate({'name': 'x', 'area': 'Celeste/2-Oldsite', 'steps': []}, BINDINGS))

    @unittest.skipUnless(HAVE_MAPS, 'Celeste not installed')
    def test_missing_room(self):
        errs = T.validate({'name': 'x', 'area': 'Celeste/2-OldSite', 'level': 'end_99', 'steps': []}, BINDINGS)
        self.assertTrue(any('end_99' in e for e in errs), errs)
        self.assertEqual(T.validate({'name': 'x', 'area': 'Celeste/2-OldSite', 'level': 'end_2', 'steps': []},
                                    BINDINGS), [])


class Coverage(unittest.TestCase):
    """A full run shows everything the mods ship; a new picture or skin without a scenario fails here."""
    def test_everything_shipped_has_a_scenario(self):
        setup, scen = T.load_all()
        gaps, stale = T.coverage(scen)
        self.assertEqual(gaps, [], 'add a scenario (or a covers entry) for these')
        self.assertEqual(stale, [])
        names = [s['name'] for s in scen]
        self.assertEqual(len(names), len(set(names)), 'scenario names must be unique across the files')
        general = {x[5:] for x in T.shipped() if x.startswith('skin:')} - {
            'DeepSeekChanMaid', 'DeepSeekChanMaid_NB', 'ProxyChanOtherself', 'DeepSeekChanGhost'}
        self.assertEqual(general - set(setup['general_skins']), set(), 'general skins that a full run leaves off')

    def test_gap_is_noticed(self):
        _, scen = T.load_all()
        less = [s for s in scen if s['name'] not in ('cp_2A', 'selfie_oldsite', 'granny_intro')]
        gaps, _ = T.coverage(less)
        for x in ('art:Checkpoints/2_3', 'art:Portraits/selfieFilter', 'sprite:GPTChan/granny'):
            self.assertIn(x, gaps)

    def test_checkpoints_need_their_own_step(self):
        _, stale = T.coverage([{'name': 'x', 'covers': ['art:Checkpoints/*']}])
        self.assertEqual(stale, ['x: art:Checkpoints/*'])


class RoomMatch(unittest.TestCase):
    SES = 'Area: Celeste/1-ForsakenCity\nSide: A\nLevel: 10z\nMapBin: 1-ForsakenCity\nX: 1\nY: 160\n'

    def test_whole_values(self):
        self.assertTrue(T.in_room(self.SES, '10z', '1-ForsakenCity'))
        self.assertFalse(T.in_room(self.SES, '1', '1-ForsakenCity'))      # "1" is in the text, not the room
        self.assertFalse(T.in_room(self.SES, '0', '1-ForsakenCity'))
        self.assertFalse(T.in_room(self.SES, '10z', '0-Intro'))
        self.assertFalse(T.in_room(self.SES.replace('Celeste/', 'Other/'), '10z', '1-ForsakenCity'))

    def test_session_with_quoted_level_and_crlf(self):
        ses = self.SES.replace('10z', "'10z'").replace('\n', '\r\n')
        self.assertTrue(T.in_room(ses, '10z', '1-ForsakenCity'))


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

    def test_isolated_folder_has_no_slots(self):
        d = T.isolated_saves(self.run_dir)
        self.assertEqual(sorted(os.listdir(d)), ['modsettings-Everest.celeste', 'modsettings-SkinModHelperPlus.celeste',
                                                 'settings.celeste'])
        T.apply_settings({'player_skin': 'DeepSeekChanMaid'}, d)
        self.assertIn('DebugModeInEverest: false', self.r('modsettings-Everest.celeste'))   # the real one is untouched
        self.assertFalse(T.is_isolated(os.getpid(), self.run_dir))

    def test_sandbox_copy_does_not_include_link_targets_from_other_mods(self):
        target = Path(self.tmp, 'outside')
        target.write_text('keep out of sandbox')
        Path(self.saves, 'modsettings-Example.celeste').symlink_to(target)
        with self.assertRaises(ValueError):
            T.isolated_saves(self.run_dir)
        self.assertFalse(Path(self.run_dir, 'save', 'Saves', 'modsettings-Example.celeste').exists())

    def test_bindings_do_not_load_a_link_target(self):
        p = Path(self.saves, 'settings.celeste')
        p.rename(Path(self.tmp, 'outside'))
        p.symlink_to(Path(self.tmp, 'outside'))
        with self.assertRaises(ValueError):
            T.read_bindings()

    def test_debug_save(self):
        import xml.etree.ElementTree as ET
        T.write_debug_save(self.saves, {'completed': ['Celeste/4-GoldenRidge'], 'collected': ['Celeste/1-ForsakenCity 3:9']})
        root = ET.parse(os.path.join(self.saves, 'debug.celeste')).getroot()
        areas = root.findall('Areas/AreaStats')
        self.assertEqual([a.get('ID') for a in areas], [str(i) for i in range(10)])
        self.assertEqual([len(a.findall('Modes/AreaModeStats')) for a in areas], [3] * 10)
        self.assertEqual([e.get('Key') for e in areas[1].iter('EntityID')], ['3:9'])
        self.assertEqual([a.get('ID') for a in areas if a.find('Modes/AreaModeStats').get('Completed') == 'true'], ['4'])

    def test_backup_covers_slots(self):
        hashes = T.backup(self.run_dir)
        self.assertIn('0.celeste', hashes)
        self.assertIn('1.celeste', hashes)
        self.assertNotIn('settings.celeste', hashes)
        with open(os.path.join(self.run_dir, 'backup', 'hashes.json')) as f:
            self.assertEqual(json.load(f), hashes)

    def test_isolated_restore_cannot_undo_later_play(self):
        os.unlink(os.path.join(self.saves, T.CHANGED_SETTINGS[1]))
        T.backup(self.run_dir)
        T.isolated_saves(self.run_dir)
        self.w('0.celeste', 'new progress')
        for setting in T.CHANGED_SETTINGS:
            self.w(setting, 'new settings')
        problems = []
        notes = T.restore(self.run_dir, problems)
        self.assertEqual(problems, ['0.celeste'])
        self.assertEqual(self.r('0.celeste'), 'new progress')
        for setting in T.CHANGED_SETTINGS:
            self.assertEqual(self.r(setting), 'new settings')
        self.assertTrue(any('0.celeste' in n for n in notes))

    def test_moving_the_sandbox_cannot_convert_it_to_a_live_restore(self):
        T.backup(self.run_dir)
        T.isolated_saves(self.run_dir)
        os.rename(os.path.join(self.run_dir, 'save'), os.path.join(self.tmp, 'archive'))
        self.w('0.celeste', 'new progress')
        T.restore(self.run_dir)
        self.assertEqual(self.r('0.celeste'), 'new progress')

    def test_repeated_cleanup_does_not_reapply_an_old_backup(self):
        T.backup(self.run_dir)
        self.w('0.celeste', 'during test')
        T.restore(self.run_dir)
        self.w('0.celeste', 'new progress')
        T.restore(self.run_dir)
        self.assertEqual(self.r('0.celeste'), 'new progress')

    def test_do_not_restore_while_the_game_is_running(self):
        with patch.object(sys, 'argv', ['test', '--restore', self.run_dir]), \
                patch.object(T, 'game_pid', return_value=100), patch.object(T, 'restore') as restore:
            with self.assertRaises(SystemExit):
                T.main()
            restore.assert_not_called()

    def test_restore_checks_the_whole_backup_before_touching_anything(self):
        T.backup(self.run_dir)
        d = Path(self.run_dir, 'backup')
        self.w(T.CHANGED_SETTINGS[0], 'current settings')
        self.w('1.celeste', 'current progress')
        (d / '1.celeste').write_text('truncated')
        with self.assertRaises(ValueError):
            T.restore(self.run_dir)
        self.assertEqual(self.r(T.CHANGED_SETTINGS[0]), 'current settings')
        self.assertEqual(self.r('1.celeste'), 'current progress')

    def test_restore_rejects_unrelated_files_in_the_manifest(self):
        T.backup(self.run_dir)
        p = Path(self.tmp, 'mine')
        p.write_text('keep')
        Path(self.run_dir, 'backup/absent.json').write_text('["../mine"]')
        with self.assertRaises(ValueError):
            T.restore(self.run_dir)
        self.assertEqual(p.read_text(), 'keep')

    def test_restore_does_not_write_through_links(self):
        T.backup(self.run_dir)
        p = Path(self.tmp, 'mine')
        p.write_text('keep')
        slot = Path(self.saves, '0.celeste')
        slot.unlink()
        slot.symlink_to(p)
        with self.assertRaises(ValueError):
            T.restore(self.run_dir)
        self.assertEqual(p.read_text(), 'keep')

    def test_refuse_linked_settings_before_a_run(self):
        p = Path(self.saves, T.CHANGED_SETTINGS[0])
        p.unlink()
        p.symlink_to(Path(self.saves, 'settings.celeste'))
        with self.assertRaises(ValueError):
            T.backup(self.run_dir)

    def test_isolation_requires_the_whole_save_path(self):
        run = self.run_dir + ' with spaces'
        entry = 'EVEREST_SAVEPATH=' + os.path.join(run, 'save')
        with patch.object(T.subprocess, 'run') as cmd:
            for text, ok in [(entry, True), (entry + ' USER=test', True), ('OLD_' + entry, False),
                             (entry + '-other', False), (entry + ' copy', False)]:
                with self.subTest(text=text):
                    cmd.return_value.stdout = 'Celeste ' + text + '\n'
                    self.assertEqual(T.is_isolated(123, run), ok)

    def test_restore_never_truncates_a_live_save_on_copy_failure(self):
        T.backup(self.run_dir)
        self.w('1.celeste', 'current progress')
        def failed(src, dst):
            Path(dst).write_text('partial')
            raise OSError('disk full')
        with patch.object(T.shutil, 'copy2', side_effect=failed), self.assertRaises(OSError):
            T.restore(self.run_dir)
        self.assertEqual(self.r(T.CHANGED_SETTINGS[0]), 'DebugModeInEverest: false\nDebugRCPort: 32270\n')
        self.assertEqual(self.r('1.celeste'), 'current progress')


class Launch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = Path(tmp.name)
        self.appid = self.run_dir / 'steam_appid.txt'
        self.enterContext(patch.object(T, 'APPID', str(self.appid)))
        self.enterContext(patch.object(T, 'apply_settings'))
        self.enterContext(patch.object(T, 'debug_port', return_value=1234))
        self.enterContext(patch.object(T, 'wait_rc', return_value=True))
        self.enterContext(patch.object(T, 'game_pid', return_value=123))
        self.quit = self.enterContext(patch.object(T, 'quit_game'))
        self.enterContext(patch.object(T, 'is_isolated', return_value=True))
        self.commands = self.enterContext(patch.object(T.subprocess, 'run'))
        self.commands.return_value.returncode = 0

    def play(self, own=True):
        saves = self.run_dir if own else None
        return T.play([], {'boot_wait': 0}, self.run_dir, saves, {}, set())

    def test_existing_appid_is_untouched_even_when_not_launching(self):
        for own in (True, False):
            with self.subTest(own=own):
                self.appid.write_text('mine\n')
                self.play(own)
                self.assertEqual(self.appid.read_text(), 'mine\n')

    def test_failure_before_a_verified_launch_cannot_quit_another_game(self):
        with patch.object(T, 'apply_settings', side_effect=OSError), self.assertRaises(OSError):
            self.play()
        self.quit.assert_not_called()
        with patch.object(T, 'is_isolated', return_value=False), self.assertRaises(RuntimeError):
            self.play()
        self.quit.assert_not_called()

    def test_dont_follow_an_appid_symlink(self):
        user_file = self.run_dir / 'user-file'
        user_file.write_text('mine')
        self.appid.symlink_to(user_file)
        self.play()
        self.assertEqual(user_file.read_text(), 'mine')
        self.assertTrue(self.appid.is_symlink())

    def test_cleanup_only_removes_the_file_it_created(self):
        self.play()
        self.assertFalse(self.appid.exists())
        def replace(*args):
            self.appid.unlink()
            self.appid.write_text('new')
            return True
        with patch.object(T, 'wait_rc', side_effect=replace):
            self.play()
        self.assertEqual(self.appid.read_text(), 'new')


class Shutdown(unittest.TestCase):
    def test_do_not_signal_a_stale_pid(self):
        with patch.object(T.subprocess, 'run') as command, patch.object(T, 'game_pid', return_value=4321), \
                patch.object(T.time, 'sleep'), patch.object(T, 'rc') as rc:
            T.quit_game(1234, 123)
            command.assert_not_called()
            rc.assert_not_called()

    def test_recheck_before_forced_kill(self):
        with patch.object(T.subprocess, 'run') as command, patch.object(T, 'game_pid', side_effect=[1234, 4321]), \
                patch.object(T.time, 'sleep'):
            T.quit_game(1234)
            command.assert_called_once_with(['kill', '-TERM', '1234'])


class Inputs(unittest.TestCase):
    def setUp(self):
        self.quartz = Mock()
        self.enterContext(patch.dict(sys.modules, Quartz=self.quartz))
        self.front = self.enterContext(patch.object(T, 'front_pid', return_value=123))
        self.game = self.enterContext(patch.object(T, 'game_pid', return_value=123))
        self.sleep = self.enterContext(patch.object(T.time, 'sleep'))

    def test_missing_pids_do_not_allow_keys(self):
        self.front.return_value = self.game.return_value = None
        with self.assertRaises(RuntimeError):
            T.press([1], 0.1)
        self.quartz.CGEventPost.assert_not_called()

    def test_interrupted_press_releases_all_keys(self):
        self.sleep.side_effect = [None, None, KeyboardInterrupt(), None, None]
        with self.assertRaises(KeyboardInterrupt):
            T.press([1, 2], 1.0)
        self.assertEqual(self.quartz.CGEventCreateKeyboardEvent.call_args_list,
                         [call(None, 1, True), call(None, 2, True), call(None, 2, False), call(None, 1, False)])

    def test_lost_focus_during_a_combo_only_releases_held_keys(self):
        self.front.side_effect = [123, 456]
        with self.assertRaises(RuntimeError):
            T.key_event([1, 2], True)
        self.assertEqual(self.quartz.CGEventCreateKeyboardEvent.call_args_list,
                         [call(None, 1, True), call(None, 1, False)])


class Scenarios(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = tmp.name
        self.enterContext(patch.object(T.time, 'sleep'))
        self.enterContext(patch.object(T, 'game_pid', return_value=123))
        self.enterContext(patch.object(T, 'front_pid', return_value=123))
        self.enterContext(patch.object(T, 'focus'))
        self.enterContext(patch.object(T, 'rc', return_value=RoomMatch.SES))
        self.keys = self.enterContext(patch.object(T, 'key_event'))
        self.record = self.enterContext(patch.object(T, 'record'))
        self.shot = self.enterContext(patch.object(T, 'screenshot'))
        self.enterContext(patch.object(T, 'GOLDEN', os.path.join(tmp.name, 'golden')))

    def scenario(self, steps, *, side='A', update=False):
        sc = dict(area='Celeste/1-ForsakenCity', side=side, level='10z', name='example', steps=steps)
        return T.run_scenario(sc, 123, 1234, BINDINGS, self.run_dir, update)

    def test_crash_releases_holds_and_stops_recording(self):
        self.shot.side_effect = RuntimeError('capture failed')
        proc = self.record.return_value
        proc.poll.return_value = None
        with self.assertRaises(RuntimeError):
            self.scenario(['down Up', 'record demo 30', 'shot hello'])
        self.assertEqual(self.keys.call_args_list[-1].args[:2], ([T.MAC_KEYS['W']], False))
        proc.terminate.assert_called_once()
        proc.wait.assert_called()

    def test_wrong_side_never_sends_input_even_after_timeout(self):
        with patch.object(T.time, 'time', side_effect=[0, 1, 42]):
            res = self.scenario(['down Up', 'shot hello'], side='B')
        self.keys.assert_not_called()
        self.shot.assert_not_called()
        self.assertTrue(res['problems'])

    def test_wrong_picture_cannot_replace_a_golden(self):
        golden = Path(T.GOLDEN, 'example', 'test.png')
        golden.parent.mkdir(parents=True)
        golden.write_text('original')
        self.shot.side_effect = lambda pid, p, crop: Path(p).write_text('new')
        with patch('find_art.check', return_value=('no match', 'unexpected picture')):
            res = self.scenario(['shot test Portraits/selfie'], update=True)
        self.assertTrue(res['problems'])
        self.assertEqual(golden.read_text(), 'original')
        with patch('find_art.check', return_value=('match', None)):
            self.scenario(['shot test Portraits/selfie'], update=True)
        self.assertEqual(golden.read_text(), 'new')

    def test_linked_golden_folder_cannot_redirect_writes(self):
        target = Path(self.run_dir, 'other')
        target.mkdir()
        Path(T.GOLDEN).mkdir()
        Path(T.GOLDEN, 'example').symlink_to(target)
        self.shot.side_effect = lambda pid, p, crop: Path(p).write_text('new')
        with self.assertRaises(ValueError):
            self.scenario(['shot test'], update=True)
        self.assertFalse((target / 'test.png').exists())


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

"""Exercise the in-game runner's installer on synthetic mod folders."""
import sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import ingame_test as T  # noqa: E402


def manifest(name, ver='1.2.3'):
    return f'- Name: {name}\n  Version: {ver}\n'


def archive(path, text):
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('everest.yaml', text)
    return path


class Install(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dist = self.root / 'dist'
        self.dist.mkdir()
        self.mods = self.root / 'game/Mods'
        self.mods.mkdir(parents=True)
        self.enterContext(patch.multiple(T, ROOT=str(self.root), MODS=str(self.mods)))
        self.commands = self.enterContext(patch.object(T.subprocess, 'run'))
        for attr, name in zip(('MOD', 'MOD_NAMES', 'MOD_STORY'), T.OUR_MODS):
            folder = self.root / attr
            folder.mkdir()
            self.enterContext(patch.object(T, attr, str(folder)))
            (folder / 'everest.yaml').write_text(manifest(name))
            archive(self.dist / (name + '-1.2.3.zip'), manifest(name))

    def test_comments_and_bundled_manifests_are_not_ours_to_replace(self):
        name = T.OUR_MODS[0]
        unrelated = [
            archive(self.mods / 'other.zip', f'# Name: {name}\n' + manifest('Other')),
            archive(self.mods / 'bundle.zip', manifest(name) + manifest('Other')),
        ]
        T.install('zip')
        for path in unrelated:
            self.assertTrue(path.exists(), path)

    def test_bad_manifest_in_an_unrelated_zip_does_not_break_discovery(self):
        archive(self.mods / 'unrelated.zip', b'\xff')
        archive(self.mods / 'mine.zip', manifest(T.OUR_MODS[0]))
        self.assertEqual(T.installed_versions(), {T.OUR_MODS[0]: [('mine.zip', '1.2.3')]})

    def test_unrecognized_destination_is_not_replaced(self):
        target = self.mods / (T.OUR_MODS[-1] + '-1.2.3.zip')
        target.write_text('unrelated data')
        old = archive(self.mods / 'original.zip', manifest(T.OUR_MODS[0]))
        with self.assertRaises(RuntimeError):
            T.install('zip')
        self.assertEqual(target.read_text(), 'unrelated data')
        self.assertTrue(old.is_file())

    def test_no_copy_through_a_linked_target(self):
        other = self.root / 'user-file'
        other.write_text('mine')
        target = self.mods / (T.OUR_MODS[-1] + '-1.2.3.zip')
        target.symlink_to(other)
        with self.assertRaises(RuntimeError):
            T.install('zip')
        self.assertEqual(other.read_text(), 'mine')

    def test_missing_build_leaves_originals_installed(self):
        old = archive(self.mods / 'old.zip', manifest(T.OUR_MODS[0], '1.0.0'))
        (self.dist / (T.OUR_MODS[-1] + '-1.2.3.zip')).unlink()
        with self.assertRaises(OSError):
            T.install('zip')
        self.assertEqual(list(self.mods.iterdir()), [old])

    def test_blacklisted_new_zip_rolls_back_the_whole_update(self):
        old = archive(self.mods / 'old.zip', manifest(T.OUR_MODS[-1], '1.0.0'))
        bl = self.mods / 'blacklist.txt'
        bl.write_text(T.OUR_MODS[-1] + '-1.2.3.zip\n')
        with self.assertRaises(RuntimeError):
            T.install('zip')
        self.assertEqual(set(self.mods.iterdir()), {old, bl})
        self.assertEqual(T.installed_versions(), {T.OUR_MODS[-1]: [('old.zip', '1.0.0')]})

    def test_successful_update_replaces_previous_and_renamed_copies(self):
        archive(self.mods / 'old.zip', manifest(T.OUR_MODS[0], '1.0.0'))
        archive(self.mods / (T.OUR_MODS[0] + '-1.2.3.zip'), manifest(T.OUR_MODS[0]))
        T.install('zip')
        self.assertEqual(set(self.mods.iterdir()), {self.mods / f.name for f in self.dist.iterdir()})
        self.assertEqual(set(T.installed_versions()), set(T.OUR_MODS))

    def test_failure_after_disabling_dev_restores_it(self):
        (self.mods / (T.OUR_MODS[0] + '_dev')).mkdir()
        with patch.object(T, 'install_zips', side_effect=OSError), self.assertRaises(OSError):
            T.install('zip')
        sync = str(self.root / 'tools/dev_sync.sh')
        self.assertEqual([c.args[0] for c in self.commands.call_args_list][-2:], [[sync, 'off'], [sync]])

    def test_failed_save_backup_stops_before_mod_install(self):
        sc = dict(name='test', area='Celeste/1-ForsakenCity', steps=[])
        with patch.object(sys, 'argv', ['test', '--install', 'zip']), \
                patch.object(T, 'load_scenarios', return_value=({}, [sc])), \
                patch.object(T, 'game_pid', return_value=None), patch.object(T, 'read_bindings', return_value={}), \
                patch.object(T, 'install') as install, patch.object(T, 'backup', side_effect=OSError), \
                self.assertRaises(OSError):
            T.main()
        install.assert_not_called()

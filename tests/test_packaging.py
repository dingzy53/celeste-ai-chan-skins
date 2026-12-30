"""Run the packaging scripts on tiny working trees, with no remote or game."""
import os, shutil, subprocess, tempfile, unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'tools'


class Scripts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'test project'
        (self.root / 'tools').mkdir(parents=True)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.env = dict(os.environ, HOME=str(self.base), TMPDIR=str(self.base),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'])
        for d, name in [('mod', 'Skin'), ('mod_names', 'Names'), ('mod_story', 'Art')]:
            (self.root / d).mkdir()
            (self.root / d / 'everest.yaml').write_text(f'- Name: {name}\n  Version: 1.2.3\n')

    def stub(self, name, body):
        cmd = self.bin / name
        cmd.write_text('#!/bin/sh\nset -e\n' + body + '\n')
        cmd.chmod(0o755)

    def script(self, name, *args):
        shutil.copy(TOOLS / name, self.root / 'tools')
        for helper in TOOLS.glob('*.py'):
            shutil.copy(helper, self.root / 'tools')
        return subprocess.run(['sh', 'tools/' + name, *args], cwd=self.root,
                              env=self.env, capture_output=True, text=True, timeout=20)


class PublicCopy(Scripts):
    def setUp(self):
        super().setUp()
        self.public = self.base / 'public'
        # Simulate local Git metadata only. No commits, pushes or config changes.
        self.stub('git', r"""
case "$1" in
  ls-files)
    if [ -d .git ]; then printf 'stale.txt\0'; exit 0; fi
    case "$*" in *-z*) find -L mod* docs -type f -print0;; *) find -L mod* docs -type f;; esac;;
  init|config|add|-c|-C) ;;
  *) exit 1;;
esac""")
        self.kit = Path('docs/sprite_kit/cleanup')
        (self.root / self.kit).mkdir(parents=True)

    def test_plans_are_public_but_local_run_state_is_private(self):
        state = self.kit / 'nanobanana_state.json'
        plan = self.kit / 'plan.json'
        (self.root / state).write_text('private fixture')
        (self.root / plan).write_text('{}')
        res = self.script('make_public_repo.sh', self.public)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((self.public / plan).exists())
        self.assertFalse((self.public / state).exists())

    def test_never_publish_a_link_target(self):
        source = self.base / 'untracked.txt'
        source.write_text('not part of the project')
        (self.root / 'docs/link').symlink_to(source)
        res = self.script('make_public_repo.sh', self.public)
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse((self.public / 'docs/link').exists())

    def test_copy_names_verbatim_and_archive_mixed_case_images(self):
        name = self.kit / '练习\nnotes.txt'
        image = self.kit / 'Guide.PNG'
        for path in (name, image):
            (self.root / path).write_text('example')
        archive = self.base / 'archive'
        res = self.script('make_public_repo.sh', self.public, archive)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual((self.public / name).read_text(), 'example')
        self.assertFalse((self.public / image).exists())
        self.assertTrue((archive / image).exists())

    def test_cannot_archive_into_the_public_folder(self):
        (self.root / self.kit / 'guide.png').write_text('private fixture')
        res = self.script('make_public_repo.sh', self.public, self.public / 'old')
        self.assertNotEqual(res.returncode, 0)

    def test_sync_removes_only_obsolete_tracked_files(self):
        (self.public / '.git').mkdir(parents=True)
        (self.public / 'stale.txt').touch()
        ignored = self.public / 'build' / 'unsaved.txt'
        ignored.parent.mkdir()
        ignored.write_text('mine')
        res = self.script('make_public_repo.sh', '--sync', self.public)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((self.public / 'stale.txt').exists())
        self.assertEqual(ignored.read_text(), 'mine')

    def test_sync_rejects_a_collision_with_an_ignored_file(self):
        (self.public / '.git').mkdir(parents=True)
        (self.public / 'mod').mkdir()
        ignored = self.public / 'mod' / 'everest.yaml'
        ignored.write_text('mine')
        res = self.script('make_public_repo.sh', '--sync', self.public)
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(ignored.read_text(), 'mine')

    def test_sync_stops_if_status_fails(self):
        (self.public / '.git').mkdir(parents=True)
        self.stub('git', 'if [ "$1" = -C ]; then exit 1; fi\nfind mod -type f -print0')
        res = self.script('make_public_repo.sh', '--sync', self.public)
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse((self.public / 'mod').exists())


class Backup(Scripts):
    def setUp(self):
        super().setUp()
        self.pushes = self.base / 'would-push'
        self.env.update(FETCH='file:///tmp/example', PUSH='file:///tmp/example')
        self.stub('git', r"""
case "$1" in
  remote)
    case "$*" in *--push*) printf '%s\n' "$PUSH";; *) echo "$FETCH";; esac;;
  push) echo "$*" >> "$HOME/would-push";;
  add|ls-tree|rev-parse) ;;
  write-tree|commit-tree) echo dummy;;
  *) exit 1;;
esac""")

    def test_refuse_github_before_the_first_push(self):
        for url in ('git@github.com:example/project.git', 'https://GITHUB.COM/example/project',
                    'ssh://git@ssh.github.com:443/example/project.git'):
            with self.subTest(url=url):
                self.env['PUSH'] = url
                res = self.script('backup_local.sh')
                self.assertFalse(self.pushes.exists())
                self.assertNotEqual(res.returncode, 0)

    def test_do_not_use_the_fetch_url_for_the_snapshot(self):
        self.env['FETCH'] = 'https://github.com/example/project'
        res = self.script('backup_local.sh')
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn('push --force ' + self.env['PUSH'] + ' ', self.pushes.read_text())
        self.assertNotIn('github.com', self.pushes.read_text())

    def test_failed_copy_cannot_replace_a_snapshot(self):
        self.stub('cp', 'exit 1')
        res = self.script('backup_local.sh')
        self.assertNotEqual(res.returncode, 0)
        if self.pushes.exists():
            self.assertNotIn('--force', self.pushes.read_text())

    def test_preserve_nested_repositories_with_newlines_in_the_path(self):
        nested = self.root / 'src' / 'new\nline' / '.git'
        nested.mkdir(parents=True)
        res = self.script('backup_local.sh')
        self.assertEqual(res.returncode, 0, res.stderr)


class Release(Scripts):
    def test_package_name_cannot_write_outside_dist(self):
        outside = self.root / 'Skin-1.2.3.zip'
        outside.write_text('mine')
        (self.root / 'mod/everest.yaml').write_text('- Name: ../Skin\n  Version: 1.2.3\n')
        res = self.script('build_release.sh')
        self.assertEqual(outside.read_bytes(), b'mine')
        self.assertNotEqual(res.returncode, 0)

    def test_package_does_not_follow_external_links(self):
        other = self.base / 'local'
        other.write_text('private')
        (self.root / 'mod/Dialog').symlink_to(other)
        res = self.script('build_release.sh')
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse(list((self.root / 'dist').glob('*.zip')))

    def test_dist_link_cannot_replace_an_unrelated_zip(self):
        (self.root / 'dist').symlink_to(self.base)
        old = self.base / 'Skin-1.2.3.zip'
        old.write_text('mine')
        res = self.script('build_release.sh')
        self.assertEqual(old.read_bytes(), b'mine')
        self.assertNotEqual(res.returncode, 0)

    def test_require_all_three_distinct_mods(self):
        last = self.root / 'mod_story/everest.yaml'
        last.unlink()
        res = self.script('build_release.sh')
        self.assertNotEqual(res.returncode, 0)
        shutil.copy(self.root / 'mod/everest.yaml', last)
        self.assertNotEqual(self.script('build_release.sh').returncode, 0)

    def test_failed_build_keeps_previous_archives(self):
        dist = self.root / 'dist'
        dist.mkdir()
        old = dist / 'Skin-1.2.3.zip'
        old.write_text('previous good archive')
        self.stub('zip', 'exit 1')
        res = self.script('build_release.sh')
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(old.read_text(), 'previous good archive')

    def test_output_paths_install_directly(self):
        import zipfile
        (self.root / 'mod/.DS_Store').touch()
        res = self.script('build_release.sh')
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(len(res.stdout.splitlines()), 3)
        for name in res.stdout.splitlines():
            with zipfile.ZipFile(self.root / name) as z:
                self.assertEqual(z.namelist(), ['everest.yaml'])


class DevSync(Scripts):
    def setUp(self):
        super().setUp()
        self.game = self.base / 'game'
        self.env['CELESTE'] = str(self.game)
        self.mods = self.game / 'Mods'
        self.mods.mkdir(parents=True)

    def test_dev_off_cannot_remove_an_unrelated_folder(self):
        foreign = self.mods / 'Skin_dev'
        foreign.mkdir()
        (foreign / 'notes').write_text('mine')
        res = self.script('dev_sync.sh', 'off')
        self.assertNotEqual(res.returncode, 0)
        self.assertTrue((foreign / 'notes').is_file())

    def test_check_all_manifests_before_removing_dev_directories(self):
        outside = self.game / 'Other_dev'
        outside.mkdir()
        (self.root / 'mod_story/everest.yaml').write_text('- Name: ../Other\n')
        good = self.mods / 'Skin_dev'
        shutil.copytree(self.root / 'mod', good)
        res = self.script('dev_sync.sh', 'off')
        self.assertTrue(outside.exists())
        self.assertTrue(good.exists())
        self.assertNotEqual(res.returncode, 0)

    @unittest.skipUnless(shutil.which('rsync'), 'needs rsync')
    def test_sync_does_not_follow_a_dev_link(self):
        other = self.game / 'other'
        other.mkdir()
        (other / 'notes').write_text('mine')
        (self.mods / 'Skin_dev').symlink_to(other)
        res = self.script('dev_sync.sh')
        self.assertTrue((other / 'notes').exists())
        self.assertNotEqual(res.returncode, 0)

    def test_uninstall_never_writes_to_a_preexisting_temp_path(self):
        outside = self.game / 'notes'
        outside.write_text('mine')
        (self.mods / 'blacklist.txt.tmp').symlink_to(outside)
        (self.mods / 'blacklist.txt').write_text('Other.zip\n')
        res = self.script('dev_sync.sh', 'off')
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(outside.read_text(), 'mine')
        self.assertFalse((self.mods / 'blacklist.txt').is_symlink())

    def test_refuse_linked_blacklist_or_state(self):
        path = self.mods / 'blacklist.txt'
        path.symlink_to(self.game / 'user-file')
        res = self.script('dev_sync.sh', 'off')
        self.assertNotEqual(res.returncode, 0)

    @unittest.skipUnless(shutil.which('rsync'), 'needs rsync')
    def test_dev_sync_preserves_user_blacklist_entries(self):
        import zipfile
        for name in ('-mine.zip', 'already.zip'):
            with zipfile.ZipFile(self.mods / name, 'w') as z:
                z.write(self.root / 'mod/everest.yaml', 'everest.yaml')
        black = self.mods / 'blacklist.txt'
        black.write_bytes(b'Other.zip\r\nalready.zip\r\n')
        for _ in range(2):
            res = self.script('dev_sync.sh')
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(black.read_text().splitlines(), ['Other.zip', 'already.zip', '-mine.zip'])
        self.assertEqual(self.script('dev_sync.sh', 'off').returncode, 0)
        self.assertEqual(black.read_text().splitlines(), ['Other.zip', 'already.zip'])
        self.assertFalse((self.mods / 'Skin_dev').exists())

    @unittest.skipUnless(shutil.which('rsync'), 'needs rsync')
    def test_dev_sync_does_not_disable_bundled_mods(self):
        import zipfile
        with zipfile.ZipFile(self.mods / 'collection.zip', 'w') as z:
            z.writestr('everest.yaml', '- Name: Skin\n  Version: 1.0.0\n- Name: Other\n  Version: 1.0.0\n')
        res = self.script('dev_sync.sh')
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse((self.mods / 'blacklist.txt').exists())


class Offline(Scripts):
    def setUp(self):
        super().setUp()
        self.stub('test python', 'printf "%s\\n" "$2" >> invoked')
        self.env['PYTHON'] = str(self.bin / 'test python')

    def test_fetch_with_an_interpreter_path_containing_spaces(self):
        game = self.base / 'sample game'
        graphics = game / 'Content' / 'Graphics'
        graphics.mkdir(parents=True)
        for name in ('Sprites', 'Portraits', 'CompleteScreens'):
            (graphics / (name + '.xml')).touch()
        (game / 'Content' / 'Dialog').mkdir()
        (game / 'Content' / 'Dialog' / 'english.txt').touch()
        p = self.script('fetch_vanilla.sh', str(game))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('tools/unpack_atlas.py', (self.root / 'invoked').read_text())

    def test_render_with_an_interpreter_path_containing_spaces(self):
        (self.root / 'vanilla').mkdir()
        (self.root / 'vanilla' / 'Portraits.xml').touch()
        (self.root / 'tests').mkdir()
        (self.root / 'tests' / 'test_dummy.py').touch()
        p = self.script('test_offline.sh', '--render')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('tools/render_anims.py', (self.root / 'invoked').read_text())


class FullRebuild(Scripts):
    def setUp(self):
        super().setUp()
        for name in ('vanilla/characters/player', 'vanilla/Sprites.xml', 'vanilla/Portraits.xml',
                     'vanilla/dialog', 'vanilla/gameplay/cutscenes/payphone', 'portrait_kit/sheets',
                     'portrait_kit/sprites/results', 'portrait_kit/sprites/boss_results',
                     'portrait_kit/sprites/theo_dress', 'portrait_kit/cast/sheets', 'portrait_kit/cast/sprites',
                     'portrait_kit/rice/sheets', 'ref/mom/silhouette_shh.png',
                     'tools/nano_banana/jobs/nano-banana-npc-rest/results',
                     'tools/nano_banana/jobs/nano-banana-refill/results'):
            (self.root / name).mkdir(parents=True)
        self.env['PYTHON'] = str(self.bin / 'build')
        (self.root / 'docs' / 'npc_sprite_kit').mkdir(parents=True)
        for name in ('gpt', 'gemini', 'gemini_boss'):
            p = self.root / 'docs' / 'npc_sprite_kit' / f'plan_{name}.json'
            p.write_text('{"sheets":[{"sheet":"missing"}]}')

    def test_full_rebuild_fails_if_characters_were_skipped(self):
        import sys
        self.env['REAL_PYTHON'] = sys.executable
        self.stub('build', 'if [ "$2" = tools/build_npc_sprites.py ]; then exec "$REAL_PYTHON" "$@"; fi')
        p = self.script('rebuild_all.sh')
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn('missing', (self.root / 'build' / 'rebuild' / 'npc.log').read_text())
        # Running a single character job still allows partial sets.
        p = subprocess.run([sys.executable, '-I', 'tools/build_npc_sprites.py', 'vanilla', 'mod', 'sheets'],
                           cwd=self.root, env=self.env, text=True, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('skipped', p.stdout)

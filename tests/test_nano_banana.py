"""Exercise the local job files and native launcher without a browser, GUI or service."""
import json, os, shutil, subprocess, tempfile, unittest
from pathlib import Path

NANO = Path(__file__).resolve().parents[1] / 'tools' / 'nano_banana'


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'runner'
        self.bin = self.root / 'bin'
        self.bin.mkdir(parents=True)
        self.env = dict(os.environ, HOME=str(self.base), TMPDIR=str(self.base),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'])

    def stub(self, name, body):
        p = self.bin / name
        p.write_text('#!/bin/sh\nset -e\n' + body + '\n')
        p.chmod(0o755)


class Build(Fixture):
    def test_failed_compile_cannot_report_success_from_stale_binary(self):
        shutil.copy(NANO / 'bin' / 'build.sh', self.bin)
        self.stub('swiftc', 'echo "compile failed"; exit 1')
        self.stub('cuaa', 'touch ran-old-helper')
        p = subprocess.run(['sh', 'bin/build.sh'], env=self.env, cwd=self.root, capture_output=True, timeout=5)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse((self.bin / 'ran-old-helper').exists())

    def test_success_installs_the_compiled_helper(self):
        shutil.copy(NANO / 'bin' / 'build.sh', self.bin)
        self.stub('swiftc', 'printf "#!/bin/sh\\nexit 0\\n" > "$4"; chmod +x "$4"')
        p = subprocess.run(['sh', 'bin/build.sh'], env=self.env, cwd=self.root, capture_output=True, timeout=5)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(os.access(self.bin / 'cuaa', os.X_OK))


@unittest.skipUnless(shutil.which('node'), 'Node.js not installed')
class Runner(Fixture):
    def setUp(self):
        super().setUp()
        self.node = shutil.which('node')
        self.env['PATH'] = str(self.bin)
        source = (NANO / 'runner.mjs').read_text()
        self.assertIn('from "node:child_process"', source)
        self.runner = self.root / 'runner.mjs'
        self.runner.write_text(source.replace('from "node:child_process"', 'from "./fake.mjs"'))
        (self.root / 'fake.mjs').write_text('''
import fs from "node:fs";
export function spawnSync(cmd, args) {
  const action = cmd.endsWith("/cuaa") ? args[0] : cmd;
  fs.appendFileSync("calls", action + "\\n");
  const answers = {winbounds: process.env.REVIEW_BOUNDS || "none", frontapp: process.env.REVIEW_FRONT || ""};
  return { stdout: answers[action] || "", status: 0 };
}
''')
        (self.bin / 'cuaa').touch()
        self.job = self.base / 'job'
        self.sheet = self.job / '01_idle'
        self.sheet.mkdir(parents=True)
        (self.sheet / 'prompt.txt').write_text('image 1')
        self.image = self.sheet / '1_ref.png'
        self.image.write_bytes(b'fixture')
        self.state = self.root / 'jobs' / 'job' / 'state.json'
        self.state.parent.mkdir(parents=True)
        self.calls = self.base / 'calls'

    def invoke(self, command, *args):
        return subprocess.run([self.node, "--max-old-space-size=64", self.runner, command, self.job, *args],
                              cwd=self.base, env=self.env, text=True, capture_output=True, timeout=5)

    def test_helper_found_under_spaces_and_unicode(self):
        location = self.base / '临时 test #2'
        self.root.rename(location)
        self.runner = location / 'runner.mjs'
        p = self.invoke('run')
        self.assertIn('window not found', p.stdout)
        self.assertEqual(self.calls.read_text(), 'winbounds\n')

    def test_check_and_status_work_without_native_helper(self):
        (self.bin / 'cuaa').unlink()
        for cmd in ('check', 'status'):
            with self.subTest(cmd=cmd):
                p = self.invoke(cmd)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertFalse(self.calls.exists())

    def test_bad_run_options_never_expand_to_a_full_run(self):
        for args in [('--only',), ('--only', '--redo'), ('--only', '  '), ('--max', 'bad'),
                     ('--max', '0'), ('--account', 'unknown'), ('--require-idle', '-2'),
                     ('--require-idle',), ('--requre-idle', '60'), ('second-job',)]:
            with self.subTest(args=args):
                self.calls.unlink(missing_ok=True)
                p = self.invoke('run', *args)
                self.assertEqual(p.returncode, 30, p.stdout)
                self.assertFalse(self.calls.exists())
                self.assertFalse(self.state.exists())

    def test_valid_options_still_select_the_sheet(self):
        p = self.invoke('run', '--account', 'plus', '--only', '01', '--max', '2', '--require-idle', '15')
        self.assertEqual(p.returncode, 13, p.stdout)
        self.assertEqual(self.calls.read_text(), 'idle\n')

    def test_invalid_job_or_state_never_resets_or_starts_a_job(self):
        cfg = self.job / 'job.json'
        for p, data in [(cfg, '{invalid'), (cfg, '[]'), (cfg, '{"accounts":["oops"]}'),
                        (self.state, '{invalid'), (self.state, '[]'), (self.state, '{"sheets": []}')]:
            with self.subTest(name=p.name, data=data):
                self.calls.unlink(missing_ok=True)
                self.state.unlink(missing_ok=True)
                cfg.unlink(missing_ok=True)
                p.write_text(data)
                result = self.invoke('run')
                self.assertEqual(result.returncode, 30, result.stdout)
                self.assertFalse(self.calls.exists())
                self.assertEqual(p.read_text(), data)
                self.assertNotIn('{invalid', result.stderr + result.stdout)

    def test_runner_does_not_follow_predictable_temporary_links(self):
        keep = self.base / 'untouched'
        keep.write_text('mine')
        for p in (self.state, self.root / 'run.lock'):
            Path(str(p) + '.tmp').symlink_to(keep)
        result = self.invoke('run', '--require-idle', '900')
        self.assertEqual(result.returncode, 13, result.stdout)
        self.assertEqual(keep.read_text(), 'mine')
        self.assertEqual(json.loads(self.state.read_text())['sheets']['01_idle']['status'], 'pending')
        self.assertEqual(self.state.stat().st_mode & 0o077, 0)

    def probe(self, body):
        source, marker, _ = self.runner.read_text().partition('\nmain().then(')
        self.assertTrue(marker)
        script = self.root / 'probe.mjs'
        script.write_text(source + '\n' + body)
        return subprocess.run([self.node, script], env=self.env, cwd=self.base, timeout=5,
                              text=True, capture_output=True)

    def test_simultaneous_lock_attempt_cannot_replace_a_new_owner(self):
        # Simulate another runner acquiring the lock just after the existence check.
        p = self.probe('''
const target = path.join(HERE, "run.lock");
const previous = readJSON;
readJSON = (file, fallback) => {
  const value = previous(file, fallback);
  if (file === target && !fs.existsSync(file)) fs.writeFileSync(file, JSON.stringify({pid: process.pid, peer: true}));
  return value;
};
const owned = lock();
if (owned) {
  if (lock()) throw Error("claimed twice");
}
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(json.loads((self.root / 'run.lock').read_text())['peer'])

    def test_unlock_on_setup_error(self):
        (self.root / 'logs').write_text('not a directory')
        result = self.invoke('run')
        self.assertEqual(result.returncode, 30)
        self.assertFalse((self.root / 'run.lock').exists())

    def test_stale_lock_cleanup_cannot_remove_a_new_owner(self):
        p = self.probe('''
const target = path.join(HERE, "run.lock");
fs.writeFileSync(target, JSON.stringify({pid: 123}));
process.kill = () => { throw Object.assign(new Error("unused"), {code: "ESRCH"}); };
const previous = readJSON;
let reads = 0, peer = false;
readJSON = (file, fallback) => {
  const value = previous(file, fallback);
  if (file === target && ++reads === 2) {
    try { fs.linkSync(target, target + ".reap"); } catch (e) {
      if (e.code === "EEXIST") return value;
      throw e;
    }
    fs.unlinkSync(target);
    fs.writeFileSync(target, JSON.stringify({pid: process.pid, peer: true}));
    peer = true;
    fs.unlinkSync(target + ".reap");
  }
  return value;
};
const owned = lock();
if (peer && owned) throw Error("replaced peer lock");
if (!peer && !owned) throw Error("did not recover a stale lock");
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        info = json.loads((self.root / 'run.lock').read_text())
        self.assertTrue(info.get('peer') or info.get('at'))
        self.assertFalse((self.root / 'run.lock.reap').exists())

    def test_incomplete_or_ambiguous_sheets_do_not_launch(self):
        for issue in ('duplicate', 'zero', 'empty', 'no images', 'invalid index'):
            with self.subTest(issue=issue):
                self.calls.unlink(missing_ok=True)
                self.state.unlink(missing_ok=True)
                for file in self.sheet.glob('*.png'):
                    file.unlink()
                (self.sheet / 'prompt.txt').write_text('' if issue == 'empty' else 'image 1')
                if issue != 'no images':
                    self.image.write_bytes(b'fixture')
                index = {'duplicate': '01', 'zero': '0', 'invalid index': '90071992547409920'}.get(issue)
                if index:
                    (self.sheet / (index + '_other.png')).touch()
                result = self.invoke('run')
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertFalse(self.calls.exists())

    def test_large_index_is_reported_without_allocating_one_item_per_gap(self):
        self.image.rename(self.sheet / '1000000_ref.png')
        p = self.invoke('check')
        self.assertEqual(p.returncode, 2)
        self.assertIn('999999', p.stdout)
        self.assertLess(len(p.stdout), 1000)

    def test_linked_sheet_or_attachment_cannot_be_sent(self):
        for item in (self.image, self.sheet / 'prompt.txt', self.sheet):
            with self.subTest(name=item.name):
                self.calls.unlink(missing_ok=True)
                self.state.unlink(missing_ok=True)
                original = self.base / 'original'
                item.rename(original)
                item.symlink_to(original, target_is_directory=original.is_dir())
                p = self.invoke('run')
                item.unlink()
                original.rename(item)
                self.assertIn(p.returncode, (2, 30))
                self.assertFalse(self.calls.exists())

    def test_unfinished_or_failed_work_is_not_reported_as_done(self):
        for status in ('failed', 'in_progress'):
            with self.subTest(status=status):
                self.state.write_text(json.dumps({'sheets': {'01_idle': {'status': status}}}))
                result = self.invoke('run')
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertEqual(json.loads(result.stdout.splitlines()[-1])[status], 1)
                self.assertFalse(self.calls.exists())

    def test_only_applies_to_exit_status_too(self):
        other = self.job / '02_other'
        other.mkdir()
        (other / 'prompt.txt').write_text('image 1')
        self.state.write_text(json.dumps({'sheets': {'01_idle': {'status': 'generated'},
                                                     '02_other': {'status': 'failed'}}}))
        result = self.invoke('run', '--only', '01')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.calls.exists())

    def test_missing_job_inputs_and_unmatched_selectors_are_not_success(self):
        for cmd, args in [('run', ['--only', '999']), ('check', []), ('run', [])]:
            with self.subTest(cmd=cmd, args=args):
                if not args and self.sheet.exists():
                    self.sheet.rename(self.base / 'omitted')
                self.assertNotEqual(self.invoke(cmd, *args).returncode, 0)
        self.assertFalse(self.calls.exists())

    def test_lost_focus_blocks_global_inputs_and_screenshots(self):
        self.env['REVIEW_FRONT'] = 'Editor'
        p = self.probe('''
B = {x: 0, y: 0, w: 1440, h: 875};
EVID = HERE;
for (const call of [() => key(36), () => clickF(50, 50), () => cuaa("clip", "fixture"),
                    () => cuaa("pastekey"), () => cuaa("pastetext", "fixture"), () => shot("test")]) {
  try { call(); } catch { continue; }
  throw Error("unguarded input or capture");
}
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(set(self.calls.read_text().splitlines()), {'frontapp'})

    def test_moved_chrome_window_blocks_old_coordinates(self):
        self.env.update(REVIEW_FRONT='Google Chrome', REVIEW_BOUNDS='55 0 1440 875')
        p = self.probe('''
B = {x: 0, y: 0, w: 1440, h: 875};
try { clickF(50, 50); } catch { process.exit(0); }
throw Error("clicked using old window bounds");
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn('click', self.calls.read_text())

    def test_existing_composer_draft_is_never_selected_and_deleted(self):
        self.env.update(REVIEW_FRONT='Google Chrome', REVIEW_BOUNDS='0 0 1440 875')
        p = self.probe('''
globalThis.setTimeout = (resolve) => resolve();
B = bounds();
look = () => ({text: "Chat", items: [{t: "Chat", cx: 500, cy: 600}]});
const keys = [];
key = (code) => keys.push(code);
try { await openFresh("pro", "test"); } catch {}
if (keys.includes(0) || keys.includes(51)) throw Error("deleted an existing draft");
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn('click', self.calls.read_text())

    def download(self, existing=False):
        downloads = self.base / 'Downloads'
        downloads.mkdir()
        (downloads / 'Gemini_Generated_Image_earlier.png').write_bytes(b'earlier')
        if existing:
            (self.base / 'result.png').write_bytes(b'keep')
        p = self.probe('''
globalThis.setTimeout = (resolve) => resolve();
look = () => ({items: [{t: "Save", cx: 1350, cy: 130}]});
let clicks = 0;
clickF = () => {
  if (++clicks === 2) fs.writeFileSync("Downloads/Gemini_Generated_Image_new.png", "fresh");
};
sh = (cmd, args) => {
  if (cmd !== "sips") throw Error("unexpected command");
  fs.copyFileSync(args[3], args[5]);
};
try {
  const ok = await download({id: "test"}, path.resolve("result.png"));
  console.log(ok ? "saved" : "failed");
} catch (e) { console.log("failed"); }
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.strip().splitlines()[-1]

    def test_download_preserves_originals(self):
        self.assertEqual(self.download(), 'saved')
        self.assertEqual((self.base / 'result.png').read_bytes(), b'fresh')
        self.assertEqual(len(list((self.base / 'Downloads').iterdir())), 2)

    def test_competing_result_cannot_be_overwritten(self):
        self.assertEqual(self.download(existing=True), 'failed')
        self.assertEqual((self.base / 'result.png').read_bytes(), b'keep')

    def test_conversion_temps_are_removed_if_pasting_fails(self):
        self.image = self.image.rename(self.sheet / '1_ref.jpg')
        p = self.probe('''
globalThis.setTimeout = (resolve) => resolve();
clickF = () => {};
cuaa = () => "clipfail";
sh = (cmd, args) => fs.copyFileSync(args[3], args[5]);
const job = loadJob("job");
try { await stageAndSend(job.sheets[0], {items: [{t: "Describe your image", cx: 1, cy: 1}]}); } catch {}
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(list(self.base.glob('nbr-*')))

    def test_evidence_cleanup_leaves_unrelated_old_files_alone(self):
        root = self.root / 'evidence'
        previous = root / 'job-2000-01-01T01-01-01'
        previous.mkdir(parents=True)
        screenshot = previous / '0001_test.png'
        screenshot.touch()
        (previous / 'notes.txt').write_text('private')
        old = root / 'saved'
        old.mkdir()
        (old / 'other.png').touch()
        for p in (screenshot, previous, old):
            os.utime(p, (1, 1))
        self.assertEqual(self.invoke('run', '--require-idle', '5').returncode, 13)
        self.assertFalse(screenshot.exists())
        self.assertTrue((old / 'other.png').exists())
        self.assertTrue((previous / 'notes.txt').exists())

    def test_evidence_link_never_cleans_up_an_external_folder(self):
        keep = self.base / 'external'
        keep.mkdir()
        (keep / 'notes.txt').touch()
        os.utime(keep / 'notes.txt', (1, 1))
        (self.root / 'evidence').symlink_to(keep, target_is_directory=True)
        self.invoke('run', '--require-idle', '3')
        self.assertEqual([p.name for p in keep.iterdir()], ['notes.txt'])

    def test_daily_log_does_not_follow_an_existing_link(self):
        from datetime import datetime, timezone
        keep = self.base / 'notes'
        keep.write_text('private')
        logs = self.root / 'logs'
        logs.mkdir()
        (logs / f'job-{datetime.now(timezone.utc).date()}.log').symlink_to(keep)
        self.invoke('run', '--require-idle', '3')
        self.assertEqual(keep.read_text(), 'private')


@unittest.skipUnless(shutil.which('bash') and Path('/usr/bin/python3').exists(), 'needs bash and system Python')
class Rolls(Fixture):
    def setUp(self):
        super().setUp()
        self.job = self.base / 'job'
        (self.job / '01_idle').mkdir(parents=True)
        (self.job / '01_idle' / 'prompt.txt').touch()
        self.results = self.job / 'my results'
        self.results.mkdir()
        (self.results / '01_idle.png').touch()
        (self.job / 'job.json').write_text(json.dumps({'results_dir': 'my results'}))
        self.env['ANSWER'] = json.dumps({'exit': 0, 'generated': 1, 'results_dir': str(self.results)})
        self.stub('caffeinate', 'exit 0')
        self.stub('nb', 'case "$*" in *--redo*) echo \'{"exit":2}\' ;; *) echo "$ANSWER" ;; esac')
        shutil.copy(self.bin / 'nb', self.root)
        shutil.copy(NANO / 'nb-rolls', self.root)

    def rolls(self, count):
        return subprocess.run(['bash', 'nb-rolls', self.job, count], cwd=self.root, text=True,
                              capture_output=True, env=self.env, timeout=5)

    def test_rolls_count_custom_results_directory(self):
        p = self.rolls('2')
        self.assertEqual(p.returncode, 2, p.stdout)
        (self.results / '01_idle_v2.png').touch()
        self.assertEqual(self.rolls('2').returncode, 0)

    def test_rolls_rejects_bad_counts_and_unreadable_progress(self):
        for count in ('bad', '-1', '0'):
            self.assertNotEqual(self.rolls(count).returncode, 0, count)
        state = self.root / 'jobs' / 'job' / 'state.json'
        state.parent.mkdir(parents=True)
        state.write_text('broken')
        self.assertNotEqual(self.rolls('2').returncode, 0)

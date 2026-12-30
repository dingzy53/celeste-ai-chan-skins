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

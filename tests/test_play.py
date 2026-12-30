"""Exercise the manual key helper with fake macOS APIs."""
import runpy, subprocess, sys, time, unittest
from pathlib import Path
from unittest.mock import Mock, patch, call

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/play.py'


class ManualPlay(unittest.TestCase):
    def setUp(self):
        self.quartz, self.appkit = Mock(), Mock()
        self.enterContext(patch.dict(sys.modules, Quartz=self.quartz, AppKit=self.appkit))
        self.cmd = self.enterContext(patch.object(subprocess, 'run'))
        self.sleep = self.enterContext(patch.object(time, 'sleep'))
        self.app = self.appkit.NSWorkspace.sharedWorkspace().frontmostApplication()
        self.app.processIdentifier.return_value = 123

    def play(self, pid, *seq):
        with patch.object(sys, 'argv', [str(SCRIPT), pid, 'sample', *seq]):
            runpy.run_path(str(SCRIPT), run_name='__main__')

    def test_validate_pid_before_scripting(self):
        with self.assertRaises(SystemExit):
            self.play('not-a-pid', 'key:space')
        self.cmd.assert_not_called()

    def test_refuse_unfocused_capture_and_input(self):
        self.app.processIdentifier.return_value = 456
        with self.assertRaises(SystemExit):
            self.play('123', 'shot', 'key:space')
        self.quartz.CGEventPost.assert_not_called()
        self.assertFalse(any(c.args[0][0] == 'screencapture' for c in self.cmd.call_args_list))

    def test_release_keys_on_interrupt(self):
        self.sleep.side_effect = [None, None, KeyboardInterrupt()]
        with self.assertRaises(KeyboardInterrupt):
            self.play('123', 'key:space')
        self.assertEqual(self.quartz.CGEventCreateKeyboardEvent.call_args_list,
                         [call(None, 49, True), call(None, 49, False)])

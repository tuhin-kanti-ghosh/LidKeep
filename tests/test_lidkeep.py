import os
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch
import lidkeep


class Tests(unittest.TestCase):
    def test_linux(self):
        args = lidkeep.command_for('Linux', ['job', 'two words', '--verbose'])
        self.assertIn('--what=handle-lid-switch:sleep', args)
        self.assertEqual(args[-4:], ['--', 'job', 'two words', '--verbose'])

    def test_mac(self):
        self.assertEqual(lidkeep.command_for('Darwin', ['job']), ['/usr/bin/caffeinate', '-i', 'job'])

    def test_unknown(self):
        with self.assertRaises(OSError):
            lidkeep.command_for('unknown', [])

    def test_windows_cleanup_after_failure(self):
        state = Mock(return_value=1)
        with patch('platform.system', return_value='Windows'), patch(
                'ctypes.WinDLL', create=True) as dll, patch('subprocess.call', side_effect=OSError):
            dll.return_value.SetThreadExecutionState = state
            with self.assertRaises(OSError):
                lidkeep.run(['missing'])
            self.assertEqual([c.args[0] for c in state.call_args_list], [0x80000001, 0x80000000])

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Linux integration')
    def test_session_and_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / 'systemd-inhibit'
            stub.write_text('#!/bin/sh\nwhile [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n')
            stub.chmod(0o700)
            env = dict(os.environ, PATH=tmp + ':' + os.environ['PATH'])
            app = [sys.executable, lidkeep.__file__]
            result = subprocess.run(app + ['_session'], env=env, input='', text=True, capture_output=True, timeout=5)
            self.assertEqual(result.stdout, 'READY\n')
            self.assertEqual(result.returncode, 0)
            self.assertEqual(subprocess.call(app + ['--', sys.executable, '-c', 'exit(7)'], env=env), 7)

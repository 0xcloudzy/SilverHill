import os
from pathlib import Path
import sys
import tempfile
import unittest
import select
import subprocess
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import workspace_shell


@unittest.skipUnless(sys.platform == 'linux' and os.geteuid() == 0, 'Real Linux root-owned flock admission')
class ShellAdmission(unittest.TestCase):
    def test_two_separate_transports_third_refused_other_team_and_disconnect_work(self):
        with tempfile.TemporaryDirectory() as directory:
            code = 'import sys,time;from pathlib import Path;sys.path.insert(0,'+repr(str(Path(workspace_shell.__file__).parent))+');import workspace_shell as w;w.PAUSE_ROOT=Path('+repr(directory)+');\nwith w.shell_slot("1",lambda *a,**k:None):\n print("ready",flush=True);time.sleep(30)'
            workers = []
            try:
                for _ in range(2):
                    p = subprocess.Popen([sys.executable, '-I', '-B', '-c', code], stdout=subprocess.PIPE, text=True)
                    workers.append(p)
                    self.assertTrue(select.select([p.stdout], [], [], 5)[0])
                    self.assertEqual(p.stdout.readline().strip(), 'ready')
                with patch.object(workspace_shell, 'PAUSE_ROOT', Path(directory)):
                    with self.assertRaisesRegex(ValueError, 'Two shells'):
                        with workspace_shell.shell_slot('1', lambda *a, **k: None):
                            pass
                    with workspace_shell.shell_slot('2', lambda *a, **k: None):
                        pass
                    workers[0].terminate()
                    workers[0].wait(timeout=3)
                    with workspace_shell.shell_slot('1', lambda *a, **k: None):
                        pass
            finally:
                for p in workers:
                    if p.poll() is None:
                        p.kill()
                    p.wait(timeout=3)
                    p.stdout.close()


if __name__ == '__main__':
    unittest.main()

import tempfile
import unittest
from pathlib import Path
import subprocess
import sys
from hive.volume_lock import volume_lock

class VolumeLockTest(unittest.TestCase):
    def test_cross_process_fencing_and_release(self):
        with tempfile.TemporaryDirectory() as d:
            command=[sys.executable,"-c",
                "import sys; from hive.volume_lock import volume_lock; "
                "c=volume_lock(sys.argv[1]); c.__enter__(); c.__exit__(None,None,None)",d]
            with volume_lock(d):
                with self.assertRaises(RuntimeError):
                    with volume_lock(d):pass
                p=subprocess.run(command,capture_output=True,text=True,timeout=5)
                self.assertNotEqual(p.returncode,0)
                self.assertIn("already locked",p.stderr)
            p=subprocess.run(command,capture_output=True,text=True,timeout=5)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue((Path(d)/".hive-writer.lock").is_file())
    def test_process_exit_releases_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p=subprocess.run([sys.executable,"-c",
                "import os,sys; from hive.volume_lock import volume_lock; "
                "c=volume_lock(sys.argv[1]); c.__enter__(); os._exit(7)",d],timeout=5)
            self.assertEqual(p.returncode,7)
            with volume_lock(d):pass

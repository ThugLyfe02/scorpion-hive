import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hive.core import Inbox

class TestInbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "test.db"
        self.inbox = Inbox(self.path, 2)

    def test_durable_idempotency(self):
        self.assertEqual(self.inbox.propose("1","a","test"),"proposed")
        other = Inbox(self.path,2)
        self.assertEqual(other.propose("1","a","test"),"proposed")
        self.assertEqual(other.status()["proposed"],1)
        with self.assertRaises(ValueError):
            other.propose("1","b","test")

    def test_pause_survives_restart(self):
        self.inbox.pause()
        other = Inbox(self.path,2)
        self.assertTrue(other.status()["paused"])
        with self.assertRaises(ValueError):
            other.propose("1","a","test")

    def test_concurrent_capacity(self):
        def submit(i):
            try:
                self.inbox.propose(str(i),"a","test")
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(submit,range(20))),2)

    def test_cancel_owner(self):
        self.inbox.propose("1","a","test")
        self.assertFalse(self.inbox.cancel("1","b"))
        self.assertTrue(self.inbox.cancel("1","a"))
        self.assertEqual(self.inbox.status()["proposed"],0)
        self.assertEqual(self.inbox.propose("1","a","test"),"cancelled")

    def test_invalid_objective(self):
        for value in (" ","a"*1001):
            with self.assertRaises(ValueError):
                self.inbox.propose("1","a",value)

if __name__ == "__main__":
    unittest.main()

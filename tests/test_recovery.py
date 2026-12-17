import tempfile
import unittest
from pathlib import Path
import sqlite3
from contextlib import closing
from hive.core import Inbox
from hive.community.research import Research
from hive.recovery import checkpoint,verify,rehearse

class RecoveryTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.root=Path(d.name);self.data=self.root/"data";self.data.mkdir()
        self.inbox=Inbox(self.data/"hive.sqlite3")
        self.store=Research(self.data/"community.sqlite3")
        self.store.enroll("member","initiate")
        self.store.submit("member","risk-001-v1",1)
        self.inbox.propose("e","founder","research")
    def test_roundtrip_preserves_progress_and_does_not_overwrite(self):
        token=self.store.issue_pair("member")
        checkpoint(self.data,self.root/"backups","v1",True)
        target=self.root/"backups/v1"
        self.assertEqual(verify(target)["version"],1)
        restored=self.root/"restored"
        self.assertFalse(rehearse(target,restored)["production_replaced"])
        s=Research(restored/"community.sqlite3")
        self.assertEqual(s.analytics()["activated"],1)
        self.assertEqual(Inbox(restored/"hive.sqlite3").status()["proposed"],1)
        with self.assertRaises(ValueError):s.exchange_pair(token)
        # Original live database is unchanged.
        self.assertTrue(self.store.exchange_pair(token))
        with self.assertRaises(FileExistsError):rehearse(target,self.data)
        with self.assertRaises(FileExistsError):checkpoint(self.data,self.root/"backups","v1",True)
    def test_missing_confirmation_and_tamper(self):
        with self.assertRaises(ValueError):checkpoint(self.data,self.root/"backups","v1")
        checkpoint(self.data,self.root/"backups","v1",True)
        target=self.root/"backups/v1"
        with (target/"hive.sqlite3").open("ab") as f:f.write(b"tamper")
        with self.assertRaises(ValueError):verify(target)
        with self.assertRaises(ValueError):rehearse(target,self.root/"bad")
        self.assertFalse((self.root/"bad").exists())

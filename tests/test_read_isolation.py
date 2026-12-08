import tempfile
import unittest
import sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research

class ReadIsolation(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Research(Path(d.name)/"db")
        self.s.enroll("member","initiate")

    def test_reader_does_not_wait_for_reserved_writer(self):
        with ThreadPoolExecutor(max_workers=1) as p:
            with self.s.tx() as db:
                db.execute("UPDATE profiles SET division='forge' WHERE actor='member'")
                # A WAL snapshot sees the last committed version while writer is open.
                self.assertEqual(p.submit(self.s.passport,"member").result(timeout=2)["division"],"initiate")
            self.assertEqual(self.s.passport("member")["division"],"forge")

    def test_query_only_blocks_write(self):
        with self.assertRaises(sqlite3.OperationalError):
            with self.s.read_tx() as db:db.execute("DELETE FROM profiles")
        self.assertEqual(self.s.analytics()["enrolled"],1)

    def test_stable_snapshot_and_write_progress(self):
        with ThreadPoolExecutor(max_workers=1) as p:
            with self.s.read_tx() as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0],0)
                self.assertTrue(p.submit(self.s.submit,"member","risk-001-v1",1).result(timeout=2)["new"])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0],0)
        self.assertEqual(self.s.passport("member")["points"],100)

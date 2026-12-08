import unittest,tempfile,json
from pathlib import Path
from hive.community.research import Research
from hive.observatory import Observatory,DAY,compare

class ObservatoryTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.now=30*DAY
        self.s=Research(Path(d.name)/"db",lambda:self.now);self.o=Observatory(self.s,{"1","2"},lambda:self.now)
    def test_frozen_baseline_and_zero_denominator(self):
        with self.assertRaises(ValueError):self.o.capture("3")
        first=self.o.capture("1")
        self.assertIsNone(self.o.report("2")["comparison"]["delta"]["weekly_members"]["ratio"])
        with self.assertRaises(ValueError):self.o.capture("2")
        self.s.enroll("private-actor","initiate");self.s.submit("private-actor","risk-001-v1",1)
        r=self.o.report("1");self.assertEqual(r["comparison"]["delta"]["weekly_members"]["delta"],1)
        self.assertTrue(r["comparison"]["windows_overlap"])
        self.assertNotIn("private-actor",json.dumps(r));self.assertEqual(r["baseline"]["digest"],first["digest"])
        self.now+=8*DAY
        self.s.enroll("another","forge");self.s.submit("another","risk-001-v1",1)
        self.assertFalse(self.o.report("2")["comparison"]["windows_overlap"])
        self.o.capture("2")
        reopened=Observatory(Research(self.s.path,lambda:self.now),{"1","2"},lambda:self.now)
        self.assertEqual(reopened.report("2")["baseline"]["digest"],first["digest"])
        self.s.erase("private-actor")
        self.assertEqual(reopened.report("2")["current"]["enrolled"],1)
    def test_corrupted_snapshot_refused(self):
        r=self.o.capture("1")
        with self.s.tx() as db:db.execute("UPDATE founder_observations SET digest='bad' WHERE id=?",(r["id"],))
        with self.assertRaises(ValueError):self.o.report("2")

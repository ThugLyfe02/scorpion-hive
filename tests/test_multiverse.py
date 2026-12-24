import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research

class MultiverseTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.s=Research(self.path)
        for a in ("a","b"):self.s.enroll(a,"initiate")
    def play(self,choices,world="blackout-v1"):
        r=self.s.multiverse_start("a",world)
        for i,c in enumerate(choices):r=self.s.multiverse_choose("a",r["id"],i,c)
        return r
    def test_distinct_endings_comparison_and_persistence(self):
        a=self.play((0,0,2));b=self.play((1,1,1))
        self.assertTrue(a["complete"] and b["complete"])
        self.assertNotEqual(a["ending"],b["ending"])
        r=Research(self.path).multiverse_compare("a",a["id"],b["id"])
        self.assertLess(r["delta"]["evidence"],0)
        self.assertEqual(len(self.s.passport("a")["multiverse_seals"]),1)
        self.assertEqual(self.s.passport("a")["points"],0)
        with self.assertRaises(ValueError):self.s.multiverse_status("b",a["id"])
        self.s.erase("a")
        with self.assertRaises(ValueError):self.s.multiverse_status("a",a["id"])
    def test_budget_and_stale_revision(self):
        r=self.s.multiverse_start("a","blackout-v1");run=r["id"]
        with self.assertRaises(ValueError):self.s.multiverse_start("a","paradox-v1")
        def vote(_):
            try:return self.s.multiverse_choose("a",run,0,0)
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=4) as p:rows=list(p.map(vote,range(4)))
        self.assertEqual(sum(x is not None for x in rows),1)
        r=self.s.multiverse_choose("a",run,1,0)
        self.assertEqual(r["capacity"],0)
        self.assertFalse(r["choices"][0]["available"])
        with self.assertRaises(ValueError):self.s.multiverse_choose("a",run,2,0)
        self.s.multiverse_abandon("a",run)
        with self.assertRaises(ValueError):self.s.multiverse_choose("a",run,2,2)
        self.assertEqual(self.s.multiverse_start("a","paradox-v1")["stage"],0)

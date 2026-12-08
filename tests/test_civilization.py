import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.civilization import HEARINGS
from hive.community.expedition_catalog import EPISODES

class CivilizationTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.s=Research(self.path)
        for a in ("a","b","c"):self.s.enroll(a,"initiate")
    def hearing(self,a):
        self.s.tribunal_open(a,"echo-v1")
        for i,c in enumerate(HEARINGS["echo-v1"].correct):
            r=self.s.tribunal_choose(a,"echo-v1",i,c)
            if i<2:self.assertNotIn("review",r)
        return r
    def test_city_distinct_unlock_and_erasure(self):
        s=self.s
        with self.assertRaises(ValueError):s.city_support("a","forum")
        for a in ("a","b","c"):
            self.assertEqual(self.hearing(a)["supported"],3)
        with ThreadPoolExecutor(max_workers=6) as p:list(p.map(lambda a:s.city_support(a,"forum"),("a","a","b","c","c","b")))
        node=next(x for x in s.civilization("a")["districts"] if x["id"]=="forum")
        self.assertEqual(node["support"],3);self.assertTrue(node["unlocked"])
        self.assertNotIn("answer",s.city_dispatch("a","forum"))
        self.assertTrue(s.city_dispatch_answer("a","forum",2)["correct"])
        self.assertTrue(s.city_dispatch_answer("a","forum",0)["correct"])
        with self.assertRaises(ValueError):s.city_dispatch("a","atlas")
        s.erase("b")
        node=next(x for x in Research(self.path).civilization("a")["districts"] if x["id"]=="forum")
        self.assertEqual(node["support"],2);self.assertTrue(node["unlocked"])
        self.assertEqual(s.passport("a")["tribunal_completed"],1)
    def test_hearing_revision_and_isolation(self):
        s=self.s;s.tribunal_open("a","echo-v1")
        with self.assertRaises(ValueError):s.tribunal_choose("b","echo-v1",0,0)
        s.tribunal_choose("a","echo-v1",0,0)
        with self.assertRaises(ValueError):s.tribunal_choose("a","echo-v1",0,1)
        self.assertEqual(s.tribunal_open("a","echo-v1")["stage"],1)
    def test_heist_full_crew(self):
        s=self.s;code=s.expedition_create("a","heist-v1")["code"]
        s.expedition_join("b",code);s.expedition_start("a",code)
        for n,c in enumerate(EPISODES["heist-v1"].chapters):
            for a in ("a","b"):s.expedition_reveal(a,code,n);r=s.expedition_vote(a,code,n,c.answer)
        self.assertEqual(r["correct"],3)
        self.assertIn("Archive Locksmith",s.passport("a")["expedition_seals"])

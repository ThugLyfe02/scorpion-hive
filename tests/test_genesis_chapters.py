import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research

class ChaptersTest(unittest.TestCase):
    def test_civic_chapter_live_gate_and_historical_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";s=Research(path)
            for a in ("a","b","c"):s.enroll(a,"initiate")
            self.assertFalse(s.genesis_chapter("c","convergence")["unlocked"])
            with self.assertRaises(ValueError):s.genesis_answer("c","convergence",0,2)
            s.record_convergence(("a","b"))
            for a in ("a","b"):s.metropolis_support(a,"convergence")
            self.assertTrue(s.genesis_chapter("c","convergence")["unlocked"])
            s.genesis_answer("c","convergence",0,2)
            s.metropolis_withdraw("b","convergence")
            with self.assertRaises(ValueError):s.genesis_answer("c","convergence",1,0)
            s.metropolis_support("b","convergence")
            r=s.genesis_answer("c","convergence",1,0)
            self.assertTrue(r["complete"]);self.assertEqual(r["correct"],2)
            with self.assertRaises(ValueError):s.genesis_answer("c","convergence",1,0)
            s.erase("b")
            r2=Research(path).genesis_chapter("c","convergence")
            self.assertFalse(r2["unlocked"]);self.assertEqual(r2["digest"],r["digest"])
            self.assertEqual(s.passport("c")["genesis_chapters"],1)
            self.assertEqual(s.passport("c")["points"],0)
            s.erase("c")
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM genesis_chapter_answers").fetchone()[0],0)
    def test_custom_map_supports_creator_path(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("a","initiate")
            r=s.studio_submit("a","Reviewed map",{"version":"foundry-map-v1","walls":[],"cores":[67],"exit":292},True)
            for op in ("1","2"):s.studio_review(op,r["id"],r["digest"],"approve",{"1","2"})
            self.assertEqual(s.avatar_equip("a",0,"foundry","standard","none")["equipped"]["suit"],"foundry")
            self.assertTrue(next(x for x in s.metropolis("a")["districts"] if x["id"]=="foundry")["eligible"])
            s.studio_withdraw("a",r["id"])
            self.assertEqual(s.avatar("a")["equipped"]["suit"],"phantom")

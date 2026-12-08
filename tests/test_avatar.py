import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research

class AvatarTest(unittest.TestCase):
    def test_unlock_and_durable_revision(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";s=Research(path)
            for a in ("a","b"):s.enroll(a,"initiate")
            with self.assertRaises(ValueError):s.avatar_equip("a",0,"aegis","standard","none")
            s.submit("a","risk-001-v1",1)
            def equip(_):
                try:return s.avatar_equip("a",0,"aegis","standard","none")
                except ValueError:return None
            with ThreadPoolExecutor(max_workers=4) as p:results=list(p.map(equip,range(4)))
            self.assertEqual(sum(r is not None for r in results),1)
            self.assertEqual(Research(path).avatar("a")["equipped"]["suit"],"aegis")
            self.assertEqual(s.avatar("b")["revision"],0)
            s.erase("a")
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM avatar_loadouts").fetchone()[0],0)
    def test_creator_dependency_rechecked(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("a","initiate")
            r=s.foundry_submit("a","A new world","AVATAR-01",True)
            for reviewer in ("1","2"):s.foundry_review(reviewer,r["id"],r["digest"],"approve",{"1","2"})
            self.assertEqual(s.avatar_equip("a",0,"foundry","standard","none")["equipped"]["suit"],"foundry")
            s.foundry_withdraw("a",r["id"])
            self.assertEqual(s.avatar("a")["equipped"]["suit"],"phantom")
            self.assertEqual(s.avatar("a")["saved"]["suit"],"foundry")

    def test_campus_policy_dual_control_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            now=[1000];path=Path(d)/"db";s=Research(path,lambda:now[0]);ops={"1","2"}
            self.assertTrue(s.campus_enabled())
            with self.assertRaises(ValueError):s.campus_control("3",ops,"pause",0)
            self.assertFalse(s.campus_control("1",ops,"pause",0)["enabled"])
            self.assertFalse(Research(path,lambda:now[0]).campus_enabled())
            with self.assertRaises(ValueError):s.campus_control("2",ops,"stage",0)
            self.assertTrue(s.campus_control("1",ops,"stage",1)["pending"])
            with self.assertRaises(ValueError):s.campus_control("1",ops,"approve",2)
            now[0]+=901
            with self.assertRaises(ValueError):s.campus_control("2",ops,"approve",2)
            self.assertTrue(s.campus_control("1",ops,"stage",2)["pending"])
            self.assertTrue(s.campus_control("2",ops,"approve",3)["enabled"])
            self.assertTrue(s.campus_enabled())

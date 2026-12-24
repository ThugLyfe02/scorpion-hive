import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.expedition_catalog import EPISODES

class ExpeditionsTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.now=1000
        self.s=Research(self.path,lambda:self.now)
        for a in ("a","b","c","d"):self.s.enroll(a,"initiate")
    def make(self,episode="fracture-v1",three=False):
        r=self.s.expedition_create("a",episode);code=r["code"]
        self.s.expedition_join("b",code)
        if three:self.s.expedition_join("c",code)
        return code
    def test_full_three_chapter_durable_replay(self):
        code=self.make(three=True);s=self.s
        r=s.expedition_start("a",code)
        self.assertEqual(r["shared"],[])
        self.assertNotIn("answer",r)
        with self.assertRaises(ValueError):s.expedition_join("d",code)
        with self.assertRaises(ValueError):s.expedition_status("d",code)
        for i,chapter in enumerate(EPISODES["fracture-v1"].chapters):
            with self.assertRaises(ValueError):s.expedition_vote("a",code,i,chapter.answer)
            for a in ("a","b","c"):s.expedition_reveal(a,code,i)
            self.assertEqual(len(s.expedition_status("b",code)["shared"]),3)
            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(lambda a:s.expedition_vote(a,code,i,chapter.answer),("a","b","c")))
            with self.assertRaises(ValueError):s.expedition_vote("a",code,i,chapter.answer)
        s=Research(self.path,lambda:self.now)
        r=s.expedition_status("a",code)
        self.assertEqual((r["state"],r["correct"]),("complete",3))
        self.assertEqual(len(r["history"]),3)
        self.assertEqual(s.passport("a")["expedition_seals"],["Fracture Archivist"])
        self.assertEqual(s.passport("a")["points"],0)
        self.assertEqual(s.passport("d")["expedition_seals"],[])
        s.erase("a")
        with self.assertRaises(ValueError):s.expedition_status("a",code)
        self.assertEqual(s.expedition_status("b",code)["correct"],3)
    def test_two_member_archive_tie_and_expiry(self):
        s=self.s;code=self.make("phantom-v1")
        r=s.expedition_start("b",code)
        self.assertEqual(r["shared"][0]["source"],"archive")
        self.assertNotEqual(r["private_clue"],s.expedition_status("a",code)["private_clue"])
        for a in ("a","b"):s.expedition_reveal(a,code,0)
        s.expedition_vote("a",code,0,0)
        s.expedition_vote("a",code,0,1)
        r=s.expedition_vote("b",code,0,1)
        self.assertIsNone(r["history"][0]["selected"])
        self.assertEqual(r["chapter"],1)
        self.now+=7200
        with self.assertRaises(ValueError):s.expedition_reveal("a",code,1)
        self.assertTrue(s.expedition_status("a",code)["expired"])
        self.assertNotEqual(s.expedition_create("a","eclipse-v1")["code"],code)
    def test_leave_and_privacy_reconciliation(self):
        code=self.make(three=True);s=self.s;s.expedition_start("a",code)
        with self.assertRaises(ValueError):s.expedition_create("a","eclipse-v1")
        for a in ("a","b"):s.expedition_reveal(a,code,0);s.expedition_vote(a,code,0,1)
        s.expedition_leave("c",code)
        self.assertEqual(s.expedition_status("a",code)["chapter"],1)
        s.erase("b")
        self.assertEqual(s.expedition_status("a",code)["state"],"abandoned")
    def test_lobby_concurrency(self):
        r=self.s.expedition_create("a","eclipse-v1");code=r["code"]
        with self.assertRaises(ValueError):self.s.expedition_start("a",code)
        def join(a):
            try:return self.s.expedition_join(a,code)
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=3) as pool:r=list(pool.map(join,("b","c","d")))
        self.assertEqual(sum(x is not None for x in r),2)
        self.assertEqual(self.s.expedition_status("a",code)["participants"],3)

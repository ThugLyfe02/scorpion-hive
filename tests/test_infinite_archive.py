import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research

class ArchiveTest(unittest.TestCase):
    def test_two_reviewers_consent_visibility_and_erasure(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db")
            for a in ("a","b"):s.enroll(a,"initiate")
            args=("A probability question","Which is the probability of a fair coin landing heads?",("0%","50%","100%"),1,"A fair coin has two equally probable outcomes.")
            with self.assertRaises(ValueError):s.archive_submit("a",*args)
            r=s.archive_submit("a",*args,True);id=r["id"];digest=r["digest"]
            self.assertEqual(s.archive_hub("b")["published"],[])
            with self.assertRaises(ValueError):s.archive_play("b",id)
            with self.assertRaises(ValueError):s.archive_review("a",id,digest,"approve",{"a","1","2"})
            with self.assertRaises(ValueError):s.archive_review("3",id,digest,"approve",{"1","2"})
            self.assertEqual(s.archive_review("1",id,digest,"approve",{"1","2"})["state"],"pending")
            with self.assertRaises(ValueError):s.archive_review("1",id,digest,"approve",{"1","2"})
            with self.assertRaises(ValueError):s.archive_review("2",id,"bad","approve",{"1","2"})
            self.assertEqual(s.archive_review("2",id,digest,"approve",{"1","2"})["state"],"published")
            self.assertNotIn("answer",s.archive_play("b",id))
            self.assertTrue(s.archive_answer("b",id,1)["correct"])
            self.assertTrue(s.archive_answer("b",id,0)["correct"])
            self.assertEqual(s.collective_discovery("b")["distinct_external_players"],1)
            s.archive_withdraw("a",id)
            with self.assertRaises(ValueError):s.archive_play("b",id)
            self.assertEqual(s.collective_discovery("b")["distinct_external_players"],0)
            s.erase("a")
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM archive_attempts").fetchone()[0],0)

    def test_founder_moderation_retires_published_content(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("a","initiate");s.enroll("b","forge")
            r=s.archive_submit("a","Test challenge","What is the probability of a fair coin landing heads?",("0%","50%","100%"),1,"A fair coin has two equally likely outcomes.",True)
            for reviewer in ("1","2"):s.archive_review(reviewer,r["id"],r["digest"],"approve",{"1","2"})
            with self.assertRaises(ValueError):s.archive_retire("a",r["id"],"Not authorized",{"1","2"})
            self.assertTrue(s.archive_retire("1",r["id"],"Moderation fixture",{"1","2"}))
            with self.assertRaises(ValueError):s.archive_play("b",r["id"])
            self.assertEqual(s.archive_hub("a")["mine"][0]["state"],"withdrawn")

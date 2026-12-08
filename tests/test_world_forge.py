import unittest,tempfile
from pathlib import Path
from hive.community.research import Research

class FoundryTest(unittest.TestCase):
    def test_review_publication_and_erasure(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db")
            for a in ("a","b"):s.enroll(a,"initiate")
            with self.assertRaises(ValueError):s.foundry_submit("a","Test world","GENESIS-1",False)
            r=s.foundry_submit("a","Test world","genesis-1",True);id=r["id"];digest=r["digest"]
            self.assertEqual(s.foundry_hub("b")["published"],[])
            with self.assertRaises(ValueError):s.foundry_submit("b","Duplicate","GENESIS-1",True)
            with self.assertRaises(ValueError):s.foundry_review("a",id,digest,"approve",{"a","1","2"})
            with self.assertRaises(ValueError):s.foundry_review("3",id,digest,"approve",{"1","2"})
            self.assertEqual(s.foundry_inspect("1",id,{"1","2"})["content"]["seed"],"GENESIS-1")
            self.assertEqual(s.foundry_review("1",id,digest,"approve",{"1","2"})["state"],"pending")
            with self.assertRaises(ValueError):s.foundry_review("2",id,"bad","approve",{"1","2"})
            with self.assertRaises(ValueError):s.foundry_review("1",id,digest,"approve",{"1","2"})
            self.assertEqual(s.foundry_review("2",id,digest,"approve",{"1","2"})["state"],"published")
            self.assertEqual(s.foundry_hub("b")["published"][0]["seed"],"GENESIS-1")
            with self.assertRaises(ValueError):s.foundry_withdraw("b",id)
            s.erase("a");self.assertEqual(s.foundry_hub("b")["published"],[])
    def test_moderation_and_invalid_payload(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("a","initiate")
            with self.assertRaises(ValueError):s.foundry_submit("a","Bad seed","<script>",True)
            with self.assertRaises(ValueError):s.foundry_submit("a","Bad seed","ß",True)
            r=s.foundry_submit("a","World title","TEST-1",True)
            for reviewer in ("1","2"):s.foundry_review(reviewer,r["id"],r["digest"],"approve",{"1","2"})
            self.assertTrue(s.foundry_retire("1",r["id"],"Moderation test",{"1","2"}))
            self.assertEqual(s.foundry_hub("a")["published"],[])

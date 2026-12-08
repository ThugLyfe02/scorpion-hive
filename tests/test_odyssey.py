import json
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.odyssey import CHAPTERS,LABS,variant,normalize_answer
from hive.community.expedition_catalog import EPISODES

def qualify(s,actor,peer):
    s.submit(actor,"risk-001-v1",1)
    s.vault_open(actor,"echo-v1")
    for i in range(4):s.vault_inspect(actor,"echo-v1",i)
    s.vault_answer(actor,"echo-v1",1)
    r=s.multiverse_start(actor,"blackout-v1")
    for i in range(3):s.multiverse_choose(actor,r["id"],i,1)
    s.oracle_open(actor,"probability-v1")
    for i in range(6):s.oracle_answer(actor,"probability-v1",i,50)
    s.tribunal_open(actor,"echo-v1")
    for i,c in enumerate((0,1,2)):s.tribunal_choose(actor,"echo-v1",i,c)
    r=s.expedition_create(actor,"heist-v1");code=r["code"]
    s.expedition_join(peer,code);s.expedition_start(actor,code)
    for n,c in enumerate(EPISODES["heist-v1"].chapters):
        for a in (actor,peer):s.expedition_reveal(a,code,n);s.expedition_vote(a,code,n,c.answer)

class OdysseyTest(unittest.TestCase):
    def test_generation_and_numeric_validation(self):
        for n in range(100):
            for k in LABS:
                p=variant(str(n),k)
                self.assertEqual(p,variant(str(n),k))
                self.assertEqual(normalize_answer(p["answer"],p["format"]),p["answer"])
        self.assertEqual(normalize_answer(" 4/8 ","fraction"),"1/2")
        for v in ("1/0","1.2","1e3","-1","a/b"):
            with self.assertRaises(ValueError):normalize_answer(v,"fraction")
    def test_full_campaign_and_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";s=Research(path)
            for a in ("a","b","c"):s.enroll(a,"initiate")
            with self.assertRaises(ValueError):s.odyssey_open("a","bayes")
            with self.assertRaises(ValueError):s.odyssey_claim("a","first-contact")
            qualify(s,"a","b")
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda x:s.odyssey_claim("a",x),[x[0] for x in CHAPTERS]*2))
            self.assertTrue(s.odyssey("a")["lab_ready"])
            self.assertFalse(s.odyssey("b")["lab_ready"])
            for kind in LABS:
                p=s.odyssey_open("a",kind);self.assertNotIn("solution",p);self.assertNotIn("seed",p)
                self.assertEqual(p,Research(path).odyssey_open("a",kind))
                with s.read_tx() as db:
                    correct=json.loads(db.execute("SELECT payload FROM odyssey_puzzles WHERE actor='a' AND kind=?",(kind,)).fetchone()[0])["answer"]
                r=s.odyssey_answer("a",kind,correct);self.assertTrue(r["correct"])
                self.assertEqual(r,s.odyssey_answer("a",kind,"not a valid answer"))
                with self.assertRaises(ValueError):s.odyssey_answer("c",kind,correct)
            self.assertTrue(s.passport("a")["odyssey_seal"])
            self.assertFalse(s.passport("b")["odyssey_seal"])
            self.assertTrue(Research(path).odyssey("a")["seal"])
            s.erase("a")
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM odyssey_puzzles").fetchone()[0],0)

    def test_recovery_is_distinct_and_preserves_first_answer(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db")
            for a in ("a","b"):s.enroll(a,"initiate")
            qualify(s,"a","b")
            for key,*_ in CHAPTERS:s.odyssey_claim("a",key)
            first=s.odyssey_open("a","bayes")
            failed=s.odyssey_answer("a","bayes","0/1")
            self.assertFalse(failed["correct"])
            second=s.recovery_open("a","bayes")
            self.assertNotEqual(first["prompt"],second["prompt"])
            self.assertEqual(second,s.recovery_open("a","bayes"))
            with s.read_tx() as db:
                correct=json.loads(db.execute("SELECT payload FROM odyssey_recovery WHERE actor='a' AND kind='bayes'").fetchone()[0])["answer"]
            r=s.recovery_answer("a","bayes",correct)
            self.assertTrue(r["correct"])
            self.assertEqual(r,s.recovery_answer("a","bayes","0/1"))
            self.assertEqual(s.odyssey_open("a","bayes"),failed)
            self.assertEqual(s.odyssey_recovery("a")["recovered"],1)
            self.assertEqual(s.odyssey_recovery("b")["cases"],[])
            with self.assertRaises(ValueError):s.recovery_open("b","bayes")
            s.erase("a")
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM odyssey_recovery").fetchone()[0],0)

import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.oracle_trials import TRIALS

class OracleTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.s=Research(self.path)
        for a in ("a","b"):self.s.enroll(a,"initiate")
    def test_exact_scoring_and_no_early_answers(self):
        s=self.s;r=s.oracle_open("a","probability-v1")
        self.assertNotIn("debrief",r);self.assertNotIn("regret",r)
        for n,q in enumerate(TRIALS["probability-v1"][1]):
            r=s.oracle_answer("a","probability-v1",n,round(100*q.probability))
            if n<5:self.assertNotIn("debrief",r)
        self.assertTrue(r["complete"]);self.assertLess(r["regret"],.0001)
        self.assertLess(r["regret"],r["neutral_regret"])
        self.assertEqual(len(r["debrief"]),6)
        self.assertEqual(Research(self.path).oracle_open("a","probability-v1"),r)
        self.assertEqual(len(s.passport("a")["oracle_seals"]),1)
        self.assertEqual(s.passport("a")["points"],0)
        self.assertEqual(s.passport("b")["oracle_seals"],[])
        with self.assertRaises(ValueError):s.oracle_answer("a","probability-v1",5,100)
        s.erase("a")
        with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM oracle_answers WHERE actor='a'").fetchone()[0],0)
    def test_concurrency_and_input(self):
        s=self.s;s.oracle_open("a","signals-v1")
        with self.assertRaises(ValueError):s.oracle_answer("a","signals-v1",0,True)
        with self.assertRaises(ValueError):s.oracle_answer("b","signals-v1",0,10)
        def run(_):
            try:return s.oracle_answer("a","signals-v1",0,10)
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=4) as p:r=list(p.map(run,range(4)))
        self.assertEqual(sum(x is not None for x in r),1)
        self.assertEqual(s.oracle_open("a","signals-v1")["stage"],1)

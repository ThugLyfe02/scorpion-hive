import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.arena import tournament,cases
from hive.research_jobs import ResearchJobs

class JobsTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Research(Path(d.name)/"db")
        self.j=ResearchJobs(self.s,{1,2})
    def test_deterministic_disjoint_and_no_promotion(self):
        a=tournament();self.assertEqual(a,tournament())
        self.assertEqual(a["policies"],108)
        self.assertFalse(a["promotion"])
        self.assertTrue(a["eligible_for_review"])
        self.assertEqual(a["candidate"]["unsafe_proceed"],0)
        self.assertEqual(a["case_regressions"],0)
        self.assertFalse(set(str(x) for x,y in cases("development")) & set(str(x) for x,y in cases("evaluation")))
        for split in ("development","evaluation"):
            self.assertEqual({x["confidence"] for x,y in cases(split)},{40,65,90})
    def test_durable_result_and_restart_fence(self):
        with self.assertRaises(ValueError):self.j.enqueue(3,"job")
        self.assertEqual(self.j.enqueue(1,"job"),"queued")
        self.assertEqual(self.j.enqueue(1,"job"),"queued")
        r=self.j.run(2,"job")
        self.assertEqual(ResearchJobs(Research(self.s.path),{1,2}).inspect(1,"job")["report"]["candidate"],r["candidate"])
        self.j.enqueue(1,"second");lease=self.j.claim(1,"second")
        self.assertEqual(self.j.interrupt_on_start(),1)
        with self.assertRaises(ValueError):self.j.finish("second",lease,r)
        self.assertEqual(self.j.inspect(1,"second")["state"],"interrupted")
    def test_single_claim_and_cancel(self):
        for i in range(4):self.j.enqueue(1,str(i))
        with self.assertRaises(ValueError):self.j.enqueue(1,"overflow")
        def claim(i):
            try:return self.j.claim(1,str(i))
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=4) as p:r=list(p.map(claim,range(4)))
        self.assertEqual(sum(x is not None for x in r),1)
        self.j.cancel(2,str(next(i for i,x in enumerate(r) if x is None)))

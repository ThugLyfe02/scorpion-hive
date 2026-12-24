import tempfile
import unittest
from pathlib import Path
from hive.revision import revision_report,HOLDOUT
from hive.stress import CASES
from hive.research_worker import run_isolated
from hive.community.research import Research
from hive.research_jobs import ResearchJobs
from hive.laboratory import Laboratory

class RevisionTest(unittest.TestCase):
    def test_matched_revision_and_disjoint_cases(self):
        r=revision_report()
        self.assertEqual(r,revision_report())
        self.assertEqual(r["candidates"],27)
        self.assertFalse(set(str(x) for _,x,_ in CASES)&set(str(x) for _,x,_ in HOLDOUT))
        self.assertEqual(r["candidate"]["critical"],0)
        # Frozen counterexample: development ties select an overconservative overlay.
        # Preserve the holdout and test the gate, not a fabricated perfect score.
        self.assertEqual(r["candidate"]["correct"],13)
        self.assertGreater(r["candidate"]["correct"],r["baseline"]["correct"])
        self.assertGreater(r["original_grid_regressions"],0)
        self.assertGreater(r["holdout_regressions"],0)
        self.assertFalse(r["eligible_for_review"]);self.assertFalse(r["promotion"])
        self.assertEqual(run_isolated("revision")["candidate"],r["candidate"])
    def test_revision_lifecycle_and_dependency(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");jobs=ResearchJobs(s,{1,2});l=Laboratory(s,{1,2})
            l.assumption(1,"grid-v1","Synthetic decision rule assumptions.")
            jobs.enqueue(1,"job");jobs.run(1,"job")
            parent=l.register(1,"p-v1","job",["grid-v1"])
            with self.assertRaises(ValueError):l.revise(1,"p-v2","p-v1")
            l.review(2,"p-v1",parent["digest"],"reject","Unsupported proceed decisions.")
            r=l.revise(1,"p-v2","p-v1")
            self.assertFalse(r["eligible"])
            self.assertFalse(l.inspect(1,"p-v2")["eligible"])
            l.review(2,"p-v2",r["digest"],"accept-evidence","Authored holdout only, no market validity.")
            self.assertFalse(l.inspect(1,"p-v2")["eligible"])
            self.assertFalse(l.inspect(1,"p-v2")["promotion"])
            with self.assertRaises(ValueError):l.revise(1,"p-v3","p-v1")
            self.assertEqual(l.invalidate(2,"grid-v1","Assumption withdrawn."),3)
            self.assertFalse(l.inspect(1,"p-v2")["eligible"])
            self.assertTrue(l.inspect(1,"p-v2")["invalidated"])

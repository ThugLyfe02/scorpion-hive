import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.research_jobs import ResearchJobs
from hive.laboratory import Laboratory

class LabTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Research(Path(d.name)/"db")
        self.jobs=ResearchJobs(self.s,{1,2})
        self.lab=Laboratory(self.s,{1,2})
    def test_transitive_invalidation_and_immutable_versions(self):
        l=self.lab
        l.assumption(1,"a-v1","Assume reliable evidence.")
        l.finding(1,"b-v1","First derived finding.",["a-v1"])
        l.finding(2,"c-v1","Second derived finding.",["a-v1","b-v1"])
        l.assumption(2,"other-v1","Unrelated assumption.")
        with self.assertRaises(ValueError):l.finding(1,"a-v1","Overwrite.",["c-v1"])
        with self.assertRaises(ValueError):l.invalidate(3,"a-v1","Not authorized.")
        self.assertEqual(l.invalidate(2,"a-v1","Evidence no longer valid."),3)
        self.assertTrue(l.inspect(1,"c-v1")["invalidated"])
        self.assertFalse(l.inspect(1,"other-v1")["invalidated"])
        with self.assertRaises(ValueError):l.finding(1,"d-v1","Stale dependency.",["c-v1"])
    def test_candidate_failure_memory_and_review(self):
        l=self.lab
        l.assumption(1,"grid-v1","Grid assumptions are synthetic.")
        self.jobs.enqueue(1,"job");self.jobs.run(1,"job")
        r=l.register(1,"policy-v1","job",["grid-v1"])
        self.assertFalse(r["eligible"])
        self.assertGreaterEqual(r["critical"],1)
        self.assertEqual(len(l.pip(2,"policy-v1")),r["failures"])
        with self.assertRaises(ValueError):l.review(1,"policy-v1",r["digest"],"accept-evidence","Self review is disallowed.")
        l.review(2,"policy-v1",r["digest"],"accept-evidence","Stress failures remain unresolved.")
        self.assertFalse(l.inspect(1,"policy-v1")["eligible"])
        self.assertFalse(l.inspect(1,"policy-v1")["promotion"])
        self.assertEqual(l.invalidate(2,"grid-v1","Assumption retired."),2)
        self.assertTrue(l.inspect(1,"policy-v1")["invalidated"])
        self.assertGreater(l.summary(1)["failure_records"],0)
    def test_no_registration_from_queued_or_tampered(self):
        self.lab.assumption(1,"a-v1","Synthetic assumption.")
        self.jobs.enqueue(1,"job")
        with self.assertRaises(ValueError):self.lab.register(1,"c-v1","job",["a-v1"])
        self.jobs.run(1,"job")
        with self.s.tx() as db:db.execute("UPDATE research_jobs SET digest='bad' WHERE id='job'")
        with self.assertRaises(ValueError):self.lab.register(1,"c-v1","job",["a-v1"])

import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.contributions import Nexus

class ContributionTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Nexus(Path(d.name)/"test.db")
        self.s.enroll("1","synapse")
        self.c=self.s.contribute("1","Historical inputs must be timestamped.","https://example.org/evidence")

    def qualify(self):
        self.assertEqual(self.s.review_contribution("2",self.c,"accept","Inspected the source evidence."),"pending")
        self.assertEqual(self.s.review_contribution("3",self.c,"accept","Independent replication reviewed."),"qualified")

    def test_distinct_review_and_privacy(self):
        with self.assertRaises(ValueError):self.s.review_contribution("1",self.c,"accept","Attempted self approval.")
        self.assertEqual(self.s.review_contribution("2",self.c,"accept","Inspected source evidence."),"pending")
        self.assertEqual(self.s.review_contribution("2",self.c,"accept","Inspected source evidence."),"pending")
        with self.assertRaises(ValueError):self.s.review_contribution("2",self.c,"reject","Conflicting review decision.")
        self.assertEqual(self.s.review_contribution("3",self.c,"accept","Checked independent evidence."),"qualified")
        self.assertEqual(self.s.research_ledger(),[])
        self.s.contribution_visibility("1",self.c,True)
        self.assertEqual(self.s.research_ledger()[0]["id"],self.c)
        self.s.contribution_visibility("1",self.c,False)
        self.assertEqual(self.s.research_ledger(),[])

    def test_lineage_idempotence_and_erasure(self):
        with self.assertRaises(ValueError):self.s.link_impact(self.c,"https://example.org/pr","Regression fixture")
        self.qualify()
        self.assertTrue(self.s.link_impact(self.c,"https://example.org/pr","Regression fixture"))
        self.assertFalse(self.s.link_impact(self.c,"https://example.org/pr","Regression fixture"))
        self.assertEqual(self.s.my_contributions("1")[0]["impact"],1)
        self.assertEqual(self.s.impact_summary()["with_impact"],1)
        self.s.erase("1")
        self.assertEqual(self.s.impact_summary()["qualified"],0)
        self.assertEqual(self.s.impact_summary()["with_impact"],0)

    def test_rejection_and_ownership(self):
        self.s.enroll("9","argus")
        with self.assertRaises(ValueError):self.s.contribution_visibility("9",self.c,True)
        self.assertEqual(self.s.review_contribution("2",self.c,"reject","Evidence did not support claim."),"rejected")
        with self.assertRaises(ValueError):self.s.review_contribution("3",self.c,"accept","Conflicting later review.")

    def test_concurrent_approvals(self):
        def f(actor):return self.s.review_contribution(actor,self.c,"accept","Independent evidence review.")
        with ThreadPoolExecutor(max_workers=2) as pool:self.assertCountEqual(list(pool.map(f,["2","3"])),["pending","qualified"])
        self.assertEqual(self.s.impact_summary()["qualified"],1)

    def test_bounds(self):
        self.s.contribute("1","A second distinct research observation.","https://example.org")
        with self.assertRaises(ValueError):self.s.contribute("1","A third observation on the same day.","https://example.org")
        with self.assertRaises(ValueError):self.s.contribute("1","An invalid evidence URL observation.","file:///tmp/foo")

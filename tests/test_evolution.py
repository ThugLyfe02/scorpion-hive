import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.evolution import Evolution

class EvolutionTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"test.db";self.now=10000000
        self.s=Evolution(self.path,lambda:self.now)
        self.s.enroll("1","synapse")

    def test_campaign_lifecycle(self):
        self.s.create_campaign("reel-02","risk-001-v1","Risk puzzle")
        with self.assertRaises(ValueError):self.s.answer_campaign("1","reel-02",1)
        self.assertFalse(self.s.open_campaign("1","reel-02")["prior"])
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _:self.s.answer_campaign("1","reel-02",1),range(12)))
        self.assertEqual(sum(r["new"] for r in results),1)
        self.assertEqual(self.s.passport("1")["points"],0)
        self.assertEqual(self.s.campaign_metrics("reel-02")["completed"],1)
        self.s.close_campaign("reel-02")
        with self.assertRaises(ValueError):self.s.open_campaign("1","reel-02")
        self.assertFalse(self.s.answer_campaign("1","reel-02",0)["new"])
        self.s.erase("1")
        self.assertEqual(self.s.campaign_metrics("reel-02")["opened"],0)

    def test_prior_exposure(self):
        self.s.submit("1","risk-001-v1",1)
        self.s.create_campaign("reel-02","risk-001-v1","Risk puzzle")
        self.assertTrue(self.s.open_campaign("1","reel-02")["prior"])
        self.s.answer_campaign("1","reel-02",1)
        self.assertEqual(self.s.campaign_metrics("reel-02")["first_catalog_completions"],0)

    def draft(self):
        c=self.s.contribute("1","Historical inputs must be timestamped.","https://example.org/evidence",True)
        self.s.review_contribution("2",c,"accept","Reviewed the source evidence.")
        self.s.review_contribution("3",c,"accept","Checked the evidence separately.")
        lesson=self.s.draft_lesson("2",c,"Time integrity","Which input is actually available?",
            ("Tomorrow's quote","Today's known quote","Future revision"),1,"Only available observations avoid leakage.")
        return c,lesson

    def test_release_gates_and_consent(self):
        c,l=self.draft()
        digest=self.s.inspect_lesson(l)["digest"]
        self.assertEqual(self.s.lessons("1"),[])
        with self.assertRaises(ValueError):self.s.publish_lesson("2",l,digest)
        with self.assertRaises(ValueError):self.s.publish_lesson("1",l,digest)
        with self.assertRaises(ValueError):self.s.publish_lesson("3",l,"wrong")
        self.assertTrue(self.s.publish_lesson("3",l,digest))
        self.assertFalse(self.s.publish_lesson("3",l,digest))
        self.assertNotIn("answer",self.s.play_lesson("1",l))
        self.assertTrue(self.s.answer_lesson("1",l,1)["correct"])
        self.assertFalse(self.s.answer_lesson("1",l,0)["new"])
        self.assertEqual(self.s.evolution_metrics()["lesson_completions"],1)
        self.s.contribution_visibility("1",c,False)
        self.assertEqual(self.s.lessons("1"),[])
        with self.assertRaises(ValueError):self.s.play_lesson("1",l)
        self.s.erase("1")
        self.assertEqual(self.s.evolution_metrics()["active_lessons"],0)

    def test_retirement_and_restart(self):
        c,l=self.draft()
        self.s.publish_lesson("3",l,self.s.inspect_lesson(l)["digest"])
        other=Evolution(self.path)
        self.assertEqual(other.lessons("1")[0]["id"],l)
        other.retire_lesson(l)
        self.assertEqual(self.s.lessons("1"),[])
        with self.assertRaises(ValueError):self.s.answer_lesson("1",l,1)

    def test_paired_review_measurement(self):
        for n in range(1,6):
            self.s.enroll(str(n),"initiate")
            self.s.submit(str(n),"risk-001-v1",0)
        self.now+=86400
        for n in range(1,5):self.s.review(str(n),"risk-001-v1",1)
        self.assertIsNone(self.s.evolution_metrics()["paired"]["pairs"])
        self.s.review("5","risk-001-v1",1)
        p=self.s.evolution_metrics()["paired"]
        self.assertEqual((p["pairs"],p["improved"],p["regressed"]),(5,5,0))
        self.now+=3*86400
        self.s.review("1","risk-001-v1",0)
        self.assertEqual(self.s.evolution_metrics()["paired"]["improved"],5)

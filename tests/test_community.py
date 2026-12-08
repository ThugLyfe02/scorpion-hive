import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.store import Community
from hive.community.catalog import BY_ID, MISSIONS

class CommunityTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"community.sqlite3"
        self.now=10000000
        self.s=Community(self.path,lambda:self.now)
        self.s.enroll("1","initiate","reel-01")

    def test_catalog(self):
        self.assertEqual(len(BY_ID),len(MISSIONS))
        for m in MISSIONS:self.assertIn(m.answer,range(len(m.choices)))

    def test_private_default_and_optout(self):
        self.assertEqual(self.s.leaderboard(),[])
        self.s.visibility("1",True)
        self.assertEqual(self.s.leaderboard()[0]["actor"],"1")
        self.s.visibility("1",False)
        self.assertEqual(self.s.leaderboard(),[])

    def test_replay_and_concurrency(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            rows=list(pool.map(lambda _:self.s.submit("1","risk-001-v1",1),range(16)))
        self.assertEqual(sum(r["new"] for r in rows),1)
        self.assertEqual(self.s.passport("1")["points"],100)
        self.assertEqual(Community(self.path).passport("1")["completed"],1)

    def test_incorrect_locked(self):
        self.s.submit("1","risk-001-v1",0)
        result=self.s.submit("1","risk-001-v1",1)
        self.assertFalse(result["correct"])
        self.assertEqual(self.s.passport("1")["points"],0)

    def test_no_unenrolled_access(self):
        with self.assertRaises(ValueError):self.s.submit("2","risk-001-v1",1)

    def test_division_and_next(self):
        self.s.change_division("1","talon")
        self.assertEqual(self.s.next_mission("1").id,"chronos-001-v1")
        self.s.submit("1","chronos-001-v1",2)
        self.assertEqual(self.s.next_mission("1").id,"chronos-002-v1")

    def test_founder_conflict(self):
        self.s.enroll("2","forge")
        self.s.assign_genesis("1",24)
        self.s.assign_genesis("1",24)
        with self.assertRaises(ValueError):self.s.assign_genesis("2",24)
        with self.assertRaises(ValueError):self.s.assign_genesis("1",25)
        self.assertEqual(self.s.passport("1")["genesis"],24)

    def test_forecast_lifecycle(self):
        self.s.create_question("q","Will event occur?","https://example.org/source",self.now+10)
        self.assertTrue(self.s.forecast("1","q",70))
        self.assertFalse(self.s.forecast("1","q",70))
        with self.assertRaises(ValueError):self.s.forecast("1","q",90)
        with self.assertRaises(ValueError):self.s.resolve("q",1,"https://example.org/result")
        self.now+=10
        with self.assertRaises(ValueError):self.s.forecast("1","q",70)
        self.assertTrue(self.s.resolve("q",1,"https://example.org/result"))
        self.assertFalse(self.s.resolve("q",1,"https://example.org/result"))
        with self.assertRaises(ValueError):self.s.resolve("q",0,"https://example.org/result")
        self.assertAlmostEqual(self.s.calibration("1")["brier"],0.09)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):self.s.enroll("2","unknown")
        with self.assertRaises(ValueError):self.s.enroll("2","forge","name@example.com")
        with self.assertRaises(ValueError):self.s.create_question("q","Test","file:///etc/passwd",self.now+10)
        with self.assertRaises(ValueError):self.s.submit("1","risk-001-v1",True)

    def test_erasure_cascades(self):
        self.s.submit("1","risk-001-v1",1)
        self.s.assign_genesis("1",24)
        self.s.create_question("q","Test","https://example.org",self.now+10)
        self.s.forecast("1","q",70)
        self.s.visibility("1",True)
        self.assertTrue(self.s.erase("1"))
        self.assertEqual(self.s.analytics()["enrolled"],0)
        self.assertEqual(self.s.leaderboard(),[])
        self.s.enroll("1","forge")
        self.assertEqual(self.s.passport("1")["points"],0)
        self.assertIsNone(self.s.passport("1")["genesis"])

    def test_mature_cohort(self):
        self.assertEqual(self.s.analytics()["cohorts"][7]["eligible"],0)
        self.now+=7*86400+100
        self.s.submit("1","risk-001-v1",1)
        self.now+=86400
        a=self.s.analytics()
        self.assertEqual(a["cohorts"][7],{"eligible":1,"retained":1})
        self.assertEqual(a["weekly_contributors"],1)
        self.assertEqual(a["campaigns"][0]["campaign"],"reel-01")

    def test_collective_progress_and_debrief(self):
        self.assertEqual(self.s.community_progress()["contributors"],0)
        self.s.submit("1","risk-001-v1",1)
        self.s.submit("1","risk-001-v1",1)
        self.s.submit("1","oracle-001-v1",0)
        p=self.s.community_progress()
        self.assertEqual((p["contributors"],p["completed"],p["covered"]),(1,2,2))
        d=self.s.debrief("1")
        self.assertEqual(d["passport"]["points"],200)
        self.assertEqual(d["remaining"],len(MISSIONS)-2)
        self.assertIsNotNone(d["recommendation"])

    def test_feedback_bounded_review_and_erasure(self):
        id1=self.s.feedback("1","feature","Add more market replay lessons")
        id2=self.s.feedback("1","usability","Improve the first mission")
        with self.assertRaises(ValueError):self.s.feedback("1","other","Third message should be rejected")
        self.assertEqual([r["id"] for r in self.s.feedback_queue()],[id1,id2])
        self.assertNotIn("actor",self.s.feedback_queue()[0])
        self.assertTrue(self.s.acknowledge_feedback(id1))
        self.assertFalse(self.s.acknowledge_feedback(id1))
        self.s.erase("1")
        self.assertEqual(self.s.feedback_queue(),[])

if __name__=="__main__":unittest.main()

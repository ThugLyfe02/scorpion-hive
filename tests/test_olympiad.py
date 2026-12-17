import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.community.olympiad import PACKS

class OlympiadTest(unittest.TestCase):
    def test_visibility_schedule_scoring_and_erasure(self):
        with tempfile.TemporaryDirectory() as d:
            now=[1000];s=Research(Path(d)/"db",lambda:now[0])
            for a in ("a","b","c"):s.enroll(a,"initiate")
            s.olympiad_publish("test-event","Genesis Test",15)
            pack=PACKS["genesis-v1"]
            for a in ("a","b"):
                s.olympiad_join(a,"test-event")
                for n,q in enumerate(pack):
                    r=s.olympiad_answer(a,"test-event",n,q.answer)
                    self.assertNotIn("score",r);self.assertNotIn("debrief",r)
                with self.assertRaises(ValueError):s.olympiad_answer(a,"test-event",5,0)
            s.olympiad_visibility("a","test-event",True)
            with self.assertRaises(ValueError):s.olympiad_results("b","test-event")
            now[0]+=900
            self.assertEqual(s.olympiad_status("a","test-event")["score"],6)
            r=s.olympiad_results("b","test-event")
            self.assertEqual(r["participants"],1);self.assertNotIn("actor",r["standings"][0])
            s.olympiad_visibility("b","test-event",True)
            self.assertEqual([r["rank"] for r in s.olympiad_results("a","test-event")["standings"]],[1,1])
            self.assertEqual(s.passport("a")["olympiad_completed"],1)
            s.erase("a")
            self.assertEqual(s.olympiad_results("b","test-event")["participants"],1)
            with self.assertRaises(ValueError):s.olympiad_join("c","test-event")
    def test_cancel_and_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("a","initiate")
            s.olympiad_publish("cancel-me","Cancelled event",15)
            s.olympiad_join("a","cancel-me")
            s.olympiad_cancel("cancel-me")
            self.assertTrue(s.olympiad_status("a","cancel-me")["cancelled"])
            with self.assertRaises(ValueError):s.olympiad_answer("a","cancel-me",0,0)
            with self.assertRaises(ValueError):s.olympiad_publish("cancel-me","Duplicate",15)

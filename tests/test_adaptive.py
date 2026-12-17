import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.adaptive import Adaptive
from hive.community.grok import Grok

class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"test.db";self.now=10000000
        self.s=Adaptive(self.path,lambda:self.now)
        self.s.enroll("1","initiate")
    def test_adapt_and_review(self):
        self.s.submit("1","risk-001-v1",0)
        self.assertEqual(self.s.next_mission("1").id,"arena-001-v1")
        with self.assertRaises(ValueError):self.s.review("1","risk-001-v1",1)
        self.now+=86400
        self.assertEqual(self.s.recommend("1")["mode"],"review")
        self.assertTrue(self.s.review("1","risk-001-v1",1)["correct"])
        self.assertEqual(self.s.passport("1")["points"],0)
        with self.assertRaises(ValueError):self.s.review("1","risk-001-v1",1)
    def test_branch_and_restart(self):
        self.assertEqual(self.s.scenario("1")["node"],"open")
        self.s.move("1",0,1)
        with self.assertRaises(ValueError):self.s.move("1",0,0)
        s=Adaptive(self.path)
        self.assertEqual(s.scenario("1")["node"],"stress")
        self.assertEqual(s.move("1",1,0)["node"],"recover")
        with self.assertRaises(ValueError):s.move("1",2,0)
        self.s.erase("1");self.s.enroll("1","initiate")
        self.assertEqual(self.s.scenario("1")["revision"],0)
    def test_parallel_choices(self):
        self.s.scenario("1")
        def move(_):
            try:self.s.move("1",0,0);return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=6) as pool:self.assertEqual(sum(pool.map(move,range(10))),1)
    def test_collective_matched(self):
        self.s.create_question("q","test","https://example.org",self.now+10)
        for x in range(1,6):
            self.s.enroll(str(x),"initiate");self.s.forecast(str(x),"q",80)
        self.assertEqual(self.s.collective()["events"],0)
        self.now+=10;self.s.resolve("q",1,"https://example.org")
        self.assertAlmostEqual(self.s.collective()["crowd_brier"],.04)
        self.s.erase("5");self.assertEqual(self.s.collective()["events"],0)
    def test_grok_payload_and_quota(self):
        seen=[]
        def send(key,payload):
            seen.append(payload)
            return {"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"Educational response"}]}]}
        g=Grok(self.s,"test","grok-4.3",1,send,lambda:self.now)
        with self.assertRaises(ValueError):g.explain("1","oracle","risk-001-v1")
        self.s.submit("1","risk-001-v1",1)
        self.assertEqual(g.explain("1","oracle","risk-001-v1")["text"],"Educational response")
        self.assertFalse(seen[0]["store"]);self.assertNotIn("tools",seen[0])
        with self.assertRaises(ValueError):g.explain("1","oracle","risk-001-v1")
    def test_failure_not_refunded(self):
        def fail(*args):raise OSError()
        self.s.submit("1","risk-001-v1",1)
        g=Grok(self.s,"test","grok-4.3",1,fail,lambda:self.now)
        with self.assertRaisesRegex(ValueError,"unavailable"):g.explain("1","oracle","risk-001-v1")
        with self.assertRaisesRegex(ValueError,"quota"):g.explain("1","oracle","risk-001-v1")

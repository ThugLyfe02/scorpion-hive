import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.grok import Grok

class CouncilTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Research(Path(d.name)/"db")
        self.s.enroll("private-member-id","initiate")
        self.s.submit("private-member-id","risk-001-v1",1)
    def test_blind_durable_and_quota(self):
        calls=[]
        def send(key,payload):
            calls.append(payload)
            answer=1 if len(calls)==1 else 0
            return {"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":'{"answer":'+str(answer)+',"confidence":80}'}]}]}
        g=Grok(self.s,"fixture","grok-test",10,send)
        r=g.council("private-member-id","risk-001-v1")
        self.assertFalse(r["agreement"])
        self.assertEqual(sum(x["correct"] for x in r["roles"]),1)
        for p in calls:
            self.assertNotIn("private-member-id",str(p))
            self.assertNotIn("Reference lesson",str(p))
            self.assertNotIn("A fall from 100",str(p))
        self.assertEqual(Grok(self.s,"fixture","grok-test",10,send).council_result("private-member-id","risk-001-v1"),r)
        with self.assertRaises(ValueError):g.council("private-member-id","risk-001-v1")
        with self.assertRaises(ValueError):g.arena("private-member-id","risk-001-v1")
        self.assertEqual(len(calls),2)
        self.s.erase("private-member-id")
        with self.s.tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM ai_council").fetchone()[0],0)
    def test_fail_closed_and_concurrent(self):
        calls=[]
        def send(*args):
            calls.append(1)
            return {"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":'{"answer":true,"confidence":90}'}]}]}
        g=Grok(self.s,"fixture","grok-test",10,send)
        def try_run(_):
            try:return g.council("private-member-id","risk-001-v1")
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(try_run,range(4)))
        self.assertEqual(len([r for r in results if r]),1)
        r=g.council_result("private-member-id","risk-001-v1")
        self.assertIsNone(r["agreement"])
        self.assertTrue(all(x["state"]=="unavailable" and x["correct"] is None for x in r["roles"]))
        self.assertEqual(len(calls),2)

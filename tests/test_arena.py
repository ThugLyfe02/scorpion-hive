import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.community.grok import Grok

class ArenaTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Research(Path(d.name)/"db");self.s.enroll("a","initiate")
        self.s.submit("a","risk-001-v1",1)
    def test_model_no_answer_leak_and_no_reroll(self):
        calls=[]
        def send(key,payload):
            calls.append(payload)
            return {"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"1"}]}]}
        g=Grok(self.s,"test","grok-test",10,send)
        r=g.arena("a","risk-001-v1")
        self.assertTrue(r["model_correct"]);self.assertTrue(r["human_correct"])
        self.assertNotIn("Reference lesson",str(calls[0]))
        self.assertNotIn("A fall from 100",str(calls[0]))
        self.assertEqual(g.arena_result("a","risk-001-v1"),r)
        with self.assertRaises(ValueError):g.arena("a","risk-001-v1")
        self.assertEqual(len(calls),1)
    def test_provider_failure_is_not_a_loss(self):
        g=Grok(self.s,"test","grok-test",10,lambda *args:{"status":"failed"})
        r=g.arena("a","risk-001-v1")
        self.assertEqual(r["state"],"unavailable");self.assertIsNone(r["model_correct"])
        with self.assertRaises(ValueError):g.arena("a","risk-001-v1")

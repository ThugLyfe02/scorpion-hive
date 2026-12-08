import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.community.olympiad import PACKS
from hive.community.grok import Grok

class DuelTest(unittest.TestCase):
    def test_live_transport_contract_and_shared_quota(self):
        with tempfile.TemporaryDirectory() as d:
            now=[1000];s=Research(Path(d)/"db",lambda:now[0]);s.enroll("private-member","initiate")
            s.olympiad_publish("event-one","Test event",15);s.olympiad_join("private-member","event-one")
            for n,q in enumerate(PACKS["genesis-v1"]):s.olympiad_answer("private-member","event-one",n,q.answer)
            calls=[]
            def send(key,payload):
                calls.append(payload)
                return {"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"1"}]}]}
            g=Grok(s,"fixture","grok-test",2,send,lambda:now[0])
            with self.assertRaises(ValueError):g.olympiad_duel("private-member","event-one",0)
            now[0]+=900
            r=g.olympiad_duel("private-member","event-one",0)
            self.assertTrue(r["human_correct"]);self.assertTrue(r["model_correct"])
            self.assertNotIn("private-member",str(calls[0]));self.assertNotIn("3 × 2",str(calls[0]))
            self.assertEqual(g.olympiad_duel_result("private-member","event-one",0),r)
            with self.assertRaises(ValueError):g.olympiad_duel("private-member","event-one",0)
            g.olympiad_duel("private-member","event-one",1)
            with self.assertRaises(ValueError):g.olympiad_duel("private-member","event-one",2)
            self.assertEqual(len(calls),2)

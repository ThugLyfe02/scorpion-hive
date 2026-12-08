import tempfile
import unittest
from pathlib import Path
from hive.community.collective import Collective
from hive.community.grok import Grok

class CollectiveTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Collective(Path(d.name)/"db")
        self.s.enroll("1","initiate");self.s.enroll("2","forge")

    def test_transfer_gates_and_no_xp(self):
        self.assertIsNone(self.s.transfer_next("1"))
        with self.assertRaises(ValueError):self.s.transfer_answer("1","transfer-risk-v1",1)
        self.s.submit("1","risk-001-v1",0)
        self.assertNotIn("answer",self.s.transfer_next("1"))
        self.assertTrue(self.s.transfer_answer("1","transfer-risk-v1",1)["correct"])
        self.assertFalse(self.s.transfer_answer("1","transfer-risk-v1",0)["new"])
        self.assertEqual(self.s.passport("1")["points"],0)
        self.assertEqual(self.s.transfer_metrics(),[])

    def test_mutual_consent_and_reset(self):
        self.s.collaboration_set("1","risk","engineering")
        self.s.collaboration_set("2","engineering","risk")
        self.assertFalse(self.s.collaboration_request("1","2"))
        self.assertTrue(self.s.collaboration_matches("2")[0]["incoming"])
        self.assertTrue(self.s.collaboration_request("2","1"))
        self.assertTrue(self.s.collaboration_matches("1")[0]["mutual"])
        self.s.collaboration_off("2")
        self.assertEqual(self.s.collaboration_matches("1"),[])
        self.s.collaboration_set("2","engineering","risk")
        self.assertFalse(self.s.collaboration_matches("1")[0]["mutual"])

    def test_delivery_and_owner(self):
        f=self.s.feedback("1","feature","Add a useful research utility.")
        with self.assertRaises(ValueError):self.s.delivery_advance(f,"pr","https://github.com/ThugLyfe02/scorpion-hive/pull/2")
        self.assertTrue(self.s.delivery_advance(f,"accepted"))
        with self.assertRaises(ValueError):self.s.delivery_advance(f,"issue","https://evil.example/issue/2")
        self.s.delivery_advance(f,"issue","https://github.com/ThugLyfe02/scorpion-hive/issues/2")
        self.s.delivery_advance(f,"pr","https://github.com/ThugLyfe02/scorpion-hive/pull/2")
        self.assertFalse(self.s.delivery_advance(f,"pr","https://github.com/ThugLyfe02/scorpion-hive/pull/2"))
        with self.assertRaises(ValueError):self.s.delivery_advance(f,"pr","https://github.com/ThugLyfe02/scorpion-hive/pull/3")
        self.s.delivery_advance(f,"released","https://github.com/ThugLyfe02/scorpion-hive/commit/"+"a"*40)
        self.assertEqual(self.s.my_delivery("2"),[])
        self.assertEqual(self.s.my_delivery("1")[0]["state"],"released")
        self.s.erase("1")
        self.assertEqual(self.s.my_delivery("2"),[])

    def test_echo_consent(self):
        c=self.s.contribute("1","A robust observation needs evidence.","https://example.org")
        with self.assertRaises(ValueError):self.s.echo_draft(c)
        self.s.review_contribution("2",c,"accept","Evidence was reviewed.")
        self.s.review_contribution("3",c,"accept","Second reviewer checked evidence.")
        self.s.contribution_visibility("1",c,True)
        self.assertIn("Draft only",self.s.echo_draft(c)["caution"])
        self.s.contribution_visibility("1",c,False)
        with self.assertRaises(ValueError):self.s.echo_draft(c)

    def test_spectrum_atomic_quota_and_partial(self):
        calls=[]
        def send(key,payload):
            calls.append(payload)
            if len(calls)==2:raise OSError()
            return {"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"Perspective"}]}]}
        self.s.submit("1","risk-001-v1",1)
        g=Grok(self.s,"test","grok-4.3",2,send)
        results=g.spectrum("1","risk-001-v1")
        self.assertEqual(results[0]["text"],"Perspective")
        self.assertIsNone(results[1]["text"])
        self.assertEqual(len(calls),2)
        with self.assertRaises(ValueError):g.explain("1","oracle","risk-001-v1")
        self.assertEqual(len(calls),2)

    def test_spectrum_insufficient_capacity_sends_nothing(self):
        calls=[]
        self.s.submit("1","risk-001-v1",1)
        g=Grok(self.s,"test","grok-4.3",1,lambda *args:calls.append(args))
        with self.assertRaises(ValueError):g.spectrum("1","risk-001-v1")
        self.assertEqual(calls,[])

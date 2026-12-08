import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.forge import Forge,reproduce,PROBES

class ForgeTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Research(Path(d.name)/"db")
        self.s.enroll("private-member","initiate")
        self.f=self.s.feedback("private-member","usability","private body")
        self.forge=Forge(self.s,{1,2})
    def test_review_and_erasure(self):
        with self.assertRaises(ValueError):self.forge.prepare(1,self.f,"duplicate-xp")
        self.s.delivery_advance(self.f,"accepted")
        with self.assertRaises(ValueError):self.forge.prepare(3,self.f,"duplicate-xp")
        d=self.forge.prepare(1,self.f,"duplicate-xp")
        with self.assertRaises(ValueError):self.forge.export(1,self.f)
        with self.assertRaises(ValueError):self.forge.review(1,self.f,d)
        with self.assertRaises(ValueError):self.forge.review(2,self.f,"0"*64)
        self.forge.review(2,self.f,d)
        r=self.forge.export(1,self.f)
        self.assertNotIn("private-member",r);self.assertNotIn("private body",r)
        self.s.erase("private-member")
        with self.assertRaises(ValueError):self.forge.inspect(1,self.f)
    def test_probes_and_decline(self):
        for p in PROBES:self.assertTrue(reproduce(p)["contract_passed"])
        with self.assertRaises(ValueError):reproduce("arbitrary")
        self.s.delivery_advance(self.f,"accepted")
        d=self.forge.prepare(1,self.f,"session-replay")
        self.forge.review(2,self.f,d)
        self.s.delivery_advance(self.f,"declined")
        with self.assertRaises(ValueError):self.forge.export(1,self.f)

    def test_queue_private_and_new_probes(self):
        self.assertEqual(self.forge.queue(1)[0]["state"],"pending")
        self.s.delivery_advance(self.f,"accepted")
        self.forge.prepare(1,self.f,"relay-witness")
        r=self.forge.queue(2)[0]
        self.assertEqual(r["probe"],"relay-witness")
        self.assertNotIn("private",str(r))
        with self.assertRaises(ValueError):self.forge.queue(3)

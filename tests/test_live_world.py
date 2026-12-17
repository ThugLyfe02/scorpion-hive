import unittest
from hive.community.live_world import LiveWorld,TTL

class LiveWorldTest(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.w=LiveWorld(lambda:self.now)
        self.r=self.w.create("a","session-a",True);self.code=self.r["code"]
        self.b=self.w.join("b","session-b",self.code,True)
    def move(self,a,seq):
        r=self.w.snapshot(a,"session-"+a,self.code)
        for d in seq:
            self.now+=1
            r=self.w.step(a,"session-"+a,self.code,r["revision"],d)
        return r
    def test_real_cooperation_and_private_identity(self):
        self.assertNotIn("actor",str(self.r["players"]))
        self.assertFalse(self.r["gate_open"])
        with self.assertRaises(ValueError):self.w.snapshot("b","other",self.code)
        with self.assertRaises(ValueError):self.w.join("c","session-c",self.code,True)
        self.move("a","NE");r=self.move("b","SE");self.assertTrue(r["gate_open"])
        self.move("a","SSEEEEEEENN");self.move("b","NNEEEEEEESS")
        r=self.w.snapshot("a","session-a",self.code)
        self.assertEqual(r["collected"],[0,1])
        self.move("a","SSEE");r=self.move("b","NNEE")
        self.assertTrue(r["complete"]);self.assertEqual(self.w.status()["completed"],1)
    def test_stale_moves_rate_and_expiry(self):
        self.assertTrue(self.w.admit("a"));self.assertFalse(self.w.admit("a"))
        self.move("a","E")
        with self.assertRaises(ValueError):self.w.step("a","session-a",self.code,0,"E")
        self.assertEqual(self.w.status()["stale_steps"],1)
        self.now+=TTL
        with self.assertRaises(ValueError):self.w.snapshot("a","session-a",self.code)
        self.assertEqual(self.w.status()["rooms"],0)
    def test_consent_and_leave(self):
        with self.assertRaises(ValueError):self.w.create("c","session-c",False)
        self.w.leave("a","incorrect");self.assertEqual(self.w.status()["rooms"],1)
        self.w.leave("a","session-a")
        with self.assertRaises(ValueError):self.w.snapshot("b","session-b",self.code)

    def test_raid_requires_role_pads_and_both_pulses(self):
        self.w.leave("a")
        self.r=self.w.create("a","session-a",True,"raid");self.code=self.r["code"]
        self.w.join("b","session-b",self.code,True)
        self.move("a","NE");self.move("b","SE")
        self.move("a","SSEEEEEEENN");r=self.move("b","NNEEEEEEESS")
        self.assertTrue(r["raid"]["ready"]);self.assertEqual(r["raid"]["phase"],0)
        r=self.move("a","P");self.assertEqual(r["raid"]["locked"],[0])
        self.move("a","E");r=self.move("b","P")
        self.assertEqual(r["raid"]["phase"],0);self.assertEqual(r["raid"]["locked"],[1])
        r=self.move("a","WP");self.assertEqual(r["raid"]["phase"],1)
        self.move("a","EP");r=self.move("b","EP");self.assertEqual(r["raid"]["phase"],2)
        self.move("a","SP");r=self.move("b","NP");self.assertEqual(r["raid"]["phase"],3)
        self.move("a","SE");r=self.move("b","NE")
        self.assertTrue(r["complete"]);self.assertEqual(self.w.status()["completed"],1)
    def test_invalid_mode_refused(self):
        with self.assertRaises(ValueError):self.w.create("c","session-c",True,"arbitrary")

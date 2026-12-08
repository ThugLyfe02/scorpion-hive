import unittest
from hive.community.campus import Campus,blocked,LEASE

class CampusTest(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.c=Campus(lambda:self.now)
        self.r,self.a=self.c.join("a",None,"phantom",True)
        _,self.b=self.c.join("b",self.r.code,"aegis",True)
    def drive(self,p,mask,ticks):
        for _ in range(ticks):
            self.now+=.05;self.c.input(p,p.seq+1,mask);self.c.tick()
        self.now+=.05;self.c.input(p,p.seq+1,0)
    def test_movement_lease_and_stale_input(self):
        x=self.a.x;self.drive(self.a,8,10);self.assertGreater(self.a.x,x+80)
        self.assertFalse(self.c.input(self.a,self.a.seq,8))
        self.now+=LEASE+1;x=self.a.x;self.c.tick();self.assertEqual(self.a.x,x)
        self.drive(self.a,1,100);self.assertFalse(blocked(self.a.x,self.a.y))
        self.assertGreaterEqual(self.a.y,36)
        self.assertNotIn("actor",str(self.c.view(self.r,self.a)))
    def test_cooperation_from_physical_input(self):
        # Spawn A (140,320) -> (167,131); B (180,320) travels the
        # lower corridor, then crosses above the lower right barrier.
        self.drive(self.a,8,3);self.drive(self.a,1,21)
        self.drive(self.b,8,22);self.drive(self.b,1,21)
        self.drive(self.b,8,46);self.drive(self.b,2,42)
        self.assertFalse(blocked(self.b.x,self.b.y))
        self.assertLess(abs(self.a.x-170)+abs(self.a.y-130),8)
        self.assertLess(abs(self.b.x-790)+abs(self.b.y-510),8)
        self.a.mask=self.b.mask=0
        # Final approach already contributed occupied ticks.
        for _ in range(39-self.r.sync_ticks):self.c.tick()
        self.assertFalse(self.r.complete)
        self.c.tick();self.assertTrue(self.r.complete)
        self.c.tick();self.assertEqual(self.c.metrics["cooperative_completions"],1)
    def test_room_capacity_and_leave(self):
        with self.assertRaises(ValueError):self.c.join("a",None,"phantom",True)
        with self.assertRaises(ValueError):self.c.join("c",self.r.code,"phantom",False)
        for a in ("c","d"):self.c.join(a,self.r.code,"phantom",True)
        with self.assertRaises(ValueError):self.c.join("e",self.r.code,"phantom",True)
        self.c.leave("a");self.assertEqual(len(self.r.pilots),3)
        for a in ("b","c","d"):self.c.leave(a)
        self.assertEqual(self.c.status()["rooms"],0)

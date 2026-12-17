import unittest
from types import SimpleNamespace
from hive.community.eclipse import Eclipse,NODES,HOLD,COOLDOWN,WARNING
from hive.community.campus import Campus,blocked

class EclipseTest(unittest.TestCase):
    def setUp(self):
        self.e=Eclipse()
        self.p={a:SimpleNamespace(slot=i,x=0,y=0) for i,a in enumerate(("a","b"))}

    def position(self,phase):
        for p,(x,y) in zip(self.p.values(),NODES[phase]):
            p.x,p.y=x,y

    def test_three_phase_clear_and_terminal_state(self):
        for i in range(3):
            self.position(i)
            for _ in range(COOLDOWN):self.e.tick(self.p)
            for p in self.p.values():p.y+=82
            for _ in range(WARNING):self.e.tick(self.p)
            self.position(i)
            for _ in range(HOLD-COOLDOWN):self.e.tick(self.p)
            # A second warning may begin before the charge is complete.
        self.assertEqual(self.e.state,"victory")
        self.assertEqual(self.e.attempts,1)
        self.assertEqual(self.e.view(self.p)["phase"],3)
        before=self.e.view(self.p)
        self.e.tick(self.p)
        self.assertEqual(before,self.e.view(self.p))

    def test_telegraph_dodge_and_recovery(self):
        self.position(0)
        for _ in range(COOLDOWN):self.e.tick(self.p)
        self.assertEqual(len(self.e.warning),2)
        for p in self.p.values():p.y+=82
        for _ in range(WARNING):self.e.tick(self.p)
        self.assertEqual(self.e.hp,{"a":3,"b":3})
        self.e.hp["a"]=0
        self.p["a"].x=self.p["b"].x
        self.p["a"].y=self.p["b"].y
        self.e.tick(self.p)
        self.assertEqual(self.e.hp["a"],1)
        self.assertEqual(self.e.revives,1)

    def test_solo_and_disconnect_cannot_charge(self):
        self.position(0)
        self.e.tick({"a":self.p["a"]})
        self.assertEqual(self.e.state,"dormant")
        self.e.tick(self.p)
        old=self.e.charge
        for _ in range(100):self.e.tick({"a":self.p["a"]})
        self.assertEqual(self.e.charge,old)
        self.assertFalse(self.e.warning)

    def test_all_nodes_and_dodge_targets_clear_geometry(self):
        for pair in NODES:
            for x,y in pair:self.assertFalse(blocked(x,y))

    def test_campus_exposes_room_local_victory_once(self):
        c=Campus();r,a=c.join("a",None,"phantom",True)
        _,b=c.join("b",r.code,"aegis",True)
        self.assertIsNone(c.view(r,a)["eclipse"])
        r.complete=True
        for phase in range(3):
            for p,(x,y) in zip((a,b),NODES[phase]):p.x,p.y=x,y
            for _ in range(COOLDOWN):c.tick()
            for p in (a,b):p.y+=82
            for _ in range(WARNING):c.tick()
            for p,(x,y) in zip((a,b),NODES[phase]):p.x,p.y=x,y
            for _ in range(HOLD-COOLDOWN):c.tick()
        c.tick()
        self.assertEqual(c.view(r,a)["eclipse"]["state"],"victory")
        self.assertEqual(c.metrics["eclipse_victories"],1)
        self.assertFalse(r.persisted)

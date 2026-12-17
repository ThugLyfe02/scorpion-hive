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

    def test_full_encounter_with_direction_inputs_and_collision(self):
        from collections import deque
        from math import hypot
        now=100.
        c=Campus(lambda:now);r,a=c.join("a",None,"phantom",True)
        _,b=c.join("b",r.code,"aegis",True)
        # Existing relay has separate physical-input qualification.
        r.complete=True
        def route(p,target):
            origin=(p.x,p.y);q=deque([(origin,0)]);seen={origin}
            while q:
                (x,y),first=q.popleft()
                if hypot(x-target[0],y-target[1])<=12:return first
                for m,dx,dy in ((1,0,-9),(2,0,9),(4,-9,0),(8,9,0)):
                    v=(x+dx,y+dy)
                    if v in seen or blocked(*v):continue
                    seen.add(v);q.append((v,first or m))
            return 0
        for _ in range(750):
            e=r.eclipse
            if e.state=="victory":break
            targets=list(NODES[e.phase])
            if e.warning:
                for i,p in enumerate((a,b)):
                    if any(hypot(p.x-x,p.y-y)<=76 for x,y in e.warning):
                        x,y=targets[i]
                        options=((x,y+100),(x,y-100),(x+100,y),(x-100,y))
                        targets[i]=next((v for v in options if not blocked(*v) and
                           all(hypot(v[0]-wx,v[1]-wy)>80 for wx,wy in e.warning)),targets[i])
                    else:targets[i]=(p.x,p.y)
            now+=.05
            for p,target in zip((a,b),targets):
                self.assertTrue(c.input(p,p.seq+1,route(p,target)))
            c.tick()
            self.assertFalse(blocked(a.x,a.y) or blocked(b.x,b.y))
        self.assertEqual(r.eclipse.state,"victory")
        self.assertEqual(r.eclipse.blast_hits,0)
        self.assertEqual(c.metrics["eclipse_victories"],1)

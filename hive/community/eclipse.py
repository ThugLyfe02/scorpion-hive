"""ECLIPSE: deterministic room-local cooperative encounter.
No rewards, client clocks, external tools, or persistent combat claims.
"""
from dataclasses import dataclass, field
from math import hypot

NODES = (((260,130),(700,510)), ((480,150),(480,490)), ((170,490),(790,150)))
PHASE_NAMES = ("Sundering","Refraction","Event horizon")
HOLD = 36
WARNING = 16
COOLDOWN = 16
RANGE = 30
BLAST = 64
MAX_HP = 3

def near(p, point, radius):
    return hypot(p.x-point[0],p.y-point[1]) <= radius

@dataclass
class Eclipse:
    phase: int = 0
    charge: int = 0
    state: str = "dormant"
    hp: dict = field(default_factory=dict)
    charge_pair: tuple = ()
    warning: tuple = ()
    countdown: int = COOLDOWN
    elapsed: int = 0
    revives: int = 0
    blast_hits: int = 0
    attempts: int = 0

    def tick(self, pilots):
        if self.state == "victory":
            return
        # Identity keys and health live only in the room. A parked pilot is
        # absent from combat and never counts toward a synchronized attack.
        for actor in pilots:
            self.hp.setdefault(actor, MAX_HP)
        live = {a:p for a,p in pilots.items() if self.hp[a]>0}
        nodes = NODES[self.phase]
        left = sorted(a for a,p in live.items() if near(p,nodes[0],RANGE))
        right = sorted(a for a,p in live.items() if near(p,nodes[1],RANGE))
        pair = next(((a,b) for a in left for b in right if a!=b), ())
        if self.state == "dormant":
            if not pair:
                return
            self.state = "active"
            self.attempts += 1
        if len(pilots)<2:
            # Freeze mechanics rather than punish a crew for disconnects.
            self.warning=()
            self.countdown=COOLDOWN
            self.charge_pair=()
            return
        self.elapsed += 1
        for actor,p in pilots.items():
            if self.hp[actor]==0 and any(near(q,(p.x,p.y),24) for q in live.values()):
                self.hp[actor]=1
                self.revives+=1
        if pair:
            self.charge = min(HOLD, self.charge + 1)
            self.charge_pair = pair
        else:
            self.charge_pair=()
        self.countdown -= 1
        if self.countdown <= 0:
            if self.warning:
                for actor,p in live.items():
                    if any(near(p,point,BLAST) for point in self.warning):
                        self.hp[actor]-=1
                        self.blast_hits+=1
                self.warning=()
                self.countdown=COOLDOWN
            else:
                # Lock telegraphs to real locations; moving avoids the blast.
                self.warning=tuple((round(p.x),round(p.y)) for p in live.values())
                self.countdown=WARNING
        if not any(self.hp[a]>0 for a in pilots):
            self.phase=self.charge=0
            self.state="dormant"
            self.warning=self.charge_pair=()
            self.countdown=COOLDOWN
            self.hp={a:MAX_HP for a in pilots}
            return
        if self.charge>=HOLD:
            self.charge=0
            self.warning=self.charge_pair=()
            self.countdown=COOLDOWN
            if self.phase==len(NODES)-1:
                self.state="victory"
            else:
                self.phase+=1

    def view(self, pilots):
        return {"state":self.state,"phase":self.phase+1,
                "name":PHASE_NAMES[self.phase],"nodes":NODES[self.phase],
                "charge":self.charge,"target":HOLD,"range":RANGE,
                "warning":self.warning,"warning_ticks":self.countdown if self.warning else 0,
                "blast":BLAST,"health":{p.slot:self.hp.get(a,MAX_HP) for a,p in pilots.items()},
                "revives":self.revives,"attempts":self.attempts}

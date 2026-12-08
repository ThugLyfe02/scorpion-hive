"""HIVE LIVE: ephemeral two-member cooperative puzzle, server-owned movement.

Called only by authenticated Terminal handlers on the aiohttp event loop.
No member identities returned to peers, chat, money, official XP, or persistent
movement history. A room is private by code, but participants may share it.
"""
import secrets
import time
import re
from collections import OrderedDict
from dataclasses import dataclass,field

WIDTH,HEIGHT=13,9
WALLS=frozenset((6,y) for y in range(9) if y!=4)
GATE=(6,4)
PLATES=((2,2),(2,6))
SPAWNS=((1,3),(1,5))
CORES=((9,2),(9,6))
EXIT=(11,4)
TTL=30
MAX_ROOMS=8
MOVES={"N":(0,-1),"S":(0,1),"E":(1,0),"W":(-1,0),"H":(0,0)}
RAID_PADS=(((9,2),(9,6)),((10,2),(10,6)),((10,3),(10,5)))
MODES=frozenset(("twin","raid"))
CODE=re.compile(r"[0-9a-f]{16}")

@dataclass
class Player:
    slot:int
    pos:tuple
    seen:float
    binding:str
    revision:int=0
    last_move:float=-1e9

@dataclass
class Room:
    code:str
    players:dict=field(default_factory=dict)
    gate:bool=False
    collected:set=field(default_factory=set)
    complete:bool=False
    mode:str="twin"
    phase:int=0
    locked:set=field(default_factory=set)

class LiveWorld:
    def __init__(self,clock=time.monotonic):
        self.clock=clock
        self.rooms={}
        self.limits=OrderedDict()
        self.metrics={"created":0,"completed":0,"accepted_steps":0,"stale_steps":0,"rate_limited":0}
    def prune(self):
        now=self.clock()
        for code,r in list(self.rooms.items()):
            # Any departure invalidates the shared puzzle rather than allowing
            # a replacement to inherit another player's progress.
            if not r.players or any(now-p.seen>=TTL for p in r.players.values()):
                del self.rooms[code]
        while self.limits and (len(self.limits)>512 or next(iter(self.limits.values()))<now-60):
            self.limits.popitem(last=False)
    def admit(self,actor):
        self.prune();now=self.clock()
        old=self.limits.get(actor)
        if old is not None and now-old<.75:
            self.metrics["rate_limited"]+=1
            return False
        self.limits[actor]=now;self.limits.move_to_end(actor)
        while len(self.limits)>512:self.limits.popitem(last=False)
        return True
    def leave(self,actor,binding=None):
        for code,r in list(self.rooms.items()):
            p=r.players.get(actor)
            if p and (binding is None or p.binding==binding):del self.rooms[code]
    def _find(self,actor,binding,code):
        self.prune()
        if not isinstance(code,str) or not CODE.fullmatch(code):raise ValueError("Invalid crew code.")
        r=self.rooms.get(code);p=r.players.get(actor) if r else None
        if not p or p.binding!=binding:raise ValueError("Join the room from this session first.")
        return r,p
    def _view(self,r,p):
        return {"code":r.code,"mode":r.mode,"raid":({"phase":r.phase,"total":len(RAID_PADS),"pads":RAID_PADS[r.phase] if r.phase<len(RAID_PADS) else [],"locked":sorted(r.locked),"ready":len(r.collected)==len(CORES)} if r.mode=="raid" else None),"width":WIDTH,"height":HEIGHT,"walls":sorted(WALLS),"gate":GATE,
            "gate_open":r.gate,"plates":PLATES,"cores":CORES,"collected":sorted(r.collected),"exit":EXIT,
            "players":[{"slot":v.slot,"x":v.pos[0],"y":v.pos[1]} for v in sorted(r.players.values(),key=lambda v:v.slot)],
            "you":p.slot,"revision":p.revision,"complete":r.complete,"ttl_seconds":TTL,
            "qualification":"Shared educational puzzle; transient pseudonymous presence, no verified personal score."}
    def create(self,actor,binding,consent,mode="twin"):
        if consent is not True:raise ValueError("Explicit presence consent required.")
        if not isinstance(mode,str) or mode not in MODES:raise ValueError("Unknown room mode.")
        self.prune()
        if any(actor in r.players for r in self.rooms.values()):raise ValueError("Leave your current room first.")
        if len(self.rooms)>=MAX_ROOMS:raise ValueError("Shared world capacity reached.")
        code=secrets.token_hex(8);p=Player(0,SPAWNS[0],self.clock(),binding);r=Room(code,{actor:p},mode=mode)
        self.rooms[code]=r;self.metrics["created"]+=1
        return self._view(r,p)
    def join(self,actor,binding,code,consent):
        if consent is not True:raise ValueError("Explicit presence consent required.")
        self.prune()
        if not isinstance(code,str) or not CODE.fullmatch(code):raise ValueError("Invalid crew code.")
        r=self.rooms.get(code)
        if not r:raise ValueError("Room unavailable.")
        if actor in r.players:
            p=r.players[actor]
            if p.binding!=binding:raise ValueError("Already connected using another session.")
            p.seen=self.clock();return self._view(r,p)
        if len(r.players)!=1 or r.complete or any(actor in q.players for q in self.rooms.values()):
            raise ValueError("Room unavailable.")
        p=Player(1,SPAWNS[1],self.clock(),binding);r.players[actor]=p
        return self._view(r,p)
    def snapshot(self,actor,binding,code):
        r,p=self._find(actor,binding,code);p.seen=self.clock();return self._view(r,p)
    def step(self,actor,binding,code,revision,move):
        r,p=self._find(actor,binding,code);now=self.clock()
        if type(revision) is not int or revision!=p.revision:
            self.metrics["stale_steps"]+=1;raise ValueError("Stale movement revision.")
        if not isinstance(move,str) or (move not in MOVES and move!="P") or now-p.last_move<.75 or r.complete or len(r.players)!=2:
            raise ValueError("Movement unavailable.")
        if move=="P":
            if r.mode!="raid" or len(r.collected)!=len(CORES) or r.phase>=len(RAID_PADS):
                raise ValueError("Shield synchronization unavailable.")
            if p.pos!=RAID_PADS[r.phase][p.slot] or p.slot in r.locked:
                raise ValueError("Reach your assigned relay pad before locking a pulse.")
            r.locked.add(p.slot);n=p.pos
            if len(r.locked)==2:
                # Each lock is bound to the current phase and physical position.
                # Moving off a pad revokes the lock before another can complete it.
                r.phase+=1;r.locked.clear()
        else:
            dx,dy=MOVES[move];n=(p.pos[0]+dx,p.pos[1]+dy)
            if not 0<=n[0]<WIDTH or not 0<=n[1]<HEIGHT or n in WALLS or (n==GATE and not r.gate):
                raise ValueError("Path blocked.")
            if n!=p.pos:r.locked.discard(p.slot)
        p.pos=n;p.revision+=1;p.seen=now;p.last_move=now;self.metrics["accepted_steps"]+=1
        positions={v.pos for v in r.players.values()}
        if all(q in positions for q in PLATES):r.gate=True
        if r.gate:
            for i,c in enumerate(CORES):
                if n==c:r.collected.add(i)
        if len(r.collected)==len(CORES) and (r.mode=="twin" or r.phase==len(RAID_PADS)) and all(v.pos==EXIT for v in r.players.values()):
            r.complete=True;self.metrics["completed"]+=1
        return self._view(r,p)
    def status(self):
        self.prune()
        return {"rooms":len(self.rooms),"players":sum(len(r.players) for r in self.rooms.values()),**self.metrics}

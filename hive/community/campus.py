"""GENESIS LIVE PRIME: small, ephemeral, authoritative continuous world.

The aiohttp event loop exclusively owns room state. Clients supply direction
bits, never coordinates, elapsed time, collision outcomes or rewards.
"""
import asyncio
import hashlib
from .campus_checkpoint import CampusCheckpoint
from .eclipse import Eclipse
import math
import re
import secrets
import time
from dataclasses import dataclass, field
from aiohttp import web, WSMsgType

WIDTH,HEIGHT=960,640
RADIUS=12
STEP=.05
SPEED=180
LEASE=.40
RECONNECT_TTL=20
MAX_ROOMS=4
MAX_PEERS=4
MAX_SOCKETS=20
WALLS=((0,0,960,24),(0,616,960,24),(0,24,24,592),(936,24,24,592),
       (320,24,32,220),(608,396,32,220),(420,266,120,108))
PADS=((170,130),(790,510))
CODE=re.compile(r"[0-9a-f]{16}")

def blocked(x,y):
    return any((x-max(a,min(x,a+w)))**2+(y-max(b,min(y,b+h)))**2<RADIUS**2 for a,b,w,h in WALLS)

@dataclass
class Pilot:
    slot:int
    x:float
    y:float
    suit:str
    seq:int=-1
    mask:int=0
    until:float=0
    next_input:float=0
    binding:str=""

@dataclass
class Room:
    code:str
    pilots:dict=field(default_factory=dict)
    sync_ticks:int=0
    complete:bool=False
    ticks:int=0
    occupants:tuple=()
    persisted:bool=False
    witnesses:tuple=()
    parked:dict=field(default_factory=dict)
    eclipse:Eclipse=field(default_factory=Eclipse)

class Campus:
    def __init__(self,clock=time.monotonic):
        self.clock=clock
        self.rooms={}
        self.sockets=set()
        self.districts=[]
        self.metrics={"rooms_created":0,"connections":0,"inputs":0,"rejected":0,"cooperative_completions":0,"ticks":0}
    def prune(self):
        now=self.clock()
        for code,r in list(self.rooms.items()):
            for actor,(_,expiry) in list(r.parked.items()):
                if expiry<=now:del r.parked[actor]
            if not r.pilots and not r.parked:del self.rooms[code]
    def park(self,actor,pilot):
        # Only a previously authenticated interrupted transport can park.
        self.prune()
        for r in self.rooms.values():
            if r.pilots.get(actor) is pilot:
                pilot.mask=0;pilot.until=0;pilot.seq=-1;pilot.next_input=0
                del r.pilots[actor];r.parked[actor]=(pilot,self.clock()+RECONNECT_TTL)
                r.sync_ticks=0 if not r.complete else r.sync_ticks
                self.metrics["parked"]=self.metrics.get("parked",0)+1
                return True
        return False
    def resume(self,actor,code,binding,consent,suit):
        self.prune()
        if consent is not True or not isinstance(code,str) or not CODE.fullmatch(code) or not binding:
            raise ValueError("Invalid reconnect request.")
        room=self.rooms.get(code);parked=room.parked.get(actor) if room else None
        if not parked or parked[0].binding!=binding:raise ValueError("Reconnect lease unavailable.")
        p=parked[0]
        # No client-selected position or old input. The original slot is reserved.
        del room.parked[actor];p.mask=0;p.until=0;p.seq=-1;p.next_input=0;p.suit=suit
        room.pilots[actor]=p;self.metrics["resumed"]=self.metrics.get("resumed",0)+1
        return room,p
    def join(self,actor,code,suit,consent,binding=""):
        if consent is not True:raise ValueError("Presence consent required.")
        self.prune()
        if any(actor in r.pilots or actor in r.parked for r in self.rooms.values()):raise ValueError("Already connected.")
        if code is None:
            if len(self.rooms)>=MAX_ROOMS:raise ValueError("Campus capacity reached.")
            code=secrets.token_hex(8);room=Room(code);self.rooms[code]=room;self.metrics["rooms_created"]+=1
        elif not isinstance(code,str) or not CODE.fullmatch(code) or code not in self.rooms:
            raise ValueError("Room unavailable.")
        else:room=self.rooms[code]
        if len(room.pilots)+len(room.parked)>=MAX_PEERS:raise ValueError("Room full.")
        slot=next(i for i in range(MAX_PEERS) if all(p.slot!=i for p in list(room.pilots.values())+[v[0] for v in room.parked.values()]))
        p=Pilot(slot,140+slot*40,320,suit,binding=binding)
        room.pilots[actor]=p;self.metrics["connections"]+=1
        return room,p
    def leave(self,actor,expected=None):
        for code,r in list(self.rooms.items()):
            p=r.pilots.get(actor)
            if p is not None and (expected is None or p is expected):
                del r.pilots[actor];r.sync_ticks=0 if not r.complete else r.sync_ticks
            if expected is None:r.parked.pop(actor,None)
            if not r.pilots and not r.parked:del self.rooms[code]
    def input(self,p,seq,mask):
        now=self.clock()
        if type(seq) is not int or not p.seq<seq<=2**31-1 or type(mask) is not int or not 0<=mask<=15 or now<p.next_input:
            self.metrics["rejected"]+=1;return False
        p.seq=seq;p.mask=mask;p.until=now+LEASE;p.next_input=now+.045
        self.metrics["inputs"]+=1;return True
    def tick(self):
        self.prune();now=self.clock();self.metrics["ticks"]+=1
        for r in self.rooms.values():
            r.ticks+=1
            for actor,p in r.pilots.items():
                mask=p.mask if now<p.until and r.eclipse.hp.get(actor,3)>0 else 0
                dx=int(bool(mask&8))-int(bool(mask&4));dy=int(bool(mask&2))-int(bool(mask&1))
                m=math.hypot(dx,dy) or 1
                x=p.x+dx/m*SPEED*STEP;y=p.y+dy/m*SPEED*STEP
                if not blocked(x,p.y):p.x=x
                if not blocked(p.x,y):p.y=y
            if r.complete:
                r.eclipse.hp={a:hp for a,hp in r.eclipse.hp.items() if a in r.pilots or a in r.parked}
                previous=r.eclipse.state
                r.eclipse.tick(r.pilots)
                if previous!="victory" and r.eclipse.state=="victory":
                    self.metrics["eclipse_victories"]=self.metrics.get("eclipse_victories",0)+1
            present=[sorted(a for a,p in r.pilots.items() if math.hypot(p.x-x,p.y-y)<=27) for x,y in PADS]
            pair=next(((a,b) for a in present[0] for b in present[1] if a!=b),())
            if not r.complete:
                # Exactly the same pair must hold both pads for all 40 ticks.
                r.sync_ticks=r.sync_ticks+1 if pair and pair==r.occupants else int(bool(pair))
                r.occupants=pair
                if r.sync_ticks>=40:
                    r.complete=True;r.witnesses=tuple(r.pilots[a] for a in pair);self.metrics["cooperative_completions"]+=1
    def view(self,r,p):
        return {"type":"snapshot","code":r.code,"you":p.slot,"tick":r.ticks,"ack":p.seq,
                "players":[{"slot":v.slot,"x":round(v.x,2),"y":round(v.y,2),"suit":v.suit} for v in sorted(r.pilots.values(),key=lambda p:p.slot)],
                "progress":min(40,r.sync_ticks),"complete":r.complete,"recorded":r.persisted,"districts":self.districts,"eclipse":r.eclipse.view(r.pilots) if r.complete else None}
    def status(self):
        return {**self.metrics,"rooms":len(self.rooms),"players":sum(len(r.pilots) for r in self.rooms.values()),"sockets":len(self.sockets),"reserved_slots":sum(len(r.parked) for r in self.rooms.values())}

def install_campus(app,store,check_member):
    campus=Campus()
    checkpoints=CampusCheckpoint(store)
    def observe():store._campus_observation=(time.monotonic(),campus.status())
    async def life(app):
        # Restore only neutral, unexpired session-bound positions; no reward state.
        for row in await asyncio.to_thread(checkpoints.load):
            room=campus.rooms.setdefault(row['code'],Room(row['code']))
            p=Pilot(row['slot'],row['x'],row['y'],row['suit'],binding=row['binding'])
            room.parked[row['actor']]=(p,campus.clock()+min(RECONNECT_TTL,row['remaining']))
        async def ticker():
            while True:
                await asyncio.sleep(STEP)
                campus.tick()
                if campus.metrics["ticks"]%20==0:observe()
        async def persist():
            while True:
                await asyncio.sleep(1)
                try:
                    rows=[]
                    for room in campus.rooms.values():
                        for actor,p in room.pilots.items():
                            rows.append((actor,room.code,p.slot,p.x,p.y,p.suit,p.binding,RECONNECT_TTL))
                        for actor,(p,expiry) in room.parked.items():
                            rows.append((actor,room.code,p.slot,p.x,p.y,p.suit,p.binding,max(0,expiry-campus.clock())))
                    await asyncio.to_thread(checkpoints.save,rows)
                except Exception:
                    campus.metrics['checkpoint_errors']=campus.metrics.get('checkpoint_errors',0)+1
                if campus.rooms:
                    try:campus.districts=await asyncio.to_thread(store.campus_districts)
                    except Exception:campus.districts=[]
                for room in tuple(campus.rooms.values()):
                    if room.complete and not room.persisted:
                        # Persist only participants who actually held the relay.
                        # No motion records. Recheck membership before writing.
                        try:
                            if not all(room.pilots.get(a) is p for a,p in zip(room.occupants,room.witnesses)):continue
                            checks=await asyncio.gather(*(asyncio.wait_for(check_member(a),3) for a in room.occupants))
                            if all(checks) and all(room.pilots.get(a) is p for a,p in zip(room.occupants,room.witnesses)):
                                await asyncio.to_thread(store.record_convergence,room.occupants,tuple(p.binding for p in room.witnesses))
                                room.persisted=True
                        except Exception:
                            # Fail closed, retain the room-local outcome, retry boundedly.
                            campus.metrics["persistence_errors"]=campus.metrics.get("persistence_errors",0)+1
        tasks=[asyncio.create_task(ticker()),asyncio.create_task(persist())]
        try:yield
        finally:
            for task in tasks:task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
    app.cleanup_ctx.append(life)
    async def shutdown(app):
        await asyncio.gather(*(ws.close(code=1001,message=b"Server shutdown") for ws in tuple(campus.sockets)),return_exceptions=True)
    app.on_shutdown.append(shutdown)

    async def socket(request):
        # Browser bearer token is supplied in the initial message, never URL.
        # No cookie authentication or cross-origin credential reliance.
        if len(campus.sockets)>=MAX_SOCKETS:return web.Response(status=429)
        ws=web.WebSocketResponse(max_msg_size=1024,heartbeat=15,compress=False,autoclose=False)
        campus.sockets.add(ws);actor=None;pilot=None
        tasks=[];recoverable=False
        try:
            await ws.prepare(request)
            message=await asyncio.wait_for(ws.receive(),5)
            if message.type!=WSMsgType.TEXT:raise ValueError("Invalid handshake.")
            hello=message.json()
            if not isinstance(hello,dict) or set(hello) not in ({"token","code","consent"},{"token","code","consent","resume"}) or ("resume" in hello and type(hello["resume"]) is not bool):raise ValueError("Invalid handshake.")
            token=hello["token"]
            actor=await asyncio.to_thread(store.terminal_actor,token)
            if not await asyncio.wait_for(check_member(actor),5):raise ValueError("Membership required.")
            if not await asyncio.to_thread(store.campus_enabled):raise ValueError("Campus admission suspended.")
            avatar=await asyncio.to_thread(store.avatar,actor)
            # Revalidate after the external membership check.
            if await asyncio.to_thread(store.terminal_actor,token)!=actor:raise ValueError("Session changed.")
            campus.districts=await asyncio.to_thread(store.campus_districts)
            binding=hashlib.sha256(token.encode("ascii")).hexdigest()
            if hello.get("resume") is True:
                room,pilot=campus.resume(actor,hello["code"],binding,hello["consent"],avatar["equipped"]["suit"])
            else:
                room,pilot=campus.join(actor,hello["code"],avatar["equipped"]["suit"],hello["consent"],binding)
            observe()
            await asyncio.wait_for(ws.send_json({"type":"welcome","width":WIDTH,"height":HEIGHT,"walls":WALLS,"pads":PADS,**{k:v for k,v in campus.view(room,pilot).items() if k!="type"}}),2)
            async def receive():
                # Per-connection burst ceiling; malformed floods close rather than
                # repeatedly allocating server responses. No client clock trust.
                count=0;window=time.monotonic()
                while True:
                    msg=await ws.receive()
                    # Inspect the close frame before the iterator can suppress
                    # it and before the server chooses its own close code.
                    if msg.type==WSMsgType.CLOSE:return msg.data==1001
                    if msg.type in (WSMsgType.CLOSED,WSMsgType.ERROR):
                        return ws.close_code==1006
                    if msg.type!=WSMsgType.TEXT:return False
                    now=time.monotonic()
                    if now-window>=1:window=now;count=0
                    count+=1
                    if count>35:return False
                    try:data=msg.json()
                    except ValueError:return False
                    if not isinstance(data,dict) or set(data)!={"seq","mask"}:return False
                    campus.input(pilot,data["seq"],data["mask"])
            async def send():
                while room.pilots.get(actor) is pilot and not ws.closed:
                    await asyncio.wait_for(ws.send_json(campus.view(room,pilot)),2)
                    await asyncio.sleep(.1)
            async def recheck():
                while True:
                    await asyncio.sleep(10)
                    if not await asyncio.to_thread(store.campus_enabled):return
                    if await asyncio.to_thread(store.terminal_actor,token)!=actor or not await asyncio.wait_for(check_member(actor),5):return
                    observe()
            tasks=[asyncio.create_task(fn()) for fn in (receive,send,recheck)]
            done,_=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
            # Never preserve a lease after policy/session failure or malformed input.
            recoverable=tasks[0] in done and tasks[2] not in done and not tasks[0].cancelled() and tasks[0].exception() is None and tasks[0].result() is True
        except (ValueError,TypeError,asyncio.TimeoutError,ConnectionError):pass
        finally:
            for task in tasks:task.cancel()
            if tasks:await asyncio.gather(*tasks,return_exceptions=True)
            if actor is not None and pilot is not None:
                if recoverable:campus.park(actor,pilot)
                else:
                    campus.leave(actor,pilot)
                    try:await asyncio.to_thread(checkpoints.remove,actor,pilot.binding)
                    except Exception:campus.metrics['checkpoint_errors']=campus.metrics.get('checkpoint_errors',0)+1
            campus.sockets.discard(ws);observe()
            if ws.prepared and not ws.closed:await ws.close(code=1000)
        return ws
    app.router.add_get("/campus",socket)
    observe()
    return campus


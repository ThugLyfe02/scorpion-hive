"""Bounded loopback transport qualification with real aiohttp sockets.

Uses isolated temporary SQLite, synthetic enrolled profiles and injected
membership (not Discord). No external requests or production load.
"""
import asyncio
import json
import tempfile
import time
from pathlib import Path
from aiohttp import ClientSession,WSMsgType
from .community.research import Research
from .community.terminal_api import start_terminal

async def qualify():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);store=Research(root/"db")
        actors=[f"fixture-{i}" for i in range(17)]
        tokens=[]
        for actor in actors:
            store.enroll(actor,"initiate")
            tokens.append(store.exchange_pair(store.issue_pair(actor)))
        async def member(actor):return actor in actors
        runner=await start_terminal(store,root,member,"127.0.0.1",0)
        port=runner.addresses[0][1];url=f"http://127.0.0.1:{port}/campus"
        sockets=[];rooms=[];latencies=[]
        try:
            async with ClientSession() as client:
                for i in range(16):
                    ws=await client.ws_connect(url,timeout=5)
                    sockets.append(ws)
                    code=None if i%4==0 else rooms[-1]
                    await ws.send_json({"token":tokens[i],"code":code,"consent":True})
                    welcome=await ws.receive_json(timeout=5)
                    assert welcome["type"]=="welcome" and welcome["you"]==i%4
                    if code is None:rooms.append(welcome["code"])
                assert len(set(rooms))==4
                overflow=await client.ws_connect(url,timeout=5)
                try:
                    await overflow.send_json({"token":tokens[16],"code":None,"consent":True})
                    response=await overflow.receive(timeout=5)
                    assert response.type in (WSMsgType.CLOSE,WSMsgType.CLOSED,WSMsgType.CLOSING)
                finally:await overflow.close()
                sequence=[0]*16
                async def command(i,mask):
                    await asyncio.sleep(.05)
                    ws=sockets[i];seq=sequence[i];sequence[i]+=1
                    await ws.send_json({"seq":seq,"mask":mask})
                    while True:
                        r=await ws.receive_json(timeout=5)
                        if r["ack"]>=seq:return r
                async def axis(i,coordinate,target):
                    # Stop after each observed movement pulse, then inspect the
                    # acknowledged neutral input. No stale moving snapshot is
                    # treated as a final position.
                    r=await command(i,0)
                    for _ in range(100):
                        p=next(p for p in r["players"] if p["slot"]==i%4)
                        delta=target-p[coordinate]
                        if abs(delta)<=18:return r
                        mask=(8 if delta>0 else 4) if coordinate=="x" else (2 if delta>0 else 1)
                        await command(i,mask)
                        r=await command(i,0)
                    raise AssertionError(f"Physical route did not converge: slot {i}, {coordinate}={p[coordinate]}, target={target}")
                await axis(0,"x",170);a=await axis(0,"y",130)
                await axis(1,"x",390);await axis(1,"y",130);await axis(1,"x",790);b=await axis(1,"y",510)
                # Confirm the actual acknowledged neutral positions; a player
                # can land up to 18 units away on each axis (within pad radius).
                import math
                for snap,slot,x,y in ((a,0,170,130),(b,1,790,510)):
                    p=next(p for p in snap["players"] if p["slot"]==slot)
                    assert math.hypot(p["x"]-x,p["y"]-y)<=27, f"Pad missed: {p}"
                # Earlier snapshots may be queued while the other pilot moved.
                # Bound elapsed wait, not number of historical frames drained.
                async def await_record():
                    while True:
                        snap=await sockets[0].receive_json(timeout=5)
                        if snap.get("recorded"):return snap
                try:await asyncio.wait_for(await_record(),12)
                except asyncio.TimeoutError:
                    fresh=await command(0,0)
                    raise AssertionError(f"Cooperative evidence not persisted: progress={fresh['progress']}, complete={fresh['complete']}, players={fresh['players']}") from None
                assert all(store.passport(a)["genesis_convergence"]==(i<2) for i,a in enumerate(actors))
                async def exercise(i,ws):
                    observed=[]
                    for n in range(20):
                        start=time.perf_counter()
                        r=await command(i,8 if n<10 else 0)
                        assert len(r["players"])==4
                        observed.append((time.perf_counter()-start)*1000)
                        await asyncio.sleep(.05)
                    return observed
                for result in await asyncio.gather(*(exercise(i,ws) for i,ws in enumerate(sockets))):latencies.extend(result)
                for ws in sockets:await ws.close()
                sockets.clear()
            ordered=sorted(latencies)
            return {"schema":"campus-loopback-socket-v1","rooms":4,"players":16,
                    "acknowledged_inputs":len(latencies),"overflow_refused":True,"physical_relay_recorded":True,"exact_award_recipients":2,
                    "p50_ack_ms":round(ordered[len(ordered)//2],3),
                    "p95_ack_ms":round(ordered[(95*len(ordered)+99)//100-1],3),
                    "max_ack_ms":round(ordered[-1],3),
                    "qualification":"Loopback actual WebSockets, synthetic profiles and injected membership; includes snapshot wait, not internet or Discord latency."}
        finally:
            await asyncio.gather(*(ws.close() for ws in sockets),return_exceptions=True)
            await runner.cleanup()
if __name__=="__main__":print(json.dumps(asyncio.run(qualify()),indent=2))

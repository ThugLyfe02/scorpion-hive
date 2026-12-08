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
                async def exercise(ws):
                    observed=[]
                    for seq in range(20):
                        start=time.perf_counter()
                        await ws.send_json({"seq":seq,"mask":8 if seq<10 else 0})
                        while True:
                            r=await ws.receive_json(timeout=4)
                            assert len(r["players"])==4
                            if r["ack"]>=seq:break
                        observed.append((time.perf_counter()-start)*1000)
                        await asyncio.sleep(.05)
                    return observed
                for result in await asyncio.gather(*(exercise(ws) for ws in sockets)):latencies.extend(result)
                for ws in sockets:await ws.close()
                sockets.clear()
            ordered=sorted(latencies)
            return {"schema":"campus-loopback-socket-v1","rooms":4,"players":16,
                    "acknowledged_inputs":len(latencies),"overflow_refused":True,
                    "p50_ack_ms":round(ordered[len(ordered)//2],3),
                    "p95_ack_ms":round(ordered[(95*len(ordered)+99)//100-1],3),
                    "max_ack_ms":round(ordered[-1],3),
                    "qualification":"Loopback actual WebSockets, synthetic profiles and injected membership; includes snapshot wait, not internet or Discord latency."}
        finally:
            await asyncio.gather(*(ws.close() for ws in sockets),return_exceptions=True)
            await runner.cleanup()
if __name__=="__main__":print(json.dumps(asyncio.run(qualify()),indent=2))

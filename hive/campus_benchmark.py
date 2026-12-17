"""Synthetic in-process campus tick cost, not network latency."""
import json
import time
import statistics
from .community.campus import Campus,MAX_ROOMS,MAX_PEERS,STEP

def measure(rooms,peers,ticks=1200):
    now=[100.]
    world=Campus(lambda:now[0]);pilots=[]
    for r in range(rooms):
        room,p=world.join(f"{r}-0",None,"phantom",True);pilots.append(p)
        for n in range(1,peers):
            _,p=world.join(f"{r}-{n}",room.code,"phantom",True);pilots.append(p)
    samples=[];started=time.perf_counter()
    for n in range(ticks):
        now[0]+=STEP;start=time.perf_counter_ns()
        for p in pilots:world.input(p,p.seq+1,(1,8,2,4)[(n//30+p.slot)%4])
        world.tick();samples.append((time.perf_counter_ns()-start)/1e6)
    elapsed=time.perf_counter()-started;ordered=sorted(samples)
    assert world.metrics["inputs"]==len(pilots)*ticks
    return {"rooms":rooms,"players":len(pilots),"ticks":ticks,"accepted_inputs":world.metrics["inputs"],
            "elapsed_seconds":round(elapsed,6),"ticks_per_second":round(ticks/elapsed,2),
            "median_ms":round(statistics.median(samples),6),"p95_ms":round(ordered[int(.95*len(ordered))-1],6),
            "max_ms":round(max(samples),6)}
def report():
    return {"schema":"campus-tick-v1","samples":[measure(r,p) for _ in range(3) for r,p in ((1,2),(MAX_ROOMS,MAX_PEERS))],
            "qualification":"In-process synthetic input and simulation; excludes auth, sockets, browser rendering and network."}
if __name__=="__main__":print(json.dumps(report(),indent=2))

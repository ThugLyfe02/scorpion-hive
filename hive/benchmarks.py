"""Matched local concurrency qualification against the canonical community store.

Uses fresh isolated SQLite files, synthetic actors and fixed educational missions.
No production DB, network, provider, broker or capital access.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
import statistics
import tempfile
import time
from .community.research import Research
from .diagnostics import run_contracts

def p95(values):
    values=sorted(values)
    return values[(95*len(values)+99)//100-1]

class LegacyReadResearch(Research):
    # Matched counterfactual: retain original BEGIN IMMEDIATE behavior for reads.
    def read_tx(self):return self.tx()

def run_case(path,actors,workers,stress,legacy_reads=False):
    store=(LegacyReadResearch if legacy_reads else Research)(path)
    identities=[f"fixture-{n}" for n in range(actors)]
    # Exclude fixture setup from measured time.
    for actor in identities:store.enroll(actor,"initiate")
    def journey(actor):
        start=time.perf_counter()
        # Each first correct answer followed by an idempotent replay.
        first=store.submit(actor,"risk-001-v1",1)
        second=store.submit(actor,"risk-001-v1",1)
        passport=store.passport(actor)
        assert first["new"] and not second["new"] and passport["points"]==100
        return (time.perf_counter()-start)*1000
    start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        if stress:
            with ThreadPoolExecutor(max_workers=1) as background:
                task=background.submit(lambda:[run_contracts()["passed"] for _ in range(8)])
                times=list(pool.map(journey,identities))
                assert all(task.result())
        else:times=list(pool.map(journey,identities))
    elapsed=time.perf_counter()-start
    with store.tx() as db:
        attempts=db.execute("SELECT COUNT(*),SUM(points) FROM attempts").fetchone()
        assert tuple(attempts)==(actors,100*actors)
    return {"read_mode":"writer-reserved" if legacy_reads else "snapshot","actors":actors,"workers":workers,"diagnostic_contention":stress,"journeys":len(times),
            "store_calls":3*len(times),"elapsed_seconds":round(elapsed,6),
            "journeys_per_second":round(actors/elapsed,3),
            "journey_median_ms":round(statistics.median(times),3),"journey_p95_ms":round(p95(times),3),
            "journey_max_ms":round(max(times),3),"duplicate_xp":0,"contract_passed":True}

def benchmark(actors=64,workers=4,repeats=3):
    if type(actors) is not int or not 8<=actors<=256 or type(workers) is not int or not 2<=workers<=8 or type(repeats) is not int or not 1<=repeats<=5:
        raise ValueError("Bounded fixture: 8–256 actors, 2–8 workers, 1–5 repeats.")
    with tempfile.TemporaryDirectory(prefix="hive-qualification-") as folder:
        root=Path(folder);rows=[]
        for repeat in range(repeats):
            for name,n,stress in (("serial",1,False),("concurrent",workers,False),("concurrent_with_diagnostics",workers,True)):
                rows.append({"case":name,"repeat":repeat+1,**run_case(root/f"{repeat}-{name}.sqlite3",actors,n,stress)})
    return {"schema":1,"environment":{"python":platform.python_version(),"platform":platform.platform()},
        "qualification":"synthetic local community database journeys; not live Discord or execution latency",
        "results":rows,"all_contracts_passed":True}

def read_comparison(actors=64,workers=4,repeats=3):
    if not 8<=actors<=256 or not 2<=workers<=8 or not 1<=repeats<=5:raise ValueError("Invalid benchmark bounds.")
    with tempfile.TemporaryDirectory(prefix="hive-read-comparison-") as folder:
        rows=[]
        for i in range(repeats):
            # Alternate order to mitigate warm-up effects.
            for legacy in ((True,False) if i%2==0 else (False,True)):
                for stress in (False,True):
                    rows.append({"repeat":i+1,**run_case(Path(folder)/f"{i}-{legacy}-{stress}.db",actors,workers,stress,legacy)})
    return {"schema":1,"qualification":"matched synthetic WAL read isolation; not live Discord latency","results":rows}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--actors",type=int,default=64);p.add_argument("--workers",type=int,default=4);p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--compare-reads",action="store_true")
    a=p.parse_args()
    fn=read_comparison if a.compare_reads else benchmark
    print(json.dumps(fn(a.actors,a.workers,a.repeats),indent=2,sort_keys=True))

if __name__=="__main__":main()

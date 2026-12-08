"""Founder-only measurement primitives.

Persist aggregate snapshots only, never raw member identities, messages,
session credentials, or individual motion histories. Historical snapshots are
descriptive records from changing opt-in populations, not causal lift.
"""
import json
import time
from .community.qualification import canonical_digest
from .community.engagement import engagement

DAY=86400
WINDOW=7*DAY
FIELDS=("enrolled","distinct_completers")
MAX_SNAPSHOTS=64

def capture_payload(store,clock=time.time):
    # engagement uses one read-only SQLite snapshot for all participation data.
    current=engagement(store)
    payload={"schema":"founder-engagement-v1","captured":float(clock()),
        "enrolled":current["enrolled"],"distinct_completers":current["distinct_completers"],
        "current_7d":current["current_7d"],"previous_7d":current["previous_7d"],
        "features":current["features"],
        "qualification":"Current opt-in records; feature counts include different kinds of completion, not verified skill."}
    return payload

def compare(previous,current):
    delta=current["captured"]-previous["captured"]
    if delta<0:raise ValueError("Snapshot order invalid.")
    rows={}
    for k in FIELDS:rows[k]=current[k]-previous[k]
    for k in ("members","completions"):
        old,new=previous["current_7d"][k],current["current_7d"][k]
        rows["weekly_"+k]={"before":old,"after":new,"delta":new-old,
            "ratio":round(new/old,3) if old else None}
    return {"elapsed_seconds":int(delta),"windows_overlap":delta<WINDOW,"delta":rows,
        "qualification":"Different opt-in cohorts or releases may confound comparison; ratio is descriptive, never causal."}

class Observatory:
    def __init__(self,store,operators,clock=time.time):
        self.store,self.operators,self.clock=store,frozenset(str(a) for a in operators),clock
        with store.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS founder_observations(
              id INTEGER PRIMARY KEY, captured REAL NOT NULL, actor TEXT NOT NULL,
              payload TEXT NOT NULL, digest TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS founder_observations_time ON founder_observations(captured,id);
            """)
    def auth(self,actor):
        if str(actor) not in self.operators:raise ValueError("Founder authorization required.")
        return str(actor)
    @staticmethod
    def decode(row):
        p=json.loads(row["payload"])
        if canonical_digest(p)!=row["digest"] or p["captured"]!=row["captured"]:
            raise ValueError("Observation digest mismatch.")
        return {"id":row["id"],"digest":row["digest"],"data":p}
    def capture(self,actor):
        actor=self.auth(actor);p=capture_payload(self.store,self.clock)
        digest=canonical_digest(p)
        with self.store.tx() as db:
            recent=db.execute("SELECT * FROM founder_observations ORDER BY captured DESC,id DESC LIMIT 1").fetchone()
            if recent and p["captured"]-recent["captured"]<3600:
                raise ValueError("Capture is available once per hour across both founders.")
            id=db.execute("INSERT INTO founder_observations(captured,actor,payload,digest) VALUES(?,?,?,?)",
                (p["captured"],actor,json.dumps(p,sort_keys=True),digest)).lastrowid
            db.execute("DELETE FROM founder_observations WHERE id NOT IN (SELECT id FROM founder_observations ORDER BY captured DESC,id DESC LIMIT ?)",(MAX_SNAPSHOTS,))
        return {"id":id,"digest":digest,"data":p}
    def report(self,actor):
        self.auth(actor);p=capture_payload(self.store,self.clock)
        with self.store.read_tx() as db:
            latest=db.execute("SELECT * FROM founder_observations ORDER BY captured DESC,id DESC LIMIT 1").fetchone()
            # Prefer a non-overlapping reference; fall back to earliest available.
            baseline=db.execute("SELECT * FROM founder_observations WHERE captured<=? ORDER BY captured DESC,id DESC LIMIT 1",(p["captured"]-WINDOW,)).fetchone()
            if baseline is None:baseline=db.execute("SELECT * FROM founder_observations ORDER BY captured,id LIMIT 1").fetchone()
        ref=self.decode(baseline) if baseline else None
        # Published by Terminal on actual room actions. This is an observation,
        # not a heartbeat, and may be stale when the room expires.
        live=getattr(self.store,"_live_world_observation",None)
        if live:
            observed,sample=live
            live={"age_seconds":max(0,round(time.monotonic()-observed,1)),"sample":dict(sample),
                  "qualification":"Last observed process-local room counters, not current guild presence."}
        campus=getattr(self.store,"_campus_observation",None)
        campus={"age_seconds":max(0,round(time.monotonic()-campus[0],1)),"sample":dict(campus[1])} if campus else None
        return {"campus":campus,"current":p,"baseline":ref,"latest":self.decode(latest) if latest else None,
                "comparison":compare(ref["data"],p) if ref else None,"live_world":live}

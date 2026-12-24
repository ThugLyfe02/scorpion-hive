"""Founder-only release evidence and bounded operational diagnostics.

No shell, repository writes, autonomous deployment, or capital authority.
The calling interface and the storage layer both enforce the operator allowlist.
"""
import hashlib
import json
import re
import time
import threading
from collections import deque
from .community.qualification import canonical_digest

SHA=re.compile(r"[0-9a-f]{40}")
WORKFLOWS=frozenset({"Genesis CI","Terminal CI","Container qualification"})
PATHS={"Genesis CI":".github/workflows/ci.yml","Terminal CI":".github/workflows/terminal.yml",
       "Container qualification":".github/workflows/container.yml"}

REPOSITORY="ThugLyfe02/scorpion-hive"
EVENTS=("push","pull_request")

def qualification(sha,fetch):
    """Pin current PR identity and all six exact-head workflow attempts."""
    if not isinstance(sha,str) or not SHA.fullmatch(sha):raise ValueError("Exact lowercase 40-character commit SHA required.")
    def validate_pr(pr):
        if (pr.get("state")!="open" or pr.get("number")!=1 or pr["head"]["sha"]!=sha
            or pr["head"]["ref"]!="genesis/control-plane"
            or pr["head"]["repo"]["full_name"]!=REPOSITORY or pr["base"]["repo"]["full_name"]!=REPOSITORY):
            raise ValueError("Candidate is not the current same-repository PR #1 head.")
    try:
        validate_pr(fetch("pulls/1"))
        runs={}
        for event in EVENTS:
            evidence=fetch("actions/runs?head_sha="+sha+"&event="+event+"&per_page=100")
            if evidence["total_count"]>100 or evidence["total_count"]!=len(evidence["workflow_runs"]):
                raise ValueError("Incomplete run history.")
            latest={}
            for r in evidence["workflow_runs"]:
                name=r.get("name")
                if name not in WORKFLOWS or r.get("head_sha")!=sha or r.get("event")!=event or r.get("path")!=PATHS[name]:continue
                if r.get("head_repository",{}).get("full_name")!=REPOSITORY:continue
                if event=="pull_request" and not any(p.get("number")==1 and p.get("head",{}).get("sha")==sha for p in r.get("pull_requests",[])):continue
                if name not in latest or (r["run_number"],r["run_attempt"])>(latest[name]["run_number"],latest[name]["run_attempt"]):latest[name]=r
            if set(latest)!=WORKFLOWS or any(r.get("status")!="completed" or r.get("conclusion")!="success" for r in latest.values()):
                raise ValueError("All six exact-head push and PR workflows must succeed.")
            runs[event]={k:{"id":v["id"],"attempt":v["run_attempt"]} for k,v in sorted(latest.items())}
        # A head change while fetching evidence must not qualify stale candidate.
        validate_pr(fetch("pulls/1"))
        return {"schema":"release-evidence-v2","repository":REPOSITORY,"sha":sha,"pr":1,"runs":runs}
    except ValueError:raise
    except Exception:raise ValueError("GitHub evidence unavailable; no release qualification granted.") from None

class Operations:
    def __init__(self,store,operators,clock=time.time):
        self.store,self.operators,self.clock=store,frozenset(str(x) for x in operators),clock
        if len(self.operators)<2:raise ValueError("Two distinct operators required for release governance.")
        with store.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS ops_release(
                sha TEXT PRIMARY KEY, proposer TEXT NOT NULL, evidence TEXT NOT NULL,
                digest TEXT NOT NULL, created REAL NOT NULL, reviewer TEXT,
                approved REAL, revoked REAL);
            CREATE TABLE IF NOT EXISTS ops_release_events(
                id INTEGER PRIMARY KEY, sha TEXT NOT NULL REFERENCES ops_release(sha),
                actor TEXT NOT NULL, action TEXT NOT NULL, occurred REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS ops_diagnostic(
                id INTEGER PRIMARY KEY, kind TEXT NOT NULL, digest TEXT NOT NULL,
                report TEXT NOT NULL, occurred REAL NOT NULL);
            """)
        from .observatory import Observatory
        self.observatory=Observatory(store,operators,clock)
        self._lock=threading.Lock()
        self._samples=deque(maxlen=256)
        self._started=time.monotonic()
        self._sample_lock=threading.Lock()

    def authorize(self,actor):
        if str(actor) not in self.operators:raise ValueError("Founder authorization required.")
        return str(actor)

    def stage(self,actor,sha,fetch):
        actor=self.authorize(actor)
        evidence=qualification(sha,fetch)
        payload=json.dumps(evidence,sort_keys=True,separators=(",",":"))
        digest=canonical_digest(evidence)
        with self.store.tx() as db:
            if db.execute("SELECT 1 FROM ops_release WHERE sha=?",(sha,)).fetchone():
                raise ValueError("Candidate already registered; immutable record.")
            db.execute("INSERT INTO ops_release(sha,proposer,evidence,digest,created) VALUES(?,?,?,?,?)",
                (sha,actor,payload,digest,self.clock()))
            db.execute("INSERT INTO ops_release_events(sha,actor,action,occurred) VALUES(?,?,'staged',?)",
                (sha,actor,self.clock()))
        return digest

    def approve(self,actor,sha,digest,fetch):
        actor=self.authorize(actor)
        # Repeat independent read, outside the transaction; stale or rerun evidence fails.
        observed=canonical_digest(qualification(sha,fetch))
        with self.store.tx() as db:
            r=db.execute("SELECT * FROM ops_release WHERE sha=?",(sha,)).fetchone()
            if not r or r["revoked"] is not None or r["approved"] is not None:raise ValueError("No pending candidate.")
            if r["proposer"]==actor:raise ValueError("Independent second founder required.")
            if r["digest"]!=digest or observed!=digest or canonical_digest(json.loads(r["evidence"]))!=digest:
                raise ValueError("Exact evidence mismatch; qualification refused.")
            db.execute("UPDATE ops_release SET reviewer=?,approved=? WHERE sha=?",(actor,self.clock(),sha))
            db.execute("INSERT INTO ops_release_events(sha,actor,action,occurred) VALUES(?,?,'approved',?)",
                (sha,actor,self.clock()))
        return {"sha":sha,"approved_for_manual_review":True,"deployment":False}

    def revoke(self,actor,sha):
        actor=self.authorize(actor)
        with self.store.tx() as db:
            if not db.execute("UPDATE ops_release SET revoked=? WHERE sha=? AND revoked IS NULL",(self.clock(),sha)).rowcount:
                raise ValueError("No active candidate.")
            db.execute("INSERT INTO ops_release_events(sha,actor,action,occurred) VALUES(?,?,'revoked',?)",
                (sha,actor,self.clock()))

    def releases(self,actor):
        self.authorize(actor)
        with self.store.read_tx() as db:
            return [{"sha":r["sha"],"digest":r["digest"],"state":"revoked" if r["revoked"] is not None else
                "approved for manual review" if r["approved"] is not None else "staged"} for r in db.execute(
                "SELECT * FROM ops_release ORDER BY created DESC,sha LIMIT 5")]

    def diagnostic(self,actor):
        self.authorize(actor)
        # Explicit, bounded, single-flight. No background workers or network inference.
        if not self._lock.acquire(blocking=False):raise ValueError("Diagnostic already running.")
        start=time.perf_counter()
        try:
            from .diagnostics import run_contracts
            report=run_contracts()
            with self.store.tx() as db:
                db.execute("INSERT INTO ops_diagnostic(kind,digest,report,occurred) VALUES('contracts-v1',?,?,?)",
                    (canonical_digest(report),json.dumps(report,sort_keys=True),self.clock()))
                db.execute("DELETE FROM ops_diagnostic WHERE id NOT IN (SELECT id FROM ops_diagnostic ORDER BY id DESC LIMIT 32)")
            return report
        finally:
            with self._sample_lock:self._samples.append((time.perf_counter()-start)*1000)
            self._lock.release()

    def campus_control(self,actor,action='status',revision=None):
        self.authorize(actor)
        return self.store.campus_control(actor,self.operators,action,revision)

    def observation(self,actor,capture=False):
        self.authorize(actor)
        if capture:self.observatory.capture(actor)
        return self.observatory.report(actor)

    def status(self,actor):
        self.authorize(actor)
        with self.store.read_tx() as db:
            last=db.execute("SELECT report,occurred FROM ops_diagnostic ORDER BY id DESC LIMIT 1").fetchone()
            releases=db.execute("SELECT COUNT(*) FROM ops_release WHERE revoked IS NULL").fetchone()[0]
            improvement={r[0]:r[1] for r in db.execute("SELECT COALESCE(d.state,'pending'),COUNT(*) FROM feedback f LEFT JOIN delivery d ON d.feedback=f.id GROUP BY COALESCE(d.state,'pending')")}
        # Samples are per-process, never presented as trading latency.
        with self._sample_lock:samples=sorted(self._samples)
        return {"uptime_seconds":int(time.monotonic()-self._started),"diagnostic_samples":len(samples),
            "diagnostic_p95_ms":round(samples[max(0,(95*len(samples)+99)//100-1)],2) if samples else None,
            "improvement":improvement,"active_candidates":releases,"last_diagnostic":json.loads(last["report"]) if last else None,
            "community":self.store.analytics(),"execution_authority":False}

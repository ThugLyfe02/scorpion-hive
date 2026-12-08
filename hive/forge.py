"""Evidence-bound defect work packages; never writes to GitHub or executes member code."""
import json
import re
import time
from .community.qualification import canonical_digest
from .operations import SHA

# Enumerated executable contract probes, no user-selected code or paths.
PROBES={"future-leakage","duplicate-xp","session-replay"}

def reproduce(kind):
    import tempfile
    from pathlib import Path
    from .community.research import Research
    from .community.qualification import validate_replay
    if kind not in PROBES:raise ValueError("Unknown reproduction contract.")
    if kind=="future-leakage":
        manifest={"source":"fixture","license_ref":"internal","version":"1","time_basis":"utc_unix_seconds"}
        rows=[{"event_id":"1","event_at":1,"available_at":3,"decision_at":2,"facts":{}}]
        try:
            validate_replay(manifest,rows,canonical_digest({"manifest":manifest,"records":rows}))
            passed=False
        except ValueError:passed=True
    else:
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"fixture.db")
            s.enroll("fixture","initiate")
            if kind=="duplicate-xp":
                a=s.submit("fixture","risk-001-v1",1);b=s.submit("fixture","risk-001-v1",1)
                passed=a["new"] and not b["new"] and s.passport("fixture")["points"]==100
            else:
                token=s.issue_pair("fixture");s.exchange_pair(token)
                try:s.exchange_pair(token);passed=False
                except ValueError:passed=True
    return {"probe":kind,"fixture_version":1,"contract_passed":bool(passed),
        "qualification":"isolated authored reproduction contract; not a reproduction of arbitrary member feedback"}

class Forge:
    def __init__(self,store,operators,clock=time.time):
        self.s,self.operators,self.clock=store,frozenset(str(x) for x in operators),clock
        with store.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS forge_packages(
              feedback INTEGER PRIMARY KEY REFERENCES feedback(id) ON DELETE CASCADE,
              author TEXT NOT NULL, probe TEXT NOT NULL, report TEXT NOT NULL,
              digest TEXT NOT NULL, created REAL NOT NULL,
              reviewer TEXT, reviewed REAL, revoked REAL);
            """)
    def authorize(self,actor):
        if str(actor) not in self.operators:raise ValueError("Founder authorization required.")
        return str(actor)
    def prepare(self,actor,feedback,probe):
        actor=self.authorize(actor)
        if probe not in PROBES:raise ValueError("Choose an enumerated reproduction contract.")
        with self.s.read_tx() as db:
            r=db.execute("SELECT state FROM delivery WHERE feedback=?",(feedback,)).fetchone()
            if not r or r["state"] not in ("accepted","issue","pr"):raise ValueError("Accepted engineering feedback required.")
        result=reproduce(probe)
        # No raw member text or identity in report/export.
        report={"feedback":feedback,"result":result,"scope":"manual engineering review",
                "next_action":"investigate missing reproduction" if result["contract_passed"] else "investigate failed contract"}
        digest=canonical_digest(report)
        with self.s.tx() as db:
            r=db.execute("SELECT state FROM delivery WHERE feedback=?",(feedback,)).fetchone()
            if not r or r["state"] not in ("accepted","issue","pr"):raise ValueError("Feedback no longer eligible.")
            if db.execute("SELECT 1 FROM forge_packages WHERE feedback=?",(feedback,)).fetchone():raise ValueError("Package already exists.")
            db.execute("INSERT INTO forge_packages(feedback,author,probe,report,digest,created) VALUES(?,?,?,?,?,?)",
                (feedback,actor,probe,json.dumps(report,sort_keys=True),digest,self.clock()))
        return digest
    def inspect(self,actor,feedback):
        self.authorize(actor)
        with self.s.read_tx() as db:
            r=db.execute("SELECT * FROM forge_packages WHERE feedback=?",(feedback,)).fetchone()
            if not r:raise ValueError("No work package.")
            report=json.loads(r["report"])
            if canonical_digest(report)!=r["digest"]:raise ValueError("Package integrity mismatch.")
            return {"report":report,"digest":r["digest"],"reviewed":r["reviewed"] is not None,"revoked":r["revoked"] is not None}
    def review(self,actor,feedback,digest):
        actor=self.authorize(actor)
        with self.s.tx() as db:
            r=db.execute("SELECT p.*,d.state FROM forge_packages p JOIN delivery d ON d.feedback=p.feedback WHERE p.feedback=?",(feedback,)).fetchone()
            if not r or r["state"] not in ("accepted","issue","pr") or r["reviewed"] is not None or r["revoked"] is not None:raise ValueError("No eligible pending package.")
            if r["author"]==actor:raise ValueError("Independent founder required.")
            if r["digest"]!=digest or canonical_digest(json.loads(r["report"]))!=digest:raise ValueError("Package digest mismatch.")
            db.execute("UPDATE forge_packages SET reviewer=?,reviewed=? WHERE feedback=?",(actor,self.clock(),feedback))
    def export(self,actor,feedback):
        self.authorize(actor)
        with self.s.read_tx() as db:
            r=db.execute("SELECT p.*,d.state FROM forge_packages p JOIN delivery d ON d.feedback=p.feedback WHERE p.feedback=?",(feedback,)).fetchone()
            if not r or r["reviewed"] is None or r["revoked"] is not None or r["state"] not in ("accepted","issue","pr"):raise ValueError("Independent active review required.")
            report=json.loads(r["report"])
            if canonical_digest(report)!=r["digest"]:raise ValueError("Package digest mismatch.")
        return ("FORGE engineering work package\n"
            f"Internal feedback #{feedback}; fixed probe: {report['result']['probe']}\n"
            f"Contract passed: {report['result']['contract_passed']}\n"
            f"Next action: {report['next_action']}\n"
            f"Evidence SHA-256: {r['digest']}\n"
            "Acceptance: reproduce the reported defect independently; add a failing-before/passing-after test; run exact-head CI. "
            "No member text included. Existing probe is not proof of the reported defect. No issue or PR created.")

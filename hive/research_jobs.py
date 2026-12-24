"""Durable bounded local research jobs with crash fencing.

Only the compiled-in tournament runs. No arbitrary prompts, code, tools,
network credentials, shell execution, or automatic promotion.
"""
import json
import re
import time
import uuid
from .research_worker import run_isolated
from .community.qualification import canonical_digest

class ResearchJobs:
    def __init__(self,store,operators,clock=time.time):
        self.store,self.operators,self.clock=store,frozenset(str(a) for a in operators),clock
        with store.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS research_jobs(
                id TEXT PRIMARY KEY, actor TEXT NOT NULL, kind TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN('queued','running','completed','failed','interrupted','cancelled')),
                created REAL NOT NULL, started REAL, finished REAL, lease TEXT,
                report TEXT, digest TEXT);
            CREATE INDEX IF NOT EXISTS research_jobs_state ON research_jobs(state,created);
            """)
    def authorize(self,actor):
        if str(actor) not in self.operators:raise ValueError("Founder authorization required.")
        return str(actor)
    def enqueue(self,actor,event):
        actor=self.authorize(actor)
        if not isinstance(event,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",event):raise ValueError("Invalid event identity.")
        with self.store.tx() as db:
            old=db.execute("SELECT actor,state FROM research_jobs WHERE id=?",(event,)).fetchone()
            if old:
                if old["actor"]!=actor:raise ValueError("Event identity collision.")
                return old["state"]
            if db.execute("SELECT COUNT(*) FROM research_jobs WHERE state IN('queued','running')").fetchone()[0]>=4:
                raise ValueError("Research queue full.")
            # Retain the newest 128 terminal jobs; no unbounded growth.
            db.execute("""DELETE FROM research_jobs WHERE state NOT IN('queued','running') AND id NOT IN
                (SELECT id FROM research_jobs WHERE state NOT IN('queued','running') ORDER BY created DESC,id DESC LIMIT 128)""")
            db.execute("INSERT INTO research_jobs(id,actor,kind,state,created) VALUES(?,?,'fixed-policy-arena-v1','queued',?)",(event,actor,self.clock()))
            return "queued"
    def claim(self,actor,event):
        self.authorize(actor)
        lease=uuid.uuid4().hex
        with self.store.tx() as db:
            if db.execute("SELECT 1 FROM research_jobs WHERE state='running'").fetchone():
                raise ValueError("Another research job is running.")
            if not db.execute("UPDATE research_jobs SET state='running',started=?,lease=? WHERE id=? AND state='queued'",
                (self.clock(),lease,event)).rowcount:raise ValueError("Job is not queued.")
        return lease
    def finish(self,event,lease,report):
        payload=json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)
        if len(payload)>16000:raise ValueError("Report too large.")
        with self.store.tx() as db:
            if not db.execute("""UPDATE research_jobs SET state='completed',finished=?,report=?,digest=?,lease=NULL
                WHERE id=? AND state='running' AND lease=?""",(self.clock(),payload,canonical_digest(report),event,lease)).rowcount:
                raise ValueError("Stale research lease.")
    def fail(self,event,lease):
        with self.store.tx() as db:
            db.execute("UPDATE research_jobs SET state='failed',finished=?,lease=NULL WHERE id=? AND state='running' AND lease=?",
                (self.clock(),event,lease))
    def run(self,actor,event):
        lease=self.claim(actor,event)
        try:
            report=run_isolated()
            self.finish(event,lease,report)
        except BaseException:
            self.fail(event,lease)
            raise
        return report
    def interrupt_on_start(self):
        # Called once by the single gateway, only after authenticated identity check.
        # Never automatically restart a previously running job.
        with self.store.tx() as db:
            return db.execute("UPDATE research_jobs SET state='interrupted',finished=?,lease=NULL WHERE state='running'",
                (self.clock(),)).rowcount
    def cancel(self,actor,event):
        self.authorize(actor)
        with self.store.tx() as db:
            if not db.execute("UPDATE research_jobs SET state='cancelled',finished=? WHERE id=? AND state='queued'",
                (self.clock(),event)).rowcount:raise ValueError("Only queued jobs can be cancelled.")
    def inspect(self,actor,event):
        self.authorize(actor)
        with self.store.read_tx() as db:
            r=db.execute("SELECT id,state,kind,report,digest FROM research_jobs WHERE id=?",(event,)).fetchone()
            if not r:raise ValueError("Unknown research job.")
            d=dict(r)
        if d["report"] is not None:
            d["report"]=json.loads(d["report"])
            if canonical_digest(d["report"])!=d["digest"]:raise ValueError("Research evidence digest mismatch.")
        return d

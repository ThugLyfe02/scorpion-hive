"""DARWIN / ANTIBODY / ATLAS: immutable research evidence and invalidation.

All state is local, founder scoped, bounded and additive. No agent promotion,
arbitrary executable, trading or external writes. Findings are synthetic.
"""
import json
import re
import time
from .community.qualification import canonical_digest
from .arena import policies
from .research_worker import run_isolated

KEY=re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")
LIMIT=512
PIP={
 "confidence-collapse":"Require an explicit confidence-collapse verification rule.",
 "confidence-boundary":"Test confidence thresholds at adjacent boundary values.",
 "borderline-spread":"Introduce a separate borderline-spread verification band.",
 "borderline-depth":"Introduce a separate borderline-depth verification band.",
}
class Laboratory:
    def __init__(self,store,operators,clock=time.time):
        self.s,self.operators,self.clock=store,frozenset(str(x) for x in operators),clock
        if len(self.operators)<2:raise ValueError("Two founders required.")
        with store.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS lab_nodes(
              id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN('assumption','candidate','finding')),
              payload TEXT NOT NULL, digest TEXT NOT NULL, actor TEXT NOT NULL, created REAL NOT NULL,
              invalidated REAL, reason TEXT);
            CREATE TABLE IF NOT EXISTS lab_edges(
              child TEXT NOT NULL REFERENCES lab_nodes(id), parent TEXT NOT NULL REFERENCES lab_nodes(id),
              PRIMARY KEY(child,parent), CHECK(child<>parent));
            CREATE INDEX IF NOT EXISTS lab_reverse ON lab_edges(parent,child);
            CREATE TABLE IF NOT EXISTS lab_candidates(
              id TEXT PRIMARY KEY REFERENCES lab_nodes(id), source_job TEXT NOT NULL UNIQUE,
              report TEXT NOT NULL, digest TEXT NOT NULL, author TEXT NOT NULL,
              reviewer TEXT, reviewed REAL, verdict TEXT CHECK(verdict IN('accept-evidence','reject')),
              dissent TEXT);
            CREATE TABLE IF NOT EXISTS lab_failures(
              candidate TEXT REFERENCES lab_candidates(id), case_id TEXT NOT NULL,
              severity TEXT NOT NULL, expected INTEGER NOT NULL, observed INTEGER NOT NULL,
              plan TEXT NOT NULL, PRIMARY KEY(candidate,case_id));
            CREATE TABLE IF NOT EXISTS lab_invalidation(
              id INTEGER PRIMARY KEY, root TEXT REFERENCES lab_nodes(id), actor TEXT NOT NULL,
              reason TEXT NOT NULL, affected INTEGER NOT NULL, occurred REAL NOT NULL);
            """)
    def auth(self,actor):
        if str(actor) not in self.operators:raise ValueError("Founder authorization required.")
        return str(actor)
    @staticmethod
    def key(value):
        if not isinstance(value,str) or not KEY.fullmatch(value):raise ValueError("Use a short lowercase versioned node ID.")
        return value
    @staticmethod
    def text(value,limit=300):
        if not isinstance(value,str) or not 3<=len(value.strip())<=limit:raise ValueError("Bounded nonempty text required.")
        return value.strip()
    def _insert(self,db,actor,node,kind,payload,parents):
        self.key(node)
        if not isinstance(parents,(list,tuple)) or len(parents)>8 or len(set(parents))!=len(parents):raise ValueError("Maximum eight distinct dependencies.")
        if db.execute("SELECT COUNT(*) FROM lab_nodes").fetchone()[0]>=LIMIT:raise ValueError("Research registry capacity reached; archive review required.")
        if db.execute("SELECT 1 FROM lab_nodes WHERE id=?",(node,)).fetchone():raise ValueError("Node versions are immutable.")
        for parent in parents:
            self.key(parent)
            p=db.execute("SELECT invalidated FROM lab_nodes WHERE id=?",(parent,)).fetchone()
            if not p or p[0] is not None:raise ValueError("Dependency missing or invalidated.")
        # Edges point only to already existing nodes, so cycles cannot be introduced.
        sealed={"id":node,"kind":kind,"payload":payload,"parents":sorted(parents)}
        digest=canonical_digest(sealed)
        db.execute("INSERT INTO lab_nodes(id,kind,payload,digest,actor,created) VALUES(?,?,?,?,?,?)",
            (node,kind,json.dumps(payload,sort_keys=True),digest,actor,self.clock()))
        db.executemany("INSERT INTO lab_edges VALUES(?,?)",[(node,p) for p in parents])
        return digest
    def assumption(self,actor,node,statement):
        actor=self.auth(actor)
        with self.s.tx() as db:
            return self._insert(db,actor,node,"assumption",{"statement":self.text(statement),"qualification":"founder assertion, not verified fact"},[])
    def finding(self,actor,node,statement,parents):
        actor=self.auth(actor)
        if not parents:raise ValueError("Finding requires a dependency.")
        with self.s.tx() as db:
            return self._insert(db,actor,node,"finding",{"statement":self.text(statement),"qualification":"founder assertion, not verified fact"},parents)
    def register(self,actor,node,job,parents):
        actor=self.auth(actor)
        if not parents:raise ValueError("Candidate requires explicit versioned assumptions.")
        # Read existing completed evidence, not founder-supplied metrics.
        with self.s.read_tx() as db:
            row=db.execute("SELECT state,report,digest FROM research_jobs WHERE id=?",(job,)).fetchone()
            if not row or row["state"]!="completed":raise ValueError("Completed arena job required.")
            report=json.loads(row["report"]);source_digest=row["digest"]
            if canonical_digest(report)!=source_digest or report.get("suite")!="fixed-policy-arena-v1" or report.get("promotion") is not False:
                raise ValueError("Invalid source evidence.")
            policy=report.get("candidate_policy")
            if not isinstance(policy,list) or len(policy)!=5 or type(policy[3]) is not bool or tuple(policy) not in set(policies()):
                raise ValueError("Invalid policy configuration.")
        # Independently replay fixed suite in bounded child. Never trust a report
        # with a different policy or changed deterministic source evidence.
        fresh=run_isolated("arena")
        if canonical_digest(fresh)!=source_digest:raise ValueError("Current arena replay differs from historical evidence.")
        stress=run_isolated("stress")
        if stress["candidate_policy"]!=policy:raise ValueError("Stress candidate mismatch.")
        result={"source_job":job,"source_digest":source_digest,"policy":policy,
            "arena":fresh,"stress":stress,"promotion":False}
        digest=canonical_digest(result)
        with self.s.tx() as db:
            row=db.execute("SELECT state,digest FROM research_jobs WHERE id=?",(job,)).fetchone()
            if not row or row["state"]!="completed" or row["digest"]!=source_digest:raise ValueError("Source job changed or expired.")
            if db.execute("SELECT 1 FROM lab_candidates WHERE source_job=?",(job,)).fetchone():raise ValueError("Job already registered.")
            self._insert(db,actor,node,"candidate",{"evidence_digest":digest,"source_digest":source_digest},parents)
            db.execute("INSERT INTO lab_candidates(id,source_job,report,digest,author) VALUES(?,?,?,?,?)",
                (node,job,json.dumps(result,sort_keys=True),digest,actor))
            for f in stress["candidate"]["failures"]:
                db.execute("INSERT INTO lab_failures VALUES(?,?,?,?,?,?)",
                    (node,f["case"],f["severity"],f["expected"],f["observed"],
                     PIP.get(f["case"],"Investigate and add a versioned regression contract.")))
        return {"digest":digest,"critical":stress["candidate"]["critical"],
            "failures":len(stress["candidate"]["failures"]),"eligible":stress["eligible_for_review"],"promotion":False}
    def revise(self,actor,node,parent):
        actor=self.auth(actor)
        with self.s.read_tx() as db:
            row=db.execute("SELECT c.*,n.invalidated FROM lab_candidates c JOIN lab_nodes n ON n.id=c.id WHERE c.id=?",(parent,)).fetchone()
            if not row or row["invalidated"] is not None or row["reviewed"] is None:
                raise ValueError("Reviewed active parent required.")
            old=json.loads(row["report"]);parent_digest=row["digest"]
            if canonical_digest(old)!=parent_digest or "revision" in old or old["stress"]["eligible_for_review"]:
                raise ValueError("Only a reviewed original candidate with unresolved stress failures can be revised.")
        fresh=run_isolated("revision")
        if fresh["source_policy"]!=old["policy"] or fresh["development_digest"]!=old["stress"]["fixture_digest"]:
            raise ValueError("Revision evidence does not match parent failures.")
        result={"source_job":"revision:"+parent,"source_digest":parent_digest,
            "policy":{"base":fresh["source_policy"],"overlay":fresh["overlay"]},
            "arena":old["arena"],"stress":fresh,"revision":True,"promotion":False}
        digest=canonical_digest(result)
        with self.s.tx() as db:
            row=db.execute("SELECT c.digest,c.reviewed,n.invalidated FROM lab_candidates c JOIN lab_nodes n ON n.id=c.id WHERE c.id=?",(parent,)).fetchone()
            if not row or row["invalidated"] is not None or row["reviewed"] is None or row["digest"]!=parent_digest:
                raise ValueError("Parent evidence changed or invalidated.")
            if db.execute("SELECT 1 FROM lab_candidates WHERE source_job=?",(result["source_job"],)).fetchone():
                raise ValueError("This fixed revision has already been registered.")
            self._insert(db,actor,node,"candidate",{"evidence_digest":digest,"source_digest":parent_digest},[parent])
            db.execute("INSERT INTO lab_candidates(id,source_job,report,digest,author) VALUES(?,?,?,?,?)",
                (node,result["source_job"],json.dumps(result,sort_keys=True),digest,actor))
            for f in fresh["candidate"]["failures"]:
                db.execute("INSERT INTO lab_failures VALUES(?,?,?,?,?,?)",
                    (node,f["case"],f["severity"],f["expected"],f["observed"],PIP.get(f["case"],"Investigate and add a versioned regression contract.")))
        return {"digest":digest,"parent":parent,"eligible":fresh["eligible_for_review"],
            "holdout":fresh["candidate"]["correct"],"original_regressions":fresh["original_grid_regressions"],"promotion":False}
    def review(self,actor,node,digest,verdict,dissent):
        actor=self.auth(actor)
        dissent=self.text(dissent,500)
        if verdict not in ("accept-evidence","reject"):raise ValueError("Choose accept-evidence or reject.")
        with self.s.tx() as db:
            r=db.execute("SELECT c.*,n.invalidated FROM lab_candidates c JOIN lab_nodes n ON n.id=c.id WHERE c.id=?",(node,)).fetchone()
            if not r or r["invalidated"] is not None or r["reviewed"] is not None:raise ValueError("No active pending candidate.")
            if r["author"]==actor:raise ValueError("Independent founder required.")
            if r["digest"]!=digest or canonical_digest(json.loads(r["report"]))!=digest:raise ValueError("Evidence digest mismatch.")
            db.execute("UPDATE lab_candidates SET reviewer=?,reviewed=?,verdict=?,dissent=? WHERE id=?",
                (actor,self.clock(),verdict,dissent,node))
        # Accepting the evidence does not override failed stress tests.
        return {"evidence_reviewed":True,"promotion":False}
    def invalidate(self,actor,node,reason):
        actor=self.auth(actor);reason=self.text(reason)
        with self.s.tx() as db:
            r=db.execute("SELECT invalidated FROM lab_nodes WHERE id=?",(node,)).fetchone()
            if not r:raise ValueError("Unknown node.")
            if r[0] is not None:raise ValueError("Node already invalidated.")
            affected=db.execute("""WITH RECURSIVE descendants(id) AS (
                SELECT ? UNION SELECT e.child FROM lab_edges e JOIN descendants d ON e.parent=d.id)
                SELECT id FROM descendants""",(node,)).fetchall()
            now=self.clock()
            count=0
            for x in affected:
                count+=db.execute("UPDATE lab_nodes SET invalidated=?,reason=? WHERE id=? AND invalidated IS NULL",
                    (now,reason,x[0])).rowcount
            db.execute("INSERT INTO lab_invalidation(root,actor,reason,affected,occurred) VALUES(?,?,?,?,?)",
                (node,actor,reason,count,now))
        return count
    def inspect(self,actor,node):
        self.auth(actor)
        with self.s.read_tx() as db:
            r=db.execute("SELECT * FROM lab_nodes WHERE id=?",(node,)).fetchone()
            if not r:raise ValueError("Unknown research node.")
            parents=[x[0] for x in db.execute("SELECT parent FROM lab_edges WHERE child=? ORDER BY parent",(node,))]
            payload=json.loads(r["payload"])
            if canonical_digest({"id":node,"kind":r["kind"],"payload":payload,"parents":parents})!=r["digest"]:
                raise ValueError("Node evidence integrity mismatch.")
            result={"id":node,"kind":r["kind"],"parents":parents,"payload":payload,
                "invalidated":r["invalidated"] is not None,"promotion":False}
            c=db.execute("SELECT * FROM lab_candidates WHERE id=?",(node,)).fetchone()
            if c:
                evidence=json.loads(c["report"])
                if canonical_digest(evidence)!=c["digest"] or payload["evidence_digest"]!=c["digest"]:
                    raise ValueError("Candidate evidence integrity mismatch.")
                result.update({"digest":c["digest"],"review":c["verdict"],"dissent":c["dissent"],
                    "original_arena_correct":evidence["arena"]["candidate"]["correct"],"revision":evidence.get("revision",False),
                    "stress":evidence["stress"]["candidate"],"eligible":evidence["stress"]["eligible_for_review"] and
                       r["invalidated"] is None and c["verdict"]=="accept-evidence"})
            return result
    def pip(self,actor,node):
        self.auth(actor)
        with self.s.read_tx() as db:
            if not db.execute("SELECT 1 FROM lab_candidates WHERE id=?",(node,)).fetchone():raise ValueError("Unknown candidate.")
            return [dict(x) for x in db.execute("SELECT case_id,severity,expected,observed,plan FROM lab_failures WHERE candidate=? ORDER BY case_id",(node,))]
    def summary(self,actor):
        self.auth(actor)
        with self.s.read_tx() as db:
            return {"nodes":db.execute("SELECT COUNT(*) FROM lab_nodes").fetchone()[0],
                "invalidated":db.execute("SELECT COUNT(*) FROM lab_nodes WHERE invalidated IS NOT NULL").fetchone()[0],
                "candidates":db.execute("SELECT COUNT(*) FROM lab_candidates").fetchone()[0],
                "failure_records":db.execute("SELECT COUNT(*) FROM lab_failures").fetchone()[0]}

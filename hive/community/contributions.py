"""Reviewed member evidence and impact lineage; no autonomous execution."""
import re
from .adaptive import Adaptive

class Nexus(Adaptive):
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS contributions(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
              claim TEXT NOT NULL, evidence TEXT NOT NULL,
              consent INTEGER NOT NULL CHECK(consent IN(0,1)), occurred REAL NOT NULL,
              state TEXT NOT NULL CHECK(state IN('pending','qualified','rejected')) DEFAULT 'pending');
            CREATE TABLE IF NOT EXISTS contribution_reviews(
              contribution INTEGER REFERENCES contributions(id) ON DELETE CASCADE,
              reviewer TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN('accept','reject')),
              note TEXT NOT NULL, occurred REAL NOT NULL,
              PRIMARY KEY(contribution,reviewer));
            CREATE TABLE IF NOT EXISTS impact_links(
              contribution INTEGER REFERENCES contributions(id) ON DELETE CASCADE,
              artifact TEXT NOT NULL, label TEXT NOT NULL, occurred REAL NOT NULL,
              PRIMARY KEY(contribution,artifact));
            CREATE INDEX IF NOT EXISTS contributions_state ON contributions(state,occurred);
            """)

    def contribute(self,actor,claim,evidence,consent=False):
        claim=claim.strip()
        if not 15<=len(claim)<=400:raise ValueError("Claim must contain 15–400 characters.")
        self._url(evidence)
        with self.tx() as db:
            self._profile(db,actor)
            if db.execute("SELECT COUNT(*) FROM contributions WHERE actor=? AND occurred>?",
                          (actor,self.clock()-86400)).fetchone()[0]>=2:
                raise ValueError("Two contributions per day; review your existing submissions.")
            if db.execute("SELECT COUNT(*) FROM contributions WHERE state='pending'").fetchone()[0]>=100:
                raise ValueError("Review queue full.")
            return db.execute("INSERT INTO contributions(actor,claim,evidence,consent,occurred) VALUES(?,?,?,?,?)",
                (actor,claim,evidence,int(bool(consent)),self.clock())).lastrowid

    def contribution_queue(self):
        with self.tx() as db:
            return [dict(r) for r in db.execute("""SELECT c.id,c.claim,c.evidence,
                (SELECT COUNT(*) FROM contribution_reviews r WHERE r.contribution=c.id AND r.decision='accept') AS votes
                FROM contributions c WHERE state='pending' ORDER BY c.id LIMIT 5""")]

    def my_contributions(self,actor):
        with self.tx() as db:
            self._profile(db,actor)
            return [dict(r) for r in db.execute("""SELECT c.id,c.claim,c.state,
               (SELECT COUNT(*) FROM impact_links l WHERE l.contribution=c.id) AS impact
               FROM contributions c WHERE c.actor=? ORDER BY c.id DESC LIMIT 10""",(actor,))]

    def review_contribution(self,reviewer,contribution,decision,note):
        """Caller must independently authorize reviewer as operator."""
        note=note.strip()
        if decision not in ("accept","reject") or not 10<=len(note)<=300:
            raise ValueError("Provide a decision and 10–300 character rationale.")
        with self.tx() as db:
            row=db.execute("SELECT actor,state FROM contributions WHERE id=?",(contribution,)).fetchone()
            if not row:raise ValueError("Contribution not found.")
            if row["actor"]==reviewer:raise ValueError("Authors cannot review their own contribution.")
            existing=db.execute("SELECT decision,note FROM contribution_reviews WHERE contribution=? AND reviewer=?",
                (contribution,reviewer)).fetchone()
            if existing:
                if existing["decision"]!=decision or existing["note"]!=note:raise ValueError("Review is immutable.")
                return row["state"]
            if row["state"]!="pending":raise ValueError("Contribution already decided.")
            db.execute("INSERT INTO contribution_reviews VALUES(?,?,?,?,?)",(contribution,reviewer,decision,note,self.clock()))
            votes=db.execute("SELECT COUNT(*) FROM contribution_reviews WHERE contribution=? AND decision='accept'",(contribution,)).fetchone()[0]
            state="rejected" if decision=="reject" else "qualified" if votes>=2 else "pending"
            db.execute("UPDATE contributions SET state=? WHERE id=?",(state,contribution))
            return state

    def link_impact(self,contribution,artifact,label):
        """Record an operator-attested relationship, not automatic verification."""
        self._url(artifact)
        label=label.strip()
        if not 5<=len(label)<=120:raise ValueError("Provide a 5–120 character artifact label.")
        with self.tx() as db:
            row=db.execute("SELECT state FROM contributions WHERE id=?",(contribution,)).fetchone()
            if not row or row["state"]!="qualified":raise ValueError("Only qualified contributions can receive impact links.")
            old=db.execute("SELECT label FROM impact_links WHERE contribution=? AND artifact=?",(contribution,artifact)).fetchone()
            if old:
                if old[0]!=label:raise ValueError("Impact link label is immutable.")
                return False
            if db.execute("SELECT COUNT(*) FROM impact_links WHERE contribution=?",(contribution,)).fetchone()[0]>=20:
                raise ValueError("Impact link limit reached.")
            db.execute("INSERT INTO impact_links VALUES(?,?,?,?)",(contribution,artifact,label,self.clock()))
            return True

    def contribution_visibility(self,actor,contribution,consent):
        with self.tx() as db:
            self._profile(db,actor)
            if not db.execute("UPDATE contributions SET consent=? WHERE id=? AND actor=?",
                              (int(bool(consent)),contribution,actor)).rowcount:
                raise ValueError("Contribution not found.")

    def research_ledger(self):
        with self.tx() as db:
            return [dict(r) for r in db.execute("""SELECT c.id,c.claim,c.evidence,
                (SELECT COUNT(*) FROM impact_links l WHERE l.contribution=c.id) AS impact
                FROM contributions c WHERE state='qualified' AND consent=1 ORDER BY c.id DESC LIMIT 5""")]

    def impact_summary(self):
        with self.tx() as db:
            counts={r[0]:r[1] for r in db.execute("SELECT state,COUNT(*) FROM contributions GROUP BY state")}
            linked=db.execute("SELECT COUNT(DISTINCT contribution) FROM impact_links").fetchone()[0]
            return {"pending":counts.get("pending",0),"qualified":counts.get("qualified",0),
                    "rejected":counts.get("rejected",0),"with_impact":linked}

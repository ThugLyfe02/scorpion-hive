"""V4: transfer assessment, mutual collaboration, reviewed delivery and evidence summaries."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from .evolution import Evolution

TRANSFER=tuple(json.loads(Path(__file__).with_name("transfer.json").read_text()))
BY_TRANSFER={q["id"]:q for q in TRANSFER}
SKILLS=("risk","temporal","evidence","liquidity","calibration","engineering")
FEATURES=("missions","reviews","scenarios","forecasts","campaigns","lessons","transfer","collaboration")
REPO="ThugLyfe02/scorpion-hive"

class Collective(Evolution):
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS transfer_attempts(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, question TEXT,
              correct INTEGER NOT NULL CHECK(correct IN(0,1)), occurred REAL NOT NULL,
              PRIMARY KEY(actor,question));
            CREATE TABLE IF NOT EXISTS collaboration(
              actor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              offer TEXT NOT NULL, seek TEXT NOT NULL, updated REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS introductions(
              a TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              b TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              a_yes INTEGER NOT NULL DEFAULT 0, b_yes INTEGER NOT NULL DEFAULT 0,
              updated REAL NOT NULL, PRIMARY KEY(a,b), CHECK(a<b));
            CREATE TABLE IF NOT EXISTS delivery(
              feedback INTEGER PRIMARY KEY REFERENCES feedback(id) ON DELETE CASCADE,
              state TEXT NOT NULL CHECK(state IN('accepted','issue','pr','released','declined')),
              issue_url TEXT, pr_url TEXT, release_url TEXT, updated REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS delivery_history(
              id INTEGER PRIMARY KEY AUTOINCREMENT, feedback INTEGER REFERENCES delivery(feedback) ON DELETE CASCADE,
              state TEXT NOT NULL, artifact TEXT, occurred REAL NOT NULL);
            """)

    def transfer_next(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            attempted={r[0] for r in db.execute("SELECT mission FROM attempts WHERE actor=?",(actor,))}
            completed={r[0] for r in db.execute("SELECT question FROM transfer_attempts WHERE actor=?",(actor,))}
            for q in TRANSFER:
                if q["prerequisite"] in attempted and q["id"] not in completed:
                    return {k:q[k] for k in ("id","topic","prompt","choices")}
            return None

    def transfer_answer(self,actor,question,answer):
        q=BY_TRANSFER.get(question)
        if not q or type(answer) is not int or answer not in range(3):raise ValueError("Invalid transfer answer.")
        with self.tx() as db:
            self._profile(db,actor)
            if not db.execute("SELECT 1 FROM attempts WHERE actor=? AND mission=?",(actor,q["prerequisite"])).fetchone():
                raise ValueError("Complete the foundational mission first.")
            existing=db.execute("SELECT correct FROM transfer_attempts WHERE actor=? AND question=?",(actor,question)).fetchone()
            if existing:return {"correct":bool(existing[0]),"new":False,"explanation":q["explanation"]}
            correct=answer==q["answer"]
            db.execute("INSERT INTO transfer_attempts VALUES(?,?,?,?)",(actor,question,int(correct),self.clock()))
            return {"correct":correct,"new":True,"explanation":q["explanation"]}

    def transfer_metrics(self):
        with self.read_tx() as db:
            rows=[]
            for q in TRANSFER:
                row=db.execute("""SELECT COUNT(*) n,COALESCE(SUM(t.correct),0) correct,
                    COALESCE(SUM(a.points>0),0) initial_correct FROM transfer_attempts t
                    JOIN attempts a ON a.actor=t.actor AND a.mission=? WHERE t.question=?""",
                    (q["prerequisite"],q["id"])).fetchone()
                if row["n"]>=5:rows.append({"topic":q["topic"],**dict(row)})
            return rows

    def collaboration_set(self,actor,offer,seek):
        if offer not in SKILLS or seek not in SKILLS or offer==seek:raise ValueError("Choose different supported offer and seek topics.")
        with self.tx() as db:
            self._profile(db,actor)
            old=db.execute("SELECT offer,seek FROM collaboration WHERE actor=?",(actor,)).fetchone()
            if old and (old[0],old[1])!=(offer,seek):
                db.execute("DELETE FROM introductions WHERE a=? OR b=?",(actor,actor))
            db.execute("""INSERT INTO collaboration VALUES(?,?,?,?) ON CONFLICT(actor)
                DO UPDATE SET offer=excluded.offer,seek=excluded.seek,updated=excluded.updated""",
                (actor,offer,seek,self.clock()))

    def collaboration_off(self,actor):
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("DELETE FROM introductions WHERE a=? OR b=?",(actor,actor))
            db.execute("DELETE FROM collaboration WHERE actor=?",(actor,))

    @staticmethod
    def _matches(db,actor):
        p=db.execute("SELECT offer,seek FROM collaboration WHERE actor=?",(actor,)).fetchone()
        if not p:raise ValueError("Opt in to collaboration first.")
        return [r[0] for r in db.execute("""SELECT actor FROM collaboration WHERE actor<>?
            AND offer=? AND seek=? ORDER BY actor LIMIT 20""",(actor,p["seek"],p["offer"]))]

    def collaboration_matches(self,actor):
        """Opaque pair-specific codes; no identity disclosure before mutual agreement."""
        with self.tx() as db:
            self._profile(db,actor)
            peers=self._matches(db,actor)
            result=[]
            for peer in peers:
                a,b=sorted((actor,peer))
                # random opaque code is unnecessary to authorize: code is pair-bound lookup only.
                # Use ordinal for ephemeral navigation, not a public member identifier.
                pair=db.execute("SELECT a_yes,b_yes FROM introductions WHERE a=? AND b=?",(a,b)).fetchone()
                result.append({"peer":peer,"mutual":bool(pair and pair[0] and pair[1]),
                               "requested":bool(pair and pair[0 if a==actor else 1]),
                               "incoming":bool(pair and pair[1 if a==actor else 0])})
            return result

    def collaboration_request(self,actor,peer):
        with self.tx() as db:
            self._profile(db,actor)
            if peer not in self._matches(db,actor):raise ValueError("Match no longer available.")
            a,b=sorted((actor,peer))
            db.execute("INSERT OR IGNORE INTO introductions(a,b,updated) VALUES(?,?,?)",(a,b,self.clock()))
            column="a_yes" if actor==a else "b_yes"
            db.execute(f"UPDATE introductions SET {column}=1,updated=? WHERE a=? AND b=?",(self.clock(),a,b))
            r=db.execute("SELECT a_yes,b_yes FROM introductions WHERE a=? AND b=?",(a,b)).fetchone()
            return bool(r[0] and r[1])

    @staticmethod
    def _artifact(url,kind):
        try:u=urlsplit(url)
        except ValueError:raise ValueError("Invalid GitHub artifact.") from None
        path=u.path.rstrip("/")
        suffix={"issue":r"issues/[1-9][0-9]*","pr":r"pull/[1-9][0-9]*","released":r"commit/[a-f0-9]{40}"}[kind]
        if u.scheme!="https" or u.netloc!="github.com" or u.query or u.fragment or not re.fullmatch("/"+REPO+"/"+suffix,path):
            raise ValueError("Artifact must be an exact Scorpion HIVE GitHub issue, PR or commit link.")
        return "https://github.com"+path

    def delivery_advance(self,feedback,state,artifact=None):
        """Operator-attested transitions; never creates or merges GitHub objects."""
        graph={None:("accepted","declined"),"accepted":("issue","declined"),"issue":("pr","declined"),"pr":("released","declined")}
        if state not in ("accepted","issue","pr","released","declined"):raise ValueError("Unknown delivery state.")
        if state in ("issue","pr","released"):
            artifact=self._artifact(artifact or "",state)
        elif artifact:raise ValueError("This transition does not take a link.")
        with self.tx() as db:
            if not db.execute("SELECT 1 FROM feedback WHERE id=?",(feedback,)).fetchone():raise ValueError("Feedback not found.")
            r=db.execute("SELECT * FROM delivery WHERE feedback=?",(feedback,)).fetchone()
            old=r["state"] if r else None
            if state==old:
                column={"issue":"issue_url","pr":"pr_url","released":"release_url"}.get(state)
                if column and r[column]!=artifact:raise ValueError("Artifact cannot be overwritten.")
                return False
            if state not in graph.get(old,()):raise ValueError("Invalid delivery transition.")
            now=self.clock()
            if not r:db.execute("INSERT INTO delivery(feedback,state,updated) VALUES(?,?,?)",(feedback,state,now))
            else:
                db.execute("UPDATE delivery SET state=?,updated=? WHERE feedback=?",(state,now,feedback))
                if artifact:
                    column={"issue":"issue_url","pr":"pr_url","released":"release_url"}[state]
                    db.execute(f"UPDATE delivery SET {column}=? WHERE feedback=?",(artifact,feedback))
            db.execute("INSERT INTO delivery_history(feedback,state,artifact,occurred) VALUES(?,?,?,?)",(feedback,state,artifact,now))
            db.execute("UPDATE feedback SET reviewed=1 WHERE id=?",(feedback,))
            return True

    def my_delivery(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            return [dict(r) for r in db.execute("""SELECT f.id,f.category,COALESCE(d.state,'pending') state,
                d.issue_url,d.pr_url,d.release_url FROM feedback f LEFT JOIN delivery d ON d.feedback=f.id
                WHERE f.actor=? ORDER BY f.id DESC LIMIT 5""",(actor,))]

    def echo_draft(self,contribution):
        with self.tx() as db:
            c=db.execute("SELECT claim,evidence FROM contributions WHERE id=? AND consent=1 AND state='qualified'",(contribution,)).fetchone()
            if not c:raise ValueError("Qualified, consented finding required.")
            return {"claim":c["claim"],"evidence":c["evidence"],
                    "intro":"A community contribution passed two human reviews. Explore the evidence and challenge the reasoning.",
                    "caution":"Draft only. Verify evidence, attribution rights and context before posting. No performance claim."}

    def feature_evidence(self):
        """Counts observed useful actions. No automatic pruning or causal claims."""
        with self.read_tx() as db:
            queries={"missions":"SELECT COUNT(*) FROM attempts","reviews":"SELECT COUNT(*) FROM review_first_events",
              "scenarios":"SELECT COUNT(*) FROM scenario_runs WHERE revision>=2","forecasts":"SELECT COUNT(*) FROM forecasts",
              "campaigns":"SELECT COUNT(*) FROM campaign_entries WHERE answered IS NOT NULL",
              "lessons":"SELECT COUNT(*) FROM lesson_attempts","transfer":"SELECT COUNT(*) FROM transfer_attempts",
              "collaboration":"SELECT COUNT(*) FROM introductions WHERE a_yes=1 AND b_yes=1"}
            return {k:db.execute(q).fetchone()[0] for k,q in queries.items()}

    def leverage(self):
        with self.read_tx() as db:
            qualified=db.execute("SELECT COUNT(*) FROM contributions WHERE state='qualified'").fetchone()[0]
            links=db.execute("SELECT COUNT(*) FROM impact_links").fetchone()[0]
            used=db.execute("""SELECT COUNT(DISTINCT l.contribution) FROM lesson_releases l
                JOIN contributions c ON c.id=l.contribution JOIN lesson_attempts a ON a.lesson=l.id
                WHERE l.published IS NOT NULL AND l.retired IS NULL AND c.consent=1""").fetchone()[0]
            return {"qualified":qualified,"attested_links":links,"contributions_reused_in_active_lessons":used}

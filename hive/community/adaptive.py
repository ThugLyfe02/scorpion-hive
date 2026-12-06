"""Adaptive education, durable branching and aggregate forecasting evaluation."""
import json
import math
from pathlib import Path
from .catalog import MISSIONS,BY_ID
from .store import Community

SCENARIO=json.loads(Path(__file__).with_name("scenarios.json").read_text())
TOPICS={"risk-001-v1":"risk","chronos-001-v1":"liquidity","mirage-001-v1":"temporal","forge-001-v1":"validation","argus-001-v1":"evidence","arena-001-v1":"risk","chronos-002-v1":"temporal","oracle-001-v1":"calibration"}
REVIEW_DAYS=(1,3,7,14,30)

class Adaptive(Community):
    def __init__(self,path,clock=None):
        super().__init__(path,**({"clock":clock} if clock is not None else {}))
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS reviews(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, mission TEXT,
              stage INTEGER NOT NULL, due REAL NOT NULL, PRIMARY KEY(actor,mission));
            CREATE TABLE IF NOT EXISTS review_first_events(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, mission TEXT,
              correct INTEGER NOT NULL CHECK(correct IN(0,1)), occurred REAL NOT NULL,
              PRIMARY KEY(actor,mission));
            CREATE TABLE IF NOT EXISTS scenario_runs(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, scenario TEXT,
              node TEXT NOT NULL, revision INTEGER NOT NULL, risk INTEGER NOT NULL,
              PRIMARY KEY(actor,scenario));
            CREATE TABLE IF NOT EXISTS scenario_moves(
              actor TEXT, scenario TEXT, revision INTEGER, choice INTEGER,
              PRIMARY KEY(actor,scenario,revision),
              FOREIGN KEY(actor,scenario) REFERENCES scenario_runs(actor,scenario) ON DELETE CASCADE);
            """)
    def _recommend(self,db,actor):
        p=self._profile(db,actor)
        attempts={r["mission"]:r["points"] for r in db.execute("SELECT mission,points FROM attempts WHERE actor=?",(actor,))}
        due=db.execute("""SELECT a.mission FROM attempts a LEFT JOIN reviews r
            ON a.actor=r.actor AND a.mission=r.mission WHERE a.actor=? AND
            COALESCE(r.due,a.occurred+86400)<=? ORDER BY COALESCE(r.due,a.occurred+86400),a.mission""",(actor,self.clock())).fetchall()
        for r in due:
            if r[0] in BY_ID:return {"mission":BY_ID[r[0]],"mode":"review","reason":"Scheduled memory refresh; no additional XP"}
        available=[m for m in MISSIONS if m.id not in attempts]
        weak={TOPICS[k] for k,v in attempts.items() if k in TOPICS and not v}
        available.sort(key=lambda m:(TOPICS.get(m.id) not in weak,m.division!=p["division"]))
        if available:
            m=available[0]
            return {"mission":m,"mode":"new","reason":"Reinforce a missed concept" if TOPICS.get(m.id) in weak else "Explore your learning path"}
        return None

    def recommend(self,actor):
        with self.tx() as db:return self._recommend(db,actor)

    def next_mission(self,actor):
        # Preserve V1 scored mission path; adaptive review has its own command.
        with self.tx() as db:
            p=self._profile(db,actor)
            attempts={r[0]:r[1] for r in db.execute("SELECT mission,points FROM attempts WHERE actor=?",(actor,))}
            weak={TOPICS[k] for k,v in attempts.items() if k in TOPICS and not v}
            available=[m for m in MISSIONS if m.id not in attempts]
            return min(available,key=lambda m:(TOPICS.get(m.id) not in weak,m.division!=p["division"])) if available else None

    def review(self,actor,mission,answer):
        m=BY_ID.get(mission)
        if not m or type(answer) is not int or answer not in range(len(m.choices)):raise ValueError("Invalid review.")
        with self.tx() as db:
            self._profile(db,actor)
            a=db.execute("SELECT occurred FROM attempts WHERE actor=? AND mission=?",(actor,mission)).fetchone()
            if not a:raise ValueError("Complete the original mission first.")
            r=db.execute("SELECT stage,due FROM reviews WHERE actor=? AND mission=?",(actor,mission)).fetchone()
            if self.clock()<(r["due"] if r else a[0]+86400):raise ValueError("Review is not due yet.")
            correct=answer==m.answer
            stage=min((r["stage"] if r else 0)+1,len(REVIEW_DAYS)-1) if correct else 0
            due=self.clock()+REVIEW_DAYS[stage]*86400
            db.execute("""INSERT INTO reviews VALUES(?,?,?,?) ON CONFLICT(actor,mission)
              DO UPDATE SET stage=excluded.stage,due=excluded.due""",(actor,mission,stage,due))
            # Historical reviews before V3 cannot be reconstructed. Record only a true first review.
            if not r:
                db.execute("INSERT INTO review_first_events VALUES(?,?,?,?)",
                           (actor,mission,int(correct),self.clock()))
            return {"correct":correct,"due":due,"explanation":m.explanation}

    @staticmethod
    def _scenario(row):
        node=SCENARIO["nodes"][row["node"]]
        return {"node":row["node"],"revision":row["revision"],"risk":row["risk"],
                "text":node["text"],"choices":[c["label"] for c in node.get("choices",[])]}

    def scenario(self,actor):
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("INSERT OR IGNORE INTO scenario_runs VALUES(?,?,?,0,0)",(actor,SCENARIO["id"],SCENARIO["start"]))
            return self._scenario(db.execute("SELECT * FROM scenario_runs WHERE actor=? AND scenario=?",(actor,SCENARIO["id"])).fetchone())

    def move(self,actor,revision,choice):
        if type(revision) is not int or type(choice) is not int:raise ValueError("Invalid choice.")
        with self.tx() as db:
            self._profile(db,actor)
            row=db.execute("SELECT * FROM scenario_runs WHERE actor=? AND scenario=?",(actor,SCENARIO["id"])).fetchone()
            if not row:raise ValueError("Open /black-swan first.")
            if row["revision"]!=revision:raise ValueError("Stale scenario choice; reopen /black-swan.")
            choices=SCENARIO["nodes"][row["node"]].get("choices",[])
            if not 0<=choice<len(choices):raise ValueError("Scenario ended or invalid choice.")
            c=choices[choice]
            db.execute("INSERT INTO scenario_moves VALUES(?,?,?,?)",(actor,SCENARIO["id"],revision,choice))
            db.execute("UPDATE scenario_runs SET node=?,revision=revision+1,risk=risk+? WHERE actor=? AND scenario=?",
                       (c["next"],c["risk"],actor,SCENARIO["id"]))
            return self._scenario(db.execute("SELECT * FROM scenario_runs WHERE actor=? AND scenario=?",(actor,SCENARIO["id"])).fetchone())

    def collective(self):
        """Equal-weight crowd vs 50% baseline on matched, resolved events; suppress small groups."""
        with self.tx() as db:
            rows=db.execute("""SELECT q.id,q.outcome,AVG(f.probability)/100.0 AS p,COUNT(*) AS n
             FROM questions q JOIN forecasts f ON q.id=f.question WHERE q.outcome IS NOT NULL
             GROUP BY q.id HAVING COUNT(*)>=5""").fetchall()
            if not rows:return {"events":0,"crowd_brier":None,"baseline_brier":None}
            return {"events":len(rows),"crowd_brier":sum((r["p"]-r["outcome"])**2 for r in rows)/len(rows),"baseline_brier":0.25}

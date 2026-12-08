"""Counterfactual educational simulations with persistent, revision-fenced runs.

All worlds and effects are authored fictional abstractions. No market feeds,
real orders, monetary returns, random rewards or external model calls.
"""
from dataclasses import dataclass
import secrets

@dataclass(frozen=True)
class Choice:
    label:str
    evidence:int
    resilience:int
    capacity:int
    outcome:str

@dataclass(frozen=True)
class Scene:
    title:str
    briefing:str
    choices:tuple[Choice,...]

@dataclass(frozen=True)
class World:
    title:str
    premise:str
    scenes:tuple[Scene,...]

C=Choice
WORLDS={
 "blackout-v1":World("THE BLACKOUT","A fictional research station has lost its primary data feed. Recover the archive without exhausting its finite analytical capacity.",(
    Scene("The broken signal","A stale feed and a costly independent source are available. What do you prioritize?",(
        C("Verify the independent feed",3,1,-2,"Independent evidence restored, at a capacity cost."),
        C("Continue using the cached feed",0,-2,0,"Capacity preserved, but evidence quality deteriorated."),
        C("Suspend the analysis and reconcile timestamps",2,2,-1,"The team recovered a trustworthy timeline."))),
    Scene("The competing hypotheses","Two competing explanations survive. One is popular; the other requires further work.",(
        C("Run a bounded falsification test",3,1,-2,"A competing explanation was tested instead of assumed."),
        C("Publish the popular explanation",0,-2,0,"The report inherited the prevailing uncertainty."),
        C("Preserve both hypotheses and record uncertainty",1,2,0,"The archive preserved unresolved alternatives."))),
    Scene("The last transmission","An urgent request arrives to release the investigation before the source ledger is complete.",(
        C("Release with explicit evidence and limits",2,1,-1,"A bounded claim and its limitations reached the archive."),
        C("Release the strongest narrative",0,-2,0,"A compelling narrative exceeded its evidence."),
        C("Defer publication and preserve the evidence",1,3,0,"The evidence remained intact for later review."))),
 )),
 "paradox-v1":World("THE PARADOX","Two fictional research councils disagree about the same observed event. Build a defensible interpretation under limited resources.",(
    Scene("The duplicate witness","Reports appear independent, but they may share a source.",(
        C("Map the source dependency chain",3,1,-2,"The common origin became visible."),
        C("Count all reports as independent",0,-2,0,"Duplicated evidence inflated the apparent consensus."),
        C("Retain only the verified observations",2,2,-1,"The team reduced the claim to supported facts."))),
    Scene("The impossible result","A selected experiment has an excellent score on a repeatedly consulted evaluation.",(
        C("Run a separate frozen evaluation",3,1,-2,"A new partition challenged the selected result."),
        C("Search more variants on the same partition",0,-2,-1,"Selection pressure increased without new evidence."),
        C("Record the result as exploratory only",1,2,0,"The original score was retained with its qualification."))),
    Scene("The withdrawal","A foundational assertion is withdrawn just before the council publishes.",(
        C("Invalidate descendants and preserve unrelated evidence",2,2,-1,"The dependency graph was reconciled."),
        C("Retain every conclusion unchanged",0,-3,0,"Unsupported conclusions remained active."),
        C("Pause dependent conclusions pending review",1,3,0,"The investigation explicitly abstained."))),
 )),
}

class Multiverse:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS multiverse_runs(
              id TEXT PRIMARY KEY, actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
              world TEXT NOT NULL, stage INTEGER NOT NULL DEFAULT 0,
              evidence INTEGER NOT NULL DEFAULT 0, resilience INTEGER NOT NULL DEFAULT 5,
              capacity INTEGER NOT NULL DEFAULT 4, created REAL NOT NULL,
              finished REAL, abandoned REAL);
            CREATE TABLE IF NOT EXISTS multiverse_moves(
              run TEXT REFERENCES multiverse_runs(id) ON DELETE CASCADE,
              stage INTEGER NOT NULL, choice INTEGER NOT NULL CHECK(choice BETWEEN 0 AND 2),
              evidence INTEGER NOT NULL,resilience INTEGER NOT NULL,capacity INTEGER NOT NULL,
              PRIMARY KEY(run,stage));
            CREATE INDEX IF NOT EXISTS multiverse_actor ON multiverse_runs(actor,created);
            CREATE TABLE IF NOT EXISTS multiverse_seals(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              world TEXT NOT NULL,earned REAL NOT NULL,PRIMARY KEY(actor,world));
            """)
    def _mv_row(self,db,actor,run):
        self._profile(db,actor)
        if not isinstance(run,str) or len(run)!=20:raise ValueError("Invalid timeline ID.")
        r=db.execute("SELECT * FROM multiverse_runs WHERE id=? AND actor=?",(run,actor)).fetchone()
        if not r:raise ValueError("Timeline unavailable.")
        return r
    @staticmethod
    def _mv_ending(r):
        if r["evidence"]>=6 and r["resilience"]>=6:return "THE LIGHTHOUSE"
        if r["resilience"]>=6:return "THE GUARDIAN"
        if r["evidence"]>=6:return "THE SCHOLAR"
        return "THE FRACTURED ARCHIVE"
    def _mv_view(self,db,actor,run):
        r=self._mv_row(db,actor,run);w=WORLDS[r["world"]]
        history=[]
        for m in db.execute("SELECT * FROM multiverse_moves WHERE run=? ORDER BY stage",(run,)):
            c=w.scenes[m["stage"]].choices[m["choice"]]
            history.append({"stage":m["stage"],"choice":c.label,"outcome":c.outcome,
                "evidence":m["evidence"],"resilience":m["resilience"],"capacity":m["capacity"]})
        result={"id":run,"world":r["world"],"title":w.title,"premise":w.premise,"stage":r["stage"],
            "stages":len(w.scenes),"evidence":r["evidence"],"resilience":r["resilience"],"capacity":r["capacity"],
            "history":history,"complete":r["finished"] is not None,"abandoned":r["abandoned"] is not None}
        if result["complete"]:result["ending"]=self._mv_ending(r)
        elif not result["abandoned"]:
            scene=w.scenes[r["stage"]]
            result.update({"scene":scene.title,"briefing":scene.briefing,
                "choices":[{"index":i,"label":c.label,"cost":-c.capacity,"available":r["capacity"]+c.capacity>=0}
                    for i,c in enumerate(scene.choices)]})
        return result
    def multiverse_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            rows=[self._mv_view(db,actor,r[0]) for r in db.execute(
                "SELECT id FROM multiverse_runs WHERE actor=? ORDER BY created DESC,id DESC LIMIT 5",(actor,))]
            return {"worlds":[{"id":k,"title":w.title,"premise":w.premise} for k,w in WORLDS.items()],"runs":rows}
    def multiverse_start(self,actor,world):
        if not isinstance(world,str) or world not in WORLDS:raise ValueError("Unknown fictional world.")
        with self.tx() as db:
            self._profile(db,actor)
            old=db.execute("SELECT id FROM multiverse_runs WHERE actor=? AND finished IS NULL AND abandoned IS NULL",(actor,)).fetchone()
            if old:raise ValueError("Resume or explicitly abandon your active timeline first.")
            # Bound replay history; permanent completion seals are separate.
            db.execute("""DELETE FROM multiverse_runs WHERE actor=? AND id NOT IN
                (SELECT id FROM multiverse_runs WHERE actor=? ORDER BY created DESC,id DESC LIMIT 19)""",(actor,actor))
            run=secrets.token_hex(10)
            db.execute("INSERT INTO multiverse_runs(id,actor,world,created) VALUES(?,?,?,?)",(run,actor,world,self.clock()))
            return self._mv_view(db,actor,run)
    def multiverse_status(self,actor,run):
        with self.read_tx() as db:return self._mv_view(db,actor,run)
    def multiverse_choose(self,actor,run,stage,choice):
        if type(stage) is not int or type(choice) is not int or choice not in range(3):raise ValueError("Invalid choice.")
        with self.tx() as db:
            r=self._mv_row(db,actor,run)
            if r["finished"] is not None or r["abandoned"] is not None or r["stage"]!=stage:raise ValueError("Stale timeline decision. Refresh.")
            world=WORLDS[r["world"]];c=world.scenes[stage].choices[choice]
            capacity=r["capacity"]+c.capacity
            if capacity<0:raise ValueError("Insufficient fictional analytical capacity.")
            evidence=max(0,r["evidence"]+c.evidence);resilience=max(0,r["resilience"]+c.resilience)
            db.execute("INSERT INTO multiverse_moves VALUES(?,?,?,?,?,?)",(run,stage,choice,evidence,resilience,capacity))
            finished=stage+1==len(world.scenes)
            db.execute("UPDATE multiverse_runs SET stage=?,evidence=?,resilience=?,capacity=?,finished=? WHERE id=?",
                (stage+1,evidence,resilience,capacity,self.clock() if finished else None,run))
            if finished:db.execute("INSERT OR IGNORE INTO multiverse_seals VALUES(?,?,?)",(actor,r["world"],self.clock()))
            return self._mv_view(db,actor,run)
    def multiverse_abandon(self,actor,run):
        with self.tx() as db:
            r=self._mv_row(db,actor,run)
            if r["finished"] is not None or r["abandoned"] is not None:raise ValueError("Timeline already closed.")
            db.execute("UPDATE multiverse_runs SET abandoned=? WHERE id=?",(self.clock(),run))
            return True
    def multiverse_compare(self,actor,first,second):
        if first==second:raise ValueError("Select two different completed timelines.")
        with self.read_tx() as db:
            a=self._mv_view(db,actor,first);b=self._mv_view(db,actor,second)
            if not a["complete"] or not b["complete"] or a["world"]!=b["world"]:
                raise ValueError("Two completed timelines from the same world required.")
            return {"world":a["title"],"first":a,"second":b,
                "delta":{k:b[k]-a[k] for k in ("evidence","resilience","capacity")},
                "qualification":"Authored counterfactual game outcomes, not empirical causal estimates."}
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["multiverse_seals"]=["Timeline Explorer: "+WORLDS[r[0]].title for r in db.execute(
            "SELECT world FROM multiverse_seals WHERE actor=? ORDER BY earned,world",(actor,))]
        return p

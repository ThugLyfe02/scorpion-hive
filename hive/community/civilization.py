"""CIVILIZATION / TRIBUNAL: a shared fictional institution built by real members.

Participation receipts derive from completed server-owned experiences. No
currency, wagering, identity disclosure, user-generated executable or live
market claims. All voting and construction are transactional.
"""
from dataclasses import dataclass

DISTRICTS={
 "observatory":("CHRONOS OBSERVATORY","Recover evidence and build a reliable observation station.",3),
 "citadel":("AEGIS CITADEL","Develop robust reasoning and protect the fictional research archive.",3),
 "forum":("TRIBUNAL FORUM","Investigate claims, dissent and establish a culture of corroboration.",3),
 "atlas":("INFINITE ATLAS","Preserve lessons and build a shared map of knowledge.",3),
}
# These dispatches become playable only when the community constructs a district.
DISPATCHES={
 "observatory":("THE TIME FRACTURE","A fictional sensor report is corrected after a decision. Which record belongs in a point-in-time evaluation?",
    ("The corrected report regardless of timing","The report available at the decision","The report with the largest signal"),1,
    "A valid decision-time record excludes information published later."),
 "citadel":("THE BROKEN SHIELD","A recovery worker finds an uncertain side effect after a crash. What is the strongest immediate step?",
    ("Reconcile against authoritative state and fence stale leases","Replay every operation","Assume that timeout means no side effect"),0,
    "Recovery must distinguish an uncertain external outcome from a confirmed failure."),
 "forum":("THE FINAL DISSENT","A council has two competing interpretations and insufficient independent evidence. What is the strongest disposition?",
    ("Publish the interpretation with the most supporters","Reject both forever","Record uncertainty and specify what evidence would resolve the dispute"),2,
    "A bounded disposition separates the present evidence from future tests."),
 "atlas":("THE LIVING INDEX","A source is withdrawn. One finding depends on it while another has independent evidence. What should happen?",
    ("Delete the entire index","Invalidate the dependent finding and preserve the independent one","Keep all conclusions active"),1,
    "Dependency-aware invalidation preserves unrelated knowledge and flags affected conclusions."),
}

@dataclass(frozen=True)
class Hearing:
    claim:str
    exhibits:tuple[str,str,str]
    counterarguments:tuple[str,str,str]
    dispositions:tuple[str,str,str]
    correct:tuple[int,int,int]
    debrief:str

HEARINGS={
 "echo-v1":Hearing("Three reports independently confirm a fictional discovery.",
   ("All reports quote one original bulletin.","The report has an attractive graph.","The authors use different fonts."),
   ("Different fonts prove independence.","Agreement may reflect a common source.","The report is popular."),
   ("Publish as independently verified.","Reject every claim forever.","Withhold corroboration pending independent evidence."),(0,1,2),
   "Shared provenance undermines independent corroboration. A bounded judgment preserves the possibility of later verification."),
 "edge-v1":Hearing("A selected fictional model's 98% score proves future generalization.",
   ("The same test set was used throughout selection.","The model has an impressive name.","One chart uses a logarithmic axis."),
   ("Repeated selection on the test set biases the reported winner.","A high score makes the dataset independent.","More variants always prove robustness."),
   ("Declare future performance proven.","Treat the result as exploratory; require a frozen external evaluation.","Delete every previous experiment."),(0,0,1),
   "Selection bias is not resolved by a better headline score. Preserve the exploratory result and seek independent evidence."),
 "clock-v1":Hearing("A fictional replay legitimately used a corrected record to make an earlier decision.",
   ("The correction was published after the decision.","The original record had a typo.","The final report is formatted well."),
   ("Later accuracy overrides timing.","Revisions make timestamps irrelevant.","The decision could not have used information unavailable at that time."),
   ("Reconstruct the point-in-time record.","Use the latest value for every past decision.","Assume timing is unrelated."),(0,2,0),
   "Decision-time availability, not the latest revision, governs a valid historical replay."),
}

class Civilization:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS tribunal_runs(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, hearing TEXT NOT NULL,
              stage INTEGER NOT NULL DEFAULT 0, completed REAL, PRIMARY KEY(actor,hearing));
            CREATE TABLE IF NOT EXISTS tribunal_moves(
              actor TEXT NOT NULL, hearing TEXT NOT NULL, stage INTEGER NOT NULL,
              choice INTEGER NOT NULL CHECK(choice BETWEEN 0 AND 2),
              PRIMARY KEY(actor,hearing,stage),
              FOREIGN KEY(actor,hearing) REFERENCES tribunal_runs(actor,hearing) ON DELETE CASCADE);
            CREATE TABLE IF NOT EXISTS city_support(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              district TEXT NOT NULL, created REAL NOT NULL, PRIMARY KEY(actor,district));
            CREATE TABLE IF NOT EXISTS city_dispatches(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              district TEXT NOT NULL,choice INTEGER NOT NULL CHECK(choice BETWEEN 0 AND 2),
              occurred REAL NOT NULL,PRIMARY KEY(actor,district));
            CREATE TABLE IF NOT EXISTS city_unlocks(
              district TEXT PRIMARY KEY, unlocked REAL NOT NULL);
            """)
    @staticmethod
    def _hearing(hearing):
        if not isinstance(hearing,str) or hearing not in HEARINGS:raise ValueError("Unknown hearing.")
        return HEARINGS[hearing]
    def _tribunal_view(self,db,actor,hearing):
        self._profile(db,actor);h=self._hearing(hearing)
        row=db.execute("SELECT stage,completed FROM tribunal_runs WHERE actor=? AND hearing=?",(actor,hearing)).fetchone()
        if not row:raise ValueError("Open the hearing first.")
        n=row["stage"];r={"id":hearing,"claim":h.claim,"stage":n,"complete":row["completed"] is not None}
        if r["complete"]:
            choices=[x[0] for x in db.execute("SELECT choice FROM tribunal_moves WHERE actor=? AND hearing=? ORDER BY stage",(actor,hearing))]
            r.update({"supported":sum(a==b for a,b in zip(choices,h.correct)),"debrief":h.debrief,
                "review":[{"stage":label,"selected":options[a],"supported":options[b]} for label,options,a,b in zip(
                    ("Evidence","Dissent","Disposition"),(h.exhibits,h.counterarguments,h.dispositions),choices,h.correct)]})
        else:
            r.update({"stage_title":("Select relevant evidence","Identify the strongest dissent","Issue a bounded disposition")[n],
                "choices":(h.exhibits,h.counterarguments,h.dispositions)[n]})
        return r
    def tribunal_open(self,actor,hearing):
        self._hearing(hearing)
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("INSERT OR IGNORE INTO tribunal_runs(actor,hearing) VALUES(?,?)",(actor,hearing))
            return self._tribunal_view(db,actor,hearing)
    def tribunal_choose(self,actor,hearing,stage,choice):
        if type(stage) is not int or type(choice) is not int or choice not in range(3):raise ValueError("Invalid hearing choice.")
        with self.tx() as db:
            r=self._tribunal_view(db,actor,hearing)
            if r["complete"] or r["stage"]!=stage:raise ValueError("Hearing changed. Refresh.")
            db.execute("INSERT INTO tribunal_moves VALUES(?,?,?,?)",(actor,hearing,stage,choice))
            db.execute("UPDATE tribunal_runs SET stage=?,completed=? WHERE actor=? AND hearing=?",
                (stage+1,self.clock() if stage==2 else None,actor,hearing))
            return self._tribunal_view(db,actor,hearing)
    def tribunal_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            return [{"id":k,"claim":v.claim,"complete":bool(db.execute("SELECT 1 FROM tribunal_runs WHERE actor=? AND hearing=? AND completed IS NOT NULL",(actor,k)).fetchone())} for k,v in HEARINGS.items()]
    @staticmethod
    def _city_eligible(db,actor,district):
        # Each district requires a different canonical accomplishment; completion,
        # not correctness or spending, is the entry criterion.
        sql={
          "observatory":"SELECT 1 FROM oracle_runs WHERE actor=? AND finished IS NOT NULL",
          "citadel":"SELECT 1 FROM multiverse_seals WHERE actor=?",
          "forum":"SELECT 1 FROM tribunal_runs WHERE actor=? AND completed IS NOT NULL",
          "atlas":"SELECT 1 FROM vault_runs WHERE actor=? AND answer IS NOT NULL",
        }[district]
        return bool(db.execute(sql,(actor,)).fetchone())
    def _city_view(self,db,actor):
        self._profile(db,actor)
        nodes=[]
        for k,(name,description,threshold) in DISTRICTS.items():
            count=db.execute("SELECT COUNT(*) FROM city_support WHERE district=?",(k,)).fetchone()[0]
            nodes.append({"id":k,"title":name,"description":description,"threshold":threshold,"support":count,
                "unlocked":bool(db.execute("SELECT 1 FROM city_unlocks WHERE district=?",(k,)).fetchone()),
                "eligible":self._city_eligible(db,actor,k),
                "contributed":bool(db.execute("SELECT 1 FROM city_support WHERE district=? AND actor=?",(k,actor)).fetchone())})
        return {"districts":nodes,"unlocked":sum(x["unlocked"] for x in nodes),
            "qualification":"Fictional community construction. No monetary rewards or operational authority."}
    def civilization(self,actor):
        with self.read_tx() as db:return self._city_view(db,actor)
    def city_support(self,actor,district):
        if not isinstance(district,str) or district not in DISTRICTS:raise ValueError("Unknown district.")
        with self.tx() as db:
            self._profile(db,actor)
            if not self._city_eligible(db,actor,district):raise ValueError("Complete the corresponding learning experience first.")
            db.execute("INSERT OR IGNORE INTO city_support VALUES(?,?,?)",(actor,district,self.clock()))
            count=db.execute("SELECT COUNT(*) FROM city_support WHERE district=?",(district,)).fetchone()[0]
            if count>=DISTRICTS[district][2]:db.execute("INSERT OR IGNORE INTO city_unlocks VALUES(?,?)",(district,self.clock()))
            return self._city_view(db,actor)
    def _city_dispatch(self,db,actor,district):
        self._profile(db,actor)
        if not isinstance(district,str) or district not in DISPATCHES:raise ValueError("Unknown district.")
        if not db.execute("SELECT 1 FROM city_unlocks WHERE district=?",(district,)).fetchone():raise ValueError("District not constructed yet.")
        title,prompt,choices,answer,explanation=DISPATCHES[district]
        row=db.execute("SELECT choice FROM city_dispatches WHERE actor=? AND district=?",(actor,district)).fetchone()
        result={"id":district,"title":title,"prompt":prompt,"choices":choices,"complete":row is not None}
        if row is not None:result.update({"correct":row[0]==answer,"explanation":explanation})
        return result
    def city_dispatch(self,actor,district):
        with self.read_tx() as db:return self._city_dispatch(db,actor,district)
    def city_dispatch_answer(self,actor,district,choice):
        if type(choice) is not int or choice not in range(3):raise ValueError("Invalid answer.")
        with self.tx() as db:
            self._city_dispatch(db,actor,district)
            db.execute("INSERT OR IGNORE INTO city_dispatches VALUES(?,?,?,?)",(actor,district,choice,self.clock()))
            return self._city_dispatch(db,actor,district)
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["tribunal_completed"]=db.execute("SELECT COUNT(*) FROM tribunal_runs WHERE actor=? AND completed IS NOT NULL",(actor,)).fetchone()[0]
        p["city_contributions"]=[DISTRICTS[r[0]][0] for r in db.execute("SELECT district FROM city_support WHERE actor=? ORDER BY district",(actor,))]
        p["district_dispatches"]=db.execute("SELECT COUNT(*) FROM city_dispatches WHERE actor=?",(actor,)).fetchone()[0]
        return p

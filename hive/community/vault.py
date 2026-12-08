"""Solo evidence-chain mysteries and cooperative constellation.
Authored fiction, no user text, external data, inference, or repeat XP.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Dossier:
    title:str
    premise:str
    exhibits:tuple[tuple[str,str],...]
    choices:tuple[str,str,str]
    answer:int
    debrief:str
    seal:str

DOSSIERS={
 "echo-v1":Dossier("THE ECHO CHAMBER",
    "A research report claims three independent sources verified a surprising event. Reconstruct the evidence chain before signing the report.",
    (("A / The headline","A news summary links to the original North Archive bulletin."),
     ("B / The broadcast","A second outlet quotes the North Archive bulletin verbatim."),
     ("C / The independent record","A separate registry recorded the event before the bulletin was published."),
     ("D / The correction","North Archive later corrected its original timestamp.")),
    ("The headline and broadcast provide independent corroboration","Inspect the independent registry and reconcile the correction","The correction proves every source is false"),1,
    "Multiple outlets can share a source. The separately recorded registry provides a different evidence path, but timestamps still need reconciliation.","Echo Cartographer"),
 "chronicle-v1":Dossier("THE MISSING HOUR",
    "The fictional station's replay shows a remarkably prescient decision. One timestamp may explain everything.",
    (("A / The decision","Decision log: 10:00 UTC."),
     ("B / The first release","Original observation published at 09:45 UTC."),
     ("C / The revised record","Corrected observation published at 11:00 UTC."),
     ("D / The feature snapshot","The replay used the 11:00 correction for its 10:00 decision.")),
    ("Rebuild using only the 09:45 observation available at decision time","Keep the later correction because it is more accurate","Remove timestamps to avoid confusing the model"),0,
    "The corrected observation was not available at 10:00. Using it in the earlier decision creates look-ahead leakage.","Chronicle Keeper"),
 "mirage-v1":Dossier("THE IMPOSSIBLE TROPHY",
    "A fictional research council presents a winning algorithm. Determine whether its celebrated score survives independent review.",
    (("A / The winner","A single variant achieved 98% on an authored evaluation."),
     ("B / The search history","The team searched 4,000 variants."),
     ("C / The evaluation ledger","The same evaluation was consulted throughout selection."),
     ("D / The untouched archive","A separate partition exists but has never been scored.")),
    ("Publish the 98% score as generalization evidence","Search more variants on the same evaluation","Freeze the selected candidate and evaluate the untouched partition"),2,
    "Repeatedly consulting an evaluation makes it part of selection. A separate frozen partition is necessary for a stronger comparison.","Mirage Breaker"),
}
# Permanent fictional lore, not time-limited rewards. Shared milestones count
# distinct current opted-in seal holders, not visits, clicks, or raw membership.
CONSTELLATION=(
    (1,"FIRST SIGNAL","A single analyst recovered a fragment of the archive."),
    (3,"TRIANGULATION","Independent investigations have begun to form a constellation."),
    (5,"THE CHORUS","Several analysts have contributed to a shared evidence culture."),
    (10,"THE LIGHTHOUSE","The archive now has a broader community of investigators."),
)

class Vault:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS vault_runs(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              dossier TEXT NOT NULL, inspected INTEGER NOT NULL DEFAULT 0 CHECK(inspected BETWEEN 0 AND 15),
              answer INTEGER CHECK(answer BETWEEN 0 AND 2), created REAL NOT NULL, finished REAL,
              PRIMARY KEY(actor,dossier));
            CREATE TABLE IF NOT EXISTS vault_milestones(
              threshold INTEGER PRIMARY KEY, reached REAL NOT NULL);
            """)
    @staticmethod
    def _vault_case(dossier):
        if not isinstance(dossier,str) or dossier not in DOSSIERS:raise ValueError("Unknown dossier.")
        return DOSSIERS[dossier]
    def _vault_view(self,db,actor,dossier):
        self._profile(db,actor);case=self._vault_case(dossier)
        row=db.execute("SELECT inspected,answer FROM vault_runs WHERE actor=? AND dossier=?",(actor,dossier)).fetchone()
        if not row:raise ValueError("Open the dossier first.")
        mask=row["inspected"];finished=row["answer"] is not None
        r={"id":dossier,"title":case.title,"premise":case.premise,
           "exhibits":[{"index":n,"label":label,"text":text if mask&(1<<n) else None} for n,(label,text) in enumerate(case.exhibits)],
           "inspected":mask.bit_count(),"complete":finished,"choices":case.choices if mask==15 and not finished else None}
        if finished:
            r.update({"correct":row["answer"]==case.answer,"debrief":case.debrief,"seal":case.seal})
        return r
    def vault_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            rows={r["dossier"]:r for r in db.execute("SELECT dossier,inspected,answer FROM vault_runs WHERE actor=?",(actor,))}
            return [{"id":k,"title":v.title,"premise":v.premise,
                "inspected":rows[k]["inspected"].bit_count() if k in rows else 0,
                "complete":k in rows and rows[k]["answer"] is not None} for k,v in DOSSIERS.items()]
    def vault_open(self,actor,dossier):
        self._vault_case(dossier)
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("INSERT OR IGNORE INTO vault_runs(actor,dossier,created) VALUES(?,?,?)",(actor,dossier,self.clock()))
            return self._vault_view(db,actor,dossier)
    def vault_inspect(self,actor,dossier,index):
        if type(index) is not int or index not in range(4):raise ValueError("Unknown exhibit.")
        self._vault_case(dossier)
        with self.tx() as db:
            self._profile(db,actor)
            if not db.execute("UPDATE vault_runs SET inspected=inspected | ? WHERE actor=? AND dossier=?",
                (1<<index,actor,dossier)).rowcount:raise ValueError("Open the dossier first.")
            return self._vault_view(db,actor,dossier)
    def vault_answer(self,actor,dossier,answer):
        if type(answer) is not int or answer not in range(3):raise ValueError("Invalid verdict.")
        self._vault_case(dossier)
        with self.tx() as db:
            self._profile(db,actor)
            row=db.execute("SELECT inspected,answer FROM vault_runs WHERE actor=? AND dossier=?",(actor,dossier)).fetchone()
            if not row or row["inspected"]!=15:raise ValueError("Inspect all four exhibits first.")
            if row["answer"] is None:
                db.execute("UPDATE vault_runs SET answer=?,finished=? WHERE actor=? AND dossier=?",(answer,self.clock(),actor,dossier))
                self._constellation_update(db)
            return self._vault_view(db,actor,dossier)
    def _expedition_completed(self,db):
        self._constellation_update(db)
    def _constellation_count(self,db):
        return db.execute("""SELECT COUNT(*) FROM (
            SELECT actor FROM vault_runs WHERE answer IS NOT NULL UNION
            SELECT actor FROM expedition_seals)""").fetchone()[0]
    def _constellation_update(self,db):
        n=self._constellation_count(db)
        db.executemany("INSERT OR IGNORE INTO vault_milestones VALUES(?,?)",
            [(threshold,self.clock()) for threshold,_,_ in CONSTELLATION if n>=threshold])
    def constellation(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            reached={r[0] for r in db.execute("SELECT threshold FROM vault_milestones")}
            n=self._constellation_count(db)
            return {"contributors":n,"nodes":[{"threshold":t,"title":name,"unlocked":t in reached,
                "lore":lore if t in reached else None} for t,name,lore in CONSTELLATION]}
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["vault_seals"]=[DOSSIERS[r[0]].seal for r in db.execute("SELECT dossier FROM vault_runs WHERE actor=? AND answer IS NOT NULL ORDER BY finished,dossier",(actor,)) if r[0] in DOSSIERS]
        return p

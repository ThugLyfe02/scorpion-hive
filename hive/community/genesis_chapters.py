"""Civic dispatches: authored narrative chapters unlocked by live evidence.

Completion is historical; access to unfinished content follows current district
support. No repeat XP, account ranking, or client-authoritative scoring.
"""
from .qualification import canonical_digest

CHAPTERS={
 "citadel":("THE AEGIS ACCORD",(
  ("A simulated defense grid is overloaded. Which policy best protects existing work?",("Admit every request","Reserve capacity and reject excess","Disable all error reporting"),1,"Explicit capacity reservation protects foreground work."),
  ("An ally reports victory while the independent record is missing. What now?",("Record a qualified win","Give victory to both teams","Keep the outcome unresolved until verified"),2,"A claim is not evidence of its own success."),
 )),
 "observatory":("THE DISSONANT STAR",(
  ("Three observatories report the same signal from one shared sensor. How many independent sensor sources are established?",("One","Three","Zero because the reports agree"),0,"Shared provenance prevents counting copies as independent."),
  ("A corrected observation arrived after the original decision. How should it be used?",("Replace the original input","Evaluate separately without rewriting the decision-time record","Delete the original decision"),1,"Preserve information availability at decision time."),
 )),
 "foundry":("THE ARCHITECT'S OATH",(
  ("A creator map contains an unreachable core. What should the publication pipeline do?",("Publish with a warning","Ignore the core","Refuse qualification until the map is corrected"),2,"Reachability is a necessary map contract."),
  ("A reviewed map is changed after its digest was approved. What happens?",("Require new exact-content review","Reuse approvals","Approve automatically if the title matches"),0,"An approval applies to the exact reviewed artifact."),
 )),
 "athenaeum":("THE INFINITE PROOF",(
  ("A hypothesis passes 100 generated cases. What can be concluded?",("It is universally true","It passed those sampled cases","It cannot fail on real data"),1,"Finite tests support finite claims, not universal proofs."),
  ("A learner corrects a failed problem after a debrief. How should the record change?",("Replace the first result","Discard the recovery attempt","Preserve both initial and recovery evidence"),2,"Separate learning from initial competence measurement."),
 )),
 "rift":("THE WITHDRAWN WORLD",(
  ("One withdrawn source supports a finding that supports a report. Which nodes must be invalidated?",("The source and dependent finding/report","Every unrelated finding","Only the report"),0,"Propagate invalidation along the dependency graph."),
  ("A local game client submits a victory score without server evidence. What is its status?",("Official milestone","Unverified practice outcome","Proof of professional expertise"),1,"Client practice is not an authoritative account accomplishment."),
 )),
 "convergence":("THE SAME TWO WITNESSES",(
  ("A teammate disconnects just before relay completion. A third player enters the pad. What should happen?",("Award all three","Carry over the old timer","Restart synchronization for the new exact pair"),2,"The same two participants must hold the objective throughout."),
  ("A room reports success but persistence failed. What should the UI show?",("Success pending evidence","Verified account award","A fabricated substitute receipt"),0,"Room-local success and durable completion are distinct."),
 )),
}
VERSION="genesis-civic-v1"

class GenesisChapters:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS genesis_chapter_answers(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              chapter TEXT NOT NULL,version TEXT NOT NULL,stage INTEGER NOT NULL,
              choice INTEGER NOT NULL CHECK(choice BETWEEN 0 AND 2),occurred REAL NOT NULL,
              PRIMARY KEY(actor,chapter,version,stage));
            CREATE TABLE IF NOT EXISTS genesis_chapter_seals(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              chapter TEXT NOT NULL,version TEXT NOT NULL,earned REAL NOT NULL,
              digest TEXT NOT NULL,PRIMARY KEY(actor,chapter,version));
            """)
    def _chapter(self,db,actor,chapter):
        self._profile(db,actor)
        if not isinstance(chapter,str) or chapter not in CHAPTERS:raise ValueError("Unknown chapter.")
        title,questions=CHAPTERS[chapter]
        answers=[r[0] for r in db.execute("SELECT choice FROM genesis_chapter_answers WHERE actor=? AND chapter=? AND version=? ORDER BY stage",(actor,chapter,VERSION))]
        opened=self._district_counts(db)[chapter]["unlocked"]
        n=len(answers)
        result={"id":chapter,"title":title,"version":VERSION,"stage":n,"total":len(questions),"complete":n==len(questions),"unlocked":opened}
        if result["complete"]:
            result["correct"]=sum(a==q[2] for a,q in zip(answers,questions))
            result["review"]=[{"prompt":q[0],"chosen":q[1][a],"supported":q[1][q[2]],"explanation":q[3]} for a,q in zip(answers,questions)]
            seal=db.execute("SELECT digest FROM genesis_chapter_seals WHERE actor=? AND chapter=? AND version=?",(actor,chapter,VERSION)).fetchone()
            if not seal or seal[0]!=canonical_digest({"chapter":chapter,"version":VERSION,"answers":answers}):raise ValueError("Chapter evidence mismatch.")
            result["digest"]=seal[0]
        elif opened:
            q=questions[n];result.update({"prompt":q[0],"choices":q[1]})
        return result
    def genesis_chapter(self,actor,chapter):
        with self.read_tx() as db:return self._chapter(db,actor,chapter)
    def genesis_answer(self,actor,chapter,stage,choice):
        if type(stage) is not int or type(choice) is not int or choice not in range(3):raise ValueError("Invalid decision.")
        with self.tx() as db:
            r=self._chapter(db,actor,chapter)
            if r["complete"] or not r["unlocked"] or stage!=r["stage"]:raise ValueError("Chapter changed or district unavailable.")
            now=self.clock();db.execute("INSERT INTO genesis_chapter_answers VALUES(?,?,?,?,?,?)",(actor,chapter,VERSION,stage,choice,now))
            if stage+1==r["total"]:
                answers=[x[0] for x in db.execute("SELECT choice FROM genesis_chapter_answers WHERE actor=? AND chapter=? AND version=? ORDER BY stage",(actor,chapter,VERSION))]
                digest=canonical_digest({"chapter":chapter,"version":VERSION,"answers":answers})
                db.execute("INSERT INTO genesis_chapter_seals VALUES(?,?,?,?,?)",(actor,chapter,VERSION,now,digest))
            return self._chapter(db,actor,chapter)
    def _metropolis(self,db,actor):
        r=super()._metropolis(db,actor)
        seals={x[0] for x in db.execute("SELECT chapter FROM genesis_chapter_seals WHERE actor=? AND version=?",(actor,VERSION))}
        for d in r["districts"]:
            d["chapter_title"]=CHAPTERS[d["id"]][0];d["chapter_complete"]=d["id"] in seals
        r["chapters_completed"]=len(seals)
        return r
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["genesis_chapters"]=db.execute("SELECT COUNT(*) FROM genesis_chapter_seals WHERE actor=? AND version=?",(actor,VERSION)).fetchone()[0]
        return p

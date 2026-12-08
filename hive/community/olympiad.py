"""Founder-published, bounded educational competitions.

Questions are versioned and authored. First answers lock; no score before
the announced closing time. Anonymous rankings are opt-in. No prizes or
financial value. Public source code means this is not a proctored exam.
"""
import re
import secrets
from dataclasses import dataclass

@dataclass(frozen=True)
class Challenge:
    topic:str
    prompt:str
    choices:tuple[str,str,str]
    answer:int
    explanation:str

PACKS={
 "genesis-v1":(
    Challenge("Mathematics","A sequence doubles each step, starting at 3. What is its sixth term?",("48","96","192"),1,"3 × 2^5 = 96."),
    Challenge("Research","A model was selected after testing 500 variants on the same evaluation. What is the strongest next step?",("Report only the winner","Freeze the candidate and evaluate a distinct partition","Search another 500 variants"),1,"Selection on an evaluation makes it development evidence."),
    Challenge("Engineering","An operation times out after sending a request. Its side effect is unknown. What is the safer next action?",("Replay immediately","Mark success","Reconcile with authoritative state"),2,"A timeout is not proof the operation failed."),
    Challenge("Probability","Two independent events each have probability 25%. What is the probability neither occurs?",("56.25%","50%","6.25%"),0,"(3/4)^2 = 9/16."),
    Challenge("Systems","An experiment consumes all worker capacity. Interactive p95 latency rises. Which change most directly bounds interference?",("Reserve interactive capacity and bound research jobs","Increase all concurrency without measurement","Remove latency telemetry"),0,"Separate admission limits protect foreground capacity."),
    Challenge("Evidence","Three citations quote a single underlying observation. How many independently observed events are established by those citations alone?",("Three","One at most","Six"),1,"Copies are not independent observations."),
 ),
}
CODE=re.compile(r"[a-z0-9-]{3,24}")

class Olympiad:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS olympiad_events(
              code TEXT PRIMARY KEY, pack TEXT NOT NULL, title TEXT NOT NULL,
              opens REAL NOT NULL, closes REAL NOT NULL, cancelled INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS olympiad_entries(
              event TEXT REFERENCES olympiad_events(code), actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              alias TEXT NOT NULL, visible INTEGER NOT NULL DEFAULT 0 CHECK(visible IN(0,1)),
              PRIMARY KEY(event,actor), UNIQUE(event,alias));
            CREATE TABLE IF NOT EXISTS olympiad_answers(
              event TEXT NOT NULL,actor TEXT NOT NULL,stage INTEGER NOT NULL,
              choice INTEGER NOT NULL CHECK(choice BETWEEN 0 AND 2),
              PRIMARY KEY(event,actor,stage),
              FOREIGN KEY(event,actor) REFERENCES olympiad_entries(event,actor) ON DELETE CASCADE);
            """)
    def olympiad_publish(self,code,title,minutes,pack="genesis-v1"):
        """Operator-only caller; immutable schedule and question version."""
        if not isinstance(code,str) or not CODE.fullmatch(code) or not isinstance(title,str) or not 3<=len(title.strip())<=70:
            raise ValueError("Invalid event code or title.")
        if type(minutes) is not int or not 15<=minutes<=10080 or pack not in PACKS:raise ValueError("Choose 15 minutes to seven days.")
        with self.tx() as db:
            if db.execute("SELECT 1 FROM olympiad_events WHERE code=?",(code,)).fetchone():raise ValueError("Event code already exists.")
            now=self.clock()
            if db.execute("SELECT COUNT(*) FROM olympiad_events WHERE cancelled=0 AND closes>?",(now,)).fetchone()[0]>=4:raise ValueError("Too many open events.")
            if db.execute("SELECT COUNT(*) FROM olympiad_events").fetchone()[0]>=128:raise ValueError("Event archive capacity reached.")
            db.execute("INSERT INTO olympiad_events(code,pack,title,opens,closes) VALUES(?,?,?,?,?)",(code,pack,title.strip(),now,now+minutes*60))
    def olympiad_cancel(self,code):
        with self.tx() as db:
            if not db.execute("UPDATE olympiad_events SET cancelled=1 WHERE code=? AND cancelled=0 AND closes>?",(code,self.clock())).rowcount:raise ValueError("No open event to cancel.")
    @staticmethod
    def _olympiad_event(db,code):
        if not isinstance(code,str) or not CODE.fullmatch(code):raise ValueError("Invalid event code.")
        e=db.execute("SELECT * FROM olympiad_events WHERE code=?",(code,)).fetchone()
        if not e:raise ValueError("Event unavailable.")
        return e
    def _olympiad_view(self,db,actor,code):
        self._profile(db,actor);e=self._olympiad_event(db,code);pack=PACKS[e["pack"]]
        entry=db.execute("SELECT alias,visible FROM olympiad_entries WHERE event=? AND actor=?",(code,actor)).fetchone()
        if not entry:raise ValueError("Join the event first.")
        answers=[r[0] for r in db.execute("SELECT choice FROM olympiad_answers WHERE event=? AND actor=? ORDER BY stage",(code,actor))]
        closed=self.clock()>=e["closes"];n=len(answers)
        r={"code":code,"title":e["title"],"stage":n,"total":len(pack),"closed":closed,"cancelled":bool(e["cancelled"]),
           "alias":entry["alias"],"visible":bool(entry["visible"]),"closes":e["closes"],"complete":n==len(pack)}
        if e["cancelled"]:return r
        if closed:
            r["score"]=sum(a==q.answer for a,q in zip(answers,pack))
            # No answer keys for unattempted questions.
            r["debrief"]=[{"topic":q.topic,"prompt":q.prompt,"your_answer":q.choices[a],"correct":q.choices[q.answer],"explanation":q.explanation}
                          for a,q in zip(answers,pack)]
        elif n<len(pack):
            q=pack[n];r.update({"topic":q.topic,"prompt":q.prompt,"choices":q.choices})
        return r
    def olympiad_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            return [dict(r) for r in db.execute("""SELECT e.code,e.title,e.closes,e.cancelled,
                m.actor IS NOT NULL AS joined FROM olympiad_events e
                LEFT JOIN olympiad_entries m ON e.code=m.event AND m.actor=?
                ORDER BY e.opens DESC,e.code LIMIT 10""",(actor,))]
    def olympiad_join(self,actor,code):
        with self.tx() as db:
            self._profile(db,actor);e=self._olympiad_event(db,code)
            old=db.execute("SELECT 1 FROM olympiad_entries WHERE actor=? AND event=?",(actor,code)).fetchone()
            if not old:
                if e["cancelled"] or self.clock()>=e["closes"]:raise ValueError("Registration closed.")
                db.execute("INSERT INTO olympiad_entries(event,actor,alias) VALUES(?,?,?)",(code,actor,"Analyst-"+secrets.token_hex(4)))
            return self._olympiad_view(db,actor,code)
    def olympiad_status(self,actor,code):
        with self.read_tx() as db:return self._olympiad_view(db,actor,code)
    def olympiad_answer(self,actor,code,stage,choice):
        if type(stage) is not int or type(choice) is not int or choice not in range(3):raise ValueError("Invalid answer.")
        with self.tx() as db:
            r=self._olympiad_view(db,actor,code)
            if r["cancelled"] or r["closed"] or r["complete"] or r["stage"]!=stage:raise ValueError("Event or question closed. Refresh.")
            db.execute("INSERT INTO olympiad_answers VALUES(?,?,?,?)",(code,actor,stage,choice))
            return self._olympiad_view(db,actor,code)
    def olympiad_visibility(self,actor,code,visible):
        if type(visible) is not bool:raise ValueError("Explicit visibility required.")
        with self.tx() as db:
            self._profile(db,actor)
            if not db.execute("UPDATE olympiad_entries SET visible=? WHERE actor=? AND event=?",(int(visible),actor,code)).rowcount:raise ValueError("Join the event first.")
    def olympiad_results(self,actor,code):
        with self.read_tx() as db:
            self._profile(db,actor);e=self._olympiad_event(db,code)
            if e["cancelled"] or self.clock()<e["closes"]:raise ValueError("Results not available.")
            pack=PACKS[e["pack"]]
            # Same fixed pack, complete submissions only. No actor IDs or time tiebreakers.
            rows=db.execute("""SELECT m.alias,a.stage,a.choice FROM olympiad_entries m
                JOIN olympiad_answers a ON a.event=m.event AND a.actor=m.actor
                WHERE m.event=? AND m.visible=1 ORDER BY m.alias,a.stage""",(code,)).fetchall()
            grouped={}
            for r in rows:grouped.setdefault(r["alias"],[]).append(r["choice"])
            scores=[{"alias":alias,"score":sum(x==q.answer for x,q in zip(choices,pack))} for alias,choices in grouped.items() if len(choices)==len(pack)]
            scores.sort(key=lambda x:(-x["score"],x["alias"]))
            previous=None;rank=0
            for i,r in enumerate(scores):
                if r["score"]!=previous:rank=i+1;previous=r["score"]
                r["rank"]=rank
            return {"title":e["title"],"total":len(pack),"standings":scores[:20],"participants":len(scores),"qualification":"Opt-in anonymous authored competition; not proctored or financial."}
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["olympiad_completed"]=sum(1 for e in db.execute("""SELECT e.pack,COUNT(a.stage) AS n FROM olympiad_events e
            JOIN olympiad_answers a ON a.event=e.code WHERE a.actor=? AND e.cancelled=0 AND e.closes<=?
            GROUP BY e.code""",(actor,self.clock())) if e["n"]==len(PACKS[e["pack"]]))
        return p

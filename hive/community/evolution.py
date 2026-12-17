"""NEXUS V3: measurable acquisition and reviewed knowledge releases.

All publication decisions are human-controlled. No external fetching, model
execution, trading or automatic repository writes occur here.
"""
import hashlib
import json
import re
from .catalog import BY_ID
from .contributions import Nexus

class Evolution(Nexus):
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS campaigns(
              code TEXT PRIMARY KEY, mission TEXT NOT NULL, title TEXT NOT NULL,
              created REAL NOT NULL, closed REAL);
            CREATE TABLE IF NOT EXISTS campaign_entries(
              code TEXT REFERENCES campaigns(code), actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              opened REAL NOT NULL, prior INTEGER NOT NULL CHECK(prior IN(0,1)),
              answer INTEGER, correct INTEGER CHECK(correct IN(0,1)), answered REAL,
              PRIMARY KEY(code,actor));
            CREATE TABLE IF NOT EXISTS lesson_releases(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              contribution INTEGER NOT NULL UNIQUE REFERENCES contributions(id) ON DELETE CASCADE,
              editor TEXT NOT NULL, reviewer TEXT, payload TEXT NOT NULL, digest TEXT NOT NULL,
              created REAL NOT NULL, published REAL, retired REAL);
            CREATE TABLE IF NOT EXISTS lesson_attempts(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              lesson INTEGER REFERENCES lesson_releases(id) ON DELETE CASCADE,
              answer INTEGER NOT NULL, correct INTEGER NOT NULL CHECK(correct IN(0,1)),
              occurred REAL NOT NULL, PRIMARY KEY(actor,lesson));
            CREATE INDEX IF NOT EXISTS campaign_entries_time ON campaign_entries(code,opened);
            """)

    def create_campaign(self,code,mission,title):
        title=title.strip()
        if not re.fullmatch(r"[a-z0-9_-]{1,32}",code) or mission not in BY_ID or not 3<=len(title)<=80:
            raise ValueError("Use a short campaign code, catalog mission and title.")
        with self.tx() as db:
            if db.execute("SELECT 1 FROM campaigns WHERE code=?",(code,)).fetchone():
                raise ValueError("Campaign codes are immutable.")
            db.execute("INSERT INTO campaigns VALUES(?,?,?,?,NULL)",(code,mission,title,self.clock()))

    def close_campaign(self,code):
        with self.tx() as db:
            if not db.execute("UPDATE campaigns SET closed=? WHERE code=? AND closed IS NULL",(self.clock(),code)).rowcount:
                raise ValueError("No open campaign with this code.")

    def open_campaign(self,actor,code):
        with self.tx() as db:
            p=self._profile(db,actor)
            c=db.execute("SELECT * FROM campaigns WHERE code=?",(code,)).fetchone()
            if not c or c["closed"] is not None:raise ValueError("Campaign unavailable; regular missions remain open.")
            m=BY_ID[c["mission"]]
            prior=bool(db.execute("SELECT 1 FROM attempts WHERE actor=? AND mission=?",(actor,m.id)).fetchone())
            db.execute("INSERT OR IGNORE INTO campaign_entries(code,actor,opened,prior) VALUES(?,?,?,?)",
                       (code,actor,self.clock(),int(prior)))
            entry=db.execute("SELECT * FROM campaign_entries WHERE code=? AND actor=?",(code,actor)).fetchone()
            return {"title":c["title"],"mission":m,"answered":entry["answered"] is not None,
                    "prior":bool(entry["prior"])}

    def answer_campaign(self,actor,code,answer):
        if type(answer) is not int or answer not in range(3):raise ValueError("Choose answer 0, 1 or 2.")
        with self.tx() as db:
            self._profile(db,actor)
            c=db.execute("SELECT * FROM campaigns WHERE code=?",(code,)).fetchone()
            e=db.execute("SELECT * FROM campaign_entries WHERE code=? AND actor=?",(code,actor)).fetchone()
            if not c or not e:raise ValueError("Open this campaign first.")
            m=BY_ID[c["mission"]]
            if e["answered"] is not None:
                return {"correct":bool(e["correct"]),"new":False,"explanation":m.explanation}
            if c["closed"] is not None:raise ValueError("Campaign closed; use regular missions.")
            correct=answer==m.answer
            db.execute("UPDATE campaign_entries SET answer=?,correct=?,answered=? WHERE code=? AND actor=?",
                       (answer,int(correct),self.clock(),code,actor))
            return {"correct":correct,"new":True,"explanation":m.explanation}

    def campaign_metrics(self,code):
        with self.tx() as db:
            c=db.execute("SELECT * FROM campaigns WHERE code=?",(code,)).fetchone()
            if not c:raise ValueError("Unknown campaign.")
            r=db.execute("""SELECT COUNT(*) opened,COUNT(answered) completed,
               COALESCE(SUM(CASE WHEN answered IS NOT NULL AND prior=0 THEN 1 ELSE 0 END),0) first_catalog_completions,
               COALESCE(SUM(prior),0) prior_catalog_exposure FROM campaign_entries WHERE code=?""",(code,)).fetchone()
            return {"code":code,"open":c["closed"] is None,**dict(r)}

    @staticmethod
    def _lesson_payload(title,prompt,choices,answer,explanation):
        title,prompt,explanation=title.strip(),prompt.strip(),explanation.strip()
        choices=tuple(x.strip() for x in choices)
        if not (3<=len(title)<=80 and 15<=len(prompt)<=400 and 15<=len(explanation)<=500
                and len(choices)==3 and all(1<=len(c)<=100 for c in choices)
                and len({c.casefold() for c in choices})==3 and type(answer) is int and answer in range(3)):
            raise ValueError("Invalid lesson: three distinct options, bounded text and a valid answer required.")
        return json.dumps({"title":title,"prompt":prompt,"choices":choices,"answer":answer,
                           "explanation":explanation},sort_keys=True,separators=(",",":"),ensure_ascii=False)

    def draft_lesson(self,editor,contribution,title,prompt,choices,answer,explanation):
        payload=self._lesson_payload(title,prompt,choices,answer,explanation)
        digest=hashlib.sha256(payload.encode()).hexdigest()
        with self.tx() as db:
            row=db.execute("SELECT actor,state,consent FROM contributions WHERE id=?",(contribution,)).fetchone()
            if not row or row["state"]!="qualified" or not row["consent"]:
                raise ValueError("Qualified and consented source contribution required.")
            if db.execute("SELECT 1 FROM lesson_releases WHERE contribution=?",(contribution,)).fetchone():
                raise ValueError("A lesson already exists for this contribution; retire rather than overwrite.")
            return db.execute("""INSERT INTO lesson_releases(contribution,editor,payload,digest,created)
                VALUES(?,?,?,?,?)""",(contribution,editor,payload,digest,self.clock())).lastrowid

    def inspect_lesson(self,lesson):
        with self.tx() as db:
            r=db.execute("""SELECT l.*,c.claim,c.evidence,c.consent FROM lesson_releases l
               JOIN contributions c ON c.id=l.contribution WHERE l.id=?""",(lesson,)).fetchone()
            if not r:raise ValueError("Lesson not found.")
            return {"id":r["id"],"digest":r["digest"],"claim":r["claim"],"evidence":r["evidence"],
                    "published":r["published"] is not None,"retired":r["retired"] is not None,
                    **json.loads(r["payload"])}

    def publish_lesson(self,reviewer,lesson,digest):
        with self.tx() as db:
            r=db.execute("""SELECT l.*,c.actor,c.state,c.consent FROM lesson_releases l
                JOIN contributions c ON c.id=l.contribution WHERE l.id=?""",(lesson,)).fetchone()
            if not r or r["state"]!="qualified" or not r["consent"] or r["retired"] is not None:
                raise ValueError("Lesson is not eligible for release.")
            if reviewer in (r["editor"],r["actor"]):raise ValueError("Independent reviewer required.")
            if digest!=r["digest"] or hashlib.sha256(r["payload"].encode()).hexdigest()!=digest:
                raise ValueError("Content digest mismatch; inspect the exact draft first.")
            if r["published"] is not None:
                if reviewer==r["reviewer"]:return False
                raise ValueError("Already published.")
            db.execute("UPDATE lesson_releases SET reviewer=?,published=? WHERE id=?",(reviewer,self.clock(),lesson))
            return True

    def retire_lesson(self,lesson):
        with self.tx() as db:
            if not db.execute("UPDATE lesson_releases SET retired=? WHERE id=? AND retired IS NULL",(self.clock(),lesson)).rowcount:
                raise ValueError("No active draft or release with this ID.")

    def lessons(self,actor):
        with self.tx() as db:
            self._profile(db,actor)
            rows=db.execute("""SELECT l.id,l.payload,l.digest,l.published,
               a.answer IS NOT NULL AS completed FROM lesson_releases l
               JOIN contributions c ON c.id=l.contribution
               LEFT JOIN lesson_attempts a ON a.lesson=l.id AND a.actor=?
               WHERE l.published IS NOT NULL AND l.retired IS NULL AND c.consent=1 AND c.state='qualified'
               ORDER BY l.published DESC,l.id DESC LIMIT 5""",(actor,)).fetchall()
            return [{"id":r["id"],"title":json.loads(r["payload"])["title"],"completed":bool(r["completed"]),
                     "digest":r["digest"],"published":r["published"]} for r in rows]

    @staticmethod
    def _active_lesson(db,lesson):
        r=db.execute("""SELECT l.* FROM lesson_releases l JOIN contributions c ON c.id=l.contribution
          WHERE l.id=? AND l.published IS NOT NULL AND l.retired IS NULL AND c.state='qualified' AND c.consent=1""",(lesson,)).fetchone()
        if not r:raise ValueError("Lesson unavailable.")
        return r

    def play_lesson(self,actor,lesson):
        with self.tx() as db:
            self._profile(db,actor)
            r=self._active_lesson(db,lesson)
            p=json.loads(r["payload"])
            return {k:p[k] for k in ("title","prompt","choices")}

    def answer_lesson(self,actor,lesson,answer):
        if type(answer) is not int or answer not in range(3):raise ValueError("Choose answer 0, 1 or 2.")
        with self.tx() as db:
            self._profile(db,actor)
            r=self._active_lesson(db,lesson)
            p=json.loads(r["payload"])
            old=db.execute("SELECT correct FROM lesson_attempts WHERE actor=? AND lesson=?",(actor,lesson)).fetchone()
            if old:return {"correct":bool(old[0]),"new":False,"explanation":p["explanation"]}
            correct=answer==p["answer"]
            db.execute("INSERT INTO lesson_attempts VALUES(?,?,?,?,?)",(actor,lesson,answer,int(correct),self.clock()))
            return {"correct":correct,"new":True,"explanation":p["explanation"]}

    def evolution_metrics(self):
        with self.tx() as db:
            # Paired first review records only; prior releases lack instrumentation.
            r=db.execute("""SELECT COUNT(*) pairs,COUNT(DISTINCT e.actor) participants,
              COALESCE(SUM(CASE WHEN a.points=0 AND e.correct=1 THEN 1 ELSE 0 END),0) improved,
              COALESCE(SUM(CASE WHEN a.points>0 AND e.correct=0 THEN 1 ELSE 0 END),0) regressed,
              COALESCE(SUM(CASE WHEN a.points>0 THEN 1 ELSE 0 END),0) initial_correct,
              COALESCE(SUM(e.correct),0) review_correct
              FROM review_first_events e JOIN attempts a ON a.actor=e.actor AND a.mission=e.mission""").fetchone()
            paired=dict(r) if r["participants"]>=5 else {"pairs":None,"participants":None}
            active=db.execute("""SELECT COUNT(*) FROM lesson_releases l JOIN contributions c ON c.id=l.contribution
              WHERE l.published IS NOT NULL AND l.retired IS NULL AND c.consent=1 AND c.state='qualified'""").fetchone()[0]
            completed=db.execute("""SELECT COUNT(*) FROM lesson_attempts a JOIN lesson_releases l ON l.id=a.lesson
              JOIN contributions c ON c.id=l.contribution WHERE l.retired IS NULL AND c.consent=1""").fetchone()[0]
            return {"paired":paired,"active_lessons":active,"lesson_completions":completed}

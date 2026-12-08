"""Member-authored playable challenges, with consent and two independent approvals.

No unreviewed content is exposed to other members. No external model receives
member content. Author erasure removes the challenge and dependent attempts.
"""
import json
import hashlib
import secrets

def seal(payload):
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

class InfiniteArchive:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS archive_drafts(
              id TEXT PRIMARY KEY, actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
              payload TEXT NOT NULL, digest TEXT NOT NULL, created REAL NOT NULL,
              state TEXT NOT NULL CHECK(state IN('pending','published','rejected','withdrawn')));
            CREATE TABLE IF NOT EXISTS archive_reviews(
              draft TEXT REFERENCES archive_drafts(id) ON DELETE CASCADE,
              reviewer TEXT NOT NULL, verdict TEXT NOT NULL CHECK(verdict IN('approve','reject')),
              occurred REAL NOT NULL, PRIMARY KEY(draft,reviewer));
            CREATE TABLE IF NOT EXISTS archive_retirements(
              draft TEXT PRIMARY KEY REFERENCES archive_drafts(id) ON DELETE CASCADE,
              reviewer TEXT NOT NULL, reason TEXT NOT NULL, occurred REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS archive_attempts(
              draft TEXT REFERENCES archive_drafts(id) ON DELETE CASCADE,
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              choice INTEGER NOT NULL CHECK(choice BETWEEN 0 AND 2),occurred REAL NOT NULL,
              PRIMARY KEY(draft,actor));
            """)
    @staticmethod
    def _archive_row(db,id):
        if not isinstance(id,str) or len(id)!=20:raise ValueError("Invalid challenge ID.")
        r=db.execute("SELECT * FROM archive_drafts WHERE id=?",(id,)).fetchone()
        if not r or seal(r["payload"])!=r["digest"]:raise ValueError("Challenge unavailable or integrity failure.")
        return r
    def archive_submit(self,actor,title,prompt,choices,answer,explanation,consent=False):
        if consent is not True:raise ValueError("Explicit publication consent required. Do not include private information.")
        if not all(isinstance(x,str) for x in (title,prompt,explanation)) or not isinstance(choices,(list,tuple)) or not all(isinstance(x,str) for x in choices):
            raise ValueError("Invalid challenge fields.")
        # Reuse established bounded three-choice educational content validator.
        payload=self._lesson_payload(title,prompt,choices,answer,explanation)
        with self.tx() as db:
            self._profile(db,actor)
            if db.execute("SELECT COUNT(*) FROM archive_drafts WHERE actor=?",(actor,)).fetchone()[0]>=5:raise ValueError("Five draft versions per member.")
            if db.execute("SELECT COUNT(*) FROM archive_drafts WHERE state='pending'").fetchone()[0]>=100:raise ValueError("Review queue full.")
            if db.execute("SELECT COUNT(*) FROM archive_drafts").fetchone()[0]>=512:raise ValueError("Archive capacity reached.")
            id=secrets.token_hex(10)
            db.execute("INSERT INTO archive_drafts VALUES(?,?,?,?,?,'pending')",(id,actor,payload,seal(payload),self.clock()))
            return {"id":id,"digest":seal(payload),"state":"pending"}
    def archive_inspect(self,reviewer,id,operators):
        if str(reviewer) not in {str(x) for x in operators}:raise ValueError("Founder authorization required.")
        with self.read_tx() as db:
            r=self._archive_row(db,id)
            return {"id":id,"digest":r["digest"],"state":r["state"],"content":json.loads(r["payload"]),
                "own":r["actor"]==str(reviewer)}
    def archive_review(self,reviewer,id,digest,verdict,operators):
        reviewer=str(reviewer)
        if reviewer not in {str(x) for x in operators}:raise ValueError("Founder authorization required.")
        if verdict not in ("approve","reject"):raise ValueError("Invalid verdict.")
        with self.tx() as db:
            r=self._archive_row(db,id)
            if r["state"]!="pending" or r["actor"]==reviewer or r["digest"]!=digest:
                raise ValueError("Independent pending review of exact content required.")
            if db.execute("SELECT 1 FROM archive_reviews WHERE draft=? AND reviewer=?",(id,reviewer)).fetchone():raise ValueError("Review already recorded.")
            db.execute("INSERT INTO archive_reviews VALUES(?,?,?,?)",(id,reviewer,verdict,self.clock()))
            approvals=db.execute("SELECT COUNT(*) FROM archive_reviews WHERE draft=? AND verdict='approve'",(id,)).fetchone()[0]
            state="rejected" if verdict=="reject" else "published" if approvals>=2 else "pending"
            db.execute("UPDATE archive_drafts SET state=? WHERE id=?",(state,id))
            return {"state":state,"approvals":approvals}
    def archive_withdraw(self,actor,id):
        with self.tx() as db:
            self._profile(db,actor);r=self._archive_row(db,id)
            if r["actor"]!=actor:raise ValueError("Only the author may withdraw.")
            db.execute("UPDATE archive_drafts SET state='withdrawn' WHERE id=?",(id,))
            return True
    def archive_retire(self,reviewer,id,reason,operators):
        if str(reviewer) not in {str(x) for x in operators}:raise ValueError("Founder authorization required.")
        if not isinstance(reason,str) or not 5<=len(reason.strip())<=300:raise ValueError("Bounded moderation reason required.")
        with self.tx() as db:
            r=self._archive_row(db,id)
            if r["state"]!="published":raise ValueError("Only published content can be retired.")
            db.execute("UPDATE archive_drafts SET state='withdrawn' WHERE id=?",(id,))
            db.execute("INSERT INTO archive_retirements VALUES(?,?,?,?)",(id,str(reviewer),reason.strip(),self.clock()))
            return True
    def archive_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            published=[]
            for r in db.execute("""SELECT d.*,a.choice IS NOT NULL AS completed FROM archive_drafts d
                LEFT JOIN archive_attempts a ON a.draft=d.id AND a.actor=?
                WHERE d.state='published' ORDER BY d.created DESC,d.id LIMIT 10""",(actor,)):
                if seal(r["payload"])==r["digest"]:
                    published.append({"id":r["id"],"title":json.loads(r["payload"])["title"],"completed":bool(r["completed"])})
            mine=[{"id":r["id"],"title":json.loads(r["payload"])["title"],"state":r["state"]} for r in db.execute(
                "SELECT * FROM archive_drafts WHERE actor=? ORDER BY created DESC LIMIT 5",(actor,))]
            return {"published":published,"mine":mine}
    def archive_queue(self,reviewer,operators):
        if str(reviewer) not in {str(x) for x in operators}:raise ValueError("Founder authorization required.")
        with self.read_tx() as db:
            return [{"id":r["id"],"digest":r["digest"],"title":json.loads(r["payload"])["title"]} for r in db.execute(
                "SELECT * FROM archive_drafts WHERE state='pending' ORDER BY created,id LIMIT 5")]
    def _archive_play(self,db,actor,id):
        self._profile(db,actor);r=self._archive_row(db,id)
        if r["state"]!="published":raise ValueError("Challenge is not published.")
        p=json.loads(r["payload"])
        a=db.execute("SELECT choice FROM archive_attempts WHERE actor=? AND draft=?",(actor,id)).fetchone()
        result={"id":id,**{k:p[k] for k in ("title","prompt","choices")},"complete":a is not None}
        if a:result.update({"correct":a[0]==p["answer"],"explanation":p["explanation"]})
        return result
    def archive_play(self,actor,id):
        with self.read_tx() as db:return self._archive_play(db,actor,id)
    def archive_answer(self,actor,id,answer):
        if type(answer) is not int or answer not in range(3):raise ValueError("Invalid answer.")
        with self.tx() as db:
            self._archive_play(db,actor,id)
            db.execute("INSERT OR IGNORE INTO archive_attempts VALUES(?,?,?,?)",(id,actor,answer,self.clock()))
            return self._archive_play(db,actor,id)
    def collective_discovery(self,actor):
        """Live evidence-linked progress, not a popularity or member ranking."""
        with self.read_tx() as db:
            self._profile(db,actor)
            qualified=db.execute("SELECT COUNT(*) FROM contributions WHERE state='qualified' AND consent=1").fetchone()[0]
            lessons=db.execute("""SELECT COUNT(*) FROM lesson_releases l JOIN contributions c ON c.id=l.contribution
                WHERE l.published IS NOT NULL AND l.retired IS NULL AND c.state='qualified' AND c.consent=1""").fetchone()[0]
            authors=db.execute("SELECT COUNT(DISTINCT actor) FROM archive_drafts WHERE state='published'").fetchone()[0]
            investigators=db.execute("""SELECT COUNT(DISTINCT a.actor) FROM archive_attempts a
                JOIN archive_drafts d ON d.id=a.draft WHERE d.state='published' AND d.actor<>a.actor""").fetchone()[0]
            return {"qualified_findings":qualified,"released_lessons":lessons,"published_creators":authors,
                "distinct_external_players":investigators,
                "discoveries":[{"title":"THE EVIDENCE RELAY","unlocked":qualified>=2 and lessons>=1},
                    {"title":"THE CREATOR CONVERGENCE","unlocked":authors>=2 and investigators>=3}],
                "qualification":"Live consent-dependent content milestones; withdrawn sources can relock them."}

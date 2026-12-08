"""FOUNDRY: reviewed publication of versioned procedural world codes.

No executable member content, arbitrary map JSON, client-reported victory,
or official rewards. The trusted bundled generator defines every layout.
"""
import re
import secrets
import json
from .qualification import canonical_digest

GENERATOR="infinite-v1"
SEED=re.compile(r"[A-Z0-9-]{1,24}")
ID=re.compile(r"world-[0-9a-f]{20}")

class WorldForge:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS foundry_worlds(
              id TEXT PRIMARY KEY,actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              title TEXT NOT NULL,seed TEXT NOT NULL,generator TEXT NOT NULL,digest TEXT NOT NULL,
              created REAL NOT NULL,state TEXT NOT NULL CHECK(state IN('pending','published','rejected','withdrawn')));
            CREATE TABLE IF NOT EXISTS foundry_reviews(
              world TEXT REFERENCES foundry_worlds(id) ON DELETE CASCADE,
              reviewer TEXT NOT NULL,verdict TEXT NOT NULL CHECK(verdict IN('approve','reject')),
              occurred REAL NOT NULL,PRIMARY KEY(world,reviewer));
            CREATE TABLE IF NOT EXISTS foundry_retirements(
              world TEXT PRIMARY KEY REFERENCES foundry_worlds(id) ON DELETE CASCADE,
              reviewer TEXT NOT NULL,reason TEXT NOT NULL,occurred REAL NOT NULL);
            """)
    @staticmethod
    def _foundry_content(title,seed,generator=GENERATOR):
        return {"title":title,"seed":seed,"generator":generator}
    def _foundry_row(self,db,id):
        if not isinstance(id,str) or not ID.fullmatch(id):raise ValueError("Invalid world ID.")
        r=db.execute("SELECT * FROM foundry_worlds WHERE id=?",(id,)).fetchone()
        if not r or canonical_digest(self._foundry_content(r["title"],r["seed"],r["generator"]))!=r["digest"]:
            raise ValueError("World unavailable or integrity failure.")
        return r
    @staticmethod
    def _foundry_auth(reviewer,operators):
        if str(reviewer) not in {str(x) for x in operators}:raise ValueError("Founder authorization required.")
        return str(reviewer)
    def foundry_submit(self,actor,title,seed,consent):
        if consent is not True:raise ValueError("Explicit publication consent required.")
        if not isinstance(title,str) or not 3<=len(title.strip())<=60 or not all(c.isprintable() for c in title):
            raise ValueError("Use a printable title of 3–60 characters.")
        if not isinstance(seed,str) or not SEED.fullmatch(seed.strip().upper()):raise ValueError("Invalid world code.")
        title=title.strip();seed=seed.strip().upper();p=self._foundry_content(title,seed);digest=canonical_digest(p)
        with self.tx() as db:
            self._profile(db,actor)
            if db.execute("SELECT COUNT(*) FROM foundry_worlds WHERE actor=?",(actor,)).fetchone()[0]>=5:
                raise ValueError("Five world submissions per profile.")
            if db.execute("SELECT COUNT(*) FROM foundry_worlds").fetchone()[0]>=256:
                raise ValueError("World catalog capacity reached.")
            if db.execute("SELECT COUNT(*) FROM foundry_worlds WHERE state='pending'").fetchone()[0]>=32:
                raise ValueError("World review queue full.")
            if db.execute("SELECT 1 FROM foundry_worlds WHERE seed=? AND generator=? AND state IN('pending','published')",(seed,GENERATOR)).fetchone():
                raise ValueError("This world code is already under review or published.")
            id="world-"+secrets.token_hex(10)
            db.execute("INSERT INTO foundry_worlds VALUES(?,?,?,?,?,?,?,'pending')",(id,actor,title,seed,GENERATOR,digest,self.clock()))
        return {"id":id,"digest":digest,"state":"pending"}
    def foundry_queue(self,reviewer,operators):
        self._foundry_auth(reviewer,operators)
        with self.read_tx() as db:
            return [{"id":r["id"],"title":r["title"],"digest":r["digest"]} for r in db.execute("SELECT * FROM foundry_worlds WHERE state='pending' ORDER BY created,id LIMIT 5")]
    def foundry_inspect(self,reviewer,id,operators):
        self._foundry_auth(reviewer,operators)
        with self.read_tx() as db:
            r=self._foundry_row(db,id)
            return {"id":id,"state":r["state"],"digest":r["digest"],"content":self._foundry_content(r["title"],r["seed"],r["generator"])}
    def foundry_review(self,reviewer,id,digest,verdict,operators):
        reviewer=self._foundry_auth(reviewer,operators)
        if verdict not in ("approve","reject"):raise ValueError("Invalid verdict.")
        with self.tx() as db:
            r=self._foundry_row(db,id)
            if r["state"]!="pending" or r["actor"]==reviewer or r["digest"]!=digest or r["generator"]!=GENERATOR:
                raise ValueError("Independent review of exact supported world required.")
            if db.execute("SELECT 1 FROM foundry_reviews WHERE world=? AND reviewer=?",(id,reviewer)).fetchone():
                raise ValueError("Review already recorded.")
            db.execute("INSERT INTO foundry_reviews VALUES(?,?,?,?)",(id,reviewer,verdict,self.clock()))
            n=db.execute("SELECT COUNT(*) FROM foundry_reviews WHERE world=? AND verdict='approve'",(id,)).fetchone()[0]
            state="rejected" if verdict=="reject" else "published" if n>=2 else "pending"
            db.execute("UPDATE foundry_worlds SET state=? WHERE id=?",(state,id))
        return {"state":state,"approvals":n}
    def foundry_withdraw(self,actor,id):
        with self.tx() as db:
            self._profile(db,actor);r=self._foundry_row(db,id)
            if r["actor"]!=actor:raise ValueError("Only the creator may withdraw.")
            db.execute("UPDATE foundry_worlds SET state='withdrawn' WHERE id=?",(id,))
        return True
    def foundry_retire(self,reviewer,id,reason,operators):
        reviewer=self._foundry_auth(reviewer,operators)
        if not isinstance(reason,str) or not 5<=len(reason.strip())<=300:raise ValueError("Moderation reason required.")
        with self.tx() as db:
            r=self._foundry_row(db,id)
            if r["state"]!="published":raise ValueError("Published world required.")
            db.execute("UPDATE foundry_worlds SET state='withdrawn' WHERE id=?",(id,))
            db.execute("INSERT INTO foundry_retirements VALUES(?,?,?,?)",(id,reviewer,reason.strip(),self.clock()))
        return True
    def foundry_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            def public(r):
                return {"id":r["id"],"title":r["title"],"seed":r["seed"],"generator":r["generator"],"state":r["state"]}
            published=[public(r) for r in db.execute("SELECT * FROM foundry_worlds WHERE state='published' AND generator=? ORDER BY created DESC,id LIMIT 20",(GENERATOR,))
                       if canonical_digest(self._foundry_content(r["title"],r["seed"],r["generator"]))==r["digest"]]
            mine=[public(r) for r in db.execute("SELECT * FROM foundry_worlds WHERE actor=? ORDER BY created DESC,id LIMIT 5",(actor,))]
            return {"published":published,"mine":mine}


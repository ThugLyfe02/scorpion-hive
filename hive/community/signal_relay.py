"""SIGNAL RELAY: two real investigators reconstruct three distributed puzzles.

Private fragments become shared only by explicit action. Both members must
reveal before either can lock an answer. Results resolve atomically; no
artificial consensus or simulated teammate. All arithmetic is fictional.
"""
import hashlib
import json
import secrets
from math import gcd,lcm
from .odyssey import normalize_answer

ROLES=("Signal Cartographer","Archive Architect")
DURATION=48*3600

def relay_payload(seed,stage):
    a,b,c=hashlib.sha256(f"relay-v1:{seed}:{stage}".encode()).digest()[:3]
    if stage==0:
        x=5+a%20;y=1+b%15;g=gcd(x,x+y)
        return {"title":"THE SPLIT SIGNAL","prompt":"What fraction of the combined flagged records are true anomalies?",
            "clues":[f"The confirmed true anomaly count is {x}.",f"The false alarm count is {y}."],
            "format":"fraction","answer":f"{x//g}/{(x+y)//g}","explanation":"Divide true anomalies by the combined flag count."}
    if stage==1:
        x=3+a%10;y=5+b%12
        return {"title":"THE CLOCK GATE","prompt":"Two jobs begin together at zero. At what first positive second do they coincide again?",
            "clues":[f"Job A repeats every {x} seconds.",f"Job B repeats every {y} seconds."],
            "format":"integer","answer":str(lcm(x,y)),"explanation":"Use the least common multiple of both intervals."}
    x=2+a%6;y=1+b%5;z=1+c%4
    return {"title":"THE DEPENDENCY CORE","prompt":"A source is withdrawn. Count the invalidated nodes, including the source, its dependent findings and their unique descendants. Do not count unrelated findings.",
        "clues":[f"The source directly supports {x} findings.",f"Each dependent finding supports {y} distinct descendants; {z} unrelated findings remain valid."],
        "format":"integer","answer":str(1+x+x*y),"explanation":"One source plus dependent findings plus their unique descendants."}

class SignalRelay:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS relay_rooms(
              code TEXT PRIMARY KEY, created REAL NOT NULL, expires REAL NOT NULL,
              state TEXT NOT NULL CHECK(state IN('lobby','active','complete','closed')),
              stage INTEGER NOT NULL DEFAULT 0, supported INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS relay_members(
              code TEXT REFERENCES relay_rooms(code) ON DELETE CASCADE,
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, slot INTEGER NOT NULL CHECK(slot IN(0,1)),
              PRIMARY KEY(code,actor), UNIQUE(code,slot));
            CREATE TABLE IF NOT EXISTS relay_rounds(
              code TEXT REFERENCES relay_rooms(code) ON DELETE CASCADE, stage INTEGER NOT NULL,
              payload TEXT NOT NULL,digest TEXT NOT NULL,
              resolved INTEGER NOT NULL DEFAULT 0, supported INTEGER NOT NULL DEFAULT 0,
              PRIMARY KEY(code,stage));
            CREATE TABLE IF NOT EXISTS relay_moves(
              code TEXT NOT NULL,actor TEXT NOT NULL,stage INTEGER NOT NULL,
              revealed INTEGER NOT NULL DEFAULT 0,answer TEXT,
              PRIMARY KEY(code,actor,stage),
              FOREIGN KEY(code,actor) REFERENCES relay_members(code,actor) ON DELETE CASCADE,
              FOREIGN KEY(code,stage) REFERENCES relay_rounds(code,stage) ON DELETE CASCADE);
            CREATE TABLE IF NOT EXISTS relay_seals(
              actor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,earned REAL NOT NULL);
            """)
    def _relay_member(self,db,actor,code):
        self._profile(db,actor)
        if not isinstance(code,str) or len(code)!=16:raise ValueError("Invalid relay code.")
        r=db.execute("SELECT * FROM relay_rooms WHERE code=?",(code,)).fetchone()
        m=db.execute("SELECT slot FROM relay_members WHERE code=? AND actor=?",(code,actor)).fetchone()
        if not r or not m:raise ValueError("Join this relay first.")
        return r,m[0]
    def _relay_ready(self,db,actor):
        self._profile(db,actor)
        if not db.execute("SELECT 1 FROM odyssey_seals WHERE actor=?",(actor,)).fetchone():
            raise ValueError("Complete ODYSSEY before entering Signal Relay.")
        if db.execute("""SELECT 1 FROM relay_members m JOIN relay_rooms r ON r.code=m.code
              WHERE m.actor=? AND r.state IN('lobby','active') AND r.expires>?""",(actor,self.clock())).fetchone():
            raise ValueError("Close or finish your current relay first.")
    @staticmethod
    def _relay_payload(row):
        if hashlib.sha256(row["payload"].encode()).hexdigest()!=row["digest"]:raise ValueError("Relay evidence integrity failure.")
        return json.loads(row["payload"])
    def _relay_view(self,db,actor,code):
        r,slot=self._relay_member(db,actor,code)
        n=db.execute("SELECT COUNT(*) FROM relay_members WHERE code=?",(code,)).fetchone()[0]
        result={"code":code,"state":r["state"],"stage":r["stage"],"participants":n,"supported":r["supported"],
            "expired":self.clock()>=r["expires"] and r["state"] in ("lobby","active"),"role":ROLES[slot]}
        history=[]
        for row in db.execute("SELECT * FROM relay_rounds WHERE code=? AND resolved=1 ORDER BY stage",(code,)):
            p=self._relay_payload(row);history.append({"stage":row["stage"],"title":p["title"],
                "supported":bool(row["supported"]),"solution":p["answer"],"explanation":p["explanation"]})
        result["history"]=history
        if r["state"]=="active" and not result["expired"]:
            stage=r["stage"];row=db.execute("SELECT * FROM relay_rounds WHERE code=? AND stage=?",(code,stage)).fetchone();p=self._relay_payload(row)
            moves=db.execute("""SELECT m.slot,v.revealed,v.answer FROM relay_members m
                LEFT JOIN relay_moves v ON m.code=v.code AND m.actor=v.actor AND v.stage=?
                WHERE m.code=? ORDER BY m.slot""",(stage,code)).fetchall()
            own=next(x for x in moves if x["slot"]==slot)
            result.update({"title":p["title"],"prompt":p["prompt"],"format":p["format"],
                "private_clue":p["clues"][slot],"shared":[{"role":ROLES[x["slot"]],"clue":p["clues"][x["slot"]]} for x in moves if x["revealed"]],
                "revealed":bool(own["revealed"]),"answered":own["answer"] is not None,
                "ready":len(moves)==2 and all(x["revealed"] for x in moves),
                "locked":sum(x["answer"] is not None for x in moves)})
        return result
    def relay_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            eligible=bool(db.execute("SELECT 1 FROM odyssey_seals WHERE actor=?",(actor,)).fetchone())
            mine=[self._relay_view(db,actor,x[0]) for x in db.execute(
                "SELECT r.code FROM relay_rooms r JOIN relay_members m ON m.code=r.code WHERE m.actor=? ORDER BY r.created DESC,r.code DESC LIMIT 5",(actor,))]
            rooms=[{"code":x[0]} for x in db.execute("SELECT code FROM relay_rooms WHERE state='lobby' AND expires>? ORDER BY created DESC LIMIT 8",(self.clock(),))]
            return {"eligible":eligible,"mine":mine,"rooms":rooms if eligible else [],"seal":bool(db.execute("SELECT 1 FROM relay_seals WHERE actor=?",(actor,)).fetchone())}
    def relay_create(self,actor):
        with self.tx() as db:
            self._relay_ready(db,actor);now=self.clock()
            db.execute("UPDATE relay_rooms SET state='closed' WHERE state IN('lobby','active') AND expires<=?",(now,))
            if db.execute("SELECT COUNT(*) FROM relay_rooms WHERE state IN('lobby','active')").fetchone()[0]>=12:raise ValueError("Relay capacity reached.")
            db.execute("""DELETE FROM relay_rooms WHERE state IN('closed','complete') AND code NOT IN
              (SELECT code FROM relay_rooms WHERE state IN('closed','complete') ORDER BY created DESC,code DESC LIMIT 127)""")
            code=secrets.token_hex(8)
            db.execute("INSERT INTO relay_rooms(code,created,expires,state) VALUES(?,?,?,'lobby')",(code,now,now+DURATION))
            db.execute("INSERT INTO relay_members VALUES(?,?,0)",(code,actor))
            seed=secrets.token_hex(16)
            for n in range(3):
                p=json.dumps(relay_payload(seed,n),sort_keys=True,separators=(",",":"))
                db.execute("INSERT INTO relay_rounds(code,stage,payload,digest) VALUES(?,?,?,?)",(code,n,p,hashlib.sha256(p.encode()).hexdigest()))
            return self._relay_view(db,actor,code)
    def relay_join(self,actor,code):
        if not isinstance(code,str) or len(code)!=16:raise ValueError("Invalid relay code.")
        with self.tx() as db:
            self._profile(db,actor)
            if db.execute("SELECT 1 FROM relay_members WHERE actor=? AND code=?",(actor,code)).fetchone():return self._relay_view(db,actor,code)
            self._relay_ready(db,actor)
            r=db.execute("SELECT * FROM relay_rooms WHERE code=?",(code,)).fetchone()
            if not r or r["state"]!="lobby" or self.clock()>=r["expires"]:raise ValueError("Relay unavailable.")
            db.execute("INSERT INTO relay_members VALUES(?,?,1)",(code,actor))
            db.execute("UPDATE relay_rooms SET state='active' WHERE code=?",(code,))
            return self._relay_view(db,actor,code)
    def relay_status(self,actor,code):
        with self.read_tx() as db:return self._relay_view(db,actor,code)
    def _relay_active(self,db,actor,code,stage):
        r,_=self._relay_member(db,actor,code)
        if type(stage) is not int or stage!=r["stage"] or r["state"]!="active" or self.clock()>=r["expires"]:
            raise ValueError("Relay round changed or expired. Refresh.")
        return r
    def relay_reveal(self,actor,code,stage):
        with self.tx() as db:
            self._relay_active(db,actor,code,stage)
            db.execute("""INSERT INTO relay_moves(code,actor,stage,revealed) VALUES(?,?,?,1)
              ON CONFLICT(code,actor,stage) DO UPDATE SET revealed=1""",(code,actor,stage))
            return self._relay_view(db,actor,code)
    def relay_answer(self,actor,code,stage,answer):
        with self.tx() as db:
            self._relay_active(db,actor,code,stage)
            moves=db.execute("SELECT actor,revealed,answer FROM relay_moves WHERE code=? AND stage=?",(code,stage)).fetchall()
            if len(moves)!=2 or not all(x["revealed"] for x in moves):raise ValueError("Both analysts must share their fragments first.")
            p=self._relay_payload(db.execute("SELECT * FROM relay_rounds WHERE code=? AND stage=?",(code,stage)).fetchone())
            own=next(x for x in moves if x["actor"]==actor)
            if own["answer"] is None:
                answer=normalize_answer(answer,p["format"])
                db.execute("UPDATE relay_moves SET answer=? WHERE code=? AND actor=? AND stage=?",(answer,code,actor,stage))
            votes=[x[0] for x in db.execute("SELECT answer FROM relay_moves WHERE code=? AND stage=?",(code,stage))]
            if all(v is not None for v in votes):
                supported=int(all(v==p["answer"] for v in votes))
                db.execute("UPDATE relay_rounds SET resolved=1,supported=? WHERE code=? AND stage=?",(supported,code,stage))
                final=stage==2
                db.execute("UPDATE relay_rooms SET stage=stage+1,supported=supported+?,state=? WHERE code=?",(supported,"complete" if final else "active",code))
                if final:db.execute("INSERT OR IGNORE INTO relay_seals SELECT actor,? FROM relay_members WHERE code=?",(self.clock(),code))
            return self._relay_view(db,actor,code)
    def relay_close(self,actor,code):
        with self.tx() as db:
            r,_=self._relay_member(db,actor,code)
            if r["state"] not in ("lobby","active"):raise ValueError("Relay already closed.")
            db.execute("UPDATE relay_rooms SET state='closed' WHERE code=?",(code,))
            return True
    def _after_erase(self,db,actor):
        super()._after_erase(db,actor)
        db.execute("""UPDATE relay_rooms SET state='closed' WHERE
          (state='active' AND (SELECT COUNT(*) FROM relay_members WHERE code=relay_rooms.code)<2)
          OR (state='lobby' AND NOT EXISTS(SELECT 1 FROM relay_members WHERE code=relay_rooms.code))""")
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["relay_seal"]=bool(db.execute("SELECT 1 FROM relay_seals WHERE actor=?",(actor,)).fetchone())
        return p

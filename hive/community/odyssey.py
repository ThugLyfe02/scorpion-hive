"""ODYSSEY: a versioned, cross-experience campaign and generated reasoning lab.

Server-owned progression uses existing completion evidence, not a separate
currency. Puzzle variants are generated once, persisted, then evaluated using
integer arithmetic. No real market data or external inference.
"""
import hashlib
import json
import secrets
from math import gcd, lcm

CHAPTERS=(
    ("first-contact","FIRST CONTACT","Complete an official mission.","missions"),
    ("echo","THE BROKEN SIGNAL","Resolve a Mirage Vault investigation.","vault"),
    ("paradox","THE PARALLEL WORLD","Complete a Multiverse timeline.","multiverse"),
    ("oracle","THE PROBABILITY GATE","Complete an Oracle Trial.","oracle"),
    ("tribunal","THE COUNCIL'S DISSENT","Complete a Tribunal hearing.","tribunal"),
    ("crew","THE HUMAN NETWORK","Complete a cooperative expedition.","expedition"),
)
EVIDENCE={
    "missions":"SELECT 1 FROM attempts WHERE actor=?",
    "vault":"SELECT 1 FROM vault_runs WHERE actor=? AND answer IS NOT NULL",
    "multiverse":"SELECT 1 FROM multiverse_seals WHERE actor=?",
    "oracle":"SELECT 1 FROM oracle_runs WHERE actor=? AND finished IS NOT NULL",
    "tribunal":"SELECT 1 FROM tribunal_runs WHERE actor=? AND completed IS NOT NULL",
    "expedition":"SELECT 1 FROM expedition_seals WHERE actor=?",
}
LABS=("bayes","cycles","recovery","dependency","consensus","capacity")
CAMPAIGN="odyssey-v1"

def variant(seed,kind):
    """Pure deterministic fixture. Seed must remain server-side until debrief."""
    if kind not in LABS or not isinstance(seed,str):raise ValueError("Invalid puzzle variant.")
    raw=hashlib.sha256(("odyssey-v1:"+kind+":"+seed).encode()).digest()
    a,b,c=raw[:3]
    if kind=="bayes":
        faults=4+a%17;false=1+b%13;total=faults+false
        g=gcd(faults,total)
        return {"title":"THE FALSE SIGNAL","prompt":f"A fictional detector flags {faults} true anomalies and {false} false alarms. What fraction of its flagged records are true anomalies?",
            "format":"fraction","answer":f"{faults//g}/{total//g}","explanation":f"True anomalies divided by all flags: {faults}/{total}, reduced."}
    if kind=="cycles":
        x,y,z=3+a%10,4+b%11,5+c%9
        return {"title":"THE SYNCHRONIZATION LOCK","prompt":f"Three fictional archive jobs repeat every {x}, {y} and {z} seconds, beginning together at t=0. At what first positive integer second do all three coincide?",
            "format":"integer","answer":str(lcm(x,y,z)),"explanation":f"Take the least common multiple of {x}, {y} and {z}."}
    if kind=="recovery":
        lost=10+5*(a%13);remain=100-lost;g=gcd(lost,remain)
        return {"title":"THE RECOVERY RATIO","prompt":f"A fictional research reservoir starts at 100 units and loses {lost}. Express the missing units as a fraction of the remaining units.",
            "format":"fraction","answer":f"{lost//g}/{remain//g}","explanation":f"The denominator is the remaining {remain}, not the original 100."}
    if kind=="dependency":
        x=2+a%4;y=1+b%4;z=2+c%5
        return {"title":"THE FRACTURED GRAPH","prompt":f"One withdrawn source supports {x} findings, each with {y} unique downstream reports. Separately, {z} unrelated findings remain valid. Counting the source itself, how many nodes must be marked invalid?",
            "format":"integer","answer":str(1+x+x*y),"explanation":f"Invalidate the source, its {x} findings and their {x*y} unique descendants. Leave unrelated findings untouched."}
    if kind=="consensus":
        x=2+a%8;y=1+b%8;z=1+c%8
        return {"title":"THE ECHO ARRAY","prompt":f"{x} reports copy source A, {y} copy source B and {z} copy source C. A, B and C are distinct original sources. How many distinct origins do these reports establish?",
            "format":"integer","answer":"3","explanation":"Copies do not increase the count of original sources. Distinct origins do not by themselves prove independence."}
    workers=2+a%4;capacity=workers*5;used=1+b%(capacity-1);reserved=1+c%5
    return {"title":"THE COMPUTE RESERVATION","prompt":f"A fictional worker pool has {capacity} slots. {used} are occupied and {reserved} more must remain reserved for interactive requests. What is the maximum number of additional research jobs that can be admitted, assuming one slot each?",
        "format":"integer","answer":str(max(0,capacity-used-reserved)),"explanation":"Subtract occupied and reserved capacity, flooring the result at zero."}

def normalize_answer(text,fmt):
    if not isinstance(text,str) or len(text)>32:raise ValueError("Enter a bounded numeric answer.")
    text=text.strip()
    import re
    if fmt=="integer":
        if not re.fullmatch(r"[0-9]{1,9}",text):raise ValueError("Enter a nonnegative integer.")
        return str(int(text))
    if not re.fullmatch(r"[0-9]{1,9}/[0-9]{1,9}",text):raise ValueError("Enter a fraction such as 1/2.")
    n,d=map(int,text.split("/"))
    if not d:raise ValueError("Denominator cannot be zero.")
    g=gcd(n,d)
    return f"{n//g}/{d//g}"

class Odyssey:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS odyssey_checkpoints(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              campaign TEXT NOT NULL, chapter TEXT NOT NULL, claimed REAL NOT NULL,
              PRIMARY KEY(actor,campaign,chapter));
            CREATE TABLE IF NOT EXISTS odyssey_puzzles(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              campaign TEXT NOT NULL, kind TEXT NOT NULL, seed TEXT NOT NULL,
              payload TEXT NOT NULL, digest TEXT NOT NULL,
              answer TEXT, completed REAL, PRIMARY KEY(actor,campaign,kind));
            CREATE TABLE IF NOT EXISTS odyssey_recovery(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              campaign TEXT NOT NULL,kind TEXT NOT NULL,payload TEXT NOT NULL,digest TEXT NOT NULL,
              answer TEXT,completed REAL,PRIMARY KEY(actor,campaign,kind));
            CREATE TABLE IF NOT EXISTS odyssey_seals(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              campaign TEXT NOT NULL, earned REAL NOT NULL, PRIMARY KEY(actor,campaign));
            """)
    def _odyssey_view(self,db,actor):
        self._profile(db,actor)
        claimed={r[0] for r in db.execute("SELECT chapter FROM odyssey_checkpoints WHERE actor=? AND campaign=?",(actor,CAMPAIGN))}
        nodes=[]
        for key,title,description,source in CHAPTERS:
            ready=bool(db.execute(EVIDENCE[source],(actor,)).fetchone())
            nodes.append({"id":key,"title":title,"description":description,"source":source,"ready":ready,"claimed":key in claimed})
        puzzles={r["kind"]:r["completed"] is not None for r in db.execute("SELECT kind,completed FROM odyssey_puzzles WHERE actor=? AND campaign=?",(actor,CAMPAIGN))}
        return {"campaign":CAMPAIGN,"chapters":nodes,"claimed":len(claimed),"lab_ready":len(claimed)==len(CHAPTERS),
            "puzzles":[{"id":k,"started":k in puzzles,"complete":puzzles.get(k,False)} for k in LABS],
            "seal":bool(db.execute("SELECT 1 FROM odyssey_seals WHERE actor=? AND campaign=?",(actor,CAMPAIGN)).fetchone())}
    def odyssey(self,actor):
        with self.read_tx() as db:return self._odyssey_view(db,actor)
    def odyssey_claim(self,actor,chapter):
        if not isinstance(chapter,str):raise ValueError("Invalid chapter.")
        item=next((x for x in CHAPTERS if x[0]==chapter),None)
        if not item:raise ValueError("Unknown chapter.")
        with self.tx() as db:
            self._profile(db,actor)
            if not db.execute(EVIDENCE[item[3]],(actor,)).fetchone():raise ValueError("Complete the corresponding experience first.")
            db.execute("INSERT OR IGNORE INTO odyssey_checkpoints VALUES(?,?,?,?)",(actor,CAMPAIGN,chapter,self.clock()))
            return self._odyssey_view(db,actor)
    @staticmethod
    def _puzzle_view(row):
        payload=json.loads(row["payload"])
        if hashlib.sha256(row["payload"].encode()).hexdigest()!=row["digest"]:raise ValueError("Puzzle integrity failure.")
        result={"kind":row["kind"],"title":payload["title"],"prompt":payload["prompt"],"format":payload["format"],"complete":row["completed"] is not None}
        if result["complete"]:result.update({"correct":row["answer"]==payload["answer"],"submitted":row["answer"],"solution":payload["answer"],"explanation":payload["explanation"]})
        return result
    def odyssey_open(self,actor,kind):
        if not isinstance(kind,str) or kind not in LABS:raise ValueError("Unknown puzzle.")
        with self.tx() as db:
            if not self._odyssey_view(db,actor)["lab_ready"]:raise ValueError("Recover all six campaign checkpoints first.")
            row=db.execute("SELECT * FROM odyssey_puzzles WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            if row is None:
                seed=secrets.token_hex(16);payload=json.dumps(variant(seed,kind),sort_keys=True,separators=(",",":"))
                db.execute("INSERT INTO odyssey_puzzles(actor,campaign,kind,seed,payload,digest) VALUES(?,?,?,?,?,?)",
                    (actor,CAMPAIGN,kind,seed,payload,hashlib.sha256(payload.encode()).hexdigest()))
                row=db.execute("SELECT * FROM odyssey_puzzles WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            return self._puzzle_view(row)
    def odyssey_answer(self,actor,kind,answer):
        if not isinstance(kind,str) or kind not in LABS:raise ValueError("Unknown puzzle.")
        with self.tx() as db:
            self._profile(db,actor)
            row=db.execute("SELECT * FROM odyssey_puzzles WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            if not row:raise ValueError("Open this puzzle first.")
            view=self._puzzle_view(row)
            if not view["complete"]:
                normalized=normalize_answer(answer,view["format"])
                db.execute("UPDATE odyssey_puzzles SET answer=?,completed=? WHERE actor=? AND campaign=? AND kind=?",
                    (normalized,self.clock(),actor,CAMPAIGN,kind))
            n=db.execute("SELECT COUNT(*) FROM odyssey_puzzles WHERE actor=? AND campaign=? AND completed IS NOT NULL",(actor,CAMPAIGN)).fetchone()[0]
            if n==len(LABS):db.execute("INSERT OR IGNORE INTO odyssey_seals VALUES(?,?,?)",(actor,CAMPAIGN,self.clock()))
            row=db.execute("SELECT * FROM odyssey_puzzles WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            return self._puzzle_view(row)
    def _recovery_hub(self,db,actor):
        self._profile(db,actor)
        rows=db.execute("SELECT * FROM odyssey_puzzles WHERE actor=? AND campaign=? AND completed IS NOT NULL",(actor,CAMPAIGN)).fetchall()
        recovery={r["kind"]:r for r in db.execute("SELECT * FROM odyssey_recovery WHERE actor=? AND campaign=?",(actor,CAMPAIGN))}
        cases=[]
        for row in rows:
            initial=self._puzzle_view(row)
            if initial["correct"]:continue
            old=recovery.get(row["kind"])
            second=self._puzzle_view(old) if old else None
            cases.append({"kind":row["kind"],"title":initial["title"],"initial_correct":False,
                "started":second is not None,"complete":bool(second and second["complete"]),
                "recovered":bool(second and second["complete"] and second["correct"])})
        cases.sort(key=lambda x:LABS.index(x["kind"]))
        return {"cases":cases,"recovered":sum(x["recovered"] for x in cases),
            "evaluated":sum(x["complete"] for x in cases),"qualification":"Second authored variant after feedback; not independent aptitude or trading evidence."}
    def odyssey_recovery(self,actor):
        with self.read_tx() as db:return self._recovery_hub(db,actor)
    def recovery_open(self,actor,kind):
        if not isinstance(kind,str) or kind not in LABS:raise ValueError("Unknown puzzle.")
        with self.tx() as db:
            self._profile(db,actor)
            first=db.execute("SELECT * FROM odyssey_puzzles WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            if not first or first["completed"] is None or self._puzzle_view(first)["correct"]:
                raise ValueError("A missed first attempt is required.")
            row=db.execute("SELECT * FROM odyssey_recovery WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            if row is None:
                initial=json.loads(first["payload"])
                # Find a genuinely different authored prompt. Finite loop; the
                # consensus family has variable counts even though its answer is fixed.
                for attempt in range(32):
                    p=variant(secrets.token_hex(16),kind)
                    if p["prompt"]!=initial["prompt"]:break
                else:raise ValueError("No distinct variant available; try later.")
                payload=json.dumps(p,sort_keys=True,separators=(",",":"))
                db.execute("INSERT INTO odyssey_recovery(actor,campaign,kind,payload,digest) VALUES(?,?,?,?,?)",
                    (actor,CAMPAIGN,kind,payload,hashlib.sha256(payload.encode()).hexdigest()))
                row=db.execute("SELECT * FROM odyssey_recovery WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            return self._puzzle_view(row)
    def recovery_answer(self,actor,kind,answer):
        if not isinstance(kind,str) or kind not in LABS:raise ValueError("Unknown puzzle.")
        with self.tx() as db:
            self._profile(db,actor)
            row=db.execute("SELECT * FROM odyssey_recovery WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone()
            if not row:raise ValueError("Open the recovery variant first.")
            p=self._puzzle_view(row)
            if not p["complete"]:
                db.execute("UPDATE odyssey_recovery SET answer=?,completed=? WHERE actor=? AND campaign=? AND kind=?",
                    (normalize_answer(answer,p["format"]),self.clock(),actor,CAMPAIGN,kind))
            return self._puzzle_view(db.execute("SELECT * FROM odyssey_recovery WHERE actor=? AND campaign=? AND kind=?",(actor,CAMPAIGN,kind)).fetchone())
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["odyssey_seal"]=bool(db.execute("SELECT 1 FROM odyssey_seals WHERE actor=? AND campaign=?",(actor,CAMPAIGN)).fetchone())
        return p

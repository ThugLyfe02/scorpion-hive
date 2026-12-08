"""Explicit, bounded educational inference. No tools, member text or account identifiers sent."""
import json
import re
import sqlite3
import time
import urllib.request
from .catalog import BY_ID
from .olympiad import PACKS

ROLES={"nemesis":"Find a flaw in the hypothetical reasoning and explain the counterexample.",
       "cassandra":"Explain uncertainty and an overlooked downside assumption.",
       "oracle":"Explain how to reason probabilistically without claiming a live forecast."}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Provider redirect refused.")

def transport(key,payload):
    req=urllib.request.Request("https://api.x.ai/v1/responses",data=json.dumps(payload).encode(),
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    # No environment proxy or redirect can silently forward credentials.
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=25) as response:
        data=response.read(262145)
    if len(data)>262144:raise ValueError("Provider response too large.")
    return json.loads(data)

class Grok:
    def __init__(self,store,key,model,limit=20,send=transport,clock=time.time):
        if not key or not re.fullmatch(r"grok-[a-zA-Z0-9.-]{1,80}",model) or not 1<=limit<=100:
            raise ValueError("Grok requires explicit model, key and bounded quota.")
        self.store,self.key,self.model,self.limit,self.send,self.clock=store,key,model,limit,send,clock
        with store.tx() as db:
            # Global quota survives profile erasure; no actor identity in this counter.
            db.execute("CREATE TABLE IF NOT EXISTS ai_quota(day INTEGER PRIMARY KEY, count INTEGER NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS ai_member_quota(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, day INTEGER, count INTEGER NOT NULL, PRIMARY KEY(actor,day))""")
            db.execute("""CREATE TABLE IF NOT EXISTS ai_arena(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, mission TEXT, model TEXT,
              state TEXT NOT NULL CHECK(state IN('requested','completed','unavailable')),
              answer INTEGER CHECK(answer BETWEEN 0 AND 2), occurred REAL NOT NULL,
              PRIMARY KEY(actor,mission,model))""")

            db.execute("""CREATE TABLE IF NOT EXISTS ai_council(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, mission TEXT, model TEXT,
              role TEXT NOT NULL CHECK(role IN('oracle','nemesis')),
              state TEXT NOT NULL CHECK(state IN('requested','completed','unavailable')),
              answer INTEGER CHECK(answer BETWEEN 0 AND 2),
              confidence INTEGER CHECK(confidence BETWEEN 0 AND 100),
              elapsed_ms INTEGER, occurred REAL NOT NULL,
              PRIMARY KEY(actor,mission,model,role))""")

            db.execute("""CREATE TABLE IF NOT EXISTS ai_olympiad(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, event TEXT NOT NULL,
              stage INTEGER NOT NULL, model TEXT NOT NULL,
              state TEXT NOT NULL CHECK(state IN('requested','completed','unavailable')),
              answer INTEGER CHECK(answer BETWEEN 0 AND 2), occurred REAL NOT NULL,
              PRIMARY KEY(actor,event,stage,model))""")

    def _reserve_quota(self,db,actor,count):
        day=int(self.clock()//86400)
        total=db.execute("SELECT count FROM ai_quota WHERE day=?",(day,)).fetchone()
        user=db.execute("SELECT count FROM ai_member_quota WHERE actor=? AND day=?",(actor,day)).fetchone()
        if (total[0] if total else 0)+count>self.limit or (user[0] if user else 0)+count>2:raise ValueError("Daily AI request quota reached.")
        db.execute("INSERT INTO ai_quota VALUES(?,?) ON CONFLICT(day) DO UPDATE SET count=count+excluded.count",(day,count))
        db.execute("INSERT INTO ai_member_quota VALUES(?,?,?) ON CONFLICT(actor,day) DO UPDATE SET count=count+excluded.count",(actor,day,count))

    def _reserve(self,actor,mission,count,arena=False,council=False):
        m=BY_ID.get(mission)
        if not m:raise ValueError("Choose a supported catalog mission.")
        day=int(self.clock()//86400)
        with self.store.tx() as db:
            self.store._profile(db,actor)
            if not db.execute("SELECT 1 FROM attempts WHERE actor=? AND mission=?",(actor,mission)).fetchone():
                raise ValueError("Complete this mission before requesting AI commentary.")
            if arena and db.execute("SELECT 1 FROM ai_arena WHERE actor=? AND mission=? AND model=?",(actor,mission,self.model)).fetchone():
                raise ValueError("This model comparison is already recorded or pending; no repeat inference.")
            if council and db.execute("SELECT 1 FROM ai_council WHERE actor=? AND mission=? AND model=?",(actor,mission,self.model)).fetchone():
                raise ValueError("Council already requested; no repeat inference.")
            self._reserve_quota(db,actor,count)
            if arena:
                db.execute("INSERT INTO ai_arena VALUES(?,?,?,'requested',NULL,?)",(actor,mission,self.model,self.clock()))
            if council:
                db.executemany("INSERT INTO ai_council(actor,mission,model,role,state,occurred) VALUES(?,?,?,?,'requested',?)",
                    [(actor,mission,self.model,role,self.clock()) for role in ("oracle","nemesis")])
        return m

    def explain(self,actor,role,mission):
        if role not in ROLES:raise ValueError("Choose a supported agent.")
        return self._explain(self._reserve(actor,mission,1),role)

    def spectrum(self,actor,mission):
        m=self._reserve(actor,mission,2)
        results=[]
        for role in ("nemesis","cassandra"):
            try:results.append({"role":role,**self._explain(m,role)})
            except ValueError:results.append({"role":role,"text":None,"model":self.model})
        return results

    def _explain(self,m,role):
        # Reserve before network request; uncertain failures still consume quota. No retry.
        payload={"model":self.model,"store":False,"max_output_tokens":450,
          "input":[{"role":"system","content":"Educational commentary only. No personalized investment advice, live claims or instructions to trade. "+ROLES[role]},
                   {"role":"user","content":m.prompt+"\nReference lesson: "+m.explanation}]}
        try:
            data=self.send(self.key,payload)
            if data.get("status")!="completed":raise ValueError("Incomplete.")
            text="\n".join(c["text"] for item in data.get("output",[]) if item.get("type")=="message"
                 for c in item.get("content",[]) if c.get("type")=="output_text" and isinstance(c.get("text"),str))
            if not text.strip():raise ValueError("Empty.")
        except Exception:
            raise ValueError("Grok unavailable or incomplete; no simulated answer substituted. Request quota was consumed.") from None
        return {"text":text[:1500],"model":self.model}

    def arena(self,actor,mission):
        """One provider answer per member, mission and model. No answer key supplied."""
        m=self._reserve(actor,mission,1,arena=True)
        payload={"model":self.model,"store":False,"max_output_tokens":450,
            "input":[{"role":"system","content":"Answer this fixed educational multiple-choice question with only the digit 0, 1 or 2."},
                     {"role":"user","content":m.prompt+"\n"+"\n".join(f"{i}: {c}" for i,c in enumerate(m.choices))}]}
        answer=None
        try:
            data=self.send(self.key,payload)
            if data.get("status")!="completed":raise ValueError("Incomplete.")
            text="".join(c["text"] for item in data.get("output",[]) if item.get("type")=="message"
                         for c in item.get("content",[]) if c.get("type")=="output_text" and isinstance(c.get("text"),str)).strip()
            if text not in ("0","1","2"):raise ValueError("Invalid answer.")
            answer=int(text)
        except Exception:
            pass
        with self.store.tx() as db:
            self.store._profile(db,actor)
            state="completed" if answer is not None else "unavailable"
            changed=db.execute("UPDATE ai_arena SET state=?,answer=? WHERE actor=? AND mission=? AND model=? AND state='requested'",
                (state,answer,actor,mission,self.model)).rowcount
            if not changed:raise ValueError("Comparison no longer exists.")
        return self.arena_result(actor,mission)

    def arena_result(self,actor,mission):
        m=BY_ID.get(mission)
        if not m:raise ValueError("Unknown catalog mission.")
        with self.store.tx() as db:
            self.store._profile(db,actor)
            r=db.execute("SELECT state,answer FROM ai_arena WHERE actor=? AND mission=? AND model=?",
                (actor,mission,self.model)).fetchone()
            a=db.execute("SELECT answer FROM attempts WHERE actor=? AND mission=?",(actor,mission)).fetchone()
            if not r or not a:raise ValueError("No comparison recorded.")
            return {"model":self.model,"state":r["state"],"human_correct":a[0]==m.answer,
                    "model_correct":None if r["answer"] is None else r["answer"]==m.answer}

    def council(self,actor,mission):
        """Two separate, blinded structured judgments; shared provider, not independent models.

        The global and member quotas are reserved atomically before either request.
        Persist each result immediately. Interrupted requests remain requested and
        never auto-retry. No member answers, answer keys, identity or tools sent.
        """
        m=self._reserve(actor,mission,2,council=True)
        for role,instruction in (
            ("oracle","Evaluate the educational problem and select the best supported choice."),
            ("nemesis","Look for counterexamples and hidden assumptions before selecting a choice.")):
            start=time.monotonic()
            payload={"model":self.model,"store":False,"max_output_tokens":450,
                "input":[{"role":"system","content":instruction+
                    ' Return only JSON with exactly two integer fields: {"answer":0,"confidence":70}. Answer must be 0, 1, or 2; confidence 0 to 100. No other text.'},
                    {"role":"user","content":m.prompt+"\n"+"\n".join(f"{i}: {c}" for i,c in enumerate(m.choices))}]}
            answer=confidence=None
            try:
                data=self.send(self.key,payload)
                if data.get("status")!="completed":raise ValueError("Incomplete.")
                text="".join(c["text"] for item in data.get("output",[]) if item.get("type")=="message"
                    for c in item.get("content",[]) if c.get("type")=="output_text" and isinstance(c.get("text"),str))
                obj=json.loads(text)
                if set(obj)!={"answer","confidence"} or type(obj["answer"]) is not int or obj["answer"] not in range(3) or type(obj["confidence"]) is not int or not 0<=obj["confidence"]<=100:
                    raise ValueError("Invalid structured judgment.")
                answer,confidence=obj["answer"],obj["confidence"]
            except Exception:
                pass
            with self.store.tx() as db:
                changed=db.execute("""UPDATE ai_council SET state=?,answer=?,confidence=?,elapsed_ms=?
                    WHERE actor=? AND mission=? AND model=? AND role=? AND state='requested'""",
                    ("completed" if answer is not None else "unavailable",answer,confidence,
                    round((time.monotonic()-start)*1000),actor,mission,self.model,role)).rowcount
                if not changed:raise ValueError("Council record no longer exists.")
        return self.council_result(actor,mission)

    def council_result(self,actor,mission):
        m=BY_ID.get(mission)
        if not m:raise ValueError("Unknown mission.")
        with self.store.tx() as db:
            self.store._profile(db,actor)
            rows=db.execute("SELECT role,state,answer,confidence,elapsed_ms FROM ai_council WHERE actor=? AND mission=? AND model=? ORDER BY role",
                (actor,mission,self.model)).fetchall()
            human=db.execute("SELECT answer FROM attempts WHERE actor=? AND mission=?",(actor,mission)).fetchone()
        if not rows or not human:raise ValueError("No council recorded.")
        result=[{**dict(r),"correct":None if r["answer"] is None else r["answer"]==m.answer} for r in rows]
        both=len(result)==2 and all(r["state"]=="completed" for r in result)
        return {"model":self.model,"mission":mission,"human_correct":human[0]==m.answer,
            "roles":result,"agreement":result[0]["answer"]==result[1]["answer"] if both else None,
            "qualification":"same provider, two prompts, one fixed educational question; not independent agents or investment advice"}

    def olympiad_duel(self,actor,event,stage):
        """One blinded provider judgment of a completed, closed authored question."""
        if type(stage) is not int or not 0<=stage<6:raise ValueError("Invalid question index.")
        with self.store.tx() as db:
            r=self.store._olympiad_view(db,actor,event)
            if not r["closed"] or r["cancelled"] or not r["complete"]:
                raise ValueError("Finish a closed Olympiad first.")
            e=self.store._olympiad_event(db,event);q=PACKS[e["pack"]][stage]
            if db.execute("SELECT 1 FROM ai_olympiad WHERE actor=? AND event=? AND stage=? AND model=?",(actor,event,stage,self.model)).fetchone():
                raise ValueError("Comparison already recorded; no rerolls.")
            self._reserve_quota(db,actor,1)
            db.execute("INSERT INTO ai_olympiad VALUES(?,?,?,?,'requested',NULL,?)",(actor,event,stage,self.model,self.clock()))
        payload={"model":self.model,"store":False,"max_output_tokens":450,
            "input":[{"role":"system","content":"Answer the following fixed educational multiple-choice question using only the digit 0, 1 or 2."},
                     {"role":"user","content":q.prompt+"\n"+"\n".join(f"{n}: {c}" for n,c in enumerate(q.choices))}]}
        answer=None
        try:
            data=self.send(self.key,payload)
            if data.get("status")!="completed":raise ValueError("Incomplete.")
            text="".join(c["text"] for item in data.get("output",[]) if item.get("type")=="message"
                for c in item.get("content",[]) if c.get("type")=="output_text" and isinstance(c.get("text"),str)).strip()
            if text not in ("0","1","2"):raise ValueError("Invalid response.")
            answer=int(text)
        except Exception:pass
        with self.store.tx() as db:
            if not db.execute("UPDATE ai_olympiad SET state=?,answer=? WHERE actor=? AND event=? AND stage=? AND model=? AND state='requested'",
                ("completed" if answer is not None else "unavailable",answer,actor,event,stage,self.model)).rowcount:
                raise ValueError("Comparison no longer exists.")
        return self.olympiad_duel_result(actor,event,stage)

    def olympiad_duel_result(self,actor,event,stage):
        if type(stage) is not int or not 0<=stage<6:raise ValueError("Invalid question index.")
        with self.store.read_tx() as db:
            self.store._profile(db,actor);e=self.store._olympiad_event(db,event);q=PACKS[e["pack"]][stage]
            r=db.execute("SELECT state,answer FROM ai_olympiad WHERE actor=? AND event=? AND stage=? AND model=?",
                (actor,event,stage,self.model)).fetchone()
            human=db.execute("SELECT choice FROM olympiad_answers WHERE actor=? AND event=? AND stage=?",(actor,event,stage)).fetchone()
            if not r or not human:raise ValueError("No stored duel.")
            return {"model":self.model,"state":r["state"],"human_correct":human[0]==q.answer,
                "model_correct":None if r["answer"] is None else r["answer"]==q.answer,
                "qualification":"Single authored question, not a general intelligence benchmark."}

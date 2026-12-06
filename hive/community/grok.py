"""Explicit, bounded educational inference. No tools, member text or account identifiers sent."""
import json
import re
import sqlite3
import time
import urllib.request
from .catalog import BY_ID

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
    def _reserve(self,actor,mission,count):
        m=BY_ID.get(mission)
        if not m:raise ValueError("Choose a supported catalog mission.")
        day=int(self.clock()//86400)
        with self.store.tx() as db:
            self.store._profile(db,actor)
            if not db.execute("SELECT 1 FROM attempts WHERE actor=? AND mission=?",(actor,mission)).fetchone():
                raise ValueError("Complete this mission before requesting AI commentary.")
            total=db.execute("SELECT count FROM ai_quota WHERE day=?",(day,)).fetchone()
            user=db.execute("SELECT count FROM ai_member_quota WHERE actor=? AND day=?",(actor,day)).fetchone()
            if (total[0] if total else 0)+count>self.limit or (user[0] if user else 0)+count>2:raise ValueError("Daily AI request quota reached.")
            db.execute("INSERT INTO ai_quota VALUES(?,?) ON CONFLICT(day) DO UPDATE SET count=count+excluded.count",(day,count))
            db.execute("INSERT INTO ai_member_quota VALUES(?,?,?) ON CONFLICT(actor,day) DO UPDATE SET count=count+excluded.count",(actor,day,count))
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

"""Reviewed, non-executable maps with independently recomputed geometry."""
import json
import re
import secrets
from .qualification import canonical_digest

COLS,ROWS=21,15
VERSION="foundry-map-v1"
START=COLS+1
MAP_ID=re.compile(r"map-[0-9a-f]{20}")

def interior(n):
    return type(n) is int and 0<n<COLS*ROWS and 0<n%COLS<COLS-1 and 0<n//COLS<ROWS-1

def qualify_map(m):
    if not isinstance(m,dict) or set(m)!={"version","walls","cores","exit"} or m["version"]!=VERSION:
        raise ValueError("Unsupported map format.")
    walls,cores,end=m["walls"],m["cores"],m["exit"]
    if not isinstance(walls,list) or not isinstance(cores,list) or len(walls)>80 or not 1<=len(cores)<=6:
        raise ValueError("Map object budget exceeded.")
    nodes=[*walls,*cores,end,START]
    if not all(interior(n) for n in nodes) or len(set(nodes))!=len(nodes):
        raise ValueError("Overlapping or invalid tiles.")
    blocked=set(walls);distance={START:0};queue=[START]
    for n in queue:
        for k in (n-1,n+1,n-COLS,n+COLS):
            if interior(k) and k not in blocked and k not in distance:
                distance[k]=distance[n]+1;queue.append(k)
    if any(n not in distance for n in [*cores,end]):
        raise ValueError("Every objective must be reachable.")
    normalized={"version":VERSION,"walls":sorted(walls),"cores":sorted(cores),"exit":end}
    return normalized,{"reachable":len(distance),"exit_distance":distance[end],"cores":len(cores),"walls":len(walls)}

class StudioPublication:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS studio_maps(
              id TEXT PRIMARY KEY,actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
              title TEXT NOT NULL,payload TEXT NOT NULL,digest TEXT NOT NULL,
              geometry_digest TEXT NOT NULL,created REAL NOT NULL,
              state TEXT NOT NULL CHECK(state IN('pending','published','rejected','withdrawn')));
            CREATE TABLE IF NOT EXISTS studio_reviews(
              map TEXT REFERENCES studio_maps(id) ON DELETE CASCADE,
              reviewer TEXT NOT NULL,verdict TEXT NOT NULL,occurred REAL NOT NULL,
              PRIMARY KEY(map,reviewer));
            CREATE TABLE IF NOT EXISTS studio_retirements(
              map TEXT PRIMARY KEY REFERENCES studio_maps(id) ON DELETE CASCADE,
              reviewer TEXT NOT NULL,reason TEXT NOT NULL,occurred REAL NOT NULL);
            CREATE INDEX IF NOT EXISTS studio_state ON studio_maps(state,created,id);
            """)
    def studio_submit(self,actor,title,map_data,consent):
        if consent is not True:raise ValueError("Publication consent required.")
        if not isinstance(title,str) or not 3<=len(title.strip())<=60 or not all(c.isprintable() for c in title):
            raise ValueError("Invalid map title.")
        normalized,evidence=qualify_map(map_data)
        payload={"title":title.strip(),"map":normalized,"qualification":evidence}
        digest=canonical_digest(payload);geometry=canonical_digest(normalized)
        with self.tx() as db:
            self._profile(db,actor)
            if db.execute("SELECT COUNT(*) FROM studio_maps WHERE actor=?",(actor,)).fetchone()[0]>=5:raise ValueError("Profile submission limit reached.")
            if db.execute("SELECT COUNT(*) FROM studio_maps").fetchone()[0]>=128:raise ValueError("Map library full.")
            if db.execute("SELECT COUNT(*) FROM studio_maps WHERE state='pending'").fetchone()[0]>=24:raise ValueError("Review queue full.")
            if db.execute("SELECT 1 FROM studio_maps WHERE geometry_digest=? AND state IN('pending','published')",(geometry,)).fetchone():raise ValueError("Geometry already listed.")
            id="map-"+secrets.token_hex(10)
            db.execute("INSERT INTO studio_maps VALUES(?,?,?,?,?,?,?,'pending')",(id,actor,title.strip(),json.dumps(payload,sort_keys=True),digest,geometry,self.clock()))
        return {"id":id,"digest":digest,"state":"pending","qualification":evidence}
    @staticmethod
    def _studio_auth(actor,operators):
        if str(actor) not in {str(x) for x in operators}:raise ValueError("Founder authorization required.")
        return str(actor)
    def _studio_row(self,db,id):
        if not isinstance(id,str) or not MAP_ID.fullmatch(id):raise ValueError("Invalid map ID.")
        row=db.execute("SELECT * FROM studio_maps WHERE id=?",(id,)).fetchone()
        if not row:raise ValueError("Map unavailable.")
        p=json.loads(row["payload"])
        normalized,evidence=qualify_map(p["map"])
        if canonical_digest(p)!=row["digest"] or p["title"]!=row["title"] or canonical_digest(normalized)!=row["geometry_digest"] or evidence!=p["qualification"]:
            raise ValueError("Map integrity mismatch.")
        return row,p
    def studio_queue(self,actor,operators):
        self._studio_auth(actor,operators)
        with self.read_tx() as db:
            return [dict(r) for r in db.execute("SELECT id,title,digest FROM studio_maps WHERE state='pending' ORDER BY created,id LIMIT 5")]
    def studio_inspect(self,actor,id,operators):
        self._studio_auth(actor,operators)
        with self.read_tx() as db:
            r,p=self._studio_row(db,id)
            return {"id":id,"digest":r["digest"],"state":r["state"],"content":p}
    def studio_review(self,actor,id,digest,verdict,operators):
        actor=self._studio_auth(actor,operators)
        if verdict not in ("approve","reject"):raise ValueError("Invalid verdict.")
        with self.tx() as db:
            r,p=self._studio_row(db,id)
            if r["state"]!="pending" or r["actor"]==actor or digest!=r["digest"]:raise ValueError("Independent exact review required.")
            if db.execute("SELECT 1 FROM studio_reviews WHERE map=? AND reviewer=?",(id,actor)).fetchone():raise ValueError("Already reviewed.")
            db.execute("INSERT INTO studio_reviews VALUES(?,?,?,?)",(id,actor,verdict,self.clock()))
            n=db.execute("SELECT COUNT(*) FROM studio_reviews WHERE map=? AND verdict='approve'",(id,)).fetchone()[0]
            state="rejected" if verdict=="reject" else "published" if n>=2 else "pending"
            db.execute("UPDATE studio_maps SET state=? WHERE id=?",(state,id))
            return {"state":state,"approvals":n}
    def studio_withdraw(self,actor,id):
        with self.tx() as db:
            self._profile(db,actor);r,_=self._studio_row(db,id)
            if r["actor"]!=actor:raise ValueError("Only the creator may withdraw.")
            db.execute("UPDATE studio_maps SET state='withdrawn' WHERE id=?",(id,))
            return True
    def studio_retire(self,actor,id,reason,operators):
        actor=self._studio_auth(actor,operators)
        if not isinstance(reason,str) or not 5<=len(reason.strip())<=300:raise ValueError("Moderation reason required.")
        with self.tx() as db:
            r,_=self._studio_row(db,id)
            if r["state"]!="published":raise ValueError("Published map required.")
            db.execute("UPDATE studio_maps SET state='withdrawn' WHERE id=?",(id,))
            db.execute("INSERT INTO studio_retirements VALUES(?,?,?,?)",(id,actor,reason.strip(),self.clock()))
            return True
    def studio_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            published=[]
            for r in db.execute("SELECT id FROM studio_maps WHERE state='published' ORDER BY created DESC,id LIMIT 20"):
                row,p=self._studio_row(db,r[0])
                published.append({"id":row["id"],"title":p["title"],"digest":row["digest"],"qualification":p["qualification"]})
            mine=[dict(r) for r in db.execute("SELECT id,title,state,digest FROM studio_maps WHERE actor=? ORDER BY created DESC,id LIMIT 5",(actor,))]
            return {"published":published,"mine":mine}
    def studio_play(self,actor,id):
        with self.read_tx() as db:
            self._profile(db,actor);r,p=self._studio_row(db,id)
            if r["state"]!="published" and r["actor"]!=actor:raise ValueError("Map unavailable.")
            return {"id":id,"title":p["title"],"map":p["map"],"digest":r["digest"]}

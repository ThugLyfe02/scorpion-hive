"""GENESIS INFINITY: evidence-backed civic progression.

All district contributions derive from existing canonical records. No client
scores, spending, referral requirement, forced participation or role grants.
The city reflects current evidence; withdrawal/erasure may relock districts.
"""
from .avatar import EVIDENCE

DISTRICTS=(
 ("citadel","THE CITADEL","Cooperative defense and simulation","arcade",2),
 ("observatory","THE OBSERVATORY","Critical evidence and forecasting","tribunal",2),
 ("foundry","THE FOUNDRY","Reviewed community worlds","creator",2),
 ("athenaeum","THE ATHENAEUM","Mathematics and cross-experience learning","odyssey",2),
 ("rift","THE RIFT","Investigation and exploration","vault",2),
 ("convergence","THE CONVERGENCE","Continuous cooperative world completion","convergence",2),
)
PATHS=(
 ("investigator","Investigator",("mission","vault","tribunal")),
 ("architect","Architect",("creator","arcade")),
 ("collaborator","Collaborator",("relay","convergence")),
 ("polymath","Polymath",("mission","odyssey")),
)
QUERIES={**EVIDENCE,"convergence":"SELECT 1 FROM genesis_convergence WHERE actor=?"}

class Metropolis:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS genesis_convergence(
              actor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              earned REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS genesis_contributions(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              district TEXT NOT NULL,occurred REAL NOT NULL,
              PRIMARY KEY(actor,district));
            """)
    def record_convergence(self,actors,bindings=None):
        """Internal simulation completion callback; never exposed as member API.
        Only the exact distinct participants who occupied the pads qualify.
        Replayed callbacks are idempotent. Erased profiles are never recreated.
        """
        actors=tuple(dict.fromkeys(actors))
        if len(actors)!=2:raise ValueError("Exactly two distinct relay occupants required.")
        with self.tx() as db:
            for a in actors:self._profile(db,a)
            if bindings is not None:
                if len(bindings)!=2 or not db.execute("SELECT enabled FROM campus_policy WHERE id=1").fetchone()[0]:raise ValueError("Campus not eligible.")
                for a,key in zip(actors,bindings):
                    if not db.execute("SELECT 1 FROM terminal_access WHERE actor=? AND hash=? AND kind='session' AND expires>?",(a,key,self.clock())).fetchone():raise ValueError("Original session no longer eligible.")
            db.executemany("INSERT OR IGNORE INTO genesis_convergence VALUES(?,?)",
                           [(a,self.clock()) for a in actors])
    def _district_counts(self,db):
        result={}
        for id,title,description,source,threshold in DISTRICTS:
            q=QUERIES[source].replace("actor=?","actor=c.actor")
            n=db.execute("SELECT COUNT(*) FROM genesis_contributions c WHERE c.district=? AND EXISTS("+q+")",(id,)).fetchone()[0]
            result[id]={"id":id,"title":title,"support":n,"threshold":threshold,"unlocked":n>=threshold}
        return result
    def campus_districts(self):
        # Public-to-authenticated-members aggregate, never contributor identity.
        with self.read_tx() as db:return list(self._district_counts(db).values())
    def _metropolis(self,db,actor):
        self._profile(db,actor)
        evidence={k:bool(db.execute(q,(actor,)).fetchone()) for k,q in QUERIES.items()}
        nodes=[];counts=self._district_counts(db)
        for id,title,description,source,threshold in DISTRICTS:
            support=counts[id]["support"]
            contributed=bool(db.execute("SELECT 1 FROM genesis_contributions WHERE actor=? AND district=?",(actor,id)).fetchone())
            nodes.append({"id":id,"title":title,"description":description,"source":source,"threshold":threshold,
                          "support":support,"unlocked":support>=threshold,"eligible":evidence[source],"contributed":contributed})
        paths=[{"id":id,"title":title,"earned":sum(evidence[k] for k in sources),"total":len(sources),
                "milestones":[{"id":k,"complete":evidence[k]} for k in sources]} for id,title,sources in PATHS]
        return {"districts":nodes,"paths":paths,"unlocked":sum(n["unlocked"] for n in nodes),
                "qualification":"Current consented evidence, not a skill certification. Local practice is excluded."}
    def metropolis(self,actor):
        with self.read_tx() as db:return self._metropolis(db,actor)
    def metropolis_support(self,actor,district):
        node=next((x for x in DISTRICTS if x[0]==district),None)
        if node is None:raise ValueError("Unknown district.")
        with self.tx() as db:
            self._profile(db,actor)
            if not db.execute(QUERIES[node[3]],(actor,)).fetchone():raise ValueError("Complete the prerequisite first.")
            db.execute("INSERT OR IGNORE INTO genesis_contributions VALUES(?,?,?)",(actor,district,self.clock()))
            return self._metropolis(db,actor)
    def metropolis_withdraw(self,actor,district):
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("DELETE FROM genesis_contributions WHERE actor=? AND district=?",(actor,district))
            return self._metropolis(db,actor)
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["genesis_convergence"]=bool(db.execute(QUERIES["convergence"],(actor,)).fetchone())
        return p

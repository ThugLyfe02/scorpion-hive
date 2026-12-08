"""Account-owned cosmetic loadouts. No client score, XP, money or authority."""
CATALOG={
 "suit":{"phantom":None,"aegis":"mission","nemesis":"tribunal","foundry":"creator"},
 "armor":{"standard":None,"heavy":"arcade","recon":"vault"},
 "aura":{"none":None,"halo":"odyssey","ion":"relay"},
}
EVIDENCE={
 "mission":"SELECT 1 FROM attempts WHERE actor=?",
 "tribunal":"SELECT 1 FROM tribunal_runs WHERE actor=? AND completed IS NOT NULL",
 "creator":"SELECT 1 FROM (SELECT actor FROM foundry_worlds WHERE state='published' UNION SELECT actor FROM studio_maps WHERE state='published') WHERE actor=?",
 "arcade":"SELECT 1 FROM arcade_records WHERE actor=?",
 "vault":"SELECT 1 FROM vault_runs WHERE actor=? AND answer IS NOT NULL",
 "odyssey":"SELECT 1 FROM odyssey_seals WHERE actor=?",
 "relay":"SELECT 1 FROM relay_seals WHERE actor=?",
}
DEFAULT={"suit":"phantom","armor":"standard","aura":"none"}

class Avatar:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS campus_policy(
              id INTEGER PRIMARY KEY CHECK(id=1),enabled INTEGER NOT NULL CHECK(enabled IN(0,1)),
              revision INTEGER NOT NULL,proposer TEXT,expires REAL);
            INSERT OR IGNORE INTO campus_policy VALUES(1,1,0,NULL,NULL);
            CREATE TABLE IF NOT EXISTS campus_policy_events(
              id INTEGER PRIMARY KEY,actor TEXT NOT NULL,action TEXT NOT NULL,
              revision INTEGER NOT NULL,occurred REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS avatar_loadouts(
              actor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              suit TEXT NOT NULL,armor TEXT NOT NULL,aura TEXT NOT NULL,
              revision INTEGER NOT NULL CHECK(revision>=1),updated REAL NOT NULL);
            """)
    def _avatar_view(self,db,actor):
        self._profile(db,actor)
        unlocks={k:bool(db.execute(sql,(actor,)).fetchone()) for k,sql in EVIDENCE.items()}
        options={kind:[{"id":id,"requires":requirement,"available":requirement is None or unlocks[requirement]}
                       for id,requirement in values.items()] for kind,values in CATALOG.items()}
        row=db.execute("SELECT * FROM avatar_loadouts WHERE actor=?",(actor,)).fetchone()
        saved={k:row[k] for k in DEFAULT} if row else dict(DEFAULT)
        # Live eligibility: withdrawing a creator world may remove its cosmetic.
        effective={k:v if any(x["id"]==v and x["available"] for x in options[k]) else DEFAULT[k] for k,v in saved.items()}
        return {"saved":saved,"equipped":effective,"revision":row["revision"] if row else 0,"options":options,
                "qualification":"Verified community evidence unlocks cosmetics only; local games cannot grant them."}
    def avatar(self,actor):
        with self.read_tx() as db:return self._avatar_view(db,actor)
    def avatar_equip(self,actor,revision,suit,armor,aura):
        proposed={"suit":suit,"armor":armor,"aura":aura}
        if type(revision) is not int or not all(isinstance(v,str) and v in CATALOG[k] for k,v in proposed.items()):
            raise ValueError("Invalid loadout.")
        with self.tx() as db:
            state=self._avatar_view(db,actor)
            if revision!=state["revision"]:raise ValueError("Loadout changed; refresh.")
            if not all(any(x["id"]==v and x["available"] for x in state["options"][k]) for k,v in proposed.items()):
                raise ValueError("Cosmetic not unlocked.")
            db.execute("""INSERT INTO avatar_loadouts VALUES(?,?,?,?,?,?)
              ON CONFLICT(actor) DO UPDATE SET suit=excluded.suit,armor=excluded.armor,aura=excluded.aura,
              revision=excluded.revision,updated=excluded.updated""",
              (actor,suit,armor,aura,revision+1,self.clock()))
            return self._avatar_view(db,actor)

    def campus_enabled(self):
        with self.read_tx() as db:return bool(db.execute("SELECT enabled FROM campus_policy WHERE id=1").fetchone()[0])
    @staticmethod
    def _campus_policy(db):
        r=db.execute("SELECT enabled,revision,proposer,expires FROM campus_policy WHERE id=1").fetchone()
        return {"enabled":bool(r["enabled"]),"revision":r["revision"],
                "pending":r["proposer"] is not None,"expires":r["expires"]}
    def campus_control(self,actor,operators,action="status",revision=None):
        actor=str(actor);allowed={str(x) for x in operators}
        if actor not in allowed:raise ValueError("Founder authorization required.")
        if action=="status":
            with self.read_tx() as db:return self._campus_policy(db)
        if action not in ("pause","stage","approve"):raise ValueError("Unknown campus control action.")
        with self.tx() as db:
            r=db.execute("SELECT * FROM campus_policy WHERE id=1").fetchone()
            if type(revision) is not int or revision!=r["revision"]:raise ValueError("Exact current revision required.")
            now=self.clock();next_revision=revision+1
            if action=="pause":
                db.execute("UPDATE campus_policy SET enabled=0,revision=?,proposer=NULL,expires=NULL WHERE id=1",(next_revision,))
            elif action=="stage":
                if r["enabled"] or len(allowed)<2:raise ValueError("Paused campus and two founders required.")
                if r["proposer"] and r["expires"]>now:raise ValueError("A reopening proposal is already pending.")
                db.execute("UPDATE campus_policy SET revision=?,proposer=?,expires=? WHERE id=1",(next_revision,actor,now+900))
            else:
                if r["enabled"] or not r["proposer"] or r["proposer"] not in allowed or r["proposer"]==actor or r["expires"]<=now:
                    raise ValueError("Independent approval of unexpired proposal required.")
                db.execute("UPDATE campus_policy SET enabled=1,revision=?,proposer=NULL,expires=NULL WHERE id=1",(next_revision,))
            db.execute("INSERT INTO campus_policy_events(actor,action,revision,occurred) VALUES(?,?,?,?)",(actor,action,next_revision,now))
            db.execute("DELETE FROM campus_policy_events WHERE id NOT IN (SELECT id FROM campus_policy_events ORDER BY id DESC LIMIT 256)")
            return self._campus_policy(db)

"""Account-owned cosmetic loadouts. No client score, XP, money or authority."""
CATALOG={
 "suit":{"phantom":None,"aegis":"mission","nemesis":"tribunal","foundry":"creator"},
 "armor":{"standard":None,"heavy":"arcade","recon":"vault"},
 "aura":{"none":None,"halo":"odyssey","ion":"relay"},
}
EVIDENCE={
 "mission":"SELECT 1 FROM attempts WHERE actor=?",
 "tribunal":"SELECT 1 FROM tribunal_runs WHERE actor=? AND completed IS NOT NULL",
 "creator":"SELECT 1 FROM foundry_worlds WHERE actor=? AND state='published'",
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

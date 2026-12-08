"""TRIAD / opt-in referral attribution and nonfinancial community recognition.

Only the trusted Discord handler supplies membership timestamps. No invite-use
guessing, privileged member intent, automatic DMs or personal contact uploads.
"""
import math
import re
import secrets

DAY=86400
TARGET=3
CODE=re.compile(r"[0-9a-f]{12}")
SEAL="TRIAD // Network Architect"
CHALLENGE=(
    ("The three investigators", "Three investigators arrive with claims copied from the same source. What does that establish?",
     ("Three independent confirmations","One underlying source, not three independent confirmations","A verified prediction"),1,
     "Distinct people do not automatically provide independent evidence."),
    ("The welcome protocol","A new member is unfamiliar with the research archive. What makes a good introduction?",
     ("Send every channel and command at once","Require them to invite others immediately","Offer one relevant starting experience and let them explore"),2,
     "A useful welcome makes the first step clear without requiring recruitment."),
    ("The living network","A friend decides the community is not for them. What is the appropriate response?",
     ("Respect the choice and leave participation voluntary","Pressure them to remain for a reward","Invite strangers without their permission"),0,
     "A community grows through genuine voluntary participation."),
)

class Referrals:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS referral_codes(
              sponsor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              code TEXT NOT NULL UNIQUE,issued REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS referral_claims(
              invitee TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              sponsor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
              joined REAL NOT NULL,claimed REAL NOT NULL,qualified REAL,
              CHECK(invitee<>sponsor));
            CREATE INDEX IF NOT EXISTS referral_sponsor ON referral_claims(sponsor,qualified);
            CREATE TABLE IF NOT EXISTS referral_withdrawals(
              invitee TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE);
            CREATE TABLE IF NOT EXISTS referral_refreshes(
              sponsor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              checked REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS referral_checks(
              invitee TEXT PRIMARY KEY REFERENCES referral_claims(invitee) ON DELETE CASCADE,
              checked REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS referral_awards(
              actor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              earned REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS referral_bonus(
              actor TEXT REFERENCES referral_awards(actor) ON DELETE CASCADE,
              stage INTEGER NOT NULL,choice INTEGER NOT NULL CHECK(choice BETWEEN 0 AND 2),
              PRIMARY KEY(actor,stage));
            """)
    def _referral_view(self,db,actor):
        self._profile(db,actor)
        now=self.clock()
        code=db.execute("SELECT code FROM referral_codes WHERE sponsor=?",(actor,)).fetchone()
        total=db.execute("SELECT COUNT(*) FROM referral_claims WHERE sponsor=? AND qualified IS NOT NULL",(actor,)).fetchone()[0]
        pending=db.execute("SELECT COUNT(*) FROM referral_claims WHERE sponsor=? AND qualified IS NULL AND joined+?>?",(actor,30*DAY,now)).fetchone()[0]
        own=db.execute("SELECT joined,qualified FROM referral_claims WHERE invitee=?",(actor,)).fetchone()
        award=db.execute("SELECT earned FROM referral_awards WHERE actor=?",(actor,)).fetchone()
        bonus=db.execute("SELECT COUNT(*) FROM referral_bonus WHERE actor=?",(actor,)).fetchone()[0]
        status=None
        if own:
            status="qualified" if own["qualified"] is not None else "expired" if now>=own["joined"]+30*DAY else "pending"
        return {"architects":db.execute("SELECT COUNT(*) FROM referral_awards").fetchone()[0],"code":code[0] if code else None,"qualified":total,"pending":pending,"target":TARGET,
                "remaining":max(0,TARGET-total) if not award else 0,"award":SEAL if award else None,
                "award_earned":award[0] if award else None,"own_status":status,"bonus_completed":bonus==len(CHALLENGE)}
    def referral_status(self,actor):
        with self.read_tx() as db:return self._referral_view(db,actor)
    def referral_code(self,actor):
        with self.tx() as db:
            self._profile(db,actor)
            if not db.execute("SELECT 1 FROM referral_codes WHERE sponsor=?",(actor,)).fetchone():
                db.execute("INSERT INTO referral_codes VALUES(?,?,?)",(actor,secrets.token_hex(6),self.clock()))
            return self._referral_view(db,actor)
    @staticmethod
    def _referral_times(joined,created,now):
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (joined,created)) or not 0<created<=joined<=now:
            raise ValueError("Verified membership timestamps required.")
        if joined-created<7*DAY:raise ValueError("Account must be at least seven days old when joining.")
    def referral_claim(self,actor,code,joined,created,consent):
        if consent is not True:raise ValueError("Explicit attribution consent required.")
        if not isinstance(code,str) or not CODE.fullmatch(code):raise ValueError("Invalid referral code.")
        with self.tx() as db:
            profile=self._profile(db,actor);now=self.clock()
            self._referral_times(joined,created,now)
            if db.execute("SELECT 1 FROM referral_withdrawals WHERE invitee=?",(actor,)).fetchone():
                raise ValueError("Referral attribution was withdrawn for this profile.")
            old=db.execute("SELECT sponsor,joined FROM referral_claims WHERE invitee=?",(actor,)).fetchone()
            sponsor=db.execute("SELECT sponsor,issued FROM referral_codes WHERE code=?",(code,)).fetchone()
            if not sponsor or sponsor["sponsor"]==actor:raise ValueError("A valid code from another member is required.")
            if old:
                if old["sponsor"]!=sponsor["sponsor"] or old["joined"]!=joined:raise ValueError("Your attribution is already recorded.")
                return self._referral_view(db,actor)
            if now-joined>7*DAY or joined<sponsor["issued"] or profile["enrolled"]<joined:
                raise ValueError("Only recent joins after code issuance, with a newly enrolled profile, qualify.")
            # Limit attribution volume per sponsor, without a scarcity reward.
            if db.execute("SELECT COUNT(*) FROM referral_claims WHERE sponsor=? AND qualified IS NULL AND joined+?>?",(sponsor["sponsor"],30*DAY,now)).fetchone()[0]>=25:
                raise ValueError("This sponsor has too many pending referrals. Try later.")
            db.execute("INSERT INTO referral_claims(invitee,sponsor,joined,claimed) VALUES(?,?,?,?)",
                       (actor,sponsor["sponsor"],joined,now))
            return self._referral_view(db,actor)
    def referral_candidates(self,sponsor):
        """Internal only: bounded, consented candidates with local evidence ready.
        The Discord adapter must independently retrieve membership for each ID.
        """
        with self.read_tx() as db:
            self._profile(db,sponsor);now=self.clock()
            return [r[0] for r in db.execute("""SELECT c.invitee FROM referral_claims c
                WHERE c.sponsor=? AND c.qualified IS NULL AND c.joined+?<=? AND c.joined+?>?
                AND EXISTS(SELECT 1 FROM attempts a WHERE a.actor=c.invitee AND a.occurred>=c.joined)
                ORDER BY c.claimed,c.invitee LIMIT 5""",(sponsor,DAY,now,30*DAY,now))]
    def referral_reserve_refresh(self,sponsor):
        """One durable refresh per minute; rotate unresolved members fairly."""
        with self.tx() as db:
            self._profile(db,sponsor);now=self.clock()
            old=db.execute("SELECT checked FROM referral_refreshes WHERE sponsor=?",(sponsor,)).fetchone()
            if old and now-old[0]<60:raise ValueError("Refresh is available once per minute.")
            candidates=[r[0] for r in db.execute("""SELECT c.invitee FROM referral_claims c
                LEFT JOIN referral_checks v ON v.invitee=c.invitee
                WHERE c.sponsor=? AND c.qualified IS NULL AND c.joined+?<=? AND c.joined+?>?
                AND EXISTS(SELECT 1 FROM attempts a WHERE a.actor=c.invitee AND a.occurred>=c.joined)
                ORDER BY COALESCE(v.checked,0),c.claimed,c.invitee LIMIT 5""",(sponsor,DAY,now,30*DAY,now))]
            db.execute("INSERT INTO referral_refreshes VALUES(?,?) ON CONFLICT(sponsor) DO UPDATE SET checked=excluded.checked",(sponsor,now))
            db.executemany("INSERT INTO referral_checks VALUES(?,?) ON CONFLICT(invitee) DO UPDATE SET checked=excluded.checked",[(a,now) for a in candidates])
            return candidates
    def referral_activate(self,actor,joined,created,expected_sponsor=None):
        with self.tx() as db:
            self._profile(db,actor);now=self.clock()
            self._referral_times(joined,created,now)
            row=db.execute("SELECT * FROM referral_claims WHERE invitee=?",(actor,)).fetchone()
            if not row or (expected_sponsor is not None and row["sponsor"]!=expected_sponsor):raise ValueError("No matching attributed referral.")
            if row["qualified"] is not None:return self._referral_view(db,actor)
            if joined!=row["joined"]:raise ValueError("Membership changed since attribution.")
            if now-joined<DAY:raise ValueError("At least 24 hours of membership required.")
            if now-joined>=30*DAY:raise ValueError("Attribution expired.")
            if not db.execute("SELECT 1 FROM attempts WHERE actor=? AND occurred>=?",(actor,joined)).fetchone():
                raise ValueError("Complete an official mission first.")
            db.execute("UPDATE referral_claims SET qualified=? WHERE invitee=?",(now,actor))
            n=db.execute("SELECT COUNT(*) FROM referral_claims WHERE sponsor=? AND qualified IS NOT NULL",(row["sponsor"],)).fetchone()[0]
            if n>=TARGET:db.execute("INSERT OR IGNORE INTO referral_awards VALUES(?,?)",(row["sponsor"],now))
            return self._referral_view(db,actor)
    def referral_withdraw(self,actor):
        with self.tx() as db:
            self._profile(db,actor)
            # Remove sponsor association; retain only per-profile opt-out until erasure.
            changed=bool(db.execute("DELETE FROM referral_claims WHERE invitee=?",(actor,)).rowcount)
            if changed:db.execute("INSERT OR IGNORE INTO referral_withdrawals VALUES(?)",(actor,))
            return changed
    def _bonus_view(self,db,actor):
        self._profile(db,actor)
        if not db.execute("SELECT 1 FROM referral_awards WHERE actor=?",(actor,)).fetchone():raise ValueError("Earn the TRIAD award first.")
        answers=[x[0] for x in db.execute("SELECT choice FROM referral_bonus WHERE actor=? ORDER BY stage",(actor,))]
        n=len(answers);r={"stage":n,"total":len(CHALLENGE),"complete":n==len(CHALLENGE)}
        if r["complete"]:
            r.update({"correct":sum(a==q[3] for a,q in zip(answers,CHALLENGE)),
                      "debrief":[{"title":q[0],"explanation":q[4]} for q in CHALLENGE]})
        else:
            q=CHALLENGE[n];r.update({"title":q[0],"prompt":q[1],"choices":q[2]})
        return r
    def referral_bonus(self,actor):
        with self.read_tx() as db:return self._bonus_view(db,actor)
    def referral_bonus_answer(self,actor,stage,choice):
        if type(stage) is not int or type(choice) is not int or choice not in range(3):raise ValueError("Invalid answer.")
        with self.tx() as db:
            r=self._bonus_view(db,actor)
            if r["complete"] or r["stage"]!=stage:raise ValueError("Challenge stage changed. Refresh.")
            db.execute("INSERT INTO referral_bonus VALUES(?,?,?)",(actor,stage,choice))
            return self._bonus_view(db,actor)
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["referral_award"]=SEAL if db.execute("SELECT 1 FROM referral_awards WHERE actor=?",(actor,)).fetchone() else None
        return p

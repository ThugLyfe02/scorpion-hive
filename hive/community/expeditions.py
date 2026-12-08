"""Durable multi-chapter cooperative fiction; member identities never shared.

No provider requests, live markets, wagering, prizes, streak penalties, or XP.
All writes are server-derived and guarded by transactional chapter revisions.
"""
import re
import secrets
from .expedition_catalog import EPISODES,ROLES

CODE=re.compile(r"[a-z0-9-]{3,24}")
MAX_ROOMS=12
MAX_HISTORY=256
LIFETIME=7200

class Expeditions:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS expeditions(
              code TEXT PRIMARY KEY, episode TEXT NOT NULL, created REAL NOT NULL,
              expires REAL NOT NULL, state TEXT NOT NULL CHECK(state IN('lobby','active','complete','abandoned')),
              chapter INTEGER NOT NULL DEFAULT 0, correct INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS expedition_members(
              code TEXT REFERENCES expeditions(code) ON DELETE CASCADE,
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              slot INTEGER NOT NULL CHECK(slot BETWEEN 0 AND 2),
              PRIMARY KEY(code,actor), UNIQUE(code,slot));
            CREATE TABLE IF NOT EXISTS expedition_moves(
              code TEXT NOT NULL, actor TEXT NOT NULL, chapter INTEGER NOT NULL,
              revealed INTEGER NOT NULL DEFAULT 0 CHECK(revealed IN(0,1)),
              answer INTEGER CHECK(answer BETWEEN 0 AND 2),
              PRIMARY KEY(code,actor,chapter),
              FOREIGN KEY(code,actor) REFERENCES expedition_members(code,actor) ON DELETE CASCADE);
            CREATE TABLE IF NOT EXISTS expedition_history(
              code TEXT REFERENCES expeditions(code) ON DELETE CASCADE, chapter INTEGER,
              selected INTEGER CHECK(selected BETWEEN 0 AND 2), correct INTEGER NOT NULL,
              outcome TEXT NOT NULL, PRIMARY KEY(code,chapter));
            CREATE TABLE IF NOT EXISTS expedition_seals(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              episode TEXT NOT NULL, earned REAL NOT NULL, PRIMARY KEY(actor,episode));
            CREATE INDEX IF NOT EXISTS expedition_member_actor ON expedition_members(actor,code);
            """)
    @staticmethod
    def _exp_code(code):
        if not isinstance(code,str) or not CODE.fullmatch(code):raise ValueError("Invalid expedition code.")
        return code
    def _exp_room(self,db,code):
        self._exp_code(code)
        r=db.execute("SELECT * FROM expeditions WHERE code=?",(code,)).fetchone()
        if not r:raise ValueError("Expedition unavailable.")
        return r
    def _exp_member(self,db,actor,code):
        self._profile(db,actor)
        m=db.execute("SELECT slot FROM expedition_members WHERE code=? AND actor=?",(code,actor)).fetchone()
        if not m:raise ValueError("Join this expedition first.")
        return m[0]
    def _exp_available(self,db,actor):
        if db.execute("""SELECT 1 FROM expedition_members m JOIN expeditions e ON e.code=m.code
            WHERE m.actor=? AND e.state IN('lobby','active') AND e.expires>?""",(actor,self.clock())).fetchone():
            raise ValueError("Leave or finish your current expedition first.")
    def expedition_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            rooms=[dict(r) for r in db.execute("""SELECT e.code,e.episode,e.state,e.chapter,
                COUNT(m.actor) AS participants FROM expeditions e LEFT JOIN expedition_members m ON e.code=m.code
                WHERE e.state='lobby' AND e.expires>? GROUP BY e.code ORDER BY e.created DESC LIMIT 12""",(self.clock(),))]
            mine=[dict(r) for r in db.execute("""SELECT e.code,e.episode,e.state,e.chapter,e.correct,e.expires
                FROM expeditions e JOIN expedition_members m ON e.code=m.code WHERE m.actor=?
                ORDER BY e.created DESC LIMIT 5""",(actor,))]
            for row in rooms+mine:row["title"]=EPISODES[row["episode"]].title
            seals=[EPISODES[r[0]].seal for r in db.execute("SELECT episode FROM expedition_seals WHERE actor=? ORDER BY earned,episode",(actor,)) if r[0] in EPISODES]
            return {"episodes":[{"id":k,"title":v.title,"teaser":v.teaser} for k,v in EPISODES.items()],
                "rooms":rooms,"mine":mine,"seals":seals}
    def expedition_create(self,actor,episode):
        if not isinstance(episode,str) or episode not in EPISODES:raise ValueError("Unknown expedition episode.")
        with self.tx() as db:
            self._profile(db,actor);self._exp_available(db,actor)
            now=self.clock()
            db.execute("UPDATE expeditions SET state='abandoned' WHERE state IN('lobby','active') AND expires<=?",(now,))
            if db.execute("SELECT COUNT(*) FROM expeditions WHERE state IN('lobby','active')").fetchone()[0]>=MAX_ROOMS:
                raise ValueError("All expedition rooms are currently in use.")
            db.execute("""DELETE FROM expeditions WHERE state IN('complete','abandoned') AND code NOT IN
                (SELECT code FROM expeditions WHERE state IN('complete','abandoned') ORDER BY created DESC,code DESC LIMIT ?)""",(MAX_HISTORY-1,))
            code=secrets.token_hex(5)
            db.execute("INSERT INTO expeditions(code,episode,created,expires,state) VALUES(?,?,?,?,'lobby')",(code,episode,now,now+LIFETIME))
            db.execute("INSERT INTO expedition_members VALUES(?,?,0)",(code,actor))
            return self._exp_view(db,actor,code)
    def expedition_join(self,actor,code):
        with self.tx() as db:
            self._profile(db,actor);r=self._exp_room(db,code)
            if db.execute("SELECT 1 FROM expedition_members WHERE code=? AND actor=?",(code,actor)).fetchone():
                return self._exp_view(db,actor,code)
            if r["state"]!="lobby" or self.clock()>=r["expires"]:raise ValueError("This crew is no longer recruiting.")
            self._exp_available(db,actor)
            slots={x[0] for x in db.execute("SELECT slot FROM expedition_members WHERE code=?",(code,))}
            slot=next((x for x in range(3) if x not in slots),None)
            if slot is None:raise ValueError("Crew full.")
            db.execute("INSERT INTO expedition_members VALUES(?,?,?)",(code,actor,slot))
            return self._exp_view(db,actor,code)
    def expedition_start(self,actor,code):
        with self.tx() as db:
            self._exp_member(db,actor,code);r=self._exp_room(db,code)
            if r["state"]=="active":return self._exp_view(db,actor,code)
            if r["state"]!="lobby" or self.clock()>=r["expires"]:raise ValueError("Expedition cannot start.")
            if db.execute("SELECT COUNT(*) FROM expedition_members WHERE code=?",(code,)).fetchone()[0]<2:
                raise ValueError("At least two real members are required.")
            db.execute("UPDATE expeditions SET state='active' WHERE code=?",(code,))
            return self._exp_view(db,actor,code)
    def _exp_view(self,db,actor,code):
        r=self._exp_room(db,code);slot=self._exp_member(db,actor,code)
        episode=EPISODES[r["episode"]]
        occupied=[x[0] for x in db.execute("SELECT slot FROM expedition_members WHERE code=? ORDER BY slot",(code,))]
        history=[dict(x) for x in db.execute("SELECT chapter,selected,correct,outcome FROM expedition_history WHERE code=? ORDER BY chapter",(code,))]
        data={"code":code,"episode":r["episode"],"title":episode.title,"teaser":episode.teaser,
            "state":r["state"],"chapter":r["chapter"],"chapters":len(episode.chapters),
            "participants":len(occupied),"role":ROLES[slot],"correct":r["correct"],"history":history,
            "expired":self.clock()>=r["expires"] and r["state"] in ("lobby","active"),
            "seal":None}
        if r["state"]=="complete":
            if db.execute("SELECT 1 FROM expedition_seals WHERE actor=? AND episode=?",(actor,r["episode"])).fetchone():
                data["seal"]=episode.seal
        if r["state"]=="active" and not data["expired"]:
            chapter=episode.chapters[r["chapter"]]
            moves=db.execute("""SELECT m.slot,v.revealed,v.answer FROM expedition_members m
                LEFT JOIN expedition_moves v ON v.code=m.code AND v.actor=m.actor AND v.chapter=?
                WHERE m.code=? ORDER BY m.slot""",(r["chapter"],code)).fetchall()
            own=next(m for m in moves if m["slot"]==slot)
            shared=[{"role":ROLES[x["slot"]],"clue":chapter.clues[x["slot"]],"source":"crew"} for x in moves if x["revealed"]]
            # Unstaffed roles are explicitly archival clues, never fabricated players.
            shared.extend({"role":ROLES[x],"clue":chapter.clues[x],"source":"archive"} for x in range(3) if x not in occupied)
            data.update({"chapter_title":chapter.title,"briefing":chapter.briefing,
                "private_clue":chapter.clues[slot],"shared":shared,"revealed":bool(own["revealed"]),
                "voted":own["answer"] is not None,"votes":sum(x["answer"] is not None for x in moves),
                "choices":chapter.choices})
        return data
    def expedition_status(self,actor,code):
        with self.read_tx() as db:return self._exp_view(db,actor,code)
    def _exp_active(self,db,actor,code,chapter):
        r=self._exp_room(db,code);self._exp_member(db,actor,code)
        if type(chapter) is not int or r["state"]!="active" or r["chapter"]!=chapter or self.clock()>=r["expires"]:
            raise ValueError("Chapter changed or expedition expired. Refresh the dossier.")
        return r
    def expedition_reveal(self,actor,code,chapter):
        with self.tx() as db:
            self._exp_active(db,actor,code,chapter)
            db.execute("""INSERT INTO expedition_moves(code,actor,chapter,revealed) VALUES(?,?,?,1)
                ON CONFLICT(code,actor,chapter) DO UPDATE SET revealed=1""",(code,actor,chapter))
            return self._exp_view(db,actor,code)
    def _exp_resolve(self,db,r):
        code=r["code"];chapter=r["chapter"]
        n,v=db.execute("""SELECT COUNT(*),COUNT(v.answer) FROM expedition_members m
            LEFT JOIN expedition_moves v ON v.code=m.code AND v.actor=m.actor AND v.chapter=?
            WHERE m.code=?""",(chapter,code)).fetchone()
        if n<2 or v!=n:return
        counts=[0,0,0]
        for row in db.execute("SELECT answer,COUNT(*) FROM expedition_moves WHERE code=? AND chapter=? AND answer IS NOT NULL GROUP BY answer",(code,chapter)):
            counts[row[0]]=row[1]
        top=max(counts);winners=[i for i,x in enumerate(counts) if x==top]
        selected=winners[0] if len(winners)==1 else None
        episode=EPISODES[r["episode"]];scene=episode.chapters[chapter]
        correct=int(selected==scene.answer)
        outcome=scene.outcomes[selected] if selected is not None else "The crew did not reach consensus. The archive records uncertainty rather than inventing agreement."
        db.execute("INSERT INTO expedition_history VALUES(?,?,?,?,?)",(code,chapter,selected,correct,outcome))
        final=chapter+1==len(episode.chapters)
        db.execute("UPDATE expeditions SET chapter=chapter+1,correct=correct+?,state=? WHERE code=?",
            (correct,"complete" if final else "active",code))
        if final:
            # Participation seals are separate from XP and only awarded once per episode.
            db.execute("""INSERT OR IGNORE INTO expedition_seals(actor,episode,earned)
                SELECT actor,?,? FROM expedition_moves WHERE code=? AND answer IS NOT NULL
                GROUP BY actor HAVING COUNT(*)=?""",(r["episode"],self.clock(),code,len(episode.chapters)))
            self._expedition_completed(db)
    def _expedition_completed(self,db):
        pass
    def expedition_vote(self,actor,code,chapter,answer):
        if type(answer) is not int or answer not in range(3):raise ValueError("Invalid choice.")
        with self.tx() as db:
            r=self._exp_active(db,actor,code,chapter)
            move=db.execute("SELECT revealed,answer FROM expedition_moves WHERE code=? AND actor=? AND chapter=?",(code,actor,chapter)).fetchone()
            if not move or not move["revealed"]:raise ValueError("Share your authored clue before voting.")
            if move["answer"] is None:
                db.execute("UPDATE expedition_moves SET answer=? WHERE code=? AND actor=? AND chapter=?",(answer,code,actor,chapter))
            self._exp_resolve(db,r)
            return self._exp_view(db,actor,code)
    def expedition_leave(self,actor,code):
        with self.tx() as db:
            self._exp_member(db,actor,code);r=self._exp_room(db,code)
            if r["state"] not in ("lobby","active"):raise ValueError("Completed dossiers remain in your archive.")
            db.execute("DELETE FROM expedition_members WHERE code=? AND actor=?",(code,actor))
            n=db.execute("SELECT COUNT(*) FROM expedition_members WHERE code=?",(code,)).fetchone()[0]
            if n==0 or (r["state"]=="active" and n<2):
                db.execute("UPDATE expeditions SET state='abandoned' WHERE code=?",(code,))
            elif r["state"]=="active" and self.clock()<r["expires"]:self._exp_resolve(db,r)
            return True
    def _after_erase(self,db,actor):
        super()._after_erase(db,actor)
        db.execute("""UPDATE expeditions SET state='abandoned' WHERE
            (state='active' AND (SELECT COUNT(*) FROM expedition_members m WHERE m.code=expeditions.code)<2)
            OR (state='lobby' AND NOT EXISTS(SELECT 1 FROM expedition_members m WHERE m.code=expeditions.code))""")
        # If a third member erases their profile, remaining locked decisions
        # may now constitute a complete round. Resolve in the same transaction.
        for r in db.execute("SELECT * FROM expeditions WHERE state='active' AND expires>?",(self.clock(),)).fetchall():
            self._exp_resolve(db,r)
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["expedition_seals"]=[EPISODES[x[0]].seal for x in db.execute("SELECT episode FROM expedition_seals WHERE actor=? ORDER BY earned,episode",(actor,)) if x[0] in EPISODES]
        return p

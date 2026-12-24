"""Member-scoped Terminal sessions and durable cooperative exercises.

The Discord gateway is the identity issuer. The browser has no operator,
repository, inference or trading credentials. All scores are server-derived.
"""
import hashlib
import re
import secrets
from .collective import Collective, TRANSFER
from .expeditions import Expeditions
from .vault import Vault
from .multiverse import Multiverse
from .oracle_trials import OracleTrials
from .civilization import Civilization
from .olympiad import Olympiad
from .infinite_archive import InfiniteArchive
from .odyssey import Odyssey
from .signal_relay import SignalRelay
from .referrals import Referrals
from .arcade import Arcade
from .world_forge import WorldForge
from .avatar import Avatar
from .metropolis import Metropolis
from .studio_publication import StudioPublication
from .genesis_chapters import GenesisChapters
from .catalog import BY_ID
from .adaptive import TOPICS

CLUES=(
    ("Liquidity analyst","Quoted spread tripled; displayed depth is only 10% of the normal level."),
    ("Evidence analyst","Two alarming reports trace to the same unverified source."),
    ("Risk analyst","The simulated exit model assumes all units fill at the mid-price."),
)
OPTIONS=("Assume the normal fill model","Verify the source and stress executable prices","Treat repeated reports as independent confirmation")
ROOM_CODE=re.compile(r"[a-z0-9-]{3,24}")
TOKEN=re.compile(r"[A-Za-z0-9_-]{43}")
def digest(token):
    if not isinstance(token,str) or not TOKEN.fullmatch(token):
        raise ValueError("Invalid or expired access credential.")
    return hashlib.sha256(token.encode("ascii")).hexdigest()

class Linked(GenesisChapters,StudioPublication,Metropolis,Avatar,WorldForge,Arcade,Referrals,SignalRelay,Odyssey,InfiniteArchive,Olympiad,Civilization,OracleTrials,Multiverse,Vault,Expeditions,Collective):
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS terminal_access(
              hash TEXT PRIMARY KEY, actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
              kind TEXT NOT NULL CHECK(kind IN('pair','session')), expires REAL NOT NULL);
            CREATE INDEX IF NOT EXISTS terminal_actor ON terminal_access(actor,kind);
            CREATE TABLE IF NOT EXISTS war_rooms(
              code TEXT PRIMARY KEY, title TEXT NOT NULL, created REAL NOT NULL,
              closes REAL NOT NULL, state TEXT NOT NULL CHECK(state IN('open','closed')));
            CREATE TABLE IF NOT EXISTS war_members(
              room TEXT REFERENCES war_rooms(code), actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,
              slot INTEGER NOT NULL CHECK(slot BETWEEN 0 AND 11), joined REAL NOT NULL,
              answer INTEGER CHECK(answer BETWEEN 0 AND 2), PRIMARY KEY(room,actor), UNIQUE(room,slot));
            CREATE TABLE IF NOT EXISTS founder_events(
              code TEXT PRIMARY KEY, title TEXT NOT NULL, agenda TEXT NOT NULL,
              starts REAL NOT NULL, cancelled INTEGER NOT NULL DEFAULT 0);
            """)

    def issue_pair(self,actor):
        """Called only from a guild-checked Discord interaction."""
        token=secrets.token_urlsafe(32)
        with self.tx() as db:
            self._profile(db,actor)
            now=self.clock()
            db.execute("DELETE FROM terminal_access WHERE expires<=? OR (actor=? AND kind='pair')",(now,actor))
            db.execute("INSERT INTO terminal_access VALUES(?,?,?,?)",(digest(token),actor,"pair",now+120))
        return token

    def exchange_pair(self,token):
        key=digest(token)
        session=secrets.token_urlsafe(32)
        with self.tx() as db:
            now=self.clock()
            row=db.execute("SELECT actor FROM terminal_access WHERE hash=? AND kind='pair' AND expires>?",(key,now)).fetchone()
            if not row:raise ValueError("Invalid or expired pairing code.")
            actor=row[0]
            db.execute("DELETE FROM terminal_access WHERE actor=?",(actor,))
            db.execute("INSERT INTO terminal_access VALUES(?,?,?,?)",(digest(session),actor,"session",now+1800))
        return session

    def terminal_actor(self,session):
        with self.tx() as db:
            row=db.execute("SELECT actor FROM terminal_access WHERE hash=? AND kind='session' AND expires>?",
                           (digest(session),self.clock())).fetchone()
            if not row:raise ValueError("Session expired or revoked. Pair again in Discord.")
            return row[0]

    def revoke_terminal(self,actor):
        with self.tx() as db:
            db.execute("DELETE FROM terminal_access WHERE actor=?",(actor,))

    def dna(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            rows=db.execute("SELECT mission,points FROM attempts WHERE actor=?",(actor,)).fetchall()
            result={}
            for row in rows:
                topic=TOPICS.get(row["mission"])
                if not topic:continue
                entry=result.setdefault(topic,{"initial_attempted":0,"initial_correct":0,"transfer_attempted":0,"transfer_correct":0})
                entry["initial_attempted"]+=1;entry["initial_correct"]+=int(row["points"]>0)
            for q in TRANSFER:
                r=db.execute("SELECT correct FROM transfer_attempts WHERE actor=? AND question=?",(actor,q["id"])).fetchone()
                if r:
                    entry=result.setdefault(q["topic"],{"initial_attempted":0,"initial_correct":0,"transfer_attempted":0,"transfer_correct":0})
                    entry["transfer_attempted"]+=1;entry["transfer_correct"]+=r[0]
            return result

    def atlas(self):
        """Only share-consented findings and active educational descendants, never private links."""
        with self.read_tx() as db:
            rows=db.execute("""SELECT c.id,c.claim,c.evidence,l.id lesson,l.payload
                FROM contributions c LEFT JOIN lesson_releases l ON l.contribution=c.id
                    AND l.published IS NOT NULL AND l.retired IS NULL
                WHERE c.state='qualified' AND c.consent=1 ORDER BY c.id DESC LIMIT 10""").fetchall()
            import json
            return [{"id":r["id"],"claim":r["claim"],"evidence":r["evidence"],
                     "lesson":({"id":r["lesson"],"title":json.loads(r["payload"])["title"]} if r["lesson"] else None)} for r in rows]

    def create_room(self,code,title,minutes):
        if not ROOM_CODE.fullmatch(code) or not 3<=len(title.strip())<=80 or type(minutes) is not int or not 5<=minutes<=120:
            raise ValueError("Use a short room code, title and 5–120 minute duration.")
        with self.tx() as db:
            if db.execute("SELECT 1 FROM war_rooms WHERE code=?",(code,)).fetchone():raise ValueError("Room code already exists.")
            if db.execute("SELECT COUNT(*) FROM war_rooms WHERE state='open' AND closes>?",(self.clock(),)).fetchone()[0]>=10:
                raise ValueError("Too many active rooms.")
            db.execute("INSERT INTO war_rooms VALUES(?,?,?,?,'open')",(code,title.strip(),self.clock(),self.clock()+minutes*60))

    def open_rooms(self):
        with self.read_tx() as db:
            return [dict(r) for r in db.execute("SELECT code,title,closes FROM war_rooms WHERE state='open' AND closes>? ORDER BY closes LIMIT 10",(self.clock(),))]

    @staticmethod
    def _room(db,code):
        row=db.execute("SELECT * FROM war_rooms WHERE code=?",(code,)).fetchone()
        if not row:raise ValueError("Room unavailable.")
        return row

    def _room_view(self,db,actor,code):
        room=self._room(db,code)
        m=db.execute("SELECT slot,answer FROM war_members WHERE room=? AND actor=?",(code,actor)).fetchone()
        if not m:raise ValueError("Join this room first.")
        total=db.execute("SELECT COUNT(*) n,COUNT(answer) votes FROM war_members WHERE room=?",(code,)).fetchone()
        closed=room["state"]=="closed"
        tally=None
        if closed:
            tally=[0,0,0]
            for row in db.execute("SELECT answer,COUNT(*) n FROM war_members WHERE room=? AND answer IS NOT NULL GROUP BY answer",(code,)):
                tally[row[0]]=row[1]
        role,clue=CLUES[m["slot"]%len(CLUES)]
        return {"code":code,"title":room["title"],"role":role,"clue":clue,"choices":OPTIONS,"voted":m["answer"] is not None,
                "participants":total["n"],"votes":total["votes"],"closed":closed,"expired":self.clock()>=room["closes"],
                "closes":room["closes"],"tally":tally,"debrief":("Independent sources and realistic execution assumptions make the analysis more robust." if closed else None)}

    def join_room(self,actor,code):
        with self.tx() as db:
            self._profile(db,actor)
            room=self._room(db,code)
            existing=db.execute("SELECT 1 FROM war_members WHERE room=? AND actor=?",(code,actor)).fetchone()
            if not existing:
                if room["state"]!="open" or self.clock()>=room["closes"]:raise ValueError("Room no longer accepts members.")
                used={r[0] for r in db.execute("SELECT slot FROM war_members WHERE room=?",(code,))}
                slot=next((i for i in range(12) if i not in used),None)
                if slot is None:raise ValueError("Room full.")
                db.execute("INSERT INTO war_members(room,actor,slot,joined) VALUES(?,?,?,?)",(code,actor,slot,self.clock()))
            return self._room_view(db,actor,code)

    def room_status(self,actor,code):
        with self.read_tx() as db:
            self._profile(db,actor)
            return self._room_view(db,actor,code)

    def vote_room(self,actor,code,answer):
        if type(answer) is not int or answer not in range(3):raise ValueError("Invalid choice.")
        with self.tx() as db:
            self._profile(db,actor)
            r=self._room_view(db,actor,code)
            if r["voted"]:return r
            if r["closed"] or r["expired"]:raise ValueError("Voting has closed.")
            db.execute("UPDATE war_members SET answer=? WHERE room=? AND actor=?",(answer,code,actor))
            return self._room_view(db,actor,code)

    def close_room(self,code):
        with self.tx() as db:
            room=self._room(db,code)
            if room["state"]=="closed":return False
            n,v=db.execute("SELECT COUNT(*),COUNT(answer) FROM war_members WHERE room=?",(code,)).fetchone()
            if self.clock()<room["closes"] and (n<2 or v!=n):raise ValueError("Wait for at least two members to finish or the deadline.")
            db.execute("UPDATE war_rooms SET state='closed' WHERE code=?",(code,))
            return True

    def founder_create(self,code,title,agenda,starts):
        if not ROOM_CODE.fullmatch(code) or not 3<=len(title.strip())<=80 or not 10<=len(agenda.strip())<=400 or not self.clock()<starts<=self.clock()+90*86400:
            raise ValueError("Invalid event details or time.")
        with self.tx() as db:
            if db.execute("SELECT 1 FROM founder_events WHERE code=?",(code,)).fetchone():raise ValueError("Event code already exists.")
            db.execute("INSERT INTO founder_events(code,title,agenda,starts) VALUES(?,?,?,?)",(code,title.strip(),agenda.strip(),starts))

    def founder_events(self):
        with self.read_tx() as db:
            return [dict(r) for r in db.execute("SELECT code,title,agenda,starts FROM founder_events WHERE cancelled=0 AND starts>? ORDER BY starts LIMIT 5",(self.clock(),))]

    def founder_cancel(self,code):
        with self.tx() as db:
            if not db.execute("UPDATE founder_events SET cancelled=1 WHERE code=? AND cancelled=0",(code,)).rowcount:raise ValueError("Event unavailable.")

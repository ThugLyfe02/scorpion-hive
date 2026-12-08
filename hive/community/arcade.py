"""AFTER DARK: bounded, replayable, server-authoritative arcade games.

Pure deterministic transitions plus private persistent state. No external
inference, wagering, real-world trading, timer pressure or repeat XP.
"""
import json
import random
import secrets
from collections import deque,Counter

GAMES={
 "circuit-v1":("NEURAL OVERLOAD","Repair a 3×3 reactor. Press a node to toggle it and its orthogonal neighbors. Turn every node dark."),
 "maze-v1":("PHANTOM RUN","Navigate a 5×5 archive, collect both signal cores and reach the exit within 24 moves."),
 "cipher-v1":("ZERO SIGNAL","Decode a four-digit secret using exact-position and misplaced-digit feedback. Eight attempts."),
 "orbit-v1":("VOID RUNNER","Survive 12 incoming hazard waves across three lanes. Move one lane, hold position, or spend a shield charge. Collect signal fragments."),
}
SEALS={"circuit-v1":"Reactor Architect","maze-v1":"Phantom Runner","cipher-v1":"Cipherbreaker","orbit-v1":"Void Navigator"}

def neighbors(cell,width):
    r,c=divmod(cell,width)
    return [y*width+x for y,x in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)) if 0<=y<width and 0<=x<width]

def toggle(board,cell):
    return board ^ sum(1<<x for x in [cell]+neighbors(cell,3))

def maze_distance(walls,cores):
    """Shortest route collecting both cores, then reaching exit."""
    q=deque([(0,0,0)]);seen={(0,0)}
    while q:
        pos,mask,d=q.popleft()
        if pos==24 and mask==3:return d
        for nxt in neighbors(pos,5):
            if nxt in walls:continue
            m=mask | (1<<cores.index(nxt) if nxt in cores else 0)
            if (nxt,m) not in seen:seen.add((nxt,m));q.append((nxt,m,d+1))
    return None

def initial(game,seed):
    if game not in GAMES:raise ValueError("Unknown arcade game.")
    rng=random.Random(seed)
    if game=="circuit-v1":
        board=0
        for n in rng.sample(range(9),rng.randint(3,6)):board=toggle(board,n)
        if not board:board=toggle(0,4)
        return {"board":board,"moves":0,"limit":12,"state":"active"}
    if game=="maze-v1":
        for _ in range(32):
            cells=rng.sample(range(1,24),8);walls=sorted(cells[:6]);cores=cells[6:]
            distance=maze_distance(walls,cores)
            if distance is not None and distance<=20:break
        else:walls=[6,7,8,16,17,18];cores=[4,20]
        return {"walls":walls,"cores":cores,"collected":[],"pos":0,"moves":0,"limit":24,"state":"active"}
    if game=="orbit-v1":
        # Construct a reachable safe route first, then populate hazards and
        # optional fragments. A safe solution exists without spending shields.
        lane=1;waves=[]
        for _ in range(12):
            lane=rng.choice([x for x in range(3) if abs(x-lane)<=1])
            hazards=sorted(rng.sample([x for x in range(3) if x!=lane],rng.randint(1,2)))
            fragment=rng.choice([x for x in range(3) if x not in hazards])
            waves.append({"hazards":hazards,"fragment":fragment})
        return {"waves":waves,"lane":1,"shield":2,"fragments":0,"moves":0,"limit":12,"state":"active"}
    return {"secret":"".join(rng.sample("0123456789",4)),"history":[],"moves":0,"limit":8,"state":"active"}

def cipher_feedback(secret,guess):
    exact=sum(a==b for a,b in zip(secret,guess))
    common=sum((Counter(secret)&Counter(guess)).values())
    return exact,common-exact

def transition(game,state,move):
    if state["state"]!="active":raise ValueError("This run has ended.")
    s=json.loads(json.dumps(state))
    if game=="circuit-v1":
        if type(move) is not int or move not in range(9):raise ValueError("Select a reactor node.")
        s["board"]=toggle(s["board"],move);won=s["board"]==0
    elif game=="maze-v1":
        if type(move) is not str or move not in ("N","S","E","W"):raise ValueError("Choose a direction.")
        r,c=divmod(s["pos"],5);dr,dc={"N":(-1,0),"S":(1,0),"E":(0,1),"W":(0,-1)}[move]
        r,c=r+dr,c+dc
        if not 0<=r<5 or not 0<=c<5 or r*5+c in s["walls"]:raise ValueError("That route is blocked.")
        s["pos"]=r*5+c
        if s["pos"] in s["cores"] and s["pos"] not in s["collected"]:s["collected"].append(s["pos"])
        won=s["pos"]==24 and len(s["collected"])==2
    elif game=="orbit-v1":
        if type(move) is not str or move not in ("L","H","R","S"):raise ValueError("Choose left, hold, right or shield.")
        lane=s["lane"]+({"L":-1,"H":0,"R":1,"S":0}[move])
        if not 0<=lane<3:raise ValueError("That lane is outside the field.")
        if move=="S" and not s["shield"]:raise ValueError("No shield charges remain.")
        wave=s["waves"][s["moves"]]
        if move=="S":s["shield"]-=1
        s["lane"]=lane
        if lane in wave["hazards"] and move!="S":
            s["moves"]+=1;s["state"]="lost";return s
        if lane==wave["fragment"]:s["fragments"]+=1
        won=s["moves"]+1==s["limit"]
    elif game=="cipher-v1":
        if not isinstance(move,str) or len(move)!=4 or any(c not in "0123456789" for c in move) or len(set(move))!=4:
            raise ValueError("Enter four distinct digits, including leading zero if needed.")
        if any(h["guess"]==move for h in s["history"]):raise ValueError("That guess is already in your log.")
        exact,misplaced=cipher_feedback(s["secret"],move)
        s["history"].append({"guess":move,"exact":exact,"misplaced":misplaced});won=exact==4
    else:raise ValueError("Unknown game.")
    s["moves"]+=1
    s["state"]="won" if won else "lost" if s["moves"]>=s["limit"] else "active"
    return s

def public_state(game,s):
    view={k:v for k,v in s.items() if k not in ("secret","waves")}
    if game=="orbit-v1":view["forecast"]=s["waves"][s["moves"]:s["moves"]+2] if s["state"]=="active" else []
    if game=="cipher-v1" and s["state"] in ("won","lost"):view["solution"]=s["secret"]
    if game=="circuit-v1":view["cells"]=[bool(s["board"]&(1<<n)) for n in range(9)]
    if game=="maze-v1":
        view["directions"]=[]
        r,c=divmod(s["pos"],5)
        for label,(dr,dc) in (("N",(-1,0)),("S",(1,0)),("E",(0,1)),("W",(0,-1))):
            a,b=r+dr,c+dc
            if 0<=a<5 and 0<=b<5 and a*5+b not in s["walls"]:view["directions"].append(label)
    return view

class Arcade:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS arcade_runs(
              id TEXT PRIMARY KEY,actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
              game TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 0,payload TEXT NOT NULL,
              state TEXT NOT NULL CHECK(state IN('active','won','lost','abandoned')),
              created REAL NOT NULL,finished REAL);
            CREATE UNIQUE INDEX IF NOT EXISTS arcade_active ON arcade_runs(actor,game) WHERE state='active';
            CREATE INDEX IF NOT EXISTS arcade_history ON arcade_runs(actor,game,created);
            CREATE TABLE IF NOT EXISTS arcade_records(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE,game TEXT NOT NULL,
              wins INTEGER NOT NULL,best INTEGER NOT NULL,earned REAL NOT NULL,
              PRIMARY KEY(actor,game));
            """)
    def _arcade_row(self,db,actor,run):
        self._profile(db,actor)
        if not isinstance(run,str) or len(run)!=20:raise ValueError("Invalid run.")
        r=db.execute("SELECT * FROM arcade_runs WHERE actor=? AND id=?",(actor,run)).fetchone()
        if not r:raise ValueError("Run unavailable.")
        return r
    @staticmethod
    def _arcade_view(r):
        game=r["game"];s=json.loads(r["payload"])
        return {"id":r["id"],"game":game,"title":GAMES[game][0],"instructions":GAMES[game][1],
                "revision":r["revision"],**public_state(game,s)}
    def arcade_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor);out=[]
            for game,(title,description) in GAMES.items():
                r=db.execute("SELECT * FROM arcade_records WHERE actor=? AND game=?",(actor,game)).fetchone()
                active=db.execute("SELECT id FROM arcade_runs WHERE actor=? AND game=? AND state='active'",(actor,game)).fetchone()
                out.append({"id":game,"title":title,"description":description,"active":active[0] if active else None,
                    "wins":r["wins"] if r else 0,"best":r["best"] if r else None,"best_label":"most fragments" if game=="orbit-v1" else "fewest moves","seal":SEALS[game] if r else None})
            return {"games":out,"master":all(x["seal"] for x in out)}
    def arcade_start(self,actor,game):
        if not isinstance(game,str) or game not in GAMES:raise ValueError("Unknown arcade game.")
        with self.tx() as db:
            self._profile(db,actor)
            active=db.execute("SELECT * FROM arcade_runs WHERE actor=? AND game=? AND state='active'",(actor,game)).fetchone()
            if active:return self._arcade_view(active)
            db.execute("""DELETE FROM arcade_runs WHERE actor=? AND game=? AND state<>'active' AND id NOT IN
              (SELECT id FROM arcade_runs WHERE actor=? AND game=? AND state<>'active' ORDER BY created DESC,id DESC LIMIT 19)""",(actor,game,actor,game))
            id=secrets.token_hex(10);s=initial(game,secrets.token_hex(16))
            db.execute("INSERT INTO arcade_runs(id,actor,game,payload,state,created) VALUES(?,?,?,?,'active',?)",
                (id,actor,game,json.dumps(s,separators=(",",":")),self.clock()))
            return self._arcade_view(self._arcade_row(db,actor,id))
    def arcade_status(self,actor,run):
        with self.read_tx() as db:return self._arcade_view(self._arcade_row(db,actor,run))
    def arcade_move(self,actor,run,revision,move):
        if type(revision) is not int:raise ValueError("Invalid revision.")
        with self.tx() as db:
            r=self._arcade_row(db,actor,run)
            if r["revision"]!=revision or r["state"]!="active":raise ValueError("Run changed. Refresh.")
            s=transition(r["game"],json.loads(r["payload"]),move)
            db.execute("UPDATE arcade_runs SET payload=?,revision=revision+1,state=?,finished=? WHERE id=?",
                (json.dumps(s,separators=(",",":")),s["state"],self.clock() if s["state"]!="active" else None,run))
            if s["state"]=="won":
                if r["game"]=="orbit-v1":
                    db.execute("""INSERT INTO arcade_records VALUES(?,?,1,?,?)
                        ON CONFLICT(actor,game) DO UPDATE SET wins=wins+1,best=MAX(best,excluded.best)""",
                        (actor,r["game"],s["fragments"],self.clock()))
                else:
                    db.execute("""INSERT INTO arcade_records VALUES(?,?,1,?,?)
                        ON CONFLICT(actor,game) DO UPDATE SET wins=wins+1,best=MIN(best,excluded.best)""",
                        (actor,r["game"],s["moves"],self.clock()))
            return self._arcade_view(self._arcade_row(db,actor,run))
    def arcade_abandon(self,actor,run,revision):
        with self.tx() as db:
            r=self._arcade_row(db,actor,run)
            if type(revision) is not int or r["revision"]!=revision or r["state"]!="active":raise ValueError("Run changed. Refresh.")
            s=json.loads(r["payload"]);s["state"]="abandoned"
            db.execute("UPDATE arcade_runs SET payload=?,revision=revision+1,state='abandoned',finished=? WHERE id=?",
                (json.dumps(s,separators=(",",":")),self.clock(),run))
            return self._arcade_view(self._arcade_row(db,actor,run))
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["arcade_seals"]=[SEALS[x[0]] for x in db.execute("SELECT game FROM arcade_records WHERE actor=? ORDER BY game",(actor,)) if x[0] in SEALS]
        if len(p["arcade_seals"])==len(GAMES):p["arcade_seals"].append("AFTER DARK // Grand Architect")
        return p

"""Persist only recent consented position, never combat or reward claims."""
import math
import re
class CampusCheckpoint:
    def __init__(self,store):
        self.store=store
        with store.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS campus_checkpoints(
              actor TEXT PRIMARY KEY REFERENCES profiles(actor) ON DELETE CASCADE,
              code TEXT NOT NULL, slot INTEGER NOT NULL, x REAL NOT NULL,y REAL NOT NULL,
              suit TEXT NOT NULL,binding TEXT NOT NULL,expires REAL NOT NULL,
              UNIQUE(code,slot))""")
    def save(self,rows):
        if len(rows)>16:raise ValueError("Campus bound exceeded")
        with self.store.tx() as db:
            now=self.store.clock()
            db.execute("DELETE FROM campus_checkpoints")
            for actor,code,slot,x,y,suit,binding,ttl in rows:
                if not re.fullmatch(r"[0-9a-f]{16}",code) or not re.fullmatch(r"[0-9a-f]{64}",binding) or not 0<=slot<4 or not all(math.isfinite(v) for v in (x,y,ttl)) or not 36<=x<=924 or not 36<=y<=604 or not 0<ttl<=20:continue
                db.execute("""INSERT INTO campus_checkpoints SELECT ?,?,?,?,?,?,?,?
                    WHERE EXISTS(SELECT 1 FROM terminal_access WHERE actor=? AND hash=? AND kind='session' AND expires>?)""",
                    (actor,code,slot,x,y,suit,binding,now+ttl,actor,binding,now))
    def load(self):
        with self.store.tx() as db:
            now=self.store.clock()
            db.execute("DELETE FROM campus_checkpoints WHERE expires<=?",(now,))
            rows=db.execute("""SELECT c.*,c.expires-? AS remaining FROM campus_checkpoints c
              JOIN terminal_access t ON t.hash=c.binding AND t.actor=c.actor
              WHERE t.kind='session' AND t.expires>? ORDER BY c.code,c.slot LIMIT 16""",(now,now)).fetchall()
            return [dict(r) for r in rows]
    def remove(self,actor,binding):
        with self.store.tx() as db:
            db.execute("DELETE FROM campus_checkpoints WHERE actor=? AND binding=?",(actor,binding))

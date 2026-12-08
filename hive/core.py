"""Local, single-node durable mission inbox. No execution or tool authority."""
import sqlite3
import time
from contextlib import closing
from pathlib import Path

class Inbox:
    def __init__(self, path: Path, limit: int = 20):
        if limit < 1:
            raise ValueError("positive limit required")
        self.path, self.limit = path, limit
        with closing(self.connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS missions (
                id TEXT PRIMARY KEY, actor TEXT NOT NULL, objective TEXT NOT NULL,
                created REAL NOT NULL, state TEXT NOT NULL CHECK(state IN ('proposed','cancelled'))
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS control (
                id INTEGER PRIMARY KEY CHECK(id=1), paused INTEGER NOT NULL
            )""")
            db.execute("INSERT OR IGNORE INTO control VALUES (1,0)")

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def propose(self, event: str, actor: str, objective: str):
        objective = objective.strip()
        if not objective or len(objective) > 1000:
            raise ValueError("objective must contain 1–1000 characters")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT actor,objective,state FROM missions WHERE id=?", (event,)).fetchone()
            if existing:
                if existing[:2] != (actor, objective):
                    raise ValueError("event identity collision")
                return existing[2]
            if db.execute("SELECT paused FROM control WHERE id=1").fetchone()[0]:
                raise ValueError("mission intake paused")
            if db.execute("SELECT COUNT(*) FROM missions WHERE state='proposed'").fetchone()[0] >= self.limit:
                raise ValueError("mission queue full")
            db.execute("INSERT INTO missions VALUES (?,?,?,?,'proposed')", (event,actor,objective,time.time()))
            return "proposed"

    def pause(self):
        with closing(self.connect()) as db, db:
            db.execute("UPDATE control SET paused=1 WHERE id=1")

    def cancel(self, event: str, actor: str):
        with closing(self.connect()) as db, db:
            return db.execute("UPDATE missions SET state='cancelled' WHERE id=? AND actor=? AND state='proposed'", (event,actor)).rowcount == 1

    def status(self):
        with closing(self.connect()) as db:
            paused = bool(db.execute("SELECT paused FROM control WHERE id=1").fetchone()[0])
            count = db.execute("SELECT COUNT(*) FROM missions WHERE state='proposed'").fetchone()[0]
            return {"paused":paused,"proposed":count,"limit":self.limit}

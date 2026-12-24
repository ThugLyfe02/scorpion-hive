"""Transactional opt-in community state. Independent of operator mission storage."""
import threading
import sqlite3
import os
from .admission import for_path
import time
import re
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from .catalog import DIVISIONS, MISSIONS, BY_ID

class Community:
    def __init__(self, path: Path, clock=time.time):
        self._connections = threading.local()
        self.admission = for_path(path)
        self.adaptive = os.getenv('HIVE_WRITE_ADMISSION','baseline') == 'adaptive'
        self.path, self.clock = path, clock
        # Persistent journal mode; all state lives on the local persistent volume.
        db=sqlite3.connect(self.path,timeout=5)
        try: db.execute("PRAGMA journal_mode=WAL")
        finally: db.close()
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS profiles(
                actor TEXT PRIMARY KEY, division TEXT NOT NULL,
                enrolled REAL NOT NULL, public INTEGER NOT NULL DEFAULT 0,
                campaign TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS attempts(
                actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
                mission TEXT NOT NULL, answer INTEGER NOT NULL,
                points INTEGER NOT NULL CHECK(points>=0), occurred REAL NOT NULL,
                PRIMARY KEY(actor,mission)
            );
            CREATE TABLE IF NOT EXISTS questions(
                id TEXT PRIMARY KEY, prompt TEXT NOT NULL, source TEXT NOT NULL,
                closes REAL NOT NULL, outcome INTEGER CHECK(outcome IN(0,1)),
                resolved REAL, evidence TEXT
            );
            CREATE TABLE IF NOT EXISTS forecasts(
                actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
                question TEXT NOT NULL REFERENCES questions(id),
                probability INTEGER NOT NULL CHECK(probability BETWEEN 0 AND 100),
                occurred REAL NOT NULL, PRIMARY KEY(actor,question)
            );
            CREATE TABLE IF NOT EXISTS feedback(
                id INTEGER PRIMARY KEY, actor TEXT NOT NULL REFERENCES profiles(actor) ON DELETE CASCADE,
                category TEXT NOT NULL, body TEXT NOT NULL, occurred REAL NOT NULL,
                reviewed INTEGER NOT NULL DEFAULT 0 CHECK(reviewed IN(0,1))
            );
            CREATE INDEX IF NOT EXISTS attempts_occurred ON attempts(occurred);
            CREATE INDEX IF NOT EXISTS forecasts_occurred ON forecasts(occurred);
            CREATE INDEX IF NOT EXISTS feedback_actor_time ON feedback(actor,occurred);
            CREATE TABLE IF NOT EXISTS genesis_roster(
                actor TEXT PRIMARY KEY, ordinal INTEGER NOT NULL UNIQUE CHECK(ordinal BETWEEN 1 AND 100)
            );
            """)

    def _lease(self, kind, timeout):
        if not self.adaptive:
            return sqlite3.connect(self.path, timeout=timeout)
        cached = vars(self._connections).pop(kind, None)
        if cached is not None:
            pid, db = cached
            if pid == os.getpid():
                return db
            db.close()
        return sqlite3.connect(self.path, timeout=timeout)

    def _release(self, kind, db, clean):
        if not clean or not self.adaptive or hasattr(self._connections, kind):
            db.close()
        else:
            setattr(self._connections, kind, (os.getpid(), db))

    def close_thread(self):
        """Release idle handles on the calling worker before rotating the database."""
        cache = vars(self._connections)
        while cache:
            cache.popitem()[1][1].close()

    @contextmanager
    def tx(self):
        if not self.adaptive:
            with self._write(5) as db:
                yield db
            return
        with self.admission.slot() as remaining:
            with self._write(remaining) as db:
                yield db

    @contextmanager
    def _write(self, remaining):
        db = self._lease('writer', remaining)
        clean = False
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            if self.adaptive:
                db.execute(f"PRAGMA busy_timeout={int(remaining * 1000)}")
            started = time.monotonic()
            try:
                db.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError:
                if self.adaptive:
                    self.admission.observe(0, busy=True)
                raise
            if self.adaptive:
                self.admission.observe(time.monotonic()-started)
            yield db
            db.commit()
            clean = True
        except BaseException:
            db.rollback()
            raise
        finally:
            self._release('writer', db, clean)

    @contextmanager
    def read_tx(self):
        """Snapshot read without acquiring SQLite's single writer reservation."""
        db = self._lease('reader', 5)
        clean = False
        db.row_factory=sqlite3.Row
        try:
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN")
            yield db
            db.commit()
            clean = True
        except BaseException:
            db.rollback()
            raise
        finally:
            self._release('reader', db, clean)

    @staticmethod
    def _profile(db, actor):
        row = db.execute("SELECT * FROM profiles WHERE actor=?", (actor,)).fetchone()
        if not row:
            raise ValueError("Initialize your optional profile first.")
        return row

    def enroll(self, actor, division, campaign="direct"):
        if division not in DIVISIONS:
            raise ValueError("Unknown division.")
        if not re.fullmatch(r"[a-z0-9_-]{1,32}", campaign):
            raise ValueError("Use a short campaign code, not personal information.")
        with self.tx() as db:
            db.execute("INSERT OR IGNORE INTO profiles(actor,division,enrolled,campaign) VALUES(?,?,?,?)",
                       (actor,division,self.clock(),campaign))
            return self._passport(db,actor)

    def change_division(self, actor, division):
        if division not in DIVISIONS:
            raise ValueError("Unknown division.")
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("UPDATE profiles SET division=? WHERE actor=?", (division,actor))

    def visibility(self, actor, public):
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("UPDATE profiles SET public=? WHERE actor=?", (int(bool(public)),actor))

    def erase(self, actor):
        with self.tx() as db:
            db.execute("DELETE FROM genesis_roster WHERE actor=?", (actor,))
            changed=db.execute("DELETE FROM profiles WHERE actor=?", (actor,)).rowcount == 1
            self._after_erase(db,actor)
            return changed

    def _after_erase(self,db,actor):
        """Additive subclass cleanup shares the profile erasure transaction."""
        pass

    def assign_genesis(self, actor, ordinal):
        """Operator-only caller; ordinal from a verified roster, not enrollment order."""
        if type(ordinal) is not int or not 1 <= ordinal <= 100:
            raise ValueError("Genesis ordinal must be 1–100.")
        with self.tx() as db:
            self._profile(db,actor)
            existing = db.execute("SELECT ordinal FROM genesis_roster WHERE actor=?", (actor,)).fetchone()
            if existing and existing[0] == ordinal:
                return
            if existing or db.execute("SELECT 1 FROM genesis_roster WHERE ordinal=?", (ordinal,)).fetchone():
                raise ValueError("Genesis assignment conflicts with the verified roster.")
            db.execute("INSERT INTO genesis_roster VALUES(?,?)", (actor,ordinal))

    def next_mission(self, actor):
        with self.tx() as db:
            p = self._profile(db,actor)
            done = {r[0] for r in db.execute("SELECT mission FROM attempts WHERE actor=?", (actor,))}
            available = [m for m in MISSIONS if m.id not in done]
            return next((m for m in available if m.division == p["division"]), available[0] if available else None)

    def submit(self, actor, mission, answer):
        m = BY_ID.get(mission)
        if not m or type(answer) is not int or not 0 <= answer <= 2:
            raise ValueError("Unknown mission or answer.")
        with self.tx() as db:
            self._profile(db,actor)
            old = db.execute("SELECT answer,points FROM attempts WHERE actor=? AND mission=?", (actor,mission)).fetchone()
            if old:
                return {"correct":old["answer"] == m.answer,"points":old["points"],"new":False,"explanation":m.explanation}
            points = m.points if answer == m.answer else 0
            db.execute("INSERT INTO attempts VALUES(?,?,?,?,?)", (actor,mission,answer,points,self.clock()))
            return {"correct":answer == m.answer,"points":points,"new":True,"explanation":m.explanation}

    def _passport(self, db, actor):
        p = self._profile(db,actor)
        attempts = db.execute("SELECT mission,points FROM attempts WHERE actor=?", (actor,)).fetchall()
        points = sum(r["points"] for r in attempts)
        correct = {r["mission"] for r in attempts if r["points"] > 0}
        badges = []
        if attempts: badges.append("First contact")
        if "risk-001-v1" in correct: badges.append("Risk Sentinel")
        if "arena-001-v1" in correct: badges.append("Agent Challenger (scripted)")
        if {"chronos-001-v1","chronos-002-v1"} <= correct: badges.append("Timekeeper")
        if len(correct) >= 5: badges.append("Polymath")
        rank = "INITIATE" if points < 200 else "OPERATIVE" if points < 500 else "ANALYST"
        ordinal = db.execute("SELECT ordinal FROM genesis_roster WHERE actor=?", (actor,)).fetchone()
        return {"division":p["division"],"points":points,"completed":len(attempts),
                "rank":rank,"badges":badges,"public":bool(p["public"]),"genesis":ordinal[0] if ordinal else None}

    def passport(self, actor):
        with self.read_tx() as db:
            return self._passport(db,actor)

    def leaderboard(self):
        with self.read_tx() as db:
            return [dict(r) for r in db.execute("""SELECT p.actor,COALESCE(SUM(a.points),0) AS points
                FROM profiles p LEFT JOIN attempts a ON a.actor=p.actor WHERE p.public=1
                GROUP BY p.actor ORDER BY points DESC,p.actor LIMIT 10""")]

    @staticmethod
    def _url(value):
        if len(value)>500 or any(c.isspace() for c in value):
            raise ValueError("Invalid evidence URL.")
        try:
            url = urlsplit(value)
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                raise ValueError("Provide an HTTPS evidence URL.")
        except ValueError:
            raise ValueError("Provide an HTTPS evidence URL.") from None
        return value

    def create_question(self, question, prompt, source, closes):
        if not re.fullmatch(r"[a-z0-9_-]{1,32}",question) or not 1 <= len(prompt.strip()) <= 400:
            raise ValueError("Invalid question ID or prompt.")
        if not self.clock() < closes <= self.clock()+90*86400:
            raise ValueError("Closing time must be within 90 days.")
        self._url(source)
        with self.tx() as db:
            if db.execute("SELECT 1 FROM questions WHERE id=?", (question,)).fetchone():
                raise ValueError("Question ID already exists.")
            db.execute("INSERT INTO questions(id,prompt,source,closes) VALUES(?,?,?,?)",(question,prompt,source,closes))

    def open_questions(self):
        with self.read_tx() as db:
            return [dict(r) for r in db.execute("SELECT id,prompt,source,closes FROM questions WHERE outcome IS NULL AND closes>? ORDER BY closes LIMIT 5",(self.clock(),))]

    def forecast(self,actor,question,probability):
        if type(probability) is not int or not 0 <= probability <= 100:
            raise ValueError("Probability must be an integer from 0 to 100.")
        with self.tx() as db:
            self._profile(db,actor)
            q = db.execute("SELECT closes,outcome FROM questions WHERE id=?",(question,)).fetchone()
            if not q or q["outcome"] is not None or self.clock() >= q["closes"]:
                raise ValueError("Question is not open.")
            old = db.execute("SELECT probability FROM forecasts WHERE actor=? AND question=?",(actor,question)).fetchone()
            if old:
                if old[0]!=probability: raise ValueError("Your first forecast is locked.")
                return False
            db.execute("INSERT INTO forecasts VALUES(?,?,?,?)",(actor,question,probability,self.clock()))
            return True

    def resolve(self,question,outcome,evidence):
        if type(outcome) is not int or outcome not in (0,1):
            raise ValueError("Outcome must be 0 or 1.")
        self._url(evidence)
        with self.tx() as db:
            q = db.execute("SELECT closes,outcome,evidence FROM questions WHERE id=?",(question,)).fetchone()
            if not q or self.clock()<q["closes"]: raise ValueError("Question has not closed.")
            if q["outcome"] is not None:
                if q["outcome"]==outcome and q["evidence"]==evidence: return False
                raise ValueError("Resolution is immutable.")
            db.execute("UPDATE questions SET outcome=?,resolved=?,evidence=? WHERE id=?",(outcome,self.clock(),evidence,question))
            return True

    def calibration(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            rows=db.execute("""SELECT f.probability,q.outcome FROM forecasts f JOIN questions q ON q.id=f.question
                WHERE f.actor=? AND q.outcome IS NOT NULL""",(actor,)).fetchall()
            return {"resolved":len(rows),"brier":sum((r[0]/100-r[1])**2 for r in rows)/len(rows) if rows else None}

    def analytics(self):
        """Opt-in profile funnel, not Discord membership or verified invite attribution."""
        now=self.clock()
        with self.read_tx() as db:
            n=db.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
            activated=db.execute("SELECT COUNT(DISTINCT actor) FROM attempts").fetchone()[0]
            weekly=db.execute("""SELECT COUNT(*) FROM (SELECT actor FROM attempts WHERE occurred>=?
                UNION SELECT actor FROM forecasts WHERE occurred>=?)""",(now-7*86400,now-7*86400)).fetchone()[0]
            campaigns=[dict(r) for r in db.execute("""SELECT campaign,COUNT(*) AS enrolled FROM profiles
                GROUP BY campaign ORDER BY enrolled DESC,campaign LIMIT 10""")]
            cohorts={}
            for day in (7,30):
                eligible=db.execute("SELECT COUNT(*) FROM profiles WHERE enrolled<=?",(now-day*86400-86400,)).fetchone()[0]
                retained=db.execute("""SELECT COUNT(*) FROM profiles p WHERE p.enrolled<=? AND (
                    EXISTS(SELECT 1 FROM attempts a WHERE a.actor=p.actor AND a.occurred>=p.enrolled+? AND a.occurred<p.enrolled+?)
                    OR EXISTS(SELECT 1 FROM forecasts f WHERE f.actor=p.actor AND f.occurred>=p.enrolled+? AND f.occurred<p.enrolled+?))""",
                    (now-(day+1)*86400,day*86400,(day+1)*86400,day*86400,(day+1)*86400)).fetchone()[0]
                cohorts[day]={"eligible":eligible,"retained":retained}
            return {"enrolled":n,"activated":activated,"weekly_contributors":weekly,"campaigns":campaigns,"cohorts":cohorts}

    def community_progress(self):
        """Lifetime cooperative milestones; no countdown, individual rankings or reward scarcity."""
        with self.read_tx() as db:
            contributors=db.execute("SELECT COUNT(DISTINCT actor) FROM attempts").fetchone()[0]
            completed=db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            covered=db.execute("SELECT COUNT(DISTINCT mission) FROM attempts WHERE points>0").fetchone()[0]
            return {"contributors":contributors,"completed":completed,"covered":covered,
                    "catalog_size":len(MISSIONS),"goal":20}

    def debrief(self,actor):
        with self.read_tx() as db:
            p=self._passport(db,actor)
            attempted={r[0] for r in db.execute("SELECT mission FROM attempts WHERE actor=?",(actor,))}
            remaining=[m for m in MISSIONS if m.id not in attempted]
            recommended=next((m for m in remaining if m.division==p["division"]),remaining[0] if remaining else None)
            rows=db.execute("""SELECT f.probability,q.outcome FROM forecasts f JOIN questions q ON q.id=f.question
                WHERE f.actor=? AND q.outcome IS NOT NULL""",(actor,)).fetchall()
            return {"passport":p,"remaining":len(remaining),"recommendation":recommended.title if recommended else None,
                "resolved":len(rows),"brier":sum((r[0]/100-r[1])**2 for r in rows)/len(rows) if rows else None}

    def feedback(self,actor,category,body):
        if category not in ("mission","usability","feature","other"):
            raise ValueError("Unknown feedback category.")
        body=body.strip()
        if not 10<=len(body)<=600:
            raise ValueError("Feedback must contain 10–600 characters.")
        with self.tx() as db:
            self._profile(db,actor)
            now=self.clock()
            if db.execute("SELECT COUNT(*) FROM feedback WHERE actor=? AND occurred>?",(actor,now-86400)).fetchone()[0]>=2:
                raise ValueError("Two feedback submissions per 24 hours; try again later.")
            if db.execute("SELECT COUNT(*) FROM feedback WHERE reviewed=0").fetchone()[0]>=200:
                raise ValueError("Feedback inbox full; contact a moderator.")
            return db.execute("INSERT INTO feedback(actor,category,body,occurred) VALUES(?,?,?,?)",
                (actor,category,body,now)).lastrowid

    def feedback_queue(self):
        with self.read_tx() as db:
            return [dict(r) for r in db.execute("SELECT id,category,body FROM feedback WHERE reviewed=0 ORDER BY id LIMIT 5")]

    def acknowledge_feedback(self,feedback_id):
        with self.tx() as db:
            return db.execute("UPDATE feedback SET reviewed=1 WHERE id=? AND reviewed=0",(feedback_id,)).rowcount==1

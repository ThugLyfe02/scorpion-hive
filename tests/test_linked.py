import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hive.community.linked import Linked

class LinkedTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.now=1000000
        self.s=Linked(self.path,lambda:self.now)
        for actor in ("a","b","c"):self.s.enroll(actor,"initiate")
    def test_pair_single_use_and_revocation(self):
        code=self.s.issue_pair("a")
        def exchange(_):
            try:return self.s.exchange_pair(code)
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=6) as p:tokens=[t for t in p.map(exchange,range(10)) if t]
        self.assertEqual(len(tokens),1)
        self.assertEqual(self.s.terminal_actor(tokens[0]),"a")
        with self.s.tx() as db:self.assertNotIn(tokens[0],str([tuple(r) for r in db.execute("SELECT * FROM terminal_access")]))
        self.s.erase("a")
        with self.assertRaises(ValueError):self.s.terminal_actor(tokens[0])
    def test_expiry(self):
        code=self.s.issue_pair("a");self.now+=120
        with self.assertRaises(ValueError):self.s.exchange_pair(code)
        token=self.s.exchange_pair(self.s.issue_pair("a"));self.now+=1800
        with self.assertRaises(ValueError):self.s.terminal_actor(token)
    def test_room(self):
        self.s.create_room("room-1","Liquidity fracture",10)
        a=self.s.join_room("a","room-1");b=self.s.join_room("b","room-1")
        self.assertNotEqual(a["clue"],b["clue"])
        with self.assertRaises(ValueError):self.s.room_status("c","room-1")
        self.s.vote_room("a","room-1",1)
        self.assertIsNone(self.s.room_status("b","room-1")["tally"])
        with self.assertRaises(ValueError):self.s.close_room("room-1")
        self.s.vote_room("b","room-1",0)
        self.s.vote_room("b","room-1",1)
        self.s.close_room("room-1")
        self.assertEqual(Linked(self.path).room_status("a","room-1")["tally"],[1,1,0])
        with self.assertRaises(ValueError):self.s.join_room("c","room-1")
    def test_dna(self):
        self.s.submit("a","risk-001-v1",1)
        self.s.transfer_answer("a","transfer-risk-v1",1)
        self.assertEqual(self.s.dna("a")["risk"]["transfer_correct"],1)
        self.assertEqual(self.s.dna("b"),{})
    def test_events(self):
        self.s.founder_create("table-1","Research table","Explore a reproducible research question.",self.now+300)
        self.assertEqual(len(self.s.founder_events()),1)
        self.s.founder_cancel("table-1")
        self.assertEqual(self.s.founder_events(),[])

import json
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research

class RelayTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.s=Research(self.path)
        for a in ("a","b","c"):self.s.enroll(a,"initiate")
        # Isolate relay contract from the separately tested full Odyssey journey.
        with self.s.tx() as db:
            for a in ("a","b","c"):db.execute("INSERT INTO odyssey_seals VALUES(?,?,?)",(a,"odyssey-v1",1))
    def test_three_rounds_and_private_fragments(self):
        s=self.s;code=s.relay_create("a")["code"]
        s.relay_join("b",code)
        with self.assertRaises(ValueError):s.relay_join("c",code)
        for n in range(3):
            a=s.relay_status("a",code);b=s.relay_status("b",code)
            self.assertNotEqual(a["private_clue"],b["private_clue"]);self.assertEqual(a["shared"],[])
            self.assertNotIn("answer",a);self.assertNotIn("solution",a)
            with self.assertRaises(ValueError):s.relay_answer("a",code,n,"1")
            s.relay_reveal("a",code,n)
            self.assertEqual(len(s.relay_status("b",code)["shared"]),1)
            s.relay_reveal("b",code,n)
            with s.read_tx() as db:p=json.loads(db.execute("SELECT payload FROM relay_rounds WHERE code=? AND stage=?",(code,n)).fetchone()[0])
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda actor:s.relay_answer(actor,code,n,p["answer"]),("a","b")))
            with self.assertRaises(ValueError):s.relay_answer("a",code,n,p["answer"])
        r=Research(self.path).relay_status("a",code)
        self.assertEqual((r["state"],r["supported"]),("complete",3))
        self.assertTrue(s.passport("a")["relay_seal"]);self.assertTrue(s.passport("b")["relay_seal"])
        self.assertFalse(s.passport("c")["relay_seal"])
    def test_erasure_and_disagreement(self):
        s=self.s;code=s.relay_create("a")["code"];s.relay_join("b",code)
        for a in ("a","b"):s.relay_reveal(a,code,0)
        s.relay_answer("a",code,0,"0/1");r=s.relay_answer("b",code,0,"1/1")
        self.assertFalse(r["history"][0]["supported"])
        s.erase("b");self.assertEqual(s.relay_status("a",code)["state"],"closed")
        with self.assertRaises(ValueError):s.relay_status("b",code)
        self.assertFalse(s.passport("a")["relay_seal"])

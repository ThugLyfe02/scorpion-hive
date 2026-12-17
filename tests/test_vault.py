import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.vault import DOSSIERS

class VaultTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.s=Research(self.path)
        for a in ("a","b","c"):self.s.enroll(a,"initiate")
    def complete(self,actor,dossier="echo-v1"):
        s=self.s;s.vault_open(actor,dossier)
        for n in range(4):s.vault_inspect(actor,dossier,n)
        return s.vault_answer(actor,dossier,DOSSIERS[dossier].answer)
    def test_investigation_privacy_and_replay(self):
        s=self.s;r=s.vault_open("a","echo-v1")
        self.assertIsNone(r["choices"]);self.assertTrue(all(x["text"] is None for x in r["exhibits"]))
        with self.assertRaises(ValueError):s.vault_answer("a","echo-v1",1)
        with self.assertRaises(ValueError):s.vault_inspect("b","echo-v1",0)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda n:s.vault_inspect("a","echo-v1",n),range(4)))
        r=s.vault_open("a","echo-v1")
        self.assertEqual(r["inspected"],4);self.assertNotIn("answer",r)
        self.assertTrue(s.vault_answer("a","echo-v1",1)["correct"])
        self.assertTrue(s.vault_answer("a","echo-v1",0)["correct"])
        self.assertEqual(s.passport("a")["vault_seals"],["Echo Cartographer"])
        self.assertEqual(s.passport("a")["points"],0)
        self.assertEqual(Research(self.path).passport("a")["vault_seals"],["Echo Cartographer"])
    def test_distinct_contributors_and_permanent_lore(self):
        self.complete("a");self.complete("a","mirage-v1")
        self.assertEqual(self.s.constellation("b")["contributors"],1)
        self.complete("b");self.complete("c")
        self.assertTrue(self.s.constellation("a")["nodes"][1]["unlocked"])
        self.s.erase("b")
        r=self.s.constellation("a")
        self.assertEqual(r["contributors"],2)
        self.assertTrue(r["nodes"][1]["unlocked"])
        with self.assertRaises(ValueError):self.s.vault_hub("b")
    def test_crew_contributes_to_same_constellation(self):
        s=self.s;code=s.expedition_create("a","fracture-v1")["code"]
        s.expedition_join("b",code);s.expedition_start("a",code)
        for n,answer in enumerate((1,0,2)):
            for a in ("a","b"):s.expedition_reveal(a,code,n);s.expedition_vote(a,code,n,answer)
        self.assertEqual(s.constellation("a")["contributors"],2)
        self.complete("a");self.assertEqual(s.constellation("a")["contributors"],2)

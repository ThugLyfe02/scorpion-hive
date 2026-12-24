import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.puzzle_qualification import qualify

class QualificationTest(unittest.TestCase):
    def test_independent_reference(self):
        r=qualify(64)
        self.assertEqual(r["total"],576)
        self.assertTrue(r["passed"],r["failures"])
        self.assertEqual(r["total"],r["correct"])
        self.assertTrue(all(x["distinct_prompts"]>1 for x in r["families"]))

    def test_additive_schema_upgrade_preserves_existing_records(self):
        # Model the pre-XII database by removing only the new empty tables
        # after writing representative XI records. No claim of full historical replay.
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";s=Research(path)
            s.enroll("a","initiate")
            s.submit("a","risk-001-v1",1)
            s.vault_open("a","echo-v1")
            for i in range(4):s.vault_inspect("a","echo-v1",i)
            s.vault_answer("a","echo-v1",1)
            s.tribunal_open("a","echo-v1")
            for n,c in enumerate((0,1,2)):s.tribunal_choose("a","echo-v1",n,c)
            before=s.passport("a")
            with s.tx() as db:
                for name in ("relay_moves","relay_rounds","relay_members","relay_rooms","relay_seals","odyssey_recovery","odyssey_puzzles","odyssey_checkpoints","odyssey_seals"):
                    db.execute("DROP TABLE "+name)
            upgraded=Research(path)
            self.assertEqual(upgraded.passport("a"),before)
            self.assertTrue(upgraded.odyssey("a")["chapters"][0]["ready"])
            self.assertEqual(upgraded.odyssey_claim("a","first-contact")["claimed"],1)
            with upgraded.read_tx() as db:self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])

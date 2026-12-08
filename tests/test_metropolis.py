import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research

class MetropolisTest(unittest.TestCase):
    def test_verified_progress_and_revocation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";s=Research(path)
            for a in ("a","b","c"):s.enroll(a,"initiate")
            with self.assertRaises(ValueError):s.metropolis_support("a","convergence")
            with self.assertRaises(ValueError):s.record_convergence(("a","a"))
            s.record_convergence(("a","b"));s.record_convergence(("a","b"))
            self.assertTrue(s.passport("a")["genesis_convergence"])
            self.assertFalse(s.passport("c")["genesis_convergence"])
            s.metropolis_support("a","convergence");s.metropolis_support("a","convergence")
            r=s.metropolis_support("b","convergence")
            self.assertEqual(r["unlocked"],1)
            s=Research(path)
            self.assertEqual(s.metropolis("c")["unlocked"],1)
            s.metropolis_withdraw("b","convergence");self.assertEqual(s.metropolis("a")["unlocked"],0)
            s.metropolis_support("b","convergence");s.erase("b")
            self.assertEqual(s.metropolis("a")["unlocked"],0)
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM genesis_convergence").fetchone()[0],1)

    def test_completion_transaction_checks_exact_session_and_policy(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db")
            for a in ("a","b"):s.enroll(a,"initiate")
            keys=[hashlib.sha256(s.exchange_pair(s.issue_pair(a)).encode()).hexdigest() for a in ("a","b")]
            s.revoke_terminal("b")
            with self.assertRaises(ValueError):s.record_convergence(("a","b"),keys)
            self.assertFalse(s.passport("a")["genesis_convergence"])
            keys[1]=hashlib.sha256(s.exchange_pair(s.issue_pair("b")).encode()).hexdigest()
            s.campus_control("1",{"1","2"},"pause",0)
            with self.assertRaises(ValueError):s.record_convergence(("a","b"),keys)
            s.campus_control("1",{"1","2"},"stage",1);s.campus_control("2",{"1","2"},"approve",2)
            s.record_convergence(("a","b"),keys)
            self.assertTrue(s.passport("b")["genesis_convergence"])

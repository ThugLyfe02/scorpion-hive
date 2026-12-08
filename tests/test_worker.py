import os
import unittest
from unittest.mock import patch
from hive.research_worker import run_isolated
from hive.arena import tournament
from hive.stress import stress_report

class WorkerTest(unittest.TestCase):
    def test_fixed_child_matches_parent(self):
        self.assertEqual(run_isolated()["candidate_policy"],list(tournament()["candidate_policy"]))
        self.assertEqual(run_isolated("stress")["candidate"],stress_report()["candidate"])
    def test_unknown_suite_and_deadline(self):
        for args in (("arbitrary",12),("arena",0),("arena",31)):
            with self.assertRaises(ValueError):run_isolated(*args)
    def test_no_secret_environment_and_timeout(self):
        import subprocess
        with patch.dict(os.environ,{"DISCORD_BOT_TOKEN":"never-pass","XAI_API_KEY":"never-pass"}):
            with patch("hive.research_worker.subprocess.run",side_effect=subprocess.TimeoutExpired("fixed",1)) as call:
                with self.assertRaisesRegex(ValueError,"deadline"):run_isolated("arena",1)
                env=call.call_args.kwargs["env"]
                self.assertNotIn("DISCORD_BOT_TOKEN",env);self.assertNotIn("XAI_API_KEY",env)
                self.assertTrue(call.call_args.kwargs["close_fds"])
    def test_stress_dissent_blocks_perfect_arena(self):
        r=stress_report()
        self.assertGreater(r["candidate"]["critical"],0)
        self.assertFalse(r["eligible_for_review"])
        self.assertFalse(r["promotion"])

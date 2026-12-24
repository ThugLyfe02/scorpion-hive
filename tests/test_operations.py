import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.research import Research
from hive.operations import Operations,qualification,PATHS
from hive.operations_ui import register_operations
from hive.diagnostics import run_contracts

SHA="a"*40
def fixture(path):
    repo={"full_name":"ThugLyfe02/scorpion-hive"}
    if path=="pulls/1":return {"state":"open","number":1,"head":{"sha":SHA,"ref":"genesis/control-plane","repo":repo},"base":{"repo":repo}}
    event="pull_request" if "event=pull_request" in path else "push"
    return {"total_count":3,"workflow_runs":[{"name":name,"path":p,"head_sha":SHA,"event":event,
        "head_repository":repo,"pull_requests":[{"number":1,"head":{"sha":SHA}}] if event=="pull_request" else [],
        "status":"completed","conclusion":"success","id":i+(3 if event=="pull_request" else 0),"run_number":1,"run_attempt":1}
        for i,(name,p) in enumerate(PATHS.items(),1)]}

class OperationsTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Research(Path(d.name)/"community.sqlite3")
        self.o=Operations(self.s,{1,2})
    def test_two_person_review(self):
        with self.assertRaises(ValueError):self.o.stage("3",SHA,fixture)
        digest=self.o.stage("1",SHA,fixture)
        with self.assertRaises(ValueError):self.o.approve("1",SHA,digest,fixture)
        with self.assertRaises(ValueError):self.o.approve("2",SHA,"0"*64,fixture)
        self.assertFalse(self.o.approve("2",SHA,digest,fixture)["deployment"])
        self.o.revoke("1",SHA)
        self.assertEqual(self.o.releases("2")[0]["state"],"revoked")
        with self.assertRaises(ValueError):self.o.approve("2",SHA,digest,fixture)
    def test_latest_failed_rerun_and_stale_head(self):
        def changed(path):
            data=fixture(path)
            if "workflow_runs" in data:
                data["workflow_runs"].append({**data["workflow_runs"][0],"run_attempt":2,"conclusion":"failure"})
                data["total_count"]+=1
            return data
        with self.assertRaises(ValueError):qualification(SHA,changed)
        with self.assertRaises(ValueError):qualification("b"*40,fixture)
    def test_evidence_changes_after_stage(self):
        digest=self.o.stage("1",SHA,fixture)
        def changed(path):
            data=fixture(path)
            if "workflow_runs" in data:data["workflow_runs"][0]["run_attempt"]=2
            return data
        with self.assertRaises(ValueError):self.o.approve("2",SHA,digest,changed)
    def test_all_six_and_pr_identity_required(self):
        q=qualification(SHA,fixture)
        self.assertEqual(sum(len(r) for r in q["runs"].values()),6)
        def no_pr(path):
            d=fixture(path)
            if "event=pull_request" in path:d["workflow_runs"][0]["pull_requests"]=[{"number":99,"head":{"sha":SHA}}]
            return d
        with self.assertRaises(ValueError):qualification(SHA,no_pr)
        def fork(path):
            d=fixture(path)
            if path=="pulls/1":d["head"]["repo"]={"full_name":"other/scorpion-hive"}
            return d
        with self.assertRaises(ValueError):qualification(SHA,fork)
        def pending(path):
            d=fixture(path)
            if "event=pull_request" in path:d["workflow_runs"][0]["status"]="in_progress"
            return d
        with self.assertRaises(ValueError):qualification(SHA,pending)
        seen=[0]
        def race(path):
            d=fixture(path)
            if path=="pulls/1":
                seen[0]+=1
                if seen[0]>1:d["head"]["sha"]="b"*40
            return d
        with self.assertRaises(ValueError):qualification(SHA,race)
    def test_diagnostic_persistence_and_existing_profile(self):
        self.s.enroll("member","initiate")
        self.s.submit("member","risk-001-v1",1)
        self.assertTrue(self.o.diagnostic("1")["passed"])
        o=Operations(Research(self.s.path),{1,2})
        self.assertTrue(o.status("2")["last_diagnostic"]["passed"])
        self.assertEqual(o.status("2")["community"]["activated"],1)
        self.assertEqual(o.status("2")["diagnostic_samples"],0)
    def test_contract_counts_and_concurrency(self):
        r=run_contracts();self.assertTrue(r["passed"])
        self.assertEqual(r["checks"]["drawdown_identity"],10000)
        self.o._lock.acquire()
        try:
            with self.assertRaises(ValueError):self.o.diagnostic("1")
        finally:self.o._lock.release()

class OperationsUI(unittest.IsolatedAsyncioTestCase):
    async def test_access_and_commands(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        client=discord.Client(intents=discord.Intents.none())
        tree=app_commands.CommandTree(client);guild=discord.Object(id=123)
        ops=Operations(Research(Path(d.name)/"db"),{1,2})
        register_operations(tree,guild,{1,2},ops,False,False)
        def interaction(actor,guild_id=123):
            return SimpleNamespace(user=SimpleNamespace(id=actor,bot=False),guild_id=guild_id,
                response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock()),
                followup=SimpleNamespace(send=AsyncMock()))
        command=tree.get_command("founder-control",guild=guild).callback
        for i in (interaction(3),interaction(1,999)):
            await command(i);i.response.send_message.assert_awaited_once();i.followup.send.assert_not_awaited()
        i=interaction(1);await command(i)
        self.assertTrue(i.followup.send.call_args.kwargs["ephemeral"])
        self.assertIn("MISSION CONTROL",i.followup.send.call_args.kwargs["embed"].title)

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.research import Research
from hive.community.expedition_ui import register_expeditions

class ExpeditionUI(unittest.IsolatedAsyncioTestCase):
    async def test_actor_bound_navigation_and_no_early_answer(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db")
            s.enroll("1","initiate");s.enroll("2","forge")
            client=discord.Client(intents=discord.Intents.none())
            tree=app_commands.CommandTree(client);guild=discord.Object(id=123)
            group=register_expeditions(tree,guild,s)
            def i(actor,guild_id=123):
                return SimpleNamespace(user=SimpleNamespace(id=actor,bot=False),guild_id=guild_id,
                    response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock()),
                    followup=SimpleNamespace(send=AsyncMock()))
            a=i(1);await group.get_command("hub").callback(a)
            kw=a.followup.send.call_args.kwargs
            self.assertTrue(kw["ephemeral"])
            self.assertEqual(len(kw["view"].children),6)
            b=i(2);await kw["view"].children[0].callback(b)
            b.response.send_message.assert_awaited_once();b.followup.send.assert_not_awaited()
            a=i(1);await group.get_command("create").callback(a,"fracture-v1")
            code=s.expedition_hub("1")["mine"][0]["code"]
            s.expedition_join("2",code)
            a=i(1);await group.get_command("start").callback(a,code)
            kw=a.followup.send.call_args.kwargs
            text=str(kw["embed"].to_dict())
            self.assertIn("14 minutes",text)
            self.assertNotIn("same screenshot",text)
            self.assertIn("Decrypt & share clue",[x.label for x in kw["view"].children])
            self.assertNotIn("Choose A",[x.label for x in kw["view"].children])
            wrong=i(2,999);await group.get_command("status").callback(wrong,code)
            wrong.response.send_message.assert_awaited_once()
            await client.close()

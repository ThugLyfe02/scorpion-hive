import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.research import Research
from hive.community.expedition_ui import register_expeditions

class ArcadeUI(unittest.IsolatedAsyncioTestCase):
    async def test_reactor_buttons_and_private_scope(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("1","initiate");s.enroll("2","forge")
            client=discord.Client(intents=discord.Intents.none())
            tree=app_commands.CommandTree(client);guild=discord.Object(id=123)
            group=register_expeditions(tree,guild,s).get_command("odyssey")
            def inter(actor,guild_id=123):
                return SimpleNamespace(user=SimpleNamespace(id=actor,bot=False),guild_id=guild_id,
                    response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock()),
                    followup=SimpleNamespace(send=AsyncMock()))
            a=inter(1);await group.get_command("arcade").callback(a)
            kw=a.followup.send.call_args.kwargs;self.assertTrue(kw["ephemeral"])
            b=inter(2);await kw["view"].children[0].callback(b)
            b.response.send_message.assert_awaited_once()
            a=inter(1);await kw["view"].children[0].callback(a)
            kw=a.followup.send.call_args.kwargs
            self.assertEqual(len(kw["view"].children),10)
            r=s.arcade_hub("1")["games"][0]["active"]
            a=inter(1);await kw["view"].children[0].callback(a)
            self.assertEqual(s.arcade_status("1",r)["revision"],1)
            self.assertIsNone(s.arcade_hub("2")["games"][0]["active"])
            await client.close()

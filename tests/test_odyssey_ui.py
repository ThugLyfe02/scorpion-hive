import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.research import Research
from hive.community.expedition_ui import register_expeditions

class OdysseyUI(unittest.IsolatedAsyncioTestCase):
    async def test_private_campaign_and_button_authority(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db")
            for a in ("1","2"):s.enroll(a,"initiate")
            s.submit("1","risk-001-v1",1)
            client=discord.Client(intents=discord.Intents.none());tree=app_commands.CommandTree(client);guild=discord.Object(id=123)
            group=register_expeditions(tree,guild,s).get_command("odyssey")
            def interaction(actor,guild_id=123):
                return SimpleNamespace(user=SimpleNamespace(id=actor,bot=False),guild_id=guild_id,
                    response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock(),send_modal=AsyncMock()),
                    followup=SimpleNamespace(send=AsyncMock()))
            a=interaction(1);await group.get_command("hub").callback(a)
            kw=a.followup.send.call_args.kwargs;self.assertTrue(kw["ephemeral"])
            button=next(x for x in kw["view"].children if x.label=="Recover first-contact")
            b=interaction(2);await button.callback(b);b.response.send_message.assert_awaited_once()
            self.assertEqual(s.odyssey("2")["claimed"],0)
            a=interaction(1);await button.callback(a);self.assertEqual(s.odyssey("1")["claimed"],1)
            foreign=interaction(1,999);await group.get_command("hub").callback(foreign);foreign.response.send_message.assert_awaited_once()
            await client.close()

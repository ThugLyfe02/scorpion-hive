import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock,patch
import discord
from discord import app_commands
from hive.community.research import Research
from hive.community.expedition_ui import register_expeditions
from hive.community.referral_ui import membership,verified_invite

class ReferralUI(unittest.IsolatedAsyncioTestCase):
    async def test_private_status_and_identity_guard(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("1","initiate");s.enroll("2","forge")
            client=discord.Client(intents=discord.Intents.none())
            tree=app_commands.CommandTree(client);guild=discord.Object(id=123)
            group=register_expeditions(tree,guild,s).get_command("odyssey")
            def inter(actor,guild_id=123,bot=False):
                return SimpleNamespace(user=SimpleNamespace(id=actor,bot=bot),guild_id=guild_id,
                    response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock(),send_modal=AsyncMock()),
                    followup=SimpleNamespace(send=AsyncMock()))
            a=inter(1);await group.get_command("triad").callback(a)
            kw=a.followup.send.call_args.kwargs
            self.assertTrue(kw["ephemeral"]);self.assertIn("TRIAD",kw["embed"].title)
            b=inter(2);await kw["view"].children[0].callback(b)
            b.response.send_message.assert_awaited_once()
            self.assertIsNone(s.referral_status("2")["code"])
            wrong=inter(1,999);await group.get_command("triad").callback(wrong);wrong.response.send_message.assert_awaited_once()
            with self.assertRaises(ValueError):membership(a,123)
            await group.get_command("referral-code").callback(a)
            self.assertIsNone(s.referral_status("1")["code"])
            await client.close()
    async def test_configured_invite_must_match_guild(self):
        i=SimpleNamespace(client=SimpleNamespace(fetch_invite=AsyncMock(return_value=SimpleNamespace(guild=SimpleNamespace(id=123)))))
        with patch.dict("os.environ",{"HIVE_REFERRAL_INVITE_URL":"https://discord.gg/test-code"}):
            self.assertEqual(await verified_invite(i,123),"https://discord.gg/test-code")
            self.assertIsNone(await verified_invite(i,999))
        with patch.dict("os.environ",{"HIVE_REFERRAL_INVITE_URL":"https://example.com/test-code"}):
            self.assertIsNone(await verified_invite(i,123))

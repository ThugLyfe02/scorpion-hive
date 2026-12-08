import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.launch import LaunchPanel,register_launch,terminal_url

def interaction(actor=456,guild=123,channel=789):
    return SimpleNamespace(user=SimpleNamespace(id=actor,bot=False),guild_id=guild,channel_id=channel,
        response=SimpleNamespace(send_message=AsyncMock()))

class LaunchTests(unittest.IsolatedAsyncioTestCase):
    async def test_persistent_panel_and_permissions(self):
        c=discord.Client(intents=discord.Intents.none())
        t=app_commands.CommandTree(c);g=discord.Object(id=123)
        @t.command(name="nexus",guild=g)
        async def nexus(i:discord.Interaction):pass
        panel=register_launch(t,g,{999},789,"https://example.org")
        self.assertTrue(panel.is_persistent())
        publish=t.get_command("hive-launch-panel",guild=g).callback
        i=interaction();await publish(i,True)
        self.assertTrue(i.response.send_message.call_args.kwargs["ephemeral"])
        i=interaction(999,channel=888);await publish(i,True)
        self.assertTrue(i.response.send_message.call_args.kwargs["ephemeral"])
        i=interaction(999);await publish(i,False)
        self.assertTrue(i.response.send_message.call_args.kwargs["ephemeral"])
        i=interaction(999);await publish(i,True)
        self.assertIn("view",i.response.send_message.call_args.kwargs)
        self.assertFalse(panel.authorized(interaction(channel=888)))
        self.assertTrue(panel.authorized(interaction()))
    def test_url(self):
        self.assertEqual(terminal_url("https://example.org"),"https://example.org/")
        for value in ("http://example.org","https://user@example.org","https://example.org?token=1","https://example.org/a"):
            with self.assertRaises(ValueError):terminal_url(value)

    async def test_new_public_buttons_preserve_legacy_ids(self):
        from hive.community.launch import ACTIONS
        c=discord.Client(intents=discord.Intents.none())
        t=app_commands.CommandTree(c);g=discord.Object(id=123)
        group=app_commands.Group(name="expedition",description="test")
        calls=[]
        @group.command(name="hub")
        async def hub(i:discord.Interaction):calls.append(i.user.id)
        @group.command(name="vault")
        async def vault(i:discord.Interaction):pass
        @group.command(name="constellation")
        async def constellation(i:discord.Interaction):pass
        t.add_command(group,guild=g)
        v=register_launch(t,g,{999},789,"https://example.org")
        self.assertTrue(v.is_persistent())
        self.assertEqual([b.custom_id for b in v.children[:5]],["hive:launch:v1:"+n for _,n in ACTIONS])
        self.assertEqual(len(v.children),9)
        b=next(b for b in v.children if b.custom_id=="hive:launch:v2:expedition:hub")
        await b.callback(interaction(channel=888));self.assertEqual(calls,[])
        await b.callback(interaction());self.assertEqual(calls,[456])
        i=interaction(999);await t.get_command("hive-launch-panel",guild=g).callback(i,True)
        self.assertIn("CLASSIFIED ARCHIVE",str(i.response.send_message.call_args.kwargs["embed"].to_dict()))
        await c.close()

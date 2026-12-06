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

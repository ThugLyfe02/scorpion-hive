import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.linked import Linked
from hive.community.linked_ui import register_linked

class LinkedUI(unittest.IsolatedAsyncioTestCase):
    async def test_registration_and_access(self):
        with tempfile.TemporaryDirectory() as d:
            s=Linked(Path(d)/"db");s.enroll("456","initiate")
            client=discord.Client(intents=discord.Intents.none())
            tree=app_commands.CommandTree(client);guild=discord.Object(id=123)
            register_linked(tree,guild,{999},s,True)
            self.assertEqual(len(tree.get_commands(guild=guild)),13)
            i=SimpleNamespace(guild_id=123,user=SimpleNamespace(id=456,bot=False),
                response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock()),followup=SimpleNamespace(send=AsyncMock()))
            await tree.get_command("war-create",guild=guild).callback(i,"room-1","Test",10)
            i.response.send_message.assert_awaited_once()
            self.assertEqual(s.open_rooms(),[])
            await tree.get_command("terminal-link",guild=guild).callback(i)
            self.assertIn("Expires in two minutes",i.followup.send.call_args.kwargs["content"])

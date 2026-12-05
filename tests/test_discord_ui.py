import unittest
import tempfile
from pathlib import Path
import discord
from discord import app_commands
from hive.community.store import Community
from hive.community.discord_ui import register,passport_embed

class DiscordContract(unittest.TestCase):
    def test_commands_register_without_credentials(self):
        with tempfile.TemporaryDirectory() as d:
            store=Community(Path(d)/"community.sqlite3")
            client=discord.Client(intents=discord.Intents.none())
            tree=app_commands.CommandTree(client)
            guild=discord.Object(id=123)
            register(tree,guild,{456},store)
            names={c.name for c in tree.get_commands(guild=guild)}
            self.assertEqual(len(names),20)
            self.assertIn("mission",names)
            self.assertIn("community-metrics",names)
            self.assertIn("debrief",names)
            self.assertIn("feedback-queue",names)
            self.assertFalse(tree.get_commands())
            p=store.enroll("456","forge")
            self.assertIn("INITIATE",passport_embed(p).description)

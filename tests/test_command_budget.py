"""Register the complete configured guild surface without any Discord connection."""
import tempfile
import unittest
from pathlib import Path
from hive.admission import ResearchAdmission
import discord
from discord import app_commands
from hive.community.research import Research
from hive.community.discord_ui import register
from hive.community.linked_ui import register_linked
from hive.community.research_ui import register_research
from hive.community.launch import register_launch
from hive.community.expedition_ui import register_expeditions
from hive.operations import Operations
from hive.operations_ui import register_operations
from hive.research_jobs import ResearchJobs
from hive.research_jobs_ui import register_jobs
from hive.forge import Forge
from hive.forge_ui import register_forge
from hive.laboratory import Laboratory
from hive.laboratory_ui import register_lab

class CommandBudget(unittest.IsolatedAsyncioTestCase):
    async def test_full_command_tree_and_old_launcher(self):
        pool=ResearchAdmission()
        self.addAsyncCleanup(pool.close)
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");operators={1,2}
            client=discord.Client(intents=discord.Intents.none())
            tree=app_commands.CommandTree(client);guild=discord.Object(id=123)
            register(tree,guild,operators,s,None)
            register_linked(tree,guild,operators,s,False)
            register_research(tree,guild,operators,s,None)
            register_expeditions(tree,guild,s,operators)
            register_operations(tree,guild,operators,Operations(s,operators),False,False)
            register_jobs(tree,guild,operators,ResearchJobs(s,operators),pool)
            register_forge(tree,guild,operators,Forge(s,operators))
            register_lab(tree,guild,operators,Laboratory(s,operators),pool)
            view=register_launch(tree,guild,operators,456,None)
            # Four legacy core commands are directly declared in bot.py.
            commands=tree.get_commands(guild=guild)
            self.assertLessEqual(len(commands)+4,100)
            group=tree.get_command("hive-lab",guild=guild)
            self.assertEqual(len(group.commands),9)
            self.assertEqual(len(tree.get_command('expedition',guild=guild).commands),25)
            self.assertEqual(len(tree.get_command('expedition',guild=guild).get_command('world').commands),25)
            self.assertEqual(len(view.children),11)
            self.assertEqual(len(tree.get_command('expedition',guild=guild).get_command('odyssey').commands),15)
            self.assertEqual(sum(b.custom_id.startswith("hive:launch:v1:") for b in view.children),5)
            self.assertEqual(len(commands)+4,100)
            self.assertIsNotNone(tree.get_command("hive-launch-panel",guild=guild))
            await client.close()

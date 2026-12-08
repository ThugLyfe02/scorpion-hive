import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.collective import Collective
from hive.community.discord_ui import register
from hive.community.navigation import ActionView

def interaction(actor=456,guild=123,bot=False):
    return SimpleNamespace(user=SimpleNamespace(id=actor,bot=bot),guild_id=guild,
        response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()))

class NavigationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.store=Collective(Path(d.name)/"db")
        self.client=discord.Client(intents=discord.Intents.none())
        self.tree=app_commands.CommandTree(self.client)
        self.guild=discord.Object(id=123)
        register(self.tree,self.guild,{999},self.store)

    def command(self,name):
        return self.tree.get_command(name,guild=self.guild).callback

    async def test_first_contact_click_to_mission(self):
        i=interaction()
        await self.command("nexus")(i)
        v=i.followup.send.call_args.kwargs["view"]
        self.assertEqual(len(v.children),5)
        click=interaction()
        await v.children[0].callback(click)
        self.assertEqual(self.store.passport("456")["division"],"initiate")
        menu=click.followup.send.call_args.kwargs["view"]
        self.assertEqual(len(menu.children),10)
        next_click=interaction()
        await menu.children[0].callback(next_click)
        self.assertIn("One scored attempt",next_click.followup.send.call_args.kwargs["embed"].footer.text)
        self.assertEqual(len(next_click.followup.send.call_args.kwargs["view"].children),3)

    async def test_cross_actor_guild_bot_denied(self):
        action=AsyncMock()
        view=ActionView(456,123,[("Test",action)])
        for i in [interaction(actor=7),interaction(guild=7),interaction(bot=True)]:
            self.assertFalse(await view.interaction_check(i))
            await view.children[0].callback(i)
        action.assert_not_awaited()
        await view.children[0].callback(interaction())
        action.assert_awaited_once()

    async def test_member_cannot_create_campaign(self):
        i=interaction()
        await self.command("campaign-create")(i,"test","risk-001-v1","Risk")
        i.response.send_message.assert_awaited_once()
        with self.assertRaises(ValueError):self.store.campaign_metrics("test")

    async def test_scenario_buttons_fence_stale_revision(self):
        self.store.enroll("456","initiate")
        i=interaction();await self.command("black-swan")(i)
        view=i.followup.send.call_args.kwargs["view"]
        first=interaction();await view.children[0].callback(first)
        self.assertEqual(self.store.scenario("456")["revision"],1)
        stale=interaction();await view.children[1].callback(stale)
        self.assertEqual(self.store.scenario("456")["revision"],1)
        self.assertIn("Stale",stale.followup.send.call_args.args[0])

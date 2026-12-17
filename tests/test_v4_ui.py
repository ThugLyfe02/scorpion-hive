import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import discord
from discord import app_commands
from hive.community.collective import Collective
from hive.community.discord_ui import register

def interaction(actor=456):
    return SimpleNamespace(user=SimpleNamespace(id=actor,bot=False),guild_id=123,
        response=SimpleNamespace(defer=AsyncMock(),send_message=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()))

class V4UI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Collective(Path(d.name)/"db")
        self.s.enroll("456","initiate");self.s.enroll("789","forge")
        self.client=discord.Client(intents=discord.Intents.none())
        self.tree=app_commands.CommandTree(self.client);self.guild=discord.Object(id=123)
        register(self.tree,self.guild,{999},self.s)
    def command(self,name):return self.tree.get_command(name,guild=self.guild).callback

    async def test_transfer_button(self):
        self.s.submit("456","risk-001-v1",1)
        i=interaction();await self.command("transfer")(i)
        v=i.followup.send.call_args.kwargs["view"]
        answer=interaction();await v.children[1].callback(answer)
        self.assertIn("Correct",answer.followup.send.call_args.kwargs["embed"].description)

    async def test_no_identity_before_mutual(self):
        self.s.collaboration_set("456","risk","engineering")
        self.s.collaboration_set("789","engineering","risk")
        i=interaction();await self.command("collaboration")(i)
        e=i.followup.send.call_args.kwargs["embed"]
        self.assertNotIn("789",str(e.to_dict()))
        click=interaction();await i.followup.send.call_args.kwargs["view"].children[0].callback(click)
        self.assertNotIn("789",str(click.followup.send.call_args.kwargs))
        j=interaction(789);await self.command("collaboration")(j)
        accept=interaction(789);await j.followup.send.call_args.kwargs["view"].children[0].callback(accept)
        self.assertIn("<@456>",accept.followup.send.call_args.kwargs["content"])

    async def test_member_cannot_advance_delivery(self):
        i=interaction()
        await self.command("delivery-advance")(i,1,app_commands.Choice(name="Accepted",value="accepted"))
        i.response.send_message.assert_awaited_once()

    async def test_disabled_spectrum(self):
        i=interaction();await self.command("spectrum")(i,"risk-001-v1",True)
        self.assertIn("disabled",i.followup.send.call_args.kwargs["content"])

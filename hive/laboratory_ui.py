"""One grouped Discord command, preserving existing command names."""
import asyncio
import json
import discord
from discord import app_commands

def register_lab(tree,guild,operators,lab,pool):
    group=app_commands.Group(name="hive-lab",description="Founder research evidence, dissent and dependency registry")
    tree.add_command(group,guild=guild)
    async def begin(i):
        if i.guild_id!=guild.id or i.user.bot or i.user.id not in operators:
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text):
        await i.followup.send(text[:1900],ephemeral=True,allowed_mentions=discord.AllowedMentions.none())
    async def call(i,fn,*args):
        if not await begin(i):return
        try:r=await asyncio.to_thread(fn,str(i.user.id),*args)
        except ValueError as e:return await send(i,str(e))
        await send(i,json.dumps(r,ensure_ascii=False))
    def deps(s):return [x.strip() for x in s.split(",") if x.strip()]
    @group.command(name="assumption",description="Register a versioned founder assertion")
    async def assumption(i:discord.Interaction,node:str,statement:str):
        await call(i,lab.assumption,node,statement)
    @group.command(name="finding",description="Record a finding with explicit prior dependencies")
    async def finding(i:discord.Interaction,node:str,statement:str,parents:str):
        await call(i,lab.finding,node,statement,deps(parents))
    @group.command(name="candidate",description="Replay a completed job and register adversarial evidence")
    async def candidate(i:discord.Interaction,node:str,job:str,parents:str):
        if not await begin(i):return
        # One pending laboratory replay at a time, without queuing unbounded work.
        if candidate_gate.locked():return await send(i,"Laboratory replay busy.")
        async with candidate_gate:
            try:r=await asyncio.get_running_loop().run_in_executor(pool,lab.register,str(i.user.id),node,job,deps(parents))
            except ValueError as e:return await send(i,str(e))
            await send(i,json.dumps(r))
    candidate_gate=asyncio.Lock()
    @group.command(name="revise",description="Generate a bounded failure-informed revision from reviewed parent")
    async def revise(i:discord.Interaction,node:str,parent:str):
        if not await begin(i):return
        if candidate_gate.locked():return await send(i,"Laboratory replay busy.")
        async with candidate_gate:
            try:r=await asyncio.get_running_loop().run_in_executor(pool,lab.revise,str(i.user.id),node,parent)
            except ValueError as e:return await send(i,str(e))
            await send(i,json.dumps(r))
    @group.command(name="review",description="Independent founder reviews evidence with explicit dissent")
    async def review(i:discord.Interaction,node:str,digest:str,verdict:str,dissent:str):
        await call(i,lab.review,node,digest,verdict,dissent)
    @group.command(name="invalidate",description="Invalidate a node and all dependent conclusions")
    async def invalidate(i:discord.Interaction,node:str,reason:str,confirm:bool=False):
        if not confirm:
            if await begin(i):await send(i,"Use confirm:true to invalidate the node and its descendants.")
            return
        await call(i,lab.invalidate,node,reason)
    @group.command(name="inspect",description="Inspect a node and its evidence status")
    async def inspect(i:discord.Interaction,node:str):
        await call(i,lab.inspect,node)
    @group.command(name="pip",description="Inspect failure-linked candidate improvement plan")
    async def pip(i:discord.Interaction,node:str):
        await call(i,lab.pip,node)
    @group.command(name="summary",description="Inspect aggregate research registry status")
    async def summary(i:discord.Interaction):
        await call(i,lab.summary)

import asyncio
import discord

def register_forge(tree,guild,operators,forge):
    async def begin(i):
        if i.guild_id!=guild.id or i.user.bot or i.user.id not in operators:
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text):
        await i.followup.send(text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none())
    @tree.command(name="forge-prepare",description="Founder: prepare a fixed-contract defect work package",guild=guild)
    async def prepare(i:discord.Interaction,feedback:int,probe:str):
        if not await begin(i):return
        try:r=await asyncio.to_thread(forge.prepare,str(i.user.id),feedback,probe)
        except ValueError as e:return await send(i,str(e))
        await send(i,"Work package prepared. Evidence digest: "+r+" · probes: future-leakage, duplicate-xp, session-replay.")
    @tree.command(name="forge-inspect",description="Founder: inspect exact work package evidence",guild=guild)
    async def inspect(i:discord.Interaction,feedback:int):
        if not await begin(i):return
        try:r=await asyncio.to_thread(forge.inspect,str(i.user.id),feedback)
        except ValueError as e:return await send(i,str(e))
        await send(i,str(r))
    @tree.command(name="forge-review",description="Second founder: review immutable work package evidence",guild=guild)
    async def review(i:discord.Interaction,feedback:int,digest:str):
        if not await begin(i):return
        try:await asyncio.to_thread(forge.review,str(i.user.id),feedback,digest)
        except ValueError as e:return await send(i,str(e))
        await send(i,"Reviewed. /forge-export prepares a manual engineering handoff.")
    @tree.command(name="forge-export",description="Founder: export reviewed work package without member text",guild=guild)
    async def export(i:discord.Interaction,feedback:int):
        if not await begin(i):return
        try:r=await asyncio.to_thread(forge.export,str(i.user.id),feedback)
        except ValueError as e:return await send(i,str(e))
        await send(i,r)

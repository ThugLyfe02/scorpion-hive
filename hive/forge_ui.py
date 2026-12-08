import asyncio
import discord
from .forge import PROBES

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
        await send(i,"Work package prepared. Evidence digest: "+r+" · probes: "+", ".join(sorted(PROBES))+"."")
    @tree.command(name="forge-inspect",description="Founder: inspect exact work package evidence",guild=guild)
    async def inspect(i:discord.Interaction,feedback:int=0):
        if not await begin(i):return
        if feedback==0:
            r=await asyncio.to_thread(forge.queue,str(i.user.id))
            return await send(i,"FORGE // pending work packages\n"+("\n".join(f"#{x['id']} · {x['category']} · {x['state']} · {x['probe'] or 'unprepared'} · reviewed: {bool(x['reviewed'])}" for x in r) or "No pending work."))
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

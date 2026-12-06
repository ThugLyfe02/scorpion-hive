"""Operator-attested benchmark and independently retrieved repository evidence."""
import asyncio
import os
import discord
from discord import app_commands
from .provenance import github_get

def register_research(tree,guild,operators,store):
    async def begin(i,admin=False):
        if i.guild_id!=guild.id or i.user.bot or (admin and i.user.id not in operators):
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text):
        await i.followup.send(text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none())
    async def call(i,fn,*args):
        try:return True,await asyncio.to_thread(fn,*args)
        except ValueError as e:await send(i,str(e));return False,None

    @tree.command(name="parallax-register",description="Operator: lock an externally evidenced model forecast before close",guild=guild)
    async def record(i:discord.Interaction,question:str,probability:app_commands.Range[int,0,100],model:str,artifact:str):
        if not await begin(i,True):return
        ok,_=await call(i,store.model_forecast,question,probability,model,artifact)
        if ok:await send(i,"Benchmark recorded as operator-attested external output; not live HIVE inference.")

    @tree.command(name="parallax",description="Compare crowd, human and externally attested model predictions on matched events",guild=guild)
    async def parallax(i:discord.Interaction):
        if not await begin(i):return
        ok,r=await call(i,store.parallax)
        if not ok:return
        if not r["comparable"]:return await send(i,"Insufficient comparable evidence: need five resolved matched events, five forecasts each and one model label.")
        await send(i,f"Matched events: {r['events']} · Human mean Brier {r['human_brier']:.4f} · Crowd {r['crowd_brier']:.4f} · Attested model {r['model']} {r['model_brier']:.4f} · Neutral 0.25. Descriptive only.")

    @tree.command(name="delivery-verify",description="Operator: independently read GitHub evidence for a tracked delivery",guild=guild)
    async def verify(i:discord.Interaction,feedback:int):
        if not await begin(i,True):return
        token=os.environ.get("HIVE_GITHUB_READ_TOKEN")
        if not token:return await send(i,"Read-only repository credential not configured. No verification attempted.")
        ok,r=await call(i,store.delivery_verification,feedback,lambda path:github_get(path,token))
        if ok:await send(i,"GitHub metadata: "+" · ".join(f"{k.replace('_',' ')}: {v}" for k,v in r.items())+". Does not prove issue linkage, CI success or deployment.")

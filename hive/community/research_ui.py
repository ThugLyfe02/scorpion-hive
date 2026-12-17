"""Operator-attested benchmark and independently retrieved repository evidence."""
import asyncio
import os
import discord
from discord import app_commands
from .provenance import github_get

def register_research(tree,guild,operators,store,grok=None):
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

    async def arena_display(i,r):
        state=r["state"]
        model="Correct" if r["model_correct"] is True else "Incorrect" if r["model_correct"] is False else state
        await send(i,f"NEMESIS PRIME · Your first answer: {'Correct' if r['human_correct'] else 'Incorrect'} · {r['model']}: {model}. Same fixed question, no answer or member identity sent to model. Educational comparison, not a trading or intelligence benchmark.")

    @tree.command(name="nemesis-prime",description="Compare your first completed lesson answer with a Grok response",guild=guild)
    async def arena(i:discord.Interaction,mission:str,consent:bool=False):
        if not await begin(i):return
        if not grok:return await send(i,"Live Grok is disabled. No opponent answer generated.")
        if not consent:return await send(i,"One fixed question and its choices are sent to xAI, without your answer or profile. Run with consent:true. Consumes one request; no rerolls.")
        ok,r=await call(i,grok.arena,str(i.user.id),mission)
        if ok:await arena_display(i,r)

    @tree.command(name="nemesis-result",description="Inspect a previously recorded model comparison without another request",guild=guild)
    async def arena_result(i:discord.Interaction,mission:str):
        if not await begin(i):return
        if not grok:return await send(i,"Grok integration disabled.")
        ok,r=await call(i,grok.arena_result,str(i.user.id),mission)
        if ok:await arena_display(i,r)


    async def council_display(i,r):
        e=discord.Embed(title="SYNAPSE // BLIND COUNCIL",color=0xD4AF37,
            description="Two separately prompted roles on the same fixed educational problem. Same model, not independent corroboration.")
        for row in r["roles"]:
            value=row["state"]
            if row["correct"] is not None:
                value=("Correct" if row["correct"] else "Incorrect")+f" · self-reported confidence {row['confidence']}% · {row['elapsed_ms']} ms"
            e.add_field(name=row["role"].upper(),value=value,inline=False)
        e.add_field(name="Your first response",value="Correct" if r["human_correct"] else "Incorrect")
        e.add_field(name="Role agreement",value="Unavailable" if r["agreement"] is None else "Agree" if r["agreement"] else "Disagree")
        e.set_footer(text="Confidence is not calibrated · no live market inference")
        await i.followup.send(embed=e,ephemeral=True,allowed_mentions=discord.AllowedMentions.none())

    @tree.command(name="synapse-council",description="Compare two blind Grok role judgments on a completed lesson",guild=guild)
    async def council(i:discord.Interaction,mission:str,consent:bool=False):
        if not await begin(i):return
        if not grok:return await send(i,"Grok integration disabled. No role judgments generated.")
        if not consent:return await send(i,"Two fixed educational prompts sent to xAI. No member identity, answer or answer key sent. Run with consent:true; consumes two requests; no rerolls.")
        ok,r=await call(i,grok.council,str(i.user.id),mission)
        if ok:await council_display(i,r)

    @tree.command(name="synapse-result",description="Inspect stored council judgments without another provider request",guild=guild)
    async def council_result(i:discord.Interaction,mission:str):
        if not await begin(i):return
        if not grok:return await send(i,"Grok integration disabled.")
        ok,r=await call(i,grok.council_result,str(i.user.id),mission)
        if ok:await council_display(i,r)

"""Explicit founder research job execution, separate from the default thread pool."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import discord

def register_jobs(tree,guild,operators,jobs,pool):
    async def begin(i):
        if i.guild_id!=guild.id or i.user.bot or i.user.id not in operators:
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text):
        await i.followup.send(text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none())
    @tree.command(name="arena-queue",description="Founder: queue a fixed offline educational policy tournament",guild=guild)
    async def queue(i:discord.Interaction,confirm:bool=False):
        if not await begin(i):return
        if not confirm:return await send(i,"Use confirm:true to queue the fixed synthetic tournament. No capital or inference.")
        try:
            r=await asyncio.to_thread(jobs.enqueue,str(i.user.id),str(i.id))
            await send(i,f"Job {i.id}: {r}. Use /arena-run with this ID.")
        except ValueError as e:await send(i,str(e))
    @tree.command(name="arena-run",description="Founder: execute one queued bounded local research job",guild=guild)
    async def run(i:discord.Interaction,job_id:str):
        if not await begin(i):return
        # Claim before scheduling to prevent an unbounded executor backlog.
        try:lease=await asyncio.to_thread(jobs.claim,str(i.user.id),job_id)
        except ValueError as e:return await send(i,str(e))
        def work():
            from .research_worker import run_isolated
            try:
                r=run_isolated();jobs.finish(job_id,lease,r);return r
            except BaseException:
                jobs.fail(job_id,lease);raise
        try:
            r=await asyncio.get_running_loop().run_in_executor(pool,work)
        except Exception:return await send(i,"Job failed or interrupted; inspect the durable record.")
        await send(i,f"{r['policies']} policies · {r['evaluated_decisions']} synthetic decisions · candidate {r['candidate']['correct']}/{r['evaluation_cases']} · eligible for review: {r['eligible_for_review']}. No promotion. Job {job_id}.")
    @tree.command(name="arena-inspect",description="Founder: inspect durable tournament evidence",guild=guild)
    async def inspect(i:discord.Interaction,job_id:str):
        if not await begin(i):return
        try:r=await asyncio.to_thread(jobs.inspect,str(i.user.id),job_id)
        except ValueError as e:return await send(i,str(e))
        if not r["report"]:return await send(i,f"{job_id}: {r['state']}")
        p=r["report"]
        await send(i,f"{job_id}: {r['state']} · baseline {p['baseline']} · candidate {p['candidate']} · regressions {p['case_regressions']} · digest {r['digest']} · synthetic only.")
    @tree.command(name="arena-cancel",description="Founder: cancel a queued offline research job",guild=guild)
    async def cancel(i:discord.Interaction,job_id:str):
        if not await begin(i):return
        try:await asyncio.to_thread(jobs.cancel,str(i.user.id),job_id)
        except ValueError as e:return await send(i,str(e))
        await send(i,"Queued job cancelled.")

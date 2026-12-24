"""Founder Mission Control, private Discord commands; no deploy endpoint."""
import asyncio
import os
import discord
from .community.provenance import github_get

def register_operations(tree,guild,operators,ops,terminal_enabled,grok_enabled):
    async def begin(i):
        if i.guild_id!=guild.id or i.user.bot or i.user.id not in operators:
            await i.response.send_message("Not authorized.",ephemeral=True)
            return False
        await i.response.defer(ephemeral=True)
        return True

    async def send(i,content=None,embed=None):
        await i.followup.send(content=content,embed=embed,ephemeral=True,allowed_mentions=discord.AllowedMentions.none())

    async def invoke(i,fn,*args):
        try:return await asyncio.to_thread(fn,str(i.user.id),*args)
        except ValueError as exc:
            await send(i,str(exc));return None
        except Exception:
            await send(i,"Operation unavailable. No deployment authority granted.");return None

    def reader():
        token=os.environ.get("HIVE_GITHUB_READ_TOKEN")
        return (lambda path:github_get(path,token)) if token else None

    @tree.command(name="founder-control",description="Founder: private HIVE operational observatory",guild=guild)
    async def control(i:discord.Interaction,capture:bool=False,campus_action:str="status",revision:int=None,confirm:bool=False):
        if not await begin(i):return
        if campus_action!="status" and not confirm:return await send(i,"Use confirm:true and the exact policy revision.")
        policy=await invoke(i,ops.campus_control,campus_action,revision)
        if policy is None:return
        r=await invoke(i,ops.status)
        if r is None:return
        a=r["community"]
        e=discord.Embed(title="SCORPION // FOUNDER MISSION CONTROL",color=0xD4AF37,
            description="Measured local state. No capital, shell or deployment authority.")
        e.add_field(name="GENESIS",value=f"Process uptime: {r['uptime_seconds']}s\nOpt-in profiles: {a['enrolled']}\nActivated: {a['activated']}\n7-day contributors: {a['weekly_contributors']}")
        e.add_field(name="SYNAPSE / NEXUS",value=f"Grok configured: {grok_enabled}\nTerminal configured: {terminal_enabled}\nConfiguration is not live provider verification.")
        e.add_field(name="OUROBOROS",value=f"Active release candidates: {r['active_candidates']}\nManual deployment only.")
        e.add_field(name="HYPERION",value=f"Diagnostic samples: {r['diagnostic_samples']}\nProcess-local p95 ms: {r['diagnostic_p95_ms']}")
        last=r["last_diagnostic"]
        e.add_field(name="OMEGA / ANTIBODY",value=("Last synthetic contracts: "+("passed" if last["passed"] else "failed")) if last else "No diagnostic executed yet.")
        o=await invoke(i,ops.observation,capture)
        if o is None:return
        c=o["current"];w=c["current_7d"]
        e.add_field(name="OBSERVATORY // COMPLETION EVIDENCE",value=f"7-day distinct completers: {w['members']}\n7-day completion records: {w['completions']}\nLifetime distinct completers: {c['distinct_completers']}",inline=False)
        if o["latest"]:
            x=o["latest"];e.add_field(name="SEALED AGGREGATE SNAPSHOT",value=f"#{x['id']} · digest {x['digest'][:16]}…\nCapture uses no individual member activity history.",inline=False)
        else:e.add_field(name="BASELINE",value="Use /founder-control capture:true to record the first aggregate baseline.",inline=False)
        if o["comparison"]:
            comp=o["comparison"];d=comp["delta"];members=d["weekly_members"];records=d["weekly_completions"]
            ratio=lambda x:"undefined (zero baseline)" if x["ratio"] is None else str(x["ratio"])+"×"
            e.add_field(name="BASELINE COMPARISON",value=f"7-day members: {members['before']} → {members['after']} ({ratio(members)})\n7-day records: {records['before']} → {records['after']} ({ratio(records)})\nWindows overlap: {comp['windows_overlap']}. Not causal lift.",inline=False)
        if o["live_world"]:
            l=o["live_world"];s=l["sample"]
            e.add_field(name="HIVE LIVE // LAST OBSERVED",value=f"Sample age: {l['age_seconds']}s\nRooms: {s['rooms']} · avatars: {s['players']}\nCompleted rooms since process start: {s['completed']}\nAccepted steps: {s['accepted_steps']} · stale: {s['stale_steps']} · limited: {s['rate_limited']}\nNot a live guild census.",inline=False)
        if o["campus"]:
            x=o["campus"];s=x["sample"]
            e.add_field(name="GENESIS LIVE PRIME",value=f"Sample age: {x['age_seconds']}s · rooms: {s['rooms']} · avatars: {s['players']}\nInput frames accepted: {s['inputs']} · rejected: {s['rejected']}\nCooperative completions: {s['cooperative_completions']} · process-local",inline=False)
        q=r["improvement"];e.add_field(name="FORGE INTELLIGENCE",value=" · ".join(f"{k}: {q.get(k,0)}" for k in ("pending","accepted","issue","pr","released","declined"))+"\nOperator-attested delivery states; not automatic release verification.",inline=False)
        e.add_field(name="CAMPUS ADMISSION CONTROL",value=f"{'OPEN' if policy['enabled'] else 'SUSPENDED'} · revision {policy['revision']}\nReopening proposal pending: {policy['pending']}\nPause closes existing sessions at their next periodic check; stage then second founder approve within 15 min.",inline=False)
        e.set_footer(text="Descriptive opt-in records, not verified engagement lift. Local practice is excluded.")
        await send(i,embed=e)

    @tree.command(name="hive-diagnostic",description="Founder: run bounded synthetic contract diagnostics",guild=guild)
    async def diagnostic(i:discord.Interaction,confirm:bool=False):
        if not await begin(i):return
        if not confirm:return await send(i,"Run with confirm:true. Fixed local checks; no provider requests.")
        r=await invoke(i,ops.diagnostic)
        if r is not None:await send(i,f"Contracts {'PASS' if r['passed'] else 'FAIL'} · {r['elapsed_ms']} ms · {r['checks']} · synthetic software checks only.")

    @tree.command(name="release-stage",description="Founder: register current PR head with exact successful CI evidence",guild=guild)
    async def stage(i:discord.Interaction,sha:str):
        if not await begin(i):return
        fetch=reader()
        if not fetch:return await send(i,"Read-only GitHub credential not configured. No qualification.")
        r=await invoke(i,ops.stage,sha,fetch)
        if r is not None:await send(i,"Staged for independent review. Evidence digest: "+r)

    @tree.command(name="release-approve",description="Second founder: review exact candidate evidence, not deploy",guild=guild)
    async def approve(i:discord.Interaction,sha:str,digest:str):
        if not await begin(i):return
        fetch=reader()
        if not fetch:return await send(i,"Read-only GitHub credential not configured.")
        r=await invoke(i,ops.approve,sha,digest,fetch)
        if r is not None:await send(i,"Approved for manual release review only. Nothing deployed.")

    @tree.command(name="release-revoke",description="Founder: revoke a recorded candidate approval",guild=guild)
    async def revoke(i:discord.Interaction,sha:str,confirm:bool=False):
        if not await begin(i):return
        if not confirm:return await send(i,"Run with confirm:true to revoke.")
        try:await asyncio.to_thread(ops.revoke,str(i.user.id),sha)
        except ValueError as e:return await send(i,str(e))
        await send(i,"Candidate revoked. Running container unchanged.")

    @tree.command(name="release-list",description="Founder: inspect recent immutable candidate records",guild=guild)
    async def releases(i:discord.Interaction):
        if not await begin(i):return
        r=await invoke(i,ops.releases)
        if r is not None:await send(i,"\n".join(f"{x['sha']} · {x['state']}\nEvidence: {x['digest']}" for x in r) or "No candidates.")

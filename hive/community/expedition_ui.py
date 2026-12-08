"""Discord-native expedition controller. Every private button is actor-bound."""
import asyncio
import discord
from discord import app_commands
from .navigation import ActionView
from .expedition_catalog import EPISODES
from .multiverse import WORLDS
from .oracle_trials import TRIALS

GOLD=0xD4AF37

def register_expeditions(tree,guild,store,operators=(),grok=None):
    group=app_commands.Group(name="expedition",description="Enter cinematic cooperative Scorpion mysteries")
    tree.add_command(group,guild=guild)
    async def begin(i):
        if i.guild_id!=guild.id or i.user.bot:
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text=None,**kwargs):
        await i.followup.send(content=text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none(),**kwargs)
    async def call(i,fn,*args):
        if not await begin(i):return None
        try:return await asyncio.to_thread(fn,str(i.user.id),*args)
        except ValueError as e:
            if str(e)=="Initialize your optional profile first.":
                cmd=tree.get_command("nexus",guild=guild)
                if cmd:
                    await send(i,"Choose a division to opt in before opening the archive.",view=ActionView(i.user.id,guild.id,[("Enter NEXUS",cmd.callback)]))
                    return None
            await send(i,str(e));return None
        except Exception:await send(i,"Expedition unavailable. Refresh your dossier before trying again.");return None
    def action(i,items):
        return ActionView(i.user.id,guild.id,items)
    async def show(i,r):
        e=discord.Embed(title="SCORPION // "+r["title"],color=GOLD)
        e.description=r["teaser"]
        code=r["code"];chapter=r["chapter"]
        e.add_field(name="CREW CHANNEL",value=f"Code: `{code}` · {r['participants']}/3 analysts · {r['state'].upper()}",inline=False)
        e.add_field(name="YOUR CLASSIFIED ROLE",value=r["role"],inline=False)
        buttons=[]
        if r["history"]:
            previous=r["history"][-1]
            e.add_field(name="LAST TRANSMISSION",value=previous["outcome"],inline=False)
        if r["expired"] or r["state"]=="abandoned":
            e.add_field(name="SIGNAL LOST",value="This expedition has ended. No progress penalty. You can join another crew.",inline=False)
        elif r["state"]=="lobby":
            e.add_field(name="RECRUITING",value="Invite another enrolled member to use /expedition join with your code. A second or third analyst can join before launch.",inline=False)
            if r["participants"]>=2:buttons.append(("Launch expedition",lambda j:start.callback(j,code)))
        elif r["state"]=="active":
            e.add_field(name=r["chapter_title"],value=r["briefing"],inline=False)
            e.add_field(name="EYES ONLY // YOUR EVIDENCE",value=r["private_clue"],inline=False)
            e.add_field(name="SHARED INTELLIGENCE",value="\n".join(f"**{x['role']}** ({x['source']}) — {x['clue']}" for x in r["shared"]) or "No evidence shared yet.",inline=False)
            e.add_field(name="CREW DECISIONS",value=f"{r['votes']}/{r['participants']} locked · chapter {chapter+1}/{r['chapters']}",inline=False)
            if not r["revealed"]:
                buttons.append(("Decrypt & share clue",lambda j:reveal.callback(j,code,chapter)))
            elif not r["voted"]:
                for n,c in enumerate(r["choices"]):
                    e.add_field(name=f"OPTION {chr(65+n)}",value=c,inline=False)
                    buttons.append((f"Choose {chr(65+n)}",lambda j,n=n:vote.callback(j,code,chapter,n)))
            else:e.add_field(name="DECISION LOCKED",value="Your crew is still deliberating. Refresh to see the next chapter.",inline=False)
        elif r["state"]=="complete":
            e.add_field(name="CLASSIFIED DOSSIER // RESOLVED",value=f"{r['correct']}/{r['chapters']} supported team decisions.",inline=False)
            for n,h in enumerate(r["history"],1):
                e.add_field(name=f"CHAPTER {n:02d} · "+("SUPPORTED" if h["correct"] else "REASSESS"),value=h["outcome"],inline=False)
            if r["seal"]:e.add_field(name="PASSPORT SEAL UNLOCKED",value=r["seal"],inline=False)
        buttons.append(("Refresh dossier",lambda j:status.callback(j,code)))
        buttons.append(("Expedition hub",hub.callback))
        if r["state"] in ("lobby","active") and not r["expired"]:
            # Explicit slash command required for leaving; no accidental one-click loss.
            e.set_footer(text=f"Leave with /expedition leave code:{code} · fictional research adventure")
        else:e.set_footer(text="Fictional research adventure · no wagers, prizes or financial value")
        await send(i,embed=e,view=action(i,buttons))
    @group.command(name="hub",description="Open the classified expedition hub and your collectible seals")
    async def hub(i:discord.Interaction):
        r=await call(i,store.expedition_hub)
        if r is None:return
        e=discord.Embed(title="NEXUS // THE EXPEDITION ARCHIVE",color=GOLD,
            description="Assemble a real crew of two or three. Each analyst holds a different piece of the mystery. Share evidence, commit decisions and uncover the next transmission together.")
        buttons=[]
        for episode in r["episodes"]:
            e.add_field(name=episode["title"],value=episode["teaser"],inline=False)
            buttons.append(("Create "+episode["title"],lambda j,id=episode["id"]:create.callback(j,id)))
        available=[x for x in r["rooms"] if x["participants"]<3][:3]
        for room in available[:0] if r["mine"] else available[:1]:
            e.add_field(name="RECRUITING // "+room["title"],value=f"{room['code']} · {room['participants']}/3 analysts",inline=False)
            buttons.append(("Join "+room["code"],lambda j,code=room["code"]:join.callback(j,code)))
        for room in r["mine"][:1]:
            e.add_field(name="YOUR DOSSIER // "+room["title"],value=f"{room['code']} · {room['state']} · {room['correct']} supported decisions",inline=False)
            buttons.append(("Open "+room["code"],lambda j,code=room["code"]:status.callback(j,code)))
        buttons.extend([("Mirage Vault",vault.callback),("Constellation",constellation.callback),("Multiverse",multiverse.callback),("Oracle Trials",oracle.callback)])
        buttons.append(("Civilization",world.get_command("city").callback))
        e.add_field(name="YOUR SEALS",value=" · ".join(r["seals"]) or "Complete your first expedition.",inline=False)
        e.set_footer(text="Participation is voluntary; no daily streaks or financial rewards.")
        await send(i,embed=e,view=action(i,buttons))
    @group.command(name="create",description="Start recruiting a crew for a fictional expedition")
    @app_commands.choices(episode=[app_commands.Choice(name=v.title,value=k) for k,v in EPISODES.items()])
    async def create(i:discord.Interaction,episode:str):
        r=await call(i,store.expedition_create,episode)
        if r is not None:await show(i,r)
    @group.command(name="join",description="Join an open expedition using a crew code")
    async def join(i:discord.Interaction,code:str):
        r=await call(i,store.expedition_join,code)
        if r is not None:await show(i,r)
    @group.command(name="start",description="Launch your assembled expedition crew")
    async def start(i:discord.Interaction,code:str):
        r=await call(i,store.expedition_start,code)
        if r is not None:await show(i,r)
    @group.command(name="status",description="Retrieve your private dossier and current chapter")
    async def status(i:discord.Interaction,code:str):
        r=await call(i,store.expedition_status,code)
        if r is not None:await show(i,r)
    @group.command(name="reveal",description="Share your authored clue with your crew")
    async def reveal(i:discord.Interaction,code:str,chapter:app_commands.Range[int,0,2]):
        r=await call(i,store.expedition_reveal,code,chapter)
        if r is not None:await show(i,r)
    @group.command(name="vote",description="Lock a chapter-specific crew decision")
    async def vote(i:discord.Interaction,code:str,chapter:app_commands.Range[int,0,2],answer:app_commands.Range[int,0,2]):
        r=await call(i,store.expedition_vote,code,chapter,answer)
        if r is not None:await show(i,r)
    @group.command(name="leave",description="Withdraw from an unfinished expedition")
    async def leave(i:discord.Interaction,code:str,confirm:bool=False):
        if not confirm:
            if await begin(i):await send(i,"Use confirm:true to withdraw. Your existing Passport seals remain.")
            return
        r=await call(i,store.expedition_leave,code)
        if r:await send(i,"You left the crew. No penalty. Open /expedition hub.")
    async def show_vault(i,r):
        e=discord.Embed(title="MIRAGE VAULT // "+r["title"],description=r["premise"],color=GOLD)
        e.add_field(name="INVESTIGATION",value=f"{r['inspected']}/4 exhibits examined",inline=False)
        buttons=[]
        for x in r["exhibits"]:
            e.add_field(name=x["label"],value=x["text"] or "SEALED // inspect this exhibit",inline=False)
            if x["text"] is None:
                buttons.append(("Inspect "+chr(65+x["index"]),lambda j,n=x["index"]:inspect.callback(j,r["id"],n)))
        if r["choices"]:
            for n,c in enumerate(r["choices"]):
                e.add_field(name="VERDICT "+chr(65+n),value=c,inline=False)
                buttons.append(("Verdict "+chr(65+n),lambda j,n=n:verdict.callback(j,r["id"],n)))
        if r["complete"]:
            e.add_field(name="VERDICT RECORDED",value=("Supported. " if r["correct"] else "Learning opportunity. ")+r["debrief"],inline=False)
            e.add_field(name="ARCHIVE SEAL",value=r["seal"],inline=False)
        buttons.append(("Vault archive",vault.callback))
        await send(i,embed=e,view=action(i,buttons))
    @group.command(name="vault",description="Open the solo classified evidence archive")
    async def vault(i:discord.Interaction):
        r=await call(i,store.vault_hub)
        if r is None:return
        e=discord.Embed(title="NEXUS // MIRAGE VAULT",color=GOLD,
            description="No crew needed. Inspect the evidence chain, submit your verdict, and discover the case debrief.")
        buttons=[]
        for x in r:
            e.add_field(name=x["title"],value=x["premise"]+f"\n{x['inspected']}/4 exhibits · "+("Resolved" if x["complete"] else "Open"),inline=False)
            buttons.append(("Open "+x["title"],lambda j,id=x["id"]:dossier.callback(j,id)))
        buttons.append(("Constellation",constellation.callback))
        buttons.append(("Crew expeditions",hub.callback))
        await send(i,embed=e,view=action(i,buttons))
    @group.command(name="dossier",description="Open or resume one solo mystery")
    async def dossier(i:discord.Interaction,case:str):
        r=await call(i,store.vault_open,case)
        if r is not None:await show_vault(i,r)
    @group.command(name="inspect",description="Decrypt one classified exhibit")
    async def inspect(i:discord.Interaction,case:str,exhibit:app_commands.Range[int,0,3]):
        r=await call(i,store.vault_inspect,case,exhibit)
        if r is not None:await show_vault(i,r)
    @group.command(name="verdict",description="Record a final evidence-based verdict")
    async def verdict(i:discord.Interaction,case:str,answer:app_commands.Range[int,0,2]):
        r=await call(i,store.vault_answer,case,answer)
        if r is not None:await show_vault(i,r)
    @group.command(name="constellation",description="Discover community-wide permanent fictional lore")
    async def constellation(i:discord.Interaction):
        r=await call(i,store.constellation)
        if r is None:return
        e=discord.Embed(title="SCORPION // THE CONSTELLATION",color=GOLD,
            description=f"{r['contributors']} current opted-in contributors have completed an investigation. No individual rankings.")
        for x in r["nodes"]:
            e.add_field(name=("◆ " if x["unlocked"] else "◇ ")+x["title"],
                value=x["lore"] if x["unlocked"] else f"Milestone: {x['threshold']} distinct investigators",inline=False)
        e.set_footer(text="Previously reached lore milestones remain unlocked. No deadlines or scarcity.")
        await send(i,embed=e,view=action(i,[("Mirage Vault",vault.callback),("Crew expeditions",hub.callback)]))
    async def show_timeline(i,r):
        e=discord.Embed(title="MULTIVERSE // "+r["title"],description=r["premise"],color=GOLD)
        e.add_field(name="TIMELINE TELEMETRY",value=f"Evidence {r['evidence']} · Resilience {r['resilience']} · Capacity {r['capacity']}",inline=False)
        buttons=[]
        if r["history"]:
            e.add_field(name="LAST CONSEQUENCE",value=r["history"][-1]["outcome"],inline=False)
        if r["complete"]:
            e.add_field(name="ENDING",value=r["ending"],inline=False)
            e.set_footer(text="Replay to explore other outcomes. Fictional counters, not financial performance.")
        elif r["abandoned"]:e.add_field(name="TIMELINE CLOSED",value="Start another simulation whenever you like.",inline=False)
        else:
            e.add_field(name=r["scene"],value=r["briefing"],inline=False)
            for c in r["choices"]:
                e.add_field(name=f"OPTION {chr(65+c['index'])}",value=c["label"]+f" · capacity cost {c['cost']}"+("" if c["available"] else " · unavailable"),inline=False)
                if c["available"]:
                    buttons.append(("Choose "+chr(65+c["index"]),lambda j,n=c["index"]:timeline_choice.callback(j,r["id"],r["stage"],n)))
            e.set_footer(text="Use /expedition timeline-abandon to close this run. Choices are locked.")
        buttons.append(("Multiverse hub",multiverse.callback))
        await send(i,embed=e,view=action(i,buttons))
    @group.command(name="multiverse",description="Explore parallel fictional research timelines")
    async def multiverse(i:discord.Interaction):
        r=await call(i,store.multiverse_hub)
        if r is None:return
        e=discord.Embed(title="NEXUS // MULTIVERSE",color=GOLD,description="Explore alternate outcomes with finite analytical capacity. Your decisions are recorded, not simulated after the fact.")
        buttons=[]
        for w in r["worlds"]:
            e.add_field(name=w["title"],value=w["premise"],inline=False)
            buttons.append(("Enter "+w["title"],lambda j,id=w["id"]:timeline_start.callback(j,id)))
        for x in r["runs"]:
            e.add_field(name=x["title"]+" // "+(x.get("ending") or ("Closed" if x["abandoned"] else "Active")),value=x["id"]+f"\nEvidence {x['evidence']} · Resilience {x['resilience']} · Capacity {x['capacity']}",inline=False)
            buttons.append(("Open "+x["id"][:8],lambda j,id=x["id"]:timeline_status.callback(j,id)))
        buttons.append(("Expedition archive",hub.callback))
        e.set_footer(text="Compare two completed runs with /expedition timeline-compare. No XP farming.")
        await send(i,embed=e,view=action(i,buttons))
    @group.command(name="timeline-start",description="Start a new fictional world")
    @app_commands.choices(world=[app_commands.Choice(name=v.title,value=k) for k,v in WORLDS.items()])
    async def timeline_start(i:discord.Interaction,world:str):
        r=await call(i,store.multiverse_start,world)
        if r is not None:await show_timeline(i,r)
    @group.command(name="timeline-status",description="Resume your own timeline")
    async def timeline_status(i:discord.Interaction,run:str):
        r=await call(i,store.multiverse_status,run)
        if r is not None:await show_timeline(i,r)
    @group.command(name="timeline-choice",description="Commit a stage-specific timeline decision")
    async def timeline_choice(i:discord.Interaction,run:str,stage:app_commands.Range[int,0,2],choice:app_commands.Range[int,0,2]):
        r=await call(i,store.multiverse_choose,run,stage,choice)
        if r is not None:await show_timeline(i,r)
    @group.command(name="timeline-compare",description="Compare two of your completed timelines in the same world")
    async def timeline_compare(i:discord.Interaction,first:str,second:str):
        r=await call(i,store.multiverse_compare,first,second)
        if r is None:return
        e=discord.Embed(title="MULTIVERSE // COUNTERFACTUAL REVIEW",color=GOLD,description=r["world"])
        for k in ("first","second"):
            x=r[k]
            e.add_field(name=k.upper()+" // "+x["ending"],value="\n".join(h["choice"] for h in x["history"])+f"\nEvidence {x['evidence']} · Resilience {x['resilience']} · Capacity {x['capacity']}",inline=False)
        e.add_field(name="SECOND MINUS FIRST",value=" · ".join(f"{k} {v:+d}" for k,v in r["delta"].items()),inline=False)
        e.set_footer(text=r["qualification"])
        await send(i,embed=e,view=action(i,[("Multiverse hub",multiverse.callback)]))
    @group.command(name="timeline-abandon",description="Explicitly close an unfinished timeline")
    async def timeline_abandon(i:discord.Interaction,run:str,confirm:bool=False):
        if not confirm:
            if await begin(i):await send(i,"Use confirm:true to abandon this timeline.")
            return
        r=await call(i,store.multiverse_abandon,run)
        if r:await send(i,"Timeline closed. No participation penalty.")
    async def show_oracle(i,r):
        e=discord.Embed(title=r["title"],color=GOLD)
        if r["complete"]:
            e.description=f"Mean expected Brier regret: {r['regret']:.6f} · 50% reference: {r['neutral_regret']:.6f}. Lower is better."
            for n,x in enumerate(r["debrief"],1):
                e.add_field(name=f"QUESTION {n:02d} · {x['estimate']}% vs {x['percent']}%",value=x["explanation"],inline=False)
            e.add_field(name="PASSPORT SEAL",value=r["seal"],inline=False)
            buttons=[("Oracle archive",oracle.callback)]
        else:
            e.description=r["prompt"]
            e.add_field(name="QUESTION",value=f"{r['stage']+1}/{r['total']}",inline=False)
            e.add_field(name="SUBMIT PROBABILITY",value=f"Use /expedition oracle-answer trial:{r['id']} stage:{r['stage']} probability:... (integer 0–100). Answers lock until the final debrief.",inline=False)
            buttons=[("0%",lambda j:oracle_answer.callback(j,r["id"],r["stage"],0)),
                     ("25%",lambda j:oracle_answer.callback(j,r["id"],r["stage"],25)),
                     ("50%",lambda j:oracle_answer.callback(j,r["id"],r["stage"],50)),
                     ("75%",lambda j:oracle_answer.callback(j,r["id"],r["stage"],75)),
                     ("100%",lambda j:oracle_answer.callback(j,r["id"],r["stage"],100))]
        e.set_footer(text="Mathematically authored probabilities · not empirical calibration, investing or wagering.")
        await send(i,embed=e,view=action(i,buttons))
    @group.command(name="oracle",description="Open the probability reasoning trials")
    async def oracle(i:discord.Interaction):
        r=await call(i,store.oracle_hub)
        if r is None:return
        e=discord.Embed(title="NEXUS // ORACLE TRIALS",color=GOLD,description="Six probability problems per trial. Lock every estimate before the mathematical debrief.")
        await send(i,embed=e,view=action(i,[(x["title"].split("//")[-1].strip(),lambda j,k=x["id"]:oracle_open.callback(j,k)) for x in r]))
    @group.command(name="oracle-open",description="Start or resume your probability trial")
    @app_commands.choices(trial=[app_commands.Choice(name=v[0],value=k) for k,v in TRIALS.items()])
    async def oracle_open(i:discord.Interaction,trial:str):
        r=await call(i,store.oracle_open,trial)
        if r is not None:await show_oracle(i,r)
    @group.command(name="oracle-answer",description="Lock your probability estimate for the current question")
    async def oracle_answer(i:discord.Interaction,trial:str,stage:app_commands.Range[int,0,5],probability:app_commands.Range[int,0,100]):
        r=await call(i,store.oracle_answer,trial,stage,probability)
        if r is not None:await show_oracle(i,r)
    from .world_ui import register_world
    world=register_world(group,guild,store,operators,grok)
    from .odyssey_ui import register_odyssey
    register_odyssey(tree,group,guild,store)
    return group

"""Discord-native expedition controller. Every private button is actor-bound."""
import asyncio
import discord
from discord import app_commands
from .navigation import ActionView
from .expedition_catalog import EPISODES

GOLD=0xD4AF37

def register_expeditions(tree,guild,store):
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
        for room in available:
            e.add_field(name="RECRUITING // "+room["title"],value=f"{room['code']} · {room['participants']}/3 analysts",inline=False)
            buttons.append(("Join "+room["code"],lambda j,code=room["code"]:join.callback(j,code)))
        for room in r["mine"][:2]:
            e.add_field(name="YOUR DOSSIER // "+room["title"],value=f"{room['code']} · {room['state']} · {room['correct']} supported decisions",inline=False)
            buttons.append(("Open "+room["code"],lambda j,code=room["code"]:status.callback(j,code)))
        buttons.extend([("Mirage Vault",vault.callback),("Constellation",constellation.callback)])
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
    return group

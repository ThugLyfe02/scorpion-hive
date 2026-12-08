"""One grouped Discord surface for the cross-experience campaign and Relay."""
import asyncio
import discord
from discord import app_commands
from .navigation import ActionView
from .odyssey import LABS

GOLD=0xD4AF37
DESTINATIONS={"missions":("mission",None),"vault":("expedition","vault"),
    "multiverse":("expedition","multiverse"),"oracle":("expedition","oracle"),
    "tribunal":("world","tribunal"),"expedition":("expedition","hub")}

def register_odyssey(tree,parent,guild,store):
    group=app_commands.Group(name="odyssey",description="Cross-experience campaign and cooperative Signal Relay")
    parent.add_command(group)
    async def begin(i):
        if i.guild_id!=guild.id or i.user.bot:
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text=None,**kw):
        await i.followup.send(content=text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none(),**kw)
    async def call(i,fn,*args):
        if not await begin(i):return None
        try:return await asyncio.to_thread(fn,str(i.user.id),*args)
        except ValueError as e:await send(i,str(e));return None
        except Exception:await send(i,"The archive is unavailable. Refresh before trying again.");return None
    def view(i,items):return ActionView(i.user.id,guild.id,items)
    def embed(title,description=""):return discord.Embed(title=title,description=description,color=GOLD)
    def destination(source):
        root,sub=DESTINATIONS[source]
        if root=="world":cmd=parent.get_command("world")
        else:cmd=tree.get_command(root,guild=guild)
        if sub:cmd=cmd.get_command(sub) if isinstance(cmd,app_commands.Group) else None
        return cmd.callback if cmd else None
    def numeric_modal(i,fmt,callback):
        actor=str(i.user.id)
        class AnswerModal(discord.ui.Modal,title="Lock your numeric answer"):
            answer=discord.ui.TextInput(label="Answer",placeholder="1/2" if fmt=="fraction" else "42",max_length=32)
            async def on_submit(self,j):
                if str(j.user.id)!=actor or j.guild_id!=guild.id or j.user.bot:
                    await j.response.send_message("This answer form belongs to another member.",ephemeral=True);return
                await callback(j,str(self.answer.value))
        return AnswerModal()
    async def show_campaign(i,r):
        e=embed("ODYSSEY // THE LOST ARCHIVE","Recover six checkpoints through the existing experiences. Unlock six generated research locks and then the two-person Signal Relay.")
        buttons=[]
        for x in r["chapters"]:
            e.add_field(name=("◆ " if x["claimed"] else "◇ ")+x["title"],value=x["description"]+" · "+("Recovered" if x["claimed"] else "Ready to recover" if x["ready"] else "Unresolved"),inline=False)
            if x["ready"] and not x["claimed"]:
                buttons.append(("Recover "+x["id"],lambda j,k=x["id"]:claim.callback(j,k)))
            elif not x["claimed"]:
                target=destination(x["source"])
                if target:buttons.append(("Explore "+x["id"],target))
        e.add_field(name="THE REASONING LAB",value=f"{sum(x['complete'] for x in r['puzzles'])}/6 locks evaluated · "+("Open" if r["lab_ready"] else "Requires all checkpoints"),inline=False)
        if r["lab_ready"]:buttons.append(("Reasoning Lab",lab.callback))
        if r["seal"]:
            e.add_field(name="ODYSSEY SEAL",value="Archive Voyager · Signal Relay available.",inline=False)
            buttons.append(("Signal Relay",relay.callback))
        buttons.append(("Refresh campaign",hub.callback))
        await send(i,embed=e,view=view(i,buttons))
    @group.command(name="hub",description="Open your personal cross-experience campaign")
    async def hub(i:discord.Interaction):
        r=await call(i,store.odyssey)
        if r is not None:await show_campaign(i,r)
    @group.command(name="claim",description="Recover a checkpoint backed by canonical completion evidence")
    async def claim(i:discord.Interaction,chapter:str):
        r=await call(i,store.odyssey_claim,chapter)
        if r is not None:await show_campaign(i,r)
    @group.command(name="lab",description="Inspect your generated numeric reasoning locks")
    async def lab(i:discord.Interaction):
        r=await call(i,store.odyssey)
        if r is None:return
        if not r["lab_ready"]:return await send(i,"Recover all six checkpoints first.",view=view(i,[("ODYSSEY",hub.callback)]))
        e=embed("ODYSSEY // REASONING LAB","Each puzzle variant is generated once for your record. First valid numeric answers lock; debriefs explain the reasoning.")
        buttons=[]
        for x in r["puzzles"]:
            e.add_field(name=x["id"].upper(),value="Evaluated" if x["complete"] else "In progress" if x["started"] else "Unopened")
            buttons.append(("Open "+x["id"],lambda j,k=x["id"]:puzzle.callback(j,k)))
        buttons.append(("Recovery Lab",recovery.callback))
        buttons.append(("ODYSSEY",hub.callback))
        await send(i,embed=e,view=view(i,buttons))
    async def show_puzzle(i,r):
        e=embed("ODYSSEY // "+r["title"],r["prompt"]);buttons=[]
        if r["complete"]:
            e.add_field(name="DEBRIEF",value=("Supported" if r["correct"] else "Learning opportunity")+f"\nSubmitted: {r['submitted']}\nSolution: {r['solution']}\n"+r["explanation"],inline=False)
        else:
            e.add_field(name="ANSWER FORMAT",value=r["format"]+" · first valid answer locks.",inline=False)
            async def form(j):
                await j.response.send_modal(numeric_modal(j,r["format"],lambda k,v:answer.callback(k,r["kind"],v)))
            buttons.append(("Enter answer",form))
        buttons.append(("Reasoning Lab",lab.callback))
        await send(i,embed=e,view=view(i,buttons))
    @group.command(name="puzzle",description="Open or resume one generated reasoning lock")
    async def puzzle(i:discord.Interaction,kind:str):
        r=await call(i,store.odyssey_open,kind)
        if r is not None:await show_puzzle(i,r)
    @group.command(name="answer",description="Lock a numeric answer for your reasoning puzzle")
    async def answer(i:discord.Interaction,kind:str,value:str):
        r=await call(i,store.odyssey_answer,kind,value)
        if r is not None:await show_puzzle(i,r)
    async def show_relay(i,r):
        e=embed("SIGNAL RELAY // "+r["state"].upper(),f"Crew code: {r['code']} · {r['participants']}/2 analysts · {r['role']}");buttons=[]
        if r["history"]:
            h=r["history"][-1];e.add_field(name="LAST TRANSMISSION",value=("Both answers supported. " if h["supported"] else "No jointly supported conclusion. ")+h["explanation"]+" Solution: "+h["solution"],inline=False)
        if r["expired"] or r["state"]=="closed":
            e.add_field(name="RELAY CLOSED",value="No penalty. Start another relay at your own pace.",inline=False)
        elif r["state"]=="lobby":
            e.add_field(name="RECRUITING",value="Share this code with another ODYSSEY graduate, who can join from the relay hub.",inline=False)
        elif r["state"]=="complete":
            e.add_field(name="SIGNAL RESTORED",value=f"{r['supported']}/3 jointly supported rounds · Relay Architect seal recorded.",inline=False)
        else:
            e.add_field(name=r["title"],value=r["prompt"],inline=False)
            e.add_field(name="EYES ONLY",value=r["private_clue"],inline=False)
            e.add_field(name="SHARED EVIDENCE",value="\n".join(x["role"]+": "+x["clue"] for x in r["shared"]) or "No shared fragments.",inline=False)
            e.add_field(name="ROUND",value=f"{r['stage']+1}/3 · {r['locked']}/2 answers locked",inline=False)
            if not r["revealed"]:buttons.append(("Share fragment",lambda j:reveal.callback(j,r["code"],r["stage"])))
            if r["ready"] and not r["answered"]:
                async def form(j):
                    await j.response.send_modal(numeric_modal(j,r["format"],lambda k,v:relay_answer.callback(k,r["code"],r["stage"],v)))
                buttons.append(("Lock answer",form))
            elif r["answered"]:e.add_field(name="DECISION LOCKED",value="Awaiting your partner. Refresh to see the next round.",inline=False)
        buttons.extend([("Refresh relay",lambda j:status.callback(j,r["code"])),("Relay hub",relay.callback)])
        await send(i,embed=e,view=view(i,buttons))
    @group.command(name="relay",description="Open the two-person finale")
    async def relay(i:discord.Interaction):
        r=await call(i,store.relay_hub)
        if r is None:return
        if not r["eligible"]:return await send(i,"Complete ODYSSEY to enter the cooperative finale.",view=view(i,[("ODYSSEY",hub.callback)]))
        e=embed("SIGNAL RELAY","Two investigators. Three distributed locks. Neither member holds the full evidence.")
        buttons=[("Create relay",create.callback)]
        for x in r["rooms"][:3]:
            e.add_field(name="Recruiting relay",value=x["code"])
            buttons.append(("Join "+x["code"],lambda j,k=x["code"]:join.callback(j,k)))
        for x in r["mine"][:3]:
            e.add_field(name="Your relay",value=x["code"]+" · "+x["state"])
            buttons.append(("Open "+x["code"],lambda j,k=x["code"]:status.callback(j,k)))
        buttons.append(("ODYSSEY",hub.callback))
        await send(i,embed=e,view=view(i,buttons))
    @group.command(name="relay-create",description="Create a two-person Signal Relay")
    async def create(i:discord.Interaction):
        r=await call(i,store.relay_create)
        if r is not None:await show_relay(i,r)
    @group.command(name="relay-join",description="Join an open relay by code")
    async def join(i:discord.Interaction,code:str):
        r=await call(i,store.relay_join,code)
        if r is not None:await show_relay(i,r)
    @group.command(name="relay-status",description="Refresh your private relay dossier")
    async def status(i:discord.Interaction,code:str):
        r=await call(i,store.relay_status,code)
        if r is not None:await show_relay(i,r)
    @group.command(name="relay-reveal",description="Share your private authored evidence fragment")
    async def reveal(i:discord.Interaction,code:str,stage:app_commands.Range[int,0,2]):
        r=await call(i,store.relay_reveal,code,stage)
        if r is not None:await show_relay(i,r)
    @group.command(name="relay-answer",description="Lock your numeric relay answer after both fragments are shared")
    async def relay_answer(i:discord.Interaction,code:str,stage:app_commands.Range[int,0,2],value:str):
        r=await call(i,store.relay_answer,code,stage,value)
        if r is not None:await show_relay(i,r)
    @group.command(name="relay-close",description="Close an unfinished relay without penalty")
    async def close(i:discord.Interaction,code:str,confirm:bool=False):
        if not confirm:
            if await begin(i):await send(i,"Use confirm:true to close the unfinished relay.")
            return
        r=await call(i,store.relay_close,code)
        if r:await send(i,"Relay closed.")
    @group.command(name="recovery",description="Revisit missed concepts using a distinct generated variant")
    async def recovery(i:discord.Interaction):
        r=await call(i,store.odyssey_recovery)
        if r is None:return
        e=embed("ANTIBODY // RECOVERY LAB",f"{r['recovered']}/{len(r['cases'])} missed concepts recovered on a second variant. Original decisions remain unchanged.")
        buttons=[]
        for x in r["cases"]:
            e.add_field(name=x["title"],value="Recovered" if x["recovered"] else "Evaluated; further study recommended" if x["complete"] else "Ready for a new variant",inline=False)
            buttons.append(("Review "+x["kind"],lambda j,k=x["kind"]:recovery_open.callback(j,k)))
        buttons.append(("Reasoning Lab",lab.callback))
        e.set_footer(text=r["qualification"])
        await send(i,embed=e,view=view(i,buttons))
    async def show_recovery(i,r):
        e=embed("ANTIBODY // "+r["title"],r["prompt"]);buttons=[]
        if r["complete"]:e.add_field(name="REVIEW",value=("Supported" if r["correct"] else "Learning opportunity")+f"\nSolution: {r['solution']}\n"+r["explanation"],inline=False)
        else:
            async def form(j):
                await j.response.send_modal(numeric_modal(j,r["format"],lambda k,v:recovery_answer.callback(k,r["kind"],v)))
            buttons.append(("Enter recovery answer",form))
        buttons.append(("Recovery Lab",recovery.callback))
        await send(i,embed=e,view=view(i,buttons))
    @group.command(name="recovery-open",description="Open the locked second variant of a missed concept")
    async def recovery_open(i:discord.Interaction,kind:str):
        r=await call(i,store.recovery_open,kind)
        if r is not None:await show_recovery(i,r)
    @group.command(name="recovery-answer",description="Record the one allowed answer to the recovery variant")
    async def recovery_answer(i:discord.Interaction,kind:str,value:str):
        r=await call(i,store.recovery_answer,kind,value)
        if r is not None:await show_recovery(i,r)
    from .referral_ui import register_referrals
    register_referrals(group,guild,store)
    from .arcade_ui import register_arcade
    register_arcade(group,guild,store)
    return group

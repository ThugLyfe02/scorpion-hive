"""Discord entry points for the linked Terminal and cooperative events."""
import asyncio
import discord
from discord import app_commands
from .navigation import ActionView

def register_linked(tree,guild,operators,store,terminal_enabled=False):
    async def begin(i,admin=False):
        if i.guild_id!=guild.id or i.user.bot or (admin and i.user.id not in operators):
            await i.response.send_message("Not authorized.",ephemeral=True)
            return False
        await i.response.defer(ephemeral=True)
        return True
    async def send(i,text=None,**kwargs):
        await i.followup.send(content=text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none(),**kwargs)
    async def call(i,fn,*args):
        try:return True,await asyncio.to_thread(fn,*args)
        except ValueError as exc:
            await send(i,str(exc));return False,None

    @tree.command(name="terminal-link",description="Generate a private single-use Terminal pairing code",guild=guild)
    async def link(i:discord.Interaction):
        if not await begin(i):return
        if not terminal_enabled:return await send(i,"Linked Terminal is not enabled. /nexus still works.")
        ok,code=await call(i,store.issue_pair,str(i.user.id))
        if ok:await send(i,"Open the official Scorpion Terminal and enter this code in Linked Member. Expires in two minutes. Do not share it or paste into a channel.\n`"+code+"`")

    @tree.command(name="terminal-revoke",description="Revoke your linked Terminal session and pending codes",guild=guild)
    async def revoke(i:discord.Interaction):
        if not await begin(i):return
        await asyncio.to_thread(store.revoke_terminal,str(i.user.id))
        await send(i,"Terminal access revoked.")

    @tree.command(name="intelligence-dna",description="See your private topic-level assessment evidence",guild=guild)
    async def dna(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.dna,str(i.user.id))
        if not ok:return
        e=discord.Embed(title="INTELLIGENCE DNA",color=0xD4AF37)
        for topic,r in rows.items():
            e.add_field(name=topic.title(),value=f"Foundations {r['initial_correct']}/{r['initial_attempted']} · Transfer {r['transfer_correct']}/{r['transfer_attempted']}",inline=False)
        if not rows:e.description="No assessment evidence yet. Start with /mission."
        e.set_footer(text="Small samples · educational evidence, not an intelligence or trading credential")
        await send(i,embed=e)

    @tree.command(name="genesis-atlas",description="Explore consented research findings and released lesson descendants",guild=guild)
    async def atlas(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.atlas)
        if not ok:return
        e=discord.Embed(title="GENESIS ATLAS // KNOWLEDGE LINEAGE",color=0xD4AF37)
        for r in rows[:5]:
            e.add_field(name=f"Finding #{r['id']}",value=r["claim"]+"\n"+("→ Lesson #"+str(r["lesson"]["id"])+": "+r["lesson"]["title"] if r["lesson"] else "No active lesson descendant."),inline=False)
        if not rows:e.description="No consented qualified findings yet."
        await send(i,embed=e)

    @tree.command(name="war-create",description="Operator: open a shared fictional market crisis exercise",guild=guild)
    async def create(i:discord.Interaction,code:str,title:str,minutes:app_commands.Range[int,5,120]):
        if not await begin(i,True):return
        ok,_=await call(i,store.create_room,code,title,minutes)
        if ok:await send(i,f"Room created. Members use /war-rooms or /war-join code:{code}.")

    @tree.command(name="war-rooms",description="Browse open cooperative exercises",guild=guild)
    async def rooms(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.open_rooms)
        if not ok:return
        e=discord.Embed(title="WAR ROOM // OPEN EXERCISES",color=0xD4AF37)
        actions=[]
        for r in rows[:5]:
            e.add_field(name=r["code"],value=f"{r['title']} · closes <t:{int(r['closes'])}:R>",inline=False)
            actions.append(("Join "+r["code"],lambda interaction,code=r["code"]:join.callback(interaction,code)))
        if not rows:e.description="No open sessions yet. Try /black-swan for individual practice."
        await send(i,embed=e,**({"view":ActionView(i.user.id,guild.id,actions)} if actions else {}))

    async def show(i,r):
        e=discord.Embed(title="WAR ROOM // "+r["title"],color=0xD4AF37,description=r["role"]+"\n"+r["clue"])
        e.add_field(name="Shared state",value=f"{r['votes']}/{r['participants']} decisions recorded")
        if r["closed"]:
            e.add_field(name="Decision distribution",value="\n".join(f"{n+1}. {c}: {r['tally'][n]}" for n,c in enumerate(r["choices"])),inline=False)
            e.add_field(name="Debrief",value=r["debrief"],inline=False)
        actions=[]
        if not r["voted"] and not r["expired"] and not r["closed"]:
            for n,c in enumerate(r["choices"]):
                e.add_field(name=f"Option {n+1}",value=c,inline=False)
                actions.append((f"Choose {n+1}",lambda interaction,n=n:vote.callback(interaction,r["code"],n)))
        actions.append(("Refresh room",lambda interaction:status.callback(interaction,r["code"])))
        e.set_footer(text="Fictional collaborative exercise · no wagering or trading")
        await send(i,embed=e,view=ActionView(i.user.id,guild.id,actions))

    @tree.command(name="war-join",description="Join a shared crisis exercise and receive a private briefing",guild=guild)
    async def join(i:discord.Interaction,code:str):
        if not await begin(i):return
        ok,r=await call(i,store.join_room,str(i.user.id),code)
        if ok:await show(i,r)

    @tree.command(name="war-status",description="Refresh your cooperative exercise",guild=guild)
    async def status(i:discord.Interaction,code:str):
        if not await begin(i):return
        ok,r=await call(i,store.room_status,str(i.user.id),code)
        if ok:await show(i,r)

    @tree.command(name="war-vote",description="Lock a single educational decision in your room",guild=guild)
    async def vote(i:discord.Interaction,code:str,choice:app_commands.Range[int,0,2]):
        if not await begin(i):return
        ok,r=await call(i,store.vote_room,str(i.user.id),code,choice)
        if ok:await show(i,r)

    @tree.command(name="war-close",description="Operator: resolve a room and reveal aggregate results",guild=guild)
    async def close(i:discord.Interaction,code:str):
        if not await begin(i,True):return
        ok,r=await call(i,store.close_room,code)
        if ok:await send(i,"Room closed." if r else "Already closed.")

    @tree.command(name="founder-create",description="Operator: publish an upcoming research discussion",guild=guild)
    async def founder_create(i:discord.Interaction,code:str,title:str,agenda:str,starts_unix:int):
        if not await begin(i,True):return
        ok,_=await call(i,store.founder_create,code,title,agenda,starts_unix)
        if ok:await send(i,"Research discussion added to the Founder's Table board.")

    @tree.command(name="founder-cancel",description="Operator: cancel a research discussion listing",guild=guild)
    async def founder_cancel(i:discord.Interaction,code:str):
        if not await begin(i,True):return
        ok,_=await call(i,store.founder_cancel,code)
        if ok:await send(i,"Listing cancelled.")

    @tree.command(name="founders-table",description="Discover upcoming founder-led research discussions",guild=guild)
    async def events(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.founder_events)
        if not ok:return
        e=discord.Embed(title="FOUNDER'S TABLE",color=0xD4AF37)
        for r in rows:e.add_field(name=r["title"],value=f"<t:{int(r['starts'])}:F>\n{r['agenda']}",inline=False)
        if not rows:e.description="No upcoming discussions have been published."
        await send(i,embed=e)

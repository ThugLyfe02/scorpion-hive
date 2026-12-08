"""Generation XI Discord experiences, grouped to preserve command budgets."""
import asyncio
import discord
from discord import app_commands
from .navigation import ActionView

def register_world(group,guild,store,operators=(),grok=None):
    world=app_commands.Group(name="world",description="Civilization, Tribunal, Olympiad and Infinite Archive")
    group.add_command(world)
    operators=frozenset(operators)
    async def begin(i,admin=False):
        if i.guild_id!=guild.id or i.user.bot or (admin and i.user.id not in operators):
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text=None,**kwargs):
        await i.followup.send(content=text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none(),**kwargs)
    async def call(i,fn,*args,admin=False,actor=True):
        if not await begin(i,admin):return None
        try:return await asyncio.to_thread(fn,*((str(i.user.id),)+args if actor else args))
        except ValueError as e:
            if str(e)=="Initialize your optional profile first.":
                await send(i,"Choose a division with /nexus before entering the Living Archive.")
                return None
            await send(i,str(e));return None
        except Exception:await send(i,"Experience unavailable; refresh before trying again.");return None
    def view(i,buttons):return ActionView(i.user.id,guild.id,buttons)
    def embed(title,description=""):return discord.Embed(title=title,description=description,color=0xD4AF37)
    async def render_city(i,r):
        e=embed("CIVILIZATION // THE LIVING ARCHIVE","Build a fictional research institution using completed experiences. Every distinct investigator counts once per district.")
        buttons=[]
        for x in r["districts"]:
            e.add_field(name=("◆ " if x["unlocked"] else "◇ ")+x["title"],value=x["description"]+f"\n{x['support']}/{x['threshold']} supporters · "+("Contributed" if x["contributed"] else "Eligible" if x["eligible"] else "Complete prerequisite experience"),inline=False)
            if x["eligible"] and not x["contributed"]:buttons.append(("Support "+x["id"],lambda j,k=x["id"]:support.callback(j,k)))
        # District dispatches are available from the direct grouped command.
        e.add_field(name="UNLOCKED CONTENT",value="Use /expedition district with an unlocked district ID to play its recovered transmission.",inline=False)
        buttons.extend([("Tribunal",tribunal.callback),("Olympiad",olympiad.callback),("Infinite Archive",archive.callback),("Collective discovery",discovery.callback)])
        odyssey=group.get_command("odyssey")
        if odyssey:buttons.append(("ODYSSEY",odyssey.get_command("hub").callback))
        e.set_footer(text="Oracle → Observatory · Multiverse → Citadel · Tribunal → Forum · Vault → Atlas")
        await send(i,embed=e,view=view(i,buttons))
    @world.command(name="city",description="Inspect the evolving community research institution")
    async def city(i:discord.Interaction):
        r=await call(i,store.civilization)
        if r is not None:await render_city(i,r)
    @world.command(name="support",description="Contribute one verified learning accomplishment to a district")
    async def support(i:discord.Interaction,district:str):
        r=await call(i,store.city_support,district)
        if r is not None:await render_city(i,r)
    async def render_hearing(i,r):
        e=embed("TRIBUNAL // THE COUNCIL",r["claim"]);buttons=[]
        if r["complete"]:
            e.add_field(name="EVIDENCE / DISSENT / DISPOSITION",value=f"{r['supported']}/3 supported decisions\n"+r["debrief"],inline=False)
            for x in r["review"]:e.add_field(name=x["stage"],value="Selected: "+x["selected"]+"\nSupported: "+x["supported"],inline=False)
            buttons.append(("Civilization",city.callback))
        else:
            e.add_field(name=f"STAGE {r['stage']+1}/3",value=r["stage_title"],inline=False)
            for n,c in enumerate(r["choices"]):
                e.add_field(name=chr(65+n),value=c,inline=False)
                buttons.append(("Select "+chr(65+n),lambda j,n=n:hearing_choice.callback(j,r["id"],r["stage"],n)))
        buttons.append(("Tribunal archive",tribunal.callback))
        await send(i,embed=e,view=view(i,buttons))
    @world.command(name="tribunal",description="Examine fictional claims and defend an evidence-based disposition")
    async def tribunal(i:discord.Interaction):
        r=await call(i,store.tribunal_hub)
        if r is None:return
        e=embed("TRIBUNAL // HEARINGS","Choose evidence, identify dissent and issue a bounded decision.")
        for x in r:e.add_field(name=x["id"],value=x["claim"]+(" · resolved" if x["complete"] else ""),inline=False)
        await send(i,embed=e,view=view(i,[("Open "+x["id"],lambda j,k=x["id"]:hearing.callback(j,k)) for x in r]))
    @world.command(name="hearing",description="Start or resume a three-stage hearing")
    async def hearing(i:discord.Interaction,case:str):
        r=await call(i,store.tribunal_open,case)
        if r is not None:await render_hearing(i,r)
    @world.command(name="hearing-choice",description="Lock an evidence, dissent or disposition choice")
    async def hearing_choice(i:discord.Interaction,case:str,stage:app_commands.Range[int,0,2],choice:app_commands.Range[int,0,2]):
        r=await call(i,store.tribunal_choose,case,stage,choice)
        if r is not None:await render_hearing(i,r)
    async def render_event(i,r):
        e=embed("GENESIS OLYMPIAD // "+r["title"]);buttons=[]
        e.add_field(name="EVENT",value=f"{r['code']} · {r['stage']}/{r['total']} submitted · alias {r['alias']}",inline=False)
        if r["cancelled"]:e.description="Event cancelled. No competitive result."
        elif r["closed"]:
            e.description=f"Score: {r['score']}/{r['total']}"
            for x in r["debrief"]:e.add_field(name=x["topic"],value=x["prompt"]+"\nYour answer: "+x["your_answer"]+"\nCorrect: "+x["correct"]+"\n"+x["explanation"],inline=False)
            buttons.append(("Opt-in standings",lambda j:results.callback(j,r["code"])))
            if grok and r["complete"]:e.add_field(name="NEMESIS LIVE",value="Use /expedition world duel with the event code, question index 0–5 and explicit consent.",inline=False)
        elif r["complete"]:e.description="All answers locked. Results become available at event close."
        else:
            e.description=r["prompt"]
            for n,c in enumerate(r["choices"]):
                e.add_field(name=chr(65+n),value=c,inline=False)
                buttons.append(("Choose "+chr(65+n),lambda j,n=n:event_answer.callback(j,r["code"],r["stage"],n)))
        if not r["cancelled"]:
            buttons.append(("Hide my alias" if r["visible"] else "Share anonymous alias",lambda j:visibility.callback(j,r["code"],not r["visible"])))
        buttons.append(("Refresh event",lambda j:event_open.callback(j,r["code"])))
        buttons.append(("Olympiad hub",olympiad.callback))
        e.set_footer(text="Authored, unproctored educational competition · no prizes or wagering")
        await send(i,embed=e,view=view(i,buttons))
    @world.command(name="olympiad",description="Find founder-published intellectual competitions")
    async def olympiad(i:discord.Interaction):
        r=await call(i,store.olympiad_hub)
        if r is None:return
        e=embed("GENESIS OLYMPIAD","Six locked challenges. Private by default. Opt-in anonymous standings after close.")
        buttons=[]
        for x in r[:9]:
            e.add_field(name=x["title"],value=f"{x['code']} · closes <t:{int(x['closes'])}:f>"+(" · cancelled" if x["cancelled"] else ""),inline=False)
            buttons.append(("Open "+x["code"],lambda j,k=x["code"]:event_open.callback(j,k)))
        buttons.append(("Civilization",city.callback))
        await send(i,embed=e,view=view(i,buttons))
    @world.command(name="event-open",description="Join or resume a founder-published event")
    async def event_open(i:discord.Interaction,code:str):
        r=await call(i,store.olympiad_join,code)
        if r is not None:await render_event(i,r)
    @world.command(name="event-answer",description="Lock an Olympiad answer")
    async def event_answer(i:discord.Interaction,code:str,stage:app_commands.Range[int,0,5],choice:app_commands.Range[int,0,2]):
        r=await call(i,store.olympiad_answer,code,stage,choice)
        if r is not None:await render_event(i,r)
    @world.command(name="event-publish",description="Founder: publish a scheduled six-question Olympiad")
    async def event_publish(i:discord.Interaction,code:str,title:str,minutes:app_commands.Range[int,15,10080],confirm:bool=False):
        if not await begin(i,True):return
        if not confirm:return await send(i,"Run with confirm:true to publish the event in the hub.")
        try:await asyncio.to_thread(store.olympiad_publish,code,title,minutes)
        except ValueError as e:return await send(i,str(e))
        await send(i,"Olympiad published in the hub. No unsolicited announcement sent.")
    @world.command(name="event-cancel",description="Founder: cancel an open Olympiad")
    async def event_cancel(i:discord.Interaction,code:str,confirm:bool=False):
        if not await begin(i,True):return
        if not confirm:return await send(i,"Use confirm:true.")
        try:await asyncio.to_thread(store.olympiad_cancel,code)
        except ValueError as e:return await send(i,str(e))
        await send(i,"Event cancelled.")
    @world.command(name="event-results",description="Inspect anonymous opt-in results after event close")
    async def results(i:discord.Interaction,code:str):
        r=await call(i,store.olympiad_results,code)
        if r is None:return
        e=embed("GENESIS OLYMPIAD // RESULTS",r["title"]+"\n"+("\n".join(f"#{x['rank']} · {x['alias']} · {x['score']}/{r['total']}" for x in r["standings"]) or "No opted-in completed entries."))
        e.set_footer(text=r["qualification"])
        await send(i,embed=e)
    @world.command(name="event-visibility",description="Choose anonymous standings visibility")
    async def visibility(i:discord.Interaction,code:str,visible:bool):
        if not await begin(i):return
        try:await asyncio.to_thread(store.olympiad_visibility,str(i.user.id),code,visible)
        except ValueError as e:return await send(i,str(e))
        await send(i,"Visibility updated. Refresh your event.")
    @world.command(name="duel",description="Challenge Grok on one completed closed Olympiad question")
    async def duel(i:discord.Interaction,code:str,question:app_commands.Range[int,0,5],consent:bool=False):
        if not await begin(i):return
        if not grok:return await send(i,"Live provider is disabled; no simulated response supplied.")
        if not consent:return await send(i,"With consent:true, only a fixed question and choices are sent to xAI. One request; no rerolls.")
        try:r=await asyncio.to_thread(grok.olympiad_duel,str(i.user.id),code,question)
        except ValueError as e:return await send(i,str(e))
        await send(i,f"NEMESIS LIVE · {r['model']} · Human correct: {r['human_correct']} · Model correct: {r['model_correct']} · State: {r['state']}. Single authored question.")
    @world.command(name="duel-result",description="Retrieve a recorded AI duel without new inference")
    async def duel_result(i:discord.Interaction,code:str,question:app_commands.Range[int,0,5]):
        if not await begin(i):return
        if not grok:return await send(i,"Live provider disabled.")
        try:r=await asyncio.to_thread(grok.olympiad_duel_result,str(i.user.id),code,question)
        except ValueError as e:return await send(i,str(e))
        await send(i,str(r))
    async def render_challenge(i,r):
        e=embed("INFINITE ARCHIVE // "+r["title"],r["prompt"]);buttons=[]
        if r["complete"]:e.add_field(name="DEBRIEF",value=("Supported. " if r["correct"] else "Learning opportunity. ")+r["explanation"],inline=False)
        else:
            for n,c in enumerate(r["choices"]):
                e.add_field(name=chr(65+n),value=c,inline=False)
                buttons.append(("Choose "+chr(65+n),lambda j,n=n:challenge_answer.callback(j,r["id"],n)))
        buttons.append(("Infinite Archive",archive.callback))
        await send(i,embed=e,view=view(i,buttons))
    @world.command(name="archive",description="Browse independently reviewed member-created challenges")
    async def archive(i:discord.Interaction):
        r=await call(i,store.archive_hub)
        if r is None:return
        e=embed("INFINITE ARCHIVE","Create a permanent educational challenge. Two independent founders must approve its exact content. FOUNDRY world-code submissions are available in the linked Terminal.")
        buttons=[]
        for x in r["published"][:8]:
            e.add_field(name=x["title"],value=x["id"]+(" · completed" if x["completed"] else ""),inline=False)
            buttons.append(("Play "+x["id"][:8],lambda j,k=x["id"]:challenge.callback(j,k)))
        for x in r["mine"]:e.add_field(name="Your draft: "+x["title"],value=x["id"]+" · "+x["state"],inline=False)
        buttons.append(("Collective discovery",discovery.callback))
        buttons.append(("Civilization",city.callback))
        await send(i,embed=e,view=view(i,buttons))
    @world.command(name="create",description="Submit an original educational challenge for founder review")
    async def create(i:discord.Interaction,title:str,prompt:str,choice_a:str,choice_b:str,choice_c:str,answer:app_commands.Range[int,0,2],explanation:str,consent:bool=False):
        r=await call(i,store.archive_submit,title,prompt,(choice_a,choice_b,choice_c),answer,explanation,consent)
        if r is not None:await send(i,f"Pending independent review. ID {r['id']} · digest {r['digest']}.")
    @world.command(name="creator-queue",description="Founder: inspect the next pending creation IDs")
    async def queue(i:discord.Interaction,worlds:bool=False,maps:bool=False):
        r=await call(i,store.studio_queue if maps else store.foundry_queue if worlds else store.archive_queue,operators,admin=True)
        if r is not None:await send(i,"\n".join(f"{x['id']} · {x['title']} · {x['digest']}" for x in r) or "No pending drafts.")
    @world.command(name="creator-inspect",description="Founder: inspect exact proposed content and digest")
    async def inspect(i:discord.Interaction,id:str):
        if id.startswith("map-"):
            r=await call(i,store.studio_inspect,id,operators,admin=True)
            if r is not None:
                import json
                p=r["content"];e=embed("STUDIO // "+p["title"],"Review the exact map JSON; import into local Studio to playtest.")
                e.add_field(name="GEOMETRY",value=json.dumps(p["map"],separators=(",",":")),inline=False)
                e.add_field(name="QUALIFICATION",value=str(p["qualification"]),inline=False)
                e.set_footer(text=r["digest"]);await send(i,embed=e)
            return
        if id.startswith("world-"):
            r=await call(i,store.foundry_inspect,id,operators,admin=True)
            if r is not None:
                p=r["content"];e=embed("FOUNDRY // "+p["title"],f"Generator: {p['generator']}\nWorld code: {p['seed']}\nPlay the exact seed in RIFT before reviewing. Approval is publication consent, not a verified win.")
                e.set_footer(text=r["digest"]);await send(i,embed=e)
            return
        r=await call(i,store.archive_inspect,id,operators,admin=True)
        if r is not None:
            p=r["content"];e=embed(p["title"],p["prompt"])
            e.add_field(name="OPTIONS",value="\n".join(p["choices"]),inline=False)
            e.add_field(name="ANSWER / EXPLANATION",value=f"{p['answer']}\n"+p["explanation"],inline=False)
            e.set_footer(text=r["digest"]);await send(i,embed=e)
    @world.command(name="creator-review",description="Founder: approve or reject the exact inspected challenge")
    async def review(i:discord.Interaction,id:str,digest:str,verdict:str):
        r=await call(i,store.studio_review if id.startswith("map-") else store.foundry_review if id.startswith("world-") else store.archive_review,id,digest,verdict,operators,admin=True)
        if r is not None:await send(i,f"State {r['state']} · approvals {r['approvals']}/2.")
    @world.command(name="creator-withdraw",description="Withdraw your own challenge from publication")
    async def withdraw(i:discord.Interaction,id:str,confirm:bool=False):
        if not confirm:
            if await begin(i):await send(i,"Use confirm:true to withdraw.")
            return
        r=await call(i,store.studio_withdraw if id.startswith("map-") else store.foundry_withdraw if id.startswith("world-") else store.archive_withdraw,id)
        if r:await send(i,"Challenge withdrawn.")
    @world.command(name="challenge",description="Play one published community challenge")
    async def challenge(i:discord.Interaction,id:str):
        r=await call(i,store.archive_play,id)
        if r is not None:await render_challenge(i,r)
    @world.command(name="challenge-answer",description="Record one answer to a published community challenge")
    async def challenge_answer(i:discord.Interaction,id:str,answer:app_commands.Range[int,0,2]):
        r=await call(i,store.archive_answer,id,answer)
        if r is not None:await render_challenge(i,r)
    @world.command(name="discovery",description="Inspect evidence-linked collective content discoveries")
    async def discovery(i:discord.Interaction):
        r=await call(i,store.collective_discovery)
        if r is None:return
        e=embed("COLLECTIVE DISCOVERY",f"Qualified findings: {r['qualified_findings']}\nReleased lessons: {r['released_lessons']}\nPublished creators: {r['published_creators']}\nDistinct external players: {r['distinct_external_players']}")
        for x in r["discoveries"]:e.add_field(name=x["title"],value="Unlocked" if x["unlocked"] else "Awaiting evidence",inline=False)
        e.set_footer(text=r["qualification"])
        await send(i,embed=e,view=view(i,[("Infinite Archive",archive.callback),("Civilization",city.callback)]))
    @world.command(name="creator-retire",description="Founder: remove a published challenge for a recorded moderation reason")
    async def retire(i:discord.Interaction,id:str,reason:str,confirm:bool=False):
        if not confirm:
            if await begin(i,True):await send(i,"Use confirm:true to retire published content.")
            return
        r=await call(i,store.studio_retire if id.startswith("map-") else store.foundry_retire if id.startswith("world-") else store.archive_retire,id,reason,operators,admin=True)
        if r:await send(i,"Published challenge retired. Existing records are retained until erasure.")
    @world.command(name="metrics",description="Founder: inspect aggregate engagement and rolling completion evidence")
    async def metrics(i:discord.Interaction):
        if not await begin(i,True):return
        from .engagement import engagement
        r=await asyncio.to_thread(engagement,store)
        e=embed("NEXUS // ENGAGEMENT EVIDENCE",f"Enrolled: {r['enrolled']} · distinct completers: {r['distinct_completers']}")
        for name in ("current_7d","previous_7d"):
            x=r[name];e.add_field(name=name.replace("_"," "),value=f"{x['members']} members · {x['completions']} completion records")
        for x in r["features"]:e.add_field(name=x["feature"],value=f"{x['distinct_members']} members · {x['completions']} records")
        e.set_footer(text=r["qualification"])
        await send(i,embed=e)
    @group.command(name="district",description="Play a transmission unlocked by community construction")
    async def district(i:discord.Interaction,district:str,answer:app_commands.Range[int,0,2]=None):
        r=await call(i,store.city_dispatch,district) if answer is None else await call(i,store.city_dispatch_answer,district,answer)
        if r is None:return
        e=embed("CIVILIZATION // "+r["title"],r["prompt"]);buttons=[]
        if r["complete"]:e.add_field(name="TRANSMISSION RESOLVED",value=("Supported. " if r["correct"] else "Learning opportunity. ")+r["explanation"],inline=False)
        else:
            for n,c in enumerate(r["choices"]):
                e.add_field(name=chr(65+n),value=c,inline=False)
                buttons.append(("Choose "+chr(65+n),lambda j,n=n:district_command.callback(j,r["id"],n)))
        buttons.append(("Civilization",city.callback))
        await send(i,embed=e,view=view(i,buttons))
    district_command=district
    return world

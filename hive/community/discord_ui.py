"""Private-by-default community UX; no model, tools, roles or trading permissions."""
import asyncio
import discord
from discord import app_commands
from .catalog import DIVISIONS
from .navigation import ActionView
from .collective import SKILLS

GOLD = 0xD4AF37
NO_MENTIONS = discord.AllowedMentions.none()

def passport_embed(p):
    e=discord.Embed(title="SCORPION // RESEARCH PASSPORT",color=GOLD,
        description=f"{p['rank']} · {p['division'].upper()} · {p['points']} XP")
    e.add_field(name="Completed missions",value=str(p["completed"]))
    e.add_field(name="Genesis",value=str(p["genesis"]) if p["genesis"] else "Not assigned")
    e.add_field(name="Achievements",value=" · ".join(p["badges"]) or "Complete your first mission.",inline=False)
    if p.get("genesis_convergence"):e.add_field(name="GENESIS INFINITY",value="Convergence Architect")
    if p.get("arcade_seals"):e.add_field(name="AFTER DARK",value=" · ".join(p["arcade_seals"]),inline=False)
    if p.get("referral_award"):e.add_field(name="TRIAD",value=p["referral_award"],inline=False)
    if p.get("odyssey_seal"):e.add_field(name="ODYSSEY",value="Archive Voyager")
    if p.get("relay_seal"):e.add_field(name="Signal Relay",value="Relay Architect")
    if p.get("tribunal_completed"):e.add_field(name="Tribunal hearings",value=str(p["tribunal_completed"]))
    if p.get("olympiad_completed"):e.add_field(name="Olympiads completed",value=str(p["olympiad_completed"]))
    if p.get("city_contributions"):e.add_field(name="Civilization contributions",value=" · ".join(p["city_contributions"]),inline=False)
    if p.get("oracle_seals"):e.add_field(name="Oracle seals",value=" · ".join(p["oracle_seals"]),inline=False)
    if p.get("multiverse_seals"):e.add_field(name="Timeline seals",value=" · ".join(p["multiverse_seals"]),inline=False)
    if p.get("vault_seals"):e.add_field(name="Vault seals",value=" · ".join(p["vault_seals"]),inline=False)
    if p.get("expedition_seals"):e.add_field(name="Expedition seals",value=" · ".join(p["expedition_seals"]),inline=False)
    e.set_footer(text="Educational achievements only · no financial value")
    return e

class MissionView(discord.ui.View):
    def __init__(self, store, actor, mission, guild_id):
        super().__init__(timeout=180)
        self.store,self.actor,self.mission,self.guild_id=store,actor,mission,guild_id
        for i,choice in enumerate(mission.choices):
            button=discord.ui.Button(label=f"{chr(65+i)}",style=discord.ButtonStyle.secondary)
            async def choose(interaction, answer=i):
                await interaction.response.defer(ephemeral=True)
                try:
                    result=await asyncio.to_thread(store.submit,actor,mission.id,answer)
                except ValueError as exc:
                    return await interaction.followup.send(str(exc),ephemeral=True,allowed_mentions=NO_MENTIONS)
                e=discord.Embed(title="MISSION DEBRIEF",color=GOLD,
                    description=("Correct. " if result["correct"] else "Learning opportunity. ")+result["explanation"])
                e.add_field(name="XP",value=str(result["points"]) if result["new"] else "Already recorded")
                e.set_footer(text="Use /mission for another challenge.")
                await interaction.followup.send(embed=e,ephemeral=True,allowed_mentions=NO_MENTIONS)
            button.callback=choose
            self.add_item(button)

    async def interaction_check(self,interaction):
        if str(interaction.user.id)==self.actor and interaction.guild_id==self.guild_id and not interaction.user.bot:
            return True
        await interaction.response.send_message("This mission belongs to another member.",ephemeral=True)
        return False

def register(tree,guild,operators,store,grok=None):
    def member(i): return i.guild_id==guild.id and not i.user.bot
    def operator(i): return member(i) and i.user.id in operators
    async def begin(i,admin=False):
        if not (operator(i) if admin else member(i)):
            await i.response.send_message("Not authorized.",ephemeral=True)
            return False
        await i.response.defer(ephemeral=True)
        return True
    async def call(i,fn,*args):
        try: return True,await asyncio.to_thread(fn,*args)
        except ValueError as exc:
            await i.followup.send(str(exc),ephemeral=True,allowed_mentions=NO_MENTIONS)
            return False,None
    async def send(i,text=None,**kwargs):
        await i.followup.send(content=text,ephemeral=True,allowed_mentions=NO_MENTIONS,**kwargs)
    divisions=[app_commands.Choice(name=x.title(),value=x) for x in DIVISIONS]

    @tree.command(name="initialize",description="Opt in to Scorpion educational missions and progress",guild=guild)
    @app_commands.choices(division=divisions)
    async def initialize(i:discord.Interaction,division:app_commands.Choice[str],campaign:str="direct"):
        if not await begin(i): return
        ok,p=await call(i,store.enroll,str(i.user.id),division.value,campaign)
        if ok:
            await send(i,"Your profile is private by default. You can change visibility with /privacy or erase it with /forget-me.",embed=passport_embed(p),view=member_menu(i))

    @tree.command(name="division",description="Change your educational specialization",guild=guild)
    @app_commands.choices(division=divisions)
    async def division(i:discord.Interaction,division:app_commands.Choice[str]):
        if not await begin(i): return
        ok,_=await call(i,store.change_division,str(i.user.id),division.value)
        if ok: await send(i,"Division updated. Try /mission.")

    @tree.command(name="mission",description="Play a short educational Scorpion challenge",guild=guild)
    async def mission(i:discord.Interaction):
        if not await begin(i): return
        ok,m=await call(i,store.next_mission,str(i.user.id))
        if not ok:return
        if not m:return await send(i,"You completed the current catalog. Review /passport.")
        e=discord.Embed(title=m.title,description=m.prompt,color=GOLD)
        for j,c in enumerate(m.choices):e.add_field(name=chr(65+j),value=c,inline=False)
        e.set_footer(text=f"{m.id} · One scored attempt · Fictional/educational")
        await send(i,embed=e,view=MissionView(store,str(i.user.id),m,guild.id))

    @tree.command(name="passport",description="View your private research passport",guild=guild)
    async def passport(i:discord.Interaction):
        if not await begin(i):return
        ok,p=await call(i,store.passport,str(i.user.id))
        if ok:await send(i,embed=passport_embed(p))

    @tree.command(name="privacy",description="Choose whether your name and XP appear on the leaderboard",guild=guild)
    async def privacy(i:discord.Interaction,public:bool):
        if not await begin(i):return
        ok,_=await call(i,store.visibility,str(i.user.id),public)
        if ok:await send(i,"Leaderboard visibility updated.")

    @tree.command(name="forget-me",description="Erase your community profile, submissions and forecasts",guild=guild)
    async def forget(i:discord.Interaction,confirm:bool=False):
        if not await begin(i):return
        if not confirm:return await send(i,"Run again with confirm=True to erase local community records. Backups and Discord logs are separate.")
        ok,_=await call(i,store.erase,str(i.user.id))
        if ok:await send(i,"Community profile erased. Operator records and external logs are unaffected.")

    @tree.command(name="leaderboard",description="View opted-in educational XP results",guild=guild)
    async def leaderboard(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.leaderboard)
        if ok:await send(i,"\n".join(f"{n}. <@{r['actor']}> — {r['points']} XP" for n,r in enumerate(rows,1)) or "No opted-in participants yet.")

    @tree.command(name="forecasts",description="See open educational forecasting questions",guild=guild)
    async def forecasts(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.open_questions)
        if not ok:return
        e=discord.Embed(title="ORACLE // FORECAST EXCHANGE",color=GOLD)
        for q in rows:e.add_field(name=q["id"],value=f"{q['prompt']}\nResolution source: {q['source']}\nCloses <t:{int(q['closes'])}:f>",inline=False)
        if not rows:e.description="No open questions. No wagering or redeemable points."
        await send(i,embed=e)

    @tree.command(name="forecast",description="Lock an educational probability forecast",guild=guild)
    async def forecast(i:discord.Interaction,question:str,probability:app_commands.Range[int,0,100]):
        if not await begin(i):return
        ok,new=await call(i,store.forecast,str(i.user.id),question,probability)
        if ok:await send(i,"Forecast locked." if new else "Already recorded.")

    @tree.command(name="calibration",description="View your resolved forecasts and mean Brier score",guild=guild)
    async def calibration(i:discord.Interaction):
        if not await begin(i):return
        ok,p=await call(i,store.calibration,str(i.user.id))
        if ok:await send(i,f"Resolved: {p['resolved']} · Mean Brier: {p['brier']:.4f} (lower is better)" if p["resolved"] else "No resolved forecasts yet.")

    @tree.command(name="genesis-assign",description="Operator: assign a verified founding cohort ordinal",guild=guild)
    async def genesis(i:discord.Interaction,participant:discord.Member,ordinal:app_commands.Range[int,1,100]):
        if not await begin(i,True):return
        ok,_=await call(i,store.assign_genesis,str(participant.id),ordinal)
        if ok:await send(i,"Verified roster ordinal assigned. No financial benefit.")

    @tree.command(name="forecast-create",description="Operator: publish an objective question with resolution source",guild=guild)
    async def create(i:discord.Interaction,question:str,prompt:str,source:str,closes_unix:int):
        if not await begin(i,True):return
        ok,_=await call(i,store.create_question,question,prompt,source,closes_unix)
        if ok:await send(i,"Question created. Members can use /forecasts.")

    @tree.command(name="forecast-resolve",description="Operator: record a closed question's sourced outcome",guild=guild)
    async def resolve(i:discord.Interaction,question:str,outcome:app_commands.Range[int,0,1],evidence:str):
        if not await begin(i,True):return
        ok,_=await call(i,store.resolve,question,outcome,evidence)
        if ok:await send(i,"Resolution recorded. Source is operator-attested, not independently verified.")

    @tree.command(name="community-metrics",description="Operator: inspect opt-in community activation and retention",guild=guild)
    async def metrics(i:discord.Interaction):
        if not await begin(i,True):return
        ok,a=await call(i,store.analytics)
        if not ok:return
        e=discord.Embed(title="NEXUS // COMMUNITY INTELLIGENCE",color=GOLD)
        for k in ("enrolled","activated","weekly_contributors"):e.add_field(name=k.replace("_"," ").title(),value=str(a[k]))
        for day,c in a["cohorts"].items():e.add_field(name=f"Day {day} activity",value=f"{c['retained']}/{c['eligible']} eligible" if c['eligible'] else "Not mature")
        e.add_field(name="Self-reported campaigns",value="\n".join(f"{c['campaign']}: {c['enrolled']}" for c in a["campaigns"]) or "None",inline=False)
        e.set_footer(text="Opt-in profiles only · no verified invite attribution")
        await send(i,embed=e)

    @tree.command(name="community-progress",description="View shared learning milestones without individual rankings",guild=guild)
    async def progress(i:discord.Interaction):
        if not await begin(i):return
        ok,p=await call(i,store.community_progress)
        if not ok:return
        e=discord.Embed(title="GENESIS // COLLECTIVE PROGRESS",color=GOLD,
            description="Every completed mission helps the community reach its shared learning goals.")
        e.add_field(name="Contributors",value=f"{p['contributors']} / {p['goal']} (initial goal)")
        e.add_field(name="Completed challenges",value=str(p["completed"]))
        e.add_field(name="Catalog coverage",value=f"{p['covered']} / {p['catalog_size']} solved")
        if p["contributors"]>=p["goal"]:e.description+="\nFounding learning milestone reached."
        e.set_footer(text="Opt-in profiles only · no time pressure or financial reward")
        await send(i,embed=e)

    @tree.command(name="debrief",description="Review your progress and recommended next challenge",guild=guild)
    async def debrief(i:discord.Interaction):
        if not await begin(i):return
        ok,p=await call(i,store.debrief,str(i.user.id))
        if not ok:return
        e=passport_embed(p["passport"])
        e.title="NEXUS // PERSONAL DEBRIEF"
        e.add_field(name="Next step",value=p["recommendation"] or "Current catalog completed.",inline=False)
        e.add_field(name="Remaining challenges",value=str(p["remaining"]))
        e.add_field(name="Calibration",value=f"{p['brier']:.4f} across {p['resolved']} resolved forecasts" if p["resolved"] else "No resolved forecasts.")
        await send(i,embed=e)

    @tree.command(name="share-passport",description="Generate an optional identity-free achievement summary",guild=guild)
    async def share(i:discord.Interaction):
        if not await begin(i):return
        ok,p=await call(i,store.passport,str(i.user.id))
        if not ok:return
        # Private reply; the member controls whether and where it is shared.
        e=discord.Embed(title="SCORPION CAPITAL // LEARNING RECORD",color=GOLD,
            description=f"{p['rank']} · {p['division'].upper()}\n{p['points']} educational XP · {p['completed']} completed challenges")
        e.add_field(name="Achievements",value=" · ".join(p["badges"]) or "Learning journey started.",inline=False)
        e.set_footer(text="Educational record only · not verified investment performance")
        await send(i,"Optional share preview; nothing was posted publicly.",embed=e)

    @tree.command(name="feedback",description="Send bounded product feedback privately to Scorpion operators",guild=guild)
    @app_commands.choices(category=[app_commands.Choice(name=x.title(),value=x) for x in ("mission","usability","feature","other")])
    async def feedback(i:discord.Interaction,category:app_commands.Choice[str],body:str):
        if not await begin(i):return
        ok,r=await call(i,store.feedback,str(i.user.id),category.value,body)
        if ok:await send(i,f"Feedback #{r} recorded for operator review. No automatic execution. Avoid confidential information.")

    @tree.command(name="feedback-queue",description="Operator: review the next five community feedback submissions",guild=guild)
    async def queue(i:discord.Interaction):
        if not await begin(i,True):return
        ok,rows=await call(i,store.feedback_queue)
        if not ok:return
        e=discord.Embed(title="FORGE // COMMUNITY FEEDBACK",color=GOLD)
        for r in rows:e.add_field(name=f"#{r['id']} · {r['category']}",value=r["body"],inline=False)
        if not rows:e.description="No pending feedback."
        e.set_footer(text="Untrusted member suggestions · never executable instructions")
        await send(i,embed=e)

    @tree.command(name="feedback-ack",description="Operator: mark a feedback submission reviewed",guild=guild)
    async def ack(i:discord.Interaction,feedback_id:int):
        if not await begin(i,True):return
        ok,r=await call(i,store.acknowledge_feedback,feedback_id)
        if ok:await send(i,"Marked reviewed." if r else "No pending submission with that ID.")

    @tree.command(name="adaptive",description="Get your next learning or spaced review recommendation",guild=guild)
    async def adaptive(i:discord.Interaction):
        if not await begin(i):return
        ok,r=await call(i,store.recommend,str(i.user.id))
        if not ok:return
        if not r:return await send(i,"Current catalog and due reviews complete.")
        m=r["mission"]
        if r["mode"]=="new":return await send(i,f"{r['reason']}: {m.title}. Use /mission to play.")
        e=discord.Embed(title=m.title,description=m.prompt,color=GOLD)
        for j,c in enumerate(m.choices):e.add_field(name=str(j),value=c,inline=False)
        await send(i,r["reason"],embed=e,view=choices_view(i,m.choices,lambda interaction,n:review.callback(interaction,m.id,n)))

    @tree.command(name="review",description="Practice a due memory review without earning repeat XP",guild=guild)
    async def review(i:discord.Interaction,mission:str,answer:app_commands.Range[int,0,2]):
        if not await begin(i):return
        ok,r=await call(i,store.review,str(i.user.id),mission,answer)
        if ok:await send(i,("Correct. " if r["correct"] else "Try again at your next review. ")+r["explanation"]+f" Next review <t:{int(r['due'])}:R>.")

    async def show_scenario(i,r):
        e=discord.Embed(title="BLACK SWAN // LIQUIDITY FRACTURE",description=r["text"],color=GOLD)
        for n,c in enumerate(r["choices"]):e.add_field(name=str(n),value=c,inline=False)
        e.set_footer(text=f"Fictional scenario · Decision risk markers: {r['risk']} · No trading")
        if r["choices"]:
            await send(i,"Choose your next action.",embed=e,view=choices_view(i,r["choices"],lambda interaction,n:scenario_choice.callback(interaction,r["revision"],n)))
        else:
            await send(i,"Scenario complete.",embed=e,view=member_menu(i))

    @tree.command(name="black-swan",description="Begin or resume a persistent branching educational scenario",guild=guild)
    async def black_swan(i:discord.Interaction):
        if not await begin(i):return
        ok,r=await call(i,store.scenario,str(i.user.id))
        if ok:await show_scenario(i,r)

    @tree.command(name="scenario-choice",description="Record one decision in your current fictional scenario",guild=guild)
    async def scenario_choice(i:discord.Interaction,revision:int,choice:app_commands.Range[int,0,1]):
        if not await begin(i):return
        ok,r=await call(i,store.move,str(i.user.id),revision,choice)
        if ok:await show_scenario(i,r)

    @tree.command(name="collective-intelligence",description="Compare resolved crowd forecasts against a neutral baseline",guild=guild)
    async def collective(i:discord.Interaction):
        if not await begin(i):return
        ok,r=await call(i,store.collective)
        if ok:await send(i,f"Matched events: {r['events']} · Crowd Brier: {r['crowd_brier']:.4f} · Neutral baseline: 0.25. Descriptive only." if r["events"] else "No resolved events with at least five forecasts.")

    @tree.command(name="agent-council",description="Request optional Grok commentary on a completed catalog mission",guild=guild)
    @app_commands.choices(agent=[app_commands.Choice(name=x.title(),value=x) for x in ("nemesis","cassandra","oracle")])
    async def council(i:discord.Interaction,agent:app_commands.Choice[str],mission:str,consent:bool=False):
        if not await begin(i):return
        if not grok:return await send(i,"Live Grok integration disabled. Use /mission for authored lessons.")
        if not consent:return await send(i,"This sends only the fixed educational lesson to xAI, not your profile or messages. Run with consent:true to request AI commentary.")
        ok,r=await call(i,grok.explain,str(i.user.id),agent.value,mission)
        if ok:
            e=discord.Embed(title=f"{agent.name.upper()} // GROK COMMENTARY",description=r["text"],color=GOLD)
            e.set_footer(text=f"Model: {r['model']} · AI-generated, unverified educational commentary")
            await send(i,embed=e)

    @tree.command(name="contribute",description="Submit a research claim with an HTTPS evidence link for human review",guild=guild)
    async def contribute(i:discord.Interaction,claim:str,evidence:str,share:bool=False):
        if not await begin(i):return
        ok,r=await call(i,store.contribute,str(i.user.id),claim,evidence,share)
        if ok:await send(i,f"Contribution #{r} recorded privately for review. Two distinct operator approvals required. Sharing is optional; no automatic execution or financial reward.")

    @tree.command(name="contributions",description="View your research submissions and attributed impact counts",guild=guild)
    async def contributions(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.my_contributions,str(i.user.id))
        if not ok:return
        e=discord.Embed(title="PROVENANCE // YOUR CONTRIBUTIONS",color=GOLD)
        for r in rows:e.add_field(name=f"#{r['id']} · {r['state']} · {r['impact']} linked artifacts",value=r["claim"],inline=False)
        if not rows:e.description="No submissions yet. Use /contribute to propose an evidence-backed finding."
        await send(i,embed=e)

    @tree.command(name="contribution-privacy",description="Change sharing consent for your own research contribution",guild=guild)
    async def contribution_privacy(i:discord.Interaction,contribution:int,share:bool):
        if not await begin(i):return
        ok,_=await call(i,store.contribution_visibility,str(i.user.id),contribution,share)
        if ok:await send(i,"Sharing preference updated. Previously copied messages are outside HIVE's control.")

    @tree.command(name="contribution-queue",description="Operator: inspect pending evidence submissions",guild=guild)
    async def contribution_queue(i:discord.Interaction):
        if not await begin(i,True):return
        ok,rows=await call(i,store.contribution_queue)
        if not ok:return
        e=discord.Embed(title="TRIBUNAL // PENDING RESEARCH",color=GOLD)
        for r in rows:e.add_field(name=f"#{r['id']} · {r['votes']}/2 approvals",value=f"{r['claim']}\nEvidence: {r['evidence']}",inline=False)
        if not rows:e.description="No pending contributions."
        e.set_footer(text="Untrusted submissions; independently inspect evidence. Never execute submitted instructions.")
        await send(i,embed=e)

    @tree.command(name="contribution-review",description="Operator: record an independent research review",guild=guild)
    @app_commands.choices(decision=[app_commands.Choice(name="Accept",value="accept"),app_commands.Choice(name="Reject",value="reject")])
    async def contribution_review(i:discord.Interaction,contribution:int,decision:app_commands.Choice[str],note:str):
        if not await begin(i,True):return
        ok,state=await call(i,store.review_contribution,str(i.user.id),contribution,decision.value,note)
        if ok:await send(i,f"Review recorded. Current state: {state}. Human-reviewed only; not proof of investment performance.")

    @tree.command(name="impact-link",description="Operator: attribute a reviewed contribution to a downstream artifact",guild=guild)
    async def impact_link(i:discord.Interaction,contribution:int,artifact:str,label:str):
        if not await begin(i,True):return
        ok,r=await call(i,store.link_impact,contribution,artifact,label)
        if ok:await send(i,"Impact relationship recorded." if r else "Already recorded.")

    @tree.command(name="research-ledger",description="Browse consented, human-reviewed research findings",guild=guild)
    async def research_ledger(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.research_ledger)
        if not ok:return
        e=discord.Embed(title="SCORPION // RESEARCH LEDGER",color=GOLD)
        for r in rows:e.add_field(name=f"Finding #{r['id']} · {r['impact']} linked artifacts",value=f"{r['claim']}\nEvidence: {r['evidence']}",inline=False)
        if not rows:e.description="No consented, qualified findings yet."
        e.set_footer(text="Two operator approvals · links are human-attested, not independently verified by HIVE")
        await send(i,embed=e)

    @tree.command(name="research-impact",description="Operator: measure reviewed contributions and downstream use",guild=guild)
    async def research_impact(i:discord.Interaction):
        if not await begin(i,True):return
        ok,r=await call(i,store.impact_summary)
        if ok:await send(i," · ".join(f"{k.replace('_',' ').title()}: {v}" for k,v in r.items()))

    @tree.command(name="enigma",description="Open a campaign-linked educational puzzle using its published code",guild=guild)
    async def enigma(i:discord.Interaction,code:str):
        if not await begin(i):return
        ok,r=await call(i,store.open_campaign,str(i.user.id),code)
        if not ok:return
        m=r["mission"]
        e=discord.Embed(title="ENIGMA // "+r["title"],description=m.prompt,color=GOLD)
        for n,c in enumerate(m.choices):e.add_field(name=str(n),value=c,inline=False)
        e.set_footer(text="Educational practice · no extra XP or financial reward")
        if r["answered"]:
            await send(i,"Already answered.",embed=e)
        else:
            await send(i,"Choose an answer.",embed=e,view=choices_view(i,m.choices,lambda interaction,n:enigma_answer.callback(interaction,code,n)))

    @tree.command(name="enigma-answer",description="Record one answer to a campaign challenge",guild=guild)
    async def enigma_answer(i:discord.Interaction,code:str,answer:app_commands.Range[int,0,2]):
        if not await begin(i):return
        ok,r=await call(i,store.answer_campaign,str(i.user.id),code,answer)
        if ok:await send(i,("Correct. " if r["correct"] else "Learning opportunity. ")+r["explanation"]+(" Already recorded." if not r["new"] else ""))

    @tree.command(name="campaign-create",description="Operator: publish a campaign code tied to an existing lesson",guild=guild)
    async def campaign_create(i:discord.Interaction,code:str,mission:str,title:str):
        if not await begin(i,True):return
        ok,_=await call(i,store.create_campaign,code,mission,title)
        if ok:await send(i,f"Campaign created. Invite viewers to initialize and use /enigma code:{code}.")

    @tree.command(name="campaign-close",description="Operator: close a campaign without deleting its metrics",guild=guild)
    async def campaign_close(i:discord.Interaction,code:str):
        if not await begin(i,True):return
        ok,_=await call(i,store.close_campaign,code)
        if ok:await send(i,"Campaign closed; regular lessons remain available.")

    @tree.command(name="campaign-metrics",description="Operator: measure campaign code opens and completed puzzles",guild=guild)
    async def campaign_metrics(i:discord.Interaction,code:str):
        if not await begin(i,True):return
        ok,r=await call(i,store.campaign_metrics,code)
        if ok:await send(i,f"Opened: {r['opened']} · Completed: {r['completed']} · Completed without prior catalog attempt at entry: {r['first_catalog_completions']} · Prior catalog attempt at entry: {r['prior_catalog_exposure']}. Code use, not verified Reel attribution.")

    @tree.command(name="lesson-draft",description="Operator: author a lesson from a qualified consented contribution",guild=guild)
    async def lesson_draft(i:discord.Interaction,contribution:int,title:str,prompt:str,option_a:str,option_b:str,option_c:str,answer:app_commands.Range[int,0,2],explanation:str):
        if not await begin(i,True):return
        ok,r=await call(i,store.draft_lesson,str(i.user.id),contribution,title,prompt,(option_a,option_b,option_c),answer,explanation)
        if ok:await send(i,f"Draft #{r} recorded. A distinct reviewer must inspect and publish the exact digest.")

    @tree.command(name="lesson-inspect",description="Operator: inspect exact lesson draft and source before approval",guild=guild)
    async def lesson_inspect(i:discord.Interaction,lesson:int):
        if not await begin(i,True):return
        ok,r=await call(i,store.inspect_lesson,lesson)
        if not ok:return
        e=discord.Embed(title=r["title"],description=r["prompt"],color=GOLD)
        for n,c in enumerate(r["choices"]):e.add_field(name=str(n),value=c,inline=False)
        e.add_field(name="Answer and explanation",value=f"{r['answer']} · {r['explanation']}",inline=False)
        e.add_field(name="Source claim",value=r["claim"],inline=False)
        e.add_field(name="Source",value=r["evidence"],inline=False)
        e.add_field(name="Exact SHA-256",value=r["digest"],inline=False)
        await send(i,embed=e)

    @tree.command(name="lesson-publish",description="Operator: independently approve an exact inspected lesson digest",guild=guild)
    async def lesson_publish(i:discord.Interaction,lesson:int,digest:str):
        if not await begin(i,True):return
        ok,r=await call(i,store.publish_lesson,str(i.user.id),lesson,digest)
        if ok:await send(i,"Lesson published." if r else "Already published.")

    @tree.command(name="lesson-retire",description="Operator: retire a lesson without silently rewriting history",guild=guild)
    async def lesson_retire(i:discord.Interaction,lesson:int):
        if not await begin(i,True):return
        ok,_=await call(i,store.retire_lesson,lesson)
        if ok:await send(i,"Lesson retired from the active catalog.")

    @tree.command(name="lab",description="Browse released community-authored educational lessons",guild=guild)
    async def lab(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.lessons,str(i.user.id))
        if not ok:return
        e=discord.Embed(title="ANTIBODY // COMMUNITY LAB",color=GOLD)
        for r in rows:e.add_field(name=f"#{r['id']} · {r['title']}",value=("Completed" if r["completed"] else "Available")+f" · Released <t:{int(r['published'])}:D>",inline=False)
        if not rows:e.description="No released, consented lessons yet."
        await send(i,"Use /lab-play lesson:<number>.",embed=e)

    @tree.command(name="lab-play",description="Play a released human-reviewed educational lesson",guild=guild)
    async def lab_play(i:discord.Interaction,lesson:int):
        if not await begin(i):return
        ok,r=await call(i,store.play_lesson,str(i.user.id),lesson)
        if not ok:return
        e=discord.Embed(title=r["title"],description=r["prompt"],color=GOLD)
        for n,c in enumerate(r["choices"]):e.add_field(name=str(n),value=c,inline=False)
        await send(i,"Choose an answer.",embed=e,view=choices_view(i,r["choices"],lambda interaction,n:lab_answer.callback(interaction,lesson,n)))

    @tree.command(name="lab-answer",description="Complete a community lesson without minting repeat XP",guild=guild)
    async def lab_answer(i:discord.Interaction,lesson:int,answer:app_commands.Range[int,0,2]):
        if not await begin(i):return
        ok,r=await call(i,store.answer_lesson,str(i.user.id),lesson,answer)
        if ok:await send(i,("Correct. " if r["correct"] else "Learning opportunity. ")+r["explanation"]+(" Already recorded." if not r["new"] else ""))

    @tree.command(name="evolution-metrics",description="Operator: inspect paired learning outcomes and published lessons",guild=guild)
    async def evolution_metrics(i:discord.Interaction):
        if not await begin(i,True):return
        ok,r=await call(i,store.evolution_metrics)
        if not ok:return
        e=discord.Embed(title="RESONANCE // LEARNING EVIDENCE",color=GOLD)
        e.add_field(name="Active community lessons",value=str(r["active_lessons"]))
        e.add_field(name="Lesson completions",value=str(r["lesson_completions"]))
        p=r["paired"]
        e.add_field(name="First review pairs",value=f"{p['pairs']} pairs · {p['participants']} participants\nInitial correct: {p['initial_correct']} · Review correct: {p['review_correct']}\nImproved: {p['improved']} · Regressed: {p['regressed']}" if p["pairs"] is not None else "Suppressed until at least five participants have paired records.",inline=False)
        e.set_footer(text="Repeated-question practice, selected returners, descriptive only; not causal evidence.")
        await send(i,embed=e)

    def choices_view(i,choices,handler):
        return ActionView(i.user.id,guild.id,[(f"Option {n}",lambda interaction,n=n:handler(interaction,n)) for n in range(len(choices))])

    def member_menu(i):
        expedition=tree.get_command("expedition",guild=guild)
        # Preserve the existing ten-button budget and all destinations.
        primary=("Expeditions",expedition.get_command("hub").callback) if expedition else ("Collaborate",collaboration.callback)
        return ActionView(i.user.id,guild.id,[
            ("Play mission",mission.callback),("Adaptive review",adaptive.callback),
            ("Black Swan",black_swan.callback),("Passport",passport.callback),
            ("Transfer challenge",transfer.callback),("Community lab",lab.callback),
            ("Forecasts",forecasts.callback),("Research ledger",research_ledger.callback),
            primary,("More experiences",more.callback)])

    @tree.command(name="nexus",description="Open the private Scorpion community home and interactive navigation",guild=guild)
    async def nexus(i:discord.Interaction):
        if not await begin(i):return
        try:
            p=await asyncio.to_thread(store.passport,str(i.user.id))
        except ValueError:
            e=discord.Embed(title="SCORPION // FIRST CONTACT",color=GOLD,
                description="Choose a learning division to opt in. Your Discord ID, division, answers and progress are stored locally. No public profile by default; /forget-me erases community records. No financial reward.")
            v=ActionView(i.user.id,guild.id,[(f"Join {d.title()}",lambda interaction,d=d:initialize.callback(interaction,app_commands.Choice(name=d.title(),value=d),"direct")) for d in DIVISIONS])
            return await send(i,embed=e,view=v)
        e=passport_embed(p)
        e.title="NEXUS // YOUR INTELLIGENCE HUB"
        e.add_field(name="01 · Play",value="Try your next mission or a Black Swan scenario.",inline=True)
        e.add_field(name="02 · Evolve",value="Apply a concept in a transfer challenge or review.",inline=True)
        e.add_field(name="03 · Contribute",value="Explore research, collaborators and the community lab.",inline=True)
        await send(i,embed=e,view=member_menu(i))

    @tree.command(name="nexus-more",description="Explore more community experiences and your contribution history",guild=guild)
    async def more(i:discord.Interaction):
        if not await begin(i):return
        ok,_=await call(i,store.passport,str(i.user.id))
        if not ok:return
        e=discord.Embed(title="NEXUS // EXPLORE",color=GOLD,description="Discover what you have contributed, how the community is progressing, and where you can learn next.")
        e.add_field(name="Challenge the Council",value="Use /spectrum with a completed catalog mission ID for two AI perspectives, when enabled.",inline=False)
        e.add_field(name="Creator puzzle",value="Use /enigma with a campaign code shared by Ryan.",inline=False)
        e.add_field(name="Collaboration",value="Use /collaboration to find complementary opt-in research partners.",inline=False)
        extra=[]
        for label,name in (("War rooms","war-rooms"),("Intelligence DNA","intelligence-dna"),("Link Terminal","terminal-link")):
            cmd=tree.get_command(name,guild=guild)
            if cmd:extra.append((label,cmd.callback))
        await send(i,embed=e,view=ActionView(i.user.id,guild.id,[
            ("Personal debrief",debrief.callback),("Collective progress",progress.callback),
            ("My contributions",contributions.callback),("Delivery tracker",delivery.callback),
            ("Share passport",share.callback),("Calibration",calibration.callback),
            ("Intelligence home",nexus.callback)]+extra))

    @tree.command(name="transfer",description="Apply a previously studied concept to a different problem",guild=guild)
    async def transfer(i:discord.Interaction):
        if not await begin(i):return
        ok,q=await call(i,store.transfer_next,str(i.user.id))
        if not ok:return
        if not q:return await send(i,"No new transfer assessment is unlocked. Complete foundational missions first.",view=member_menu(i))
        e=discord.Embed(title="POLYMATH // KNOWLEDGE TRANSFER",description=q["prompt"],color=GOLD)
        for n,c in enumerate(q["choices"]):e.add_field(name=str(n),value=c,inline=False)
        e.set_footer(text="A different question tests application, not recall · no repeat XP")
        await send(i,embed=e,view=choices_view(i,q["choices"],lambda interaction,n:transfer_answer.callback(interaction,q["id"],n)))

    @tree.command(name="transfer-answer",description="Record one answer to a knowledge transfer assessment",guild=guild)
    async def transfer_answer(i:discord.Interaction,question:str,answer:app_commands.Range[int,0,2]):
        if not await begin(i):return
        ok,r=await call(i,store.transfer_answer,str(i.user.id),question,answer)
        if ok:
            e=discord.Embed(title="POLYMATH // DEBRIEF",description=("Correct. " if r["correct"] else "Learning opportunity. ")+r["explanation"],color=GOLD)
            await send(i,embed=e,view=ActionView(i.user.id,guild.id,[("Next transfer",transfer.callback),("Play mission",mission.callback),("Home",nexus.callback)]))

    @tree.command(name="collaboration-opt-in",description="Offer one topic and seek another; identity revealed only on mutual consent",guild=guild)
    @app_commands.choices(offer=[app_commands.Choice(name=x.title(),value=x) for x in SKILLS],seek=[app_commands.Choice(name=x.title(),value=x) for x in SKILLS])
    async def collaboration_opt_in(i:discord.Interaction,offer:app_commands.Choice[str],seek:app_commands.Choice[str],consent:bool=False):
        if not await begin(i):return
        if not consent:return await send(i,"Opt-in is optional. Mutual approval reveals your Discord handle to the matched member; changing topics or opting out revokes future display. Run again with consent:true.")
        ok,_=await call(i,store.collaboration_set,str(i.user.id),offer.value,seek.value)
        if ok:await send(i,"Your collaboration preferences are saved.",view=ActionView(i.user.id,guild.id,[("Find matches",collaboration.callback),("Home",nexus.callback)]))

    @tree.command(name="collaboration-off",description="Withdraw collaboration visibility and pending introductions",guild=guild)
    async def collaboration_off(i:discord.Interaction):
        if not await begin(i):return
        ok,_=await call(i,store.collaboration_off,str(i.user.id))
        if ok:await send(i,"Collaboration withdrawn. Previously shared identities cannot be recalled.")

    async def request_match(i,peer):
        if not await begin(i):return
        ok,mutual=await call(i,store.collaboration_request,str(i.user.id),peer)
        if ok:await send(i,f"Mutual introduction: <@{peer}>. You decide whether to contact them." if mutual else "Request recorded privately. Identity stays hidden until mutual approval.",view=ActionView(i.user.id,guild.id,[("Refresh matches",collaboration.callback),("Home",nexus.callback)]))

    @tree.command(name="collaboration",description="Discover mutually complementary, opt-in learning partners",guild=guild)
    async def collaboration(i:discord.Interaction):
        if not await begin(i):return
        try:rows=await asyncio.to_thread(store.collaboration_matches,str(i.user.id))
        except ValueError as exc:return await send(i,str(exc)+" Use /collaboration-opt-in to choose topics.")
        e=discord.Embed(title="CONSTELLATION // COLLABORATION",color=GOLD,description="Matches use only your declared offer and seek topics, not external profiling. No unsolicited notifications.")
        actions=[]
        # Prioritize incoming requests and mutual matches; cap display at five.
        for n,r in enumerate(sorted(rows,key=lambda r:(not r["mutual"],not r["incoming"]))[:5],1):
            label=f"Match {n}"
            status=f"Mutual: <@{r['peer']}>" if r["mutual"] else "Incoming request" if r["incoming"] else "Requested" if r["requested"] else "Complementary topics"
            e.add_field(name=label,value=status,inline=False)
            if not r["mutual"] and not r["requested"]:
                actions.append((f"Accept {label}" if r["incoming"] else f"Request {label}",lambda interaction,peer=r["peer"]:request_match(interaction,peer)))
        if not rows:e.description+="\nNo complementary matches yet."
        actions.extend([("Opt out",collaboration_off.callback),("Home",nexus.callback)])
        await send(i,embed=e,view=ActionView(i.user.id,guild.id,actions))

    @tree.command(name="delivery",description="Track reviewed engineering requests you submitted",guild=guild)
    async def delivery(i:discord.Interaction):
        if not await begin(i):return
        ok,rows=await call(i,store.my_delivery,str(i.user.id))
        if not ok:return
        e=discord.Embed(title="FORGE LIVE // YOUR IDEAS IN MOTION",color=GOLD,description="Operator-attested engineering progress; links may require repository access.")
        for r in rows:
            links="\n".join(r[k] for k in ("issue_url","pr_url","release_url") if r[k])
            e.add_field(name=f"Request #{r['id']} · {r['category']}",value=r["state"].upper()+("\n"+links if links else ""),inline=False)
        if not rows:e.description+="\nNo requests yet. Use /feedback to submit one."
        await send(i,embed=e)

    @tree.command(name="delivery-advance",description="Operator: record reviewed engineering progress with an exact HIVE artifact",guild=guild)
    @app_commands.choices(state=[app_commands.Choice(name=x.title(),value=x) for x in ("accepted","issue","pr","released","declined")])
    async def delivery_advance(i:discord.Interaction,feedback:int,state:app_commands.Choice[str],artifact:str=""):
        if not await begin(i,True):return
        ok,r=await call(i,store.delivery_advance,feedback,state.value,artifact or None)
        if ok:await send(i,"Transition recorded; artifact and release are operator-attested." if r else "Already recorded.")

    @tree.command(name="echo-draft",description="Operator: prepare a reviewable content draft from a consented finding",guild=guild)
    async def echo(i:discord.Interaction,contribution:int):
        if not await begin(i,True):return
        ok,r=await call(i,store.echo_draft,contribution)
        if not ok:return
        e=discord.Embed(title="ECHO // EDITORIAL DRAFT",description=r["intro"],color=GOLD)
        e.add_field(name="Member claim (not established fact)",value=r["claim"],inline=False)
        e.add_field(name="Evidence supplied",value=r["evidence"],inline=False)
        e.set_footer(text=r["caution"])
        await send(i,embed=e)

    @tree.command(name="feature-evidence",description="Operator: inspect observed activity by feature and contribution reuse",guild=guild)
    async def feature_evidence(i:discord.Interaction):
        if not await begin(i,True):return
        ok,r=await call(i,store.feature_evidence)
        if not ok:return
        e=discord.Embed(title="SINGULARITY // FEATURE EVIDENCE",color=GOLD,description="Observed action counts have different denominators. Do not infer comparative effectiveness or automatically retire features.")
        for k,v in r.items():e.add_field(name=k.title(),value=str(v))
        ok,impact=await call(i,store.leverage)
        if not ok:return
        e.add_field(name="ARCHIMEDES // Intellectual leverage",value="\n".join(f"{k.replace('_',' ')}: {v}" for k,v in impact.items()),inline=False)
        ok,rows=await call(i,store.transfer_metrics)
        if not ok:return
        e.add_field(name="POLYMATH // Transfer evidence",value="\n".join(f"{x['topic']}: {x['correct']}/{x['n']} transfer; {x['initial_correct']}/{x['n']} initial" for x in rows) or "Insufficient paired records (minimum five per topic).",inline=False)
        await send(i,embed=e)

    @tree.command(name="spectrum",description="Compare two Grok educational perspectives on a completed lesson",guild=guild)
    async def spectrum(i:discord.Interaction,mission:str,consent:bool=False):
        if not await begin(i):return
        if not grok:return await send(i,"Grok is disabled. No AI response has been generated.")
        if not consent:return await send(i,"Two separate Grok requests use only the fixed catalog lesson, not your identity or messages. This consumes both daily member requests. Run with consent:true.")
        ok,rows=await call(i,grok.spectrum,str(i.user.id),mission)
        if not ok:return
        e=discord.Embed(title="SPECTRUM // COMPETING PERSPECTIVES",color=GOLD,description="Two isolated prompts to the same model; not statistically independent or independently verified.")
        for r in rows:
            e.add_field(name=r["role"].upper(),value=(r["text"][:950] if r["text"] else "Provider unavailable; no fabricated response."),inline=False)
        e.set_footer(text="Compare assumptions and evidence. Educational commentary, not live market advice.")
        await send(i,embed=e)

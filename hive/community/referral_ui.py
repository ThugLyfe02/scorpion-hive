"""TRIAD member controls; membership evidence originates only in Discord."""
import asyncio
import os
import re
import discord
from discord import app_commands
from .navigation import ActionView

INVITE=re.compile(r"https://(?:discord\.gg/|discord\.com/invite/)([A-Za-z0-9-]{2,100})")

def membership(i,guild_id):
    u=i.user
    if i.guild_id!=guild_id or not isinstance(u,discord.Member) or u.bot or u.joined_at is None:
        raise ValueError("Current human guild membership required.")
    return u.joined_at.timestamp(),u.created_at.timestamp()

async def verified_invite(i,guild_id):
    value=os.environ.get("HIVE_REFERRAL_INVITE_URL","").strip()
    m=INVITE.fullmatch(value)
    if not m:return None
    try:
        invite=await asyncio.wait_for(i.client.fetch_invite(m[1],with_counts=False,with_expiration=True),timeout=5)
        if invite.guild is None or invite.guild.id!=guild_id:return None
        return value
    except (discord.HTTPException,ValueError,asyncio.TimeoutError):return None

def register_referrals(group,guild,store):
    async def begin(i):
        if i.guild_id!=guild.id or i.user.bot:
            await i.response.send_message("Not authorized.",ephemeral=True);return False
        await i.response.defer(ephemeral=True);return True
    async def send(i,text=None,**kw):
        await i.followup.send(content=text,ephemeral=True,allowed_mentions=discord.AllowedMentions.none(),**kw)
    async def call(i,fn,*args,verify=False):
        if not await begin(i):return None
        try:
            times=membership(i,guild.id) if verify else ()
            return await asyncio.to_thread(fn,str(i.user.id),*args,*times)
        except ValueError as e:await send(i,str(e));return None
        except Exception:await send(i,"Referral action unavailable. Refresh and try again.");return None
    def view(i,buttons):return ActionView(i.user.id,guild.id,buttons)
    async def show(i,r,invite=None):
        e=discord.Embed(title="SCORPION // TRIAD",color=0xD4AF37,
            description="Three friends. One stronger network. Introduce people who would genuinely enjoy the community.")
        n=min(r["qualified"],3)
        e.add_field(name="YOUR NETWORK",value=f"{'◆'*n}{'◇'*(3-n)} · {r['qualified']} qualified · {r['pending']} pending",inline=False)
        if r["award"]:
            e.add_field(name="NETWORK ARCHITECT // UNLOCKED",value="Permanent Passport seal and the three-part TRIAD bonus dossier. Your earned award remains even if a friend later withdraws attribution.",inline=False)
        else:
            e.add_field(name="YOUR NEXT MILESTONE",value=f"{r['remaining']} more qualified friend(s) to unlock Network Architect and the TRIAD dossier.",inline=False)
        e.add_field(name="THE ARCHITECTS",value=f"{r['architects']} enrolled profiles have earned the distinction. Every member can qualify; no limited spots.",inline=False)
        e.add_field(name="HOW IT WORKS",value="Share your code and a valid server invite privately with interested friends. They join after code creation, opt into NEXUS, credit your code within 7 days, complete one official mission, then confirm after 24 hours or let your inviter refresh qualification (within 30 days of joining). Account must be at least 7 days old at join.",inline=False)
        if r["code"]:
            e.add_field(name="YOUR PERSONAL CODE",value=r["code"],inline=False)
            message="I've been exploring Scorpion HIVE's research challenges. If it sounds interesting, you're welcome to join. After joining and choosing a NEXUS division, you can optionally credit my code with /expedition odyssey referral-credit code:"+r["code"]+" consent:true. No obligation; credit allows HIVE to verify your join date and introductory mission, then add one to my referral count."
            e.add_field(name="OPTIONAL INVITATION TO SHARE",value=(invite+"\n" if invite else "Add your valid Discord server invite link.\n")+message,inline=False)
        if r["own_status"]:e.add_field(name="YOUR INVITATION ATTRIBUTION",value=r["own_status"].upper(),inline=False)
        buttons=[("Get my invite code",code.callback),("Credit a friend",credit_form),("Refresh TRIAD",refresh.callback)]
        if r["own_status"]=="pending":buttons.append(("Confirm my activation",activate.callback))
        if r["award"]:buttons.extend([("Open TRIAD dossier",bonus.callback),("Share my achievement",share.callback)])
        e.set_footer(text="Optional · no cash value · no award deadline or unsolicited DMs")
        await send(i,embed=e,view=view(i,buttons))
    async def credit_form(i):
        actor=str(i.user.id)
        class Credit(discord.ui.Modal,title="Credit the friend who invited you"):
            referral=discord.ui.TextInput(label="Referral code",min_length=12,max_length=12)
            agreement=discord.ui.TextInput(label="Type YES to share referral credit",max_length=3)
            async def on_submit(self,j):
                if str(j.user.id)!=actor or j.guild_id!=guild.id or j.user.bot:
                    await j.response.send_message("This form belongs to another member.",ephemeral=True);return
                await credit.callback(j,str(self.referral.value).strip().lower(),str(self.agreement.value).strip()=="YES")
        await i.response.send_modal(Credit())
    @group.command(name="triad",description="Open your three-friend community award and progress")
    async def hub(i:discord.Interaction):
        r=await call(i,store.referral_status)
        if r is not None:await show(i,r)
    @group.command(name="referral-refresh",description="Refresh up to five eligible consented referrals against Discord membership")
    async def refresh(i:discord.Interaction):
        if not await begin(i):return
        try:
            membership(i,guild.id)
            actor=str(i.user.id)
            candidates=await asyncio.to_thread(store.referral_reserve_refresh,actor)
        except ValueError as e:return await send(i,str(e))
        # Only exact IDs from consented local rows; no bulk member enumeration.
        # Sequential bounded fetches avoid flooding Discord; failures grant nothing.
        for candidate in candidates:
            try:
                member=await asyncio.wait_for(i.guild.fetch_member(int(candidate)),timeout=3)
                if member.bot or member.joined_at is None or str(member.id)!=candidate or member.guild.id!=guild.id:continue
                await asyncio.to_thread(store.referral_activate,candidate,member.joined_at.timestamp(),member.created_at.timestamp(),actor)
            except (discord.HTTPException,ValueError,asyncio.TimeoutError):continue
        r=await asyncio.to_thread(store.referral_status,actor)
        await show(i,r)
    @group.command(name="referral-code",description="Create or retrieve your personal invitation attribution code")
    async def code(i:discord.Interaction):
        if not await begin(i):return
        try:
            membership(i,guild.id)
            r=await asyncio.to_thread(store.referral_code,str(i.user.id))
        except ValueError as e:return await send(i,str(e))
        await show(i,r,await verified_invite(i,guild.id))
    @group.command(name="referral-credit",description="New member: voluntarily credit the member who invited you")
    async def credit(i:discord.Interaction,code:str,consent:bool=False):
        if not await begin(i):return
        try:
            joined,created=membership(i,guild.id)
            r=await asyncio.to_thread(store.referral_claim,str(i.user.id),code.strip().lower(),joined,created,consent)
        except ValueError as e:return await send(i,str(e))
        await show(i,r)
    @group.command(name="referral-activate",description="Confirm your attributed join after the participation checks")
    async def activate(i:discord.Interaction):
        r=await call(i,store.referral_activate,verify=True)
        if r is not None:await show(i,r)
    @group.command(name="referral-withdraw",description="Remove your optional referral attribution")
    async def withdraw(i:discord.Interaction,confirm:bool=False):
        if not confirm:
            if await begin(i):await send(i,"Run with confirm:true to remove your sponsor association. Reattribution is disabled while your profile remains; already earned awards remain.")
            return
        r=await call(i,store.referral_withdraw)
        if r is not None:await send(i,"Attribution removed." if r else "No attribution recorded.")
    async def show_bonus(i,r):
        e=discord.Embed(title="TRIAD // THE NETWORK DOSSIER",color=0xD4AF37);buttons=[]
        if r["complete"]:
            e.description=f"{r['correct']}/{r['total']} supported decisions."
            for x in r["debrief"]:e.add_field(name=x["title"],value=x["explanation"],inline=False)
        else:
            e.description=r["prompt"]
            e.add_field(name=r["title"],value=f"Transmission {r['stage']+1}/{r['total']}",inline=False)
            for n,c in enumerate(r["choices"]):
                e.add_field(name=chr(65+n),value=c,inline=False)
                buttons.append(("Choose "+chr(65+n),lambda j,n=n:answer.callback(j,r["stage"],n)))
        buttons.append(("TRIAD",hub.callback))
        e.set_footer(text="Optional cosmetic award and bonus experience · core community access remains open")
        await send(i,embed=e,view=view(i,buttons))
    @group.command(name="triad-dossier",description="Open the earned three-part community network dossier")
    async def bonus(i:discord.Interaction):
        r=await call(i,store.referral_bonus)
        if r is not None:await show_bonus(i,r)
    @group.command(name="triad-share",description="Retrieve your earned achievement as a private shareable card")
    async def share(i:discord.Interaction):
        r=await call(i,store.referral_status)
        if r is None:return
        if not r["award"]:return await send(i,"Earn the three-friend distinction first.")
        e=discord.Embed(title="◆ ◆ ◆  SCORPION // NETWORK ARCHITECT",color=0xD4AF37,
            description="Three qualified introductions. One stronger community.\nTRIAD distinction earned and recorded in the Research Passport.")
        e.add_field(name="RECOGNITION",value="Network Architect · cosmetic community achievement",inline=False)
        e.set_footer(text="Share voluntarily; no identities of referred members are included.")
        await send(i,embed=e)
    @group.command(name="triad-answer",description="Lock an answer to an earned TRIAD bonus transmission")
    async def answer(i:discord.Interaction,stage:app_commands.Range[int,0,2],choice:app_commands.Range[int,0,2]):
        r=await call(i,store.referral_bonus_answer,stage,choice)
        if r is not None:await show_bonus(i,r)

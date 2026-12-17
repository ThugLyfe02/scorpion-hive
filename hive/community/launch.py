"""Persistent, guild-scoped public navigation; member actions remain ephemeral."""
import discord
from discord import app_commands
from urllib.parse import urlsplit

def terminal_url(value):
    if not value:return None
    if any(c.isspace() for c in value) or len(value)>300:raise ValueError("Invalid Terminal URL.")
    u=urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("","/"):
        raise ValueError("Terminal URL must be an HTTPS origin.")
    return "https://"+u.netloc+"/"

ACTIONS=(("Enter NEXUS","nexus"),("Explore Black Swan","black-swan"),
         ("Join War Room","war-rooms"),("My passport","passport"),
         ("Founder's Table","founders-table"))

class LaunchPanel(discord.ui.View):
    def __init__(self,tree,guild,channel_id,url=None):
        super().__init__(timeout=None)
        self.guild_id,self.channel_id=guild.id,channel_id
        for n,(label,name) in enumerate(ACTIONS):
            b=discord.ui.Button(label=label,custom_id="hive:launch:v1:"+name,
                style=discord.ButtonStyle.primary if n==0 else discord.ButtonStyle.secondary,row=0)
            async def action(i,name=name):
                if not self.authorized(i):
                    await i.response.send_message("This panel is not available here.",ephemeral=True);return
                cmd=tree.get_command(name,guild=guild)
                if cmd is None:
                    await i.response.send_message("Experience unavailable.",ephemeral=True);return
                await cmd.callback(i)
            b.callback=action
            self.add_item(b)
        self.has_expeditions=isinstance(tree.get_command("expedition",guild=guild),app_commands.Group)
        if self.has_expeditions:
            for label,name in (("Classified Expeditions","hub"),("Mirage Vault","vault"),("The Constellation","constellation")):
                b=discord.ui.Button(label=label,custom_id="hive:launch:v2:expedition:"+name,
                    style=discord.ButtonStyle.primary if name=="hub" else discord.ButtonStyle.secondary,row=1)
                async def explore(i,name=name):
                    if not self.authorized(i):
                        await i.response.send_message("This panel is not available here.",ephemeral=True);return
                    group=tree.get_command("expedition",guild=guild)
                    cmd=group.get_command(name) if isinstance(group,app_commands.Group) else None
                    if cmd is None:
                        await i.response.send_message("Experience unavailable.",ephemeral=True);return
                    await cmd.callback(i)
                b.callback=explore
                self.add_item(b)
        expedition_group=tree.get_command("expedition",guild=guild)
        world=expedition_group.get_command("world") if isinstance(expedition_group,app_commands.Group) else None
        self.has_world=isinstance(world,app_commands.Group)
        if self.has_world:
            for label,name in (("Civilization","city"),("Genesis Olympiad","olympiad")):
                b=discord.ui.Button(label=label,custom_id="hive:launch:v3:world:"+name,style=discord.ButtonStyle.secondary,row=1)
                async def enter_world(i,name=name):
                    if not self.authorized(i):
                        await i.response.send_message("This panel is not available here.",ephemeral=True);return
                    group=tree.get_command("expedition",guild=guild)
                    world=group.get_command("world") if isinstance(group,app_commands.Group) else None
                    cmd=world.get_command(name) if isinstance(world,app_commands.Group) else None
                    if cmd is None:
                        await i.response.send_message("Experience unavailable.",ephemeral=True);return
                    await cmd.callback(i)
                b.callback=enter_world
                self.add_item(b)
        odyssey=expedition_group.get_command("odyssey") if isinstance(expedition_group,app_commands.Group) else None
        self.has_odyssey=isinstance(odyssey,app_commands.Group)
        if self.has_odyssey:
            b=discord.ui.Button(label="ODYSSEY Campaign",custom_id="hive:launch:v4:odyssey:hub",style=discord.ButtonStyle.primary,row=2)
            async def enter_odyssey(i):
                if not self.authorized(i):
                    await i.response.send_message("This panel is not available here.",ephemeral=True);return
                group=tree.get_command("expedition",guild=guild)
                odyssey=group.get_command("odyssey") if isinstance(group,app_commands.Group) else None
                cmd=odyssey.get_command("hub") if isinstance(odyssey,app_commands.Group) else None
                if not cmd:
                    await i.response.send_message("Campaign unavailable.",ephemeral=True);return
                await cmd.callback(i)
            b.callback=enter_odyssey;self.add_item(b)
        self.has_triad=self.has_odyssey and odyssey.get_command("triad") is not None
        if self.has_triad:
            b=discord.ui.Button(label="TRIAD / Invite 3 Friends",custom_id="hive:launch:v5:odyssey:triad",style=discord.ButtonStyle.secondary,row=2)
            async def enter_triad(i):
                if not self.authorized(i):
                    await i.response.send_message("This panel is not available here.",ephemeral=True);return
                group=tree.get_command("expedition",guild=guild)
                od=group.get_command("odyssey") if isinstance(group,app_commands.Group) else None
                cmd=od.get_command("triad") if isinstance(od,app_commands.Group) else None
                if not cmd:
                    await i.response.send_message("TRIAD unavailable.",ephemeral=True);return
                await cmd.callback(i)
            b.callback=enter_triad;self.add_item(b)
        self.has_arcade=self.has_odyssey and odyssey.get_command("arcade") is not None
        if self.has_arcade:
            b=discord.ui.Button(label="AFTER DARK Arcade",custom_id="hive:launch:v6:odyssey:arcade",style=discord.ButtonStyle.primary,row=2)
            async def enter_arcade(i):
                if not self.authorized(i):
                    await i.response.send_message("This panel is not available here.",ephemeral=True);return
                group=tree.get_command("expedition",guild=guild)
                od=group.get_command("odyssey") if isinstance(group,app_commands.Group) else None
                cmd=od.get_command("arcade") if isinstance(od,app_commands.Group) else None
                if not cmd:
                    await i.response.send_message("Arcade unavailable.",ephemeral=True);return
                await cmd.callback(i)
            b.callback=enter_arcade;self.add_item(b)
        if url:self.add_item(discord.ui.Button(label="Open Intelligence Terminal",url=terminal_url(url),row=2 if self.has_expeditions else 1))
    def authorized(self,i):
        return i.guild_id==self.guild_id and i.channel_id==self.channel_id and not i.user.bot
    async def interaction_check(self,i):
        if self.authorized(i):return True
        await i.response.send_message("This panel is not available here.",ephemeral=True)
        return False

def panel_embed(url=None,expeditions=False,world=False,odyssey=False,triad=False,arcade=False):
    e=discord.Embed(title="SCORPION // ENTER NEXUS",color=0xD4AF37,
        description="Think beyond the obvious. Explore fictional market scenarios, build your research passport, and contribute evidence-backed discoveries.")
    e.add_field(name="01 — Discover",value="Enter NEXUS and choose your division. Your profile is optional and private by default.",inline=False)
    e.add_field(name="02 — Challenge",value="Complete a mission or explore Black Swan. Join an announced War Room to collaborate.",inline=False)
    e.add_field(name="03 — Evolve",value="Your official record follows you across the bot and linked Terminal when enabled.",inline=False)
    if expeditions:
        e.add_field(name="04 — CLASSIFIED ARCHIVE",value="Assemble a crew for four multi-chapter mysteries, uncover solo Vault dossiers, and unlock the Constellation together. Explore Multiverse timelines and Oracle Trials from the archive. Eleven collectible completion seals across the experiences. No external AI subscription required.",inline=False)
    if world:e.add_field(name="05 — THE LIVING ARCHIVE",value="Build Civilization, enter Tribunal hearings, compete in founder-led Olympiads, and play independently reviewed member creations.",inline=False)
    if odyssey:e.add_field(name="06 — ODYSSEY",value="Recover six experience checkpoints, unlock personalized numerical puzzles, and combine evidence in the two-person Signal Relay.",inline=False)
    if triad:e.add_field(name="07 — TRIAD",value="Introduce three interested friends. Earn the Network Architect Passport seal and a bonus dossier when all three qualify. Optional; no cash rewards or forced recruitment.",inline=False)
    if arcade:e.add_field(name="08 — AFTER DARK",value="Repair the reactor, navigate the Phantom archive, break the Zero Signal cipher, and survive Void Runner. Earn game seals and Grand Architect. RIFT is a separate real-time movement game in the web Terminal. No referrals required.",inline=False)
    if not url:e.add_field(name="Terminal",value="Web launch is not configured. All bot-native experiences remain available.",inline=False)
    e.set_footer(text="Educational community · no guaranteed returns · no real trading")
    return e

def register_launch(tree,guild,operators,channel_id,url):
    """Publish only in one explicitly configured channel and only on operator request."""
    view=LaunchPanel(tree,guild,channel_id,url)
    @tree.command(name="hive-launch-panel",description="Operator: post the public NEXUS entry panel in the configured channel",guild=guild)
    async def publish(i:discord.Interaction,confirm:bool=False):
        if i.guild_id!=guild.id or i.user.bot or i.user.id not in operators or i.channel_id!=channel_id:
            await i.response.send_message("Not authorized in this channel.",ephemeral=True);return
        if not confirm:
            await i.response.send_message("Run with confirm:true to publish one public panel here.",ephemeral=True);return
        await i.response.send_message(embed=panel_embed(url,view.has_expeditions,view.has_world,view.has_odyssey,view.has_triad,view.has_arcade),view=view,allowed_mentions=discord.AllowedMentions.none())
    return view

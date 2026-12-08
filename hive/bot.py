"""Guild-scoped Discord gateway; only explicit slash commands."""
import os
import asyncio
import logging

log = logging.getLogger(__name__)
from pathlib import Path
import discord
from discord import app_commands
from hive.core import Inbox

def main():
    from hive.volume_lock import volume_lock
    with volume_lock(Path(os.environ.get("HIVE_DB_PATH","hive.sqlite3")).parent):
        run_gateway()

def run_gateway():
    guild = discord.Object(id=int(os.environ["DISCORD_GUILD_ID"]))
    operators = frozenset(int(x.strip()) for x in os.environ["HIVE_OPERATOR_IDS"].split(",") if x.strip())
    if not operators:
        raise ValueError("operator allowlist required")
    inbox = Inbox(Path(os.environ.get("HIVE_DB_PATH", "hive.sqlite3")))
    class HiveClient(discord.Client):
        terminal_runner = None
        async def setup_hook(self):
            expected=os.environ.get("HIVE_EXPECTED_APPLICATION_ID","").strip()
            if expected and (self.user is None or str(self.user.id)!=expected):
                raise RuntimeError("Bot identity does not match the configured application; refusing startup.")
            if research_jobs is not None:
                await asyncio.to_thread(research_jobs.interrupt_on_start)
            # discord.ui.View construction requires a running event loop.
            if community is not None and launch_channel:
                from hive.community.launch import register_launch
                self.add_view(register_launch(tree,guild,operators,int(launch_channel),launch_url))
        async def close(self):
            try:
                if self.terminal_runner:
                    await self.terminal_runner.cleanup()
                    self.terminal_runner=None
            finally:
                if research_pool is not None:
                    await research_pool.close()
                await super().close()
    client = HiveClient(intents=discord.Intents(guilds=True))
    tree = app_commands.CommandTree(client)

    def allowed(interaction):
        return interaction.guild_id == guild.id and interaction.user.id in operators

    async def deny(interaction):
        await interaction.response.send_message("Not authorized.", ephemeral=True)

    @tree.command(name="hive-status", description="Inspect local mission intake", guild=guild)
    async def status(interaction: discord.Interaction):
        if not allowed(interaction):
            return await deny(interaction)
        await interaction.response.defer(ephemeral=True)
        state = await asyncio.to_thread(inbox.status)
        await interaction.followup.send(f"Paused: {state['paused']} | Proposed: {state['proposed']}/{state['limit']} | Execution disabled", ephemeral=True)

    @tree.command(name="hive-propose", description="Record a research mission proposal; does not execute", guild=guild)
    async def propose(interaction: discord.Interaction, objective: str):
        if not allowed(interaction):
            return await deny(interaction)
        await interaction.response.defer(ephemeral=True)
        try:
            state = await asyncio.to_thread(inbox.propose, str(interaction.id), str(interaction.user.id), objective)
        except ValueError as exc:
            return await interaction.followup.send(str(exc), ephemeral=True)
        await interaction.followup.send(f"Mission {interaction.id}: {state}. No worker launched.", ephemeral=True)

    @tree.command(name="hive-cancel", description="Cancel your pending proposal", guild=guild)
    async def cancel(interaction: discord.Interaction, mission_id: str):
        if not allowed(interaction):
            return await deny(interaction)
        await interaction.response.defer(ephemeral=True)
        changed = await asyncio.to_thread(inbox.cancel, mission_id, str(interaction.user.id))
        await interaction.followup.send("Cancelled." if changed else "No matching pending proposal.", ephemeral=True)

    @tree.command(name="hive-pause", description="Pause new mission intake", guild=guild)
    async def pause(interaction: discord.Interaction):
        if not allowed(interaction):
            return await deny(interaction)
        await interaction.response.defer(ephemeral=True)
        await asyncio.to_thread(inbox.pause)
        await interaction.followup.send("Intake paused. Existing proposals retained.", ephemeral=True)

    research_jobs = None
    research_pool = None
    community = None
    launch_channel = ""
    launch_url = None
    terminal_enabled = os.environ.get("HIVE_TERMINAL_ENABLED","false").lower()=="true"
    if os.environ.get("HIVE_COMMUNITY_ENABLED", "false").lower() == "true":
        from hive.community.research import Research
        from hive.community.research_ui import register_research
        from hive.community.linked_ui import register_linked
        from hive.community.discord_ui import register
        community_path = Path(os.environ.get("HIVE_DB_PATH", "hive.sqlite3")).with_name("community.sqlite3")
        community = Research(community_path)
        grok = None
        if os.environ.get("HIVE_GROK_ENABLED", "false").lower() == "true":
            from hive.community.grok import Grok
            grok = Grok(community, os.environ["XAI_API_KEY"], os.environ["HIVE_GROK_MODEL"],
                        int(os.environ.get("HIVE_GROK_DAILY_REQUESTS", "20")))
        register(tree, guild, operators, community, grok)
        register_linked(tree,guild,operators,community,terminal_enabled)
        register_research(tree,guild,operators,community,grok)
        from hive.community.expedition_ui import register_expeditions
        register_expeditions(tree,guild,community,operators,grok)
        # Preserve single-operator installations; the dual-control console is opt-in.
        if os.environ.get("HIVE_OPERATIONS_ENABLED","false").lower()=="true":
            from hive.operations import Operations
            from hive.operations_ui import register_operations
            register_operations(tree,guild,operators,Operations(community,operators),terminal_enabled,grok is not None)
            from hive.forge import Forge
            from hive.forge_ui import register_forge
            register_forge(tree,guild,operators,Forge(community,operators))
        if os.environ.get("HIVE_RESEARCH_JOBS_ENABLED","false").lower()=="true":
            from hive.admission import ResearchAdmission
            from hive.research_jobs import ResearchJobs
            from hive.research_jobs_ui import register_jobs
            research_jobs=ResearchJobs(community,operators)
            research_pool=ResearchAdmission()
            register_jobs(tree,guild,operators,research_jobs,research_pool)
            if len(operators)>=2:
                from hive.laboratory import Laboratory
                from hive.laboratory_ui import register_lab
                register_lab(tree,guild,operators,Laboratory(community,operators),research_pool)
        launch_channel = os.environ.get("HIVE_LAUNCH_CHANNEL_ID","").strip()
        if launch_channel:
            from hive.community.launch import terminal_url
            launch_url=terminal_url(os.environ.get("HIVE_TERMINAL_PUBLIC_URL",""))
    elif terminal_enabled:
        raise ValueError('Linked Terminal requires community enabled.')

    synced = False
    @client.event
    async def on_ready():
        nonlocal synced
        if not synced:
            registered=await tree.sync(guild=guild)
            synced = True
            log.info("Guild command sync succeeded: %d commands",len(registered))
        if terminal_enabled and client.terminal_runner is None:
            from hive.community.terminal_api import start_terminal
            async def check_member(actor):
                try:
                    target=client.get_guild(guild.id) or await client.fetch_guild(guild.id)
                    member=await target.fetch_member(int(actor))
                    return not member.bot
                except (discord.HTTPException,ValueError):return False
            client.terminal_runner=await start_terminal(community,
                os.environ.get("HIVE_TERMINAL_ROOT","/app/terminal/dist"),check_member,
                os.environ.get("HIVE_TERMINAL_BIND","127.0.0.1"),int(os.environ.get("HIVE_TERMINAL_PORT","8080")))

    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(name)s %(message)s")
    client.run(os.environ["DISCORD_BOT_TOKEN"], log_handler=None)

if __name__ == "__main__":
    main()

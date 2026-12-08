"""Discord arcade. One slash entry, actor-bound interactive controls."""
import asyncio
import discord
from .navigation import ActionView

def register_arcade(group,guild,store):
    async def call(i,fn,*args):
        if i.guild_id!=guild.id or i.user.bot:
            await i.response.send_message("Not authorized.",ephemeral=True);return None
        await i.response.defer(ephemeral=True)
        try:return await asyncio.to_thread(fn,str(i.user.id),*args)
        except ValueError as e:
            await i.followup.send(str(e),ephemeral=True);return None
        except Exception:
            await i.followup.send("Arcade unavailable; reopen the arcade to resume.",ephemeral=True);return None
    async def send(i,e,items):
        await i.followup.send(embed=e,view=ActionView(i.user.id,guild.id,items),ephemeral=True,allowed_mentions=discord.AllowedMentions.none())
    async def open_game(i,game):
        r=await call(i,store.arcade_start,game)
        if r is not None:await show(i,r)
    async def move(i,r,value):
        data=await call(i,store.arcade_move,r["id"],r["revision"],value)
        if data is not None:await show(i,data)
    async def abandon(i,r):
        e=discord.Embed(title="Close this run?",description="Your existing achievements remain. You can start a new run whenever you like.",color=0xD4AF37)
        async def confirm(j):
            data=await call(j,store.arcade_abandon,r["id"],r["revision"])
            if data is not None:await show(j,data)
        async def resume(j):
            data=await call(j,store.arcade_status,r["id"])
            if data is not None:await show(j,data)
        await i.response.send_message(embed=e,view=ActionView(i.user.id,guild.id,[("Confirm close",confirm),("Keep playing",resume)]),ephemeral=True)
    async def show(i,r):
        e=discord.Embed(title="AFTER DARK // "+r["title"],description=r["instructions"],color=0xD4AF37)
        e.add_field(name="RUN",value=f"{r['state'].upper()} · {r['moves']}/{r['limit']} moves",inline=False)
        items=[]
        if r["game"]=="circuit-v1":
            cells=r["cells"]
            e.add_field(name="REACTOR",value="\n".join(" ".join(("🟨" if cells[n] else "⬛")+str(n+1) for n in range(k,k+3)) for k in range(0,9,3)),inline=False)
            if r["state"]=="active":
                items=[(str(n+1)+(" ON" if cells[n] else " OFF"),lambda j,n=n:move(j,r,n)) for n in range(9)]
        elif r["game"]=="maze-v1":
            def cell(n):
                if n==r["pos"]:return "🟦"
                if n in r["walls"]:return "⬛"
                if n in r["cores"] and n not in r["collected"]:return "🟨"
                if n==24:return "🚪"
                return "⬜"
            e.add_field(name="ARCHIVE MAP",value="\n".join("".join(cell(n) for n in range(k,k+5)) for k in range(0,25,5)),inline=False)
            e.add_field(name="CORES",value=f"{len(r['collected'])}/2 · blue = you · gold = core · door = exit")
            if r["state"]=="active":
                items=[(label,lambda j,d=d:move(j,r,d)) for d,label in (("N","↑ North"),("S","↓ South"),("E","→ East"),("W","← West")) if d in r["directions"]]
        elif r["game"]=="orbit-v1":
            e.add_field(name="SHIP",value=" ".join("◆" if n==r["lane"] else "·" for n in range(3)),inline=False)
            for n,w in enumerate(r["forecast"]):
                e.add_field(name="INCOMING" if n==0 else "NEXT WAVE",value=" ".join("✕" if k in w["hazards"] else "✦" if k==w["fragment"] else "·" for k in range(3)),inline=False)
            e.add_field(name="RESOURCES",value=f"Shields {r['shield']} · Fragments {r['fragments']}",inline=False)
            if r["state"]=="active":
                items=[("Hold",lambda j:move(j,r,"H"))]
                if r["lane"]>0:items.append(("← Left",lambda j:move(j,r,"L")))
                if r["lane"]<2:items.append(("Right →",lambda j:move(j,r,"R")))
                if r["shield"]:items.append(("Shield",lambda j:move(j,r,"S")))
        else:
            e.add_field(name="DECRYPTION LOG",value="\n".join(f"{h['guess']} · {h['exact']} exact · {h['misplaced']} misplaced" for h in r["history"]) or "No guesses yet.",inline=False)
            if r["state"]=="active":
                async def enter(j):
                    actor=str(j.user.id)
                    class Guess(discord.ui.Modal,title="Enter four distinct digits"):
                        guess=discord.ui.TextInput(label="Code",min_length=4,max_length=4)
                        async def on_submit(self,k):
                            if str(k.user.id)!=actor or k.guild_id!=guild.id or k.user.bot:
                                await k.response.send_message("This form belongs to another player.",ephemeral=True);return
                            await move(k,r,str(self.guess.value))
                    await j.response.send_modal(Guess())
                items.append(("Enter code",enter))
            elif "solution" in r:e.add_field(name="SOLUTION",value=r["solution"])
        if r["state"]=="won":e.add_field(name="VICTORY",value="Personal record and achievement updated. No XP or monetary value.")
        elif r["state"] in ("lost","abandoned"):e.add_field(name="RUN CLOSED",value="Replay whenever you like. No penalty.")
        if r["state"]=="active" and len(items)<9:items.append(("Close run",lambda j:abandon(j,r)))
        items.append(("Arcade",hub.callback))
        await send(i,e,items)
    @group.command(name="arcade",description="Enter the AFTER DARK mini-game arcade")
    async def hub(i:discord.Interaction):
        data=await call(i,store.arcade_hub)
        if data is None:return
        e=discord.Embed(title="SCORPION // AFTER DARK",description="Four playable systems. Solve, explore, decode, survive. No referrals required.",color=0xD4AF37)
        items=[]
        for g in data["games"]:
            e.add_field(name=g["title"],value=g["description"]+f"\nWins: {g['wins']} · best ({g['best_label']}): {g['best'] if g['best'] is not None else '—'}"+("\nSeal: "+g["seal"] if g["seal"] else ""),inline=False)
            items.append((("Resume " if g["active"] else "Play ")+g["title"],lambda j,k=g["id"]:open_game(j,k)))
            if g["active"]:
                async def close_active(j,k=g["active"]):
                    # The button owner is rechecked by ActionView before this callback.
                    try:r=await asyncio.to_thread(store.arcade_status,str(j.user.id),k)
                    except ValueError as exc:
                        await j.response.send_message(str(exc),ephemeral=True);return
                    await abandon(j,r)
                items.append(("Close "+g["title"],close_active))
        if data["master"]:e.add_field(name="GRAND ARCHITECT",value="All four game seals earned.",inline=False)
        await send(i,e,items)

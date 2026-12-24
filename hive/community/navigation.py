"""Actor-bound Discord navigation. All actions dispatch to existing checked handlers."""
import discord

class ActionView(discord.ui.View):
    def __init__(self,actor,guild_id,actions):
        super().__init__(timeout=180)
        self.actor,self.guild_id=str(actor),guild_id
        if not 1<=len(actions)<=10:raise ValueError("One to ten navigation actions required.")
        for n,(label,handler) in enumerate(actions):
            button=discord.ui.Button(label=label,style=discord.ButtonStyle.secondary,row=n//5)
            async def invoke(interaction,action=handler):
                # Recheck inside callback as defense in depth; don't trust component routing.
                if not self.authorized(interaction):
                    await interaction.response.send_message("This panel belongs to another member.",ephemeral=True)
                    return
                await action(interaction)
            button.callback=invoke
            self.add_item(button)

    def authorized(self,i):
        return str(i.user.id)==self.actor and i.guild_id==self.guild_id and not i.user.bot

    async def interaction_check(self,i):
        if self.authorized(i):return True
        await i.response.send_message("This panel belongs to another member.",ephemeral=True)
        return False

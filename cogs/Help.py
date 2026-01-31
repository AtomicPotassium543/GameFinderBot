import disnake
from disnake.ext import commands
import config
import utils.Embeds

class HelpSetup(commands.Cog):
    """This is for the help command."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command(
            name="help",
            description="Introduction & help command."
    )
    async def help(self, inter: disnake.ApplicationCommandInteraction):

        await inter.response.defer(ephemeral=True)

        Embedder = utils.Embeds.Embeds(self.bot)
        Embed = Embedder.InfoEmbed(config.HelpMessage)

        await inter.edit_original_response(embed=Embed)

def setup(bot: commands.Bot):
    bot.add_cog(HelpSetup(bot))
from disnake.ext import commands
import disnake
import os
from dotenv import load_dotenv
import cogs.Help, cogs.Setup, cogs.FetchGames
# Load environment variables
load_dotenv()

class Bot(commands.InteractionBot):
    async def setup_hook(self) -> None:
        print("Bot is setting up...")

bot = Bot(
    intents=disnake.Intents.all(),
    command_sync_flags=commands.CommandSyncFlags.all(),
)

bot.add_cog(cogs.Help.HelpSetup(bot))
bot.add_cog(cogs.Setup.SetupCommand(bot))
bot.add_cog(cogs.FetchGames.FetchGames(bot))

@bot.event
async def on_ready():
    print(f"Bot is ready. Logged in as {bot.user}")

# Run the bot
bot.run(os.environ["TOKEN"])
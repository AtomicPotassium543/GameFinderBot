import disnake
from disnake.ext import commands

class Embeds():
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    
    def ErrorEmbed(self, errorMessage: str) -> disnake.Embed:
        Embed = disnake.Embed(
            title="Oops! An Error Occurred",
            description=f"Something went wrong while processing your request. Please try again later...\n\n```{errorMessage}```",
            color=disnake.Color.red()
        )

        Embed.set_author(name=self.bot.user.name, icon_url=self.bot.user.avatar.url)

        Embed.timestamp = disnake.utils.utcnow()
        return Embed

    def SuccessEmbed(self, message: str) -> disnake.Embed:
        Embed = disnake.Embed(
            title="Success!",
            description=message,
            color=disnake.Color.green()
        )

        Embed.set_author(name=self.bot.user.name, icon_url=self.bot.user.avatar.url)

        Embed.timestamp = disnake.utils.utcnow()
        return Embed

    def DangerEmbed(self, Message: str) -> disnake.Embed:
        Embed = disnake.Embed(
            title="Danger! Are you sure?",
            description=Message,
            color=disnake.Color.orange()
        )

        Embed.set_author(name=self.bot.user.name, icon_url=self.bot.user.avatar.url)

        Embed.timestamp = disnake.utils.utcnow()
        return Embed

    def InfoEmbed(self, message: str) -> disnake.Embed:
        Embed = disnake.Embed(
            title="Information",
            description=message,
            color=disnake.Color.blue()
        )
        Embed.set_footer(text="GameFinderBot Info")
        
        Embed.timestamp = disnake.utils.utcnow()
        return Embed

    def GameEmbed(self, Name: str, CCU: str, visits: str, Release_date: str, banner_URL: str, game_URL: str, creator_URL: str) -> disnake.Embed:
        Embed = disnake.Embed(
            title=Name,
            color=disnake.Color.blurple()
        )

        Embed.set_footer(text=f"{CCU} CCU | {visits} visits | Released on {Release_date}")

        Embed.add_field(name="🎮 Game", value=game_URL, inline=False)
        Embed.add_field(name="👤 Creator", value=creator_URL, inline=False)

        Embed.set_image(url=banner_URL)

        Embed.timestamp = disnake.utils.utcnow()
        return Embed
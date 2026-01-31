import disnake
from disnake.ext import commands
import math
from pymongo import MongoClient
from dotenv import load_dotenv
import os
import requests

load_dotenv()

UnitList = {
    "k": 1000,
    "m": 1000000,
    "b": 1000000000
}

def UnitConversion(num: str):
    last_char = num[len(num) - 1]

    try:
        float(last_char)
    except:
        return math.floor(float(num[:len(num) - 1]) * UnitList[last_char])
    
    return float(num)

Client = MongoClient(os.getenv("MONGODB_URI"))
DB = Client.get_database("GFDatabase")

CriteriaCollection = DB.get_collection("criteria")
ConfigurationCollection = DB.get_collection("Configuration")
GamesCollection = DB.get_collection("Games")

class CrtiteriaModal(disnake.ui.Modal):
    def __init__(self):
        components = [
            disnake.ui.TextInput(
                label="Minimum CCU",
                placeholder="Type the range of CCU a game needs to be tracked. (Format: min-max, e.g., 100-5000 or 50-inf)",
                custom_id="ccu",
                style=disnake.TextInputStyle.short,
                max_length=50,
            ),
            disnake.ui.TextInput(
                label="Visits",
                placeholder="Type the range of visits a game needs to be tracked. (Format: min-max, e.g., 100-5000 or 50-inf).",
                custom_id="visits",
                style=disnake.TextInputStyle.short,
            ),
            disnake.ui.TextInput(
                label="Date Released",
                placeholder="Type the date released a game needs to be tracked. (Format: YYYY-MM-DD/YYYY-MM-DD or inf).",
                custom_id="date_released",
                style=disnake.TextInputStyle.short,
            )
        ]
        super().__init__(title="Criteria Initialization", components=components, custom_id="CriteriaModal", timeout=1200)
    
    async def callback(self, inter: disnake.ModalInteraction):
        
        await inter.response.defer(ephemeral=True)

        print(f"Recieved from {inter.user.name}")

        values = inter.text_values

        CCU = values["ccu"].split("-")
        seperated_CCU = CCU

        Min_CCU = 0
        Max_CCU = -1

        if len(seperated_CCU) != 2:
            await inter.edit_original_message("Please enter a valid CCU range in the format `min-max`.")
            return
        
        try:
            Min_CCU = UnitConversion(seperated_CCU[0])
            
            Max_CCU = seperated_CCU[1]

            if Max_CCU == "inf":
                Max_CCU = -1
            else:
                Max_CCU = UnitConversion(Max_CCU)

        except:
            await inter.edit_original_message("Please enter a valid CCU range in the format `min-max`.")
            return

        Visits = values["visits"].split("-")
        seperated_Visits = Visits

        Min_Visits = 0
        Max_Visits = -1

        if len(seperated_Visits) != 2:
            await inter.edit_original_message("Please enter a valid visits range in the format `min-max`.")
            return

        try:
            Min_Visits = UnitConversion(seperated_Visits[0])

            Max_Visits = seperated_Visits[1]

            if Max_Visits == "inf":
                Max_Visits = -1
            else:
                Max_Visits = UnitConversion(Max_Visits)

        except:
            await inter.followup.send("Please enter a valid likes range in the format `min-max`.", ephemeral=True)
            return
        
        date_released = values["date_released"]
        seperated_DR = date_released.split("/")

        Min_DRNum = "0000-00-00"
        Max_DRNum = -1

        if len(seperated_DR) != 2:
            await inter.edit_original_message("Please enter a valid date released range in the format `min/max`.")
            return

        try:
            Min_DR = seperated_DR[0]

            Max_DR = seperated_DR[1]

            if Max_DR == "inf":
                Max_DRNum = -1
            else:
                Max_DRNum = Max_DR

        except:
            await inter.followup.send("Please enter a valid date released range in the format `min/max`.", ephemeral=True)
            return

        SavedCriteria = CriteriaCollection.find_one({})
        if not SavedCriteria:
            CriteriaCollection.insert_one(
                {
                    "guild_id": inter.guild.id,
                    "Min_CCU": Min_CCU,
                    "Max_CCU": Max_CCU,
                    "Min_Visits": Min_Visits,
                    "Max_Visits": Max_Visits,
                    "Min_DR": Min_DR,
                    "Max_DR": Max_DR
                }
            )
        else:
            CriteriaCollection.update_one(
                {"guild_id": inter.guild.id},
                {
                    "$set": {
                        "guild_id": inter.guild.id,
                        "Min_CCU": Min_CCU,
                        "Max_CCU": Max_CCU,
                        "Min_Visits": Min_Visits,
                        "Max_Visits": Max_Visits,
                        "Min_DR": Min_DR,
                        "Max_DR": Max_DR
                    }
                }
            )

        await inter.edit_original_message("New criterias have been set, the bot will now use them for its next tracking.")

class SetupCommand(commands.Cog):
    """This is for the initialization command."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.slash_command(
            name="set-criteria",
            description="Command to set the criteria for games."
    )
    async def criteria(self, inter: disnake.ApplicationCommandInteraction):

        if not inter.guild:
            await inter.response.send_message("This command can only be used in a server.", ephemeral=True)
            return

        if not (inter.user.guild_permissions.administrator or any(role.permissions.administrator for role in inter.user.roles)):
            await inter.response.send_message("You must be an administrator to use this command.", ephemeral=True)
            return
        
        print(f"Recieved from {inter.user.name}")

        await inter.response.send_modal(modal=CrtiteriaModal())
    
    @commands.slash_command(
            name="set-track-channel",
            description="Command to set the channel where are the tracked games will be sent."
    )
    async def set(self, inter: disnake.ApplicationCommandInteraction, channel: disnake.TextChannel):

        await inter.response.defer(ephemeral=True)

        if not inter.guild:
            await inter.edit_original_message("This command can only be used in a server.")
            return
        
        if not (inter.user.guild_permissions.administrator or any(role.permissions.administrator for role in inter.user.roles)):
            await inter.response.send_message("You must be an administrator to use this command.", ephemeral=True)
            return

        SavedChannel = ConfigurationCollection.find_one({"guild_id": inter.guild.id})

        if not SavedChannel:
            ConfigurationCollection.insert_one(
                {
                    "guild_id": inter.guild.id,
                    "TrackChannelID": channel.id
                }
            )
        else:
            ConfigurationCollection.update_one(
                {"guild_id": inter.guild.id},
                {
                    "$set": {
                        "TrackChannelID": channel.id
                    }
                }
            )

        await inter.edit_original_message(f"The tracking channel has been set to {channel.mention}.")

def setup(bot: commands.Bot):
    bot.add_cog(SetupCommand(bot))
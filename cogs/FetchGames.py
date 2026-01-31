from disnake.ext import tasks, commands
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import aiohttp
import os
from utils.Embeds import Embeds
import asyncio
from datetime import datetime
from difflib import SequenceMatcher

load_dotenv()

Client = AsyncIOMotorClient(os.getenv("MONGODB_URI"))
DB = Client.GFDatabase

CriteriaCollection = DB.criteria
ConfigurationCollection = DB.Configuration
GamesCollection = DB.games
GameLogsCollection = DB.gamelogs

Pagination_attribute = ""

class FetchGames(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.index = 0
        self.Embeds = Embeds(bot)
        self.bot = bot
        if self.bot.is_ready():
            self.FetchGame.start()
        self.NoRecommendationStreak = 0
        self.LastRecommended = ""

    def cog_unload(self):
        self.FetchGame.cancel()

    @commands.Cog.listener()
    async def on_ready(self):
        if not self.FetchGame.is_running():
            self.FetchGame.start()

    @tasks.loop(seconds=1.0)
    async def FetchGame(self):
        GameIDListCursor = GamesCollection.find().sort({ "$natural": -1 })
        GameIDList = [doc async for doc in GameIDListCursor]

        GameIDs = [game["universeId"] for game in GameIDList]

        async with aiohttp.ClientSession() as session:
            for GameID in GameIDs:
                Pagination_attribute = ""
                async with session.get(f"https://games.roblox.com/v1/games/recommendations/game/{GameID}?Limit=50&MaxRows=50&IsTruncatedResultsEnabled=false&{Pagination_attribute}") as res:
                    if res.status != 200:
                        continue
                    jsonified = await res.json()
                for game in jsonified.get("games", []):
                    universe_id = game["universeId"]
                    game_id = game["placeId"]
                    existing_game = await GamesCollection.find_one({"universeId": int(universe_id)})
                    all_games = await GamesCollection.find().to_list(length=None)
                    if not existing_game:
                        print(self.NoRecommendationStreak)
                        if len(all_games) < 50 or self.NoRecommendationStreak >= 10:
                            await GamesCollection.insert_one({"universeId": universe_id})

                        try:
                            async with session.get(f"https://thumbnails.roblox.com/v1/games/multiget/thumbnails?universeIds={universe_id}&size=768x432&format=Png") as req:
                                thumb_data = await req.json()
                                image = thumb_data["data"][0]["thumbnails"][0]["imageUrl"]
                        except:
                            continue

                        # Fetch game info async
                        async with session.get(f"https://games.roblox.com/v1/games?universeIds={universe_id},{GameID}") as req:
                            data = await req.json()
                            if not data.get("data"):
                                continue
                            parent_data = data["data"][1]
                            place_data = data["data"][0]
                            if not (place_data or parent_data):
                                continue
                        
                        DateReleased = "Unknown"
                        try:
                            DateTime_created = place_data["created"]
                            T_location = DateTime_created.find("T")
                            DateReleased = DateTime_created[:T_location]
                        except Exception as e:
                            print(f"Error: {e}")
                        
                        if not place_data:
                            print("Failed to fetch place data.")
                            continue

                        for guild in self.bot.guilds:
                            if game["creatorType"] == "Group":
                                Embed = self.Embeds.GameEmbed(
                                    Name=game["name"],
                                    CCU=str(game["playerCount"]),
                                    visits=str(place_data["visits"]),
                                    Release_date=DateReleased,
                                    banner_URL=image,
                                    game_URL=f"https://www.roblox.com/games/{game_id}",
                                    creator_URL=f"https://www.roblox.com/communities/{game['creatorId']}"
                                )
                            else:
                                Embed = self.Embeds.GameEmbed(
                                    Name=game["name"],
                                    CCU=str(game["playerCount"]),
                                    visits=str(place_data["visits"]),
                                    Release_date=DateReleased,
                                    banner_URL=image,
                                    game_URL=f"https://www.roblox.com/games/{game_id}",
                                    creator_URL=f"https://www.roblox.com/users/{game['creatorId']}/profile"
                                )
                            CriteriaData = await CriteriaCollection.find_one({"guild_id": guild.id})
                            Configuration = await ConfigurationCollection.find_one({"guild_id": guild.id})
                            if not CriteriaData:
                                continue
                            TrackChannel = None
                            if Configuration:
                                TrackChannelID = Configuration["TrackChannelID"]
                                TrackChannel = self.bot.get_channel(TrackChannelID)
                            if TrackChannel:
                                # Filter by criteria
                                if CriteriaData["Min_CCU"] > int(game["playerCount"]):
                                    self.NoRecommendationStreak += 1
                                    continue
                                if CriteriaData["Max_CCU"] != -1 and CriteriaData["Max_CCU"] < int(game["playerCount"]):
                                    self.NoRecommendationStreak += 1
                                    continue
                                if CriteriaData["Min_Visits"] > place_data["visits"]:
                                    self.NoRecommendationStreak += 1
                                    continue
                                if CriteriaData["Max_Visits"] != -1 and CriteriaData["Max_Visits"] < place_data["visits"]:
                                    self.NoRecommendationStreak += 1
                                    continue
                                
                                game_release_str = DateReleased
                                try:
                                    game_release_date = datetime.strptime(game_release_str, "%Y-%m-%d")
                                    game_release_unix = int(game_release_date.timestamp())
                                except Exception:
                                    game_release_date = None
                                
                                min_dr_str = CriteriaData["Min_DR"]
                                max_dr_str = CriteriaData["Max_DR"]
                                min_dr_unix = int(datetime.strptime(min_dr_str, "%Y-%m-%d").timestamp())
                                if max_dr_str == -1:
                                    max_dr_unix = None
                                else:
                                    max_dr_unix = int(datetime.strptime(max_dr_str, "%Y-%m-%d").timestamp())
                                if game_release_date:
                                    if not max_dr_unix:
                                        if game_release_unix <= min_dr_unix:
                                            self.NoRecommendationStreak += 1
                                            continue
                                        
                                    if not (min_dr_unix <= game_release_unix <= max_dr_unix):
                                        self.NoRecommendationStreak += 1
                                        continue
                                    
                                if not await GamesCollection.find_one({"universeId": universe_id}):
                                    await GamesCollection.insert_one({"universeId": universe_id})

                                RecommendedGameName = place_data["name"].lower()
                                name_similarity = SequenceMatcher(None, RecommendedGameName, self.LastRecommended).ratio()

                                print("reached here")

                                if name_similarity >= .5 and self.NoRecommendationStreak < 200:
                                    self.NoRecommendationStreak += 1
                                    continue
                                
                                LoggedGames = await GameLogsCollection.find_one({"guild_id": guild.id})
                                if not LoggedGames:
                                    await GameLogsCollection.insert_one({
                                        "guild_id": guild.id,
                                        "logged_games": []
                                    })
                                    LoggedGames = {"logged_games": []}
                                if universe_id in LoggedGames.get("logged_games", []):
                                    continue
                                else:
                                    await GameLogsCollection.update_one(
                                        {"guild_id": guild.id},
                                        {"$push": {"logged_games": universe_id}}
                                    )

                                print("Streak broken at ", self.NoRecommendationStreak)
                                
                                self.NoRecommendationStreak = 0
                                self.LastRecommended = place_data["name"]

                                await TrackChannel.send(embed=Embed)
                await asyncio.sleep(2)
                
def setup(bot: commands.Bot):
    bot.add_cog(FetchGames(bot))
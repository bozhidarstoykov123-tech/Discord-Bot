import aiohttp
from discord import app_commands
from daily_base import DailyBase

MEALDB_API_URL = "https://www.themealdb.com/api/json/v1/1/random.php"


async def fetch_random_recipe() -> tuple:
    async with aiohttp.ClientSession() as session:
        async with session.get(MEALDB_API_URL, timeout=aiohttp.ClientTimeout(total=8)) as resp:
            if resp.status == 200:
                data = await resp.json()
                meals = data.get("meals", [])
                if meals:
                    meal = meals[0]
                    name = meal.get("strMeal", "Mystery Dish")
                    category = meal.get("strCategory", "")
                    area = meal.get("strArea", "")
                    thumb = meal.get("strMealThumb", None)
                    text = f"**{name}**"
                    if area or category:
                        text += f" — *{area} {category}*".strip()
                    return text, thumb
    return "", None


class ROTD(DailyBase):
    config_key = 'rotd_settings'
    community_file = 'community_rotd.json'
    embed_title = 'Recipe Of The Day'
    embed_emoji = '\U0001f373'
    embed_color_name = 'orange'
    item_name = 'recipe'
    scheduler_delay = 45
    fallback_content = "**Energy Pasta** — Quick carbs to fuel your next Smash Karts session!"

    async def fetch_external(self):
        text, thumb = await fetch_random_recipe()
        if text:
            return text, thumb
        return "", None

    async def get_content(self, gid: str):
        from utils import load, save
        import random
        community = self.get_community_items(gid)
        if community:
            idx = random.randrange(len(community))
            item = community.pop(idx)
            all_data = load(self.community_file)
            all_data[gid] = community
            save(self.community_file, all_data)
            return item, None

        try:
            result = await self.fetch_external()
            if isinstance(result, tuple) and result[0]:
                return result
            if result:
                return result, None
        except Exception as e:
            print(f"[ROTD] API error: {e}")

        return self.fallback_content, None

    @app_commands.command(name="trigger_rotd", description="Test ROTD instantly (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def trigger_rotd(self, interaction):
        await self._trigger(interaction)

    @app_commands.command(name="rotd_submit", description="Submit a recipe for a future Recipe of the Day!")
    @app_commands.describe(recipe="The recipe you want to submit (name + short description)")
    async def rotd_submit(self, interaction, recipe: str):
        await self._submit(interaction, recipe)

    @app_commands.command(name="rotd_queue", description="See how many community recipes are pending (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def rotd_queue(self, interaction):
        await self._queue(interaction)


async def setup(bot):
    await bot.add_cog(ROTD(bot))

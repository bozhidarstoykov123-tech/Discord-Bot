import discord
from discord.ext import commands, tasks
from discord import app_commands
import asyncio
import aiohttp
import random
from datetime import date
from utils import load, save, err, ok

_last_run_date: dict = {}

MEALDB_API_URL = "https://www.themealdb.com/api/json/v1/1/random.php"


async def fetch_random_recipe() -> tuple:
    """Fetch a random recipe from the free TheMealDB API.
    Returns (text, image_url) or ("", None) on failure.
    """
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


class ROTD(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.rotd_scheduler.start()

    def cog_unload(self):
        self.rotd_scheduler.cancel()

    def get_config(self, gid):
        return load('config.json').get(str(gid), {}).get('rotd_settings', {})

    def get_community_recipes(self, gid):
        return load('community_rotd.json').get(str(gid), [])

    async def get_content(self, gid: str) -> tuple:
        """Priority: community-submitted recipes -> free recipe API -> static fallback.
        Returns (text, image_url)
        """
        community = self.get_community_recipes(gid)
        if community:
            idx = random.randrange(len(community))
            recipe = community.pop(idx)
            all_data = load('community_rotd.json')
            all_data[gid] = community
            save('community_rotd.json', all_data)
            return recipe, None

        try:
            text, thumb = await fetch_random_recipe()
            if text:
                return text, thumb
        except Exception as e:
            print(f"[ROTD] API error: {e}")

        return "**Energy Pasta** — Quick carbs to fuel your next Smash Karts session!", None

    async def run_rotd(self, guild):
        gid   = str(guild.id)
        m_cfg = self.get_config(guild.id)
        if not m_cfg.get('enabled', True): return

        channel = guild.get_channel(int(m_cfg.get('channel_id', 0))) if m_cfg.get('channel_id') else None
        if not channel: return

        today = date.today()
        if _last_run_date.get(gid) == today:
            return
        _last_run_date[gid] = today

        content, image_url = await self.get_content(gid)

        color_map = {"blue": discord.Color.blue(), "red": discord.Color.red(),
                     "orange": discord.Color.orange(), "purple": discord.Color.purple()}
        embed = discord.Embed(
            title="🍳 Recipe Of The Day",
            description=m_cfg.get('announcement_message', f"> {content}").replace("{content}", content),
            color=color_map.get("orange", discord.Color.orange())
        )
        if image_url:
            embed.set_thumbnail(url=image_url)

        pings = "".join([f"<@&{rid}>" for rid in m_cfg.get('mentioned_roles', [])])
        msg   = await channel.send(content=pings if pings else None, embed=embed)

        try:
            thread = await msg.create_thread(
                name=m_cfg.get('thread_name', "💬 Discussion"),
                auto_archive_duration=int(m_cfg.get('archive_duration', 1440))
            )
            if int(m_cfg.get('slowmode', 0)) > 0:
                await thread.edit(slowmode_delay=int(m_cfg.get('slowmode', 0)))
        except: pass

    @tasks.loop(hours=24)
    async def rotd_scheduler(self):
        for g in self.bot.guilds:
            await self.run_rotd(g)
            await asyncio.sleep(2)

    @rotd_scheduler.before_loop
    async def before_rotd(self):
        await self.bot.wait_until_ready()
        print("⏳ ROTD task is staggering... waiting 45 seconds on startup.")
        await asyncio.sleep(45)

    @app_commands.command(name="trigger_rotd", description="Test ROTD instantly (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def trigger_rotd(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        gid = str(interaction.guild.id)
        _last_run_date.pop(gid, None)
        await self.run_rotd(interaction.guild)
        await interaction.followup.send("✅ ROTD Posted!", ephemeral=True)

    @app_commands.command(name="rotd_submit", description="Submit a recipe for a future Recipe of the Day!")
    @app_commands.describe(recipe="The recipe you want to submit (name + short description)")
    async def rotd_submit(self, interaction: discord.Interaction, recipe: str):
        gid = str(interaction.guild.id)
        if len(recipe) > 500:
            return await interaction.response.send_message(
                embed=err("Your recipe is too long! Keep it under 500 characters."), ephemeral=True)

        data = load('community_rotd.json')
        data.setdefault(gid, [])
        data[gid].append(recipe)
        save('community_rotd.json', data)

        await interaction.response.send_message(
            embed=ok("Recipe Submitted!", f"Your recipe has been added to the queue! ({len(data[gid])} pending)"),
            ephemeral=True
        )

    @app_commands.command(name="rotd_queue", description="See how many community recipes are pending (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def rotd_queue(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        community = self.get_community_recipes(gid)
        await interaction.response.send_message(
            embed=ok("ROTD Queue", f"**{len(community)}** community-submitted recipes pending."),
            ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(ROTD(bot))

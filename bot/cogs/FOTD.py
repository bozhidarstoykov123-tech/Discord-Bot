import aiohttp
from discord import app_commands
from daily_base import DailyBase


async def fetch_random_fact() -> str:
    url = "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en"
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get("fact", "").strip()
    return ""


class FOTD(DailyBase):
    config_key = 'fotd_settings'
    community_file = 'community_fotd.json'
    embed_title = 'Fact Of The Day'
    embed_emoji = '\U0001f4da'
    embed_color_name = 'blue'
    item_name = 'fact'
    scheduler_delay = 5
    fallback_content = "Smash Karts was created by Tall Team and has been played by millions of players worldwide!"

    async def fetch_external(self) -> str:
        return await fetch_random_fact()

    @app_commands.command(name="trigger_fotd", description="Test FOTD instantly (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def trigger_fotd(self, interaction):
        await self._trigger(interaction)

    @app_commands.command(name="fotd_submit", description="Submit a fact for a future Fact of the Day!")
    @app_commands.describe(fact="The fact you want to submit")
    async def fotd_submit(self, interaction, fact: str):
        await self._submit(interaction, fact)

    @app_commands.command(name="fotd_queue", description="See how many community facts are pending (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def fotd_queue(self, interaction):
        await self._queue(interaction)


async def setup(bot):
    await bot.add_cog(FOTD(bot))

import aiohttp
import html
from discord import app_commands
from daily_base import DailyBase

TRIVIA_API_URL = "https://opentdb.com/api.php?amount=1&type=multiple"


async def fetch_trivia_question() -> str:
    async with aiohttp.ClientSession() as session:
        async with session.get(TRIVIA_API_URL, timeout=aiohttp.ClientTimeout(total=8)) as resp:
            if resp.status == 200:
                data = await resp.json()
                results = data.get("results", [])
                if results:
                    q = results[0]
                    question = html.unescape(q.get("question", ""))
                    category = html.unescape(q.get("category", ""))
                    return f"**[{category}]** {question}"
    return ""


class QOTD(DailyBase):
    config_key = 'qotd_settings'
    community_file = 'community_qotd.json'
    embed_title = 'Question Of The Day'
    embed_emoji = '\u2753'
    embed_color_name = 'red'
    item_name = 'question'
    scheduler_delay = 25
    fallback_content = "What is your absolute favorite weapon in Smash Karts?"

    async def fetch_external(self) -> str:
        return await fetch_trivia_question()

    @app_commands.command(name="trigger_qotd", description="Test QOTD instantly (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def trigger_qotd(self, interaction):
        await self._trigger(interaction)

    @app_commands.command(name="qotd_submit", description="Submit a question for a future Question of the Day!")
    @app_commands.describe(question="The question you want to submit")
    async def qotd_submit(self, interaction, question: str):
        await self._submit(interaction, question)

    @app_commands.command(name="qotd_queue", description="See how many community questions are pending (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def qotd_queue(self, interaction):
        await self._queue(interaction)


async def setup(bot):
    await bot.add_cog(QOTD(bot))

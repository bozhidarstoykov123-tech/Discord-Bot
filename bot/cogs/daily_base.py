import discord
from discord.ext import commands, tasks
from discord import app_commands
import asyncio
import random
from datetime import date
from utils import load, save, err, ok

_last_run_date: dict = {}

COLOR_MAP = {
    "blue": discord.Color.blue(),
    "red": discord.Color.red(),
    "orange": discord.Color.orange(),
    "purple": discord.Color.purple(),
}


class DailyBase(commands.Cog):
    config_key: str           # e.g. 'fotd_settings'
    community_file: str       # e.g. 'community_fotd.json'
    embed_title: str          # e.g. 'Fact Of The Day'
    embed_emoji: str          # e.g. 'book'
    embed_color_name: str     # key in COLOR_MAP
    item_name: str            # e.g. 'fact' (for submit/queue messages)
    scheduler_delay: int      # seconds to wait on startup before first run
    fallback_content: str     # static fallback when community + API are empty

    def __init__(self, bot):
        self.bot = bot
        self._scheduler_task = self._create_scheduler()
        self._scheduler_task.start()

    def cog_unload(self):
        self._scheduler_task.cancel()

    def _create_scheduler(self):
        @tasks.loop(hours=24)
        async def scheduler():
            for g in self.bot.guilds:
                await self.run_daily(g)
                await asyncio.sleep(2)

        @scheduler.before_loop
        async def before():
            await self.bot.wait_until_ready()
            await asyncio.sleep(self.scheduler_delay)

        return scheduler

    def get_config(self, gid):
        return load('config.json').get(str(gid), {}).get(self.config_key, {})

    def get_community_items(self, gid):
        return load(self.community_file).get(str(gid), [])

    async def fetch_external(self) -> str:
        return ""

    async def get_content(self, gid: str):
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
            if result:
                return result, None
        except Exception as e:
            print(f"[{type(self).__name__}] API error: {e}")

        return self.fallback_content, None

    def build_embed(self, content, image_url, m_cfg):
        embed = discord.Embed(
            title=f"{self.embed_emoji} {self.embed_title}",
            description=m_cfg.get('announcement_message', f"> {content}").replace("{content}", content),
            color=COLOR_MAP.get(self.embed_color_name, discord.Color.blue()),
        )
        if image_url:
            embed.set_thumbnail(url=image_url)
        return embed

    async def run_daily(self, guild):
        gid = str(guild.id)
        m_cfg = self.get_config(guild.id)
        if not m_cfg.get('enabled', True):
            return

        channel = guild.get_channel(int(m_cfg.get('channel_id', 0))) if m_cfg.get('channel_id') else None
        if not channel:
            return

        today = date.today()
        cache_key = f"{type(self).__name__}:{gid}"
        if _last_run_date.get(cache_key) == today:
            return
        _last_run_date[cache_key] = today

        result = await self.get_content(gid)
        if isinstance(result, tuple):
            content, image_url = result
        else:
            content, image_url = result, None

        embed = self.build_embed(content, image_url, m_cfg)

        pings = "".join([f"<@&{rid}>" for rid in m_cfg.get('mentioned_roles', [])])
        msg = await channel.send(content=pings if pings else None, embed=embed)

        try:
            thread = await msg.create_thread(
                name=m_cfg.get('thread_name', "Discussion"),
                auto_archive_duration=int(m_cfg.get('archive_duration', 1440)),
            )
            if int(m_cfg.get('slowmode', 0)) > 0:
                await thread.edit(slowmode_delay=int(m_cfg.get('slowmode', 0)))
        except:
            pass

    async def _trigger(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        gid = str(interaction.guild.id)
        cache_key = f"{type(self).__name__}:{gid}"
        _last_run_date.pop(cache_key, None)
        await self.run_daily(interaction.guild)
        await interaction.followup.send(f"Posted!", ephemeral=True)

    async def _submit(self, interaction: discord.Interaction, content: str):
        gid = str(interaction.guild.id)
        if len(content) > 500:
            return await interaction.response.send_message(
                embed=err(f"Your {self.item_name} is too long! Keep it under 500 characters."),
                ephemeral=True,
            )
        data = load(self.community_file)
        data.setdefault(gid, [])
        data[gid].append(content)
        save(self.community_file, data)
        await interaction.response.send_message(
            embed=ok(
                f"{self.item_name.capitalize()} Submitted!",
                f"Your {self.item_name} has been added to the queue! ({len(data[gid])} pending)",
            ),
            ephemeral=True,
        )

    async def _queue(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        community = self.get_community_items(gid)
        await interaction.response.send_message(
            embed=ok(
                f"{type(self).__name__} Queue",
                f"**{len(community)}** community-submitted {self.item_name}s pending.",
            ),
            ephemeral=True,
        )

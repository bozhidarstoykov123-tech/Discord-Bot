import random
from discord import app_commands
from daily_base import DailyBase

FALLBACK_SONGS = [
    "**Metamorphosis** by *INTERWORLD* — Ultimate high-speed drifts and rocket kills.",
    "**Just Lose It** by *Eminem* — Old-school chaos energy for tight lobbies.",
    "**Mortals** by *Warriyo* — Smooth synth waves perfect for clutch plays.",
    "**Sahara** by *Hensonn* — Dark phonk for sneaky last-place comebacks.",
    "**Faded** by *Alan Walker* — Calm-to-intense build for ranked grinding.",
    "**Soulja Boy Tell 'Em** by *Soulja Boy* — Pure hype, pure chaos.",
    "**Heat Waves** by *Glass Animals* — Chill vibes between rounds.",
    "**Industry Baby** by *Lil Nas X* — Confidence boost before a 1v1.",
    "**Edge of Seventeen** (Phonk Remix) — Dark and aggressive drift energy.",
    "**Levitating** by *Dua Lipa* — Pure fun for casual lobbies.",
    "**Murder In My Mind** by *Kordhell* — Aggressive phonk for sweaty matches.",
    "**Bad Habit** by *Steve Lacy* — Smooth groove for relaxed sessions.",
    "**Take On Me** (Synthwave Remix) — Retro arcade energy.",
    "**Stay** by *The Kid LAROI & Justin Bieber* — Catchy hooks for grinding XP.",
    "**Type Beat — Slowed + Reverb** — Atmospheric vibes for night sessions.",
    "**One Kiss** by *Calvin Harris & Dua Lipa* — Upbeat EDM for fast rounds.",
    "**Knock You Down** by *Keys N Krates* — High-tempo bass for kart chaos.",
    "**Phonk House Mix 2026** — Underground beats, perfect drift rhythm.",
    "**Rasputin** (Majulah Remix) — Unexpectedly perfect for sharp turns.",
    "**Bring Me to Life** by *Evanescence* — Epic energy for boss-level matches.",
]


class SOTD(DailyBase):
    config_key = 'sotd_settings'
    community_file = 'community_sotd.json'
    embed_title = 'Song Of The Day'
    embed_emoji = '\U0001f3b5'
    embed_color_name = 'purple'
    item_name = 'song'
    scheduler_delay = 65
    fallback_content = ""

    async def get_content(self, gid: str):
        from utils import load, save
        community = self.get_community_items(gid)
        if community:
            idx = random.randrange(len(community))
            song = community.pop(idx)
            all_data = load(self.community_file)
            all_data[gid] = community
            save(self.community_file, all_data)
            return song, None

        return random.choice(FALLBACK_SONGS), None

    @app_commands.command(name="trigger_sotd", description="Test SOTD instantly (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def trigger_sotd(self, interaction):
        await self._trigger(interaction)

    @app_commands.command(name="sotd_submit", description="Submit a song for a future Song of the Day!")
    @app_commands.describe(song="Format suggestion: 'Song Name by Artist - short vibe description'")
    async def sotd_submit(self, interaction, song: str):
        await self._submit(interaction, song)

    @app_commands.command(name="sotd_queue", description="See how many community songs are pending (Admin)")
    @app_commands.default_permissions(administrator=True)
    async def sotd_queue(self, interaction):
        await self._queue(interaction)


async def setup(bot):
    await bot.add_cog(SOTD(bot))

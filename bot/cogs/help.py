import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timezone

# ── Category data ─────────────────────────────────────────────────────────────

CATEGORIES = [
    {
        "label": "🏠 Home",
        "emoji": "🏠",
        "title": "SMASH BOT — Help Menu",
        "color": discord.Color.blurple(),
        "description": (
            "Welcome to **SMASH BOT**! Use the buttons below to browse categories.\n\n"
            "**🛡️ Moderation** — Ban, mute, warn, and manage the server\n"
            "**🎮 Games** — Fun commands and mini-games\n"
            "**📊 Leveling** — XP, ranks, and leaderboards\n"
            "**🤖 AI Assistant** — Powered by Gemini AI\n"
            "**⏰ Reminders** — Personal reminders via DM\n"
            "**🎉 Giveaways** — Host and manage giveaways\n"
            "**🏎️ Tournament** — Smash Karts tournament system\n"
            "**📖 Story** — One Word Story game\n"
            "**🔢 Counting** — Counting game with leaderboard\n"
            "**📺 YouTube** — YouTube upload alerts\n"
            "**📅 Daily** — Fact, Quote, Recipe, Song of the Day\n"
            "**📈 Stats** — Server statistics\n\n"
            "**Tip:** Commands with `[...]` have optional options."
        ),
        "fields": []
    },
    {
        "label": "🛡️ Moderation",
        "emoji": "🛡️",
        "title": "🛡️ Moderation",
        "color": discord.Color.red(),
        "description": "Commands for managing members and the server. Most require **Manage Guild** or **Moderator** permissions.",
        "fields": [
            ("Punishments", (
                "`/ban @member [reason] [days]` — Permanently ban\n"
                "`/unban <user_id>` — Unban by ID\n"
                "`/softban @member [reason]` — Ban + unban (clears messages)\n"
                "`/tempban @member <hours> [reason]` — Temporary ban\n"
                "`/kick @member [reason]` — Kick from server\n"
                "`/mute @member <minutes> [reason]` — Timeout member\n"
                "`/unmute @member` — Remove timeout"
            )),
            ("Warnings", (
                "`/warn @member <reason>` — Warn a member\n"
                "`/warnings @member` — View warnings\n"
                "`/clearwarns @member` — Clear all warnings\n"
                "`/note @member <note>` — Add private mod note\n"
                "`/notes @member` — View mod notes"
            )),
            ("Channel Management", (
                "`/clear <amount>` — Delete messages (1–100)\n"
                "`/slowmode <seconds>` — Set slowmode (0 to disable)\n"
                "`/lock [channel]` — Lock a channel\n"
                "`/unlock [channel]` — Unlock a channel\n"
                "`/hide [channel]` — Hide from members\n"
                "`/unhide [channel]` — Unhide channel"
            )),
            ("Server Tools", (
                "`/nick @member [nickname]` — Change/reset nickname\n"
                "`/role @member @role` — Add or remove a role\n"
                "`/massrole add/remove @role` — Apply role to all\n"
                "`/announce <title> <message> [channel]` — Send embed announcement\n"
                "`/setlogchannel #channel` — Set mod log channel\n"
                "`/setwelcome #channel` — Set welcome channel\n"
                "`/setautorole @role` — Set auto-role for new members\n"
                "`/serverinfo` — Show server info\n"
                "`/userinfo [@member]` — Detailed member info"
            )),
        ]
    },
    {
        "label": "🎮 Games",
        "emoji": "🎮",
        "title": "🎮 Games & Fun",
        "color": discord.Color.purple(),
        "description": "Fun commands and mini-games anyone can use.",
        "fields": [
            ("Mini-Games", (
                "`/rps <choice>` — Rock Paper Scissors vs the bot\n"
                "`/tictactoe @member` — Play Tic Tac Toe with someone\n"
                "`/hangman` — Play Hangman (guess the word!)\n"
                "`/trivia` — Answer a random trivia question\n"
                "`/guess` — Guess a number between 1–100"
            )),
            ("Random & Fun", (
                "`/8ball <question>` — Ask the magic 8-ball\n"
                "`/coinflip` — Flip a coin\n"
                "`/roll [sides]` — Roll a dice (default: 6)\n"
                "`/joke` — Get a random joke\n"
                "`/avatar [@member]` — Show full-size avatar"
            )),
            ("Poll", (
                "`/poll <question> [options] [duration]` — Create a poll\n"
                "• Separate options with `|` e.g. `Yes|No|Maybe`\n"
                "• Leave options empty for 👍👎 poll\n"
                "• Duration e.g. `30m`, `2h` (optional)"
            )),
        ]
    },
    {
        "label": "📊 Leveling",
        "emoji": "📊",
        "title": "📊 Leveling & XP",
        "color": discord.Color.gold(),
        "description": "Earn XP by chatting in the server and climb the leaderboard!",
        "fields": [
            ("Commands", (
                "`/rank [@member]` — Check XP, level, and progress bar\n"
                "`/leaderboard [page]` — Server XP leaderboard (10 per page)\n"
                "`/userinfo [@member]` — Also shows level, XP, and badges"
            )),
            ("How XP Works", (
                "• Send messages to earn XP\n"
                "• Cooldown between XP gains (no spam farming)\n"
                "• Level formula: each level requires more XP than the last\n"
                "• Badges are awarded at milestone levels"
            )),
        ]
    },
    {
        "label": "🤖 AI",
        "emoji": "🤖",
        "title": "🤖 AI Assistant",
        "color": discord.Color.teal(),
        "description": "Powered by **Google Gemini AI** — can chat, generate images, and more.",
        "fields": [
            ("How to Use", (
                "**Mention the bot** in any message to chat with the AI\n"
                "Example: `@SMASH BOT what is the capital of France?`\n\n"
                "**Generate an image:** Include `generate image` or `create image` in your message\n"
                "Example: `@SMASH BOT generate image of a racing kart`"
            )),
            ("Commands", (
                "`/ai_status` — Check AI load, daily usage stats\n"
                "`/ai_emoji <description>` — Render a custom emoji into chat via AI"
            )),
            ("Notes", (
                "• The AI remembers context within the same conversation thread\n"
                "• Image generation may be slower than text responses\n"
                "• Responses are filtered to keep the chat safe"
            )),
        ]
    },
    {
        "label": "⏰ Reminders",
        "emoji": "⏰",
        "title": "⏰ Personal Reminders",
        "color": discord.Color.green(),
        "description": "Set reminders and the bot will DM you when they fire. Survives bot restarts!",
        "fields": [
            ("Commands", (
                "`/remind <duration> <message>` — Set a reminder\n"
                "`/reminders` — List your active reminders\n"
                "`/remindcancel <id>` — Cancel a reminder by ID"
            )),
            ("Duration Formats", (
                "`30s` — 30 seconds\n"
                "`15m` — 15 minutes\n"
                "`2h` — 2 hours\n"
                "`1d` — 1 day\n"
                "`1h30m` — 1 hour 30 minutes\n"
                "Maximum: **30 days** | Up to **10 active** reminders per user"
            )),
        ]
    },
    {
        "label": "🎉 Giveaways",
        "emoji": "🎉",
        "title": "🎉 Giveaway System",
        "color": discord.Color.gold(),
        "description": "Host giveaways with automatic winner selection. Requires **Manage Guild**.",
        "fields": [
            ("Commands", (
                "`/giveaway <duration> <prize> [winners] [channel]` — Start a giveaway\n"
                "`/gend <message_id>` — End a giveaway early\n"
                "`/greroll <message_id>` — Re-roll new winners"
            )),
            ("How it Works", (
                "1. Admin runs `/giveaway 1h Nitro Classic winners:2`\n"
                "2. Bot posts an embed — members react with 🎉 to enter\n"
                "3. When time's up, bot picks random winners and announces them\n"
                "4. Use `/greroll` if a winner doesn't claim their prize\n\n"
                "• Duration formats: `10m`, `2h`, `1d` (max 30 days)\n"
                "• Up to **20 winners** per giveaway\n"
                "• Giveaways survive bot restarts"
            )),
        ]
    },
    {
        "label": "🏎️ Tournament",
        "emoji": "🏎️",
        "title": "🏎️ Smash Karts Tournament",
        "color": discord.Color.orange(),
        "description": "Run single-elimination Smash Karts tournaments with bracket generation.",
        "fields": [
            ("Setup (Admin)", (
                "`/tcreate <name> [max_players]` — Create tournament (4/8/16/32 players)\n"
                "`/tadd @member [player_name]` — Add a member (pings them)\n"
                "`/tstart` — Generate bracket and start\n"
                "`/tend` — Cancel the tournament"
            )),
            ("Players", (
                "`/tjoin [player_name]` — Join the tournament\n"
                "`/tleave` — Leave (registration only)\n"
                "`/tplayers` — See all registered players\n"
                "`/tbracket` — View current bracket"
            )),
            ("During Tournament (Admin)", (
                "`/tresult <round> <match> <winner>` — Report match winner\n"
                "• Bracket auto-advances after each result\n"
                "• BYEs are handled automatically\n"
                "• Bot announces the champion when the final is done"
            )),
        ]
    },
    {
        "label": "📖 Story",
        "emoji": "📖",
        "title": "📖 One Word Story",
        "color": discord.Color.purple(),
        "description": "Build a story together — one word at a time! Each message must be a single word.",
        "fields": [
            ("Setup (Admin)", (
                "`/story setchannel #channel` — Set the story channel\n"
                "`/story enable` — Enable the story game\n"
                "`/story disable` — Disable the story game\n"
                "`/story reset` — Reset the story"
            )),
            ("View", (
                "`/story show` — Show the current story\n"
                "`/story info` — Channel and settings info\n"
                "`/story stats [@member]` — View a user's story contributions\n"
                "`/story lb` — Story contribution leaderboard"
            )),
            ("Rules", (
                "• One word per message in the story channel\n"
                "• You can't send two words in a row — wait for someone else!\n"
                "• The story grows until reset"
            )),
        ]
    },
    {
        "label": "🔢 Counting",
        "emoji": "🔢",
        "title": "🔢 Counting Game",
        "color": discord.Color.blue(),
        "description": "Count together as a server! One number at a time, and don't ruin the count!",
        "fields": [
            ("Setup (Admin)", (
                "`/counting setchannel #channel` — Set the counting channel\n"
                "`/counting enable` — Enable counting\n"
                "`/counting disable` — Disable counting\n"
                "`/counting goal <number>` — Set a counting goal\n"
                "`/counting reset` — Reset count to 0\n"
                "`/counting shamerole @role` — Role given when count is ruined\n"
                "`/counting allowsameuser` — Toggle same-user counting"
            )),
            ("View", (
                "`/counting info` — Current count and settings\n"
                "`/counting stats [@member]` — A user's counting stats\n"
                "`/counting lb` — Counting leaderboard\n"
                "`/counting fails` — Hall of shame (who ruined it most)"
            )),
        ]
    },
    {
        "label": "📺 YouTube",
        "emoji": "📺",
        "title": "📺 YouTube Alerts",
        "color": discord.Color.red(),
        "description": "Get notified when a YouTube channel uploads a new video. Requires **Manage Guild**.",
        "fields": [
            ("Commands", (
                "`/youtube add <url> #channel` — Track a YouTube channel\n"
                "`/youtube remove <channel_id>` — Remove a tracker\n"
                "`/youtube list` — List all tracked channels\n"
                "`/youtube toggle <channel_id>` — Enable/disable an alert\n"
                "`/youtube setmessage <channel_id> <message>` — Custom alert message\n"
                "`/youtube latest <channel_id>` — Show the latest video\n"
                "`/youtube test <channel_id>` — Send a test alert"
            )),
            ("Custom Message Variables", (
                "`{title}` — Video title\n"
                "`{url}` — Video URL\n"
                "`{channel}` — Channel name\n"
                "`{date}` — Upload date"
            )),
        ]
    },
    {
        "label": "📅 Daily",
        "emoji": "📅",
        "title": "📅 Daily Modules",
        "color": discord.Color.green(),
        "description": "Automated daily posts — Fact, Quote, Recipe, and Song of the Day. Requires **Manage Guild** to configure.",
        "fields": [
            ("Commands", (
                "`/fotd_submit <channel>` — Set Fact of the Day channel\n"
                "`/qotd_submit <channel>` — Set Quote of the Day channel\n"
                "`/rotd_submit <channel>` — Set Recipe of the Day channel\n"
                "`/sotd_submit <channel>` — Set Song of the Day channel\n\n"
                "`/fotd_queue` — View the fact queue\n"
                "`/qotd_queue` — View the quote queue\n"
                "`/rotd_queue` — View the recipe queue\n"
                "`/sotd_queue` — View the song queue"
            )),
            ("Manual Trigger (Admin)", (
                "`/trigger_fotd` — Send Fact of the Day now\n"
                "`/trigger_qotd` — Send Quote of the Day now\n"
                "`/trigger_rotd` — Send Recipe of the Day now\n"
                "`/trigger_sotd` — Send Song of the Day now"
            )),
        ]
    },
    {
        "label": "📈 Stats",
        "emoji": "📈",
        "title": "📈 Server Stats",
        "color": discord.Color.blurple(),
        "description": "Server statistics and bot information.",
        "fields": [
            ("Commands", (
                "`/stats` — Full server stats: member counts, channels, boosts, uptime, top XP earners\n"
                "`/serverinfo` — Server info (also in Moderation)\n"
                "`/userinfo [@member]` — Member info with XP, level, warnings, badges"
            )),
        ]
    },
]


# ── View ──────────────────────────────────────────────────────────────────────

class HelpView(discord.ui.View):
    def __init__(self, author_id: int):
        super().__init__(timeout=120)
        self.author_id = author_id
        self.page = 0
        self._add_buttons()

    def _add_buttons(self):
        self.clear_items()
        # Home button
        home_btn = discord.ui.Button(
            label="🏠", style=discord.ButtonStyle.secondary,
            custom_id="home", disabled=(self.page == 0), row=0
        )
        home_btn.callback = self._home
        self.add_item(home_btn)

        # Prev
        prev_btn = discord.ui.Button(
            label="◀", style=discord.ButtonStyle.secondary,
            custom_id="prev", disabled=(self.page <= 0), row=0
        )
        prev_btn.callback = self._prev
        self.add_item(prev_btn)

        # Page indicator (disabled button)
        page_btn = discord.ui.Button(
            label=f"{self.page + 1}/{len(CATEGORIES)}",
            style=discord.ButtonStyle.secondary,
            disabled=True, row=0
        )
        self.add_item(page_btn)

        # Next
        next_btn = discord.ui.Button(
            label="▶", style=discord.ButtonStyle.secondary,
            custom_id="next", disabled=(self.page >= len(CATEGORIES) - 1), row=0
        )
        next_btn.callback = self._next
        self.add_item(next_btn)

        # Category select menu
        options = [
            discord.SelectOption(
                label=cat["label"],
                value=str(i),
                default=(i == self.page)
            )
            for i, cat in enumerate(CATEGORIES)
        ]
        select = discord.ui.Select(
            placeholder="Jump to a category…",
            options=options,
            row=1
        )
        select.callback = self._select
        self.add_item(select)

    def build_embed(self) -> discord.Embed:
        cat = CATEGORIES[self.page]
        em = discord.Embed(
            title=cat["title"],
            description=cat["description"],
            color=cat["color"],
            timestamp=datetime.now(timezone.utc)
        )
        for name, value in cat.get("fields", []):
            em.add_field(name=name, value=value, inline=False)
        em.set_footer(text=f"SMASH BOT Help · Page {self.page + 1}/{len(CATEGORIES)}")
        return em

    async def _check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "This menu belongs to someone else! Run `/help` yourself.", ephemeral=True)
            return False
        return True

    async def _home(self, interaction: discord.Interaction):
        if not await self._check(interaction): return
        self.page = 0
        self._add_buttons()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _prev(self, interaction: discord.Interaction):
        if not await self._check(interaction): return
        self.page = max(0, self.page - 1)
        self._add_buttons()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _next(self, interaction: discord.Interaction):
        if not await self._check(interaction): return
        self.page = min(len(CATEGORIES) - 1, self.page + 1)
        self._add_buttons()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _select(self, interaction: discord.Interaction):
        if not await self._check(interaction): return
        self.page = int(interaction.data["values"][0])
        self._add_buttons()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True


# ── Cog ───────────────────────────────────────────────────────────────────────

class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show the full SMASH BOT help menu")
    @app_commands.describe(category="Jump straight to a category")
    @app_commands.choices(category=[
        app_commands.Choice(name="🛡️ Moderation", value="1"),
        app_commands.Choice(name="🎮 Games", value="2"),
        app_commands.Choice(name="📊 Leveling", value="3"),
        app_commands.Choice(name="🤖 AI Assistant", value="4"),
        app_commands.Choice(name="⏰ Reminders", value="5"),
        app_commands.Choice(name="🎉 Giveaways", value="6"),
        app_commands.Choice(name="🏎️ Tournament", value="7"),
        app_commands.Choice(name="📖 Story", value="8"),
        app_commands.Choice(name="🔢 Counting", value="9"),
        app_commands.Choice(name="📺 YouTube", value="10"),
        app_commands.Choice(name="📅 Daily", value="11"),
        app_commands.Choice(name="📈 Stats", value="12"),
    ])
    async def help(self, interaction: discord.Interaction, category: str = "0"):
        view = HelpView(author_id=interaction.user.id)
        view.page = int(category)
        view._add_buttons()
        await interaction.response.send_message(embed=view.build_embed(), view=view, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Help(bot))

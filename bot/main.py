import os
import json
import time
import threading
import builtins
import discord
from discord.ext import commands
from dashboard import app

intents = discord.Intents.all()

# ── Cache refresh (called by dashboard on save) ────────────
def refresh_bot_cache():
    try:
        bot = builtins._bot
        for key in bot.cached_data:
            bot.cached_data[key] = {}

        if os.path.exists('config.json'):
            with open('config.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                for gid, cfg in data.items():
                    bot.cached_data['moderation'][gid] = cfg
                    if 'welcomer' in cfg:
                        bot.cached_data['welcomer'][gid] = cfg['welcomer']

        for key in ['levels', 'counting', 'story']:
            filename = f"{key}.json"
            if os.path.exists(filename):
                with open(filename, 'r', encoding='utf-8') as f:
                    bot.cached_data[key] = json.load(f)

        if os.path.exists('youtube.json'):
            with open('youtube.json', 'r', encoding='utf-8') as f:
                bot.cached_data['youtube'] = json.load(f)

        print("✅ Cache refreshed")
    except Exception as e:
        print(f"❌ Cache error: {e}")

builtins.refresh_bot_cache = refresh_bot_cache


# ── Bot class ─────────────────────────────────────────────
class SmashBot(commands.Bot):
    async def setup_hook(self):
        print("🔧 setup_hook running...")
        builtins._bot = self
        builtins.refresh_bot_cache = refresh_bot_cache
        if os.path.exists('cogs'):
            for filename in sorted(os.listdir('cogs')):
                if filename.endswith('.py') and not filename.startswith('__'):
                    cog_name = f'cogs.{filename[:-3]}'
                    try:
                        await self.load_extension(cog_name)
                        print(f"✅ Loaded: {cog_name}")
                    except Exception as e:
                        print(f"❌ Failed {cog_name}: {e}")
        refresh_bot_cache()


def make_bot():
    bot = SmashBot(command_prefix="!", intents=intents)
    bot.cached_data = {
        'moderation': {},
        'levels':     {},
        'counting':   {},
        'story':      {},
        'welcomer':   {},
        'youtube':    {}
    }
    builtins._bot = bot
    app.config['BOT'] = bot
    return bot


# ── on_ready (registered per-instance via make_bot closure) ─
def register_events(bot):
    @bot.event
    async def on_ready():
        try:
            synced = await bot.tree.sync()
            print(f"✅ Synced {len(synced)} slash commands")
        except Exception as e:
            print(f"❌ Sync error: {e}")
        print(f"✅ {bot.user.name} is online!")
        await bot.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.playing, name="/help 🎮"
            )
        )


# ── Flask (runs once, stays alive across bot restarts) ─────
def run_dashboard():
    port = int(os.environ.get("PORT", 10000))
    print(f"🌐 Dashboard on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)


# ── Watchdog loop ─────────────────────────────────────────
def watchdog(token: str):
    RETRY_START = 5
    RETRY_MAX   = 60
    retry_delay = RETRY_START
    attempt     = 0

    while True:
        attempt += 1
        print(f"\n{'='*46}")
        print(f"🔄  SMASH BOT — start attempt #{attempt}")
        print(f"{'='*46}\n", flush=True)

        bot = make_bot()
        register_events(bot)
        start_time = time.time()

        try:
            bot.run(token, log_handler=None)
            # bot.run returned cleanly (e.g. KeyboardInterrupt propagated)
            print("\n✅ Bot exited cleanly — stopping watchdog.", flush=True)
            break

        except discord.LoginFailure:
            print("❌ Invalid DISCORD_TOKEN — not retrying.", flush=True)
            break

        except KeyboardInterrupt:
            print("🛑 Interrupted by user.", flush=True)
            break

        except Exception as exc:
            uptime = time.time() - start_time
            print(f"\n⚠️  Bot crashed after {uptime:.0f}s: {exc}", flush=True)

            # If it ran successfully for a while, reset backoff
            if uptime > 30:
                retry_delay = RETRY_START

            print(f"⏳ Restarting in {retry_delay}s...\n", flush=True)
            time.sleep(retry_delay)
            retry_delay = min(retry_delay * 2, RETRY_MAX)


# ── Entry point ───────────────────────────────────────────
if __name__ == '__main__':
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        print("❌ DISCORD_TOKEN not set!")
    else:
        flask_thread = threading.Thread(target=run_dashboard, daemon=True)
        flask_thread.start()
        print("🚀 Starting bot...")
        watchdog(token)

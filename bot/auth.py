"""
Discord OAuth2 login + multi-server permission checking.

Flow:
  1. User clicks "Login with Discord" -> /login
  2. Discord redirects back to /callback with a `code`
  3. We exchange the code for an access token
  4. We fetch the user's identity (/users/@me) and their guilds (/users/@me/guilds)
  5. We cross-reference: which of those guilds also have OUR bot in them
     (checked against bot.guilds, the actual list the bot is connected to)
  6. Of those, we keep only guilds where the user has ADMINISTRATOR permission
  7. Store user_id + their permitted guild_ids in the Flask session (signed cookie)
  8. Every dashboard page checks session before rendering that guild's settings
"""

import os
import time
import requests
from functools import wraps
from flask import session, redirect, url_for, request, current_app, abort

DISCORD_API = "https://discord.com/api/v10"

CLIENT_ID     = os.environ.get("DISCORD_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("DISCORD_CLIENT_SECRET", "")
# Must exactly match a Redirect registered in the Discord Developer Portal
REDIRECT_URI  = os.environ.get("DISCORD_REDIRECT_URI", "http://localhost:10000/callback")

ADMINISTRATOR_BIT = 0x8  # Discord permission bit for ADMINISTRATOR

# Simple in-memory cache so we don't hit Discord's API on every single page load.
# Keyed by user_id -> {"guilds": [...], "expires": timestamp}
_guild_cache: dict = {}
CACHE_TTL_SECONDS = 60


def get_oauth_url() -> str:
    """Build the Discord OAuth2 authorization URL."""
    scope = "identify guilds"
    return (
        f"https://discord.com/oauth2/authorize"
        f"?client_id={CLIENT_ID}"
        f"&redirect_uri={requests.utils.quote(REDIRECT_URI, safe='')}"
        f"&response_type=code"
        f"&scope={requests.utils.quote(scope)}"
    )


def exchange_code_for_token(code: str) -> dict | None:
    """Exchange an OAuth2 authorization code for an access token."""
    data = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    try:
        resp = requests.post(f"{DISCORD_API}/oauth2/token", data=data, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"❌ OAuth2 token exchange failed: {e}")
        return None


def fetch_discord_user(access_token: str) -> dict | None:
    """Fetch the logged-in user's basic identity."""
    headers = {"Authorization": f"Bearer {access_token}"}
    try:
        resp = requests.get(f"{DISCORD_API}/users/@me", headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"❌ Failed to fetch Discord user: {e}")
        return None


def fetch_user_guilds(access_token: str) -> list:
    """Fetch the list of guilds the logged-in user is a member of."""
    headers = {"Authorization": f"Bearer {access_token}"}
    try:
        resp = requests.get(f"{DISCORD_API}/users/@me/guilds", headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"❌ Failed to fetch user guilds: {e}")
        return []


def get_admin_guilds_for_user(user_id: str, access_token: str = None) -> list:
    """
    Returns a list of guilds (id, name, icon) where:
      - the bot is currently present, AND
      - the logged-in user has ADMINISTRATOR permission

    Uses a short-lived cache to avoid hammering Discord's API on every page nav.
    """
    now = time.time()
    cached = _guild_cache.get(user_id)
    if cached and cached["expires"] > now:
        return cached["guilds"]

    bot = current_app.config.get("BOT")
    if not bot or not access_token:
        return []

    bot_guild_ids = {str(g.id) for g in bot.guilds}

    user_guilds = fetch_user_guilds(access_token)
    admin_guilds = []
    for g in user_guilds:
        perms = int(g.get("permissions", 0))
        is_admin = (perms & ADMINISTRATOR_BIT) == ADMINISTRATOR_BIT or g.get("owner", False)
        if is_admin and g["id"] in bot_guild_ids:
            admin_guilds.append({
                "id": g["id"],
                "name": g["name"],
                "icon": g.get("icon"),
            })

    _guild_cache[user_id] = {"guilds": admin_guilds, "expires": now + CACHE_TTL_SECONDS}
    return admin_guilds


def login_required(f):
    """Decorator: redirect to /login if the user has no active session."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def guild_admin_required(f):
    """
    Decorator for routes like /server/<gid>/moderation.
    Ensures:
      1. The user is logged in
      2. The user has ADMINISTRATOR permission in this specific guild
      3. The bot is actually in this guild
    Aborts with 403 otherwise.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))

        gid = kwargs.get("gid")
        access_token = session.get("access_token")
        allowed_guilds = get_admin_guilds_for_user(session["user_id"], access_token)
        allowed_ids = {g["id"] for g in allowed_guilds}

        if gid not in allowed_ids:
            abort(403)

        return f(*args, **kwargs)
    return decorated

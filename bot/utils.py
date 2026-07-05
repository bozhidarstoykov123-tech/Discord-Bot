import json, os, re, discord

def load(f):
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}

def save(f, d):
    json.dump(d, open(f, 'w', encoding='utf-8'), indent=2)

def ok(title, desc=None, color=discord.Color.green()):
    return discord.Embed(title=f"✅ {title}", description=desc, color=color)

def err(desc):
    return discord.Embed(title="❌ Error", description=desc, color=discord.Color.red())

def info(title, desc=None, color=discord.Color.blue()):
    return discord.Embed(title=title, description=desc, color=color)

MEDALS = ['🥇','🥈','🥉']

def medal(i):
    return MEDALS[i] if i < 3 else f"**{i+1}.**"

def rank_class(i):
    return ['gold','silver','bronze'][i] if i < 3 else ''

# ── XP / Leveling ─────────────────────────────────────────
def xp_for_level(level):
    return 5 * (level ** 2) + 50 * level + 100

def total_xp_for_level(level):
    return sum(xp_for_level(i) for i in range(level))

def get_level(xp):
    level = 0
    while xp >= total_xp_for_level(level + 1):
        level += 1
        if level > 500:
            break
    return level

def xp_progress(xp):
    level = get_level(xp)
    cur = xp - total_xp_for_level(level)
    needed = xp_for_level(level)
    return level, cur, needed

def generate_bar(cur, total, length=12):
    filled = round((cur / total) * length) if total > 0 else 0
    return "█" * filled + "░" * (length - filled)

# ── Duration parsing ──────────────────────────────────────
def parse_duration(text: str) -> int | None:
    pattern = re.findall(r'(\d+)\s*([smhd])', text.lower())
    if not pattern:
        return None
    total = 0
    for amount, unit in pattern:
        total += int(amount) * {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}[unit]
    return total if total > 0 else None

def format_duration(seconds: int) -> str:
    parts = []
    if seconds >= 86400: parts.append(f"{seconds // 86400}d"); seconds %= 86400
    if seconds >= 3600:  parts.append(f"{seconds // 3600}h");  seconds %= 3600
    if seconds >= 60:    parts.append(f"{seconds // 60}m");    seconds %= 60
    if seconds:          parts.append(f"{seconds}s")
    return " ".join(parts) or "0s"

# ── Hex color parsing ─────────────────────────────────────
def parse_hex_color(hex_str: str, fallback: int = 0x5865f2) -> int:
    try:
        return int(hex_str.replace('#', ''), 16)
    except (ValueError, AttributeError):
        return fallback

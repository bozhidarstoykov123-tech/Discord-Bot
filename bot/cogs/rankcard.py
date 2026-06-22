import discord
from discord.ext import commands
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont
import aiohttp
import asyncio
import io
import os
from utils import load, err

FONT_DIR  = "/usr/share/fonts/truetype/dejavu"
FONT_BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
FONT_REG  = os.path.join(FONT_DIR, "DejaVuSans.ttf")

# ── XP helpers ────────────────────────────────────────────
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
    level  = get_level(xp)
    cur    = xp - total_xp_for_level(level)
    needed = xp_for_level(level)
    return level, cur, needed

def level_color(level: int) -> tuple:
    if level >= 100: return (255, 215,   0)
    if level >= 50:  return (168, 118, 255)
    if level >= 25:  return ( 87, 242, 135)
    if level >= 10:  return ( 88, 101, 242)
    return                   (114, 137, 218)

# ── Drawing helpers (all sync — safe for run_in_executor) ─
def circle_crop(img: Image.Image, size: int) -> Image.Image:
    img  = img.resize((size, size), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    out  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, mask=mask)
    return out

def rounded_rect(draw, xy, radius: int, fill):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill)

def gradient_bar(width: int, height: int, color: tuple) -> Image.Image:
    bar = Image.new("RGBA", (width, height))
    r, g, b = color
    for x in range(width):
        t  = x / max(width - 1, 1)
        px = (int(r * (0.55 + 0.45 * t)),
              int(g * (0.55 + 0.45 * t)),
              int(b * (0.55 + 0.45 * t)), 255)
        for y in range(height):
            bar.putpixel((x, y), px)
    return bar

# ── Card builder (sync) ───────────────────────────────────
def build_rank_card_sync(
    av_bytes: bytes,
    username: str,
    rank,
    xp: int,
    level: int,
    xp_cur: int,
    xp_needed: int,
    accent: tuple,
) -> io.BytesIO:
    W, H    = 940, 270
    PAD     = 26
    AV_SIZE = 186

    # ── Background ────────────────────────────────────────
    card = Image.new("RGBA", (W, H), (30, 31, 34, 255))
    draw = ImageDraw.Draw(card)

    # Inner panel
    rounded_rect(draw, (PAD, PAD, W - PAD, H - PAD), 18, (43, 45, 49, 255))

    # Accent stripe left edge
    draw.rounded_rectangle([PAD, PAD, PAD + 7, H - PAD], radius=4, fill=accent)

    # ── Avatar ────────────────────────────────────────────
    try:
        av_img = Image.open(io.BytesIO(av_bytes))
    except Exception:
        av_img = Image.new("RGB", (256, 256), (78, 80, 88))

    av_circle = circle_crop(av_img, AV_SIZE)
    ring_sz   = AV_SIZE + 10
    ring      = Image.new("RGBA", (ring_sz, ring_sz), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, ring_sz, ring_sz), fill=accent + (255,))
    av_x = PAD + 24
    av_y = (H - ring_sz) // 2
    card.paste(ring, (av_x, av_y), ring)
    card.paste(av_circle, (av_x + 5, av_y + 5), av_circle)

    # ── Fonts ─────────────────────────────────────────────
    try:
        f_name  = ImageFont.truetype(FONT_BOLD, 34)
        f_sub   = ImageFont.truetype(FONT_REG,  16)
        f_xp    = ImageFont.truetype(FONT_REG,  14)
        f_lvl   = ImageFont.truetype(FONT_BOLD, 46)
        f_lvllb = ImageFont.truetype(FONT_REG,  13)
    except Exception:
        f_name = f_sub = f_xp = f_lvl = f_lvllb = ImageFont.load_default()

    txt_x     = av_x + AV_SIZE + 32
    col_text  = (242, 243, 245)
    col_sub   = (181, 186, 193)
    col_acc   = accent

    # ── Username ──────────────────────────────────────────
    display = username if len(username) <= 22 else username[:21] + "…"
    draw.text((txt_x, 44), display, font=f_name, fill=col_text)

    # ── Rank label ────────────────────────────────────────
    rank_str = f"#{rank}" if rank else "N/A"
    draw.text((txt_x, 90), "SERVER RANK", font=f_xp, fill=col_sub)
    rank_bbox = draw.textbbox((0, 0), rank_str, font=f_sub)
    rank_w    = rank_bbox[2] - rank_bbox[0]
    draw.text((txt_x + 126, 87), rank_str, font=f_sub, fill=col_acc)

    # ── Progress bar ──────────────────────────────────────
    bar_x = txt_x
    bar_y = 122
    bar_w = W - txt_x - PAD - 16
    bar_h = 28
    bar_r = 14

    rounded_rect(draw, (bar_x, bar_y, bar_x + bar_w, bar_y + bar_h), bar_r, (49, 51, 56, 255))

    progress = xp_cur / max(xp_needed, 1)
    fill_w   = max(bar_r * 2, int(bar_w * progress))

    grad = gradient_bar(fill_w, bar_h, accent)
    mask = Image.new("L", (fill_w, bar_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, fill_w, bar_h), radius=bar_r, fill=255)
    card.paste(grad, (bar_x, bar_y), mask)

    # ── XP text ───────────────────────────────────────────
    xp_left  = f"{xp_cur:,} / {xp_needed:,} XP"
    xp_right = f"Total: {xp:,} XP"
    draw.text((bar_x, bar_y + bar_h + 8), xp_left, font=f_xp, fill=col_sub)
    rb = draw.textbbox((0, 0), xp_right, font=f_xp)
    draw.text((bar_x + bar_w - (rb[2] - rb[0]), bar_y + bar_h + 8), xp_right, font=f_xp, fill=col_sub)

    # ── Level badge top-right ─────────────────────────────
    lvl_str  = str(level)
    lb_bbox  = draw.textbbox((0, 0), lvl_str, font=f_lvl)
    lbl_bbox = draw.textbbox((0, 0), "LEVEL",  font=f_lvllb)
    lw = max(lb_bbox[2] - lb_bbox[0], lbl_bbox[2] - lbl_bbox[0])
    bx = W - PAD - 18 - lw
    draw.text((bx + (lw - (lbl_bbox[2] - lbl_bbox[0])) // 2, 46), "LEVEL", font=f_lvllb, fill=col_sub)
    draw.text((bx + (lw - (lb_bbox[2]  - lb_bbox[0]))  // 2, 62), lvl_str,  font=f_lvl,   fill=col_acc)

    # ── Export ────────────────────────────────────────────
    buf = io.BytesIO()
    card.convert("RGB").save(buf, "PNG", optimize=True)
    buf.seek(0)
    return buf


# ── Cog ───────────────────────────────────────────────────
class RankCard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="rankcard", description="Show your (or someone else's) rank card image")
    @app_commands.describe(member="Member to show (leave empty for yourself)")
    async def rankcard(self, interaction: discord.Interaction,
                       member: discord.Member = None):
        await interaction.response.defer()

        target = member or interaction.user
        gid    = str(interaction.guild.id)
        uid    = str(target.id)

        lvl_data  = load('levels.json').get(gid, {})
        user_data = lvl_data.get(uid, {})
        xp        = user_data.get('xp', 0) if isinstance(user_data, dict) else int(user_data)

        level, xp_cur, xp_needed = xp_progress(xp)
        accent = level_color(level)

        sorted_users = sorted(
            lvl_data.items(),
            key=lambda x: x[1].get('xp', 0) if isinstance(x[1], dict) else x[1],
            reverse=True
        )
        rank = next((i + 1 for i, (u, _) in enumerate(sorted_users) if u == uid), None)

        # Fetch avatar
        av_url = target.display_avatar.replace(format="png", size=256).url
        try:
            async with aiohttp.ClientSession() as s:
                async with s.get(av_url, timeout=aiohttp.ClientTimeout(total=8)) as r:
                    av_bytes = await r.read()
        except Exception:
            fallback = Image.new("RGB", (256, 256), (78, 80, 88))
            buf      = io.BytesIO()
            fallback.save(buf, "PNG")
            av_bytes = buf.getvalue()

        # Run sync Pillow work off the event loop
        loop     = asyncio.get_event_loop()
        card_buf = await loop.run_in_executor(
            None,
            build_rank_card_sync,
            av_bytes, target.display_name, rank,
            xp, level, xp_cur, xp_needed, accent
        )

        file = discord.File(card_buf, filename="rankcard.png")
        em   = discord.Embed(color=discord.Color.from_rgb(*accent))
        em.set_image(url="attachment://rankcard.png")
        suffix = "your" if target == interaction.user else f"{target.display_name}'s"
        em.set_footer(text=f"Showing {suffix} rank in {interaction.guild.name}")

        await interaction.followup.send(embed=em, file=file)


async def setup(bot):
    await bot.add_cog(RankCard(bot))

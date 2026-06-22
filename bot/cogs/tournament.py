import discord
from discord.ext import commands
from discord import app_commands
import random
import math
from datetime import datetime, timezone
from utils import load, save, ok, err, info

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_tournaments(gid: str) -> dict:
    return load('tournaments.json').get(gid, {})

def save_tournaments(gid: str, data: dict):
    all_data = load('tournaments.json')
    all_data[gid] = data
    save('tournaments.json', all_data)

def get_active(gid: str) -> tuple[str | None, dict | None]:
    """Return (name, tournament_dict) for the active tournament, or (None, None)."""
    tours = get_tournaments(gid)
    for name, t in tours.items():
        if t.get('status') == 'open' or t.get('status') == 'running':
            return name, t
    return None, None

def make_bracket(players: list[str]) -> list[list[tuple]]:
    """Generate a single-elimination bracket from a shuffled player list."""
    random.shuffle(players)
    # Pad to next power of 2 with byes
    size = 2 ** math.ceil(math.log2(max(len(players), 2)))
    padded = players + [None] * (size - len(players))

    rounds = []
    current = [(padded[i], padded[i + 1]) for i in range(0, len(padded), 2)]
    rounds.append(current)

    # Pre-fill empty future rounds
    while len(current) > 1:
        current = [(None, None)] * (len(current) // 2)
        rounds.append(current)

    return rounds

def bracket_embed(name: str, t: dict) -> discord.Embed:
    rounds = t.get('bracket', [])
    status = t.get('status', 'open')
    color = {'open': discord.Color.blurple(),
             'running': discord.Color.gold(),
             'done': discord.Color.green()}.get(status, discord.Color.default())

    em = discord.Embed(
        title=f"🏎️ Smash Karts Tournament — {name}",
        color=color,
        timestamp=datetime.now(timezone.utc)
    )

    if not rounds:
        players = t.get('players', [])
        em.description = (
            f"**Status:** 🟢 Registration Open\n"
            f"**Players:** {len(players)}/{t.get('max_players', 16)}\n\n"
            + ("\n".join(f"• {p}" for p in players) if players else "*No players yet — use `/tjoin` to enter!*")
        )
        return em

    round_names = ["Round of " + str(len(rounds[0]) * 2),
                   "Quarter-Finals", "Semi-Finals", "Final", "Champion"]

    lines = []
    for r_idx, matches in enumerate(rounds):
        r_name = round_names[r_idx] if r_idx < len(round_names) else f"Round {r_idx + 1}"
        lines.append(f"**── {r_name} ──**")
        for m_idx, (p1, p2) in enumerate(matches):
            winner = t.get('results', {}).get(f"{r_idx}-{m_idx}")
            if p1 is None and p2 is None:
                lines.append(f"  `Match {m_idx+1}:` *TBD*")
            elif p2 is None:
                lines.append(f"  `Match {m_idx+1}:` **{p1}** ← BYE ✅")
            else:
                if winner:
                    loser = p2 if winner == p1 else p1
                    lines.append(f"  `Match {m_idx+1}:` ~~{loser}~~ vs **{winner}** 🏆")
                else:
                    lines.append(f"  `Match {m_idx+1}:` {p1} vs {p2}")
        lines.append("")

    em.description = "\n".join(lines)

    if status == 'done':
        champion = t.get('champion')
        if champion:
            em.add_field(name="🏆 Champion", value=f"**{champion}** 🎉", inline=False)

    players_count = len(t.get('players', []))
    em.set_footer(text=f"{players_count} players · Use /tresult to report match winners")
    return em


def advance_bracket(t: dict) -> dict:
    """After a match result is set, push winners into next round."""
    rounds = t.setdefault('bracket', [])
    results = t.setdefault('results', {})

    for r_idx in range(len(rounds) - 1):
        matches = rounds[r_idx]
        next_round = rounds[r_idx + 1]

        # Collect winners of completed matches in this round
        winners_this_round = []
        all_done = True
        for m_idx, (p1, p2) in enumerate(matches):
            key = f"{r_idx}-{m_idx}"
            w = results.get(key)
            # BYE: p2 is None → p1 auto-advances
            if p2 is None and p1 is not None:
                if key not in results:
                    results[key] = p1
                w = p1
            if w:
                winners_this_round.append(w)
            else:
                all_done = False

        if all_done and winners_this_round:
            # Fill next round
            rounds[r_idx + 1] = [
                (winners_this_round[i], winners_this_round[i + 1] if i + 1 < len(winners_this_round) else None)
                for i in range(0, len(winners_this_round), 2)
            ]

    # Check if final is done
    if len(rounds) > 0:
        final_r = len(rounds) - 1
        final_matches = rounds[final_r]
        if len(final_matches) == 1:
            key = f"{final_r}-0"
            if key in results:
                t['champion'] = results[key]
                t['status'] = 'done'

    t['bracket'] = rounds
    t['results'] = results
    return t


# ── Cog ───────────────────────────────────────────────────────────────────────

class Tournament(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # ── /tcreate ──────────────────────────────────────────
    @app_commands.command(name="tcreate", description="Create a new Smash Karts tournament")
    @app_commands.describe(
        name="Tournament name",
        max_players="Max players (4–32, must be power of 2)",
    )
    @app_commands.default_permissions(manage_guild=True)
    async def tcreate(self, interaction: discord.Interaction,
                      name: str, max_players: int = 8):
        gid = str(interaction.guild.id)

        valid_sizes = [4, 8, 16, 32]
        if max_players not in valid_sizes:
            return await interaction.response.send_message(
                embed=err(f"Max players must be one of: {', '.join(map(str, valid_sizes))}"),
                ephemeral=True)

        active_name, _ = get_active(gid)
        if active_name:
            return await interaction.response.send_message(
                embed=err(f"There's already an active tournament: **{active_name}**!\nEnd it first with `/tend`."),
                ephemeral=True)

        tours = get_tournaments(gid)
        if name in tours:
            return await interaction.response.send_message(
                embed=err(f"A tournament named **{name}** already exists."), ephemeral=True)

        tours[name] = {
            'status':      'open',
            'max_players': max_players,
            'players':     [],
            'bracket':     [],
            'results':     {},
            'champion':    None,
            'host_id':     interaction.user.id,
            'created_at':  int(datetime.now(timezone.utc).timestamp())
        }
        save_tournaments(gid, tours)

        em = discord.Embed(
            title="🏎️ Smash Karts Tournament Created!",
            description=(
                f"**Name:** {name}\n"
                f"**Max Players:** {max_players}\n"
                f"**Host:** {interaction.user.mention}\n\n"
                f"Players can join with `/tjoin`!\n"
                f"Start with `/tstart` when ready."
            ),
            color=discord.Color.blurple()
        )
        em.set_footer(text="Registration is now open 🟢")
        await interaction.response.send_message(embed=em)

    # ── /tjoin ────────────────────────────────────────────
    @app_commands.command(name="tjoin", description="Join the current Smash Karts tournament")
    @app_commands.describe(player_name="Your in-game name (leave empty to use your Discord name)")
    async def tjoin(self, interaction: discord.Interaction, player_name: str = None):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t:
            return await interaction.response.send_message(
                embed=err("No open tournament right now! An admin can create one with `/tcreate`."),
                ephemeral=True)

        if t['status'] != 'open':
            return await interaction.response.send_message(
                embed=err("This tournament has already started — registration is closed."),
                ephemeral=True)

        display = player_name or interaction.user.display_name
        players = t.get('players', [])

        # Check duplicate Discord user (by mention stored alongside name)
        uid = str(interaction.user.id)
        if any(p.endswith(f"[{uid}]") for p in players):
            return await interaction.response.send_message(
                embed=err("You're already registered!"), ephemeral=True)

        if len(players) >= t['max_players']:
            return await interaction.response.send_message(
                embed=err(f"Tournament is full! ({t['max_players']}/{t['max_players']})"),
                ephemeral=True)

        # Store name with hidden uid tag for duplicate checking
        entry = f"{display}[{uid}]"
        players.append(entry)
        t['players'] = players

        tours = get_tournaments(gid)
        tours[name] = t
        save_tournaments(gid, tours)

        spots_left = t['max_players'] - len(players)
        em = discord.Embed(
            title="✅ You're In!",
            description=(
                f"**{display}** joined **{name}**!\n"
                f"**Players:** {len(players)}/{t['max_players']}"
                + (f"\n*{spots_left} spot(s) left*" if spots_left else "\n🔥 **Tournament is full!**")
            ),
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=em)

    # ── /tleave ───────────────────────────────────────────
    @app_commands.command(name="tleave", description="Leave the current tournament (registration only)")
    async def tleave(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t or t['status'] != 'open':
            return await interaction.response.send_message(
                embed=err("No open tournament to leave."), ephemeral=True)

        uid = str(interaction.user.id)
        players = t.get('players', [])
        new_players = [p for p in players if not p.endswith(f"[{uid}]")]

        if len(new_players) == len(players):
            return await interaction.response.send_message(
                embed=err("You're not registered in the tournament."), ephemeral=True)

        t['players'] = new_players
        tours = get_tournaments(gid)
        tours[name] = t
        save_tournaments(gid, tours)

        await interaction.response.send_message(
            embed=ok("Left Tournament", f"You've been removed from **{name}**."), ephemeral=True)

    # ── /tstart ───────────────────────────────────────────
    @app_commands.command(name="tstart", description="Start the tournament and generate the bracket")
    @app_commands.default_permissions(manage_guild=True)
    async def tstart(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t:
            return await interaction.response.send_message(
                embed=err("No open tournament! Create one with `/tcreate`."), ephemeral=True)
        if t['status'] != 'open':
            return await interaction.response.send_message(
                embed=err("Tournament already started."), ephemeral=True)

        players_raw = t.get('players', [])
        # Strip hidden uid tags for display
        display_names = [p.rsplit('[', 1)[0] for p in players_raw]

        if len(display_names) < 2:
            return await interaction.response.send_message(
                embed=err("Need at least **2 players** to start!"), ephemeral=True)

        t['bracket'] = make_bracket(display_names)
        t['status'] = 'running'
        # Auto-advance byes
        t = advance_bracket(t)

        tours = get_tournaments(gid)
        tours[name] = t
        save_tournaments(gid, tours)

        em = bracket_embed(name, t)
        em.title = f"🏎️ Tournament Started — {name}"
        await interaction.response.send_message(
            content="🚀 **The bracket is set! Let the races begin!** 🏁",
            embed=em
        )

    # ── /tbracket ─────────────────────────────────────────
    @app_commands.command(name="tbracket", description="Show the current tournament bracket")
    async def tbracket(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t:
            return await interaction.response.send_message(
                embed=err("No active tournament found."), ephemeral=True)

        await interaction.response.send_message(embed=bracket_embed(name, t))

    # ── /tresult ──────────────────────────────────────────
    @app_commands.command(name="tresult", description="Report the winner of a match")
    @app_commands.describe(
        round_number="Round number (1 = first round)",
        match_number="Match number within that round",
        winner="Exact in-game name of the winner"
    )
    @app_commands.default_permissions(manage_guild=True)
    async def tresult(self, interaction: discord.Interaction,
                      round_number: int, match_number: int, winner: str):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t or t['status'] != 'running':
            return await interaction.response.send_message(
                embed=err("No running tournament found."), ephemeral=True)

        r_idx = round_number - 1
        m_idx = match_number - 1
        rounds = t.get('bracket', [])

        if r_idx < 0 or r_idx >= len(rounds):
            return await interaction.response.send_message(
                embed=err(f"Invalid round number. This tournament has {len(rounds)} round(s)."),
                ephemeral=True)

        matches = rounds[r_idx]
        if m_idx < 0 or m_idx >= len(matches):
            return await interaction.response.send_message(
                embed=err(f"Invalid match number. Round {round_number} has {len(matches)} match(es)."),
                ephemeral=True)

        p1, p2 = matches[m_idx]
        if winner not in (p1, p2):
            return await interaction.response.send_message(
                embed=err(
                    f"**{winner}** is not in match {match_number} of round {round_number}.\n"
                    f"Players: **{p1}** vs **{p2}**"
                ), ephemeral=True)

        key = f"{r_idx}-{m_idx}"
        if key in t.get('results', {}):
            return await interaction.response.send_message(
                embed=err(f"Result for this match already recorded: **{t['results'][key]}** won."),
                ephemeral=True)

        t.setdefault('results', {})[key] = winner
        t = advance_bracket(t)

        tours = get_tournaments(gid)
        tours[name] = t
        save_tournaments(gid, tours)

        loser = p2 if winner == p1 else p1
        em = bracket_embed(name, t)

        champion_msg = ""
        if t.get('status') == 'done':
            champion_msg = f"\n\n🏆 **{t['champion']} is the Smash Karts Champion!** 🏆"

        await interaction.response.send_message(
            content=f"✅ **{winner}** defeated **{loser}**!{champion_msg}",
            embed=em
        )

    # ── /tadd ─────────────────────────────────────────────
    @app_commands.command(name="tadd", description="Add a Discord member to the tournament (admin)")
    @app_commands.describe(
        member="The Discord member to add",
        player_name="In-game name (leave empty to use their Discord display name)"
    )
    @app_commands.default_permissions(manage_guild=True)
    async def tadd(self, interaction: discord.Interaction,
                   member: discord.Member, player_name: str = None):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t or t['status'] != 'open':
            return await interaction.response.send_message(
                embed=err("No open tournament to add players to."), ephemeral=True)

        players = t.get('players', [])

        # Check if this member is already registered
        uid = str(member.id)
        if any(p.endswith(f"[{uid}]") for p in players):
            return await interaction.response.send_message(
                embed=err(f"{member.mention} is already registered in the tournament!"),
                ephemeral=True)

        if len(players) >= t['max_players']:
            return await interaction.response.send_message(
                embed=err(f"Tournament is full! ({t['max_players']}/{t['max_players']})"),
                ephemeral=True)

        display = player_name or member.display_name
        players.append(f"{display}[{uid}]")
        t['players'] = players

        tours = get_tournaments(gid)
        tours[name] = t
        save_tournaments(gid, tours)

        spots_left = t['max_players'] - len(players)
        em = discord.Embed(
            title="✅ Player Added!",
            description=(
                f"{member.mention} has been added to **{name}** as **{display}**!\n"
                f"**Players:** {len(players)}/{t['max_players']}"
                + (f"\n*{spots_left} spot(s) left*" if spots_left else "\n🔥 **Tournament is full!**")
            ),
            color=discord.Color.green()
        )

        # Notify in channel + ping the added member
        await interaction.response.send_message(
            content=f"🏎️ {member.mention} — you've been added to the **{name}** Smash Karts tournament!",
            embed=em
        )

    # ── /tend ─────────────────────────────────────────────
    @app_commands.command(name="tend", description="End/cancel the current tournament")
    @app_commands.default_permissions(manage_guild=True)
    async def tend(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t:
            return await interaction.response.send_message(
                embed=err("No active tournament to end."), ephemeral=True)

        tours = get_tournaments(gid)
        tours[name]['status'] = 'cancelled'
        save_tournaments(gid, tours)

        await interaction.response.send_message(
            embed=ok(f"Tournament Ended", f"**{name}** has been cancelled/ended."))

    # ── /tplayers ─────────────────────────────────────────
    @app_commands.command(name="tplayers", description="List registered players in the current tournament")
    async def tplayers(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        name, t = get_active(gid)

        if not t:
            return await interaction.response.send_message(
                embed=err("No active tournament."), ephemeral=True)

        players_raw = t.get('players', [])
        display = [p.rsplit('[', 1)[0] for p in players_raw]

        em = discord.Embed(
            title=f"🏎️ {name} — Players ({len(display)}/{t['max_players']})",
            description="\n".join(f"`{i+1}.` {p}" for i, p in enumerate(display)) or "*No players yet*",
            color=discord.Color.blurple()
        )
        em.set_footer(text=f"Status: {t['status'].capitalize()} | Join with /tjoin")
        await interaction.response.send_message(embed=em)


async def setup(bot):
    await bot.add_cog(Tournament(bot))

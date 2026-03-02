import discord
from discord import app_commands
from discord.ext import commands
from typing import List
import datetime

# --- DEINE KONFIGURATION ---
TOKEN = 'MTQ3Nzc3MDM4MDI3MjczNDI5OA.GhfdlM.wr-WjODkUIsmgwluu6S__BDY-Z1qr_PdSUptQY'

# Spezifische Log-Kanäle
LOG_ROLLE_GEBEN = 1477773965337559102
LOG_ROLLE_ENTNEHMEN = 1477795407475245128
LOG_TIMEOUT = 1477795561288765583
LOG_BAN = 1477795642486034434

# News Kanal
OEFFENTLICHER_KANAL_ID = 1477780335256277113

# Hierarchie
HIERARCHIE = ["Admin", "CoChef", "Chef"]

class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True 
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await self.tree.sync()

bot = MyBot()

# --- HILFSFUNKTION: ZEITSTEMPEL ---
def hole_zeit():
    return datetime.datetime.now().strftime("%d.%m.%Y - %H:%M")

# --- HIERARCHIE & RECHTE CHECK ---
async def check_permissions(interaction: discord.Interaction, ziel_nutzer: discord.Member = None):
    ausfuehrender_rollen = [role.name for role in interaction.user.roles]
    hoechste_rolle_ausf = "Gast"
    for r in HIERARCHIE:
        if r in ausfuehrender_rollen:
            hoechste_rolle_ausf = r
            
    if hoechste_rolle_ausf == "Gast":
        await interaction.response.send_message("Zugriff verweigert.", ephemeral=True)
        return False

    if ziel_nutzer:
        ziel_rollen = [role.name for role in ziel_nutzer.roles]
        hoechste_rolle_ziel = "Gast"
        for r in HIERARCHIE:
            if r in ziel_rollen:
                hoechste_rolle_ziel = r

        idx_ausf = HIERARCHIE.index(hoechste_rolle_ausf) if hoechste_rolle_ausf in HIERARCHIE else -1
        idx_ziel = HIERARCHIE.index(hoechste_rolle_ziel) if hoechste_rolle_ziel in HIERARCHIE else -1

        if idx_ziel >= idx_ausf and idx_ziel != -1:
            await interaction.response.send_message("Du kannst keine Nutzer moderieren, die denselben oder einen höheren Rang haben.", ephemeral=True)
            return False
    return True

# --- AUTOCOMPLETE ---
async def rolle_entnehmen_autocompletion(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    user_id = interaction.namespace.nutzer
    if not user_id: return []
    guild = interaction.guild
    member = guild.get_member(user_id.id)
    if not member: return []
    return [app_commands.Choice(name=role.name, value=str(role.id)) for role in member.roles if role.name != "@everyone" and current.lower() in role.name.lower()][:25]

# --- BEFEHL: ROLLE GEBEN ---
@bot.tree.command(name="rolle", description="Weist einem Mitglied eine Rolle zu")
async def rolle(interaction: discord.Interaction, nutzer: discord.Member, rolle: discord.Role, grund: str):
    if not await check_permissions(interaction, nutzer): return
    try:
        await nutzer.add_roles(rolle, reason=grund)
        await interaction.response.send_message(f"Rolle {rolle.name} zugewiesen.", ephemeral=True)
        log_kanal = bot.get_channel(LOG_ROLLE_GEBEN)
        if log_kanal:
            embed = discord.Embed(title="Protokoll: Rollenzuweisung", color=discord.Color.blue())
            embed.add_field(name="Nutzer", value=nutzer.name, inline=False)
            embed.add_field(name="Rolle", value=rolle.name, inline=False)
            embed.add_field(name="Grund", value=grund, inline=False)
            embed.add_field(name="Ausführender", value=interaction.user.mention, inline=False)
            embed.add_field(name="Datum", value=hole_zeit(), inline=False)
            await log_kanal.send(embed=embed)
        news_kanal = bot.get_channel(OEFFENTLICHER_KANAL_ID)
        if news_kanal: await news_kanal.send(f"{nutzer.mention} ist nun ein **{rolle.name}**!")
    except Exception as e: await interaction.response.send_message(f"Fehler: {e}", ephemeral=True)

# --- BEFEHL: ROLLE ENTNEHMEN ---
@bot.tree.command(name="rolle-entnehmen", description="Entfernt eine vorhandene Rolle")
@app_commands.autocomplete(rolle=rolle_entnehmen_autocompletion)
async def rolle_entnehmen(interaction: discord.Interaction, nutzer: discord.Member, rolle: str, grund: str):
    if not await check_permissions(interaction, nutzer): return
    guild = interaction.guild
    role_obj = guild.get_role(int(rolle))
    if not role_obj: return
    try:
        await nutzer.remove_roles(role_obj, reason=grund)
        await interaction.response.send_message(f"Rolle {role_obj.name} entfernt.", ephemeral=True)
        log_kanal = bot.get_channel(LOG_ROLLE_ENTNEHMEN)
        if log_kanal:
            embed = discord.Embed(title="Protokoll: Rolle entfernt", color=discord.Color.dark_grey())
            embed.add_field(name="Nutzer", value=nutzer.name, inline=False)
            embed.add_field(name="Rolle", value=role_obj.name, inline=False)
            embed.add_field(name="Grund", value=grund, inline=False)
            embed.add_field(name="Ausführender", value=interaction.user.mention, inline=False)
            embed.add_field(name="Datum", value=hole_zeit(), inline=False)
            await log_kanal.send(embed=embed)
        news_kanal = bot.get_channel(OEFFENTLICHER_KANAL_ID)
        if news_kanal: await news_kanal.send(f"{nutzer.mention} ist nun kein **{role_obj.name}** mehr!")
    except Exception as e: await interaction.response.send_message(f"Fehler: {e}", ephemeral=True)

# --- BEFEHL: TIMEOUT ---
@bot.tree.command(name="timeout", description="Versetzt einen Nutzer in einen Timeout")
async def timeout(interaction: discord.Interaction, nutzer: discord.Member, stunden: int, minuten: int, sekunden: int, grund: str):
    if not await check_permissions(interaction, nutzer): return
    if not (0 <= stunden <= 10) or not (0 <= minuten <= 59) or not (0 <= sekunden <= 59):
        return await interaction.response.send_message("Fehler: Ungueltige Zeit.", ephemeral=True)
    gesamt_sek = (stunden * 3600) + (minuten * 60) + sekunden
    try:
        await nutzer.timeout(datetime.timedelta(seconds=gesamt_sek), reason=grund)
        await interaction.response.send_message("Timeout gesetzt.", ephemeral=True)
        log_kanal = bot.get_channel(LOG_TIMEOUT)
        if log_kanal:
            embed = discord.Embed(title="Protokoll: Timeout", color=discord.Color.orange())
            embed.add_field(name="Nutzer", value=nutzer.name, inline=False)
            embed.add_field(name="Dauer", value=f"{stunden}h {minuten}m {sekunden}s", inline=False)
            embed.add_field(name="Grund", value=grund, inline=False)
            embed.add_field(name="Ausführender", value=interaction.user.mention, inline=False)
            embed.add_field(name="Datum", value=hole_zeit(), inline=False)
            await log_kanal.send(embed=embed)
    except Exception as e: await interaction.response.send_message(f"Fehler: {e}", ephemeral=True)

# --- BEFEHL: BAN ---
@bot.tree.command(name="ban", description="Bannt einen Nutzer")
async def ban(interaction: discord.Interaction, nutzer: discord.Member, grund: str):
    if not await check_permissions(interaction, nutzer): return
    try:
        await nutzer.ban(reason=grund)
        await interaction.response.send_message("Nutzer gebannt.", ephemeral=True)
        log_kanal = bot.get_channel(LOG_BAN)
        if log_kanal:
            embed = discord.Embed(title="Protokoll: Ausschluss (Ban)", color=discord.Color.red())
            embed.add_field(name="Nutzer", value=nutzer.name, inline=False)
            embed.add_field(name="Grund", value=grund, inline=False)
            embed.add_field(name="Ausführender", value=interaction.user.mention, inline=False)
            embed.add_field(name="Datum", value=hole_zeit(), inline=False)
            await log_kanal.send(embed=embed)
    except Exception as e: await interaction.response.send_message(f"Fehler: {e}", ephemeral=True)

@bot.event
async def on_ready():
    print(f'✅ Bot online als {bot.user}')

import os
bot.run(os.getenv('DISCORD_TOKEN'))

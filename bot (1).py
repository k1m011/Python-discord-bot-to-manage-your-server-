import discord
from discord.ext import commands
import datetime
import json
import os
import random
import asyncio
import aiohttp
import time
import re

# ═══════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════
TOKEN  = "TON_TOKEN_ICI"
PREFIX = "+"

LOG_CHANNELS = {
    "membres":    "📋・logs-membres",
    "messages":   "💬・logs-messages",
    "moderation": "🔨・logs-moderation",
    "roles":      "🎭・logs-roles",
    "salons":     "📢・logs-salons",
    "vocal":      "🔊・logs-vocal",
    "serveur":    "⚙️・logs-serveur",
    "antiraid":   "🛡️・logs-antiraid",
}

TICKET_CATEGORY = "Tickets"
DAILY_AMOUNT    = 200
STARTING_COINS  = 500
START_TIME      = time.time()

# ═══════════════════════════════════════════════════════
#  INTENTS & BOT
# ═══════════════════════════════════════════════════════
intents = discord.Intents.default()
intents.members         = True
intents.message_content = True
intents.invites         = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

snipe_cache  = {}
bj_games     = {}
join_cache   = {}

# ═══════════════════════════════════════════════════════
#  FICHIERS JSON
# ═══════════════════════════════════════════════════════
def _load(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def _save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_warns():        return _load("warns.json")
def save_warns(d):       _save("warns.json", d)
def load_eco():          return _load("economy.json")
def save_eco(d):         _save("economy.json", d)
def load_tickets():      return _load("tickets.json")
def save_tickets(d):     _save("tickets.json", d)
def load_hierarchy():    return _load("hierarchy.json")
def save_hierarchy(d):   _save("hierarchy.json", d)
def load_welcome():      return _load("welcome.json")
def save_welcome(d):     _save("welcome.json", d)
def load_blacklist():    return _load("blacklist.json")
def save_blacklist(d):   _save("blacklist.json", d)
def load_whitelist():    return _load("whitelist.json")
def save_whitelist(d):   _save("whitelist.json", d)
def load_antiraid():     return _load("antiraid.json")
def save_antiraid(d):    _save("antiraid.json", d)
def load_automod():      return _load("automod.json")
def save_automod(d):     _save("automod.json", d)
def load_suggestions():  return _load("suggestions.json")
def save_suggestions(d): _save("suggestions.json", d)

# ── Économie ───────────────────────────────────────────
def get_user(uid: str) -> dict:
    eco = load_eco()
    if uid not in eco:
        eco[uid] = {"coins": STARTING_COINS, "last_daily": None, "total_won": 0, "total_lost": 0}
        save_eco(eco)
    return eco[uid]

def set_user(uid: str, data: dict):
    eco = load_eco(); eco[uid] = data; save_eco(eco)

def add_coins(uid: str, amount: int):
    u = get_user(uid)
    u["coins"] = max(0, u["coins"] + amount)
    if amount > 0: u["total_won"] += amount
    else:          u["total_lost"] += abs(amount)
    set_user(uid, u)

# ── Hiérarchie ─────────────────────────────────────────
def get_role_hierarchy(guild: discord.Guild) -> list:
    h = load_hierarchy()
    return [guild.get_role(int(rid)) for rid in h.get("role_ids", []) if guild.get_role(int(rid))]

def get_member_hierarchy_role(membre: discord.Member, hierarchy: list):
    member_role_ids = {r.id for r in membre.roles}
    current, current_index = None, -1
    for i, role in enumerate(hierarchy):
        if role.id in member_role_ids:
            current, current_index = role, i
    return current, current_index

# ── AutoMod ────────────────────────────────────────────
def get_automod(gid: str) -> dict:
    data = load_automod()
    if gid not in data:
        data[gid] = {
            "enabled": False, "anti_liens": False,
            "liens_autorises": [], "mots_interdits": [],
            "action": "delete", "mute_duree": 5, "log": True,
        }
        save_automod(data)
    return data[gid]

# ── Anti-Raid ──────────────────────────────────────────
def get_antiraid_config(gid: str) -> dict:
    data = load_antiraid()
    if gid not in data:
        data[gid] = {
            "enabled": False, "action": "kick",
            "seuil": 5, "intervalle": 10,
            "anti_bot": False, "lockdown": False,
        }
        save_antiraid(data)
    return data[gid]

# ═══════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════
async def send_log(guild: discord.Guild, embed: discord.Embed, categorie: str = "moderation"):
    nom = LOG_CHANNELS.get(categorie, LOG_CHANNELS["moderation"])
    ch  = discord.utils.get(guild.text_channels, name=nom)
    if ch:
        await ch.send(embed=embed)

def log_embed(title: str, color: discord.Color, **fields) -> discord.Embed:
    e = discord.Embed(title=title, color=color, timestamp=datetime.datetime.utcnow())
    for k, v in fields.items():
        e.add_field(name=k.replace("_", " ").title(), value=v, inline=True)
    return e

def err(msg): return discord.Embed(description=f"❌ {msg}", color=discord.Color.red())
def ok(msg):  return discord.Embed(description=f"✅ {msg}", color=discord.Color.green())

# ═══════════════════════════════════════════════════════
#  ÉVÉNEMENTS
# ═══════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════
#  TRAQUEUR D'INVITATIONS
# ═══════════════════════════════════════════════════════
INVITES_FILE = "invites.json"
def load_invites():  return _load(INVITES_FILE)
def save_invites(d): _save(INVITES_FILE, d)

# Cache des invitations par serveur
invites_cache = {}

@bot.event
async def on_ready():
    if not hasattr(bot, "session"):
        bot.session = aiohttp.ClientSession()
    bot.add_view(TicketView())
    bot.add_view(CloseTicketView())
    bot.add_view(SuggestionView())
    bot.add_view(SuggestionAdminView())
    # Charger les invitations au démarrage
    for guild in bot.guilds:
        try:
            invites_cache[guild.id] = {inv.code: inv.uses for inv in await guild.fetch_invites()}
        except: pass
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.watching, name=f"le serveur 👀 | {PREFIX}help"))
    print(f"✅ Bot connecté : {bot.user}  |  {len(bot.guilds)} serveur(s)")

@bot.event
async def on_member_join(member):
    # Trouver qui a invité
    inviteur = None
    inviteur_code = None
    try:
        new_invites = await member.guild.fetch_invites()
        old_invites = invites_cache.get(member.guild.id, {})
        for inv in new_invites:
            old_uses = old_invites.get(inv.code, 0)
            if inv.uses > old_uses and inv.inviter:
                inviteur = inv.inviter
                inviteur_code = inv.code
                break
        invites_cache[member.guild.id] = {inv.code: inv.uses for inv in new_invites}
    except: pass

    # Sauvegarder dans le fichier invitations
    if inviteur:
        inv_data = load_invites()
        gid = str(member.guild.id)
        uid = str(inviteur.id)
        inv_data.setdefault(gid, {}).setdefault(uid, {"total": 0, "membres": []})
        inv_data[gid][uid]["total"] += 1
        inv_data[gid][uid]["membres"].append({"id": str(member.id), "nom": str(member), "date": str(datetime.date.today())})
        save_invites(inv_data)

    # Log
    log_fields = {"membre": member.mention, "créé_le": member.created_at.strftime("%d/%m/%Y"), "id": str(member.id)}
    if inviteur:
        log_fields["invité_par"] = f"{inviteur.mention} (code: `{inviteur_code}`)"
    await send_log(member.guild, log_embed("👋 Nouveau membre", discord.Color.green(), **log_fields), "membres")

    # Bienvenue
    w = load_welcome(); gid = str(member.guild.id)
    if gid in w:
        ch = member.guild.get_channel(w[gid]["channel_id"])
        if ch:
            inviteur_txt = inviteur.mention if inviteur else "inconnu"
            msg = w[gid]["message"]\
                .replace("{membre}", member.mention)\
                .replace("{serveur}", member.guild.name)\
                .replace("{count}", str(member.guild.member_count))\
                .replace("{inviteur}", inviteur_txt)
            await ch.send(msg)

    # Anti-raid
    cfg = get_antiraid_config(gid)
    if not cfg["enabled"]: return
    if cfg["anti_bot"] and member.bot:
        try:
            await member.kick(reason="Anti-raid : bot non autorisé")
            await send_log(member.guild, log_embed("🤖 Anti-Bot", discord.Color.red(),
                bot=str(member), action="Kick automatique"), "antiraid")
        except: pass
        return
    wl = load_whitelist()
    if str(member.id) in wl.get("antiraid", []): return
    now = datetime.datetime.now(datetime.timezone.utc).timestamp()
    if gid not in join_cache: join_cache[gid] = []
    join_cache[gid].append(now)
    join_cache[gid] = [t for t in join_cache[gid] if now - t <= cfg["intervalle"]]
    if len(join_cache[gid]) >= cfg["seuil"]:
        try:
            if cfg["action"] == "ban": await member.ban(reason="Anti-raid : join massif")
            else: await member.kick(reason="Anti-raid : join massif")
            await send_log(member.guild, log_embed("🚨 ANTI-RAID DÉCLENCHÉ", discord.Color.red(),
                membre=str(member), action=cfg["action"].upper(),
                joins=f"{len(join_cache[gid])} en {cfg['intervalle']}s"), "antiraid")
        except: pass

@bot.event
async def on_member_remove(member):
    await send_log(member.guild, log_embed("🚪 Membre parti", discord.Color.orange(),
        membre=str(member), id=str(member.id)), "membres")

@bot.event
async def on_message(message):
    if message.author.bot: return
    if not message.guild: return await bot.process_commands(message)
    gid = str(message.guild.id)
    cfg = get_automod(gid)
    if cfg.get("enabled"):
        content_lower = message.content.lower()
        triggered = False; raison = ""
        if cfg.get("anti_liens"):
            pattern = re.compile(r"https?://\S+|discord\.gg/\S+|www\.\S+")
            liens   = pattern.findall(message.content)
            for lien in liens:
                if not any(auth in lien for auth in cfg.get("liens_autorises", [])):
                    triggered = True; raison = "Lien non autorisé"; break
        if not triggered:
            for mot in cfg.get("mots_interdits", []):
                if mot.lower() in content_lower:
                    triggered = True; raison = f"Mot interdit : `{mot}`"; break
        if triggered:
            try: await message.delete()
            except: pass
            action = cfg.get("action", "delete")
            if action == "warn":
                uid = str(message.author.id); w = load_warns()
                w.setdefault(uid, []).append({"raison": f"AutoMod : {raison}", "mod": "AutoMod", "date": str(datetime.date.today())})
                save_warns(w)
                try: await message.channel.send(f"⚠️ {message.author.mention} averti. Raison : {raison}", delete_after=5)
                except: pass
            elif action == "mute":
                duree = cfg.get("mute_duree", 5)
                until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=duree)
                try:
                    await message.author.timeout(until, reason=f"AutoMod : {raison}")
                    await message.channel.send(f"🔇 {message.author.mention} muté {duree} min. Raison : {raison}", delete_after=5)
                except: pass
            if cfg.get("log"):
                await send_log(message.guild, log_embed("🤖 AutoMod", discord.Color.orange(),
                    membre=str(message.author), raison=raison,
                    action=action.upper(), salon=message.channel.mention), "moderation")
    await bot.process_commands(message)

@bot.event
async def on_message_delete(message):
    if message.author.bot: return
    snipe_cache[message.channel.id] = {
        "content": message.content, "author": str(message.author),
        "avatar": str(message.author.display_avatar.url),
        "time": datetime.datetime.now(datetime.timezone.utc)
    }
    await send_log(message.guild, log_embed("🗑️ Message supprimé", discord.Color.red(),
        auteur=str(message.author), salon=message.channel.mention,
        contenu=message.content[:1000] or "*(vide)*"), "messages")

@bot.event
async def on_message_edit(before, after):
    if before.author.bot or before.content == after.content: return
    await send_log(before.guild, log_embed("✏️ Message modifié", discord.Color.yellow(),
        auteur=str(before.author), salon=before.channel.mention,
        avant=before.content[:500] or "*(vide)*",
        après=after.content[:500] or "*(vide)*"), "messages")

@bot.event
async def on_member_update(before, after):
    if before.nick != after.nick:
        await send_log(after.guild, log_embed("✏️ Pseudo changé", discord.Color.blurple(),
            membre=str(after), avant=before.nick or "*Aucun*",
            après=after.nick or "*Aucun*"), "membres")
    added   = [r for r in after.roles if r not in before.roles]
    removed = [r for r in before.roles if r not in after.roles]
    if added:
        await send_log(after.guild, log_embed("🟢 Rôle ajouté", discord.Color.green(),
            membre=str(after), rôle=" ".join(r.mention for r in added)), "roles")
    if removed:
        await send_log(after.guild, log_embed("🔴 Rôle retiré", discord.Color.red(),
            membre=str(after), rôle=" ".join(r.mention for r in removed)), "roles")

@bot.event
async def on_user_update(before, after):
    for guild in bot.guilds:
        member = guild.get_member(after.id)
        if member:
            if before.name != after.name:
                await send_log(guild, log_embed("👤 Pseudo global changé", discord.Color.blurple(),
                    membre=str(before), nouveau=str(after)), "membres")
            if before.avatar != after.avatar:
                await send_log(guild, log_embed("🖼️ Avatar changé", discord.Color.blurple(),
                    membre=str(after)), "membres")

@bot.event
async def on_guild_channel_create(channel):
    await send_log(channel.guild, log_embed("📢 Salon créé", discord.Color.green(),
        nom=channel.name, type=str(channel.type), id=str(channel.id)), "salons")

@bot.event
async def on_guild_channel_delete(channel):
    await send_log(channel.guild, log_embed("🗑️ Salon supprimé", discord.Color.red(),
        nom=channel.name, type=str(channel.type), id=str(channel.id)), "salons")

@bot.event
async def on_guild_channel_update(before, after):
    if before.name != after.name:
        await send_log(after.guild, log_embed("✏️ Salon renommé", discord.Color.yellow(),
            avant=before.name, après=after.name), "salons")

@bot.event
async def on_guild_role_create(role):
    await send_log(role.guild, log_embed("🟢 Rôle créé", discord.Color.green(),
        nom=role.name, id=str(role.id)), "roles")

@bot.event
async def on_guild_role_delete(role):
    await send_log(role.guild, log_embed("🔴 Rôle supprimé", discord.Color.red(),
        nom=role.name, id=str(role.id)), "roles")

@bot.event
async def on_guild_role_update(before, after):
    if before.name != after.name:
        await send_log(after.guild, log_embed("✏️ Rôle renommé", discord.Color.yellow(),
            avant=before.name, après=after.name), "roles")
    if before.permissions != after.permissions:
        await send_log(after.guild, log_embed("⚙️ Permissions rôle modifiées", discord.Color.orange(),
            rôle=after.name), "roles")

@bot.event
async def on_voice_state_update(member, before, after):
    if before.channel is None and after.channel is not None:
        await send_log(member.guild, log_embed("🔊 Vocal rejoint", discord.Color.green(),
            membre=str(member), salon=after.channel.name), "vocal")
    elif before.channel is not None and after.channel is None:
        await send_log(member.guild, log_embed("🔇 Vocal quitté", discord.Color.red(),
            membre=str(member), salon=before.channel.name), "vocal")
    elif before.channel != after.channel:
        await send_log(member.guild, log_embed("🔀 Vocal changé", discord.Color.blurple(),
            membre=str(member), avant=before.channel.name, après=after.channel.name), "vocal")

@bot.event
async def on_guild_update(before, after):
    if before.name != after.name:
        await send_log(after, log_embed("✏️ Serveur renommé", discord.Color.yellow(),
            avant=before.name, après=after.name), "serveur")

@bot.event
async def on_invite_create(invite):
    try:
        invites_cache[invite.guild.id] = {inv.code: inv.uses for inv in await invite.guild.fetch_invites()}
    except: pass
    await send_log(invite.guild, log_embed("🔗 Invitation créée", discord.Color.green(),
        créée_par=str(invite.inviter), code=invite.code,
        salon=invite.channel.mention if invite.channel else "?",
        expire=f"{invite.max_age//3600}h" if invite.max_age else "Jamais"), "serveur")

@bot.event
async def on_invite_delete(invite):
    try:
        invites_cache[invite.guild.id] = {inv.code: inv.uses for inv in await invite.guild.fetch_invites()}
    except: pass
    await send_log(invite.guild, log_embed("🔗 Invitation supprimée", discord.Color.red(),
        code=invite.code), "serveur")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send(embed=err("Tu n'as pas les permissions nécessaires."))
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(embed=err(f"Argument manquant : `{error.param.name}`"))
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send(embed=err("Membre introuvable."))
    elif isinstance(error, commands.BadArgument):
        await ctx.send(embed=err("Argument invalide."))

# ═══════════════════════════════════════════════════════
#  MODÉRATION
# ═══════════════════════════════════════════════════════
@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, membre: discord.Member, *, raison="Aucune raison"):
    if membre.top_role >= ctx.author.top_role:
        return await ctx.send(embed=err("Rang insuffisant."))
    await membre.kick(reason=raison)
    await ctx.send(embed=discord.Embed(description=f"👢 **{membre}** expulsé — {raison}", color=discord.Color.orange()))
    await send_log(ctx.guild, log_embed("👢 Kick", discord.Color.orange(),
        membre=str(membre), mod=str(ctx.author), raison=raison), "moderation")

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, membre: discord.Member, *, raison="Aucune raison"):
    if membre.top_role >= ctx.author.top_role:
        return await ctx.send(embed=err("Rang insuffisant."))
    await membre.ban(reason=raison)
    await ctx.send(embed=discord.Embed(description=f"🔨 **{membre}** banni — {raison}", color=discord.Color.red()))
    await send_log(ctx.guild, log_embed("🔨 Ban", discord.Color.red(),
        membre=str(membre), mod=str(ctx.author), raison=raison), "moderation")

@bot.command()
@commands.has_permissions(ban_members=True)
async def unban(ctx, *, utilisateur: str):
    bans   = [e async for e in ctx.guild.bans()]
    target = next((e.user for e in bans if str(e.user.id) == utilisateur or str(e.user) == utilisateur), None)
    if not target:
        return await ctx.send(embed=err("Introuvable dans les bans."))
    await ctx.guild.unban(target)
    await ctx.send(embed=ok(f"**{target}** débanni."))
    await send_log(ctx.guild, log_embed("✅ Unban", discord.Color.green(),
        membre=str(target), mod=str(ctx.author)), "moderation")

@bot.command()
@commands.has_permissions(moderate_members=True)
async def mute(ctx, membre: discord.Member, minutes: int = 10, *, raison="Aucune raison"):
    until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=minutes)
    await membre.timeout(until, reason=raison)
    await ctx.send(embed=discord.Embed(description=f"🔇 **{membre}** muté {minutes} min — {raison}", color=discord.Color.greyple()))
    await send_log(ctx.guild, log_embed("🔇 Mute", discord.Color.greyple(),
        membre=str(membre), durée=f"{minutes} min", mod=str(ctx.author), raison=raison), "moderation")

@bot.command()
@commands.has_permissions(moderate_members=True)
async def tempmute(ctx, membre: discord.Member, duree: str, *, raison="Aucune raison"):
    unites = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    try:
        unite    = duree[-1].lower()
        valeur   = int(duree[:-1])
        secondes = valeur * unites.get(unite, 60)
    except:
        return await ctx.send(embed=err("Format invalide. Exemples : `30s`, `10m`, `2h`, `1d`"))
    until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=secondes)
    await membre.timeout(until, reason=raison)
    await ctx.send(embed=discord.Embed(description=f"🔇 **{membre}** muté **{duree}** — {raison}", color=discord.Color.greyple()))
    await send_log(ctx.guild, log_embed("🔇 Tempmute", discord.Color.greyple(),
        membre=str(membre), durée=duree, mod=str(ctx.author), raison=raison), "moderation")

@bot.command()
@commands.has_permissions(moderate_members=True)
async def unmute(ctx, membre: discord.Member):
    await membre.timeout(None)
    await ctx.send(embed=ok(f"**{membre}** n'est plus muté."))

@bot.command()
@commands.has_permissions(kick_members=True)
async def warn(ctx, membre: discord.Member, *, raison="Aucune raison"):
    w = load_warns(); uid = str(membre.id)
    w.setdefault(uid, []).append({"raison": raison, "mod": str(ctx.author), "date": str(datetime.date.today())})
    save_warns(w)
    await ctx.send(embed=discord.Embed(description=f"⚠️ **{membre}** averti ({len(w[uid])} warn(s)) — {raison}", color=discord.Color.yellow()))
    await send_log(ctx.guild, log_embed("⚠️ Warn", discord.Color.yellow(),
        membre=str(membre), mod=str(ctx.author), raison=raison), "moderation")

@bot.command()
async def warns(ctx, membre: discord.Member):
    w = load_warns().get(str(membre.id), [])
    if not w:
        return await ctx.send(embed=ok(f"{membre.mention} : aucun warn."))
    e = discord.Embed(title=f"⚠️ Warns de {membre}", color=discord.Color.yellow())
    for i, x in enumerate(w, 1):
        e.add_field(name=f"#{i} — {x['date']}", value=f"{x['raison']} *(mod: {x['mod']})*", inline=False)
    await ctx.send(embed=e)

@bot.command()
@commands.has_permissions(administrator=True)
async def clearwarns(ctx, membre: discord.Member):
    w = load_warns(); w[str(membre.id)] = []; save_warns(w)
    await ctx.send(embed=ok(f"Warns de **{membre}** effacés."))

@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, nombre: int = 10):
    await ctx.message.delete()
    deleted = await ctx.channel.purge(limit=max(1, min(100, nombre)))
    msg = await ctx.send(embed=ok(f"{len(deleted)} messages supprimés."))
    await asyncio.sleep(3); await msg.delete()

@bot.command()
@commands.has_permissions(manage_channels=True)
async def lock(ctx, salon: discord.TextChannel = None):
    target = salon or ctx.channel
    ow = target.overwrites_for(ctx.guild.default_role)
    ow.send_messages = False
    await target.set_permissions(ctx.guild.default_role, overwrite=ow)
    await target.send(embed=discord.Embed(description=f"🔒 Salon verrouillé par {ctx.author.mention}", color=discord.Color.red()))
    await send_log(ctx.guild, log_embed("🔒 Salon verrouillé", discord.Color.red(),
        salon=target.name, par=str(ctx.author)), "salons")

@bot.command()
@commands.has_permissions(manage_channels=True)
async def unlock(ctx, salon: discord.TextChannel = None):
    target = salon or ctx.channel
    ow = target.overwrites_for(ctx.guild.default_role)
    ow.send_messages = None
    await target.set_permissions(ctx.guild.default_role, overwrite=ow)
    await target.send(embed=discord.Embed(description=f"🔓 Salon déverrouillé par {ctx.author.mention}", color=discord.Color.green()))
    await send_log(ctx.guild, log_embed("🔓 Salon déverrouillé", discord.Color.green(),
        salon=target.name, par=str(ctx.author)), "salons")

@bot.command()
@commands.has_permissions(manage_channels=True)
async def renew(ctx, salon: discord.TextChannel = None):
    target = salon or ctx.channel
    nom = target.name; sujet = target.topic or ""; position = target.position
    categorie = target.category; slowmode = target.slowmode_delay
    nsfw = target.is_nsfw(); overwrites = target.overwrites
    await target.delete(reason=f"Renew par {ctx.author}")
    nouveau = await ctx.guild.create_text_channel(
        nom, topic=sujet, category=categorie,
        slowmode_delay=slowmode, nsfw=nsfw,
        overwrites=overwrites, position=position)
    await nouveau.send(embed=discord.Embed(description=f"♻️ Salon renouvelé par {ctx.author.mention}", color=discord.Color.green()))
    await send_log(ctx.guild, log_embed("♻️ Salon renouvelé", discord.Color.blurple(),
        salon=nom, par=str(ctx.author)), "salons")

@bot.command()
@commands.has_permissions(manage_roles=True)
async def addrole(ctx, membre: discord.Member, role: discord.Role):
    await membre.add_roles(role)
    await ctx.send(embed=ok(f"Rôle **{role.name}** ajouté à {membre.mention}."))

@bot.command()
@commands.has_permissions(manage_roles=True)
async def removerole(ctx, membre: discord.Member, role: discord.Role):
    await membre.remove_roles(role)
    await ctx.send(embed=ok(f"Rôle **{role.name}** retiré à {membre.mention}."))

# ═══════════════════════════════════════════════════════
#  INFOS
# ═══════════════════════════════════════════════════════
@bot.command()
async def userinfo(ctx, membre: discord.Member = None):
    m = membre or ctx.author
    roles = [r.mention for r in m.roles if r.name != "@everyone"]
    e = discord.Embed(title=f"👤 {m}", color=m.color)
    e.set_thumbnail(url=m.display_avatar.url)
    e.add_field(name="ID",         value=m.id)
    e.add_field(name="Rejoint le", value=m.joined_at.strftime("%d/%m/%Y"))
    e.add_field(name="Créé le",    value=m.created_at.strftime("%d/%m/%Y"))
    e.add_field(name=f"Rôles ({len(roles)})", value=" ".join(roles) or "Aucun", inline=False)
    await ctx.send(embed=e)

@bot.command()
async def serverinfo(ctx):
    g = ctx.guild
    e = discord.Embed(title=f"🏠 {g.name}", color=discord.Color.blurple())
    if g.icon: e.set_thumbnail(url=g.icon.url)
    e.add_field(name="Propriétaire", value=g.owner.mention if g.owner else "?")
    e.add_field(name="Membres",      value=g.member_count)
    e.add_field(name="Salons",       value=len(g.channels))
    e.add_field(name="Rôles",        value=len(g.roles))
    e.add_field(name="Boosts",       value=g.premium_subscription_count)
    e.add_field(name="Créé le",      value=g.created_at.strftime("%d/%m/%Y"))
    await ctx.send(embed=e)

@bot.command()
async def ping(ctx):
    await ctx.send(embed=discord.Embed(description=f"🏓 Pong ! **{round(bot.latency*1000)} ms**", color=discord.Color.green()))

@bot.command()
async def snipe(ctx):
    data = snipe_cache.get(ctx.channel.id)
    if not data:
        return await ctx.send(embed=err("Aucun message supprimé récemment dans ce salon."))
    e = discord.Embed(description=data["content"], color=discord.Color.red(), timestamp=data["time"])
    e.set_author(name=data["author"], icon_url=data["avatar"])
    e.set_footer(text="Message supprimé")
    await ctx.send(embed=e)

@bot.command()
async def avatar(ctx, membre: discord.Member = None):
    target = membre or ctx.author
    e = discord.Embed(title=f"🖼️ Avatar de {target.display_name}", color=target.color)
    e.set_image(url=target.display_avatar.url)
    e.add_field(name="Lien", value=f"[Cliquer ici]({target.display_avatar.url})")
    await ctx.send(embed=e)

@bot.command()
async def statsbot(ctx):
    uptime_sec = int(time.time() - START_TIME)
    h = uptime_sec // 3600; m = (uptime_sec % 3600) // 60; s = uptime_sec % 60
    membres = sum(g.member_count for g in bot.guilds)
    e = discord.Embed(title="📊 Stats du Bot", color=discord.Color.blurple())
    e.set_thumbnail(url=bot.user.display_avatar.url)
    e.add_field(name="🏓 Latence",    value=f"{round(bot.latency*1000)} ms")
    e.add_field(name="⏱️ Uptime",     value=f"{h}h {m}m {s}s")
    e.add_field(name="🏠 Serveurs",   value=str(len(bot.guilds)))
    e.add_field(name="👥 Membres",    value=str(membres))
    e.add_field(name="🐍 Python",     value="3.11")
    e.add_field(name="📦 discord.py", value=discord.__version__)
    await ctx.send(embed=e)

# ═══════════════════════════════════════════════════════
#  BIENVENUE
# ═══════════════════════════════════════════════════════
@bot.command()
@commands.has_permissions(administrator=True)
async def setwelcome(ctx, salon: discord.TextChannel, *, message: str):
    w = load_welcome()
    w[str(ctx.guild.id)] = {"channel_id": salon.id, "message": message}
    save_welcome(w)
    apercu = message.replace("{membre}", ctx.author.mention)\
                    .replace("{serveur}", ctx.guild.name)\
                    .replace("{count}", str(ctx.guild.member_count))
    await ctx.send(f"✅ Message de bienvenue configuré dans {salon.mention} !\n\n**Aperçu :**\n{apercu}")

@bot.command()
@commands.has_permissions(administrator=True)
async def welcometest(ctx):
    w = load_welcome(); gid = str(ctx.guild.id)
    if gid not in w:
        return await ctx.send(embed=err("Aucun message configuré. Utilise `+setwelcome #salon message`"))
    ch = ctx.guild.get_channel(w[gid]["channel_id"])
    if not ch: return await ctx.send(embed=err("Salon introuvable."))
    msg = w[gid]["message"].replace("{membre}", ctx.author.mention)\
                           .replace("{serveur}", ctx.guild.name)\
                           .replace("{count}", str(ctx.guild.member_count))
    await ch.send(msg)
    await ctx.send(embed=ok(f"Message de test envoyé dans {ch.mention} !"))

# ═══════════════════════════════════════════════════════
#  TICKETS
# ═══════════════════════════════════════════════════════
TICKET_CATEGORIES_FILE = "ticket_categories.json"
def load_ticket_categories():  return _load(TICKET_CATEGORIES_FILE)
def save_ticket_categories(d): _save(TICKET_CATEGORIES_FILE, d)

DEFAULT_TICKET_CATEGORIES = [
    {"label": "🛠️ Support",     "description": "Besoin d'aide technique",       "emoji": "🛠️"},
    {"label": "💰 Partenariat", "description": "Demande de partenariat",         "emoji": "💰"},
    {"label": "🚨 Signalement", "description": "Signaler un membre ou problème", "emoji": "🚨"},
    {"label": "❓ Question",    "description": "Poser une question",              "emoji": "❓"},
]

class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 Fermer le ticket", style=discord.ButtonStyle.red, custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        tickets = load_tickets()
        for uid, data in tickets.items():
            if data.get("channel_id") == channel.id:
                tickets[uid]["open"] = False; save_tickets(tickets); break
        await interaction.response.send_message("🔒 Ticket fermé. Suppression dans 5 secondes…")
        await send_log(interaction.guild, log_embed("🔒 Ticket fermé", discord.Color.red(),
            salon=channel.name, fermé_par=str(interaction.user)), "moderation")
        await asyncio.sleep(5); await channel.delete()

class TicketCategorySelect(discord.ui.Select):
    def __init__(self, categories: list):
        options = [
            discord.SelectOption(label=cat["label"], description=cat["description"], emoji=cat["emoji"])
            for cat in categories
        ]
        super().__init__(placeholder="📂 Choisis une catégorie...", options=options, custom_id="ticket_category_select")

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild; user = interaction.user
        tickets = load_tickets(); uid = str(user.id)
        categorie = self.values[0]

        if uid in tickets and tickets[uid].get("open"):
            ch = guild.get_channel(tickets[uid]["channel_id"])
            if ch: return await interaction.response.send_message(f"❌ Ticket déjà ouvert : {ch.mention}", ephemeral=True)

        category = discord.utils.get(guild.categories, name=TICKET_CATEGORY)
        if not category: category = await guild.create_category(TICKET_CATEGORY)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user:               discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me:           discord.PermissionOverwrite(read_messages=True, send_messages=True),
        }
        for role in guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        nom_salon = f"ticket-{categorie.split()[-1].lower()}-{user.name}"[:100]
        channel   = await guild.create_text_channel(nom_salon, category=category, overwrites=overwrites)
        tickets[uid] = {"channel_id": channel.id, "open": True, "categorie": categorie, "created": str(datetime.datetime.utcnow())}
        save_tickets(tickets)

        e = discord.Embed(title=f"{categorie}",
            description=f"Bonjour {user.mention} !\nExplique ton problème, un modérateur te répondra.",
            color=discord.Color.green())
        e.set_footer(text="Clique sur Fermer pour clôturer le ticket.")
        await channel.send(embed=e, view=CloseTicketView())
        await interaction.response.send_message(f"✅ Ticket créé : {channel.mention}", ephemeral=True)
        await send_log(guild, log_embed("🎫 Ticket ouvert", discord.Color.green(),
            membre=str(user), catégorie=categorie, salon=channel.mention), "moderation")

class TicketView(discord.ui.View):
    def __init__(self, categories: list = None):
        super().__init__(timeout=None)
        cats = categories or DEFAULT_TICKET_CATEGORIES
        self.add_item(TicketCategorySelect(cats))

@bot.command()
@commands.has_permissions(administrator=True)
async def ticket_setup(ctx, nom: str = "default"):
    data = load_ticket_categories()
    gid  = str(ctx.guild.id)
    setups = data.get(gid, {})

    # Si c'est un string direct (ancien format), on migre
    if isinstance(setups, list):
        setups = {"default": setups}
        data[gid] = setups
        save_ticket_categories(data)

    cats = setups.get(nom, DEFAULT_TICKET_CATEGORIES)
    e    = discord.Embed(
        title=f"🎫 Support — {nom}",
        description="Sélectionne une catégorie pour ouvrir un ticket.",
        color=discord.Color.blue())
    await ctx.send(embed=e, view=TicketView(cats))
    await ctx.message.delete()

@bot.command()
@commands.has_permissions(administrator=True)
async def ticket_newsetup(ctx, nom: str, *, description: str = ""):
    data = load_ticket_categories(); gid = str(ctx.guild.id)
    setups = data.get(gid, {})
    if isinstance(setups, list): setups = {"default": setups}
    if nom in setups:
        return await ctx.send(embed=err(f"Le setup `{nom}` existe déjà. Utilise `+ticket_listsetup` pour voir les setups."))
    setups[nom] = []
    data[gid]   = setups
    save_ticket_categories(data)
    await ctx.send(embed=ok(f"Setup **{nom}** créé ! Ajoute des catégories avec `+ticket_addcat {nom} [emoji] [label]`"))

@bot.command()
@commands.has_permissions(administrator=True)
async def ticket_delsetup(ctx, nom: str):
    data = load_ticket_categories(); gid = str(ctx.guild.id)
    setups = data.get(gid, {})
    if isinstance(setups, list): setups = {"default": setups}
    if nom not in setups:
        return await ctx.send(embed=err(f"Setup `{nom}` introuvable."))
    del setups[nom]; data[gid] = setups; save_ticket_categories(data)
    await ctx.send(embed=ok(f"Setup **{nom}** supprimé."))

@bot.command()
@commands.has_permissions(administrator=True)
async def ticket_listsetup(ctx):
    data = load_ticket_categories(); gid = str(ctx.guild.id)
    setups = data.get(gid, {"default": DEFAULT_TICKET_CATEGORIES})
    if isinstance(setups, list): setups = {"default": setups}
    e = discord.Embed(title="🎫 Setups de tickets", color=discord.Color.blue())
    for nom, cats in setups.items():
        e.add_field(name=f"📁 {nom}", value=f"{len(cats)} catégorie(s)\n" + "\n".join(f"• {c['label']}" for c in cats[:5]), inline=False)
    await ctx.send(embed=e)

@bot.command()
@commands.has_permissions(administrator=True)
async def ticket_addcat(ctx, setup: str, emoji: str, *, label: str):
    data = load_ticket_categories(); gid = str(ctx.guild.id)
    setups = data.get(gid, {"default": list(DEFAULT_TICKET_CATEGORIES)})
    if isinstance(setups, list): setups = {"default": setups}
    if setup not in setups:
        return await ctx.send(embed=err(f"Setup `{setup}` introuvable. Crée-le d'abord avec `+ticket_newsetup {setup}`"))
    if len(setups[setup]) >= 25:
        return await ctx.send(embed=err("Maximum 25 catégories par setup."))
    setups[setup].append({"label": f"{emoji} {label}", "description": label, "emoji": emoji})
    data[gid] = setups; save_ticket_categories(data)
    await ctx.send(embed=ok(f"Catégorie **{emoji} {label}** ajoutée au setup **{setup}** ! Refais `+ticket_setup {setup}`."))

@bot.command()
@commands.has_permissions(administrator=True)
async def ticket_delcat(ctx, setup: str, *, label: str):
    data = load_ticket_categories(); gid = str(ctx.guild.id)
    setups = data.get(gid, {"default": list(DEFAULT_TICKET_CATEGORIES)})
    if isinstance(setups, list): setups = {"default": setups}
    if setup not in setups:
        return await ctx.send(embed=err(f"Setup `{setup}` introuvable."))
    avant = len(setups[setup])
    setups[setup] = [c for c in setups[setup] if label.lower() not in c["label"].lower()]
    if len(setups[setup]) == avant:
        return await ctx.send(embed=err(f"Catégorie `{label}` introuvable dans le setup `{setup}`."))
    data[gid] = setups; save_ticket_categories(data)
    await ctx.send(embed=ok(f"Catégorie supprimée du setup **{setup}**. Refais `+ticket_setup {setup}`."))

@bot.command()
@commands.has_permissions(administrator=True)
async def ticket_listcat(ctx, setup: str = "default"):
    data = load_ticket_categories(); gid = str(ctx.guild.id)
    setups = data.get(gid, {"default": DEFAULT_TICKET_CATEGORIES})
    if isinstance(setups, list): setups = {"default": setups}
    if setup not in setups:
        return await ctx.send(embed=err(f"Setup `{setup}` introuvable."))
    cats = setups[setup]
    e = discord.Embed(title=f"🎫 Catégories — {setup}", color=discord.Color.blue())
    for i, cat in enumerate(cats, 1):
        e.add_field(name=f"{i}. {cat['label']}", value=cat["description"], inline=False)
    await ctx.send(embed=e)
    target = membre or ctx.author
    uid    = str(target.id)
    gid    = str(ctx.guild.id)
    data   = load_invites().get(gid, {}).get(uid, {"total": 0, "membres": []})
    total  = data["total"]
    liste  = data["membres"][-5:]  # 5 derniers invités

    e = discord.Embed(title=f"📨 Invitations de {target.display_name}", color=discord.Color.blurple())
    e.set_thumbnail(url=target.display_avatar.url)
    e.add_field(name="Total invités", value=f"**{total}** membre(s)", inline=False)

    if liste:
        recents = "\n".join(f"• {m['nom']} ({m['date']})" for m in reversed(liste))
        e.add_field(name="5 derniers invités", value=recents, inline=False)
    else:
        e.add_field(name="Derniers invités", value="Aucun", inline=False)

    await ctx.send(embed=e)

@bot.command()
@commands.has_permissions(administrator=True)
async def topinvitations(ctx):
    gid  = str(ctx.guild.id)
    data = load_invites().get(gid, {})
    if not data:
        return await ctx.send(embed=err("Aucune invitation enregistrée."))
    top  = sorted(data.items(), key=lambda x: x[1]["total"], reverse=True)[:10]
    e    = discord.Embed(title="📨 Top Inviteurs", color=discord.Color.blurple())
    medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
    for i, (uid, d) in enumerate(top):
        user = ctx.guild.get_member(int(uid))
        name = user.mention if user else f"ID:{uid}"
        e.add_field(name=f"{medals[i]} {name}", value=f"**{d['total']}** invitation(s)", inline=False)
    await ctx.send(embed=e)
    e = discord.Embed(title="🎫 Support",
        description="Clique sur le bouton ci-dessous pour ouvrir un ticket.",
        color=discord.Color.blue())
    await ctx.send(embed=e, view=TicketView())
    await ctx.message.delete()

# ═══════════════════════════════════════════════════════
#  SUGGESTIONS
# ═══════════════════════════════════════════════════════
class SuggestionModal(discord.ui.Modal, title="💡 Faire une suggestion"):
    titre   = discord.ui.TextInput(label="Titre", placeholder="Résumé de ta suggestion", max_length=100)
    contenu = discord.ui.TextInput(label="Description", style=discord.TextStyle.paragraph,
                                    placeholder="Explique ta suggestion en détail...", max_length=1000)

    async def on_submit(self, interaction: discord.Interaction):
        data = _load("suggest_config.json"); gid = str(interaction.guild.id)
        if gid not in data:
            return await interaction.response.send_message("❌ Aucun salon configuré.", ephemeral=True)
        ch = interaction.guild.get_channel(data[gid]["channel_id"])
        if not ch:
            return await interaction.response.send_message("❌ Salon introuvable.", ephemeral=True)
        suggest_id = str(len(load_suggestions()) + 1)
        e = discord.Embed(title=f"💡 Suggestion #{suggest_id} — {self.titre.value}",
            description=self.contenu.value, color=discord.Color.yellow())
        e.set_author(name=str(interaction.user), icon_url=interaction.user.display_avatar.url)
        e.set_footer(text="En attente de validation...")
        e.timestamp = datetime.datetime.utcnow()
        msg = await ch.send(embed=e, view=SuggestionAdminView())
        suggestions = load_suggestions()
        suggestions[suggest_id] = {
            "titre": self.titre.value, "contenu": self.contenu.value,
            "auteur_id": str(interaction.user.id), "auteur": str(interaction.user),
            "message_id": msg.id, "channel_id": ch.id, "statut": "en_attente",
        }
        save_suggestions(suggestions)
        await interaction.response.send_message("✅ Ta suggestion a été envoyée !", ephemeral=True)

class SuggestionView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="💡 Faire une suggestion", style=discord.ButtonStyle.primary, custom_id="suggest_open")
    async def suggest(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(SuggestionModal())

class SuggestionAdminView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="✅ Accepter", style=discord.ButtonStyle.green, custom_id="suggest_accept")
    async def accepter(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Admins seulement.", ephemeral=True)
        suggestions = load_suggestions()
        sid = next((k for k, v in suggestions.items() if v.get("message_id") == interaction.message.id), None)
        if not sid: return
        suggestions[sid]["statut"] = "acceptée"; save_suggestions(suggestions)
        e = interaction.message.embeds[0]; e.color = discord.Color.green()
        e.set_footer(text=f"✅ Acceptée par {interaction.user}")
        for item in self.children: item.disabled = True
        await interaction.message.edit(embed=e, view=self)
        auteur = interaction.guild.get_member(int(suggestions[sid]["auteur_id"]))
        if auteur:
            try:
                await auteur.send(embed=discord.Embed(
                    description=f"✅ Ta suggestion **{suggestions[sid]['titre']}** a été **acceptée** !",
                    color=discord.Color.green()))
            except: pass
        await interaction.response.send_message("✅ Suggestion acceptée.", ephemeral=True)

    @discord.ui.button(label="❌ Refuser", style=discord.ButtonStyle.red, custom_id="suggest_refuse")
    async def refuser(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Admins seulement.", ephemeral=True)
        suggestions = load_suggestions()
        sid = next((k for k, v in suggestions.items() if v.get("message_id") == interaction.message.id), None)
        if not sid: return
        suggestions[sid]["statut"] = "refusée"; save_suggestions(suggestions)
        e = interaction.message.embeds[0]; e.color = discord.Color.red()
        e.set_footer(text=f"❌ Refusée par {interaction.user}")
        for item in self.children: item.disabled = True
        await interaction.message.edit(embed=e, view=self)
        auteur = interaction.guild.get_member(int(suggestions[sid]["auteur_id"]))
        if auteur:
            try:
                await auteur.send(embed=discord.Embed(
                    description=f"❌ Ta suggestion **{suggestions[sid]['titre']}** a été **refusée**.",
                    color=discord.Color.red()))
            except: pass
        await interaction.response.send_message("❌ Suggestion refusée.", ephemeral=True)

@bot.command()
@commands.has_permissions(administrator=True)
async def suggest_setup(ctx, salon: discord.TextChannel):
    config = _load("suggest_config.json")
    config[str(ctx.guild.id)] = {"channel_id": salon.id}
    _save("suggest_config.json", config)
    e = discord.Embed(title="💡 Suggestions",
        description="Clique sur le bouton pour faire une suggestion !",
        color=discord.Color.yellow())
    await salon.send(embed=e, view=SuggestionView())
    await ctx.send(embed=ok(f"Système de suggestions configuré dans {salon.mention} !"))

# ═══════════════════════════════════════════════════════
#  HIÉRARCHIE
# ═══════════════════════════════════════════════════════
@bot.command()
@commands.has_permissions(administrator=True)
async def hierarchy_setup(ctx, *, role_ids: str):
    liste = [r.strip() for r in role_ids.split(",") if r.strip().isdigit()]
    if len(liste) < 2:
        return await ctx.send(embed=err("Il faut au moins 2 IDs de rôles séparés par des virgules."))
    roles_trouvés = []
    for rid in liste:
        role = ctx.guild.get_role(int(rid))
        if not role: return await ctx.send(embed=err(f"Rôle introuvable : ID `{rid}`"))
        roles_trouvés.append(role)
    h = load_hierarchy(); h["role_ids"] = liste; save_hierarchy(h)
    apercu = "\n".join(f"`{i+1}.` {r.mention}" for i, r in enumerate(roles_trouvés))
    await ctx.send(embed=discord.Embed(title="✅ Hiérarchie configurée",
        description=f"Rangs (bas → haut) :\n{apercu}", color=discord.Color.green()))

@bot.command()
@commands.has_permissions(administrator=True)
async def rank(ctx, membre: discord.Member, fois: int = 1):
    hierarchy = get_role_hierarchy(ctx.guild)
    if not hierarchy: return await ctx.send(embed=err("Aucune hiérarchie configurée."))
    current_role, current_index = get_member_hierarchy_role(membre, hierarchy)
    nouveau_index = min(current_index + fois, len(hierarchy) - 1)
    nouveau_role  = hierarchy[nouveau_index]
    if current_index == nouveau_index:
        return await ctx.send(embed=err(f"{membre.mention} est déjà au rang maximum."))
    if current_role: await membre.remove_roles(current_role)
    await membre.add_roles(nouveau_role)
    ancien = current_role.mention if current_role else "*Aucun*"
    e = discord.Embed(title="⬆️ Promotion",
        description=f"{membre.mention} promu !\n\n{ancien} → {nouveau_role.mention}",
        color=discord.Color.green())
    e.set_thumbnail(url=membre.display_avatar.url)
    await ctx.send(embed=e)
    await send_log(ctx.guild, log_embed("⬆️ Promotion", discord.Color.green(),
        membre=str(membre), nouveau_rang=str(nouveau_role), par=str(ctx.author)), "roles")

@bot.command()
@commands.has_permissions(administrator=True)
async def derank(ctx, membre: discord.Member, fois: int = 1):
    hierarchy = get_role_hierarchy(ctx.guild)
    if not hierarchy: return await ctx.send(embed=err("Aucune hiérarchie configurée."))
    current_role, current_index = get_member_hierarchy_role(membre, hierarchy)
    if current_index == -1: return await ctx.send(embed=err(f"{membre.mention} n'a aucun rôle de la hiérarchie."))
    nouveau_index = max(current_index - fois, 0)
    nouveau_role  = hierarchy[nouveau_index]
    if current_index == nouveau_index:
        return await ctx.send(embed=err(f"{membre.mention} est déjà au rang minimum."))
    await membre.remove_roles(current_role); await membre.add_roles(nouveau_role)
    e = discord.Embed(title="⬇️ Rétrogradation",
        description=f"{membre.mention} rétrogradé.\n\n{current_role.mention} → {nouveau_role.mention}",
        color=discord.Color.red())
    e.set_thumbnail(url=membre.display_avatar.url)
    await ctx.send(embed=e)
    await send_log(ctx.guild, log_embed("⬇️ Rétrogradation", discord.Color.red(),
        membre=str(membre), nouveau_rang=str(nouveau_role), par=str(ctx.author)), "roles")

@bot.command()
@commands.has_permissions(administrator=True)
async def setrank(ctx, membre: discord.Member, role: discord.Role):
    hierarchy = get_role_hierarchy(ctx.guild)
    if not hierarchy: return await ctx.send(embed=err("Aucune hiérarchie configurée."))
    if role not in hierarchy: return await ctx.send(embed=err(f"{role.mention} ne fait pas partie de la hiérarchie."))
    current_role, _ = get_member_hierarchy_role(membre, hierarchy)
    if current_role: await membre.remove_roles(current_role)
    await membre.add_roles(role)
    ancien = current_role.mention if current_role else "*Aucun*"
    await ctx.send(embed=discord.Embed(description=f"🎖️ {membre.mention} : {ancien} → {role.mention}", color=discord.Color.blurple()))

@bot.command()
async def profil(ctx, membre: discord.Member = None):
    target = membre or ctx.author
    hierarchy = get_role_hierarchy(ctx.guild)
    current_role, current_index = get_member_hierarchy_role(target, hierarchy)
    e = discord.Embed(title=f"🎖️ Profil de {target.display_name}", color=target.color)
    e.set_thumbnail(url=target.display_avatar.url)
    if hierarchy:
        total  = len(hierarchy) - 1
        filled = "█" * (current_index + 1) + "░" * (total - current_index) if current_index >= 0 else "░" * (total + 1)
        rang_txt = current_role.mention if current_role else "*Aucun rang*"
        next_txt = hierarchy[current_index + 1].mention if 0 <= current_index < total else "*Rang max*"
        e.add_field(name="Rang actuel",   value=rang_txt, inline=True)
        e.add_field(name="Niveau",        value=f"{max(current_index+1,0)}/{total+1}", inline=True)
        e.add_field(name="Progression",   value=f"`[{filled}]`", inline=False)
        e.add_field(name="Prochain rang", value=next_txt, inline=True)
    u = get_user(str(target.id))
    e.add_field(name="Coins", value=f"{u['coins']} 🪙", inline=True)
    await ctx.send(embed=e)

@bot.command()
async def hierarchie(ctx):
    hierarchy = get_role_hierarchy(ctx.guild)
    if not hierarchy: return await ctx.send(embed=err("Aucune hiérarchie configurée."))
    e = discord.Embed(title="🏅 Hiérarchie du serveur", color=discord.Color.gold())
    medals = ["👑","🥇","🥈","🥉","⭐","🔵","🟢","🟡","🟠","🔴"]
    for i, role in reversed(list(enumerate(hierarchy))):
        medal = medals[min(len(hierarchy) - 1 - i, len(medals) - 1)]
        e.add_field(name=f"{medal} {role.name}", value=f"{role.mention} — {len(role.members)} membre(s)", inline=False)
    await ctx.send(embed=e)

# ═══════════════════════════════════════════════════════
#  ÉCONOMIE
# ═══════════════════════════════════════════════════════
@bot.command()
async def solde(ctx, membre: discord.Member = None):
    target = membre or ctx.author; u = get_user(str(target.id))
    e = discord.Embed(title=f"💰 Solde de {target.display_name}", color=discord.Color.gold())
    e.add_field(name="Coins",       value=f"**{u['coins']} 🪙**")
    e.add_field(name="Total gagné", value=f"{u['total_won']} 🪙")
    e.add_field(name="Total perdu", value=f"{u['total_lost']} 🪙")
    await ctx.send(embed=e)

@bot.command()
async def daily(ctx):
    uid = str(ctx.author.id); u = get_user(uid); today = str(datetime.date.today())
    if u["last_daily"] == today:
        return await ctx.send(embed=err("Daily déjà réclamé aujourd'hui !"))
    u["coins"] += DAILY_AMOUNT; u["last_daily"] = today; set_user(uid, u)
    await ctx.send(embed=discord.Embed(description=f"🎁 +**{DAILY_AMOUNT} 🪙** | Solde : **{u['coins']} 🪙**", color=discord.Color.gold()))

@bot.command()
async def donner(ctx, membre: discord.Member, montant: int):
    uid = str(ctx.author.id); tid = str(membre.id)
    if membre.bot or membre == ctx.author: return await ctx.send(embed=err("Cible invalide."))
    u = get_user(uid)
    if montant <= 0 or u["coins"] < montant: return await ctx.send(embed=err("Montant invalide ou fonds insuffisants."))
    add_coins(uid, -montant); add_coins(tid, montant)
    await ctx.send(embed=ok(f"**{montant} 🪙** envoyés à {membre.mention} !"))

@bot.command()
async def leaderboard(ctx):
    eco = load_eco(); top = sorted(eco.items(), key=lambda x: x[1]["coins"], reverse=True)[:10]
    e = discord.Embed(title="🏆 Classement des richesses", color=discord.Color.gold())
    medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
    for i, (uid, data) in enumerate(top):
        user = bot.get_user(int(uid)); name = str(user) if user else f"ID:{uid}"
        e.add_field(name=f"{medals[i]} {name}", value=f"**{data['coins']} 🪙**", inline=False)
    await ctx.send(embed=e)

@bot.command()
async def topcoins(ctx):
    eco = load_eco(); top = sorted(eco.items(), key=lambda x: x[1]["coins"], reverse=True)[:10]
    e = discord.Embed(title="🏆 Top Casino", color=discord.Color.gold())
    medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
    for i, (uid, data) in enumerate(top):
        user = bot.get_user(int(uid)); name = str(user) if user else f"ID:{uid}"
        e.add_field(name=f"{medals[i]} {name}",
            value=f"**{data['coins']} 🪙** | Gagné : {data['total_won']} | Perdu : {data['total_lost']}", inline=False)
    await ctx.send(embed=e)

@bot.command()
@commands.has_permissions(administrator=True)
async def addcoins(ctx, membre: discord.Member, montant: int):
    add_coins(str(membre.id), montant)
    await ctx.send(embed=ok(f"**{abs(montant)} 🪙** {'ajoutés à' if montant > 0 else 'retirés à'} {membre.mention}."))

# ═══════════════════════════════════════════════════════
#  MINI-JEUX
# ═══════════════════════════════════════════════════════
@bot.command()
async def de(ctx, mise: int = 50, nombre: int = 6):
    uid = str(ctx.author.id); u = get_user(uid)
    if not 1 <= nombre <= 6: return await ctx.send(embed=err("Numéro entre 1 et 6."))
    if mise <= 0 or u["coins"] < mise: return await ctx.send(embed=err("Fonds insuffisants."))
    resultat = random.randint(1, 6); gain = mise * 5 if resultat == nombre else -mise
    add_coins(uid, gain); u2 = get_user(uid)
    await ctx.send(embed=discord.Embed(title="🎲 Lancer de dé",
        description=f"Tu prédis **{nombre}**, le dé fait **{resultat}**\n"
                    f"{'🎉 Gagné' if gain > 0 else '😢 Perdu'} : **{abs(gain)} 🪙** | Solde : **{u2['coins']} 🪙**",
        color=discord.Color.green() if gain > 0 else discord.Color.red()))

REPONSES_8BALL = [
    "Absolument ✅","C'est certain ✅","Sans aucun doute ✅","Oui, définitivement ✅",
    "Tu peux compter dessus ✅","Probablement 🤔","Les signes penchent vers oui 🤔",
    "Réessaie plus tard ⏳","Difficile à dire ⏳","Pas sûr ⏳",
    "Ne compte pas dessus ❌","Ma réponse est non ❌","Les perspectives sont mauvaises ❌","Très douteux ❌"
]

@bot.command(name="8ball")
async def ball8(ctx, *, question: str):
    e = discord.Embed(title="🎱 Boule Magique", color=discord.Color.dark_purple())
    e.add_field(name="Question", value=question, inline=False)
    e.add_field(name="Réponse",  value=random.choice(REPONSES_8BALL), inline=False)
    await ctx.send(embed=e)

@bot.command()
async def coinflip(ctx, mise: int = 0):
    uid = str(ctx.author.id); u = get_user(uid)
    result = random.choice(["Pile 🪙", "Face 🎭"]); won = random.choice([True, False])
    if mise > 0:
        if u["coins"] < mise: return await ctx.send(embed=err("Fonds insuffisants."))
        add_coins(uid, mise if won else -mise); u2 = get_user(uid); net = mise if won else -mise
        e = discord.Embed(title=f"🪙 Coinflip — {result}",
            description=f"{'🎉 Gagné' if won else '😢 Perdu'} : **{abs(net)} 🪙** | Solde : **{u2['coins']} 🪙**",
            color=discord.Color.green() if won else discord.Color.red())
    else:
        e = discord.Embed(title=f"🪙 Coinflip — {result}", color=discord.Color.gold())
    await ctx.send(embed=e)

@bot.command()
async def ship(ctx, membre1: discord.Member, membre2: discord.Member = None):
    if not membre2: membre2 = ctx.author
    pct   = random.randint(0, 100)
    barre = "💕" * (pct // 10) + "🖤" * (10 - pct // 10)
    if pct >= 80:   texte = "💞 Amour absolu !"
    elif pct >= 60: texte = "😍 Très bonne compatibilité !"
    elif pct >= 40: texte = "🙂 Ça peut marcher..."
    elif pct >= 20: texte = "😬 Pas idéal..."
    else:           texte = "💔 Aucune compatibilité..."
    nom_ship = membre1.display_name[:len(membre1.display_name)//2] + membre2.display_name[len(membre2.display_name)//2:]
    e = discord.Embed(title=f"💘 Ship — {nom_ship}",
        description=f"{membre1.mention} ❤️ {membre2.mention}\n\n`[{barre}]` **{pct}%**\n{texte}",
        color=discord.Color.magenta())
    await ctx.send(embed=e)

@bot.command()
async def gay(ctx, membre: discord.Member = None):
    target = membre or ctx.author; uid = str(target.id)
    bl = load_blacklist()
    if uid in bl.get("gay", []):
        return await ctx.send(embed=discord.Embed(description=f"🚫 {target.mention} est blacklisté de `+gay`.", color=discord.Color.red()))
    wl = load_whitelist()
    if uid in wl.get("gay", []):
        pct = 0; emoji = "✅"; texte = "Pas du tout gay !"
    else:
        pct = random.randint(0, 100); emoji = "🏳️‍🌈" if pct >= 50 else "✅"
        if pct == 100:   texte = "Complètement gay ! 🔥"
        elif pct >= 75:  texte = "Très gay 👀"
        elif pct >= 50:  texte = "Plutôt gay 😳"
        elif pct >= 25:  texte = "Un peu gay 🤔"
        else:            texte = "Pas vraiment gay 😌"
    barre = "█" * (pct // 10) + "░" * (10 - pct // 10)
    e = discord.Embed(title=f"{emoji} Gay-mètre de {target.display_name}",
        description=f"`[{barre}]` **{pct}%**\n{texte}", color=discord.Color.magenta())
    e.set_thumbnail(url=target.display_avatar.url)
    await ctx.send(embed=e)

@bot.command()
async def bisou(ctx, membre: discord.Member = None):
    if not membre or membre == ctx.author:
        return await ctx.send(embed=err("Mentionne quelqu'un à embrasser ! `+bisou @membre`"))
    KISS_GIFS = [
        "https://cdn.nekos.life/kiss/kiss_001.gif",
        "https://cdn.nekos.life/kiss/kiss_002.gif",
        "https://cdn.nekos.life/kiss/kiss_003.gif",
        "https://cdn.nekos.life/kiss/kiss_004.gif",
        "https://cdn.nekos.life/kiss/kiss_005.gif",
        "https://cdn.nekos.life/kiss/kiss_006.gif",
        "https://cdn.nekos.life/kiss/kiss_007.gif",
        "https://cdn.nekos.life/kiss/kiss_008.gif",
        "https://cdn.nekos.life/kiss/kiss_009.gif",
        "https://cdn.nekos.life/kiss/kiss_010.gif",
    ]
    messages = [
        f"💋 {ctx.author.mention} embrasse {membre.mention} !",
        f"😘 {ctx.author.mention} fait un bisou à {membre.mention} !",
        f"💕 {ctx.author.mention} et {membre.mention} s'embrassent !",
        f"🌸 {ctx.author.mention} pose un baiser sur {membre.mention} !",
    ]
    e = discord.Embed(description=random.choice(messages), color=discord.Color.magenta())
    e.set_image(url=random.choice(KISS_GIFS))
    e.set_footer(text="💕")
    await ctx.send(embed=e)

# ── PFC ───────────────────────────────────────────────
class PFCView(discord.ui.View):
    CHOICES = {"🪨": "pierre", "📄": "feuille", "✂️": "ciseaux"}
    WINS    = {"pierre": "ciseaux", "feuille": "pierre", "ciseaux": "feuille"}

    def __init__(self, bet: int, uid: str):
        super().__init__(timeout=30)
        self.bet = bet; self.uid = uid; self.done = False
        for emoji in self.CHOICES:
            btn = discord.ui.Button(label=emoji, style=discord.ButtonStyle.primary)
            btn.callback = self._make_cb(emoji)
            self.add_item(btn)

    def _make_cb(self, emoji):
        async def callback(interaction: discord.Interaction):
            if str(interaction.user.id) != self.uid or self.done: return
            self.done = True
            user_c = self.CHOICES[emoji]; bot_c = random.choice(list(self.CHOICES.values()))
            if user_c == bot_c:            result, delta = "🤝 Égalité !",    0
            elif self.WINS[user_c]==bot_c: result, delta = "🎉 Tu gagnes !", self.bet
            else:                          result, delta = "😢 Tu perds !",  -self.bet
            add_coins(self.uid, delta); u = get_user(self.uid)
            for item in self.children: item.disabled = True
            e = discord.Embed(title=f"🪨📄✂️ {result}",
                description=f"Toi : **{user_c}** | Bot : **{bot_c}**\n"
                            f"{'Gain' if delta >= 0 else 'Perte'} : **{abs(delta)} 🪙** | Solde : **{u['coins']} 🪙**",
                color=discord.Color.green() if delta > 0 else discord.Color.red() if delta < 0 else discord.Color.greyple())
            await interaction.response.edit_message(embed=e, view=self)
        return callback

@bot.command()
async def pfc(ctx, mise: int = 50):
    uid = str(ctx.author.id); u = get_user(uid)
    if mise <= 0 or u["coins"] < mise: return await ctx.send(embed=err("Mise invalide ou fonds insuffisants."))
    add_coins(uid, -mise)
    e = discord.Embed(title="🪨📄✂️ Pierre-Feuille-Ciseaux", description=f"Mise : **{mise} 🪙** — Choisis !", color=discord.Color.blue())
    await ctx.send(embed=e, view=PFCView(mise, uid))

# ═══════════════════════════════════════════════════════
#  CASINO
# ═══════════════════════════════════════════════════════
SYMBOLS = ["🍒","🍋","🍊","🍇","⭐","💎","7️⃣"]
PAYOUTS = {"💎💎💎":50,"7️⃣7️⃣7️⃣":20,"⭐⭐⭐":10,"🍇🍇🍇":8,"🍊🍊🍊":5,"🍋🍋🍋":4,"🍒🍒🍒":3}

@bot.command()
async def slots(ctx, mise: int = 50):
    uid = str(ctx.author.id); u = get_user(uid)
    if mise <= 0 or u["coins"] < mise: return await ctx.send(embed=err("Mise invalide ou fonds insuffisants."))
    add_coins(uid, -mise)
    rouleaux = [random.choice(SYMBOLS) for _ in range(3)]
    mult = PAYOUTS.get("".join(rouleaux), 0); gain = mise * mult if mult > 0 else 0
    add_coins(uid, gain); u2 = get_user(uid); net = gain - mise if gain > 0 else -mise
    await ctx.send(embed=discord.Embed(title="🎰 Machine à Sous",
        description=f"**[ {rouleaux[0]} | {rouleaux[1]} | {rouleaux[2]} ]**\n\n"
                    f"{'🎉 JACKPOT !' if mult >= 10 else '🎊 Combinaison !' if mult > 1 else '😢 Perdu...'}\n"
                    f"Multiplicateur : **x{mult}** | {'Gain' if net>=0 else 'Perte'} : **{abs(net)} 🪙**\n"
                    f"Solde : **{u2['coins']} 🪙**",
        color=discord.Color.gold() if net > 0 else discord.Color.red()))

RED_NUMS = {1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}

@bot.command()
async def roulette(ctx, mise: int = 50, pari: str = "rouge"):
    uid = str(ctx.author.id); u = get_user(uid)
    if mise <= 0 or u["coins"] < mise: return await ctx.send(embed=err("Mise invalide ou fonds insuffisants."))
    pari = pari.lower().strip(); resultat = random.randint(0, 36)
    couleur = "🔴" if resultat in RED_NUMS else ("⚫" if resultat != 0 else "🟢")
    mult = 0
    if   pari == "rouge"  and resultat in RED_NUMS:                       mult = 2
    elif pari == "noir"   and resultat not in RED_NUMS and resultat != 0: mult = 2
    elif pari == "pair"   and resultat != 0 and resultat % 2 == 0:        mult = 2
    elif pari == "impair" and resultat % 2 == 1:                          mult = 2
    elif pari.isdigit()   and int(pari) == resultat:                      mult = 36
    net = int(mise * mult) - mise; add_coins(uid, net); u2 = get_user(uid)
    await ctx.send(embed=discord.Embed(title="🎡 Roulette",
        description=f"La bille tombe sur **{couleur} {resultat}**\n\n"
                    f"Ton pari : **{pari}** | Mise : **{mise} 🪙**\n"
                    f"{'🎉 Gagné' if net>0 else '😢 Perdu'} : **{abs(net)} 🪙** | Solde : **{u2['coins']} 🪙**",
        color=discord.Color.green() if net > 0 else discord.Color.red()))

def new_deck():
    suits = ["♠","♥","♦","♣"]; values = ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]
    deck = [f"{v}{s}" for s in suits for v in values]; random.shuffle(deck); return deck

def card_value(card):
    v = card[:-1]
    if v in ["J","Q","K"]: return 10
    if v == "A":           return 11
    return int(v)

def hand_total(hand):
    total = sum(card_value(c) for c in hand); aces = sum(1 for c in hand if c[:-1] == "A")
    while total > 21 and aces: total -= 10; aces -= 1
    return total

def hand_str(hand, hide=False):
    return f"{hand[0]}  🂠" if hide and len(hand) > 1 else "  ".join(hand)

class BlackjackView(discord.ui.View):
    def __init__(self, uid, mise):
        super().__init__(timeout=60)
        self.uid = uid; self.mise = mise

    @discord.ui.button(label="Tirer 🃏", style=discord.ButtonStyle.primary)
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button):
        if str(interaction.user.id) != self.uid: return
        game = bj_games.get(self.uid)
        if not game: return
        game["player"].append(game["deck"].pop())
        if hand_total(game["player"]) >= 21: await self._resolve(interaction, game)
        else: await self._refresh(interaction, game)

    @discord.ui.button(label="Rester ✋", style=discord.ButtonStyle.secondary)
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button):
        if str(interaction.user.id) != self.uid: return
        game = bj_games.get(self.uid)
        if not game: return
        await self._resolve(interaction, game)

    async def _refresh(self, interaction, game):
        pt = hand_total(game["player"])
        await interaction.response.edit_message(embed=discord.Embed(title="🃏 Blackjack",
            description=f"**Croupier :** {hand_str(game['dealer'], hide=True)} (?)\n"
                        f"**Toi :** {hand_str(game['player'])} ({pt})",
            color=discord.Color.dark_green()), view=self)

    async def _resolve(self, interaction, game):
        while hand_total(game["dealer"]) < 17: game["dealer"].append(game["deck"].pop())
        pt = hand_total(game["player"]); dt = hand_total(game["dealer"])
        if   pt > 21:  result, delta = "💥 Bust !",          -self.mise
        elif dt > 21:  result, delta = "🎉 Croupier bust !",  self.mise
        elif pt > dt:  result, delta = "🎉 Tu gagnes !",      self.mise
        elif pt == dt: result, delta = "🤝 Égalité !",        0
        else:          result, delta = "😢 Croupier gagne.", -self.mise
        add_coins(self.uid, delta); u = get_user(self.uid)
        for item in self.children: item.disabled = True
        bj_games.pop(self.uid, None)
        await interaction.response.edit_message(embed=discord.Embed(title="🃏 Blackjack — Résultat",
            description=f"**Croupier :** {hand_str(game['dealer'])} ({dt})\n"
                        f"**Toi :** {hand_str(game['player'])} ({pt})\n\n{result}\n"
                        f"{'Gain' if delta>=0 else 'Perte'} : **{abs(delta)} 🪙** | Solde : **{u['coins']} 🪙**",
            color=discord.Color.green() if delta>0 else discord.Color.red() if delta<0 else discord.Color.greyple()),
            view=self)

@bot.command()
async def blackjack(ctx, mise: int = 50):
    uid = str(ctx.author.id); u = get_user(uid)
    if mise <= 0 or u["coins"] < mise: return await ctx.send(embed=err("Mise invalide ou fonds insuffisants."))
    if uid in bj_games: return await ctx.send(embed=err("Tu as déjà une partie en cours !"))
    add_coins(uid, -mise)
    deck = new_deck(); player = [deck.pop(), deck.pop()]; dealer = [deck.pop(), deck.pop()]
    bj_games[uid] = {"deck": deck, "player": player, "dealer": dealer}
    await ctx.send(embed=discord.Embed(title="🃏 Blackjack",
        description=f"**Croupier :** {hand_str(dealer, hide=True)} (?)\n"
                    f"**Toi :** {hand_str(player)} ({hand_total(player)})\nMise : **{mise} 🪙**",
        color=discord.Color.dark_green()), view=BlackjackView(uid, mise))

POKER_RANKS = {"A":14,"K":13,"Q":12,"J":11,"10":10,"9":9,"8":8,"7":7,"6":6,"5":5,"4":4,"3":3,"2":2}

def poker_hand_rank(hand):
    values = sorted([POKER_RANKS[c[:-1]] for c in hand], reverse=True)
    suits  = [c[-1] for c in hand]; counts = {}
    for v in values: counts[v] = counts.get(v, 0) + 1
    freq = sorted(counts.values(), reverse=True)
    flush = len(set(suits)) == 1; strt = values[0] - values[-1] == 4 and len(set(values)) == 5
    if flush and strt:   return "🏆 Quinte Flush !",  15
    if freq[0] == 4:     return "🎯 Carré !",          8
    if freq[:2]==[3,2]:  return "🏠 Full House !",     4
    if flush:            return "♠ Couleur !",         3
    if strt:             return "📈 Suite !",           2.5
    if freq[0] == 3:     return "3️⃣ Brelan !",          2
    if freq[:2]==[2,2]:  return "2️⃣ Double paire",      1.5
    if freq[0] == 2:     return "1️⃣ Paire",             1.2
    return "❌ Carte haute", 0

@bot.command()
async def poker(ctx, mise: int = 100):
    uid = str(ctx.author.id); u = get_user(uid)
    if mise <= 0 or u["coins"] < mise: return await ctx.send(embed=err("Mise invalide ou fonds insuffisants."))
    add_coins(uid, -mise); deck = new_deck(); hand = [deck.pop() for _ in range(5)]
    name, mult = poker_hand_rank(hand); gain = int(mise * mult) if mult > 0 else 0; net = gain - mise
    add_coins(uid, gain); u2 = get_user(uid)
    await ctx.send(embed=discord.Embed(title="♠ Poker — 5 Cartes",
        description=f"**Ta main :** {' '.join(hand)}\n\n**{name}** (x{mult})\n"
                    f"{'Gain net' if net>=0 else 'Perte'} : **{abs(net)} 🪙** | Solde : **{u2['coins']} 🪙**",
        color=discord.Color.green() if net >= 0 else discord.Color.red()))

ROUE = [
    ("💀 Banqueroute !", -1.0, 5), ("😢 Perdu x0.5", -0.5, 15),
    ("😐 Mise rendue",   0.0, 20), ("🙂 x1.5",        0.5, 25),
    ("😊 x2",            1.0, 20), ("🎉 x3",           2.0, 10),
    ("🌟 x5",            4.0,  4), ("💎 x10 JACKPOT",  9.0,  1),
]

@bot.command()
async def roue(ctx, mise: int = 100):
    uid = str(ctx.author.id); u = get_user(uid)
    if mise <= 0 or u["coins"] < mise: return await ctx.send(embed=err("Mise invalide ou fonds insuffisants."))
    add_coins(uid, -mise)
    population = [s for s in ROUE for _ in range(s[2])]
    label, mult, _ = random.choice(population); net = int(mise * mult)
    add_coins(uid, mise + net); u2 = get_user(uid)
    await ctx.send(embed=discord.Embed(title="🎡 Roue de la Fortune",
        description=f"La roue s'arrête sur **{label}**\n\n"
                    f"Mise : **{mise} 🪙** | {'Gain net' if net>=0 else 'Perte'} : **{abs(net)} 🪙**\n"
                    f"Solde : **{u2['coins']} 🪙**",
        color=discord.Color.gold() if net >= 0 else discord.Color.red()))

# ═══════════════════════════════════════════════════════
#  GIVEAWAY
# ═══════════════════════════════════════════════════════
giveaway_cache = {}

class GiveawayView(discord.ui.View):
    def __init__(self, giveaway_id: str = "0"):
        super().__init__(timeout=None)
        self.giveaway_id = giveaway_id

    @discord.ui.button(label="🎉 Participer", style=discord.ButtonStyle.green, custom_id="giveaway_join")
    async def participer(self, interaction: discord.Interaction, button: discord.ui.Button):
        gid = self.giveaway_id
        if gid not in giveaway_cache:
            return await interaction.response.send_message("❌ Giveaway introuvable.", ephemeral=True)
        uid = str(interaction.user.id)
        if uid in giveaway_cache[gid]["participants"]:
            giveaway_cache[gid]["participants"].remove(uid)
            await interaction.response.send_message("❌ Tu t'es retiré du giveaway.", ephemeral=True)
        else:
            giveaway_cache[gid]["participants"].append(uid)
            nb = len(giveaway_cache[gid]["participants"])
            await interaction.response.send_message(f"✅ Tu participes ! ({nb} participant(s))", ephemeral=True)

@bot.command()
@commands.has_permissions(administrator=True)
async def giveaway(ctx, duree: str, gagnants: int, *, lot: str):
    unites = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    try:
        unite = duree[-1].lower(); valeur = int(duree[:-1]); secondes = valeur * unites.get(unite, 60)
    except:
        return await ctx.send(embed=err("Format invalide. Exemples : `30s`, `10m`, `2h`, `1d`"))
    fin = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=secondes)
    gid = str(ctx.message.id)
    giveaway_cache[gid] = {"lot": lot, "gagnants": gagnants, "participants": [], "fin": fin.isoformat(), "channel_id": ctx.channel.id}
    e = discord.Embed(title="🎉 GIVEAWAY 🎉", color=discord.Color.gold())
    e.add_field(name="🎁 Lot",          value=lot)
    e.add_field(name="🏆 Gagnants",     value=str(gagnants))
    e.add_field(name="⏰ Fin dans",      value=duree)
    e.add_field(name="👤 Organisé par", value=ctx.author.mention)
    e.set_footer(text="Clique sur 🎉 pour participer !")
    view = GiveawayView(gid); msg = await ctx.send(embed=e, view=view)
    giveaway_cache[gid]["message_id"] = msg.id
    await asyncio.sleep(secondes)
    data = giveaway_cache.get(gid)
    if not data: return
    participants = data["participants"]
    if not participants:
        await ctx.send(f"😢 Personne n'a participé au giveaway **{lot}** !"); return
    nb_gagnants  = min(gagnants, len(participants))
    gagnants_ids = random.sample(participants, nb_gagnants)
    mentions     = " ".join(f"<@{uid}>" for uid in gagnants_ids)
    e2 = discord.Embed(title="🎊 Giveaway Terminé !",
        description=f"**Lot :** {lot}\n\n🏆 **Gagnant(s) :** {mentions}",
        color=discord.Color.green())
    e2.set_footer(text=f"{len(participants)} participant(s) au total")
    await ctx.send(embed=e2); giveaway_cache.pop(gid, None)

@bot.command()
@commands.has_permissions(administrator=True)
async def greroll(ctx, message_id: str):
    data = giveaway_cache.get(message_id)
    if not data or not data["participants"]:
        return await ctx.send(embed=err("Giveaway introuvable ou aucun participant."))
    nb = min(data["gagnants"], len(data["participants"]))
    gagnants = random.sample(data["participants"], nb)
    mentions = " ".join(f"<@{uid}>" for uid in gagnants)
    await ctx.send(embed=discord.Embed(title="🔁 Reroll !",
        description=f"Nouveaux gagnants : {mentions}", color=discord.Color.gold()))

# ═══════════════════════════════════════════════════════
#  BLACKLIST / WHITELIST
# ═══════════════════════════════════════════════════════
@bot.command()
@commands.has_permissions(administrator=True)
async def blacklist(ctx, action: str, commande: str, membre: discord.Member):
    bl = load_blacklist(); uid = str(membre.id); bl.setdefault(commande, [])
    if action == "add":
        if uid in bl[commande]: return await ctx.send(embed=err(f"{membre.mention} déjà blacklisté."))
        bl[commande].append(uid); save_blacklist(bl)
        await ctx.send(embed=ok(f"{membre.mention} ajouté à la blacklist de `+{commande}`."))
    elif action == "remove":
        if uid not in bl[commande]: return await ctx.send(embed=err(f"{membre.mention} n'est pas blacklisté."))
        bl[commande].remove(uid); save_blacklist(bl)
        await ctx.send(embed=ok(f"{membre.mention} retiré de la blacklist de `+{commande}`."))
    elif action == "list":
        liste = bl.get(commande, [])
        if not liste: return await ctx.send(embed=discord.Embed(description="Aucun membre blacklisté.", color=discord.Color.greyple()))
        membres = [ctx.guild.get_member(int(u)).mention if ctx.guild.get_member(int(u)) else f"ID:{u}" for u in liste]
        await ctx.send(embed=discord.Embed(title=f"🚫 Blacklist — +{commande}", description="\n".join(membres), color=discord.Color.red()))
    else:
        await ctx.send(embed=err("Action invalide. Utilise `add`, `remove` ou `list`."))

@bot.command()
@commands.has_permissions(administrator=True)
async def whitelist(ctx, action: str, commande: str, membre: discord.Member):
    wl = load_whitelist(); uid = str(membre.id); wl.setdefault(commande, [])
    if action == "add":
        if uid in wl[commande]: return await ctx.send(embed=err(f"{membre.mention} déjà whitelisté."))
        wl[commande].append(uid); save_whitelist(wl)
        await ctx.send(embed=ok(f"{membre.mention} ajouté à la whitelist de `+{commande}`."))
    elif action == "remove":
        if uid not in wl[commande]: return await ctx.send(embed=err(f"{membre.mention} n'est pas whitelisté."))
        wl[commande].remove(uid); save_whitelist(wl)
        await ctx.send(embed=ok(f"{membre.mention} retiré de la whitelist de `+{commande}`."))
    elif action == "list":
        liste = wl.get(commande, [])
        if not liste: return await ctx.send(embed=discord.Embed(description="Aucun membre whitelisté.", color=discord.Color.greyple()))
        membres = [ctx.guild.get_member(int(u)).mention if ctx.guild.get_member(int(u)) else f"ID:{u}" for u in liste]
        await ctx.send(embed=discord.Embed(title=f"✅ Whitelist — +{commande}", description="\n".join(membres), color=discord.Color.green()))
    else:
        await ctx.send(embed=err("Action invalide. Utilise `add`, `remove` ou `list`."))

# ═══════════════════════════════════════════════════════
#  BACKUP
# ═══════════════════════════════════════════════════════
@bot.command()
@commands.has_permissions(administrator=True)
async def backup(ctx, action: str = "help"):
    action = action.lower()
    if action == "create":
        await ctx.send(embed=discord.Embed(description="⏳ Sauvegarde en cours...", color=discord.Color.yellow()))
        g = ctx.guild
        data = {"nom": g.name, "description": g.description or "", "date": str(datetime.datetime.utcnow()), "roles": [], "categories": [], "salons": []}
        for role in g.roles:
            if role.name == "@everyone": continue
            data["roles"].append({"nom": role.name, "couleur": role.color.value, "permissions": role.permissions.value, "mentionable": role.mentionable, "hoist": role.hoist, "position": role.position})
        for cat in g.categories:
            data["categories"].append({"nom": cat.name, "position": cat.position})
        for ch in g.channels:
            if isinstance(ch, discord.CategoryChannel): continue
            salon = {"nom": ch.name, "type": str(ch.type), "position": ch.position, "categorie": ch.category.name if ch.category else None}
            if isinstance(ch, discord.TextChannel):
                salon["sujet"] = ch.topic or ""; salon["slowmode"] = ch.slowmode_delay; salon["nsfw"] = ch.is_nsfw()
            data["salons"].append(salon)
        _save("backup.json", data)
        e = discord.Embed(title="✅ Backup créée !",
            description=f"**Serveur :** {g.name}\n**Rôles :** {len(data['roles'])}\n"
                        f"**Catégories :** {len(data['categories'])}\n**Salons :** {len(data['salons'])}\n\n"
                        f"Utilise `+backup load` pour restaurer.",
            color=discord.Color.green())
        await ctx.send(embed=e)
    elif action == "load":
        if not os.path.exists("backup.json"):
            return await ctx.send(embed=err("Aucune backup trouvée."))
        data = _load("backup.json"); g = ctx.guild; erreurs = []
        msg = await ctx.send(embed=discord.Embed(description="⏳ Restauration en cours...", color=discord.Color.yellow()))
        roles_existants = {r.name: r for r in g.roles}
        for role_data in sorted(data.get("roles", []), key=lambda x: x["position"]):
            try:
                if role_data["nom"] not in roles_existants:
                    await g.create_role(name=role_data["nom"], color=discord.Color(role_data["couleur"]),
                        permissions=discord.Permissions(role_data["permissions"]),
                        mentionable=role_data["mentionable"], hoist=role_data["hoist"])
                    await asyncio.sleep(0.5)
            except Exception as ex: erreurs.append(f"Rôle `{role_data['nom']}` : {ex}")
        cats_existantes = {c.name: c for c in g.categories}; cats_créées = {}
        for cat_data in sorted(data.get("categories", []), key=lambda x: x["position"]):
            try:
                if cat_data["nom"] not in cats_existantes:
                    cat = await g.create_category(cat_data["nom"]); cats_créées[cat_data["nom"]] = cat; await asyncio.sleep(0.5)
                else: cats_créées[cat_data["nom"]] = cats_existantes[cat_data["nom"]]
            except Exception as ex: erreurs.append(f"Catégorie `{cat_data['nom']}` : {ex}")
        salons_existants = {c.name: c for c in g.channels}
        for salon_data in sorted(data.get("salons", []), key=lambda x: x["position"]):
            try:
                if salon_data["nom"] in salons_existants: continue
                cat = cats_créées.get(salon_data.get("categorie"))
                if salon_data["type"] == "text":
                    await g.create_text_channel(salon_data["nom"], category=cat, topic=salon_data.get("sujet", ""),
                        slowmode_delay=salon_data.get("slowmode", 0), nsfw=salon_data.get("nsfw", False))
                elif salon_data["type"] == "voice":
                    await g.create_voice_channel(salon_data["nom"], category=cat)
                await asyncio.sleep(0.5)
            except Exception as ex: erreurs.append(f"Salon `{salon_data['nom']}` : {ex}")
        desc = f"✅ Restauration terminée !\n\nRôles : {len(data.get('roles',[]))}\nCatégories : {len(data.get('categories',[]))}\nSalons : {len(data.get('salons',[]))}"
        if erreurs: desc += f"\n\n⚠️ Erreurs ({len(erreurs)}) :\n" + "\n".join(erreurs[:5])
        await msg.edit(embed=discord.Embed(title="✅ Backup restaurée !", description=desc,
            color=discord.Color.green() if not erreurs else discord.Color.orange()))
    elif action == "info":
        if not os.path.exists("backup.json"): return await ctx.send(embed=err("Aucune backup trouvée."))
        data = _load("backup.json")
        e = discord.Embed(title="📦 Info Backup", color=discord.Color.blurple())
        e.add_field(name="Serveur",    value=data.get("nom", "?"))
        e.add_field(name="Date",       value=data.get("date", "?")[:10])
        e.add_field(name="Rôles",      value=str(len(data.get("roles", []))))
        e.add_field(name="Catégories", value=str(len(data.get("categories", []))))
        e.add_field(name="Salons",     value=str(len(data.get("salons", []))))
        await ctx.send(embed=e)
    else:
        e = discord.Embed(title="📦 Backup — Aide", color=discord.Color.blurple())
        e.add_field(name="`+backup create`", value="Sauvegarder la structure", inline=False)
        e.add_field(name="`+backup load`",   value="Restaurer la structure",   inline=False)
        e.add_field(name="`+backup info`",   value="Voir les infos",           inline=False)
        await ctx.send(embed=e)

# ═══════════════════════════════════════════════════════
#  ANTI-RAID
# ═══════════════════════════════════════════════════════
@bot.group(name="antiraid", invoke_without_command=True)
@commands.has_permissions(administrator=True)
async def antiraid(ctx):
    cfg = get_antiraid_config(str(ctx.guild.id))
    e   = discord.Embed(title="🛡️ Anti-Raid — Config", color=discord.Color.blurple())
    e.add_field(name="Statut",     value="✅ Activé" if cfg["enabled"] else "❌ Désactivé")
    e.add_field(name="Action",     value=cfg["action"].upper())
    e.add_field(name="Seuil",      value=f"{cfg['seuil']} joins")
    e.add_field(name="Intervalle", value=f"{cfg['intervalle']} secondes")
    e.add_field(name="Anti-Bot",   value="✅" if cfg["anti_bot"] else "❌")
    e.add_field(name="Lockdown",   value="✅ Actif" if cfg["lockdown"] else "❌ Inactif")
    e.set_footer(text="Utilise +antiraid help pour voir les commandes")
    await ctx.send(embed=e)

@antiraid.command(name="help")
@commands.has_permissions(administrator=True)
async def antiraid_help(ctx):
    e = discord.Embed(title="🛡️ Anti-Raid — Aide", color=discord.Color.blurple())
    e.add_field(name="+antiraid on/off",              value="Activer/désactiver", inline=False)
    e.add_field(name="+antiraid action kick/ban",     value="Action sur les raiders", inline=False)
    e.add_field(name="+antiraid seuil [nombre]",      value="Nb de joins pour déclencher (défaut: 5)", inline=False)
    e.add_field(name="+antiraid intervalle [sec]",    value="Intervalle de détection (défaut: 10s)", inline=False)
    e.add_field(name="+antiraid antibot on/off",      value="Kick automatique des bots", inline=False)
    e.add_field(name="+antiraid lockdown on/off",     value="Verrouiller tous les salons", inline=False)
    e.add_field(name="+antiraid whitelist @membre",   value="Exempter un membre", inline=False)
    await ctx.send(embed=e)

@antiraid.command(name="on")
@commands.has_permissions(administrator=True)
async def antiraid_on(ctx):
    data = load_antiraid(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_antiraid_config(gid))["enabled"] = True; save_antiraid(data)
    await ctx.send(embed=ok("✅ Anti-raid **activé** !"))

@antiraid.command(name="off")
@commands.has_permissions(administrator=True)
async def antiraid_off(ctx):
    data = load_antiraid(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_antiraid_config(gid))["enabled"] = False; save_antiraid(data)
    await ctx.send(embed=ok("❌ Anti-raid **désactivé**."))

@antiraid.command(name="action")
@commands.has_permissions(administrator=True)
async def antiraid_action(ctx, action: str):
    if action.lower() not in ["kick", "ban"]: return await ctx.send(embed=err("Utilise `kick` ou `ban`."))
    data = load_antiraid(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_antiraid_config(gid))["action"] = action.lower(); save_antiraid(data)
    await ctx.send(embed=ok(f"Action définie sur **{action.upper()}**."))

@antiraid.command(name="seuil")
@commands.has_permissions(administrator=True)
async def antiraid_seuil(ctx, nombre: int):
    if nombre < 2: return await ctx.send(embed=err("Seuil minimum : 2."))
    data = load_antiraid(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_antiraid_config(gid))["seuil"] = nombre; save_antiraid(data)
    await ctx.send(embed=ok(f"Seuil défini sur **{nombre} joins**."))

@antiraid.command(name="intervalle")
@commands.has_permissions(administrator=True)
async def antiraid_intervalle(ctx, secondes: int):
    if secondes < 3: return await ctx.send(embed=err("Intervalle minimum : 3 secondes."))
    data = load_antiraid(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_antiraid_config(gid))["intervalle"] = secondes; save_antiraid(data)
    await ctx.send(embed=ok(f"Intervalle défini sur **{secondes} secondes**."))

@antiraid.command(name="antibot")
@commands.has_permissions(administrator=True)
async def antiraid_antibot(ctx, etat: str):
    data = load_antiraid(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_antiraid_config(gid))["anti_bot"] = etat.lower() == "on"; save_antiraid(data)
    await ctx.send(embed=ok(f"Anti-bot **{'activé' if etat.lower() == 'on' else 'désactivé'}**."))

@antiraid.command(name="lockdown")
@commands.has_permissions(administrator=True)
async def antiraid_lockdown(ctx, etat: str):
    activer = etat.lower() == "on"
    msg = await ctx.send(embed=discord.Embed(description=f"⏳ {'Verrouillage' if activer else 'Déverrouillage'} en cours...", color=discord.Color.yellow()))
    for channel in ctx.guild.text_channels:
        try:
            ow = channel.overwrites_for(ctx.guild.default_role)
            ow.send_messages = False if activer else None
            await channel.set_permissions(ctx.guild.default_role, overwrite=ow)
            await asyncio.sleep(0.3)
        except: pass
    data = load_antiraid(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_antiraid_config(gid))["lockdown"] = activer; save_antiraid(data)
    await msg.edit(embed=discord.Embed(description=f"{'🔒 Serveur verrouillé !' if activer else '🔓 Serveur déverrouillé !'}", color=discord.Color.red() if activer else discord.Color.green()))
    await send_log(ctx.guild, log_embed("🔒 Lockdown" if activer else "🔓 Lockdown levé",
        discord.Color.red() if activer else discord.Color.green(), par=str(ctx.author)), "antiraid")

@antiraid.command(name="whitelist")
@commands.has_permissions(administrator=True)
async def antiraid_whitelist(ctx, membre: discord.Member):
    wl = load_whitelist(); uid = str(membre.id); wl.setdefault("antiraid", [])
    if uid in wl["antiraid"]:
        wl["antiraid"].remove(uid); save_whitelist(wl)
        await ctx.send(embed=ok(f"{membre.mention} retiré de la whitelist anti-raid."))
    else:
        wl["antiraid"].append(uid); save_whitelist(wl)
        await ctx.send(embed=ok(f"{membre.mention} ajouté à la whitelist anti-raid."))

# ═══════════════════════════════════════════════════════
#  AUTOMOD
# ═══════════════════════════════════════════════════════
@bot.group(name="automod", invoke_without_command=True)
@commands.has_permissions(administrator=True)
async def automod(ctx):
    cfg = get_automod(str(ctx.guild.id))
    e   = discord.Embed(title="🤖 AutoMod — Config", color=discord.Color.blurple())
    e.add_field(name="Statut",          value="✅ Activé" if cfg["enabled"] else "❌ Désactivé")
    e.add_field(name="Anti-Liens",      value="✅" if cfg["anti_liens"] else "❌")
    e.add_field(name="Action",          value=cfg["action"].upper())
    e.add_field(name="Durée mute",      value=f"{cfg['mute_duree']} min")
    e.add_field(name="Mots interdits",  value=str(len(cfg["mots_interdits"])))
    e.add_field(name="Liens autorisés", value=str(len(cfg["liens_autorises"])))
    e.set_footer(text="Utilise +automod help pour voir les commandes")
    await ctx.send(embed=e)

@automod.command(name="help")
async def automod_help(ctx):
    e = discord.Embed(title="🤖 AutoMod — Aide", color=discord.Color.blurple())
    e.add_field(name="+automod on/off",                    value="Activer/désactiver", inline=False)
    e.add_field(name="+automod antiliens on/off",          value="Bloquer les liens", inline=False)
    e.add_field(name="+automod autoriser [domaine]",       value="Autoriser un domaine", inline=False)
    e.add_field(name="+automod retirer_autorisation [dom]",value="Retirer un domaine autorisé", inline=False)
    e.add_field(name="+automod addmot [mot]",              value="Ajouter un mot interdit", inline=False)
    e.add_field(name="+automod delmot [mot]",              value="Retirer un mot interdit", inline=False)
    e.add_field(name="+automod listmots",                  value="Voir les mots interdits", inline=False)
    e.add_field(name="+automod action delete/warn/mute",   value="Action en cas d'infraction", inline=False)
    e.add_field(name="+automod mutedur [minutes]",         value="Durée du mute automatique", inline=False)
    await ctx.send(embed=e)

@automod.command(name="on")
@commands.has_permissions(administrator=True)
async def automod_on(ctx):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))["enabled"] = True; save_automod(data)
    await ctx.send(embed=ok("✅ AutoMod **activé** !"))

@automod.command(name="off")
@commands.has_permissions(administrator=True)
async def automod_off(ctx):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))["enabled"] = False; save_automod(data)
    await ctx.send(embed=ok("❌ AutoMod **désactivé**."))

@automod.command(name="antiliens")
@commands.has_permissions(administrator=True)
async def automod_antiliens(ctx, etat: str):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))["anti_liens"] = etat.lower() == "on"; save_automod(data)
    await ctx.send(embed=ok(f"Anti-liens **{'activé' if etat.lower() == 'on' else 'désactivé'}**."))

@automod.command(name="autoriser")
@commands.has_permissions(administrator=True)
async def automod_autoriser(ctx, domaine: str):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))
    if domaine not in data[gid]["liens_autorises"]:
        data[gid]["liens_autorises"].append(domaine); save_automod(data)
    await ctx.send(embed=ok(f"**{domaine}** ajouté aux liens autorisés."))

@automod.command(name="retirer_autorisation")
@commands.has_permissions(administrator=True)
async def automod_retirer(ctx, domaine: str):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))
    if domaine in data[gid]["liens_autorises"]:
        data[gid]["liens_autorises"].remove(domaine); save_automod(data)
    await ctx.send(embed=ok(f"**{domaine}** retiré des liens autorisés."))

@automod.command(name="addmot")
@commands.has_permissions(administrator=True)
async def automod_addmot(ctx, *, mot: str):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))
    if mot.lower() not in data[gid]["mots_interdits"]:
        data[gid]["mots_interdits"].append(mot.lower()); save_automod(data)
    await ctx.send(embed=ok(f"Mot `{mot}` ajouté."))

@automod.command(name="delmot")
@commands.has_permissions(administrator=True)
async def automod_delmot(ctx, *, mot: str):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))
    if mot.lower() in data[gid]["mots_interdits"]:
        data[gid]["mots_interdits"].remove(mot.lower()); save_automod(data)
    await ctx.send(embed=ok(f"Mot `{mot}` retiré."))

@automod.command(name="listmots")
@commands.has_permissions(administrator=True)
async def automod_listmots(ctx):
    mots = get_automod(str(ctx.guild.id))["mots_interdits"]
    if not mots: return await ctx.send(embed=discord.Embed(description="Aucun mot interdit.", color=discord.Color.greyple()))
    await ctx.send(embed=discord.Embed(title="🚫 Mots interdits", description="\n".join(f"`{m}`" for m in mots), color=discord.Color.red()))

@automod.command(name="action")
@commands.has_permissions(administrator=True)
async def automod_action(ctx, action: str):
    if action.lower() not in ["delete", "warn", "mute"]:
        return await ctx.send(embed=err("Choisis `delete`, `warn` ou `mute`."))
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))["action"] = action.lower(); save_automod(data)
    await ctx.send(embed=ok(f"Action définie sur **{action.upper()}**."))

@automod.command(name="mutedur")
@commands.has_permissions(administrator=True)
async def automod_mutedur(ctx, minutes: int):
    data = load_automod(); gid = str(ctx.guild.id)
    data.setdefault(gid, get_automod(gid))["mute_duree"] = minutes; save_automod(data)
    await ctx.send(embed=ok(f"Durée du mute automatique : **{minutes} min**."))

# ═══════════════════════════════════════════════════════
#  HELP
# ═══════════════════════════════════════════════════════
HELP_CATEGORIES = {
    "🔨 Modération": [
        ("+kick @membre [raison]",            "Expulser un membre"),
        ("+ban @membre [raison]",              "Bannir un membre"),
        ("+unban ID",                          "Débannir un utilisateur"),
        ("+mute @membre [minutes] [raison]",   "Mettre en timeout"),
        ("+tempmute @membre [durée] [raison]", "Mute temporaire (ex: 10m, 2h)"),
        ("+unmute @membre",                    "Retirer le timeout"),
        ("+warn @membre [raison]",             "Avertir un membre"),
        ("+warns @membre",                     "Voir les warns"),
        ("+clearwarns @membre",                "Effacer les warns"),
        ("+clear [nombre]",                    "Supprimer des messages"),
        ("+lock [#salon]",                     "Verrouiller un salon"),
        ("+unlock [#salon]",                   "Déverrouiller un salon"),
        ("+renew [#salon]",                    "Renouveler un salon"),
        ("+addrole @membre @role",             "Ajouter un rôle"),
        ("+removerole @membre @role",          "Retirer un rôle"),
    ],
    "🎫 Tickets": [
        ("+ticket_setup [nom]",               "Envoyer un panneau de tickets (défaut: default)"),
        ("+ticket_newsetup [nom]",             "Créer un nouveau setup de tickets"),
        ("+ticket_delsetup [nom]",             "Supprimer un setup"),
        ("+ticket_listsetup",                  "Voir tous les setups"),
        ("+ticket_addcat [setup] [emoji] [label]", "Ajouter une catégorie à un setup"),
        ("+ticket_delcat [setup] [label]",     "Supprimer une catégorie d'un setup"),
        ("+ticket_listcat [setup]",            "Voir les catégories d'un setup"),
    ],
    "💡 Suggestions": [
        ("+suggest_setup #salon", "Configurer le système de suggestions"),
    ],
    "👋 Bienvenue": [
        ("+setwelcome #salon message", "Configurer le message ({membre} {serveur} {count} {inviteur})"),
        ("+welcometest",               "Tester le message de bienvenue"),
        ("+invitations [@membre]",     "Voir les invitations d'un membre"),
        ("+topinvitations",            "Top inviteurs du serveur"),
    ],
    "ℹ️ Infos": [
        ("+userinfo [@membre]", "Infos sur un membre"),
        ("+serverinfo",         "Infos sur le serveur"),
        ("+ping",               "Latence du bot"),
        ("+snipe",              "Voir le dernier message supprimé"),
        ("+avatar [@membre]",   "Voir l'avatar d'un membre"),
        ("+statsbot",           "Stats du bot"),
    ],
    "🎖️ Hiérarchie": [
        ("+hierarchy_setup ID1,ID2,...", "Configurer la hiérarchie"),
        ("+rank @membre [fois]",         "Promouvoir un membre"),
        ("+derank @membre [fois]",       "Rétrograder un membre"),
        ("+setrank @membre @role",       "Définir le rang exact"),
        ("+profil [@membre]",            "Voir le profil et le rang"),
        ("+hierarchie",                  "Voir tous les rangs"),
    ],
    "💰 Économie": [
        ("+solde [@membre]",          "Voir son solde"),
        ("+daily",                    "Réclamer 200 🪙 journaliers"),
        ("+donner @membre montant",   "Envoyer des coins"),
        ("+leaderboard",              "Top 10 des plus riches"),
        ("+topcoins",                 "Top 10 casino détaillé"),
        ("+addcoins @membre montant", "Donner/retirer des coins (admin)"),
    ],
    "🎮 Mini-jeux": [
        ("+pfc [mise]",               "Pierre-Feuille-Ciseaux"),
        ("+de [mise] [nombre]",       "Lancer un dé"),
        ("+8ball [question]",         "Boule magique"),
        ("+coinflip [mise]",          "Pile ou face"),
        ("+ship @membre1 [@membre2]", "Compatibilité amoureuse"),
        ("+gay [@membre]",            "Gay-mètre aléatoire"),
        ("+bisou @membre",            "Envoyer un bisou animé 💋"),
    ],
    "🎰 Casino": [
        ("+slots [mise]",                         "Machine à sous"),
        ("+roulette [mise] [rouge/noir/pair/...]", "Roulette"),
        ("+blackjack [mise]",                     "Blackjack interactif"),
        ("+poker [mise]",                         "Poker 5 cartes"),
        ("+roue [mise]",                          "Roue de la fortune"),
    ],
    "🎉 Giveaway": [
        ("+giveaway [durée] [gagnants] [lot]", "Lancer un giveaway"),
        ("+greroll [message_id]",              "Reroll un giveaway"),
    ],
    "📦 Backup": [
        ("+backup create", "Sauvegarder la structure du serveur"),
        ("+backup load",   "Restaurer la structure"),
        ("+backup info",   "Voir les infos de la backup"),
    ],
    "🛡️ Anti-Raid": [
        ("+antiraid",                   "Voir la config"),
        ("+antiraid on/off",            "Activer/désactiver"),
        ("+antiraid action kick/ban",   "Action sur les raiders"),
        ("+antiraid seuil [nombre]",    "Nb de joins pour déclencher"),
        ("+antiraid intervalle [sec]",  "Intervalle de détection"),
        ("+antiraid antibot on/off",    "Kick automatique des bots"),
        ("+antiraid lockdown on/off",   "Verrouiller tous les salons"),
        ("+antiraid whitelist @membre", "Exempter un membre"),
    ],
    "🤖 AutoMod": [
        ("+automod",                         "Voir la config"),
        ("+automod on/off",                  "Activer/désactiver"),
        ("+automod antiliens on/off",        "Bloquer les liens"),
        ("+automod autoriser [domaine]",     "Autoriser un domaine"),
        ("+automod addmot [mot]",            "Ajouter un mot interdit"),
        ("+automod delmot [mot]",            "Retirer un mot interdit"),
        ("+automod listmots",                "Voir les mots interdits"),
        ("+automod action delete/warn/mute", "Action en cas d'infraction"),
        ("+automod mutedur [minutes]",       "Durée du mute automatique"),
    ],
    "🚫 Blacklist / Whitelist": [
        ("+blacklist add/remove/list [cmd] @membre", "Gérer la blacklist"),
        ("+whitelist add/remove/list [cmd] @membre", "Gérer la whitelist"),
    ],
}

class HelpSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=cat, value=cat) for cat in HELP_CATEGORIES]
        super().__init__(placeholder="📂 Choisis une catégorie...", options=options)

    async def callback(self, interaction: discord.Interaction):
        cat = self.values[0]; commandes = HELP_CATEGORIES[cat]
        e = discord.Embed(title=f"Aide — {cat}", color=discord.Color.blurple())
        for cmd, desc in commandes:
            e.add_field(name=f"`{cmd}`", value=desc, inline=False)
        e.set_footer(text="[ ] = optionnel  |  Préfixe : +")
        await interaction.response.edit_message(embed=e, view=self.view)

class HelpView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)
        self.add_item(HelpSelect())

@bot.command()
async def help(ctx):
    e = discord.Embed(title="📖 Menu d'aide",
        description="Sélectionne une catégorie pour voir les commandes.\n\n" +
                    "\n".join(f"• {cat}" for cat in HELP_CATEGORIES),
        color=discord.Color.blurple())
    e.set_footer(text=f"Préfixe : {PREFIX}  |  [ ] = optionnel")
    await ctx.send(embed=e, view=HelpView())

# ═══════════════════════════════════════════════════════
#  LANCEMENT
# ═══════════════════════════════════════════════════════
bot.run(TOKEN)

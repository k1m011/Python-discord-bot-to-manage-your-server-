<<<<<<< HEAD
# 🤖 Bot Discord — Gestion complète

Un bot Discord complet en Python avec modération, économie, casino, tickets, anti-raid, automod et bien plus !

---

## ✨ Fonctionnalités

- 🔨 **Modération** — kick, ban, mute, warn, clear, lock...
- 🎫 **Tickets** — système multi-setup avec menu déroulant et catégories personnalisables
- 💡 **Suggestions** — formulaire modal avec validation admin
- 👋 **Bienvenue** — message personnalisable avec traqueur d'invitations
- 🎖️ **Hiérarchie** — système de rangs basé sur les vrais rôles Discord
- 💰 **Économie** — coins, daily, leaderboard
- 🎮 **Mini-jeux** — PFC, dé, 8ball, coinflip, ship, gay-mètre, bisou
- 🎰 **Casino** — slots, roulette, blackjack, poker, roue de la fortune
- 🎉 **Giveaway** — avec bouton de participation et reroll
- 📦 **Backup** — sauvegarde et restauration de la structure du serveur
- 🛡️ **Anti-Raid** — détection de joins massifs, anti-bot, lockdown
- 🤖 **AutoMod** — anti-liens, mots interdits, actions automatiques
- 📋 **Logs** — 8 salons de logs séparés par catégorie
- 🚫 **Blacklist / Whitelist** — par commande et par membre

---

## 🚀 Installation

### Prérequis
- Python 3.10+
- Un token de bot Discord

### Étapes

**1. Clone le repo**
```bash
git clone https://github.com/ton-pseudo/nom-du-repo.git
cd nom-du-repo
```

**2. Installe les dépendances**
```bash
pip install -r requirements.txt
```

**3. Configure le token**

Ouvre `bot.py` et remplace à la ligne 13 :
```python
TOKEN = "TON_TOKEN_ICI"
```

**4. Lance le bot**
```bash
python bot.py
```

---

## ⚙️ Configuration Discord

1. Va sur [discord.com/developers/applications](https://discord.com/developers/applications)
2. Crée une application → **Bot** → copie le token
3. Active les intents : **Server Members Intent**, **Message Content Intent**
4. Invite le bot avec les permissions **Administrateur** via **OAuth2 → URL Generator**

---

## 📋 Salons de logs

Crée ces salons dans ton serveur pour activer les logs automatiques :

| Salon | Contenu |
|-------|---------|
| `📋・logs-membres` | Arrivées, départs, pseudos, avatars |
| `💬・logs-messages` | Messages supprimés et modifiés |
| `🔨・logs-moderation` | Kicks, bans, mutes, warns, tickets |
| `🎭・logs-roles` | Rôles créés, supprimés, modifiés |
| `📢・logs-salons` | Salons créés, supprimés, renommés |
| `🔊・logs-vocal` | Joins/leaves vocaux |
| `⚙️・logs-serveur` | Renommages, invitations |
| `🛡️・logs-antiraid` | Déclenchements anti-raid |

---

## 📖 Liste des commandes

### 🔨 Modération
| Commande | Description | Permission |
|----------|-------------|------------|
| `+kick @membre [raison]` | Expulser un membre | Kick Members |
| `+ban @membre [raison]` | Bannir un membre | Ban Members |
| `+unban ID` | Débannir un utilisateur | Ban Members |
| `+mute @membre [minutes] [raison]` | Mettre en timeout | Moderate Members |
| `+tempmute @membre [durée] [raison]` | Mute temporaire (10m, 2h, 1d...) | Moderate Members |
| `+unmute @membre` | Retirer le timeout | Moderate Members |
| `+warn @membre [raison]` | Avertir un membre | Kick Members |
| `+warns @membre` | Voir les warns | Tout le monde |
| `+clearwarns @membre` | Effacer les warns | Administrator |
| `+clear [nombre]` | Supprimer des messages (max 100) | Manage Messages |
| `+lock [#salon]` | Verrouiller un salon | Manage Channels |
| `+unlock [#salon]` | Déverrouiller un salon | Manage Channels |
| `+renew [#salon]` | Renouveler un salon | Manage Channels |
| `+addrole @membre @role` | Ajouter un rôle | Manage Roles |
| `+removerole @membre @role` | Retirer un rôle | Manage Roles |

### 🎫 Tickets
| Commande | Description | Permission |
|----------|-------------|------------|
| `+ticket_setup [nom]` | Envoyer un panneau de tickets | Administrator |
| `+ticket_newsetup [nom]` | Créer un nouveau setup | Administrator |
| `+ticket_delsetup [nom]` | Supprimer un setup | Administrator |
| `+ticket_listsetup` | Voir tous les setups | Administrator |
| `+ticket_addcat [setup] [emoji] [label]` | Ajouter une catégorie | Administrator |
| `+ticket_delcat [setup] [label]` | Supprimer une catégorie | Administrator |
| `+ticket_listcat [setup]` | Voir les catégories | Administrator |

**Exemple d'utilisation :**
```
+ticket_newsetup gaming
+ticket_addcat gaming 🎮 Support Jeu
+ticket_addcat gaming 🏆 Recrutement
+ticket_setup gaming
```

### 💡 Suggestions
| Commande | Description | Permission |
|----------|-------------|------------|
| `+suggest_setup #salon` | Configurer le système de suggestions | Administrator |

Les admins peuvent **accepter** ou **refuser** les suggestions directement depuis Discord. L'auteur reçoit un DM avec le résultat.

### 👋 Bienvenue & Invitations
| Commande | Description | Permission |
|----------|-------------|------------|
| `+setwelcome #salon message` | Configurer le message de bienvenue | Administrator |
| `+welcometest` | Tester le message | Administrator |
| `+invitations [@membre]` | Voir les invitations d'un membre | Tout le monde |
| `+topinvitations` | Classement des meilleurs inviteurs | Tout le monde |

**Variables disponibles dans le message :**
- `{membre}` → mention du nouveau membre
- `{serveur}` → nom du serveur
- `{count}` → nombre de membres
- `{inviteur}` → mention de la personne qui a invité

**Exemple :**
```
+setwelcome #bienvenue 🎉 Bienvenue {membre} sur {serveur} ! Invité par {inviteur} — Nous sommes maintenant {count} !
```

### ℹ️ Infos
| Commande | Description |
|----------|-------------|
| `+userinfo [@membre]` | Infos détaillées sur un membre |
| `+serverinfo` | Infos sur le serveur |
| `+ping` | Latence du bot |
| `+snipe` | Voir le dernier message supprimé |
| `+avatar [@membre]` | Voir l'avatar en grand |
| `+statsbot` | Stats du bot (uptime, latence, serveurs...) |

### 🎖️ Hiérarchie
| Commande | Description | Permission |
|----------|-------------|------------|
| `+hierarchy_setup ID1,ID2,...` | Configurer avec des IDs de rôles (bas → haut) | Administrator |
| `+rank @membre [fois]` | Promouvoir un membre | Administrator |
| `+derank @membre [fois]` | Rétrograder un membre | Administrator |
| `+setrank @membre @role` | Définir le rang exact | Administrator |
| `+profil [@membre]` | Voir le profil, rang et coins | Tout le monde |
| `+hierarchie` | Voir tous les rangs du serveur | Tout le monde |

**Exemple :**
```
+hierarchy_setup 123456789,987654321,111222333
+rank @membre 2
```

### 💰 Économie
| Commande | Description | Permission |
|----------|-------------|------------|
| `+solde [@membre]` | Voir son solde | Tout le monde |
| `+daily` | Réclamer 200 🪙 par jour | Tout le monde |
| `+donner @membre montant` | Envoyer des coins | Tout le monde |
| `+leaderboard` | Top 10 des plus riches | Tout le monde |
| `+topcoins` | Top 10 casino avec détails | Tout le monde |
| `+addcoins @membre montant` | Donner/retirer des coins | Administrator |

Chaque membre commence avec **500 🪙** et peut récupérer **200 🪙** par jour.

### 🎮 Mini-jeux
| Commande | Description |
|----------|-------------|
| `+pfc [mise]` | Pierre-Feuille-Ciseaux avec mise |
| `+de [mise] [nombre]` | Lancer un dé (x5 si bon numéro) |
| `+8ball [question]` | Boule magique |
| `+coinflip [mise]` | Pile ou face |
| `+ship @membre1 [@membre2]` | Compatibilité amoureuse |
| `+gay [@membre]` | Gay-mètre aléatoire |
| `+bisou @membre` | Envoyer un bisou animé (gif anime) |

### 🎰 Casino
| Commande | Description |
|----------|-------------|
| `+slots [mise]` | Machine à sous (jackpot x50) |
| `+roulette [mise] [rouge/noir/pair/impair/0-36]` | Roulette |
| `+blackjack [mise]` | Blackjack interactif avec boutons |
| `+poker [mise]` | Poker 5 cartes |
| `+roue [mise]` | Roue de la fortune (x0 à x10) |

### 🎉 Giveaway
| Commande | Description | Permission |
|----------|-------------|------------|
| `+giveaway [durée] [gagnants] [lot]` | Lancer un giveaway | Administrator |
| `+greroll [message_id]` | Reroll les gagnants | Administrator |

**Exemple :**
```
+giveaway 10m 1 Nitro
+giveaway 1h 2 Carte PSN 20€
+giveaway 1d 1 Abonnement Premium
```

### 📦 Backup
| Commande | Description | Permission |
|----------|-------------|------------|
| `+backup create` | Sauvegarder la structure (rôles, salons, catégories) | Administrator |
| `+backup load` | Restaurer la structure | Administrator |
| `+backup info` | Infos sur la dernière backup | Administrator |

### 🛡️ Anti-Raid
| Commande | Description | Permission |
|----------|-------------|------------|
| `+antiraid` | Voir la config | Administrator |
| `+antiraid on/off` | Activer/désactiver | Administrator |
| `+antiraid action kick/ban` | Action sur les raiders | Administrator |
| `+antiraid seuil [nombre]` | Nb de joins pour déclencher (défaut: 5) | Administrator |
| `+antiraid intervalle [sec]` | Intervalle de détection (défaut: 10s) | Administrator |
| `+antiraid antibot on/off` | Kick automatique des bots | Administrator |
| `+antiraid lockdown on/off` | Verrouiller/déverrouiller tous les salons | Administrator |
| `+antiraid whitelist @membre` | Exempter un membre | Administrator |

**Setup rapide :**
```
+antiraid on
+antiraid action ban
+antiraid seuil 5
+antiraid intervalle 10
+antiraid antibot on
```

### 🤖 AutoMod
| Commande | Description | Permission |
|----------|-------------|------------|
| `+automod` | Voir la config | Administrator |
| `+automod on/off` | Activer/désactiver | Administrator |
| `+automod antiliens on/off` | Bloquer les liens | Administrator |
| `+automod autoriser [domaine]` | Autoriser un domaine (ex: youtube.com) | Administrator |
| `+automod retirer_autorisation [domaine]` | Retirer un domaine autorisé | Administrator |
| `+automod addmot [mot]` | Ajouter un mot interdit | Administrator |
| `+automod delmot [mot]` | Retirer un mot interdit | Administrator |
| `+automod listmots` | Voir tous les mots interdits | Administrator |
| `+automod action delete/warn/mute` | Action en cas d'infraction | Administrator |
| `+automod mutedur [minutes]` | Durée du mute automatique | Administrator |

### 🚫 Blacklist / Whitelist
| Commande | Description | Permission |
|----------|-------------|------------|
| `+blacklist add/remove/list [commande] @membre` | Gérer la blacklist d'une commande | Administrator |
| `+whitelist add/remove/list [commande] @membre` | Gérer la whitelist d'une commande | Administrator |

---

## 📁 Fichiers JSON générés

| Fichier | Contenu |
|---------|---------|
| `warns.json` | Avertissements des membres |
| `economy.json` | Soldes et stats économie |
| `tickets.json` | Tickets ouverts |
| `hierarchy.json` | Configuration de la hiérarchie |
| `welcome.json` | Configuration du message de bienvenue |
| `blacklist.json` | Blacklists par commande |
| `whitelist.json` | Whitelists par commande |
| `antiraid.json` | Configuration anti-raid |
| `automod.json` | Configuration automod |
| `suggestions.json` | Suggestions enregistrées |
| `suggest_config.json` | Configuration du système de suggestions |
| `invites.json` | Historique des invitations |
| `ticket_categories.json` | Setups et catégories de tickets |
| `backup.json` | Dernière backup du serveur |

---

## 🛠️ Technologies

- [Python 3.11](https://python.org)
- [discord.py 2.3+](https://discordpy.readthedocs.io)
- [aiohttp](https://docs.aiohttp.org)

---

## 📝 Licence

Ce projet est open-source, libre d'utilisation et de modification. Un crédit est apprécié mais pas obligatoire !

---

## 🤝 Contribution

Les PR et issues sont les bienvenues ! N'hésite pas à fork le projet et proposer des améliorations.
=======
# Python-discord-bot-to-manage-your-server-
A bot created by k1m011 used ai to help with, but can do everything !
>>>>>>> ca1b485e0e6126380abf9b0cb4e825f3aaa32b2e

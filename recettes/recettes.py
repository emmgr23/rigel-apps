"""Recettes (A8, Q12) : des suites de commandes nommées, lancées sur le Mac
par le câble. Les recettes livrées ne font que lire ; celles de
l'utilisateur viennent de la variable RECETTES (JSON)."""

import json
import os
import re

import rigel_pont

# Recettes livrées : lecture seule, rien n'est installé ni effacé.
LIVREES = {
    "updates": [
        "softwareupdate --list 2>&1 | tail -n 20",
        "command -v brew >/dev/null && brew outdated --verbose 2>&1 | head -n 40 || echo 'Homebrew not installed'",
    ],
    "backup": [
        "tmutil status 2>&1 | head -n 20",
        "tmutil latestbackup 2>&1 | tail -n 1",
    ],
    "network": [
        "networksetup -listallhardwareports 2>&1 | head -n 30",
        "ping -c 3 -t 5 1.1.1.1 2>&1 | tail -n 2",
        "scutil --dns 2>&1 | grep -m 3 nameserver",
    ],
    "disk": [
        "df -h / /System/Volumes/Data 2>&1",
        "du -sh ~/Library/Caches 2>/dev/null",
    ],
}

# Nom de recette : minuscules, chiffres, tiret, souligné ; 32 caractères.
RE_NOM = re.compile(r"^[a-z0-9_-]{1,32}$")
# 20 commandes par recette, 300 s par commande (delaiMacMax du pont).
COMMANDES_MAX = 20
DELAI = 120


def toutes():
    r = dict(LIVREES)
    try:
        perso = json.loads(os.environ.get("RECETTES", "") or "{}")
    except ValueError:
        perso = {}
    if isinstance(perso, dict):
        for nom, cmds in perso.items():
            if RE_NOM.match(str(nom)) and isinstance(cmds, list) and 0 < len(cmds) <= COMMANDES_MAX \
                    and all(isinstance(c, str) and c.strip() for c in cmds):
                r[nom] = cmds
    return r


def lister():
    return [{"name": n, "commands": c, "builtin": n in LIVREES} for n, c in sorted(toutes().items())]


def lancer(name):
    r = toutes()
    if name not in r:
        raise ValueError("unknown recipe %s" % name)
    etapes = []
    for c in r[name]:
        res = rigel_pont.mac(c, delai=DELAI)
        etapes.append({"command": c, "code": res["code"], "output": res["output"][-4000:]})
        if res["code"] != 0:
            break
    ok = all(e["code"] == 0 for e in etapes) and len(etapes) == len(r[name])
    rigel_pont.journal("recipe %s %s (%d steps)" % (name, "ok" if ok else "stopped", len(etapes)),
                       "info" if ok else "warn")
    return {"name": name, "ok": ok, "steps": etapes}

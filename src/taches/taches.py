"""Tâches planifiées (A6) et maintenance du dimanche (A7, Q13).

Le service se réveille chaque minute (heure locale du boîtier, réglée par le
fuseau automatique de Rigel) et lance les tâches dont l'heure est venue. Le
dernier résultat de chaque tâche est gardé dans ETAT, lu par l'écran."""

import json
import os
import re
import time

import rigel_pont

ETAT = os.environ.get("RIGEL_TACHES_ETAT", "/var/lib/rigel/apps/taches.json")
RE_HEURE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
RE_NOM = re.compile(r"^[A-Za-z0-9 _-]{1,32}$")
# 32 tâches au plus ; 300 s par commande (delaiMacMax du pont).
TACHES_MAX = 32
DELAI = 300

MAINTENANCE = {
    "name": "sunday-maintenance",
    "time": "04:00",
    "days": [6],
    "command": "softwareupdate --list 2>&1 | tail -n 20; "
               "command -v brew >/dev/null && (brew update >/dev/null 2>&1; brew outdated) || true",
}


def lire_taches(env=None):
    env = os.environ if env is None else env
    try:
        brutes = json.loads(env.get("TACHES", "") or "[]")
    except ValueError:
        brutes = []
    taches = []
    if isinstance(brutes, list):
        for t in brutes[:TACHES_MAX]:
            if not isinstance(t, dict):
                continue
            jours = t.get("days", list(range(7)))
            if (RE_NOM.match(str(t.get("name", ""))) and RE_HEURE.match(str(t.get("time", "")))
                    and isinstance(t.get("command"), str) and t["command"].strip()
                    and isinstance(jours, list) and all(isinstance(j, int) and 0 <= j <= 6 for j in jours)):
                taches.append({"name": t["name"], "time": t["time"], "days": jours, "command": t["command"]})
    if str(env.get("MAINTENANCE", "0")).strip() == "1":
        taches.append(dict(MAINTENANCE))
    return taches


def dues(taches, instant):
    """Tâches à lancer à la minute de `instant` (struct_time locale)."""
    hm = "%02d:%02d" % (instant.tm_hour, instant.tm_min)
    return [t for t in taches if t["time"] == hm and instant.tm_wday in t["days"]]


def lire_etat():
    try:
        with open(ETAT, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def noter(nom, resultat):
    e = lire_etat()
    e[nom] = resultat
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    tmp = ETAT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(e, f)
    os.replace(tmp, ETAT)


def executer(t):
    debut = time.time()
    try:
        r = rigel_pont.mac(t["command"], delai=DELAI)
        res = {"at": int(debut), "code": r["code"], "output": r["output"][-2000:]}
    except rigel_pont.PontErreur as e:
        res = {"at": int(debut), "code": -1, "output": str(e)}
    noter(t["name"], res)
    rigel_pont.journal("task %s finished with code %d" % (t["name"], res["code"]),
                       "info" if res["code"] == 0 else "warn")
    return res


def boucle(dormir=time.sleep, maintenant=time.time, tours=None):
    taches = lire_taches()
    rigel_pont.journal("%d task(s) scheduled: %s" % (len(taches), ", ".join(
        "%s at %s" % (t["name"], t["time"]) for t in taches) or "none"))
    derniere = None
    n = 0
    while tours is None or n < tours:
        n += 1
        t = maintenant()
        minute = int(t // 60)
        if minute != derniere:
            derniere = minute
            for tache in dues(taches, time.localtime(t)):
                executer(tache)
        # Réveil juste après la minute suivante.
        dormir(60 - t % 60 + 0.5)

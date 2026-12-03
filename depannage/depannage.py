"""Dépannage guidé (A9, Q11) : ce qu'on regarde d'abord sur un Mac qui
rame ou qui plante. Tout est en lecture seule."""

import re
import shlex

import rigel_pont

# Une commande par mesure : une panne de l'une n'empêche pas les autres.
SANTE = {
    "macos": "sw_vers -productVersion",
    "uptime": "uptime",
    "disk": "df -h /System/Volumes/Data | tail -n 1",
    "memory_pressure": "memory_pressure -Q 2>/dev/null | tail -n 1",
    "battery": "pmset -g batt | tail -n 1",
    "thermal": "pmset -g therm 2>/dev/null | grep -i -m 2 -E 'warning|limit' || echo none",
}

# 1 à 60 minutes de journal : plus long, « log show » prend plus de 30 s.
MINUTES_MAX = 60
RE_FILTRE = re.compile(r"^[A-Za-z0-9 ._-]{0,40}$")


def _mac(cmd, delai=30):
    r = rigel_pont.mac(cmd, delai=delai)
    return r["output"].strip()


def sante():
    out = {}
    for k, c in SANTE.items():
        try:
            out[k] = _mac(c)
        except rigel_pont.PontErreur as e:
            out[k] = "error: %s" % e
    return out


def processus(tri="cpu", nombre=8):
    if tri not in ("cpu", "mem"):
        raise ValueError("sort must be cpu or mem")
    nombre = max(1, min(int(nombre), 20))
    # ps de macOS : -r trie par processeur, -m par mémoire.
    sortie = _mac("ps -Ao pid,pcpu,rss,comm %s | head -n %d" % ("-r" if tri == "cpu" else "-m", nombre + 1))
    lignes = []
    for l in sortie.splitlines()[1:]:
        c = l.split(None, 3)
        if len(c) == 4:
            try:
                lignes.append({"pid": int(c[0]), "cpu_percent": float(c[1]),
                               "memory_mb": round(int(c[2]) / 1024), "name": c[3].rsplit("/", 1)[-1]})
            except ValueError:
                continue
    return lignes


def erreurs_recentes(minutes=10, filtre=""):
    minutes = max(1, min(int(minutes), MINUTES_MAX))
    if not RE_FILTRE.match(filtre or ""):
        raise ValueError("filter: letters, digits, space, dot, dash or underscore, 40 at most")
    pred = "messageType == fault OR messageType == error"
    if filtre:
        pred = "(%s) AND (process CONTAINS[c] %s OR eventMessage CONTAINS[c] %s)" % (
            pred, '"%s"' % filtre, '"%s"' % filtre)
    cmd = "log show --style compact --last %dm --predicate %s 2>&1 | tail -n 150" % (minutes, shlex.quote(pred))
    return {"minutes": minutes, "lines": _mac(cmd, delai=90).splitlines()}


def rapports(nombre=10):
    nombre = max(1, min(int(nombre), 30))
    cmd = ("ls -t ~/Library/Logs/DiagnosticReports /Library/Logs/DiagnosticReports 2>/dev/null "
           "| grep -E '\\.(ips|crash|panic|diag)$' | head -n %d" % nombre)
    return {"reports": [l for l in _mac(cmd).splitlines() if l]}

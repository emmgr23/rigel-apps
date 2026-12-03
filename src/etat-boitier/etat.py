"""État du boîtier (A4), lu dans /proc et /sys comme l'écran de Rigel
(materiel.cpp, etat_systeme_lire)."""

import os
import socket
import time

RACINE = os.environ.get("RIGEL_RACINE_SYS", "")  # tests : faux /proc et /sys


def _lire(chemin):
    with open(RACINE + chemin, "r", encoding="utf-8") as f:
        return f.read()


def temperature():
    """Degrés Celsius de thermal_zone0 (millidegrés dans le fichier) ; None."""
    try:
        return round(int(_lire("/sys/class/thermal/thermal_zone0/temp").strip()) / 1000, 1)
    except (OSError, ValueError):
        return None


def _cpu():
    champs = _lire("/proc/stat").splitlines()[0].split()[1:]
    v = [int(x) for x in champs]
    # idle + iowait (4e et 5e champs) : temps sans travail.
    return sum(v), v[3] + (v[4] if len(v) > 4 else 0)


def processeur(attente=0.5):
    """Charge en pour cent sur `attente` secondes ; None si illisible."""
    try:
        t1, i1 = _cpu()
        time.sleep(attente)
        t2, i2 = _cpu()
    except (OSError, ValueError, IndexError):
        return None
    if t2 <= t1:
        return None
    return round(100 * (1 - (i2 - i1) / (t2 - t1)))


def memoire():
    """(utilisée, totale) en Mo ; MemTotal moins MemAvailable."""
    try:
        v = {}
        for l in _lire("/proc/meminfo").splitlines():
            k, _, reste = l.partition(":")
            v[k] = int(reste.split()[0])
        return round((v["MemTotal"] - v["MemAvailable"]) / 1024), round(v["MemTotal"] / 1024)
    except (OSError, ValueError, KeyError, IndexError):
        return None, None


def demarre_depuis():
    try:
        return int(float(_lire("/proc/uptime").split()[0]))
    except (OSError, ValueError, IndexError):
        return None


def stockage(chemin="/"):
    """(libre, total) en Go."""
    try:
        s = os.statvfs(chemin)
        return round(s.f_bavail * s.f_frsize / 1e9, 1), round(s.f_blocks * s.f_frsize / 1e9, 1)
    except OSError:
        return None, None


def adresse():
    """IPv4 de sortie (aucun paquet envoyé : connect sur UDP choisit la route)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("1.1.1.1", 53))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def duree(s):
    if s is None:
        return "-"
    j, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    return ("%dd %dh" % (j, h)) if j else ("%dh %02dm" % (h, m))


def etat():
    utilisee, totale = memoire()
    libre, total = stockage()
    return {
        "temperature_c": temperature(),
        "cpu_percent": processeur(),
        "memory_used_mb": utilisee,
        "memory_total_mb": totale,
        "storage_free_gb": libre,
        "storage_total_gb": total,
        "ip": adresse(),
        "uptime_s": demarre_depuis(),
        "load": os.getloadavg()[0] if hasattr(os, "getloadavg") else None,
    }

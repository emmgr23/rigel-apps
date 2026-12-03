"""Sauvegarde des réglages de Rigel (A14, W3).

Seuls des fichiers de réglages connus sont lus et réécrits, chacun avec sa
vérification : jamais de chemin venu du fichier restauré. Les mots de
passe, jetons, clés et certificats ne sont pas sauvegardés."""

import json
import os
import re
import time

RACINE = os.environ.get("RIGEL_RACINE_SYS", "")
VERSION = 1

# Réglages de l'écran (rigel/src/appareil/materiel.cpp, reglages_ecrire).
CLES_ECRAN = {"langue": re.compile(r"^[a-z]{2}(_[a-z]{2})?$"), "luminosite": re.compile(r"^\d{1,3}$"),
              "veille": re.compile(r"^\d{1,5}$"), "orientation": re.compile(r"^[0-3]$"),
              "theme": re.compile(r"^[0-3]$"), "economiseur": re.compile(r"^\d{1,2}$")}

FICHIERS = {
    "screen": "/var/lib/rigel/rigel.conf",
    "timezone_mode": "/etc/kvm/rigel_timezone_mode",
    "services": "/etc/kvm/rigel_services.json",
    "mac": "/etc/kvm/rigel_mac.json",
}


def _lire(cle):
    try:
        with open(RACINE + FICHIERS[cle], "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def _ecrire(cle, contenu):
    chemin = RACINE + FICHIERS[cle]
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(contenu)
    os.replace(tmp, chemin)


def exporter():
    r = {"rigel_settings": VERSION, "saved": int(time.time()), "screen": {}}
    ecran = _lire("screen") or ""
    for l in ecran.splitlines():
        k, _, v = l.partition("=")
        if k in CLES_ECRAN and CLES_ECRAN[k].match(v.strip()):
            r["screen"][k] = v.strip()
    tz = (_lire("timezone_mode") or "").strip()
    if tz in ("auto", "manual"):
        r["timezone_mode"] = tz
    try:
        s = json.loads(_lire("services") or "[]")
        r["services"] = [x for x in s if isinstance(x, str) and re.match(r"^[a-z0-9][a-z0-9_-]{0,63}$", x)]
    except ValueError:
        r["services"] = []
    try:
        m = json.loads(_lire("mac") or "{}")
        if isinstance(m.get("user"), str) and re.match(r"^[A-Za-z0-9._-]{1,64}$", m["user"]):
            r["mac_user"] = m["user"]
    except ValueError:
        pass
    return r


def restaurer(settings):
    if not isinstance(settings, dict) or settings.get("rigel_settings") != VERSION:
        raise ValueError("not a Rigel settings file (version %d expected)" % VERSION)
    faits = []
    ecran = settings.get("screen") or {}
    if isinstance(ecran, dict) and ecran:
        actuel = {}
        for l in (_lire("screen") or "").splitlines():
            k, _, v = l.partition("=")
            if k:
                actuel[k] = v
        for k, v in ecran.items():
            if k in CLES_ECRAN and isinstance(v, str) and CLES_ECRAN[k].match(v):
                actuel[k] = v
        _ecrire("screen", "".join("%s=%s\n" % kv for kv in actuel.items()))
        faits.append("screen")
    if settings.get("timezone_mode") in ("auto", "manual"):
        _ecrire("timezone_mode", settings["timezone_mode"] + "\n")
        faits.append("timezone_mode")
    s = settings.get("services")
    if isinstance(s, list):
        propres = sorted({x for x in s if isinstance(x, str) and re.match(r"^[a-z0-9][a-z0-9_-]{0,63}$", x)})
        _ecrire("services", json.dumps(propres))
        faits.append("services")
    u = settings.get("mac_user")
    if isinstance(u, str) and re.match(r"^[A-Za-z0-9._-]{1,64}$", u):
        try:
            m = json.loads(_lire("mac") or "{}")
        except ValueError:
            m = {}
        if m.get("user") != u:
            m = {"user": u}  # autre compte : l'empreinte du Mac est oubliée
        _ecrire("mac", json.dumps(m))
        faits.append("mac_user")
    return {"restored": faits, "note": "Screen settings apply after the next restart of the KVM."}

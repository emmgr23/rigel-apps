#!/usr/bin/env python3
"""Prépare les applications Rigel : vérifie chaque app.json, copie les
fichiers communs (_commun) dans chaque application, écrit le catalogue
(un dossier complet par application, le format des catalogues de Sipeed)
et une archive ZIP par application, installable depuis la page web du
boîtier (Réglages, Apps, installer depuis un fichier).

    python3 outils/empaqueter.py            # catalogue/ et dist/
"""

import json
import os
import re
import shutil
import sys
import zipfile

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMUN = os.path.join(ICI, "_commun")
# Dans le dépôt publié (03/12), les sources sont dans src/ et les
# applications prêtes à la racine : c'est la racine que la page Apps de Rigel
# lit sur GitHub (un dossier par application, app.json et main.py).
if os.path.basename(ICI) == "src":
    CATALOGUE = os.path.dirname(ICI)
    DIST = os.path.join(ICI, "dist")
else:
    CATALOGUE = os.path.join(ICI, "catalogue")
    DIST = os.path.join(ICI, "dist")

# Règles de Sipeed (server/service/apps) et de Rigel (service/rigel/applis.go).
RE_DOSSIER = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RE_APP_ID = re.compile(r"^[a-z][a-z0-9]*(?:\.[a-z][a-z0-9_]*){2,}$")
TYPES = {"ecran", "service", "outils_ia", "web"}
PERMISSIONS = {"mac_ssh", "ecran_mac", "clavier_souris", "reseau", "extension", "bluetooth", "stockage"}
IGNORES = {"_commun", "outils", "tests", "catalogue", "dist", "__pycache__"}


def chemin_propre(p):
    return bool(p) and len(p) <= 128 and not p.startswith("/") and "\\" not in p \
        and os.path.normpath(p) == p and not p.startswith("..") and p != "."


def verifier(dossier):
    """Liste des défauts de l'application ; vide si elle est bonne."""
    defauts = []
    d = os.path.join(ICI, dossier)
    try:
        with open(os.path.join(d, "app.json"), encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError) as e:
        return ["app.json: %s" % e]
    if not RE_DOSSIER.match(dossier):
        defauts.append("folder name must be lowercase kebab-case")
    if not RE_APP_ID.match(m.get("app_id", "")) or m["app_id"].rsplit(".", 1)[-1] != dossier.replace("-", "_"):
        defauts.append("app_id must end with .%s" % dossier.replace("-", "_"))
    for k in ("name", "creator", "create_time", "version"):
        if not str(m.get(k, "")).strip():
            defauts.append("missing %s" % k)
    if not os.path.isfile(os.path.join(d, "main.py")):
        defauts.append("missing main.py")
    r = m.get("rigel")
    if r is None:
        return defauts
    types = r.get("types") or []
    if not types or len(set(types)) != len(types) or not set(types) <= TYPES:
        defauts.append("rigel.types: %s" % types)
    perms = r.get("permissions") or []
    if len(set(perms)) != len(perms) or not set(perms) <= PERMISSIONS:
        defauts.append("rigel.permissions: %s" % perms)
    for typ, cle in (("service", "service"), ("outils_ia", "outils_ia"), ("web", "web")):
        v = r.get(cle, "")
        if typ in types:
            if not chemin_propre(v) or not os.path.exists(os.path.join(d, v)):
                defauts.append("rigel.%s: missing or invalid (%r)" % (cle, v))
        elif v:
            defauts.append("rigel.%s set without the %s type" % (cle, typ))
    if "outils_ia" in types and chemin_propre(r.get("outils_ia", "")):
        try:
            with open(os.path.join(d, r["outils_ia"]), encoding="utf-8") as f:
                o = json.load(f)
            if not chemin_propre(o.get("script", "")) or not os.path.isfile(os.path.join(d, o["script"])):
                defauts.append("tools script missing")
            noms = [t.get("name") for t in o.get("tools", [])]
            if not 0 < len(noms) <= 16 or len(set(noms)) != len(noms):
                defauts.append("1 to 16 distinct tools expected")
            for t in o.get("tools", []):
                if not re.match(r"^[a-z][a-z0-9_]{0,40}$", t.get("name", "")):
                    defauts.append("bad tool name %r" % t.get("name"))
                if t.get("inputSchema", {}).get("type") != "object":
                    defauts.append("tool %s: inputSchema must be an object" % t.get("name"))
                if len("app_" + dossier.replace("-", "_") + "_" + t.get("name", "")) > 64:
                    defauts.append("tool %s: full name over 64 characters" % t.get("name"))
        except (OSError, ValueError) as e:
            defauts.append("tools file: %s" % e)
    return defauts


def applications():
    return sorted(n for n in os.listdir(ICI)
                  if n not in IGNORES and not n.startswith(".") and os.path.isfile(os.path.join(ICI, n, "app.json")))


def construire(dossier, cible):
    src = os.path.join(ICI, dossier)
    dst = os.path.join(cible, dossier)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for f in ("rigel_pont.py", "rigel_ui.py"):
        shutil.copy2(os.path.join(COMMUN, f), os.path.join(dst, f))
    with open(os.path.join(src, "app.json"), encoding="utf-8") as f:
        r = json.load(f).get("rigel") or {}
    if "web" in (r.get("types") or []):
        for f in os.listdir(os.path.join(COMMUN, "web")):
            shutil.copy2(os.path.join(COMMUN, "web", f), os.path.join(dst, r["web"], f))
    return dst


def zipper(dossier_construit, zip_chemin):
    base = os.path.dirname(dossier_construit)
    with zipfile.ZipFile(zip_chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for racine, _, fichiers in os.walk(dossier_construit):
            for f in sorted(fichiers):
                p = os.path.join(racine, f)
                z.write(p, os.path.relpath(p, base))


def main():
    apps = applications()
    tous = {a: verifier(a) for a in apps}
    mauvais = {a: d for a, d in tous.items() if d}
    for a, d in mauvais.items():
        print("%s: %s" % (a, "; ".join(d)), file=sys.stderr)
    if mauvais:
        return 1
    os.makedirs(DIST, exist_ok=True)
    for a in apps:
        dst = construire(a, CATALOGUE)
        zipper(dst, os.path.join(DIST, a + ".zip"))
        print("ok  %s" % a)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Fichiers du Mac (A2) par le câble, en lecture seule.

Chaque chemin passe par shlex.quote : il n'est jamais interprété par le
shell du Mac. « ~ » au début désigne le dossier de l'utilisateur."""

import base64
import shlex

import rigel_pont

# 500 entrées par dossier, 256 Ko par fichier lu, 50 résultats de recherche.
ENTREES_MAX = 500
LECTURE_MAX = 256 * 1024
RECHERCHE_MAX = 50


def _chemin(p):
    p = (p or "~").strip()
    if len(p) > 1024 or "\x00" in p:
        raise ValueError("invalid path")
    if p == "~":
        return '"$HOME"'
    if p.startswith("~/"):
        return '"$HOME"/' + shlex.quote(p[2:])
    return shlex.quote(p)


def lister(path="~"):
    # stat -f de macOS : type (d, -, l), taille, date de modification, nom.
    # ls -A puis stat par nom : marche sous zsh (shell de macOS) comme sous
    # sh, sans motif * qui échoue dans un dossier vide sous zsh.
    cmd = ("cd %s || exit 3; ls -A | head -n %d | while IFS= read -r f; do stat -f '%%HT|%%z|%%m|%%N' \"$f\"; done "
           "2>/dev/null; pwd" % (_chemin(path), ENTREES_MAX))
    r = rigel_pont.mac(cmd, delai=20)
    lignes = r["output"].splitlines()
    if r["code"] == 3 or not lignes:
        raise ValueError("cannot open %s" % path)
    dossier = lignes[-1]
    entrees = []
    for l in lignes[:-1]:
        c = l.split("|", 3)
        if len(c) != 4:
            continue
        typ = {"Directory": "dir", "Regular File": "file", "Symbolic Link": "link"}.get(c[0], "other")
        try:
            entrees.append({"name": c[3], "type": typ, "size": int(c[1]), "modified": int(c[2])})
        except ValueError:
            continue
    entrees.sort(key=lambda e: (e["type"] != "dir", e["name"].lower()))
    return {"path": dossier, "entries": entrees}


def lire(path):
    cmd = "f=%s; [ -f \"$f\" ] || exit 3; head -c %d \"$f\" | base64; stat -f %%z \"$f\"" % (_chemin(path), LECTURE_MAX)
    r = rigel_pont.mac(cmd, delai=20)
    if r["code"] == 3:
        raise ValueError("not a file: %s" % path)
    if r["code"] != 0:
        raise ValueError("cannot read %s" % path)
    lignes = r["output"].strip().splitlines()
    taille = int(lignes[-1])
    donnees = base64.b64decode("".join(lignes[:-1]))
    try:
        texte = donnees.decode("utf-8")
    except UnicodeDecodeError:
        return {"path": path, "size": taille, "binary": True, "text": ""}
    return {"path": path, "size": taille, "binary": False, "text": texte, "truncated": taille > LECTURE_MAX}


def chercher(name, folder="~"):
    nom = (name or "").strip()
    if not nom or len(nom) > 100:
        raise ValueError("name of 1 to 100 characters expected")
    cmd = "mdfind -onlyin %s -name %s 2>/dev/null | head -n %d" % (_chemin(folder), shlex.quote(nom), RECHERCHE_MAX)
    r = rigel_pont.mac(cmd, delai=30)
    return {"name": nom, "results": [l for l in r["output"].splitlines() if l]}

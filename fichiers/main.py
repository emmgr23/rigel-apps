#!/usr/bin/env python3
"""Fichiers du Mac sur l'écran : le contenu du Bureau."""

from appbase import app

import fichiers
import rigel_ui


def _taille(o):
    for unite in ("B", "KB", "MB", "GB"):
        if o < 1000:
            return "%d %s" % (o, unite)
        o //= 1000
    return "%d TB" % o


def lignes():
    l = fichiers.lister("~/Desktop")
    return [(("/" if e["type"] == "dir" else "") + e["name"], "" if e["type"] == "dir" else _taille(e["size"]))
            for e in l["entries"] if not e["name"].startswith(".")]


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Mac desktop", lignes)


if __name__ == "__main__":
    main()

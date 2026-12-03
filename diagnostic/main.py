#!/usr/bin/env python3
"""Diagnostic sur l'écran : une ligne par vérification, point vert ou rouge."""

from appbase import app

import diag
import rigel_ui


def lignes():
    return [(v["name"], v["detail"], "ok" if v["ok"] else "ko") for v in diag.tout()]


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Diagnostic", lignes, texte_bouton="Run again")


if __name__ == "__main__":
    main()

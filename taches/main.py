#!/usr/bin/env python3
"""Tâches planifiées sur l'écran : heure, nom et dernier résultat."""

import time

from appbase import app

import rigel_ui
import taches


def lignes():
    etat = taches.lire_etat()
    out = []
    for t in taches.lire_taches():
        r = etat.get(t["name"])
        if r:
            quand = time.strftime("%d/%m %H:%M", time.localtime(r["at"]))
            out.append((t["time"] + " " + t["name"], quand, "ok" if r["code"] == 0 else "ko"))
        else:
            out.append((t["time"] + " " + t["name"], "not run yet", None))
    if not out:
        out.append(("No task yet", "web page, Apps"))
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Scheduled tasks", lignes, periode=30.0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Sauvegarde des réglages sur l'écran : ce qui serait sauvegardé."""

from appbase import app

import rigel_ui
import sauvegarde

THEMES = ("Dark", "Light", "Cyberpunk", "Neon")


def lignes():
    r = sauvegarde.exporter()
    e = r["screen"]
    out = [(k.capitalize(), THEMES[int(v)] if k == "theme" else v) for k, v in sorted(e.items())]
    out.append(("Time zone", r.get("timezone_mode", "-")))
    out.append(("Services", ", ".join(r["services"]) or "none"))
    out.append(("Mac user", r.get("mac_user", "-")))
    out.append(("Backup", "from the web page"))
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Settings backup", lignes)


if __name__ == "__main__":
    main()

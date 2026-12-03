#!/usr/bin/env python3
"""Fiche matériel du Mac sur l'écran du boîtier."""

from appbase import app

import fiche
import rigel_ui


def lignes():
    f = fiche.lire()
    out = [
        ("Model", f["model"]),
        ("Chip", f["chip"]),
        ("Cores", f["cores"]),
        ("Memory", f["memory"]),
        ("macOS", f["macos"]),
        ("Name", f["computer_name"]),
        ("Uptime", f["uptime"]),
    ]
    for v in f["volumes"]:
        out.append((v["name"], "%s of %s GB free" % (v["free_gb"], v["size_gb"])))
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Mac hardware", lignes)


if __name__ == "__main__":
    main()

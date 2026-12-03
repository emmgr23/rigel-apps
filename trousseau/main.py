#!/usr/bin/env python3
"""Trousseau sur l'écran : la dernière demande de l'IA (jamais le mot de
passe) et le rappel de son fonctionnement."""

import time

from appbase import app

import rigel_ui
import trousseau

RESULTATS = {"given": ("Given", "ok"), "denied": ("Denied", "ko"), "error": ("Error", "ko")}


def lignes():
    e = trousseau.lire_etat()
    out = []
    if e:
        res, pt = RESULTATS.get(e.get("result"), ("-", None))
        out += [("Last request", e.get("service", "")),
                ("When", time.strftime("%d/%m %H:%M", time.localtime(e.get("at", 0)))),
                ("Answer", res, pt)]
    else:
        out.append(("Last request", "none yet"))
    out += [("Each read", "asks you here"), ("No answer", "denied after 30 s")]
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Keychain", lignes, periode=5.0)


if __name__ == "__main__":
    main()

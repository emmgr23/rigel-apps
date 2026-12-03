#!/usr/bin/env python3
"""Gardien sur l'écran : ce que le service a vu à sa dernière sonde."""

import time

from appbase import app

import gardien
import rigel_ui


def lignes():
    e = gardien.lire_etat()
    if not e:
        return [("Service", "off", "ko"), ("To start it", "web page, Apps")]
    out = [
        ("Mac", "reachable" if e.get("reachable") else "unreachable", "ok" if e.get("reachable") else "ko"),
        ("Checked", time.strftime("%H:%M:%S", time.localtime(e.get("checked", 0)))),
    ]
    if e.get("boot"):
        out.append(("Started", time.strftime("%d/%m %H:%M", time.localtime(e["boot"]))))
    if e.get("battery") is not None:
        out.append(("Battery", "%d%%%s" % (e["battery"], " on power" if e.get("on_power") else ""),
                    "ok" if e.get("on_power") or e["battery"] >= 15 else "ko"))
    if e.get("error"):
        out.append(("Error", e["error"]))
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Mac watch", lignes, periode=10.0)


if __name__ == "__main__":
    main()

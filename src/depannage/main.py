#!/usr/bin/env python3
"""Dépannage sur l'écran : l'état de santé du Mac et les processus les plus
lourds."""

from appbase import app

import depannage
import rigel_ui


def lignes():
    s = depannage.sante()
    out = [("macOS", s["macos"]), ("Disk", " ".join(s["disk"].split()[3:5])),
           ("Memory", s["memory_pressure"].replace("System-wide memory free percentage:", "free")),
           ("Battery", s["battery"].split("\t")[-1] if "\t" in s["battery"] else s["battery"]),
           ("Load", s["uptime"].rsplit(":", 1)[-1].strip())]
    for p in depannage.processus("cpu", 6):
        out.append((p["name"], "%.0f%% %d MB" % (p["cpu_percent"], p["memory_mb"])))
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Troubleshoot", lignes)


if __name__ == "__main__":
    main()

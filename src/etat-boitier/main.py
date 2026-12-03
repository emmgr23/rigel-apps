#!/usr/bin/env python3
"""État du boîtier sur son écran, relu toutes les 5 s."""

from appbase import app

import etat
import rigel_ui


def _point(v, orange, rouge):
    if v is None:
        return None
    return "ko" if v >= rouge else ("attente" if v >= orange else "ok")


def lignes():
    e = etat.etat()
    t, c = e["temperature_c"], e["cpu_percent"]
    out = [
        # 70 et 85 °C : seuils choisis ici, sans mesure en charge sur le
        # boîtier pour l'instant ; à ajuster après la première mesure.
        ("Temperature", "-" if t is None else "%.1f C" % t, _point(t, 70, 85)),
        ("Processor", "-" if c is None else "%d %%" % c, _point(c, 70, 90)),
        ("Memory", "-" if e["memory_used_mb"] is None else "%d / %d MB" % (e["memory_used_mb"], e["memory_total_mb"])),
        ("Storage free", "-" if e["storage_free_gb"] is None else "%s / %s GB" % (e["storage_free_gb"], e["storage_total_gb"])),
        ("Address", e["ip"] or "offline", "ok" if e["ip"] else "ko"),
        ("Uptime", etat.duree(e["uptime_s"])),
    ]
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Device status", lignes, periode=5.0)


if __name__ == "__main__":
    main()

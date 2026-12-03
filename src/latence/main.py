#!/usr/bin/env python3
"""Testeur de latence sur l'écran."""

from appbase import app

import latence
import rigel_ui


def _texte(r):
    if not r:
        return "-"
    return "%d / %d / %d ms" % (r["min"], r["median"], r["max"])


def lignes():
    c = latence.capture()
    s = latence.cable()
    out = [("Measure", "min / median / max")]
    out.append(("Frame capture", _texte(c["capture"]), "ok" if c["capture"] else "ko"))
    if c["capture"] and c["capture"]["median"]:
        out.append(("Capture rate", "%.1f fps" % (1000.0 / c["capture"]["median"])))
    if c["error"]:
        out.append(("Capture error", c["error"], "ko"))
    out.append(("Mac command", _texte(s["ssh"]), "ok" if s["ssh"] else "ko"))
    if s["error"]:
        out.append(("Mac error", s["error"], "ko"))
    return out


@app()
def main(ctx):
    rigel_ui.lancer_liste(ctx, "Latency", lignes, texte_bouton="Measure again")


if __name__ == "__main__":
    main()

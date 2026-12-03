#!/usr/bin/env python3
"""Boutons d'actions : un appui envoie le raccourci au Mac."""

import time

from appbase import app

import raccourcis
import rigel_pont
import rigel_ui

# Retour visuel : le bouton reste allumé 0,4 s après l'envoi.
DUREE_ALLUME = 0.4


@app()
def main(ctx):
    pal = rigel_ui.Palette()
    y = rigel_ui.entete(ctx, pal, "Shortcuts")
    _, _, _, y1 = rigel_ui.zone(ctx)
    noms = [n for n, _ in raccourcis.RACCOURCIS]
    # 2 colonnes, 3 rangées ; 14 px en bas pour l'état.
    boutons = rigel_ui.grille(ctx, y, len(noms), 2, (y1 - 16 - y - 12) // 3, noms)
    etat = {"allume": -1, "jusqua": 0.0, "msg": "", "ko": False}

    def tap(x, y):
        for i, b in enumerate(boutons):
            if b.contient(x, y):
                etat["allume"], etat["jusqua"] = i, time.monotonic() + DUREE_ALLUME
                try:
                    rigel_pont.touches(*raccourcis.RACCOURCIS[i][1])
                    etat["msg"], etat["ko"] = "Sent: " + noms[i], False
                except rigel_pont.PontErreur as e:
                    etat["msg"], etat["ko"] = str(e), True
                    rigel_pont.journal("shortcut %s failed: %s" % (noms[i], e), "warn")

    def tick(_dt):
        ctx.fb.clear(pal.fond)
        rigel_ui.entete(ctx, pal, "Shortcuts")
        maintenant = time.monotonic()
        for i, b in enumerate(boutons):
            b.dessiner(ctx, pal, actif=(i == etat["allume"] and maintenant < etat["jusqua"]))
        if etat["msg"]:
            x0, _, x1, _ = rigel_ui.zone(ctx)
            ctx.fb.draw_text(x0, y1 - 9, rigel_ui.couper(etat["msg"], x1 - x0),
                             pal.rouge if etat["ko"] else pal.texte2, 1)

    ctx.run(tick, fps=15, on_tap=tap)


if __name__ == "__main__":
    main()

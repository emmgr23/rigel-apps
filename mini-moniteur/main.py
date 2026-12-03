#!/usr/bin/env python3
"""Mini moniteur : l'écran du Mac en petit sur l'écran du boîtier."""

import time

from appbase import app

import rigel_pont
import rigel_ui

# 2 images par seconde : une capture et sa réduction prennent environ 150 ms
# sur le boîtier (capture mesurée par l'application Latence) ; plus souvent,
# le flux vidéo de la page web en pâtirait.
PERIODE_S = 0.5


@app()
def main(ctx):
    pal = rigel_ui.Palette()
    x0, y0, x1, y1 = rigel_ui.zone(ctx)
    etat = {"img": None, "taille": None, "erreur": "", "pause": False, "depuis": 0.0, "rapport": None}

    def cadre_image():
        # Rapport largeur / hauteur de l'écran du Mac, lu une fois dans la
        # première capture ; 16:10 en attendant.
        r = etat["rapport"] or 1.6
        haut = y0 + 26
        lmax, hmax = x1 - x0, y1 - haut - 16
        l = lmax
        h = int(l / r)
        if h > hmax:
            h = hmax
            l = int(h * r)
        return x0 + (lmax - l) // 2, haut, l, h

    def charger():
        try:
            if etat["rapport"] is None:
                t = rigel_pont.taille_jpeg(rigel_pont.capture())
                if t:
                    etat["rapport"] = t[0] / float(t[1])
            x, y, l, h = cadre_image()
            etat["img"] = rigel_pont.vignette(l, h)
            etat["taille"] = (x, y, l, h)
            etat["erreur"] = ""
        except Exception as e:  # affichée, l'application continue
            etat["erreur"] = str(e) or e.__class__.__name__
        etat["depuis"] = time.monotonic()

    def tap(_x, _y):
        etat["pause"] = not etat["pause"]

    def tick(_dt):
        if not etat["pause"] and time.monotonic() - etat["depuis"] >= PERIODE_S:
            charger()
        ctx.fb.clear(pal.fond)
        y = rigel_ui.entete(ctx, pal, "Mac screen")
        if etat["erreur"]:
            rigel_ui.message(ctx, pal, y, etat["erreur"], pal.rouge)
        elif etat["img"]:
            x, yy, l, h = etat["taille"]
            rigel_ui.image565(ctx.fb, x, yy, l, h, etat["img"])
            rigel_ui.cadre(ctx.fb, x - 1, yy - 1, l + 2, h + 2, pal.filet)
        else:
            rigel_ui.message(ctx, pal, y, "Loading...")
        bas = "Paused - tap to resume" if etat["pause"] else "Tap to pause"
        ctx.fb.draw_text(x0, y1 - 10, rigel_ui.couper(bas, x1 - x0), pal.texte2, 1)

    ctx.run(tick, fps=10, on_tap=tap)


if __name__ == "__main__":
    main()

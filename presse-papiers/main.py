#!/usr/bin/env python3
"""Presse-papiers du Mac sur l'écran du boîtier : le texte copié, relu à
chaque appui sur Refresh."""

from appbase import app

import presse
import rigel_ui


@app()
def main(ctx):
    pal = rigel_ui.Palette()
    x0, y0, x1, y1 = rigel_ui.zone(ctx)
    bouton = rigel_ui.Bouton(x0, y1 - 28, x1 - x0, 28, "Refresh")
    etat = {"texte": "", "erreur": "", "a_lire": True, "dessine": False}

    def tap(x, y):
        if bouton.contient(x, y):
            etat["a_lire"] = True

    def tick(_dt):
        if etat["a_lire"] and etat["dessine"]:
            try:
                r = presse.lire()
                etat["texte"], etat["erreur"] = r["text"] or "(empty)", ""
            except Exception as e:
                etat["texte"], etat["erreur"] = "", str(e)
            etat["a_lire"] = False
        ctx.fb.clear(pal.fond)
        y = rigel_ui.entete(ctx, pal, "Mac clipboard")
        if etat["a_lire"]:
            rigel_ui.message(ctx, pal, y, "Loading...")
        elif etat["erreur"]:
            rigel_ui.message(ctx, pal, y, etat["erreur"], pal.rouge, bouton.y - 4)
        else:
            rigel_ui.message(ctx, pal, y, " ".join(etat["texte"].split()), pal.texte, bouton.y - 4)
        bouton.dessiner(ctx, pal)
        etat["dessine"] = True

    ctx.run(tick, fps=5, on_tap=tap)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Recettes sur l'écran : un bouton par recette, le résultat en dessous."""

from appbase import app

import recettes
import rigel_ui


@app()
def main(ctx):
    pal = rigel_ui.Palette()
    noms = sorted(recettes.toutes())[:6]
    y = rigel_ui.entete(ctx, pal, "Recipes")
    _, _, _, y1 = rigel_ui.zone(ctx)
    boutons = rigel_ui.grille(ctx, y, len(noms), 3, 26, noms)
    y_res = boutons[-1].y + boutons[-1].h + 8 if boutons else y
    etat = {"choisi": -1, "a_lancer": False, "dessine": False, "res": ""}

    def tap(x, y):
        for i, b in enumerate(boutons):
            if b.contient(x, y):
                etat["choisi"], etat["a_lancer"], etat["dessine"] = i, True, False

    def tick(_dt):
        if etat["a_lancer"] and etat["dessine"]:
            try:
                r = recettes.lancer(noms[etat["choisi"]])
                dernier = r["steps"][-1] if r["steps"] else {"output": ""}
                etat["res"] = ("OK. " if r["ok"] else "Stopped. ") + " ".join(dernier["output"].split())
            except Exception as e:
                etat["res"] = str(e)
            etat["a_lancer"] = False
        ctx.fb.clear(pal.fond)
        rigel_ui.entete(ctx, pal, "Recipes")
        for i, b in enumerate(boutons):
            b.dessiner(ctx, pal, actif=(i == etat["choisi"]))
        texte = "Running..." if etat["a_lancer"] else (etat["res"] or "Touch a recipe to run it on the Mac.")
        rigel_ui.message(ctx, pal, y_res, texte, pal.texte if etat["res"] else pal.texte2, y1)
        etat["dessine"] = True

    ctx.run(tick, fps=5, on_tap=tap)


if __name__ == "__main__":
    main()

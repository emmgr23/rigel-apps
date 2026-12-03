#!/usr/bin/env python3
"""Comparaison d'écrans : référence, puis carte des zones changées."""

from appbase import app

import comparaison
import rigel_ui


@app()
def main(ctx):
    pal = rigel_ui.Palette()
    x0, y0, x1, y1 = rigel_ui.zone(ctx)
    w2 = (x1 - x0 - 6) // 2
    b_ref = rigel_ui.Bouton(x0, y1 - 28, w2, 28, "Save reference")
    b_cmp = rigel_ui.Bouton(x0 + w2 + 6, y1 - 28, w2, 28, "Compare")
    etat = {"action": None, "resultat": None, "texte": "Save a reference first.", "erreur": False}

    def tap(x, y):
        if b_ref.contient(x, y):
            etat["action"] = "ref"
        elif b_cmp.contient(x, y):
            etat["action"] = "cmp"

    def agir():
        a, etat["action"] = etat["action"], None
        try:
            if a == "ref":
                comparaison.enregistrer("default")
                etat["resultat"], etat["texte"], etat["erreur"] = None, "Reference saved.", False
            else:
                r = comparaison.comparer("default")
                etat["resultat"] = r
                etat["texte"] = "%.1f%% changed, %d area(s)" % (r["changed_percent"], len(r["regions"]))
                etat["erreur"] = False
        except FileNotFoundError:
            etat["texte"], etat["erreur"] = "No reference yet: save one first.", True
        except Exception as e:  # affichée, l'application continue
            etat["texte"], etat["erreur"] = str(e) or e.__class__.__name__, True

    def tick(_dt):
        ctx.fb.clear(pal.fond)
        y = rigel_ui.entete(ctx, pal, "Screen compare")
        if etat["action"]:
            rigel_ui.message(ctx, pal, y, "Working...")
            b_ref.dessiner(ctx, pal)
            b_cmp.dessiner(ctx, pal)
            ctx.fb.flush()
            agir()
            return
        y = rigel_ui.message(ctx, pal, y, etat["texte"], pal.rouge if etat["erreur"] else pal.texte) + 4
        r = etat["resultat"]
        if r is not None:
            # Carte des cases : une case changée en accent, les autres en filet.
            lmax, hmax = x1 - x0, b_ref.y - 6 - y
            c = max(1, min(lmax // comparaison.COLONNES, hmax // comparaison.RANGEES))
            ox = x0 + (lmax - c * comparaison.COLONNES) // 2
            changees = set(r["changed_cells"])
            for i in range(comparaison.COLONNES * comparaison.RANGEES):
                cx, cy = i % comparaison.COLONNES, i // comparaison.COLONNES
                ctx.fb.fill_rect(ox + cx * c, y + cy * c, max(1, c - 1), max(1, c - 1),
                                 pal.accent if i in changees else pal.filet)
        b_ref.dessiner(ctx, pal)
        b_cmp.dessiner(ctx, pal)

    ctx.run(tick, fps=5, on_tap=tap)


if __name__ == "__main__":
    main()

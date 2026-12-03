#!/usr/bin/env python3
"""QR code sur l'écran du boîtier : le dernier texte envoyé par l'IA, ou le
presse-papiers du Mac avec le bouton Clipboard."""

from appbase import app

import partage
import qr
import rigel_ui

BLANC = 0xFFFF
NOIR = 0x0000
# 4 modules de zone de silence autour du code (norme).
SILENCE = 4


def dessiner_qr(fb, matrice, x0, y0, taille_max):
    n = len(matrice) + 2 * SILENCE
    module = max(1, taille_max // n)
    cote = module * n
    fb.fill_rect(x0, y0, cote, cote, BLANC)
    for r, ligne in enumerate(matrice):
        debut = None
        for c, sombre in enumerate(ligne + [False]):
            if sombre and debut is None:
                debut = c
            elif not sombre and debut is not None:
                fb.fill_rect(x0 + (SILENCE + debut) * module, y0 + (SILENCE + r) * module,
                             (c - debut) * module, module, NOIR)
                debut = None
    return cote


@app()
def main(ctx):
    pal = rigel_ui.Palette()
    x0, y0, x1, y1 = rigel_ui.zone(ctx)
    etat = {"texte": partage.lire().get("text", ""), "erreur": "", "matrice": None}
    # Code carré à gauche, à la plus grande taille de module qui tient en
    # hauteur ; texte et bouton dans la colonne de droite (100 px au moins).
    haut = y1 - y0
    place = {"xb": x0 + haut + 8}
    bouton = rigel_ui.Bouton(0, y1 - 28, 0, 28, "Clipboard")

    def mise_en_page():
        n = (len(etat["matrice"]) if etat["matrice"] else 21) + 2 * SILENCE
        cote = min(haut, x1 - x0 - 108) // n * n
        place["cote"] = max(cote, n)
        place["xb"] = x0 + place["cote"] + 8
        bouton.x, bouton.w = place["xb"], x1 - place["xb"]

    def preparer():
        etat["matrice"] = None
        if etat["texte"]:
            try:
                etat["matrice"] = qr.encoder(etat["texte"])
            except ValueError as e:
                etat["erreur"] = str(e)

    preparer()
    mise_en_page()

    def tap(x, y):
        if bouton.contient(x, y):
            try:
                etat["texte"], etat["erreur"] = partage.presse_papiers(), ""
            except Exception as e:
                etat["erreur"] = str(e)
            preparer()
            mise_en_page()

    def tick(_dt):
        ctx.fb.clear(pal.fond)
        cote, xb = place["cote"], place["xb"]
        if etat["matrice"]:
            dessiner_qr(ctx.fb, etat["matrice"], x0, y0, cote)
        else:
            rigel_ui.cadre(ctx.fb, x0, y0, cote, cote, pal.filet)
            ctx.fb.text_center(x0 + cote // 2, y0 + cote // 2 - 4, "No text yet", pal.texte2, 1)
        ctx.fb.draw_text(xb, y0, "QR code", pal.accent, 1)
        rigel_ui.message(ctx, pal, y0 + 14, etat["erreur"] or etat["texte"],
                         pal.rouge if etat["erreur"] else pal.texte, bouton.y - 4, xb)
        bouton.dessiner(ctx, pal)

    ctx.run(tick, fps=4, on_tap=tap)


if __name__ == "__main__":
    main()

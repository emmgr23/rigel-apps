#!/usr/bin/env python3
"""Macros sur l'écran du boîtier (04/12) : les macros enregistrées dans
Réglages, Automatisations deviennent des boutons ; un appui la joue sur
l'ordinateur branché, même dans le BIOS. Sans macro enregistrée, six
raccourcis macOS servent de départ."""

import time

from appbase import app

import raccourcis
import rigel_pont
import rigel_ui

# Retour visuel : le bouton reste allumé 0,4 s après l'envoi.
DUREE_ALLUME = 0.4
# 6 boutons par page (2 colonnes, 3 rangées, lisibles au doigt sur 240 px).
PAR_PAGE = 6
# Liste relue toutes les 10 s : une macro ajoutée sur la page web apparaît
# sans relancer l'app.
RELECTURE = 10.0


def charger():
    """[(nom, action)] : action = ("macro", id) ou ("touches", (…))."""
    try:
        l = rigel_pont.macros()
    except rigel_pont.PontErreur:
        l = []
    if l:
        return [(m["name"], ("macro", m["id"])) for m in l]
    return [(n, ("touches", t)) for n, t in raccourcis.RACCOURCIS]


@app()
def main(ctx):
    pal = rigel_ui.Palette()
    etat = {"liste": charger(), "lu": time.monotonic(), "page": 0, "allume": -1, "jusqua": 0.0, "msg": "", "ko": False}

    def page_courante():
        l = etat["liste"]
        if len(l) <= PAR_PAGE:
            return l
        # Dernier bouton : page suivante.
        n = PAR_PAGE - 1
        debut = etat["page"] * n
        if debut >= len(l):
            etat["page"], debut = 0, 0
        return l[debut:debut + n] + [("More >", ("page", None))]

    def boutons():
        y = rigel_ui.entete(ctx, pal, "Macros")
        _, _, _, y1 = rigel_ui.zone(ctx)
        noms = [n for n, _ in page_courante()]
        return rigel_ui.grille(ctx, y, len(noms), 2, (y1 - 16 - y - 12) // 3, noms)

    def tap(x, y):
        items = page_courante()
        for i, b in enumerate(boutons()):
            if not b.contient(x, y):
                continue
            nom, (genre, valeur) = items[i]
            if genre == "page":
                etat["page"] += 1
                return
            etat["allume"], etat["jusqua"] = i, time.monotonic() + DUREE_ALLUME
            try:
                if genre == "macro":
                    rigel_pont.jouer_macro(valeur)
                else:
                    rigel_pont.touches(*valeur)
                etat["msg"], etat["ko"] = "Sent: " + nom, False
            except rigel_pont.PontErreur as e:
                etat["msg"], etat["ko"] = str(e), True
                rigel_pont.journal("macro %s failed: %s" % (nom, e), "warn")

    def tick(_dt):
        maintenant = time.monotonic()
        if maintenant - etat["lu"] >= RELECTURE:
            etat["liste"], etat["lu"] = charger(), maintenant
        ctx.fb.clear(pal.fond)
        for i, b in enumerate(boutons()):
            b.dessiner(ctx, pal, actif=(i == etat["allume"] and maintenant < etat["jusqua"]))
        _, _, _, y1 = rigel_ui.zone(ctx)
        if etat["msg"]:
            x0, _, x1, _ = rigel_ui.zone(ctx)
            ctx.fb.draw_text(x0, y1 - 9, rigel_ui.couper(etat["msg"], x1 - x0),
                             pal.rouge if etat["ko"] else pal.texte2, 1)

    ctx.run(tick, fps=15, on_tap=tap)


if __name__ == "__main__":
    main()

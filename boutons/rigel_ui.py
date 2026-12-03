"""Petite boîte à outils d'écran pour les applications Rigel, au-dessus
d'appbase (bibliothèque de Sipeed, police 8 x 8 ASCII).

Couleurs : le thème choisi sur l'écran de Rigel (theme= dans
/var/lib/rigel/rigel.conf, 0 sombre, 1 clair, 2 cyberpunk, 3 néon ; cyberpunk
par défaut, comme l'écran). Valeurs reprises de rigel/src/theme.hpp.
"""

import unicodedata

from appbase import rgb565

FICHIER_REGLAGES = "/var/lib/rigel/rigel.conf"

# fond, surface, filet, texte, texte2, vert, rouge, accent, sur_accent
_PALETTES = (
    (0x000000, 0x121214, 0x2A2A2E, 0xF4F4F6, 0x9A9AA3, 0x3DD68C, 0xF2555A, 0xF4F4F6, 0x000000),
    (0xDCDCE1, 0xEDEDF0, 0xC9C9D0, 0x1C1C1F, 0x55555E, 0x1E9E5E, 0xD93B40, 0x1C1C1F, 0xEDEDF0),
    (0x07070A, 0x13131A, 0x2D2D3B, 0xF4F4F6, 0xA6A6B8, 0x3DD68C, 0xFF2A6D, 0xF5FF3D, 0x07070A),
    (0x04090C, 0x0D161B, 0x22323A, 0xEAFBFC, 0x8FB3BA, 0x3DD68C, 0xFF4D6D, 0x00E5F0, 0x04090C),
)

# Bord masqué de la dalle après rotation : 14 px (hello-world de Sipeed,
# visible_vertical_bounds).
BORD_MASQUE = 14
# 6 px de marge intérieure, 8 px par caractère à l'échelle 1.
MARGE = 6
CAR = 8


def _hex565(v):
    return rgb565((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF)


def theme_choisi(chemin=None):
    try:
        with open(chemin or FICHIER_REGLAGES, "r", encoding="utf-8") as f:
            for ligne in f:
                if ligne.startswith("theme="):
                    n = int(ligne.split("=", 1)[1].strip())
                    if 0 <= n < len(_PALETTES):
                        return n
    except (OSError, ValueError):
        pass
    return 2


class Palette:
    def __init__(self, theme=None):
        p = _PALETTES[theme_choisi() if theme is None else theme]
        (self.fond, self.surface, self.filet, self.texte, self.texte2,
         self.vert, self.rouge, self.accent, self.sur_accent) = (_hex565(v) for v in p)


def en_ascii(texte):
    """La police d'appbase n'a que l'ASCII : « é » devient « e »."""
    t = unicodedata.normalize("NFKD", str(texte))
    return "".join(c for c in t if 32 <= ord(c) < 127)


def couper(texte, largeur_px, echelle=1):
    """Texte ASCII qui tient dans largeur_px, terminé par « .. » si coupé."""
    t = en_ascii(texte)
    n = max(0, largeur_px // (CAR * echelle))
    if len(t) <= n:
        return t
    return t[: max(0, n - 2)] + ".."


def zone(ctx):
    """Rectangle visible (x0, y0, x1, y1), bord masqué et marges retirés."""
    y0, y1 = 0, ctx.height
    if ctx.fb.rotate == 90:
        y1 -= BORD_MASQUE
    elif ctx.fb.rotate == 270:
        y0 += BORD_MASQUE
    return MARGE, y0 + MARGE, ctx.width - MARGE, y1 - MARGE


def cadre(fb, x, y, w, h, couleur):
    fb.fill_rect(x, y, w, 1, couleur)
    fb.fill_rect(x, y + h - 1, w, 1, couleur)
    fb.fill_rect(x, y, 1, h, couleur)
    fb.fill_rect(x + w - 1, y, 1, h, couleur)


def entete(ctx, pal, titre):
    """Titre en accent, échelle 2 ; rend le y sous le titre."""
    x0, y0, x1, _ = zone(ctx)
    ctx.fb.draw_text(x0, y0, couper(titre, x1 - x0, 2), pal.accent, 2)
    ctx.fb.fill_rect(x0, y0 + 20, x1 - x0, 1, pal.filet)
    return y0 + 26


def ligne(ctx, pal, y, libelle, valeur, point=None):
    """« Libellé ........ valeur », avec un point d'état facultatif
    (« ok », « ko », « attente ») ; 14 px de haut."""
    x0, _, x1, _ = zone(ctx)
    fb = ctx.fb
    xd = x0
    if point is not None:
        c = {"ok": pal.vert, "ko": pal.rouge}.get(point, pal.texte2)
        fb.fill_rect(x0, y + 1, 6, 6, c)
        xd = x0 + 10
    v = en_ascii(valeur)
    largeur_v = min(len(v) * CAR, (x1 - xd) // 2)
    v = couper(v, largeur_v)
    fb.draw_text(x1 - len(v) * CAR, y, v, pal.texte, 1)
    fb.draw_text(xd, y, couper(libelle, x1 - xd - len(v) * CAR - CAR), pal.texte2, 1)
    return y + 14


class Bouton:
    def __init__(self, x, y, w, h, texte, action=None):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.texte, self.action = texte, action

    def contient(self, px, py):
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h

    def dessiner(self, ctx, pal, actif=False, echelle=1):
        fb = ctx.fb
        fb.fill_rect(self.x, self.y, self.w, self.h, pal.accent if actif else pal.surface)
        cadre(fb, self.x, self.y, self.w, self.h, pal.accent if actif else pal.filet)
        t = couper(self.texte, self.w - 6, echelle)
        tw = len(t) * CAR * echelle
        fb.draw_text(self.x + (self.w - tw) // 2, self.y + (self.h - 8 * echelle) // 2, t,
                     pal.sur_accent if actif else pal.texte, echelle)


def grille(ctx, y, n, colonnes, hauteur, textes, ecart=6):
    """n boutons en grille sous y ; rend la liste."""
    x0, _, x1, y1 = zone(ctx)
    lignes = (n + colonnes - 1) // colonnes
    if hauteur is None:
        hauteur = max(24, (y1 - y - ecart * (lignes - 1)) // lignes)
    w = (x1 - x0 - ecart * (colonnes - 1)) // colonnes
    out = []
    for i in range(n):
        c, l = i % colonnes, i // colonnes
        out.append(Bouton(x0 + c * (w + ecart), y + l * (hauteur + ecart), w, hauteur, textes[i]))
    return out


def message(ctx, pal, y, texte, couleur=None, y_max=None, x_min=None):
    """Texte sur plusieurs lignes, coupé aux espaces, jusqu'à y_max (bas de
    la zone par défaut), à partir de x_min (bord gauche de la zone par
    défaut) ; rend le y suivant."""
    x0, _, x1, y1 = zone(ctx)
    if x_min is not None:
        x0 = x_min
    if y_max is not None:
        y1 = min(y1, y_max)
    n = max(1, (x1 - x0) // CAR)
    mots = []
    for m in en_ascii(texte).split():
        # Un mot plus long que la ligne (adresse, mot de passe) est coupé.
        mots.extend(m[i:i + n] for i in range(0, len(m), n))
    courante = ""
    for m in mots:
        essai = (courante + " " + m).strip()
        if len(essai) > n and courante:
            if y + 10 > y1:
                return y
            ctx.fb.draw_text(x0, y, courante, couleur or pal.texte2, 1)
            y += 11
            courante = m[:n]
        else:
            courante = essai[:n]
    if courante and y + 10 <= y1:
        ctx.fb.draw_text(x0, y, courante, couleur or pal.texte2, 1)
        y += 11
    return y


def lancer_liste(ctx, titre, charger, periode=0.0, texte_bouton="Refresh"):
    """Écran type : un titre, des lignes (libellé, valeur, point) rendues par
    charger(), un bouton pour recharger ; glisser vers le haut ou le bas fait
    défiler. periode > 0 : rechargement automatique toutes les `periode` s.
    Une exception de charger() est affichée à la place des lignes."""
    import time

    pal = Palette()
    etat = {"lignes": [], "erreur": "", "a_charger": True, "depuis": 0.0, "decalage": 0}

    def charger_maintenant():
        try:
            etat["lignes"], etat["erreur"] = list(charger()), ""
        except Exception as e:  # affichée telle quelle, l'application continue
            etat["lignes"], etat["erreur"] = [], str(e) or e.__class__.__name__
        etat["depuis"] = time.monotonic()
        etat["a_charger"] = False

    x0, y0, x1, y1 = zone(ctx)
    bouton = Bouton(x0, y1 - 28, x1 - x0, 28, texte_bouton)
    # Lignes de 14 px entre le titre et le bouton.
    par_page = max(1, (y1 - 34 - (y0 + 26)) // 14)

    def tap(x, y):
        if bouton.contient(x, y):
            etat["a_charger"] = True

    def glisser(sens, _x, _y):
        n = len(etat["lignes"])
        if sens == "up":
            etat["decalage"] = min(max(0, n - par_page), etat["decalage"] + par_page)
        elif sens == "down":
            etat["decalage"] = max(0, etat["decalage"] - par_page)

    premier = {"fait": False}

    def tick(_dt):
        if periode > 0 and time.monotonic() - etat["depuis"] > periode:
            etat["a_charger"] = True
        ctx.fb.clear(pal.fond)
        y = entete(ctx, pal, titre)
        if etat["a_charger"] and premier["fait"]:
            charger_maintenant()
        if etat["a_charger"]:
            message(ctx, pal, y, "Loading...")
        elif etat["erreur"]:
            message(ctx, pal, y, etat["erreur"], pal.rouge, bouton.y - 4)
        else:
            vues = etat["lignes"][etat["decalage"]: etat["decalage"] + par_page]
            for l in vues:
                lib, val = l[0], l[1]
                pt = l[2] if len(l) > 2 else None
                y = ligne(ctx, pal, y, lib, val, pt)
            if len(etat["lignes"]) > par_page:
                page = "%d/%d" % (etat["decalage"] // par_page + 1, (len(etat["lignes"]) + par_page - 1) // par_page)
                ctx.fb.draw_text(x1 - len(page) * CAR, y0 + 6, page, pal.texte2, 1)
        bouton.dessiner(ctx, pal)
        # Premier dessin avec « Loading... » avant le premier chargement, qui
        # peut prendre plusieurs secondes (commande sur le Mac).
        premier["fait"] = True

    ctx.run(tick, fps=5, on_tap=tap, on_swipe=glisser)


def image565(fb, x, y, largeur, hauteur, pixels):
    """Pose une image RGB565 petit-boutiste (rigel_pont.vignette) dans le
    tampon ; ligne par ligne sans rotation, point par point sinon."""
    import struct

    if fb.rotate == 0:
        for j in range(hauteur):
            yy = y + j
            if yy < 0 or yy >= fb.height:
                continue
            x0, x1 = max(0, x), min(fb.width, x + largeur)
            if x1 <= x0:
                continue
            src = pixels[(j * largeur + (x0 - x)) * 2:(j * largeur + (x1 - x)) * 2]
            off = yy * fb.stride + x0 * 2
            fb._buf[off:off + len(src)] = src
        return
    valeurs = struct.unpack("<%dH" % (largeur * hauteur), pixels[: largeur * hauteur * 2])
    for j in range(hauteur):
        base = j * largeur
        for i in range(largeur):
            fb.put_pixel(x + i, y + j, valeurs[base + i])

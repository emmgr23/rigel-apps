"""Testeur de latence (A16, Z15). Deux mesures, sans rien supposer :
  - capture : temps pour obtenir une image JPEG du Mac (pont, ecran_mac) ;
  - câble : aller-retour d'une commande vide sur le Mac par SSH (mac_ssh).
Chaque mesure est répétée et résumée (minimum, médiane, maximum)."""

import time

import rigel_pont

# 10 captures et 5 commandes : moins de 10 s en tout sur un lien normal.
CAPTURES = 10
COMMANDES = 5


def resume(durees_ms):
    if not durees_ms:
        return None
    d = sorted(durees_ms)
    n = len(d)
    mediane = d[n // 2] if n % 2 else (d[n // 2 - 1] + d[n // 2]) / 2
    return {"min": round(d[0]), "median": round(mediane), "max": round(d[-1]), "n": n}


def mesurer(fonction, fois):
    durees, erreur = [], ""
    for _ in range(fois):
        debut = time.monotonic()
        try:
            fonction()
        except rigel_pont.PontErreur as e:
            erreur = str(e)
            break
        durees.append((time.monotonic() - debut) * 1000)
    return resume(durees), erreur


def capture():
    r, e = mesurer(rigel_pont.capture, CAPTURES)
    return {"capture": r, "error": e}


def cable():
    r, e = mesurer(lambda: rigel_pont.mac("true", delai=10), COMMANDES)
    return {"ssh": r, "error": e}

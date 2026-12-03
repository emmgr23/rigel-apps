"""Presse-papiers du Mac (A1) par le câble : pbpaste et pbcopy.

Le texte passe en base64 dans la commande : aucun caractère du texte
n'est interprété par le shell du Mac.
"""

import base64

import rigel_pont

# 100 000 caractères au plus : au-delà, l'IA ne s'en sert pas et la
# commande SSH devient longue.
TEXTE_MAX = 100000


def lire():
    r = rigel_pont.mac("pbpaste | head -c %d" % (TEXTE_MAX * 4), delai=10)
    if r.get("code") != 0:
        raise ValueError("pbpaste failed: %s" % r.get("output", "")[:200])
    return {"text": r["output"][:TEXTE_MAX], "truncated": len(r["output"]) > TEXTE_MAX}


def ecrire(text):
    if not isinstance(text, str) or len(text) > TEXTE_MAX:
        raise ValueError("text of at most %d characters expected" % TEXTE_MAX)
    b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
    r = rigel_pont.mac("printf %%s '%s' | base64 -D | pbcopy" % b64, delai=10)
    if r.get("code") != 0:
        raise ValueError("pbcopy failed: %s" % r.get("output", "")[:200])
    return {"ok": True, "characters": len(text)}

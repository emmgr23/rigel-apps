"""QR code de l'écran du boîtier vers le téléphone (A12, Q16) : le texte à
montrer est gardé dans ETAT ; l'outil de l'IA l'écrit puis ouvre l'écran de
l'application, qui le dessine."""

import json
import os
import time

import qr
import rigel_pont

ETAT = os.environ.get("RIGEL_QR_ETAT", "/var/lib/rigel/apps/qr.json")


def ecrire(texte, source):
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    tmp = ETAT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"text": texte, "source": source, "at": int(time.time())}, f, ensure_ascii=False)
    os.replace(tmp, ETAT)


def lire():
    try:
        with open(ETAT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def afficher(text):
    if not isinstance(text, str) or not text:
        raise ValueError("text expected")
    octets = text.encode("utf-8")
    qr.choisir_version(len(octets), any(o >= 0x80 for o in octets))  # trop long : ValueError
    ecrire(text, "ai")
    rigel_pont.ouvrir_ecran()
    return {"ok": True, "shown": True, "bytes": len(text.encode("utf-8"))}


def presse_papiers():
    r = rigel_pont.mac("pbpaste | head -c 400", delai=10)
    t = r["output"].strip()
    if not t:
        raise ValueError("the Mac clipboard has no text")
    # 213 octets en ASCII, 211 avec l'en-tête UTF-8 (qr.capacite).
    t = t.encode("utf-8")[:211].decode("utf-8", "ignore")
    ecrire(t, "clipboard")
    return t

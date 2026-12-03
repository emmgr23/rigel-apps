"""Mots de passe du trousseau du Mac (A11, Q15).

Chaque lecture demande l'accord sur l'écran du boîtier (Autoriser ou
Refuser, 30 s, refus sans réponse). La recherche d'un élément ne lit jamais
le mot de passe. Rien n'est gardé sur le boîtier ; la dernière demande
(sans le mot de passe) est notée pour l'écran de l'application.

Limite connue de macOS : par SSH, le trousseau de session peut être
verrouillé (« User interaction is not allowed ») ; l'erreur est alors rendue
telle quelle."""

import json
import os
import shlex
import time

import rigel_pont

ETAT = os.environ.get("RIGEL_TROUSSEAU_ETAT", "/var/lib/rigel/apps/trousseau.json")
# 100 caractères de nom de service ou de compte, comme le Trousseau d'accès.
NOM_MAX = 100


def _nom(v, champ):
    if not isinstance(v, str) or not v.strip() or len(v) > NOM_MAX or "\x00" in v:
        raise ValueError("%s of 1 to %d characters expected" % (champ, NOM_MAX))
    return v.strip()


def _noter(service, compte, resultat):
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    tmp = ETAT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"service": service, "account": compte, "result": resultat, "at": int(time.time())}, f)
    os.replace(tmp, ETAT)


def lire_etat():
    try:
        with open(ETAT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _commande(service, compte, mot_de_passe):
    """Mot de passe générique (applications) puis Internet (sites)."""
    cpt = (" -a " + shlex.quote(compte)) if compte else ""
    w = " -w" if mot_de_passe else ""
    s = shlex.quote(service)
    return ("security find-generic-password -s %s%s%s 2>&1 || security find-internet-password -s %s%s%s 2>&1"
            % (s, cpt, w, s, cpt, w))


def chercher(service, account=""):
    """L'élément existe-t-il ? Sans lire le mot de passe, sans accord."""
    service = _nom(service, "service")
    compte = _nom(account, "account") if account else ""
    r = rigel_pont.mac(_commande(service, compte, False), delai=15)
    trouve = r["code"] == 0
    comptes = [l.split('"acct"<blob>="', 1)[1].rstrip('"') for l in r["output"].splitlines()
               if '"acct"<blob>="' in l]
    return {"service": service, "found": trouve, "accounts": comptes[:5]}


def mot_de_passe(service, account=""):
    service = _nom(service, "service")
    compte = _nom(account, "account") if account else ""
    question = 'Give the password of "%s" to the AI?' % (service[:40])
    if not rigel_pont.accord(question):
        _noter(service, compte, "denied")
        raise ValueError("denied on the KVM screen")
    r = rigel_pont.mac(_commande(service, compte, True), delai=15)
    if r["code"] != 0:
        _noter(service, compte, "error")
        raise ValueError("keychain: %s" % r["output"].strip()[-200:])
    _noter(service, compte, "given")
    return {"service": service, "account": compte, "password": r["output"].rstrip("\n")}

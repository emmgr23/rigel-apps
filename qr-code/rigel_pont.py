"""Client du pont des applications Rigel (server/service/rigel/pont.go).

Le pont est une API HTTP sur une socket Unix. Rigel donne à chaque
application son adresse (RIGEL_PONT) et son jeton (RIGEL_JETON). Les services
sensibles ne répondent qu'aux applications qui les déclarent dans app.json :
mac_ssh (commandes sur le Mac par le câble USB), ecran_mac (image du Mac),
clavier_souris (taper sur le Mac).

Bibliothèque standard seulement : le boîtier n'a pas pip.
"""

import http.client
import json
import os
import socket


class PontErreur(Exception):
    """Refus ou panne du pont ; le message vient du serveur."""


class _ConnexionUnix(http.client.HTTPConnection):
    def __init__(self, chemin, delai):
        super().__init__("pont", timeout=delai)
        self._chemin = chemin

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(self._chemin)
        self.sock = s


def disponible():
    """Vrai si l'application a été lancée par Rigel avec un jeton."""
    return bool(os.environ.get("RIGEL_PONT") and os.environ.get("RIGEL_JETON"))


def appel(methode, chemin, corps=None, delai=35.0, brut=False):
    """Une requête au pont ; rend le JSON décodé (ou les octets si brut)."""
    if not disponible():
        raise PontErreur("not started by Rigel (no RIGEL_PONT)")
    c = _ConnexionUnix(os.environ["RIGEL_PONT"], delai)
    try:
        donnees = None if corps is None else json.dumps(corps).encode("utf-8")
        entetes = {"Authorization": "Bearer " + os.environ["RIGEL_JETON"]}
        if donnees is not None:
            entetes["Content-Type"] = "application/json"
        c.request(methode, chemin, body=donnees, headers=entetes)
        r = c.getresponse()
        contenu = r.read()
    except OSError as e:
        raise PontErreur("bridge unavailable: %s" % e) from e
    finally:
        c.close()
    if r.status != 200:
        try:
            msg = json.loads(contenu.decode("utf-8")).get("error", "")
        except ValueError:
            msg = contenu[:200].decode("utf-8", "replace")
        raise PontErreur(msg or "HTTP %d" % r.status)
    if brut:
        return contenu
    return json.loads(contenu.decode("utf-8"))


def moi():
    return appel("GET", "/v1/moi")


def hote():
    """Ordinateur branché : {ip, model, name, system} ; champs vides sinon."""
    return appel("GET", "/v1/hote")


def journal(message, niveau="info"):
    """Une ligne dans le journal de Rigel (source « app:<dossier> »)."""
    try:
        appel("POST", "/v1/journal", {"level": niveau, "message": str(message)})
    except PontErreur:
        pass


def mac(commande, delai=30):
    """Commande sur le Mac ; rend {output, code, ms, truncated?}."""
    # 5 s de plus que la commande : le temps de la connexion SSH.
    return appel("POST", "/v1/mac/exec", {"command": commande, "timeout": int(delai)}, delai=delai + 5)


def capture():
    """Image JPEG de l'écran du Mac (octets)."""
    return appel("GET", "/v1/ecran/capture", brut=True, delai=10)


def vignette(largeur, hauteur):
    """Écran du Mac réduit à largeur x hauteur, en pixels RGB565
    petit-boutistes (le format du framebuffer) ; 640 x 480 au plus."""
    return appel("GET", "/v1/ecran/vignette?w=%d&h=%d" % (int(largeur), int(hauteur)), brut=True, delai=10)


def taille_jpeg(donnees):
    """(largeur, hauteur) lues dans l'en-tête SOF d'un JPEG ; None sinon."""
    i = 2
    while i + 9 < len(donnees):
        if donnees[i] != 0xFF:
            return None
        marque = donnees[i + 1]
        longueur = (donnees[i + 2] << 8) | donnees[i + 3]
        # SOF0 à SOF15, sauf DHT (C4), JPG (C8) et DAC (CC).
        if 0xC0 <= marque <= 0xCF and marque not in (0xC4, 0xC8, 0xCC):
            h = (donnees[i + 5] << 8) | donnees[i + 6]
            l = (donnees[i + 7] << 8) | donnees[i + 8]
            return l, h
        i += 2 + longueur
    return None


def alerte(message, niveau="warn", detail=""):
    """Alerte du boîtier (journal, page web, KVM Remote, écran 8 s)."""
    appel("POST", "/v1/alerte", {"level": niveau, "message": str(message), "detail": str(detail)[:40]})


def taper(texte):
    appel("POST", "/v1/clavier/taper", {"text": texte}, delai=60)


def touches(*noms):
    """Un raccourci, noms KeyboardEvent.code : touches("MetaLeft", "Space")."""
    appel("POST", "/v1/clavier/touches", {"keys": list(noms)})


def macros():
    """Macros enregistrées sur le boîtier (Réglages, Automatisations) :
    liste de {"id", "name"}."""
    return appel("GET", "/v1/macros").get("macros", [])


def jouer_macro(identifiant):
    appel("POST", "/v1/macros/run", {"id": identifiant}, delai=60)


def accord(question):
    """Demande à la personne devant le boîtier : vrai si elle touche
    Autoriser dans les 30 s. 80 caractères de question au plus."""
    # 35 s : les 30 s de l'écran, plus la marge de la requête.
    return bool(appel("POST", "/v1/accord", {"question": question}, delai=40).get("granted"))


def ouvrir_ecran():
    """Ouvre l'écran de cette application sur le boîtier (type « ecran »)."""
    appel("POST", "/v1/ecran/ouvrir")


def repondre_outil(fonctions, flux_entree=None, flux_sortie=None):
    """Boucle d'un script d'outils : lit {name, arguments}, appelle
    fonctions[name](**arguments) et écrit {result} ou {error}."""
    import sys

    entree = flux_entree or sys.stdin
    sortie = flux_sortie or sys.stdout
    try:
        req = json.load(entree)
        nom = req.get("name", "")
        args = req.get("arguments") or {}
        if nom not in fonctions:
            raise ValueError("unknown tool %s" % nom)
        if not isinstance(args, dict):
            raise ValueError("arguments must be an object")
        rep = {"result": fonctions[nom](**args)}
    except PontErreur as e:
        rep = {"error": str(e)}
    except TypeError as e:
        rep = {"error": "invalid arguments: %s" % e}
    except ValueError as e:
        rep = {"error": str(e)}
    sortie.write(json.dumps(rep, ensure_ascii=False))
    sortie.write("\n")
    sortie.flush()

"""Gardien du Mac (A10, V1 à V3) : une sonde par minute par le câble.

Ce qu'il remarque : le Mac ne répond plus (3 sondes de suite, pour ne pas
alerter sur une veille courte), il répond de nouveau, il a redémarré (son
heure de démarrage a changé), sa batterie passe sous le seuil. Chaque
changement va au journal de Rigel ; l'état courant est dans ETAT pour
l'écran."""

import json
import os
import re
import time

import rigel_pont

ETAT = os.environ.get("RIGEL_GARDIEN_ETAT", "/var/lib/rigel/apps/gardien.json")
# Une sonde par minute ; 3 échecs de suite avant « injoignable ».
PERIODE = 60
ECHECS_ALERTE = 3
# Démarrage (kern.boottime), batterie (pmset) : une seule connexion SSH.
SONDE = "sysctl -n kern.boottime; pmset -g batt | tail -n 1"
RE_BOOT = re.compile(r"sec = (\d+)")
RE_BATT = re.compile(r"(\d{1,3})%;\s*([a-zA-Z ]+);")


def analyser(sortie):
    """(démarrage en secondes Unix ou None, batterie % ou None, en charge)."""
    m = RE_BOOT.search(sortie)
    b = RE_BATT.search(sortie)
    boot = int(m.group(1)) if m else None
    if not b:
        return boot, None, None
    etat = b.group(2).strip().lower()
    return boot, int(b.group(1)), etat in ("charging", "charged", "finishing charge", "ac attached")


class Gardien:
    def __init__(self, seuil_batterie=15, sonder=None, journal=None, horloge=time.time):
        self.seuil = seuil_batterie
        self.sonder = sonder or (lambda: rigel_pont.mac(SONDE, delai=15))
        self.journal = journal or rigel_pont.journal
        self.horloge = horloge
        self.echecs = 0
        self.joignable = None
        self.boot = None
        self.batterie_basse = False
        self.etat = {}

    def tour(self):
        try:
            r = self.sonder()
            ok = r.get("code") == 0
            sortie = r.get("output", "")
            erreur = "" if ok else sortie[:200]
        except rigel_pont.PontErreur as e:
            ok, sortie, erreur = False, "", str(e)
        maintenant = int(self.horloge())
        if ok:
            self.echecs = 0
            if self.joignable is False:
                self.journal("Mac reachable again")
            self.joignable = True
            boot, batt, secteur = analyser(sortie)
            if boot and self.boot and boot != self.boot:
                self.journal("Mac restarted at %s" % time.strftime("%Y-%m-%d %H:%M", time.localtime(boot)), "warn")
            if boot:
                self.boot = boot
            if batt is not None:
                basse = batt < self.seuil and not secteur
                if basse and not self.batterie_basse:
                    self.journal("Mac battery low: %d%%" % batt, "warn")
                self.batterie_basse = basse
            self.etat = {"reachable": True, "checked": maintenant, "boot": self.boot,
                         "battery": batt, "on_power": secteur, "error": ""}
        else:
            self.echecs += 1
            if self.echecs == ECHECS_ALERTE and self.joignable is not False:
                self.journal("Mac unreachable for %d minutes: %s" % (ECHECS_ALERTE, erreur), "warn")
                self.joignable = False
            self.etat = dict(self.etat, reachable=self.joignable is not False and self.echecs < ECHECS_ALERTE,
                             checked=maintenant, error=erreur, failures=self.echecs)
        return self.etat


def ecrire_etat(e):
    os.makedirs(os.path.dirname(ETAT), exist_ok=True)
    tmp = ETAT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(e, f)
    os.replace(tmp, ETAT)


def lire_etat():
    try:
        with open(ETAT, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

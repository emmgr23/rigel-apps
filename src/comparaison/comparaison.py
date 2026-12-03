"""Comparaison de l'écran du Mac avec des références enregistrées.

Une référence est la luminance de l'écran réduit à 48 x 27 cases (une case
couvre 40 x 40 pixels d'un écran 1920 x 1080) : assez fin pour situer une
fenêtre, assez grossier pour ignorer le curseur et le lissage des polices.
"""

import json
import os
import re
import struct
import time

import rigel_pont

DOSSIER = os.environ.get("RIGEL_COMPARAISON_DOSSIER", "/var/lib/rigel/apps/comparaison")
COLONNES, RANGEES = 48, 27
# Écart de luminance (0 à 255) au-delà duquel une case a changé : 24, soit
# un peu moins de 10 %, au-dessus du bruit de la compression JPEG mesuré
# entre deux captures d'un écran immobile (écart de 2 en moyenne, ia.go).
SEUIL = 24
NOM = re.compile(r"^[a-z0-9_-]{1,32}$")


def _luminances(pixels):
    vals = struct.unpack("<%dH" % (COLONNES * RANGEES), pixels[: COLONNES * RANGEES * 2])
    out = []
    for v in vals:
        r, g, b = (v >> 11) << 3, ((v >> 5) & 0x3F) << 2, (v & 0x1F) << 3
        out.append(int(0.299 * r + 0.587 * g + 0.114 * b))
    return out


def releve():
    return _luminances(rigel_pont.vignette(COLONNES, RANGEES))


def _chemin(nom):
    if not NOM.match(nom or ""):
        raise ValueError("name: 1 to 32 characters, a-z 0-9 _ -")
    return os.path.join(DOSSIER, nom + ".json")


def enregistrer(name="default", cases=None):
    cases = cases if cases is not None else releve()
    os.makedirs(DOSSIER, exist_ok=True)
    with open(_chemin(name), "w") as f:
        json.dump({"at": int(time.time()), "cells": cases}, f)
    return {"saved": name, "columns": COLONNES, "rows": RANGEES}


def lister():
    try:
        return sorted(n[:-5] for n in os.listdir(DOSSIER) if n.endswith(".json"))
    except OSError:
        return []


def _zones(changees):
    """Rectangles (en cases) des groupes de cases changées voisines."""
    vues, zones = set(), []
    for depart in sorted(changees):
        if depart in vues:
            continue
        pile, groupe = [depart], []
        vues.add(depart)
        while pile:
            c = pile.pop()
            groupe.append(c)
            x, y = c % COLONNES, c // COLONNES
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                v = ny * COLONNES + nx
                if 0 <= nx < COLONNES and 0 <= ny < RANGEES and v in changees and v not in vues:
                    vues.add(v)
                    pile.append(v)
        xs = [c % COLONNES for c in groupe]
        ys = [c // COLONNES for c in groupe]
        zones.append((min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, len(groupe)))
    zones.sort(key=lambda z: -z[4])
    return zones


def comparer(name="default", cases=None):
    with open(_chemin(name)) as f:
        ref = json.load(f)
    cases = cases if cases is not None else releve()
    changees = {i for i, (a, b) in enumerate(zip(ref["cells"], cases)) if abs(a - b) > SEUIL}
    zones = _zones(changees)
    # Zones en pour cent de l'écran, pour l'IA : indépendantes de la définition.
    regions = [{"x": round(100.0 * x / COLONNES, 1), "y": round(100.0 * y / RANGEES, 1),
                "w": round(100.0 * w / COLONNES, 1), "h": round(100.0 * h / RANGEES, 1)}
               for x, y, w, h, _ in zones[:8]]
    return {"reference": name, "reference_at": ref.get("at", 0),
            "changed_percent": round(100.0 * len(changees) / (COLONNES * RANGEES), 1),
            "regions": regions, "changed_cells": sorted(changees)}

#!/usr/bin/env python3
"""Service du gardien, lancé et relancé par Rigel."""

import os
import signal
import sys
import time

import gardien


def _arreter(*_):
    sys.exit(0)


signal.signal(signal.SIGTERM, _arreter)
try:
    seuil = int(os.environ.get("BATTERIE_MIN", "15"))
except ValueError:
    seuil = 15
g = gardien.Gardien(seuil_batterie=seuil)
gardien.rigel_pont.journal("watching the Mac every %d s, battery alert under %d%%" % (gardien.PERIODE, seuil))
while True:
    gardien.ecrire_etat(g.tour())
    time.sleep(gardien.PERIODE)

#!/usr/bin/env python3
"""Service des tâches planifiées, lancé et relancé par Rigel."""

import signal
import sys

import taches


def _arreter(*_):
    sys.exit(0)


signal.signal(signal.SIGTERM, _arreter)
taches.boucle()

"""Diagnostic du boîtier (A5) : une vérification par ligne, chacune
indépendante, chacune avec ce qui a été vu.

Sources : les mêmes que l'écran de Rigel (materiel.cpp) pour HDMI
(/proc/lt7911_info) et USB (/sys/class/udc), la sonde du serveur pour
l'ordinateur branché (pont, /v1/hote).
"""

import os
import socket
import time

import rigel_pont

RACINE = os.environ.get("RIGEL_RACINE_SYS", "")
# 3 s par vérification réseau : au-delà, le réseau est considéré absent.
DELAI_RESEAU = 3.0


def _lire(chemin):
    with open(RACINE + chemin, "r", encoding="utf-8") as f:
        return f.read().strip()


def _passerelle():
    """Passerelle par défaut (/proc/net/route, colonne Gateway en hexa
    petit-boutiste) ; None si aucune."""
    try:
        for l in _lire("/proc/net/route").splitlines()[1:]:
            c = l.split()
            if len(c) > 2 and c[1] == "00000000" and c[2] != "00000000":
                g = int(c[2], 16)
                return ".".join(str((g >> s) & 0xFF) for s in (0, 8, 16, 24))
    except (OSError, ValueError):
        pass
    return None


def _tcp(hote, port):
    debut = time.monotonic()
    try:
        with socket.create_connection((hote, port), timeout=DELAI_RESEAU):
            return True, int((time.monotonic() - debut) * 1000)
    except OSError as e:
        return False, str(e)


def verif_reseau():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("1.1.1.1", 53))
        ip = s.getsockname()[0]
        return {"name": "Network", "ok": True, "detail": ip}
    except OSError as e:
        return {"name": "Network", "ok": False, "detail": "no route: %s" % e}
    finally:
        s.close()


def verif_passerelle():
    g = _passerelle()
    if not g:
        return {"name": "Router", "ok": False, "detail": "no default gateway"}
    # Port 53 ou 80 de la box : l'un des deux répond presque toujours ;
    # un refus (RST) prouve aussi que la box est joignable.
    for port in (53, 80):
        ok, d = _tcp(g, port)
        if ok or "refused" in str(d).lower():
            return {"name": "Router", "ok": True, "detail": g}
    return {"name": "Router", "ok": False, "detail": "%s does not answer" % g}


def verif_dns():
    debut = time.monotonic()
    try:
        socket.setdefaulttimeout(DELAI_RESEAU)
        socket.getaddrinfo("github.com", 443)
        return {"name": "DNS", "ok": True, "detail": "%d ms" % ((time.monotonic() - debut) * 1000)}
    except OSError as e:
        return {"name": "DNS", "ok": False, "detail": str(e)}
    finally:
        socket.setdefaulttimeout(None)


def verif_internet():
    ok, d = _tcp("github.com", 443)
    return {"name": "Internet", "ok": ok, "detail": ("%d ms" % d) if ok else str(d)}


def verif_hdmi():
    try:
        statut = _lire("/proc/lt7911_info/status")
        l, h, f = (int(_lire("/proc/lt7911_info/" + n) or 0) for n in ("width", "height", "fps"))
    except (OSError, ValueError):
        return {"name": "Video input", "ok": False, "detail": "cannot read the HDMI chip"}
    if l and h and statut != "disappear":
        return {"name": "Video input", "ok": True, "detail": "%dx%d %d fps" % (l, h, f)}
    return {"name": "Video input", "ok": False, "detail": "no signal (%s)" % statut}


def verif_usb():
    try:
        for udc in os.listdir(RACINE + "/sys/class/udc"):
            etat = _lire("/sys/class/udc/%s/state" % udc)
            return {"name": "USB link", "ok": etat == "configured", "detail": etat}
    except OSError:
        pass
    return {"name": "USB link", "ok": False, "detail": "no USB device controller"}


def verif_ordinateur():
    try:
        h = rigel_pont.hote()
    except rigel_pont.PontErreur as e:
        return {"name": "Computer", "ok": False, "detail": str(e)}
    if not h.get("ip"):
        return {"name": "Computer", "ok": False, "detail": "none on the USB network"}
    return {"name": "Computer", "ok": True, "detail": h.get("name") or h["ip"]}


def verif_stockage():
    s = os.statvfs("/")
    libre = s.f_bavail * s.f_frsize / 1e9
    # 0,2 Go : moins, une mise à jour (53 Mo de paquet, plus son
    # dépaquetage) risque de ne plus tenir.
    return {"name": "Storage", "ok": libre >= 0.2, "detail": "%.1f GB free" % libre}


VERIFICATIONS = (verif_reseau, verif_passerelle, verif_dns, verif_internet,
                 verif_hdmi, verif_usb, verif_ordinateur, verif_stockage)


def tout():
    out = []
    for v in VERIFICATIONS:
        try:
            out.append(v())
        except Exception as e:  # une vérification cassée n'arrête pas les autres
            out.append({"name": v.__name__, "ok": False, "detail": "check failed: %s" % e})
    return out

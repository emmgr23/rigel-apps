"""Faux pont pour les tests : même protocole que server/service/rigel/pont.go
(HTTP sur socket Unix, jeton Bearer), réponses du Mac préparées d'avance."""

import http.server
import json
import os
import socketserver
import tempfile
import threading

JETON = "a" * 64

# Sorties préparées : première clé contenue dans la commande qui gagne.
SORTIES_MAC = [
    ("system_profiler", json.dumps({
        "SPHardwareDataType": [{"machine_name": "MacBook Pro", "machine_model": "MacBookPro18,2",
                                "chip_type": "Apple M1 Max", "number_processors": "proc 10:8:2",
                                "physical_memory": "64 GB", "serial_number": "SECRET"}],
        "SPSoftwareDataType": [{"os_version": "macOS 26.1 (25B78)", "local_host_name": "Emms-MacBook-Pro",
                                "uptime": "up 2:03:04:05"}],
        "SPStorageDataType": [{"_name": "Macintosh HD", "mount_point": "/System/Volumes/Data",
                               "size_in_bytes": 994662584320, "free_space_in_bytes": 312000000000}]})),
    ("pbpaste", "Rendez-vous jeudi 14 h avec l'équipe produit, salle 3."),
    ("sysctl -n kern.boottime", "{ sec = 1796200000, usec = 0 } Tue Dec  1 08:00:00 2026\n"
                                " -InternalBattery-0 (id=1234)\t82%; discharging; 5:12 remaining present: true"),
    ("sw_vers -productVersion", "26.1"),
    ("uptime", "11:02  up 2 days,  3:04, 2 users, load averages: 2.10 1.95 1.80"),
    ("df -h", "/dev/disk3s5   926Gi  614Gi  290Gi    68%    /System/Volumes/Data"),
    ("memory_pressure", "System-wide memory free percentage: 41%"),
    ("pmset -g batt", " -InternalBattery-0 (id=1234)\t82%; discharging; 5:12 remaining present: true"),
    ("pmset -g therm", "none"),
    ("ps -Ao", "  PID  %CPU    RSS COMM\n  612  38.2 912384 /Applications/Xcode.app/Contents/MacOS/Xcode\n"
               "  801  12.5 524288 /Applications/Brave Browser.app/Contents/MacOS/Brave Browser\n"
               "  455   6.1 102400 /System/Library/CoreServices/WindowServer\n"),
    ("ls -A", "Directory|0|1796100000|Projets\nRegular File|48213|1796150000|Notes.txt\n"
              "Regular File|2210000|1796160000|Capture 2026-12-01.png\n/Users/emm/Desktop"),
    ("tmutil", "Backup session status: idle\n/Volumes/Backup/2026-12-01-230512"),
    ("find-generic-password", 'keychain: "/Users/emm/Library/Keychains/login.keychain-db"\n    "acct"<blob>="emm"\n'),
    ("true", ""),
]

HOTE = {"ip": "10.47.127.100", "model": "MacBookPro18,2", "name": "MacBook Pro", "system": "macOS"}


class _Gestion(http.server.BaseHTTPRequestHandler):
    commandes = []
    questions = []
    macros_jouees = []
    accord_oui = True

    def log_message(self, *_):
        pass

    def address_string(self):
        return "pont"

    def _repondre(self, code, obj, brut=None):
        corps = brut if brut is not None else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "image/jpeg" if brut is not None else "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def _autorise(self):
        if self.headers.get("Authorization") != "Bearer " + JETON:
            self._repondre(401, {"error": "unknown app token"})
            return False
        return True

    def do_GET(self):
        if not self._autorise():
            return
        if self.path == "/v1/hote":
            self._repondre(200, HOTE)
        elif self.path.startswith("/v1/ecran/vignette"):
            # Dégradé horizontal en RGB565, avec un carré clair en haut à
            # gauche (une « fenêtre ») pour la comparaison.
            import struct
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            l, h = int(q["w"][0]), int(q["h"][0])
            px = []
            for j in range(h):
                for i in range(l):
                    v = 31 * i // max(1, l - 1)
                    if i < l // 4 and j < h // 3 and os.environ.get("FAUX_FENETRE") == "1":
                        px.append(0xFFFF)
                    else:
                        px.append((v << 11) | ((2 * v) << 5) | v)
            self._repondre(200, None, brut=struct.pack("<%dH" % len(px), *px))
        elif self.path == "/v1/ecran/capture":
            self._repondre(200, None, brut=b"\xff\xd8\xff\xe0JPEG")
        elif self.path == "/v1/macros":
            self._repondre(200, {"macros": [{"id": "ok", "name": "Valider"}]})
        elif self.path == "/v1/moi":
            self._repondre(200, {"id": "test", "permissions": []})
        else:
            self._repondre(404, {"error": "not found"})

    def do_POST(self):
        if not self._autorise():
            return
        n = int(self.headers.get("Content-Length", "0"))
        corps = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/v1/mac/exec":
            cmd = corps.get("command", "")
            _Gestion.commandes.append(cmd)
            for cle, sortie in SORTIES_MAC:
                if cle in cmd:
                    self._repondre(200, {"output": sortie, "code": 0, "ms": 42})
                    return
            self._repondre(200, {"output": "", "code": 0, "ms": 42})
        elif self.path == "/v1/accord":
            _Gestion.questions.append(corps.get("question", ""))
            self._repondre(200, {"granted": _Gestion.accord_oui})
        elif self.path == "/v1/macros/run":
            _Gestion.macros_jouees.append(corps.get("id", ""))
            self._repondre(200, {"ok": True})
        elif self.path in ("/v1/journal", "/v1/clavier/touches", "/v1/clavier/taper", "/v1/ecran/ouvrir"):
            self._repondre(200, {"ok": True})
        else:
            self._repondre(404, {"error": "not found"})


class _Serveur(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def demarrer():
    """Lance le faux pont ; règle RIGEL_PONT et RIGEL_JETON ; rend le serveur."""
    d = tempfile.mkdtemp()
    chemin = os.path.join(d, "pont.sock")
    s = _Serveur(chemin, _Gestion)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    os.environ["RIGEL_PONT"] = chemin
    os.environ["RIGEL_JETON"] = JETON
    return s

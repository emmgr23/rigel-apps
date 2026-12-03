#!/usr/bin/env python3
"""Rend l'écran d'une application dans une image PNG, sans boîtier : faux
framebuffer (fichier), faux pont, trois images de la boucle ctx.run.

    python3 tests/rendre_un.py catalogue/<app> sortie.png [rotation] [largeur_phys] [hauteur_phys] [theme]
"""

import importlib.util
import os
import sys
import tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
APPBASE = os.environ.get("APPBASE_DIR", "/home/claude/ext/apps-base")


def main():
    dossier = os.path.abspath(sys.argv[1])
    sortie = os.path.abspath(sys.argv[2])
    rotation = int(sys.argv[3]) if len(sys.argv) > 3 else 90
    pw = int(sys.argv[4]) if len(sys.argv) > 4 else 240
    ph = int(sys.argv[5]) if len(sys.argv) > 5 else 284
    theme = sys.argv[6] if len(sys.argv) > 6 else "2"

    sys.path.insert(0, ICI)
    import faux_pont

    faux_pont.demarrer()
    d = tempfile.mkdtemp()
    fb_fichier = os.path.join(d, "fb0")
    with open(fb_fichier, "wb") as f:
        f.write(b"\0" * (pw * ph * 2))
    reglages = os.path.join(d, "rigel.conf")
    with open(reglages, "w") as f:
        f.write("theme=%s\n" % theme)
    os.environ.update({"APPBASE_FB_DEVICE": fb_fichier, "APPBASE_FB_ROTATE": str(rotation),
                       "APPBASE_TOUCH_DEVICE": os.path.join(d, "absent"),
                       "RIGEL_TACHES_ETAT": os.path.join(d, "taches.json"),
                       "RIGEL_GARDIEN_ETAT": os.path.join(d, "gardien.json"),
                       "RIGEL_TROUSSEAU_ETAT": os.path.join(d, "trousseau.json"),
                       "RIGEL_QR_ETAT": os.path.join(d, "qr.json")})
    # Texte d'exemple pour l'application QR code (vérifié ensuite par zbarimg).
    with open(os.path.join(d, "qr.json"), "w") as f:
        f.write('{"text": "WIFI:T:WPA;S:Maison-5G;P:motdepasse123;;", "source": "ai", "at": 0}')
    sys.path[:0] = [dossier, APPBASE]
    import appbase

    appbase._probe_screeninfo = lambda fd: (pw, ph, 16, pw * 2)
    import rigel_ui

    rigel_ui.FICHIER_REGLAGES = reglages
    vu = {}

    def run(self, tick, fps=20.0, on_tap=None, on_swipe=None):
        for _ in range(3):
            tick(0.2)
        vu["fb"] = self.fb
        appli = os.environ.get("RENDU_TAP")
        if appli and on_tap:
            x, y = (int(v) for v in appli.split(","))
            on_tap(x, y)
            tick(0.0)

    appbase.AppContext.run = run
    os.chdir(dossier)
    spec = importlib.util.spec_from_file_location("main_appli", os.path.join(dossier, "main.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.main()

    from PIL import Image

    fb = vu["fb"]
    img = Image.new("RGB", (fb.width, fb.height))
    px = img.load()
    buf = fb._buf
    for y in range(fb.height):
        for x in range(fb.width):
            X, Y = fb._phys(x, y)
            o = (Y * fb.row_px + X) * 2
            v = buf[o] | (buf[o + 1] << 8)
            px[x, y] = (((v >> 11) & 0x1F) << 3, ((v >> 5) & 0x3F) << 2, (v & 0x1F) << 3)
    # Zone masquée de la dalle, hachurée en rouge pour la voir sur le rendu.
    if rotation in (90, 270):
        y0 = fb.height - 14 if rotation == 90 else 0
        for y in range(y0, y0 + 14):
            for x in range(0, fb.width, 3):
                px[x, y] = (120, 0, 0)
    img.resize((fb.width * 2, fb.height * 2), Image.NEAREST).save(sortie)
    print("%s %dx%d" % (os.path.basename(dossier), fb.width, fb.height))


if __name__ == "__main__":
    main()

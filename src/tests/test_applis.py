#!/usr/bin/env python3
"""Tests des applications Rigel, sur le catalogue construit
(python3 outils/empaqueter.py d'abord) :

    python3 -m unittest discover -s tests
"""

import importlib
import io
import json
import os
import sys
import tempfile
import time
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
# Dépôt publié : applications prêtes à la racine, au-dessus de src/.
_SRC = os.path.dirname(ICI)
CATALOGUE = os.path.dirname(_SRC) if os.path.basename(_SRC) == "src" else os.path.join(_SRC, "catalogue")
sys.path.insert(0, ICI)
import faux_pont  # noqa: E402

faux_pont.demarrer()


def charger(appli, module):
    """Module `module` de l'application, importé à neuf (plusieurs
    applications ont des modules de même nom)."""
    for nom in (module, "rigel_pont"):
        sys.modules.pop(nom, None)
    sys.path.insert(0, os.path.join(CATALOGUE, appli))
    try:
        return importlib.import_module(module)
    finally:
        sys.path.pop(0)


class TestPont(unittest.TestCase):
    def test_refus_sans_jeton(self):
        p = charger("depannage", "rigel_pont")
        jeton = os.environ["RIGEL_JETON"]
        os.environ["RIGEL_JETON"] = "faux"
        try:
            with self.assertRaises(p.PontErreur) as e:
                p.hote()
            self.assertIn("unknown app token", str(e.exception))
        finally:
            os.environ["RIGEL_JETON"] = jeton

    def test_repondre_outil(self):
        p = charger("depannage", "rigel_pont")
        sortie = io.StringIO()
        p.repondre_outil({"x": lambda a=1: a * 2}, io.StringIO('{"name":"x","arguments":{"a":21}}'), sortie)
        self.assertEqual(json.loads(sortie.getvalue()), {"result": 42})
        sortie = io.StringIO()
        p.repondre_outil({"x": lambda: 1}, io.StringIO('{"name":"y","arguments":{}}'), sortie)
        self.assertIn("unknown tool", json.loads(sortie.getvalue())["error"])
        sortie = io.StringIO()
        p.repondre_outil({"x": lambda: 1}, io.StringIO('{"name":"x","arguments":{"z":1}}'), sortie)
        self.assertIn("invalid arguments", json.loads(sortie.getvalue())["error"])


class TestFichiers(unittest.TestCase):
    def test_liste_et_chemins(self):
        f = charger("fichiers", "fichiers")
        l = f.lister("~/Desktop")
        self.assertEqual(l["path"], "/Users/emm/Desktop")
        self.assertEqual([e["type"] for e in l["entries"]], ["dir", "file", "file"])
        self.assertEqual(f._chemin("~"), '"$HOME"')
        self.assertEqual(f._chemin("~/a b"), '"$HOME"/\'a b\'')
        self.assertEqual(f._chemin("/tmp/x;rm"), "'/tmp/x;rm'")
        with self.assertRaises(ValueError):
            f._chemin("a\x00b")


class TestRecettes(unittest.TestCase):
    def test_perso_et_arret(self):
        r = charger("recettes", "recettes")
        os.environ["RECETTES"] = json.dumps({"ma-recette": ["echo a"], "MAUVAIS NOM": ["x"], "vide": []})
        try:
            noms = [x["name"] for x in r.lister()]
            self.assertIn("ma-recette", noms)
            self.assertNotIn("MAUVAIS NOM", noms)
            self.assertNotIn("vide", noms)
            self.assertTrue(r.lancer("backup")["ok"])
            with self.assertRaises(ValueError):
                r.lancer("inconnue")
        finally:
            del os.environ["RECETTES"]


class TestDiagnostic(unittest.TestCase):
    def setUp(self):
        self.racine = tempfile.mkdtemp()
        os.environ["RIGEL_RACINE_SYS"] = self.racine

        def ecrire(p, c):
            os.makedirs(os.path.dirname(self.racine + p), exist_ok=True)
            open(self.racine + p, "w").write(c)

        ecrire("/sys/class/thermal/thermal_zone0/temp", "48750\n")
        ecrire("/proc/meminfo", "MemTotal:  499712 kB\nMemFree: 100 kB\nMemAvailable:  299712 kB\n")
        ecrire("/proc/uptime", "93784.12 1000.0\n")
        ecrire("/proc/stat", "cpu  100 0 100 800 0 0 0 0 0 0\n")
        ecrire("/proc/lt7911_info/status", "stable")
        ecrire("/proc/lt7911_info/width", "3456")
        ecrire("/proc/lt7911_info/height", "2234")
        ecrire("/proc/lt7911_info/fps", "60")
        ecrire("/sys/class/udc/4340000.usb/state", "configured")
        ecrire("/proc/net/route", "Iface\tDestination\tGateway\nwlan0\t00000000\t0108A8C0\n")

    def tearDown(self):
        del os.environ["RIGEL_RACINE_SYS"]

    def test_diagnostic(self):
        d = charger("diagnostic", "diag")
        self.assertEqual(d._passerelle(), "192.168.8.1")
        self.assertEqual(d.verif_hdmi(), {"name": "Video input", "ok": True, "detail": "3456x2234 60 fps"})
        self.assertTrue(d.verif_usb()["ok"])
        self.assertEqual(d.verif_ordinateur()["detail"], "MacBook Pro")
        self.assertEqual(len(d.tout()), 8)


class TestDepannage(unittest.TestCase):
    def test_processus_et_filtre(self):
        d = charger("depannage", "depannage")
        p = d.processus("cpu", 3)
        self.assertEqual(p[0], {"pid": 612, "cpu_percent": 38.2, "memory_mb": 891, "name": "Xcode"})
        self.assertEqual(p[1]["name"], "Brave Browser")
        with self.assertRaises(ValueError):
            d.erreurs_recentes(5, 'x"; rm -rf ~')
        d.erreurs_recentes(5, "Xcode")
        self.assertIn("CONTAINS[c]", faux_pont._Gestion.commandes[-1])


if __name__ == "__main__":
    unittest.main()


class TestTrousseau(unittest.TestCase):
    def setUp(self):
        os.environ["RIGEL_TROUSSEAU_ETAT"] = os.path.join(tempfile.mkdtemp(), "t.json")

    def test_accord_avant_lecture(self):
        t = charger("trousseau", "trousseau")
        faux_pont._Gestion.accord_oui = False
        n = len(faux_pont._Gestion.commandes)
        with self.assertRaises(ValueError) as e:
            t.mot_de_passe("Maison-5G")
        self.assertIn("denied", str(e.exception))
        self.assertEqual(len(faux_pont._Gestion.commandes), n, "le Mac a été interrogé sans accord")
        self.assertEqual(faux_pont._Gestion.questions[-1], 'Give the password of "Maison-5G" to the AI?')
        self.assertEqual(t.lire_etat()["result"], "denied")
        faux_pont._Gestion.accord_oui = True
        r = t.mot_de_passe("Maison-5G'; rm -rf ~")
        self.assertIn("-w", faux_pont._Gestion.commandes[-1])
        self.assertIn("'Maison-5G'\"'\"'; rm -rf ~'", faux_pont._Gestion.commandes[-1])
        self.assertNotIn("password", json.dumps(t.lire_etat()))
        self.assertTrue(r["password"])

    def test_chercher_sans_accord(self):
        t = charger("trousseau", "trousseau")
        q = len(faux_pont._Gestion.questions)
        r = t.chercher("Maison-5G")
        self.assertEqual(len(faux_pont._Gestion.questions), q)
        self.assertNotIn("-w", faux_pont._Gestion.commandes[-1])
        self.assertEqual(r["accounts"], ["emm"])


class TestQr(unittest.TestCase):
    def test_encodeur_lu_par_zbar(self):
        import shutil
        import subprocess
        qr = charger("qr-code", "qr")
        if not shutil.which("zbarimg"):
            self.skipTest("zbarimg absent")
        from PIL import Image
        for texte in ("A", "https://github.com/emmgr23", "x" * 213, "Réglages été"):
            m = qr.encoder(texte)
            n = len(m) + 8
            img = Image.new("L", (n * 4, n * 4), 255)
            px = img.load()
            for r, ligne in enumerate(m):
                for c, v in enumerate(ligne):
                    if v:
                        for dy in range(4):
                            for dx in range(4):
                                px[(c + 4) * 4 + dx, (r + 4) * 4 + dy] = 0
            f = os.path.join(tempfile.mkdtemp(), "q.png")
            img.save(f)
            lu = subprocess.run(["zbarimg", "-q", "--raw", f], capture_output=True).stdout.decode().rstrip("\n")
            self.assertEqual(lu, texte)
        with self.assertRaises(ValueError):
            qr.encoder("x" * 214)

    def test_afficher_ouvre_l_ecran(self):
        os.environ["RIGEL_QR_ETAT"] = os.path.join(tempfile.mkdtemp(), "qr.json")
        p = charger("qr-code", "partage")
        r = p.afficher("https://example.com")
        self.assertTrue(r["shown"])
        self.assertEqual(p.lire()["text"], "https://example.com")


class TestVignette(unittest.TestCase):
    def test_taille_jpeg(self):
        p = charger("depannage", "rigel_pont")
        # En-tête minimal : SOI, APP0 de 16 octets, SOF0 1920 x 1080.
        jpg = (b"\xff\xd8" + b"\xff\xe0\x00\x10" + b"\0" * 14 +
               b"\xff\xc0\x00\x11\x08\x04\x38\x07\x80\x03" + b"\0" * 9)
        self.assertEqual(p.taille_jpeg(jpg), (1920, 1080))
        self.assertIsNone(p.taille_jpeg(b"\xff\xd8\xff\xe0JPEG"))
        px = p.vignette(4, 2)
        self.assertEqual(len(px), 16)


class TestMacros(unittest.TestCase):
    def test_liste_et_lecture(self):
        p = charger("boutons", "rigel_pont")
        self.assertEqual(p.macros(), [{"id": "ok", "name": "Valider"}])
        p.jouer_macro("ok")
        self.assertEqual(faux_pont._Gestion.macros_jouees[-1], "ok")

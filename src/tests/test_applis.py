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
        p = charger("fiche-materiel", "rigel_pont")
        jeton = os.environ["RIGEL_JETON"]
        os.environ["RIGEL_JETON"] = "faux"
        try:
            with self.assertRaises(p.PontErreur) as e:
                p.hote()
            self.assertIn("unknown app token", str(e.exception))
        finally:
            os.environ["RIGEL_JETON"] = jeton

    def test_repondre_outil(self):
        p = charger("fiche-materiel", "rigel_pont")
        sortie = io.StringIO()
        p.repondre_outil({"x": lambda a=1: a * 2}, io.StringIO('{"name":"x","arguments":{"a":21}}'), sortie)
        self.assertEqual(json.loads(sortie.getvalue()), {"result": 42})
        sortie = io.StringIO()
        p.repondre_outil({"x": lambda: 1}, io.StringIO('{"name":"y","arguments":{}}'), sortie)
        self.assertIn("unknown tool", json.loads(sortie.getvalue())["error"])
        sortie = io.StringIO()
        p.repondre_outil({"x": lambda: 1}, io.StringIO('{"name":"x","arguments":{"z":1}}'), sortie)
        self.assertIn("invalid arguments", json.loads(sortie.getvalue())["error"])


class TestFiche(unittest.TestCase):
    def test_sans_numero_de_serie(self):
        f = charger("fiche-materiel", "fiche").lire()
        self.assertEqual(f["model"], "MacBook Pro")
        self.assertEqual(f["volumes"][0]["free_gb"], 312.0)
        self.assertNotIn("SECRET", json.dumps(f))


class TestPresse(unittest.TestCase):
    def test_texte_hors_du_shell(self):
        presse = charger("presse-papiers", "presse")
        presse.ecrire("a'b\"c $(reboot) `id`")
        cmd = faux_pont._Gestion.commandes[-1]
        for mauvais in ("reboot", "`id`", "$("):
            self.assertNotIn(mauvais, cmd)
        self.assertEqual(presse.lire()["text"][:12], "Rendez-vous ")
        with self.assertRaises(ValueError):
            presse.ecrire("x" * 100001)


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


class TestTaches(unittest.TestCase):
    def test_validation_et_echeances(self):
        t = charger("taches", "taches")
        env = {"TACHES": json.dumps([
            {"name": "ok", "time": "03:30", "days": [0, 6], "command": "echo 1"},
            {"name": "heure", "time": "25:00", "command": "x"},
            {"name": "jours", "time": "03:30", "days": [7], "command": "x"},
            {"name": "", "time": "03:30", "command": "x"},
        ]), "MAINTENANCE": "1"}
        taches = t.lire_taches(env)
        self.assertEqual([x["name"] for x in taches], ["ok", "sunday-maintenance"])
        lundi = time.struct_time((2026, 11, 30, 3, 30, 0, 0, 334, 0))
        mardi = time.struct_time((2026, 12, 1, 3, 30, 0, 1, 335, 0))
        dimanche4 = time.struct_time((2026, 12, 6, 4, 0, 0, 6, 340, 0))
        self.assertEqual([x["name"] for x in t.dues(taches, lundi)], ["ok"])
        self.assertEqual(t.dues(taches, mardi), [])
        self.assertEqual([x["name"] for x in t.dues(taches, dimanche4)], ["sunday-maintenance"])
        self.assertEqual(t.lire_taches({"TACHES": "pas du json"}), [])

    def test_boucle_une_fois_par_minute(self):
        t = charger("taches", "taches")
        t.ETAT = os.path.join(tempfile.mkdtemp(), "etat.json")
        os.environ["TACHES"] = json.dumps([{"name": "bip", "time": time.strftime("%H:%M"), "command": "true"}])
        try:
            n = len(faux_pont._Gestion.commandes)
            t.boucle(dormir=lambda s: None, tours=3)
            self.assertEqual(faux_pont._Gestion.commandes[n:].count("true"), 1)
            self.assertEqual(t.lire_etat()["bip"]["code"], 0)
        finally:
            del os.environ["TACHES"]


class TestGardien(unittest.TestCase):
    def test_transitions(self):
        g_mod = charger("gardien", "gardien")
        journal = []
        reponses = []

        def sonder():
            r = reponses.pop(0)
            if isinstance(r, Exception):
                raise r
            return r

        g = g_mod.Gardien(15, sonder=sonder, journal=lambda m, n="info": journal.append((n, m)))
        ok = lambda boot, batt, etat="discharging": {"code": 0, "output": "{ sec = %d, usec = 0 }\n -InternalBattery-0\t%d%%; %s; 1:00 remaining" % (boot, batt, etat)}
        panne = g_mod.rigel_pont.PontErreur("cannot reach the Mac")
        reponses += [ok(1000, 50), panne, panne, panne, panne, ok(2000, 10), ok(2000, 9), ok(2000, 8, "charging")]
        for _ in range(8):
            g.tour()
        messages = [m for _, m in journal]
        self.assertEqual(sum("unreachable" in m for m in messages), 1, messages)
        self.assertTrue(any("reachable again" in m for m in messages))
        self.assertTrue(any("restarted" in m for m in messages))
        self.assertEqual(sum("battery low" in m for m in messages), 1, messages)
        self.assertTrue(g.etat["on_power"])


class TestLatence(unittest.TestCase):
    def test_resume(self):
        l = charger("latence", "latence")
        self.assertEqual(l.resume([30, 10, 20]), {"min": 10, "median": 20, "max": 30, "n": 3})
        self.assertEqual(l.resume([10, 20, 30, 40])["median"], 25)
        self.assertIsNone(l.resume([]))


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


class TestSauvegarde(unittest.TestCase):
    def test_aller_retour(self):
        racine = tempfile.mkdtemp()
        os.environ["RIGEL_RACINE_SYS"] = racine
        try:
            s = charger("sauvegarde-reglages", "sauvegarde")
            os.makedirs(racine + "/var/lib/rigel")
            os.makedirs(racine + "/etc/kvm")
            open(racine + "/var/lib/rigel/rigel.conf", "w").write("langue=fr\nluminosite=75\ntheme=2\ninconnu=x\n")
            open(racine + "/etc/kvm/rigel_timezone_mode", "w").write("manual\n")
            open(racine + "/etc/kvm/rigel_mac.json", "w").write('{"user":"emm","host_key":"SHA256:abc"}')
            e = s.exporter()
            self.assertEqual(e["screen"], {"langue": "fr", "luminosite": "75", "theme": "2"})
            self.assertEqual(e["mac_user"], "emm")
            self.assertNotIn("SHA256", json.dumps(e))
            e["screen"]["theme"] = "3"
            e["screen"]["langue"] = "../../etc"
            e["services"] = ["gardien", "../x"]
            r = s.restaurer(e)
            self.assertEqual(r["restored"], ["screen", "timezone_mode", "services", "mac_user"])
            conf = open(racine + "/var/lib/rigel/rigel.conf").read()
            self.assertIn("theme=3", conf)
            self.assertIn("langue=fr", conf)
            self.assertEqual(json.load(open(racine + "/etc/kvm/rigel_services.json")), ["gardien"])
            self.assertIn("SHA256:abc", open(racine + "/etc/kvm/rigel_mac.json").read())
            with self.assertRaises(ValueError):
                s.restaurer({"rigel_settings": 99})
        finally:
            del os.environ["RIGEL_RACINE_SYS"]


class TestEtatEtDiagnostic(unittest.TestCase):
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

    def test_etat(self):
        e = charger("etat-boitier", "etat")
        self.assertEqual(e.temperature(), 48.8)
        self.assertEqual(e.memoire(), (195, 488))
        self.assertEqual(e.duree(e.demarre_depuis()), "1d 2h")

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


class TestComparaison(unittest.TestCase):
    def test_reference_puis_fenetre(self):
        c = charger("comparaison", "comparaison")
        c.DOSSIER = tempfile.mkdtemp()
        os.environ["FAUX_FENETRE"] = "0"
        c.enregistrer("demo")
        self.assertEqual(c.lister(), ["demo"])
        self.assertEqual(c.comparer("demo")["changed_percent"], 0.0)
        os.environ["FAUX_FENETRE"] = "1"
        try:
            r = c.comparer("demo")
        finally:
            os.environ["FAUX_FENETRE"] = "0"
        # Carré clair de 12 x 9 cases sur 48 x 27, en haut à gauche ; ses
        # cases déjà claires au départ (bord gauche du dégradé, sombre) ont
        # toutes changé.
        self.assertEqual(r["regions"][0], {"x": 0.0, "y": 0.0, "w": 25.0, "h": 33.3})
        self.assertAlmostEqual(r["changed_percent"], 100.0 * 12 * 9 / (48 * 27), places=1)
        with self.assertRaises(ValueError):
            c.enregistrer("../x")


class TestVignette(unittest.TestCase):
    def test_taille_jpeg(self):
        p = charger("mini-moniteur", "rigel_pont")
        # En-tête minimal : SOI, APP0 de 16 octets, SOF0 1920 x 1080.
        jpg = (b"\xff\xd8" + b"\xff\xe0\x00\x10" + b"\0" * 14 +
               b"\xff\xc0\x00\x11\x08\x04\x38\x07\x80\x03" + b"\0" * 9)
        self.assertEqual(p.taille_jpeg(jpg), (1920, 1080))
        self.assertIsNone(p.taille_jpeg(b"\xff\xd8\xff\xe0JPEG"))
        px = p.vignette(4, 2)
        self.assertEqual(len(px), 16)

import json, os, subprocess, sys, tempfile, unittest
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("NACHT_OHNE_STIMME", "1")
from render import dinge, engine, figuren, hud, look, orte, regie, ton
from render.draw import OH, OW, PH, PW, flaeche

DEMO = os.path.join(ROOT, "tests", "fixtures", "ep_demo.json")


class RenderTests(unittest.TestCase):
    def test_orte_passen_zum_schema(self):
        names = json.load(open(os.path.join(ROOT, "schema", "backgrounds.json"), encoding="utf-8"))["backgrounds"]
        self.assertEqual(sorted(names), sorted(orte.REGISTRY))

    def test_alle_orte_zeichnen(self):
        for n, k in orte.REGISTRY.items():
            o = k()
            buf, s, c = flaeche(PW, PH)
            o.malen(c)
            o.farbe(c, 1.0)
            o.glut(c, 1.0)
            s.flush()
            self.assertGreater(int(buf[:, :, :3].mean()), 15, n)
            self.assertTrue(o.licht(1.0), n)

    def test_posen_mimik_gegenstaende(self):
        buf, s, c = flaeche(600, 1000)
        for i, p in enumerate(figuren.POSEN):
            f = figuren.Figur({"wer": "mika", "pose": p, "mimik": list(figuren.MIMIK)[i % len(figuren.MIMIK)], "haelt": sorted(figuren.GEGENSTAENDE)[i % len(figuren.GEGENSTAENDE)]})
            for k in range(20):
                f.schritt_dt(k / 30, 1 / 30)
            f.x, f.y = 300, 900
            figuren.zeichne(c, f, 1.0, "farbe")
            figuren.zeichne(c, f, 1.0, "glut")
            self.assertTrue(all(np.isfinite(v) for v in f.w.values()), p)
        s.flush()
        self.assertGreater(int(buf.sum()), 0)

    def test_pose_wechselt_weich(self):
        f = figuren.Figur({"wer": "mika"})
        f.tu({"pose": "zeigt"})
        f.schritt_dt(0, 1 / 30)
        a = f.w["n1"]
        for k in range(45):
            f.schritt_dt(k / 30, 1 / 30)
        self.assertLess(a, 40)
        self.assertAlmostEqual(f.w["n1"], 92, delta=4)

    def test_einblendungen(self):
        spec = {"regel": {"text": "Bleib nicht stehen."}, "funk": {"status": "name", "anzeige": "MIKA?"}, "funk_leer": {}, "handy": {"nachrichten": ["Hallo", {"ich": "Ja"}]},
                "uhr": {"von": "03:12", "bis": "22:00", "rueck": True}, "zahl": {"wert": "100.000 €", "zeile": "x", "bild": "geld"}, "foto": {"figuren": [{"wer": "falsch"}]}}
        self.assertEqual(set(spec), set(dinge.TYPEN))
        for typ, s in spec.items():
            buf, fl, c = flaeche(OW, OH)
            dinge.baue({"typ": typ, **s}).zeichne(c, 1.4, 0.5)
            fl.flush()
            self.assertGreater(int(buf.sum()), 1000, typ)

    def test_untertitel_hoechstens_drei_woerter(self):
        for g in hud.gruppen([(w, 0, 1) for w in "Zähle nie die Stufen im Schacht. Regel sieben!".split()]):
            self.assertLessEqual(len(g), 3)

    def test_wortanker(self):
        w = [(x, i, i + 1) for i, x in enumerate("Rohr eins tropft. Rohr zwei tropft.".split())]
        self.assertEqual(regie.finde(w, "Rohr zwei"), 3)
        self.assertEqual(regie.finde(w, "tropft", 3), 5)
        self.assertIsNone(regie.finde(w, "Tür"))

    def test_uhr_und_restzeit(self):
        self.assertEqual(hud.zeit_text(regie.minuten("03:12")), "03:12")
        self.assertEqual(hud.rest_text(regie.minuten("22:00")), "NOCH 8:00 STUNDEN")

    def test_licht_schaukelt_sich_nicht_auf(self):
        """Szene ohne Lichtkegel darf ueber viele Bilder nicht heller werden."""
        ep = json.load(open(DEMO, encoding="utf-8"))
        ep["szenen"] = [{"id": "s1", "ort": "leitstelle", "dauer": 3, "figuren": [], "beats": []}]
        del ep["wahl"]
        plan = regie.plane(ep, stimme=False)
        m = [float(fr[:, :, :3].mean()) for _, fr in engine.bilder_szene(plan["szenen"][0], plan, {2, 80})]
        self.assertLess(abs(m[1] - m[0]), 6)

    def test_kurzes_video(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "t.mp4")
            r = engine.render_episode(DEMO, out, voice=False, limit_seconds=2, log=lambda *a: None)
            self.assertEqual(r["frames"], 60)
            info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "csv=p=0", out], capture_output=True, text=True).stdout
            self.assertIn("1080,1920", info)
            self.assertIn("audio", info)

    def test_ton(self):
        m = ton.mische(4, [], [(0.5, n, 1, 0) for n in ton.EFFEKTE], [(0, 0), (2, 3)], [(1.0, 0.5)], [(2, 3)])
        self.assertEqual(m.shape[1], 2)
        self.assertTrue(np.isfinite(m).all())
        self.assertLessEqual(float(np.abs(m).max()), 1.0)

    def test_stellschrauben_begrenzt(self):
        self.assertEqual(look.load("/nicht/da.json")["untertitel_y"], 350)
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "s.json")
            json.dump({"look": {"zoom_ruck": {"wert": 9}, "nebel": {"wert": "x"}}}, open(f, "w"))
            d = look.load(f)
        self.assertEqual(d["zoom_ruck"], 0.12)
        self.assertEqual(d["nebel"], 1.0)


if __name__ == "__main__":
    unittest.main()

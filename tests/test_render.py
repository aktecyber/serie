import json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from render import captions, backgrounds, engine


class RenderTests(unittest.TestCase):
    def test_caption_groups_max_three_words(self):
        words = captions.words_timing("Zähle nie die Stufen im Schacht. Regel sieben!", 0, 5)
        for g in captions.groups(words):
            self.assertLessEqual(len(g), 3)

    def test_backgrounds_match_schema(self):
        names = json.load(open(os.path.join(ROOT, "schema", "backgrounds.json"), encoding="utf-8"))
        names = [n for n in (names if isinstance(names, list) else names.get("backgrounds", names)) if not str(n).startswith("_")]
        for n in names:
            self.assertIn(n, backgrounds.REGISTRY)

    def test_short_render(self):
        ep = os.path.join(ROOT, "tests", "fixtures", "ep_demo.json")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "t.mp4")
            r = engine.render_episode(ep, out, voice=False, limit_seconds=2, log=lambda *a: None)
            self.assertEqual(r["frames"], 60)
            info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height",
                                   "-of", "csv=p=0", out], capture_output=True, text=True).stdout
            self.assertIn("1080,1920", info)

    def test_look_defaults_and_clamp(self):
        from render import look
        d = look.load("/nonexistent.json")
        self.assertEqual(d["untertitel_y"], 0.667)
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "s.json")
            json.dump({"look": {"zoom_ruck": {"wert": 9}, "nebel": {"wert": "x"}}}, open(f, "w"))
            d = look.load(f)
        self.assertEqual(d["zoom_ruck"], 0.12)      # auf max begrenzt
        self.assertEqual(d["nebel"], 1.0)           # ungueltig -> Standard

    def test_caption_position_changes_frame(self):
        import numpy as np
        words = captions.words_timing("Test", 0, 2)
        a = np.zeros((1920, 1080, 3), np.uint8); b = a.copy()
        captions.CaptionTrack(words).draw(a, 1.0, 1280, 124)
        captions.CaptionTrack(words).draw(b, 1.0, 900, 124)
        self.assertFalse((a == b).all())
    def test_new_overlays_draw(self):
        import numpy as np
        from render import overlays as O
        for spec in ({"type": "zahl", "wert": "03:12", "zeile": "Test"},
                     {"type": "funk_display", "zeit": "03:12"},
                     {"type": "nachricht", "absender": "X", "text": "Hallo"}):
            fr = np.zeros((1920, 1080, 3), np.uint8)
            O.build(spec).draw(fr, 1.0, 3.0)
            self.assertGreater(int(fr.sum()), 0)

    def test_camera_variants_differ(self):
        a = engine.shots_for("x", 3, "normal", 500, 1.0, "nah")
        b = engine.shots_for("x", 3, "normal", 500, 1.0, "weit")
        self.assertGreater(a[0][2], b[0][2])


if __name__ == "__main__":
    unittest.main()

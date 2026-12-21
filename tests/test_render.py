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


if __name__ == "__main__":
    unittest.main()

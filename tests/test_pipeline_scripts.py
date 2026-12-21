import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import fetch_comments  # noqa: E402
import guard_check  # noqa: E402

GUARD = json.loads((ROOT / "techniker_guard.json").read_text(encoding="utf-8"))


class CommentTests(unittest.TestCase):
    def test_winner_is_most_liked_valid_comment(self):
        items = json.loads((ROOT / "tests/fixtures/comments_sample.json").read_text(encoding="utf-8"))["items"]
        res = fetch_comments.evaluate(fetch_comments.to_comments(items), ["Bruder", "Agent"])
        self.assertEqual(res["winner"], "Agent")  # 41 Likes schlagen 12
        self.assertEqual(res["valid_comments"], 4)  # Mehrdeutiger, "tolle Serie" und "Agentur" zaehlen nicht
        self.assertFalse(res["low_confidence"])

    def test_too_few_votes_falls_back(self):
        res = fetch_comments.evaluate([("Bruder", 5)], ["Bruder", "Agent"])
        self.assertTrue(res["low_confidence"])
        self.assertEqual(res["fallback"], "autor_entscheidet")

    def test_tie_has_no_winner(self):
        res = fetch_comments.evaluate([("Bruder", 5), ("Agent", 5), ("bruder", 0), ("agent", 0)], ["Bruder", "Agent"])
        self.assertIsNone(res["winner"])
        self.assertEqual(res["fallback"], "autor_entscheidet")

    def test_no_votes(self):
        res = fetch_comments.evaluate([("hallo", 3)], ["Bruder", "Agent"])
        self.assertIsNone(res["winner"])

    def test_cli_offline(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "v.json"
            r = subprocess.run(
                [sys.executable, str(ROOT / "scripts/fetch_comments.py"),
                 "--fixture", str(ROOT / "tests/fixtures/comments_sample.json"),
                 "--options", "Bruder,Agent", "--out", str(out)],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["winner"], "Agent")
            self.assertNotIn("author", out.read_text(encoding="utf-8").lower())


class GuardTests(unittest.TestCase):
    def test_allowed_change_passes(self):
        self.assertEqual(guard_check.check(["scripts/render.py", "tests/test_x.py"], GUARD), [])

    def test_protected_files_blocked(self):
        for f in ["scripts/upload_youtube.py", "techniker_guard.json", ".claude/agents/techniker.md",
                  ".github/workflows/upload.yml", "scripts/guard_check.py", ".claude/CLAUDE.md"]:
            self.assertTrue(guard_check.check([f], GUARD), f)

    def test_outside_area_blocked(self):
        self.assertTrue(guard_check.check(["story/bible.md"], GUARD))
        self.assertTrue(guard_check.check([".claude/agents/produzent.md"], GUARD))


if __name__ == "__main__":
    unittest.main()

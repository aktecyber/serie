import json
import os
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


class FolgenPruefung(unittest.TestCase):
    def _ep(self):
        import json
        return json.load(open(os.path.join(ROOT, "tests", "fixtures", "ep_demo.json"), encoding="utf-8"))

    def test_demo_ist_technisch_ok(self):
        import validate_scene as V
        self.assertEqual(V.technik(self._ep()), [])

    def test_beispiel_ist_technisch_ok(self):
        import validate_scene as V
        with open(os.path.join(ROOT, "schema", "beispiel.json"), encoding="utf-8") as f:
            self.assertEqual(V.technik(json.load(f)), [])

    def test_findet_fehler(self):
        import validate_scene as V
        for aendere, wort in ((lambda e: e["szenen"][0]["beats"].append({"bei": "Banane"}), "Banane"), (lambda e: e["szenen"][0].update(ort="mond"), "mond"),
                              (lambda e: e["szenen"][0]["beats"][0].update(pose="fliegt"), "fliegt"), (lambda e: e["szenen"][1].update(rohr4="augen"), "rohr4"),
                              (lambda e: e["szenen"][0].update(text="Um 3 Uhr klopft es. Dreh dich um. Klopfen."), "Zahlen"), (lambda e: e["wahl"].update(optionen=["a"]), "wahl")):
            e = self._ep()
            aendere(e)
            f = V.technik(e)
            self.assertTrue(any(wort in x for x in f), (wort, f))

    def test_dramaturgie_lehnt_magere_folge_ab(self):
        import validate_scene as V
        f = V.dramaturgie(self._ep(), "/tmp/EP01.json")
        self.assertTrue(any("Woerter" in x for x in f))
        self.assertTrue(any("Beats" in x for x in f))

    def test_ich_form_verboten(self):
        import validate_scene as V
        e = self._ep()
        e["szenen"][0]["text"] = "Ich gehe los."
        self.assertTrue(any("Du-Form" in x for x in V.dramaturgie(e, "/tmp/EP01.json")))


class KommentarNachtrag(unittest.TestCase):
    def test_ziel_ist_letztes_nicht_ersetztes_video(self):
        import kommentar_nachtragen as K
        d = {"episodes": [{"episode": 1, "video_id": "a", "ersetzt": True}, {"episode": 1, "video_id": "b"}]}
        self.assertEqual(K.ziel(d), ("b", 1))
        self.assertEqual(K.ziel(d, "x", "2"), ("x", 2))
        self.assertEqual(K.ziel({}), (None, None))

    def test_erkennt_eigenen_kommentar(self):
        import kommentar_nachtragen as K
        i = [{"snippet": {"topLevelComment": {"snippet": {"authorChannelId": {"value": "UC1"}}}}}]
        self.assertTrue(K.schon_da(i, "UC1"))
        self.assertFalse(K.schon_da(i, "UC2"))


class ProduktionsSperren(unittest.TestCase):
    def test_bildfehler(self):
        import produce as P
        self.assertEqual(P.bildfehler(None, [60, 70, 80]), [])
        self.assertEqual(P.bildfehler(None, [60, 230, 80]), [])          # einzelner Blitz ist erlaubt
        self.assertTrue(P.bildfehler(None, [60, 230, 240, 80])[0].startswith("ueberstrahlt"))
        self.assertTrue(P.bildfehler(None, [60, 2, 1])[0].startswith("schwarz"))

    def test_duenne_folge_hat_zu_viele_maengel(self):
        import produce as P
        with open(os.path.join(ROOT, "tests", "fixtures", "ep_demo.json"), encoding="utf-8") as f:
            self.assertGreater(len(P.qualitaet(json.load(f))), P.MAX_MAENGEL)

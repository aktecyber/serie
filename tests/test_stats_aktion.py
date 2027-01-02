import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import fetch_stats  # noqa: E402
import video_aktion  # noqa: E402


class StatsTests(unittest.TestCase):
    def test_build_from_fixture(self):
        item = json.loads((ROOT / "tests/fixtures/video_stats_sample.json").read_text(encoding="utf-8"))
        now = datetime(2026, 12, 22, 6, 0, tzinfo=timezone.utc)
        res = fetch_stats.build("TESTVIDEO01", item, now)
        self.assertTrue(res["visible"])
        self.assertEqual(res["views"], 5230)
        self.assertEqual(res["age_hours"], 22.0)

    def test_private_video_is_not_visible(self):
        res = fetch_stats.build("X", None, datetime.now(timezone.utc))
        self.assertFalse(res["visible"])
        self.assertEqual(res["views"], 0)


class AktionTests(unittest.TestCase):
    def _run(self, aktion, published):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "a.json").write_text(json.dumps(aktion), encoding="utf-8")
            (d / "p.json").write_text(json.dumps(published), encoding="utf-8")
            old = (video_aktion.AKTION, video_aktion.PUBLISHED)
            video_aktion.AKTION, video_aktion.PUBLISHED = d / "a.json", d / "p.json"
            try:
                video_aktion.main()
            finally:
                video_aktion.AKTION, video_aktion.PUBLISHED = old

    def test_deleting_is_not_allowed(self):
        with self.assertRaises(video_aktion.AktionError):
            self._run({"aktion": "loeschen", "video_id": "A"}, {"video_id": "A"})

    def test_only_last_video(self):
        with self.assertRaises(video_aktion.AktionError):
            self._run({"aktion": "privat", "video_id": "ALT"}, {"video_id": "NEU"})

    def _folge(self, n=5):
        return {"video_id": f"v{n}", "episode": 3, "episodes": [{"episode": 2, "video_id": "x", "privacy": "public"}] + [
            {"episode": 3, "video_id": f"v{i}", "privacy": "private", "ersetzt": True, "ersetzt_am": "t", "grund": "g"} for i in range(1, n)]
            + [{"episode": 3, "video_id": f"v{n}", "privacy": "public"}]}

    def test_beste_bleibt_rest_privat(self):
        pub, rufe = self._folge(), []
        video_aktion.beste(pub, {"folge": 3, "video_id": "v2"}, lambda v, z: rufe.append((v, z)) or "ok")
        self.assertEqual(rufe[0], ("v2", "public"))
        self.assertEqual(sorted(rufe[1:]), [(v, "private") for v in ("v1", "v3", "v4", "v5")])
        self.assertEqual([e["video_id"] for e in pub["episodes"] if not e.get("ersetzt")], ["x", "v2"])
        self.assertEqual(pub["video_id"], "v2")

    def test_beste_erst_ab_fuenf_und_nur_eigene(self):
        for pub, vid in ((self._folge(4), "v2"), (self._folge(), "x")):
            with self.assertRaises(video_aktion.AktionError):
                self._run({"aktion": "beste", "folge": 3, "video_id": vid}, pub)


class BesteFassungTests(unittest.TestCase):
    def test_hoechste_aufrufzahl_gewinnt(self):
        import beste_fassung
        pub = {"episodes": [{"episode": 1, "video_id": v} for v in "ab"]}
        st = [{"video_id": v, "visible": True, "views": n, "likes": 0, "age_hours": h} for v, n, h in (("a", 1, 2), ("a", 60, 21), ("a", 110, 45), ("b", 68, 21))]
        self.assertEqual(beste_fassung.waehle(1, pub, st)["beste"], "a")
        self.assertIsNone(beste_fassung.waehle(1, pub, st[:3])["beste"])



class AnalyticsTests(unittest.TestCase):
    def test_build_and_retention(self):
        import fetch_analytics
        f = json.loads((ROOT / "tests/fixtures/analytics_sample.json").read_text(encoding="utf-8"))
        res = fetch_analytics.build(f["video_id"], f["summary"], f["retention"]["rows"])
        self.assertTrue(res["available"])
        self.assertEqual(res["views"], 5230)
        self.assertEqual(res["averageViewPercentage"], 51.2)
        self.assertEqual(res["retention"]["groesster_einbruch_bei"], 0.29)

    def test_alle_holt_auch_ersetzte_und_behaelt_alte_werte(self):
        import fetch_analytics
        from datetime import date
        pub = {"episodes": [{"episode": 1, "video_id": "alt", "time": "2026-12-01T06:00:00Z"}, {"episode": 2, "video_id": "a", "time": "2026-12-30T06:00:00Z", "ersetzt": True},
                            {"episode": 2, "video_id": "b", "time": "2027-01-01T06:00:00Z"}]}
        rufe = []
        res = fetch_analytics.alle(pub, {"a": {"available": True, "views": 5}}, lambda v, s: rufe.append(v) or {"video_id": v, "available": False}, date(2027, 1, 2))
        self.assertEqual(rufe, ["a", "b"])
        self.assertEqual(res["a"]["views"], 5)
        self.assertEqual(res["b"]["upload_nr"], 2)

    def test_unavailable_when_no_rows(self):
        import fetch_analytics
        self.assertFalse(fetch_analytics.build("X", {"rows": [], "columnHeaders": []}, [])["available"])


if __name__ == "__main__":
    unittest.main()

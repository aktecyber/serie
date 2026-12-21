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



class AnalyticsTests(unittest.TestCase):
    def test_build_and_retention(self):
        import fetch_analytics
        f = json.loads((ROOT / "tests/fixtures/analytics_sample.json").read_text(encoding="utf-8"))
        res = fetch_analytics.build(f["video_id"], f["summary"], f["retention"]["rows"])
        self.assertTrue(res["available"])
        self.assertEqual(res["views"], 5230)
        self.assertEqual(res["averageViewPercentage"], 51.2)
        self.assertEqual(res["retention"]["groesster_einbruch_bei"], 0.29)

    def test_unavailable_when_no_rows(self):
        import fetch_analytics
        self.assertFalse(fetch_analytics.build("X", {"rows": [], "columnHeaders": []}, [])["available"])


if __name__ == "__main__":
    unittest.main()

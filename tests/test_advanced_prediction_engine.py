import unittest

from advanced_prediction_engine import estimate_match_intelligence


class AdvancedPredictionEngineTests(unittest.TestCase):
    def _played(self, count=5):
        rows = []
        for index in range(count):
            rows.append({
                "date": f"2026-10-{index + 1:02d}",
                "home": "Home FC",
                "away": f"Opponent {index}",
                "home_goals": 2,
                "away_goals": 0,
            })
            rows.append({
                "date": f"2026-10-{index + 1:02d}",
                "home": f"Opponent {index}",
                "away": "Away FC",
                "home_goals": 0,
                "away_goals": 1,
            })
        return rows

    def test_requires_five_home_and_away_matches(self):
        result = estimate_match_intelligence(
            "Home FC", "Away FC", {}, {}, self._played(count=4)
        )
        self.assertFalse(result["available"])
        self.assertIn("almeno 5 partite", result["reason"])

    def test_allows_model_with_five_matches_at_each_venue(self):
        result = estimate_match_intelligence(
            "Home FC", "Away FC", {}, {}, self._played(count=5)
        )
        self.assertTrue(result["available"])
        self.assertEqual(result["sample_matches"], 5)
        self.assertIn("Over 1.5", result["markets"])

    def test_duplicate_provider_rows_do_not_inflate_sample(self):
        rows = self._played(count=4)
        duplicates = [dict(row) for row in rows]
        rows.extend(duplicates)
        result = estimate_match_intelligence("Home FC", "Away FC", {}, {}, rows)
        self.assertFalse(result["available"])
        self.assertEqual(result["home_profile"]["recent_count"], 4)
        self.assertEqual(result["away_profile"]["recent_count"], 4)


if __name__ == "__main__":
    unittest.main()

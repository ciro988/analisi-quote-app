import unittest
from unittest.mock import patch

from elevenfooty_helpers import fair_odds, latest_release, MAX_RELEASE_AGE_DAYS


class ElevenFootyHelperTests(unittest.TestCase):
    def test_fair_odds(self):
        self.assertEqual(fair_odds(50), 2.0)
        self.assertIsNone(fair_odds(0))
        self.assertIsNone(fair_odds(120))

    def test_stale_release_is_not_fresh(self):
        payload = {
            "tag_name": "old-release",
            "published_at": "2026-01-01T00:00:00Z",
            "assets": [],
            "html_url": "https://github.com/fm-devlab/11footy-dataset/releases",
        }
        with patch("elevenfooty_helpers._get_json", return_value=payload):
            result = latest_release()
        self.assertFalse(result["fresh"])
        self.assertGreater(result["age_days"], MAX_RELEASE_AGE_DAYS)

    def test_competitions_are_scoped(self):
        from elevenfooty_helpers import COMPETITION_ASSETS
        self.assertEqual(len(COMPETITION_ASSETS), 8)
        self.assertIn("Serie A", COMPETITION_ASSETS)
        self.assertIn("Conference League", COMPETITION_ASSETS)


if __name__ == "__main__":
    unittest.main()

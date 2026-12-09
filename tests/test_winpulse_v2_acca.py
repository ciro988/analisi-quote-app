import unittest
import pandas as pd
from winpulse.acca import build_auto_candidates


class AutomaticAccumulatorTests(unittest.TestCase):
    def test_scans_all_competitions_and_explains_eligible_match(self):
        results = pd.DataFrame([
            {"date": "2026-10-01", "home": "Home FC", "away": "Away FC", "ft_home": 2, "ft_away": 0},
            {"date": "2026-10-08", "home": "Home FC", "away": "Other A", "ft_home": 1, "ft_away": 0},
            {"date": "2026-10-15", "home": "Other B", "away": "Away FC", "ft_home": 0, "ft_away": 1},
            {"date": "2026-10-22", "home": "Home FC", "away": "Other C", "ft_home": 2, "ft_away": 1},
            {"date": "2026-10-29", "home": "Other D", "away": "Away FC", "ft_home": 0, "ft_away": 2},
            {"date": "2026-11-05", "home": "Home FC", "away": "Other E", "ft_home": 3, "ft_away": 0},
            {"date": "2026-11-12", "home": "Other F", "away": "Away FC", "ft_home": 1, "ft_away": 2},
            {"date": "2026-11-19", "home": "Home FC", "away": "Other G", "ft_home": 1, "ft_away": 0},
            {"date": "2026-11-26", "home": "Other H", "away": "Away FC", "ft_home": 0, "ft_away": 1},
            {"date": "2026-12-03", "home": "Home FC", "away": "Other I", "ft_home": 2, "ft_away": 0},
            {"date": "2026-12-04", "home": "Other J", "away": "Away FC", "ft_home": 0, "ft_away": 1},
        ])
        table = pd.DataFrame([
            {"Squadra": "Home FC", "PG": 5, "GF": 9, "GS": 1},
            {"Squadra": "Away FC", "PG": 5, "GF": 5, "GS": 1},
        ])
        fixtures = pd.DataFrame([{"date": "2026-12-09", "time": "20:45", "home": "Home FC", "away": "Away FC"}])
        result = build_auto_candidates([
            {"competition": "Serie A", "results": results, "fixtures": fixtures, "table": table},
            {"competition": "Champions League", "results": results, "fixtures": fixtures, "table": table},
        ], min_probability=55)
        self.assertEqual(result["examined"], 2)
        self.assertGreaterEqual(len(result["candidates"]), 1)
        self.assertIn("Spiegazione", result["candidates"][0])
        self.assertIn("Serie A", [x["Competizione"] for x in result["candidates"]])

    def test_empty_fixture_sources_return_no_suggestions(self):
        result = build_auto_candidates([{
            "competition": "Ligue 1", "results": pd.DataFrame(),
            "fixtures": pd.DataFrame(), "table": pd.DataFrame()
        }])
        self.assertEqual(result["examined"], 0)
        self.assertEqual(result["candidates"], [])


if __name__ == "__main__":
    unittest.main()

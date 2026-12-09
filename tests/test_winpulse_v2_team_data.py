import unittest
import pandas as pd

from winpulse.team_data import team_match_frame, summarize_team_matches, split_team_matches


class TeamDataTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"match_id": 1, "local_date": "2026-09-01", "home_team": "Alpha", "away_team": "Beta",
             "home_goals": 2, "away_goals": 1, "home_corners": 6, "away_corners": 3},
            {"match_id": 2, "local_date": "2026-09-08", "home_team": "Gamma", "away_team": "Alpha",
             "home_goals": 0, "away_goals": 0, "home_corners": None, "away_corners": 5},
            {"match_id": 3, "local_date": "2026-09-15", "home_team": "Alpha", "away_team": "Delta",
             "home_goals": 1, "away_goals": 3, "home_corners": 4, "away_corners": 7},
        ]

    def test_team_matches_normalize_home_and_away(self):
        frame = team_match_frame(self.rows, "Alpha")
        self.assertEqual(len(frame), 3)
        self.assertEqual(set(frame["Sede"]), {"Casa", "Trasferta"})
        self.assertEqual(frame.iloc[0]["Avversaria"], "Delta")

    def test_missing_corners_are_not_counted_as_zero(self):
        frame = team_match_frame(self.rows, "Alpha")
        summary = summarize_team_matches(frame)
        self.assertEqual(summary["corners_for_sample"], 3)
        self.assertEqual(summary["corners_for"], 5.0)

    def test_home_and_away_splits(self):
        frame = team_match_frame(self.rows, "Alpha")
        split = split_team_matches(frame)
        self.assertEqual(split["Casa"]["matches"], 2)
        self.assertEqual(split["Trasferta"]["matches"], 1)
        self.assertEqual(split["Casa"]["wins"], 1)
        self.assertEqual(split["Casa"]["losses"], 1)

    def test_unknown_team_returns_empty_frame(self):
        self.assertTrue(team_match_frame(self.rows, "Unknown").empty)


if __name__ == "__main__":
    unittest.main()

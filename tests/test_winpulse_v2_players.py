import unittest
from winpulse.player_data import summarize_player_history, player_market_frame


class PlayerDataTests(unittest.TestCase):
    def test_player_totals_aggregate_real_match_rows(self):
        rows = [
            {"player_id": 1, "player": "Mario Rossi", "team": "Alpha", "goals": 1, "assists": 0, "minutes_played": 90, "shots": 3, "shots_on_target": 1},
            {"player_id": 1, "player": "Mario Rossi", "team": "Alpha", "goals": 0, "assists": 1, "minutes_played": 75, "shots": 2, "shots_on_target": 1},
        ]
        result = summarize_player_history(rows)
        self.assertEqual(len(result), 1)
        self.assertEqual(int(result.iloc[0]["Presenze"]), 2)
        self.assertEqual(result.iloc[0]["Gol"], 1)
        self.assertEqual(result.iloc[0]["Assist"], 1)
        self.assertEqual(result.iloc[0]["Minuti"], 165)

    def test_missing_stats_remain_missing_not_zero(self):
        rows = [{"player_id": 2, "player": "Luca Bianchi", "team": "Beta", "goals": None}]
        result = summarize_player_history(rows)
        self.assertTrue(result.iloc[0]["Assist"] is None or str(result.iloc[0]["Assist"]) == "nan")
        self.assertTrue(result.iloc[0]["Gol"] is None or str(result.iloc[0]["Gol"]) == "nan")

    def test_empty_player_data_is_empty(self):
        self.assertTrue(summarize_player_history([]).empty)
        self.assertTrue(player_market_frame([]).empty)


if __name__ == "__main__":
    unittest.main()

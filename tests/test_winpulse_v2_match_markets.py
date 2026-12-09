import unittest
from winpulse.match_markets import analyze_match_team_markets


class MatchMarketTests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for i in range(8):
            self.rows.append({
                "home_team":"Udinese","away_team":f"Opponent H{i}",
                "home_corners":5+i%2,"away_corners":4,
                "home_shots":13+i%3,"away_shots":9,
                "home_shots_on_target":5,"away_shots_on_target":3,
                "home_yellow_cards":2,"away_yellow_cards":3,
                "home_fouls":12,"away_fouls":14,
            })
            self.rows.append({
                "home_team":f"Opponent A{i}","away_team":"Frosinone",
                "home_corners":5,"away_corners":4+i%2,
                "home_shots":10,"away_shots":11+i%3,
                "home_shots_on_target":3,"away_shots_on_target":4,
                "home_yellow_cards":3,"away_yellow_cards":2,
                "home_fouls":14,"away_fouls":12,
            })

    def test_corner_and_shot_markets_have_probability_and_samples(self):
        result = analyze_match_team_markets("Udinese", "Frosinone", self.rows)
        corners = result["availability"]["Calci d'angolo"]
        shots = result["availability"]["Tiri totali"]
        self.assertTrue(corners["available"])
        self.assertTrue(shots["available"])
        self.assertGreater(corners["expected_total"], 0)
        self.assertTrue(any(x["Mercato"] == "Calci d'angolo Over 8.5" for x in result["markets"]))
        self.assertTrue(all(0 <= x["Probabilità %"] <= 100 for x in result["markets"]))

    def test_missing_stats_are_not_fabricated(self):
        result = analyze_match_team_markets("Udinese", "Frosinone", [])
        self.assertFalse(result["availability"]["Calci d'angolo"]["available"])
        self.assertEqual(result["markets"], [])


if __name__ == "__main__":
    unittest.main()

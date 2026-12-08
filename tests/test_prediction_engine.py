import unittest

from prediction_engine import estimate_match, market_recommendation, shortlist_matches


class PredictionEngineTests(unittest.TestCase):
    def setUp(self):
        self.home = {"PG": 20, "GF": 40, "GS": 20}
        self.away = {"PG": 20, "GF": 20, "GS": 40}

    def test_probabilities_are_bounded_and_1x2_sums_to_100(self):
        result = estimate_match(self.home, self.away)
        self.assertTrue(result["available"])
        self.assertAlmostEqual(result["1"] + result["X"] + result["2"], 100.0, places=1)
        for key in ("over_1_5", "over_2_5", "over_3_5", "btts_yes"):
            self.assertGreaterEqual(result[key], 0)
            self.assertLessEqual(result[key], 100)

    def test_insufficient_data_is_not_replaced_with_fake_values(self):
        result = estimate_match({"PG": 2, "GF": 3, "GS": 1}, self.away)
        self.assertFalse(result["available"])

    def test_missing_goal_stats_are_not_treated_as_zero(self):
        result = estimate_match({"PG": 20, "GF": 30}, self.away)
        self.assertFalse(result["available"])
        self.assertIn("non validi", result["reason"])

    def test_invalid_or_negative_stats_are_rejected(self):
        invalid_rows = [
            {"PG": 20, "GF": -1, "GS": 20},
            {"PG": 20, "GF": "dato assente", "GS": 20},
            {"PG": float("nan"), "GF": 20, "GS": 20},
        ]
        for row in invalid_rows:
            with self.subTest(row=row):
                self.assertFalse(estimate_match(row, self.away)["available"])

    def test_unsupported_market_is_explicit(self):
        result = market_recommendation("Cartellino Giallo", "A", "B", self.home, self.away)
        self.assertFalse(result["supported"])
        self.assertIsNone(result["probability"])

    def test_shortlist_has_at_most_one_pick_per_match(self):
        rows = shortlist_matches([
            {"home_name": "A", "away_name": "B", "home_stats": self.home, "away_stats": self.away},
            {"home_name": "C", "away_name": "D", "home_stats": self.home, "away_stats": self.away},
        ], min_probability=50, limit=4)
        self.assertEqual(len({x["match"] for x in rows}), len(rows))
        self.assertLessEqual(len(rows), 4)


if __name__ == "__main__":
    unittest.main()


class OddsHelperTests(unittest.TestCase):
    def setUp(self):
        from odds_helpers import odds_api_double_chance_candidates, build_double_chance_accumulator
        self.candidates_fn = odds_api_double_chance_candidates
        self.accumulator_fn = build_double_chance_accumulator

    def test_derives_margin_free_double_chance_from_complete_h2h(self):
        event = {
            "home_team": "Home FC",
            "away_team": "Away FC",
            "commence_time": "2026-12-09T20:00:00Z",
            "bookmakers": [{
                "title": "ExampleBook",
                "markets": [{
                    "key": "h2h",
                    "outcomes": [
                        {"name": "Home FC", "price": 2.0},
                        {"name": "Draw", "price": 3.5},
                        {"name": "Away FC", "price": 4.0},
                    ],
                }],
            }],
        }
        rows = self.candidates_fn([event], start_date="2026-12-08")
        self.assertEqual({row["Selezione"] for row in rows}, {"1X", "12", "X2"})
        self.assertTrue(all(row["Quota"] > 1 for row in rows))
        self.assertTrue(all("teorica" in row["Categoria"].lower() for row in rows))

    def test_does_not_invent_double_chance_when_draw_is_missing(self):
        event = {
            "home_team": "Home FC",
            "away_team": "Away FC",
            "commence_time": "2026-12-09T20:00:00Z",
            "bookmakers": [{
                "title": "ExampleBook",
                "markets": [{
                    "key": "h2h",
                    "outcomes": [
                        {"name": "Home FC", "price": 2.0},
                        {"name": "Away FC", "price": 4.0},
                    ],
                }],
            }],
        }
        self.assertEqual(self.candidates_fn([event]), [])

    def test_accumulator_calculates_stake_return_for_up_to_four_matches(self):
        events = []
        for index in range(4):
            events.append({
                "home_team": f"Home {index}",
                "away_team": f"Away {index}",
                "commence_time": f"2026-12-{9 + index:02d}T20:00:00Z",
                "bookmakers": [{
                    "title": "ExampleBook",
                    "markets": [{
                        "key": "h2h",
                        "outcomes": [
                            {"name": f"Home {index}", "price": 2.0},
                            {"name": "Draw", "price": 3.5},
                            {"name": f"Away {index}", "price": 4.0},
                        ],
                    }],
                }],
            })
        rows = self.candidates_fn(events)
        result = self.accumulator_fn(rows, 10.0, max_legs=4)
        self.assertIsNotNone(result)
        self.assertEqual(result["Numero partite"], 4)
        self.assertAlmostEqual(result["Ritorno lordo teorico"], 10.0 * result["Quota complessiva equa"], places=2)


if __name__ == "__main__":
    unittest.main()

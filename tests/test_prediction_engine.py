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
        self.assertEqual(result["Ritorno lordo teorico"], round(10.0 * result["Quota complessiva equa"], 2))


    def test_manual_accumulator_multiplies_user_selected_real_1x2_odds(self):
        events = []
        for index in range(3):
            events.append({
                "home_team": f"Casa {index}",
                "away_team": f"Ospite {index}",
                "commence_time": f"2026-12-{9 + index:02d}T20:00:00Z",
                "bookmakers": [{
                    "title": "Bookmaker reale",
                    "markets": [{
                        "key": "h2h",
                        "outcomes": [
                            {"name": f"Casa {index}", "price": 2.0},
                            {"name": "Draw", "price": 3.5},
                            {"name": f"Ospite {index}", "price": 4.0},
                        ],
                    }],
                }],
            })
        from odds_helpers import odds_api_match_outcome_candidates, calculate_manual_accumulator
        rows = odds_api_match_outcome_candidates(events)
        self.assertEqual(len(rows), 9)
        legs = [next(row for row in rows if row["ID partita"].startswith(f"2026-12-{9+i:02d}|") and row["Selezione"].startswith("1 —")) for i in range(3)]
        result = calculate_manual_accumulator(legs, 10.0)
        self.assertEqual(result["Numero eventi"], 3)
        self.assertEqual(result["Quota complessiva"], 8.0)
        self.assertEqual(result["Vincita lorda potenziale"], 80.0)
        self.assertEqual(result["Profitto netto potenziale"], 70.0)

    def test_manual_accumulator_rejects_duplicate_match_or_mixed_bookmakers(self):
        from odds_helpers import calculate_manual_accumulator
        base = {"ID partita": "match-1", "Bookmaker": "Book A", "Quota": 2.0, "Probabilità implicita stimata %": 40.0}
        self.assertIsNone(calculate_manual_accumulator([base, dict(base)], 10.0))
        other = {"ID partita": "match-2", "Bookmaker": "Book B", "Quota": 2.0, "Probabilità implicita stimata %": 40.0}
        self.assertIsNone(calculate_manual_accumulator([base, other], 10.0))


    def test_ai_candidates_extract_only_real_1x2_and_totals_quotes(self):
        from odds_helpers_v2 import odds_api_ai_candidates
        events = [{
            "home_team": "Home FC", "away_team": "Away FC",
            "commence_time": "2099-01-01T18:00:00Z",
            "bookmakers": [{
                "title": "Book A",
                "markets": [
                    {"key": "h2h", "outcomes": [
                        {"name": "Home FC", "price": 2.0},
                        {"name": "Draw", "price": 3.2},
                        {"name": "Away FC", "price": 4.0},
                    ]},
                    {"key": "totals", "outcomes": [
                        {"name": "Over", "point": 2.5, "price": 1.9},
                        {"name": "Under", "point": 2.5, "price": 1.9},
                    ]},
                ],
            }],
        }]
        rows = odds_api_ai_candidates(events, "Serie A")
        self.assertEqual(len(rows), 5)
        self.assertEqual({row["Campionato"] for row in rows}, {"Serie A"})
        self.assertEqual({row["Bookmaker"] for row in rows}, {"Book A"})
        self.assertTrue(all(row["Quota"] > 1 for row in rows))

    def test_ai_accumulator_meets_net_profit_target_and_keeps_one_pick_per_match(self):
        from odds_helpers_v2 import generate_targeted_accumulator
        rows = [
            {"Bookmaker": "Book A", "Partita": "A-B", "Quota": 2.0, "Probabilità implicita stimata %": 48.0},
            {"Bookmaker": "Book A", "Partita": "C-D", "Quota": 2.5, "Probabilità implicita stimata %": 38.0},
            {"Bookmaker": "Book A", "Partita": "E-F", "Quota": 3.0, "Probabilità implicita stimata %": 30.0},
        ]
        result = generate_targeted_accumulator(rows, 10.0, 40.0, target_type="Profitto netto", max_legs=3)
        self.assertIsNotNone(result)
        self.assertGreaterEqual(result["Profitto netto potenziale"], 40.0)
        self.assertEqual(len({row["Partita"] for row in result["Selezioni"]}), result["Numero eventi"])

    def test_ai_accumulator_returns_none_when_target_is_unreachable(self):
        from odds_helpers_v2 import generate_targeted_accumulator
        rows = [{"Bookmaker": "Book A", "Partita": "A-B", "Quota": 1.5, "Probabilità implicita stimata %": 65.0}]
        self.assertIsNone(generate_targeted_accumulator(rows, 10.0, 1000.0, max_legs=2))



    def test_ai_accumulator_can_target_gross_return(self):
        from odds_helpers_v2 import generate_targeted_accumulator
        rows = [
            {"Bookmaker": "Book A", "Partita": "A-B", "Quota": 2.0, "Probabilità implicita stimata %": 48.0},
            {"Bookmaker": "Book A", "Partita": "C-D", "Quota": 2.5, "Probabilità implicita stimata %": 38.0},
        ]
        result = generate_targeted_accumulator(rows, 10.0, 25.0, target_type="Vincita lorda", max_legs=2)
        self.assertIsNotNone(result)
        self.assertGreaterEqual(result["Vincita lorda potenziale"], 25.0)


    def test_manual_candidates_include_goal_totals_btts_and_handicap_when_returned(self):
        from odds_helpers import odds_api_match_outcome_candidates
        event = {
            "id": "event-123",
            "home_team": "Home FC",
            "away_team": "Away FC",
            "commence_time": "2099-01-01T18:00:00Z",
            "bookmakers": [{
                "title": "Book A",
                "markets": [
                    {"key": "totals", "outcomes": [
                        {"name": "Over", "point": 1.5, "price": 1.25},
                        {"name": "Under", "point": 1.5, "price": 3.8},
                        {"name": "Over", "point": 2.5, "price": 1.9},
                        {"name": "Under", "point": 2.5, "price": 1.9},
                    ]},
                    {"key": "btts", "outcomes": [
                        {"name": "Yes", "price": 1.8},
                        {"name": "No", "price": 2.0},
                    ]},
                    {"key": "spreads", "outcomes": [
                        {"name": "Home FC", "point": -1.5, "price": 2.1},
                        {"name": "Away FC", "point": 1.5, "price": 1.7},
                    ]},
                ],
            }],
        }
        rows = odds_api_match_outcome_candidates([event])
        self.assertIn("Totale gol 1.5", {row["Mercato"] for row in rows})
        self.assertIn("Totale gol 2.5", {row["Mercato"] for row in rows})
        self.assertIn("Entrambe le squadre segnano", {row["Mercato"] for row in rows})
        self.assertIn("Handicap 1.5", {row["Mercato"] for row in rows})
        self.assertEqual({row["ID evento"] for row in rows}, {"event-123"})
        self.assertTrue(all(row["Quota"] > 1 for row in rows))


if __name__ == "__main__":
    unittest.main()

if __name__ == "__main__":
    unittest.main()

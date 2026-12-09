import unittest
import pandas as pd

from winpulse.archive import evaluate_leg, evaluate_ticket


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.results = pd.DataFrame([
            {"date": pd.Timestamp("2026-09-01", tz="UTC"), "home": "Alpha", "away": "Beta", "ft_home": 2, "ft_away": 1},
            {"date": pd.Timestamp("2026-09-02", tz="UTC"), "home": "Gamma", "away": "Delta", "ft_home": 0, "ft_away": 0},
        ])

    def test_1x2_result_is_verified(self):
        leg = {"home": "Alpha", "away": "Beta", "fixture_date": "2026-09-01", "market": "Esito finale 1X2", "selection": "1"}
        self.assertEqual(evaluate_leg(leg, self.results)["status"], "Vinta")

    def test_double_chance_and_totals(self):
        double = {"home": "Alpha", "away": "Beta", "fixture_date": "2026-09-01", "market": "Doppia chance", "selection": "1X"}
        under = {"home": "Gamma", "away": "Delta", "fixture_date": "2026-09-02", "market": "Totale gol 1.5", "selection": "Under 1.5"}
        self.assertEqual(evaluate_leg(double, self.results)["status"], "Vinta")
        self.assertEqual(evaluate_leg(under, self.results)["status"], "Vinta")

    def test_three_point_five_total_market_is_settled(self):
        leg = {
            "home": "Alpha", "away": "Beta", "fixture_date": "2026-09-01",
            "market": "Totale gol 3.5", "selection": "Under 3.5"
        }
        self.assertEqual(evaluate_leg(leg, self.results)["status"], "Vinta")

    def test_unpublished_result_remains_pending(self):
        leg = {"home": "Alpha", "away": "Beta", "fixture_date": "2026-09-01", "market": "Esito finale 1X2", "selection": "2"}
        frame = self.results.copy()
        frame.loc[0, "ft_home"] = None
        self.assertEqual(evaluate_leg(leg, frame)["status"], "In attesa")

    def test_multi_competition_leg_uses_its_own_competition(self):
        frame = self.results.copy()
        frame["competition"] = ["Serie A", "Premier League"]
        frame = pd.concat([frame, pd.DataFrame([{
            "date": pd.Timestamp("2026-09-01", tz="UTC"), "home": "Alpha", "away": "Beta",
            "ft_home": 0, "ft_away": 2, "competition": "Champions League"
        }])], ignore_index=True)
        leg = {
            "home": "Alpha", "away": "Beta", "fixture_date": "2026-09-01",
            "competition": "Champions League", "market": "Doppia chance", "selection": "X2"
        }
        self.assertEqual(evaluate_leg(leg, frame)["status"], "Vinta")

    def test_ticket_loses_if_one_leg_loses(self):
        ticket = {"legs": [
            {"home": "Alpha", "away": "Beta", "fixture_date": "2026-09-01", "market": "Esito finale 1X2", "selection": "1"},
            {"home": "Gamma", "away": "Delta", "fixture_date": "2026-09-02", "market": "Esito finale 1X2", "selection": "2"},
        ]}
        self.assertEqual(evaluate_ticket(ticket, self.results)["status"], "Persa")


if __name__ == "__main__":
    unittest.main()

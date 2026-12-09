"""Regression tests for the rebuilt WINPULSE standings calculation."""
import unittest
import pandas as pd

from winpulse.data_sources import standings_from_results


class StandingsRegressionTests(unittest.TestCase):
    def test_computes_table_from_completed_matches(self):
        matches = pd.DataFrame([
            {"home": "Udinese", "away": "Lazio", "ft_home": 2, "ft_away": 0},
            {"home": "Roma", "away": "Udinese", "ft_home": 1, "ft_away": 1},
            {"home": "Lazio", "away": "Roma", "ft_home": 0, "ft_away": 3},
            {"home": "Napoli", "away": "Milan", "ft_home": None, "ft_away": None},
        ])
        table = standings_from_results(matches)
        by_team = {row["Squadra"]: row for row in table.to_dict("records")}
        self.assertEqual(set(by_team), {"Udinese", "Lazio", "Roma"})
        self.assertEqual(by_team["Udinese"]["PG"], 2)
        self.assertEqual(by_team["Udinese"]["Pt"], 4)
        self.assertEqual(by_team["Udinese"]["GF"], 3)
        self.assertEqual(by_team["Udinese"]["GS"], 1)
        self.assertEqual(by_team["Udinese"]["DR"], 2)
        self.assertEqual(by_team["Roma"]["Pt"], 4)
        self.assertEqual(by_team["Lazio"]["Pt"], 0)


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import patch

from bigballsdata_helpers import fetch_team_player_stats


class BigBallsDataRosterTests(unittest.TestCase):
    @patch("bigballsdata_helpers._get")
    def test_roster_is_kept_when_current_season_stats_are_empty(self, mock_get):
        mock_get.side_effect = [
            {"data": [
                {"id": "player-1", "name": "Player One", "position": "Forward"},
                {"id": "player-2", "name": "Player Two", "position": "Goalkeeper"},
            ]},
            {"data": []},
            {"data": []},
        ]
        rows, status = fetch_team_player_stats("Example FC", "test-key", 2026)
        self.assertEqual([row["Giocatore"] for row in rows], ["Player One", "Player Two"])
        self.assertTrue(all(row["Gol"] is None for row in rows))
        self.assertTrue(all(row["PG"] is None for row in rows))
        self.assertIn("statistiche non disponibili", status)

    @patch("bigballsdata_helpers._get")
    def test_empty_player_directory_stays_empty(self, mock_get):
        mock_get.return_value = {"data": []}
        rows, status = fetch_team_player_stats("Example FC", "test-key", 2026)
        self.assertEqual(rows, [])
        self.assertIn("nessun giocatore", status)


if __name__ == "__main__":
    unittest.main()

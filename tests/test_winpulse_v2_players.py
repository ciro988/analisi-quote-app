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


class PlayerLineupFallbackTests(unittest.TestCase):
    def test_verified_lineup_player_is_returned_when_match_stats_are_missing(self):
        import sqlite3
        from unittest.mock import patch
        from elevenfooty_helpers import get_player_match_history

        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("ATTACH DATABASE ':memory:' AS playerdb")
        conn.executescript("""
            CREATE TABLE seasons (season_id INTEGER, season INTEGER);
            CREATE TABLE matches (match_id INTEGER, season_id INTEGER, status TEXT,
                                  local_date TEXT, kickoff_utc TEXT);
            CREATE TABLE match_players (match_id INTEGER, team_id INTEGER, player_id INTEGER,
                started INTEGER, on_bench INTEGER, shirt_number INTEGER, position_code TEXT,
                position_group TEXT, minutes_played INTEGER);
            CREATE TABLE player_match_statistics (match_id INTEGER, team_id INTEGER,
                player_id INTEGER, minutes_played INTEGER, goals INTEGER, assists INTEGER,
                shots INTEGER, shots_on_target INTEGER, key_passes INTEGER,
                fouls_committed INTEGER, fouls_suffered INTEGER, yellow_cards INTEGER,
                red_cards INTEGER, saves INTEGER, goals_conceded INTEGER, shots_faced INTEGER,
                offsides INTEGER, appeared INTEGER);
            CREATE TABLE teams (team_id INTEGER, name TEXT);
            CREATE TABLE playerdb.players (player_id INTEGER, name TEXT);
            INSERT INTO seasons VALUES (1, 2026);
            INSERT INTO matches VALUES (10, 1, 'played', '2026-10-01', '2026-10-01T18:00:00Z');
            INSERT INTO match_players VALUES (10, 2, 99, 1, 0, 7, 'FW', 'Forward', 90);
            INSERT INTO match_players VALUES (10, 2, 100, 0, 1, 23, 'MF', 'Midfielder', 0);
            INSERT INTO teams VALUES (2, 'Squadra Test');
            INSERT INTO playerdb.players VALUES (99, 'Attaccante Test');
            INSERT INTO playerdb.players VALUES (100, 'Centrocampista Test');
        """)
        with patch("elevenfooty_helpers.connect_competition", return_value=conn):
            rows = get_player_match_history("Serie A", {"tag": "test"})
        self.assertEqual(len(rows), 2)
        by_id = {row["player_id"]: row for row in rows}
        self.assertEqual(by_id[99]["player"], "Attaccante Test")
        self.assertEqual(by_id[99]["team"], "Squadra Test")
        self.assertEqual(by_id[99]["minutes_played"], 90)
        self.assertEqual(by_id[99]["position_group"], "Forward")
        self.assertEqual(by_id[99]["appeared"], 1)
        self.assertIsNone(by_id[99]["goals"])
        self.assertEqual(by_id[100]["player"], "Centrocampista Test")
        self.assertEqual(by_id[100]["appeared"], 0)
        summary = summarize_player_history(rows)
        bench = summary[summary["Giocatore"] == "Centrocampista Test"].iloc[0]
        self.assertEqual(bench["Presenze"], 0)
        self.assertEqual(bench["Ruolo"], "Midfielder")
        self.assertEqual(bench["Numero maglia"], 23)


if __name__ == "__main__":
    unittest.main()

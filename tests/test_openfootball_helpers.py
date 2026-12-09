import unittest
from unittest.mock import Mock

from openfootball_helpers import (
    OpenFootballSourceError,
    build_standings,
    fetch_competition,
    normalize_matches,
    source_url,
)


class OpenFootballReaderTests(unittest.TestCase):
    def test_source_url_is_public_raw_json(self):
        self.assertEqual(
            source_url("it.1", "2026-27"),
            "https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/it.1.json",
        )

    def test_normalize_only_full_time_scores(self):
        rows = normalize_matches({"matches": [
            {"date": "2026-08-01", "team1": "A", "team2": "B", "score": {"ft": [2, 1]}},
            {"date": "2026-08-02", "team1": "C", "team2": "D", "score": [0, 0]},
        ]})
        self.assertEqual(rows[0]["Risultato finale"], "2 - 1")
        self.assertEqual(rows[1]["Risultato finale"], "Da disputare / risultato non pubblicato")
        self.assertEqual(sum(row["_conclusa"] for row in rows), 1)

    def test_standings_calculated_only_from_final_results(self):
        matches = normalize_matches({"matches": [
            {"date": "2026-08-01", "team1": "A", "team2": "B", "score": {"ft": [2, 0]}},
            {"date": "2026-08-02", "team1": "A", "team2": "C", "score": {"ft": [1, 1]}},
            {"date": "2026-08-03", "team1": "B", "team2": "C"},
        ]})
        table = build_standings(matches)
        self.assertEqual(table[0]["Squadra"], "A")
        self.assertEqual(table[0]["Pt"], 4)
        self.assertEqual(len(table), 3)

    def test_404_does_not_fallback_to_old_season(self):
        session = Mock()
        response = Mock(status_code=404)
        session.get.return_value = response
        with self.assertRaises(OpenFootballSourceError):
            fetch_competition("it.1", "2026-27", session=session)
        session.get.assert_called_once()

    def test_invalid_competition_rejected(self):
        with self.assertRaises(OpenFootballSourceError):
            source_url("unknown", "2026-27")


if __name__ == "__main__":
    unittest.main()

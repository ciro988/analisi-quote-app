import unittest

from free_football_sources import (
    COMPETITIONS,
    normalize_csv_text,
    source_file_url,
    OpenMatchdayError,
)


class FreeFootballSourcesTests(unittest.TestCase):
    def test_all_eight_target_competitions_have_sources(self):
        self.assertEqual(len(COMPETITIONS), 8)
        self.assertIn("Champions League", COMPETITIONS)
        self.assertIn("Conference League", COMPETITIONS)

    def test_csv_normalization_preserves_missing_stats_as_null(self):
        raw = (
            "gw,date,time,home,away,ft_home,ft_away,ft_result,"
            "home_shots,away_shots,home_target,away_target,home_corners,away_corners\n"
            "1,2026-08-21,20:00,Arsenal,Coventry,3,0,H,20,4,6,1,8,2\n"
            "2,2026-08-22,17:00,Team A,Team B,1,1,D,,,,,,\n"
        )
        frame = normalize_csv_text(raw, "results")
        self.assertEqual(len(frame), 2)
        self.assertTrue(bool(frame.loc[0, "played"]))
        self.assertTrue(bool(frame.loc[1, "played"]))
        self.assertTrue(frame.loc[1, "home_shots"] != frame.loc[1, "home_shots"])

    def test_source_url_is_scoped_to_known_competitions_and_file_types(self):
        url = source_file_url("Serie A", "results")
        self.assertIn("ITA_1_serie-a/results_2627.csv", url)
        with self.assertRaises(OpenMatchdayError):
            source_file_url("Serie B", "results")
        with self.assertRaises(OpenMatchdayError):
            source_file_url("Serie A", "live")


if __name__ == "__main__":
    unittest.main()

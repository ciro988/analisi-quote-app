import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_player_data import summarize


class PlayerRecentValuesTests(unittest.TestCase):
    def test_last_ten_summary_keeps_ten_most_recent_appearances(self):
        rows = [{"goals": value} for value in range(12)]
        result = summarize(rows, {"Gol": "goals"})
        self.assertEqual(result["Gol"]["campione"], 12)
        self.assertEqual(result["Gol"]["ultimiValori"], list(map(float, range(2, 12))))

    def test_last_five_competition_slice_stays_five_values(self):
        rows = [{"goals": value} for value in range(7, 12)]
        result = summarize(rows, {"Gol": "goals"})
        self.assertEqual(result["Gol"]["ultimiValori"], list(map(float, range(7, 12))))


if __name__ == "__main__":
    unittest.main()

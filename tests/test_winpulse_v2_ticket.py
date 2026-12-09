import unittest
from winpulse.ticket import calculate_ticket


class TicketTests(unittest.TestCase):
    def setUp(self):
        self.legs = [
            {"event": "Alpha - Beta", "market": "1X2", "selection": "1", "odds": "1,80"},
            {"event": "Gamma - Delta", "market": "Over 2.5", "selection": "Over 2.5", "odds": "2.00"},
        ]

    def test_multiple_odds_and_returns(self):
        result = calculate_ticket(self.legs, "10")
        self.assertEqual(result["total_odds"], 3.6)
        self.assertEqual(result["gross_return"], 36.0)
        self.assertEqual(result["net_profit"], 26.0)

    def test_requires_two_events(self):
        with self.assertRaises(ValueError):
            calculate_ticket(self.legs[:1], 10)

    def test_rejects_missing_or_invalid_odds(self):
        broken = [dict(self.legs[0]), dict(self.legs[1])]
        broken[1]["odds"] = ""
        with self.assertRaises(ValueError):
            calculate_ticket(broken, 10)


if __name__ == "__main__":
    unittest.main()

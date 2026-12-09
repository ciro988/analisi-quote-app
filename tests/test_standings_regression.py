import ast
import re
import unittest
from pathlib import Path
from typing import Any, Dict, List


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def load_standings_functions():
    source = APP_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    wanted = {
        "_empty_team_standing_row",
        "compute_match_derived_team_stats",
        "build_standings_from_matches",
    }
    nodes = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    namespace = {
        "Any": Any, "Dict": Dict, "List": List,
        "get_m_date": lambda row: row.get("date", ""),
        "get_m_score": lambda row: row.get("score", ""),
        "parse_score_tuple": lambda value: (
            tuple(map(int, re.findall(r"\\d+", str(value))[:2]))
            if len(re.findall(r"\\d+", str(value))) >= 2 else None
        ),
        "get_side_info": lambda row, side: (
            row.get("home" if side == "home" else "away", ""), ""
        ),
        "norm_text": lambda value: str(value or "").casefold().strip(),
    }
    module = ast.Module(body=nodes, type_ignores=[])
    exec(compile(module, str(APP_PATH), "exec"), namespace)
    return namespace


class StandingsRegressionTests(unittest.TestCase):
    def test_computes_table_from_completed_matches_without_missing_counter_error(self):
        functions = load_standings_functions()
        matches = [
            {"date": "2026-12-01", "home": "Udinese", "away": "Lazio", "score": "2-0"},
            {"date": "2026-12-02", "home": "Roma", "away": "Udinese", "score": "1-1"},
            {"date": "2026-12-03", "home": "Lazio", "away": "Roma", "score": "0-3"},
        ]
        table = functions["build_standings_from_matches"](matches)
        by_team = {row["Squadra"]: row for row in table}
        self.assertEqual(len(by_team), 3)
        self.assertEqual(by_team["Udinese"]["PG"], 2)
        self.assertEqual(by_team["Udinese"]["Pt"], 4)
        self.assertEqual(by_team["Udinese"]["Clean Sheet"], 1)
        self.assertEqual(by_team["Udinese"]["Over 2.5"], 0)
        self.assertEqual(by_team["Roma"]["Pt"], 4)
        self.assertEqual(by_team["Lazio"]["Pt"], 0)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Aggregate PitchAPI player stats into per-match team xG / shots for WINPULSE.

Reads the archived match files in site/data/pitchapi/matches and writes
site/data/pitchapi/team-xg.json, a compact list the front-end model uses to
weight expected goals instead of (noisier) actual goals.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pitchapi_season_players import MATCH_DIR, PITCH, match_status_finished, metric_values, resolve_comp  # noqa: E402

OUT = PITCH / "team-xg.json"


def main():
    rows = []
    for path in sorted(MATCH_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        match = data.get("match") or {}
        lg = data.get("competition") or match.get("_league") or {}
        comp = resolve_comp(lg.get("name"), lg.get("country_code"))
        if not comp or not match_status_finished(match.get("status")) or not data.get("playerStats"):
            continue
        home, away = match.get("home_team") or {}, match.get("away_team") or {}
        totals = {home.get("id"): {"xg": 0.0, "shots": 0.0, "sot": 0.0, "n": 0}, away.get("id"): {"xg": 0.0, "shots": 0.0, "sot": 0.0, "n": 0}}
        for player in data["playerStats"]:
            team = totals.get(player.get("team_id"))
            if team is None:
                continue
            values = metric_values(player)
            team["n"] += 1
            team["xg"] += values.get("xG", 0.0) or 0.0
            team["shots"] += values.get("Tiri", 0.0) or 0.0
            team["sot"] += values.get("Tiri in porta", 0.0) or 0.0
        h, a = totals[home.get("id")], totals[away.get("id")]
        if h["n"] < 9 or a["n"] < 9:  # incomplete line-ups: skip rather than under-count
            continue
        rows.append({
            "competition": comp,
            "date": str(match.get("date") or data.get("matchDate") or "")[:10],
            "home": home.get("name"), "away": away.get("name"),
            "score": [match.get("score_home"), match.get("score_away")],
            "xg": [round(h["xg"], 3), round(a["xg"], 3)],
            "shots": [int(h["shots"]), int(a["shots"])],
            "sot": [int(h["sot"]), int(a["sot"])],
        })
    rows.sort(key=lambda r: (r["competition"], r["date"]))
    OUT.write_text(json.dumps({
        "source": "PitchAPI (somma xG dei giocatori)",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "matches": rows,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    per_comp = {}
    for r in rows:
        per_comp[r["competition"]] = per_comp.get(r["competition"], 0) + 1
    print("xG di squadra:", len(rows), "partite", per_comp)


if __name__ == "__main__":
    main()

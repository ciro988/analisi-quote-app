#!/usr/bin/env python3
"""Keep the latest pre-match bookmaker consensus (Open Matchday odds_fixtures) for every match.

The last snapshot before kick-off is close to the closing line; once results are in, the
self-calibration (scripts/tune_model.mjs) uses it to learn how much weight the market deserves.
Output: site/data/pitchapi/market-archive.json
"""
import csv
import io
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data"
OUT = Path("site/data/pitchapi/market-archive.json")


def comps():
    src = Path("site/app.js").read_text(encoding="utf-8")
    return json.loads(re.search(r"const COMPS=(\{[^}]*\})", src).group(1))


def main():
    archive = {}
    if OUT.exists():
        try:
            archive = json.loads(OUT.read_text(encoding="utf-8")).get("matches", {})
        except ValueError:
            archive = {}
    now = datetime.now(timezone.utc)
    added = 0
    for name, slug in comps().items():
        try:
            with urllib.request.urlopen(f"{ROOT}/{slug}/odds_fixtures_2627.csv", timeout=25) as r:
                rows = list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))
        except Exception:
            continue
        for row in rows:
            try:
                kickoff = datetime.fromisoformat(row["kickoff_utc"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                continue
            if kickoff <= now:  # never overwrite with in-play prices
                continue
            archive[row["match_id"]] = {"competition": name, "date": row.get("date"), "home": row.get("home"), "away": row.get("away"),
                                        "home_odds": row.get("home_odds"), "draw_odds": row.get("draw_odds"), "away_odds": row.get("away_odds"),
                                        "over25": row.get("over25"), "btts_yes": row.get("btts_yes"), "n_books": row.get("n_books"),
                                        "captured": now.isoformat(timespec="minutes")}
            added += 1
    cutoff = (now - timedelta(days=200)).date().isoformat()
    archive = {k: v for k, v in archive.items() if (v.get("date") or "") >= cutoff}
    OUT.write_text(json.dumps({"source": "Open Matchday odds_fixtures (mediana bookmaker)", "matches": archive}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Archivio quote di mercato:", len(archive), "partite,", added, "aggiornate")


if __name__ == "__main__":
    main()

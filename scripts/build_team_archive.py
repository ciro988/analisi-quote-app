#!/usr/bin/env python3
"""Snapshot the supported Open Matchday CSV feeds for the static WINPULSE site.

The upstream compilation is licensed for informational, non-commercial use only.
Do not enable this feed in a paid product without written permission from the
relevant data rights holders.
"""
import csv
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "site" / "app.js"
OUT = ROOT / "site" / "data" / "teams"
RAW = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master"
SUMMARY_URL = RAW + "/build_summary.json"
HEADERS = {"User-Agent": "WINPULSE-data-archive/1.0"}
TIMEOUT = (15, 60)


def get(url):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.content


def parse_competitions():
    source = APP.read_text(encoding="utf-8")
    pairs = re.findall(r'["\']([^"\']+)["\']\s*:\s*["\']([A-Z]{3}_[A-Za-z0-9_-]+)["\']', source)
    result = {}
    for name, slug in pairs:
        result[name] = slug
    if not result:
        raise RuntimeError("Nessuna competizione trovata in site/app.js")
    return result


def validate_csv(content, kind):
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    headers = set(reader.fieldnames or [])
    required = {"date", "home", "away"}
    if kind == "results":
        required |= {"ft_home", "ft_away"}
    if not required.issubset(headers):
        raise ValueError(f"CSV {kind} non valido: colonne mancanti {sorted(required - headers)}")
    rows = sum(1 for _ in reader)
    if rows == 0:
        raise ValueError(f"CSV {kind} vuoto")
    return rows


def main():
    competitions = parse_competitions()
    summary_bytes = get(SUMMARY_URL)
    if not summary_bytes:
        raise RuntimeError("Riepilogo aggiornamento upstream non disponibile")
    summary = json.loads(summary_bytes)
    source_updated = summary.get("generated_utc")
    if not source_updated:
        raise RuntimeError("Timestamp upstream assente")
    source_dt = datetime.fromisoformat(source_updated.replace("Z", "+00:00"))
    age_days = max(0.0, (datetime.now(timezone.utc) - source_dt).total_seconds() / 86400)
    source_leagues = {
        str(item.get("folder", "")).rstrip("/").split("/")[-1]: item
        for item in summary.get("leagues", []) if item.get("folder")
    }

    index = {
        "source": "open-matchday",
        "license": "Informational, non-commercial use only; provider terms also apply",
        "commercialUseAllowed": False,
        "attribution": "Dati: open-matchday (https://github.com/oladeeayo/open-matchday)",
        "season": summary.get("season", "2627"),
        "sourceUpdatedAt": source_updated,
        "ageDays": round(age_days, 2),
        "fresh": age_days <= 2,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "competitions": {},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    total_files = 0

    for name, slug in competitions.items():
        folder = OUT / slug
        folder.mkdir(parents=True, exist_ok=True)
        meta = source_leagues.get(slug, {})
        entry = {
            "name": name,
            "available": False,
            "latestMatchDate": meta.get("latest"),
            "sourceRows": {"results": 0, "fixtures": 0},
            "stale": age_days > 2,
            "files": {},
        }
        errors = []
        for kind in ("results", "fixtures"):
            relative = f"data/{slug}/{kind}_{index['season']}.csv"
            target = folder / f"{kind}_{index['season']}.csv"
            try:
                content = get(f"{RAW}/{relative}")
                if content is None:
                    if target.exists():
                        entry["sourceRows"][kind] = validate_csv(target.read_bytes(), kind)
                        entry["files"][kind] = f"{slug}/{target.name}"
                        entry["stale"] = True
                    continue
                count = validate_csv(content, kind)
                target.write_bytes(content)
                entry["sourceRows"][kind] = count
                entry["files"][kind] = f"{slug}/{target.name}"
                total_files += 1
            except Exception as exc:
                errors.append(f"{kind}: {type(exc).__name__}: {str(exc)[:160]}")
                if target.exists():
                    try:
                        entry["sourceRows"][kind] = validate_csv(target.read_bytes(), kind)
                        entry["files"][kind] = f"{slug}/{target.name}"
                        entry["stale"] = True
                    except Exception:
                        pass
        entry["available"] = bool(entry["sourceRows"]["results"])
        if errors:
            entry["stale"] = True
            entry["warning"] = "; ".join(errors)
        if not entry["available"]:
            entry["reason"] = "La fonte non pubblica risultati verificabili per questa competizione."
        index["competitions"][name] = entry
        print(f"{name}: risultati={entry['sourceRows']['results']} calendario={entry['sourceRows']['fixtures']} stale={entry['stale']}")

    (OUT / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    print(f"Archivio squadre: {len(competitions)} competizioni, {total_files} CSV, fonte {source_updated}, età {age_days:.1f} giorni.")


if __name__ == "__main__":
    main()

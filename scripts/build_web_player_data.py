#!/usr/bin/env python3
"""Build compact, attributed player-stat snapshots for the WINPULSE static site."""
from __future__ import annotations
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from elevenfooty_helpers import COMPETITION_ASSETS, latest_release, get_player_match_history

OUT = Path("site/data/players")
METRICS = {
    "Presenze": None, "Minuti": "minutes_played", "Gol": "goals",
    "Assist": "assists", "Tiri": "shots", "Tiri in porta": "shots_on_target",
    "Passaggi chiave": "key_passes", "Falli commessi": "fouls_committed",
    "Falli subiti": "fouls_suffered", "Ammonizioni": "yellow_cards",
    "Espulsioni": "red_cards", "Parate": "saves", "Gol subiti": "goals_conceded",
    "Tiri affrontati": "shots_faced", "Fuorigioco": "offsides",
}
COMPETITIONS = list(COMPETITION_ASSETS)

def metric_pack(rows):
    out = {}
    for label, field in METRICS.items():
        vals = [1.0 for _ in rows] if field is None else [
            float(r[field]) for r in rows if r.get(field) is not None
        ]
        if not vals:
            continue
        total = sum(vals)
        minutes = sum(float(r.get("minutes_played") or 0) for r in rows)
        out[label] = {
            "media": round(total / len(vals), 3),
            "totale": round(total, 2),
            "campione": len(vals),
            "per90": round(total * 90 / minutes, 3) if minutes > 0 else None,
        }
    return out

def main():
    release = latest_release()
    OUT.mkdir(parents=True, exist_ok=True)
    index = {
        "release": release["tag"], "publishedAt": release["published_at"],
        "ageDays": release["age_days"], "fresh": release["fresh"],
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "license": "CC BY-NC 4.0", "attribution": "11footy Dataset (fm-devlab)",
        "competitions": {}
    }
    for competition in COMPETITIONS:
        filename = competition.lower().replace(" ", "-").replace("/", "-") + ".json"
        try:
            rows = get_player_match_history(competition, release)
            grouped = defaultdict(list)
            for row in rows:
                if int(row.get("appeared") or 0) != 1 and float(row.get("minutes_played") or 0) <= 0:
                    continue
                grouped[int(row["player_id"])].append(row)
            players = []
            for pid, history in grouped.items():
                history.sort(key=lambda x: str(x.get("local_date") or x.get("kickoff_utc") or ""))
                last = history[-1]
                def pack(selected):
                    return metric_pack(selected) if selected else {}
                home = [r for r in history if r.get("is_home") == 1]
                away = [r for r in history if r.get("is_home") == 0]
                players.append({
                    "id": pid, "nome": last.get("player") or "Nome N/D",
                    "squadra": last.get("team") or "Squadra N/D",
                    "ruolo": last.get("position_group") or last.get("position_code") or "N/D",
                    "presenze": len(history),
                    "minutiMedia": round(sum(float(r.get("minutes_played") or 0) for r in history) / len(history), 1),
                    "ultimaPresenza": last.get("local_date"),
                    "stagione": pack(history), "ultime5": pack(history[-5:]),
                    "ultime10": pack(history[-10:]), "casa": pack(home), "trasferta": pack(away),
                })
            players.sort(key=lambda p: (p["nome"], p["squadra"]))
            payload = {
                "competition": competition, "season": rows[0].get("season") if rows else None,
                "release": release["tag"], "publishedAt": release["published_at"],
                "ageDays": release["age_days"], "fresh": release["fresh"],
                "available": bool(players),
                "reason": None if players else "La release non contiene presenze giocatore utilizzabili per questa competizione.",
                "players": players
            }
            (OUT / filename).write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            index["competitions"][competition] = {
                "file": filename, "playerCount": len(players), "available": bool(players),
                "season": payload["season"], "reason": payload["reason"]
            }
            print(f"{competition}: {len(players)} giocatori")
        except Exception as exc:
            index["competitions"][competition] = {
                "file": filename, "playerCount": 0, "available": False,
                "reason": f"Fonte non disponibile ({type(exc).__name__})."
            }
            print(f"{competition}: ERROR {type(exc).__name__}")
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Release {release['tag']} · {release['age_days']} giorni · fresh={release['fresh']}")

if __name__ == "__main__":
    main()

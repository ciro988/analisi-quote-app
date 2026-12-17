#!/usr/bin/env python3
"""Upcoming matches for WINPULSE: designated referee and predicted/confirmed line-ups.

For every target league it reads /leagues/{id}/matches?status=upcoming and, for the
matches of the next few days, /matches/{id} (referee) and /matches/{id}/lineups.
Output: site/data/pitchapi/upcoming.json. Uses the PITCHAPI_API_KEY secret only.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pitchapi_player_archive as arch  # noqa: E402
from build_pitchapi_season_players import resolve_comp  # noqa: E402

OUT = Path("site/data/pitchapi/upcoming.json")
DAYS_AHEAD = int(os.environ.get("PITCHAPI_UPCOMING_DAYS", "4"))
# "lineups": refresh only the line-ups of matches starting soon (official XIs come out about an hour before kick-off).
MODE = os.environ.get("PITCHAPI_UPCOMING_MODE", "full")
SOON_HOURS = float(os.environ.get("PITCHAPI_LINEUP_HOURS", "5"))
MAX_MATCHES = int(os.environ.get("PITCHAPI_UPCOMING_MAX", "160"))


def lineup_side(side):
    if not isinstance(side, dict):
        return None
    pick = lambda p: {"name": p.get("name"), "id": p.get("player_id"), "number": p.get("shirt_number"), "pos": p.get("position_id"), "captain": bool(p.get("is_captain"))}
    return {
        "formation": side.get("formation"),
        "confirmed": bool(side.get("confirmed")),
        "type": side.get("lineup_type"),
        "coach": (side.get("coach") or {}).get("name"),
        "starters": [pick(p) for p in side.get("starters") or [] if isinstance(p, dict)],
        "subs": [pick(p) for p in side.get("subs") or [] if isinstance(p, dict)],
    }


def refresh_lineups(item, now_iso):
    try:
        lu = arch.api("/matches/" + str(item["id"]) + "/lineups")
        home, away = lineup_side((lu or {}).get("home")), lineup_side((lu or {}).get("away"))
        if home or away:
            item["lineups"] = {"home": home, "away": away}
            item.pop("lineupError", None)
        item["lineupsCheckedAt"] = now_iso
    except Exception as error:
        item["lineupError"] = str(error)[:120]


def main_lineups():
    if not OUT.exists():
        return main()
    data = json.loads(OUT.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    checked = 0
    for item in data.get("matches") or []:
        try:
            kickoff = datetime.fromisoformat(str(item.get("time_utc")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if not (now - timedelta(minutes=30) <= kickoff <= now + timedelta(hours=SOON_HOURS)):
            continue
        lu = item.get("lineups") or {}
        if (lu.get("home") or {}).get("confirmed") and (lu.get("away") or {}).get("confirmed"):
            continue
        refresh_lineups(item, now_iso)
        checked += 1
        if not item.get("referee"):
            try:
                item["referee"] = (arch.api("/matches/" + str(item["id"])) or {}).get("referee") or None
            except Exception:
                pass
    data["lineupsCheckedAt"] = now_iso
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Formazioni ricontrollate:", checked, "| richieste:", arch.requests_used)


def main():
    if not arch.KEY:
        print("PITCHAPI_API_KEY assente: partite in arrivo non aggiornate.")
        return
    leagues = json.loads(Path("site/data/pitchapi/leagues.json").read_text(encoding="utf-8")).get("leagues") or []
    now = datetime.now(timezone.utc)
    limit = now + timedelta(days=DAYS_AHEAD)
    found = []
    for league in leagues:
        comp = resolve_comp(league.get("name"), league.get("country_code"))
        if not comp:
            continue
        try:
            data = arch.api("/leagues/" + str(league["id"]) + "/matches?status=upcoming")
        except Exception as error:
            print("Partite in arrivo non lette per", comp, error)
            continue
        for m in arch.rows(data, "matches", "items", "results"):
            try:
                kickoff = datetime.fromisoformat(str(m.get("time_utc")).replace("Z", "+00:00"))
            except ValueError:
                continue
            if now - timedelta(hours=3) <= kickoff <= limit:
                found.append((kickoff, comp, m))
    found.sort(key=lambda x: x[0])
    out = []
    for kickoff, comp, m in found[:MAX_MATCHES]:
        item = {"id": m.get("id"), "competition": comp, "date": str(m.get("date") or kickoff.date().isoformat())[:10],
                "time_utc": m.get("time_utc"), "home": (m.get("home_team") or {}).get("name"), "away": (m.get("away_team") or {}).get("name"),
                "referee": None, "lineups": None}
        try:
            detail = arch.api("/matches/" + str(m["id"]))
            item["referee"] = (detail or {}).get("referee") or None
            item["stadium"] = (detail or {}).get("stadium") or None
        except Exception as error:
            item["detailError"] = str(error)[:120]
        refresh_lineups(item, now.isoformat())
        out.append(item)
    OUT.write_text(json.dumps({"source": "PitchAPI", "generatedAt": now.isoformat(), "matches": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Partite in arrivo:", len(out), "| con arbitro:", sum(1 for x in out if x["referee"]), "| con formazioni:", sum(1 for x in out if x["lineups"]), "| richieste:", arch.requests_used)


if __name__ == "__main__":
    if MODE == "lineups":
        if not arch.KEY:
            print("PITCHAPI_API_KEY assente: formazioni non aggiornate.")
        else:
            main_lineups()
    else:
        main()

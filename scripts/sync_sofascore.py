from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import requests

ROME_TZ = ZoneInfo("Europe/Rome")
OUT_FILE = Path(__file__).resolve().parent.parent / "data" / "sofascore_cache.json"
HIGHLIGHTLY_API_KEY = os.environ.get("HIGHLIGHTLY_API_KEY", "").strip()
BASE_URL = "https://soccer.highlightly.net"

COMPETITIONS_CFG = [
    {"key": "Serie A", "name": "Serie A", "country": "Italy", "search_names": ["Serie A"]},
    {"key": "Premier League", "name": "Premier League", "country": "England", "search_names": ["Premier League"]},
    {"key": "La Liga", "name": "La Liga", "country": "Spain", "search_names": ["La Liga", "Primera Division"]},
    {"key": "Bundesliga", "name": "Bundesliga", "country": "Germany", "search_names": ["Bundesliga"]},
    {"key": "Ligue 1", "name": "Ligue 1", "country": "France", "search_names": ["Ligue 1"]},
    {"key": "Champions League", "name": "Champions League", "country": "Europe", "search_names": ["UEFA Champions League", "Champions League"]},
]


def to_num(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"-?\d+(\.\d+)?", str(val).replace(",", "."))
    return float(m.group(0)) if m else 0.0


def norm_text(s: str) -> str:
    txt = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", txt.lower()).strip()


def hl_get(path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Any]:
    if not HIGHLIGHTLY_API_KEY:
        return None
    try:
        r = requests.get(
            f"{BASE_URL}{path}",
            params=params or {},
            headers={"x-rapidapi-key": HIGHLIGHTLY_API_KEY, "Accept": "application/json"},
            timeout=20,
        )
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None


def extract_season_year(s_item: Any) -> Tuple[int, str]:
    if isinstance(s_item, dict):
        raw = str(
            s_item.get("season")
            or s_item.get("year")
            or s_item.get("name")
            or s_item.get("id")
            or ""
        ).strip()
    else:
        raw = str(s_item or "").strip()
    years = [int(y) for y in re.findall(r"\b(20\d{2})\b", raw)]
    best_year = max(years) if years else int(to_num(raw))
    return best_year, raw


def resolve_league_and_season(
    leagues_items: List[Dict[str, Any]], search_names: List[str], country: str
) -> Tuple[Optional[int], Any]:
    target_norms = {norm_text(n) for n in search_names}
    country_norm = norm_text(country)

    for item in leagues_items:
        if not isinstance(item, dict):
            continue
        lname = norm_text(item.get("name") or "")
        c_obj = item.get("country") if isinstance(item.get("country"), dict) else {}
        cname = norm_text(c_obj.get("name") or item.get("countryName") or "")

        country_ok = (
            not country_norm
            or country_norm == "europe"
            or country_norm in cname
            or cname in country_norm
        )
        if lname in target_norms and country_ok:
            lid_raw = item.get("id")
            lid = int(to_num(lid_raw)) if lid_raw is not None else None

            seasons = item.get("seasons") or []
            best_season: Any = 2026
            best_score = -1

            if isinstance(seasons, list) and seasons:
                for s_item in seasons:
                    yr, raw_str = extract_season_year(s_item)
                    is_current = bool(isinstance(s_item, dict) and s_item.get("current") is True)
                    score = yr * 10 + (5 if is_current else 0)
                    if score > best_score:
                        best_score = score
                        if isinstance(s_item, dict):
                            best_season = s_item.get("season") or s_item.get("year") or s_item.get("id") or raw_str
                        else:
                            best_season = s_item

            return lid, best_season

    return None, 2026


def fetch_real_standings(league_id: int, season: Any) -> List[Dict[str, Any]]:
    for s_candidate in [season, 2026, 2025]:
        data = hl_get("/standings", params={"leagueId": league_id, "season": s_candidate})
        if not data:
            continue

        groups: List[Any] = []
        if isinstance(data, dict):
            groups = data.get("groups") or data.get("data") or []
        elif isinstance(data, list):
            groups = data

        standings_raw: List[Dict[str, Any]] = []
        for grp in groups:
            if isinstance(grp, dict) and isinstance(grp.get("standings"), list) and grp["standings"]:
                standings_raw.extend(grp["standings"])
                break
            if isinstance(grp, dict) and ("team" in grp or "teamName" in grp):
                standings_raw.append(grp)

        if not standings_raw:
            continue

        rows: List[Dict[str, Any]] = []
        for idx, item in enumerate(standings_raw):
            if not isinstance(item, dict):
                continue
            team_obj = item.get("team") if isinstance(item.get("team"), dict) else {}
            tot = item.get("total") if isinstance(item.get("total"), dict) else item

            tname = str(team_obj.get("name") or item.get("teamName") or "").strip()
            if not tname:
                continue

            pg = int(to_num(tot.get("games") or item.get("played") or item.get("matches")))
            v = int(to_num(tot.get("wins") or item.get("win")))
            p = int(to_num(tot.get("draws") or item.get("draw")))
            s = int(to_num(tot.get("loses") or tot.get("losses") or item.get("lose")))
            gf = int(to_num(tot.get("scoredGoals") or item.get("goalsFor")))
            gs = int(to_num(tot.get("receivedGoals") or item.get("goalsAgainst")))
            dr = gf - gs
            pt = int(to_num(item.get("points") if item.get("points") is not None else (v * 3 + p)))

            rows.append(
                {
                    "Pos": int(to_num(item.get("position"))) or (idx + 1),
                    "team_id": str(team_obj.get("id") or idx + 1),
                    "Squadra": tname,
                    "PG": pg,
                    "V": v,
                    "P": p,
                    "S": s,
                    "GF": gf,
                    "GS": gs,
                    "DR": dr,
                    "Pt": pt,
                    "PPG": round(pt / pg, 2) if pg > 0 else 0.0,
                    "Media GF": round(gf / pg, 2) if pg > 0 else 0.0,
                    "Media GS": round(gs / pg, 2) if pg > 0 else 0.0,
                    "Forma": str(item.get("form") or "-"),
                }
            )

        if rows:
            rows.sort(key=lambda r: r["Pos"])
            return rows

    return []


def fetch_real_players_for_team(team_id: str, league_id: Optional[int], season: Any) -> List[Dict[str, Any]]:
    if not team_id or not str(team_id).isdigit():
        return []

    candidates_paths = [
        (f"/teams/{team_id}/players", {"season": season}),
        ("/players", {"teamId": int(team_id), "season": season, "limit": 50}),
        ("/players/statistics", {"teamId": int(team_id), "leagueId": league_id, "season": season, "limit": 50}),
    ]

    for path, params in candidates_paths:
        clean_params = {k: v for k, v in params.items() if v is not None}
        data = hl_get(path, params=clean_params)
        raw_list: List[Any] = []
        if isinstance(data, list):
            raw_list = data
        elif isinstance(data, dict):
            raw_list = data.get("data") or data.get("players") or []

        if not raw_list:
            continue

        parsed: List[Dict[str, Any]] = []
        for entry in raw_list:
            if not isinstance(entry, dict):
                continue
            pl = entry.get("player") if isinstance(entry.get("player"), dict) else entry
            st = entry.get("statistics") if isinstance(entry.get("statistics"), dict) else entry

            pname = str(pl.get("name") or pl.get("fullName") or pl.get("shortName") or "").strip()
            if not pname:
                continue

            pos_raw = str(pl.get("position") or entry.get("position") or "-").upper()
            if "GOAL" in pos_raw or pos_raw in ("G", "GK"):
                role = "G"
            elif "DEF" in pos_raw or pos_raw in ("D", "CB", "LB", "RB"):
                role = "D"
            elif "MID" in pos_raw or pos_raw in ("M", "CM", "CDM", "CAM"):
                role = "M"
            elif "ATT" in pos_raw or "FORW" in pos_raw or pos_raw in ("F", "FW", "ST", "LW", "RW"):
                role = "F"
            else:
                role = pos_raw[:1] if pos_raw and pos_raw != "-" else "-"

            parsed.append(
                {
                    "Giocatore": pname,
                    "Ruolo": role,
                    "PG": int(to_num(st.get("appearances") or st.get("games") or st.get("matches"))),
                    "Minuti": int(to_num(st.get("minutesPlayed") or st.get("minutes"))),
                    "Gol": int(to_num(st.get("goals") or st.get("scoredGoals"))),
                    "Assist": int(to_num(st.get("assists"))),
                    "Tiri Tot.": int(to_num(st.get("totalShots") or st.get("shots"))),
                    "Tiri Porta": int(to_num(st.get("shotsOnTarget"))),
                    "Gialli": int(to_num(st.get("yellowCards"))),
                    "Rossi": int(to_num(st.get("redCards"))),
                    "Gol Subiti GK": int(to_num(st.get("goalsConceded") or st.get("receivedGoals"))),
                    "Parate": int(to_num(st.get("saves"))),
                }
            )

        if parsed:
            parsed.sort(key=lambda r: (r["Gol"], r["Assist"], r["Minuti"], r["PG"]), reverse=True)
            return parsed

    return []


def main() -> None:
    now_rome = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    existing: Dict[str, Any] = {}
    if OUT_FILE.exists():
        try:
            existing = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    competitions_out: Dict[str, Any] = dict(existing.get("competitions") or {})

    leagues_data = hl_get("/leagues", params={"limit": 100, "offset": 0})
    leagues_items: List[Dict[str, Any]] = []
    if isinstance(leagues_data, list):
        leagues_items = leagues_data
    elif isinstance(leagues_data, dict):
        leagues_items = leagues_data.get("data") or leagues_data.get("leagues") or []

    for comp in COMPETITIONS_CFG:
        comp_key = comp["key"]
        prev_comp = competitions_out.get(comp_key) if isinstance(competitions_out.get(comp_key), dict) else {}
        lid, season = resolve_league_and_season(leagues_items, comp["search_names"], comp["country"])

        standings: List[Dict[str, Any]] = []
        if lid is not None:
            standings = fetch_real_standings(lid, season)

        if not standings and prev_comp.get("standings"):
            standings = prev_comp["standings"]

        squads: Dict[str, List[Dict[str, Any]]] = {}
        for row in standings:
            tname = str(row.get("Squadra") or "").strip()
            tid = str(row.get("team_id") or "").strip()
            if not tname:
                continue
            real_pl = fetch_real_players_for_team(tid, lid, season)
            if real_pl:
                squads[norm_text(tname)] = real_pl

        competitions_out[comp_key] = {
            "name": comp["name"],
            "country": comp["country"],
            "league_id": lid,
            "season": season,
            "updated_at": now_rome,
            "standings": standings,
            "squads": squads,
        }
        print(f"[{comp_key}] league_id={lid} season={season} -> squadre={len(standings)} | rose_reali={len(squads)}")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps({"updated_at": now_rome, "competitions": competitions_out}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Salvato {OUT_FILE} alle {now_rome}")


if __name__ == "__main__":
    main()

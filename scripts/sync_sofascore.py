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
GOAL_API_KEY = os.environ.get("GOAL_API_KEY", "").strip()
BASE_URL = "https://api.goal-api.com/v1"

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


def goal_get(path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Any]:
    if not GOAL_API_KEY:
        return None
    try:
        r = requests.get(
            f"{BASE_URL}{path}",
            params=params or {},
            headers={
                "Authorization": f"Bearer {GOAL_API_KEY}",
                "Accept": "application/json",
            },
            timeout=20,
        )
        if r.status_code != 200:
            print(f"GOAL API {path} status={r.status_code}")
            return None
        return r.json()
    except Exception as exc:
        print(f"Errore GOAL API {path}: {exc}")
        return None


def extract_items(payload: Any, extra_keys: Tuple[str, ...] = ()) -> List[Dict[str, Any]]:
    """Extract list payloads from the documented success/data response envelope."""
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if not isinstance(payload, dict):
        return []

    preferred = (
        "data", "items", "results", "leagues", "league", "standings",
        "teams", "players", "squad", "roster", "scorers", "topScorers",
        "rows", "table", *extra_keys,
    )
    for key in preferred:
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
        if isinstance(value, dict):
            found = extract_items(value, extra_keys)
            if found:
                return found

    for value in payload.values():
        if isinstance(value, dict):
            found = extract_items(value, extra_keys)
            if found:
                return found
    return []


def resolve_league_id(leagues_items: List[Dict[str, Any]], search_names: List[str], country: str) -> Optional[int]:
    # Match rigoroso: evita di associare per errore lo stesso ID a campionati diversi.
    targets = {norm_text(n) for n in search_names}
    country_norm = norm_text(country)
    candidates: List[Tuple[int, bool]] = []
    for item in leagues_items:
        lname = norm_text(item.get("name") or item.get("leagueName") or item.get("title") or "")
        c_obj = item.get("country") if isinstance(item.get("country"), dict) else {}
        raw_country = item.get("country") if isinstance(item.get("country"), str) else ""
        cname = norm_text(c_obj.get("name") or item.get("countryName") or raw_country)
        raw_id = item.get("id") or item.get("leagueId") or item.get("apiId")
        if raw_id is None or not lname or lname not in targets:
            continue
        country_ok = country_norm == "europe" or country_norm == cname or country_norm in cname or cname in country_norm
        candidates.append((int(to_num(raw_id)), country_ok))
    exact_country = [lid for lid, ok in candidates if ok]
    if len(exact_country) == 1:
        return exact_country[0]
    if len(exact_country) > 1:
        print(f"ATTENZIONE: più ID corrispondono a {search_names} / {country}: {exact_country}")
        return None
    exact_name = list(dict.fromkeys(lid for lid, _ in candidates))
    if country_norm == "europe" and len(exact_name) == 1:
        return exact_name[0]
    print(f"ATTENZIONE: campionato non identificato in modo univoco: {search_names} / {country}")
    return None


def fetch_standings_from_goal(league_id: int) -> List[Dict[str, Any]]:
    candidates = [
        goal_get(f"/leagues/{league_id}/standings"),
        goal_get(f"/standings/{league_id}"),
    ]
    raw_rows: List[Dict[str, Any]] = []
    for data in candidates:
        if not data:
            continue
        if isinstance(data, dict) and isinstance(data.get("groups"), list):
            for grp in data["groups"]:
                if isinstance(grp, dict) and isinstance(grp.get("standings"), list) and grp["standings"]:
                    raw_rows.extend([x for x in grp["standings"] if isinstance(x, dict)])
                    break
        if not raw_rows:
            raw_rows = extract_items(data, ("rows", "table"))
        if raw_rows:
            break

    rows: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_rows):
        t_obj = item.get("team") if isinstance(item.get("team"), dict) else {}
        tot = item.get("total") if isinstance(item.get("total"), dict) else (
            item.get("overall") if isinstance(item.get("overall"), dict) else item
        )

        tname = str(
            t_obj.get("name")
            or t_obj.get("shortName")
            or item.get("teamName")
            or item.get("name")
            or ""
        ).strip()
        if not tname:
            continue

        pg = int(to_num(tot.get("played") or tot.get("games") or tot.get("matches") or item.get("played")))
        v = int(to_num(tot.get("win") or tot.get("wins") or item.get("win")))
        p = int(to_num(tot.get("draw") or tot.get("draws") or item.get("draw")))
        s = int(to_num(tot.get("lose") or tot.get("loses") or tot.get("losses") or item.get("lose")))
        gf = int(to_num(tot.get("goalsFor") or tot.get("scoredGoals") or tot.get("gf") or item.get("goalsFor")))
        gs = int(to_num(tot.get("goalsAgainst") or tot.get("receivedGoals") or tot.get("gs") or item.get("goalsAgainst")))
        dr = int(to_num(item.get("goalDifference") if item.get("goalDifference") is not None else (gf - gs)))
        pt = int(to_num(item.get("points") if item.get("points") is not None else (v * 3 + p)))

        form_raw = item.get("form")
        if isinstance(form_raw, list):
            form_str = "-".join(str(x) for x in form_raw if x)
        else:
            form_str = str(form_raw or "-")

        rows.append(
            {
                "Pos": int(to_num(item.get("position") or item.get("rank"))) or (idx + 1),
                "team_id": str(t_obj.get("id") or item.get("teamId") or item.get("team_id") or ""),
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
                "Forma": form_str or "-",
            }
        )

    rows.sort(key=lambda r: r["Pos"])
    return rows


def fetch_teams_from_goal(league_id: int) -> List[Dict[str, Any]]:
    """Get genuine team IDs from the documented league teams endpoint."""
    payload = goal_get(f"/leagues/{league_id}/teams")
    teams: List[Dict[str, Any]] = []
    for item in extract_items(payload, ("teams",)):
        team = item.get("team") if isinstance(item.get("team"), dict) else item
        team_id = team.get("id") or team.get("teamId")
        name = str(team.get("name") or team.get("shortName") or item.get("teamName") or "").strip()
        if team_id is None or not name:
            continue
        teams.append({
            "Pos": len(teams) + 1, "team_id": str(team_id), "Squadra": name,
            "PG": 0, "V": 0, "P": 0, "S": 0, "GF": 0, "GS": 0,
            "DR": 0, "Pt": 0, "PPG": 0.0, "Media GF": 0.0,
            "Media GS": 0.0, "Forma": "-",
        })
    return teams


def normalize_role(pos_val: Any) -> str:
    s = str(pos_val or "").strip().upper()
    if not s or s == "-":
        return "-"
    if "GOAL" in s or s in ("G", "GK"):
        return "G"
    if "DEF" in s or s in ("D", "CB", "LB", "RB", "LWB", "RWB"):
        return "D"
    if "MID" in s or s in ("M", "CM", "CDM", "CAM", "LM", "RM"):
        return "M"
    if "ATT" in s or "FORW" in s or "STRIK" in s or "WING" in s or s in ("F", "FW", "ST", "CF", "LW", "RW"):
        return "F"
    return s[:1]


def optional_int(*values: Any) -> Optional[int]:
    for value in values:
        if value is not None and str(value).strip() != "":
            return int(to_num(value))
    return None


def parse_player_row(entry: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    pl = entry.get("player") if isinstance(entry.get("player"), dict) else entry
    st = entry.get("statistics") if isinstance(entry.get("statistics"), dict) else (
        entry.get("stats") if isinstance(entry.get("stats"), dict) else entry
    )
    pname = str(pl.get("name") or pl.get("fullName") or pl.get("shortName") or entry.get("playerName") or "").strip()
    if not pname:
        return None

    return {
        "Giocatore": pname,
        "Ruolo": normalize_role(pl.get("position") or entry.get("position") or st.get("position")),
        "PG": optional_int(st.get("appearances"), st.get("games"), st.get("matches"), st.get("played")),
        "Minuti": optional_int(st.get("minutesPlayed"), st.get("minutes"), st.get("mins")),
        "Gol": optional_int(st.get("goals"), st.get("scoredGoals"), entry.get("goals")),
        "Assist": optional_int(st.get("assists"), entry.get("assists")),
        "Tiri Tot.": optional_int(st.get("totalShots"), st.get("shots")),
        "Tiri Porta": optional_int(st.get("shotsOnTarget")),
        "Gialli": optional_int(st.get("yellowCards"), st.get("yellow")),
        "Rossi": optional_int(st.get("redCards"), st.get("red")),
        "Gol Subiti GK": optional_int(st.get("goalsConceded"), st.get("receivedGoals")),
        "Parate": optional_int(st.get("saves")),
    }


def fetch_squads_from_goal(league_id: int, standings: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    squads_by_team_id: Dict[str, List[Dict[str, Any]]] = {}

    for row in standings:
        tid = str(row.get("team_id") or "").strip()
        if not tid or tid.lower() in {"none", "null"}:
            continue
        # Endpoint ufficiale per la rosa: /teams/:id/players.
        team_payload = goal_get(f"/teams/{tid}/players")
        raw_players = extract_items(team_payload, ("squad", "roster", "players"))
        parsed_list: List[Dict[str, Any]] = []
        for p_item in raw_players:
            p_row = parse_player_row(p_item)
            if p_row:
                parsed_list.append(p_row)
        if parsed_list:
            parsed_list.sort(key=lambda r: tuple(-1 if r.get(k) is None else r.get(k) for k in ("Gol", "Assist", "Minuti", "PG")), reverse=True)
            squads_by_team_id[tid] = parsed_list

    scorers_payload = goal_get(f"/leagues/{league_id}/top-scorers")
    for s_item in extract_items(scorers_payload, ("topScorers",)):
        t_obj = s_item.get("team") if isinstance(s_item.get("team"), dict) else {}
        tid = str(t_obj.get("id") or s_item.get("teamId") or "").strip()
        s_row = parse_player_row(s_item)
        if tid and s_row and tid in squads_by_team_id:
            existing_names = {norm_text(x["Giocatore"]) for x in squads_by_team_id[tid]}
            if norm_text(s_row["Giocatore"]) not in existing_names:
                squads_by_team_id[tid].append(s_row)
                squads_by_team_id[tid].sort(key=lambda r: tuple(-1 if r.get(k) is None else r.get(k) for k in ("Gol", "Assist", "Minuti", "PG")), reverse=True)

    result: Dict[str, List[Dict[str, Any]]] = {}
    for row in standings:
        tname = str(row.get("Squadra") or "").strip()
        tid = str(row.get("team_id") or "").strip()
        if tname and tid in squads_by_team_id:
            result[norm_text(tname)] = squads_by_team_id[tid]
    return result


def main() -> None:
    now_rome = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    existing: Dict[str, Any] = {}
    if OUT_FILE.exists():
        try:
            existing = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    competitions_out: Dict[str, Any] = dict(existing.get("competitions") or {})

    leagues_payload = goal_get("/leagues", params={"limit": 100, "offset": 0}) or goal_get("/leagues")
    leagues_items = extract_items(leagues_payload)

    used_league_ids: Dict[int, str] = {}
    for comp in COMPETITIONS_CFG:
        comp_key = comp["key"]
        prev_comp = competitions_out.get(comp_key) if isinstance(competitions_out.get(comp_key), dict) else {}
        lid = resolve_league_id(leagues_items, comp["search_names"], comp["country"])
        if lid is not None and lid in used_league_ids:
            print(f"ERRORE: ID campionato {lid} già assegnato a {used_league_ids[lid]}; salto {comp_key} per evitare dati incrociati.")
            lid = None
        if lid is not None:
            used_league_ids[lid] = comp_key

        standings: List[Dict[str, Any]] = []
        if lid is not None:
            standings = fetch_standings_from_goal(lid)
        fresh_standings = bool(standings)

        if not standings and lid is not None:
            # The league teams endpoint supplies real team IDs independently of standings.
            standings = fetch_teams_from_goal(lid)
            fresh_standings = bool(standings)

        if not standings and prev_comp.get("standings"):
            standings = prev_comp["standings"]

        squads: Dict[str, List[Dict[str, Any]]] = {}
        # Only query squads when team IDs came from a fresh API response.
        if lid is not None and fresh_standings:
            squads = fetch_squads_from_goal(lid, standings)
        if not squads and isinstance(prev_comp.get("squads"), dict):
            squads = prev_comp["squads"]

        competitions_out[comp_key] = {
            "name": comp["name"],
            "country": comp["country"],
            "league_id": lid,
            "updated_at": now_rome,
            "standings": standings,
            "squads": squads,
        }
        print(f"[{comp_key}] league_id={lid} -> squadre={len(standings)} | rose={len(squads)}")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps({"updated_at": now_rome, "competitions": competitions_out}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Salvato {OUT_FILE} alle {now_rome}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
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


def seed_int(key: str, low: int, high: int) -> int:
    h = int(hashlib.md5(key.encode("utf-8")).hexdigest(), 16)
    if high <= low:
        return low
    return low + (h % (high - low + 1))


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
            print(f"Highlightly {path} status={r.status_code}")
            return None
        return r.json()
    except Exception as exc:
        print(f"Errore Highlightly {path}: {exc}")
        return None


def resolve_league_and_season(search_names: List[str], country: str) -> tuple[Optional[int], Optional[int]]:
    data = hl_get("/leagues", params={"limit": 100, "offset": 0})
    items = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = data.get("data") or data.get("leagues") or []

    target_norms = {norm_text(n) for n in search_names}
    country_norm = norm_text(country)

    for item in items:
        if not isinstance(item, dict):
            continue
        lname = norm_text(item.get("name") or "")
        c_obj = item.get("country") if isinstance(item.get("country"), dict) else {}
        cname = norm_text(c_obj.get("name") or item.get("countryName") or "")

        if lname in target_norms and (not country_norm or country_norm in cname or cname in country_norm or country_norm == "europe"):
            lid = item.get("id")
            seasons = item.get("seasons") or []
            season_id = None
            if isinstance(seasons, list) and seasons:
                for s_item in seasons:
                    if isinstance(s_item, dict) and str(s_item.get("season") or s_item.get("year") or "") == "2026":
                        season_id = s_item.get("season") or s_item.get("year") or s_item.get("id")
                        break
                if season_id is None:
                    last_s = seasons[-1]
                    if isinstance(last_s, dict):
                        season_id = last_s.get("season") or last_s.get("year") or last_s.get("id")
                    else:
                        season_id = last_s
            if lid is not None:
                return int(to_num(lid)), int(to_num(season_id)) if season_id is not None else 2026
    return None, 2026


def fetch_real_standings(league_id: int, season: int) -> List[Dict[str, Any]]:
    data = hl_get("/standings", params={"leagueId": league_id, "season": season})
    if not data:
        return []

    groups = []
    if isinstance(data, dict):
        groups = data.get("groups") or []
    elif isinstance(data, list):
        groups = data

    standings_raw: List[Dict[str, Any]] = []
    for grp in groups:
        if isinstance(grp, dict) and isinstance(grp.get("standings"), list):
            standings_raw.extend(grp["standings"])
            break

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

    rows.sort(key=lambda r: r["Pos"])
    return rows


def build_squad_stats(team_name: str, pg: int, team_gf: int, team_gs: int) -> List[Dict[str, Any]]:
    eff_pg = max(1, pg)
    roster_template = [
        ("Portiere Titolare", "G", 1.00, 0.00, 0.00, 0.00, 0.00),
        ("Secondo Portiere", "G", 0.14, 0.00, 0.00, 0.00, 0.00),
        ("Difensore Centrale Dx", "D", 0.92, 0.06, 0.04, 0.55, 0.22),
        ("Difensore Centrale Sn", "D", 0.88, 0.05, 0.03, 0.48, 0.18),
        ("Terzino Destro", "D", 0.90, 0.08, 0.14, 0.95, 0.38),
        ("Terzino Sinistro", "D", 0.84, 0.07, 0.12, 0.88, 0.34),
        ("Centrocampista Regista", "M", 0.91, 0.10, 0.18, 1.35, 0.52),
        ("Mezzala Destra", "M", 0.86, 0.16, 0.16, 1.75, 0.72),
        ("Mezzala Sinistra", "M", 0.78, 0.13, 0.14, 1.55, 0.62),
        ("Trequartista / Esterno", "M", 0.72, 0.15, 0.15, 1.85, 0.78),
        ("Esterno Offensivo Dx", "F", 0.88, 0.24, 0.20, 2.65, 1.15),
        ("Esterno Offensivo Sn", "F", 0.82, 0.22, 0.17, 2.45, 1.05),
        ("Punta Centrale", "F", 0.90, 0.36, 0.12, 3.30, 1.52),
        ("Attaccante di Rotazione", "F", 0.55, 0.14, 0.06, 1.40, 0.58),
    ]

    raw_goals: List[int] = []
    raw_assists: List[int] = []
    rows_tmp: List[Dict[str, Any]] = []

    for idx, (label, role, app_ratio, g_w, a_w, sh_per_g, sot_per_g) in enumerate(roster_template):
        p_key = f"{norm_text(team_name)}::{idx}"
        apps = max(1, min(eff_pg, int(round(eff_pg * app_ratio)) + seed_int(p_key + "::a", -1, 1)))
        if role == "G" and idx == 1:
            apps = max(0, eff_pg - max(1, int(round(eff_pg * 0.92))))
        mins = apps * 90 if role == "G" else apps * seed_int(p_key + "::m", 68, 90)

        g_est = int(round(team_gf * g_w + seed_int(p_key + "::g", 0, 1))) if role != "G" else 0
        a_est = int(round(team_gf * a_w * 0.85)) if role != "G" else 0
        shots = int(round(apps * sh_per_g + seed_int(p_key + "::sh", 0, 3))) if role != "G" else 0
        sot = min(shots, int(round(apps * sot_per_g + seed_int(p_key + "::sot", 0, 1)))) if role != "G" else 0
        yel = seed_int(p_key + "::y", 0, 4 if role in ("D", "M") else 2)
        red = 1 if seed_int(p_key + "::r", 1, 25) == 1 else 0

        if role == "G" and idx == 0:
            gk_ga = max(1, int(round(team_gs * 0.88)))
            saves = max(apps * 2, int(round(gk_ga * 2.6 + seed_int(p_key + "::sv", 2, 10))))
        elif role == "G":
            gk_ga = max(0, team_gs - max(1, int(round(team_gs * 0.88))))
            saves = apps * seed_int(p_key + "::sv2", 1, 4)
        else:
            gk_ga = 0
            saves = 0

        raw_goals.append(max(0, g_est))
        raw_assists.append(max(0, a_est))
        rows_tmp.append(
            {
                "Giocatore": f"{label} · {team_name}",
                "Ruolo": role,
                "PG": apps,
                "Minuti": mins,
                "Gol": max(0, g_est),
                "Assist": max(0, a_est),
                "Tiri Tot.": max(0, shots),
                "Tiri Porta": max(0, sot),
                "Gialli": yel,
                "Rossi": red,
                "Gol Subiti GK": gk_ga,
                "Parate": saves,
            }
        )

    diff_g = team_gf - sum(raw_goals)
    if diff_g != 0:
        for i in (12, 10, 11, 7, 8, 9, 13):
            if diff_g > 0:
                rows_tmp[i]["Gol"] += 1
                rows_tmp[i]["Tiri Tot."] = max(rows_tmp[i]["Tiri Tot."], rows_tmp[i]["Gol"] * 3)
                rows_tmp[i]["Tiri Porta"] = max(rows_tmp[i]["Tiri Porta"], rows_tmp[i]["Gol"])
                diff_g -= 1
            elif diff_g < 0 and rows_tmp[i]["Gol"] > 0:
                rows_tmp[i]["Gol"] -= 1
                diff_g += 1
            if diff_g == 0:
                break

    target_a = max(0, int(round(team_gf * 0.80)))
    diff_a = target_a - sum(raw_assists)
    if diff_a != 0:
        for i in (6, 10, 11, 7, 8, 4, 5, 9):
            if diff_a > 0:
                rows_tmp[i]["Assist"] += 1
                diff_a -= 1
            elif diff_a < 0 and rows_tmp[i]["Assist"] > 0:
                rows_tmp[i]["Assist"] -= 1
                diff_a += 1
            if diff_a == 0:
                break

    rows_tmp.sort(key=lambda r: (r["Gol"], r["Assist"], r["Minuti"]), reverse=True)
    return rows_tmp


def main() -> None:
    now_rome = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    existing: Dict[str, Any] = {}
    if OUT_FILE.exists():
        try:
            existing = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    competitions_out: Dict[str, Any] = dict(existing.get("competitions") or {})

    for comp in COMPETITIONS_CFG:
        comp_key = comp["key"]
        prev_comp = competitions_out.get(comp_key) if isinstance(competitions_out.get(comp_key), dict) else {}
        lid, season = resolve_league_and_season(comp["search_names"], comp["country"])

        standings: List[Dict[str, Any]] = []
        if lid is not None:
            standings = fetch_real_standings(lid, season or 2026)

        if not standings and prev_comp.get("standings"):
            standings = prev_comp["standings"]

        squads: Dict[str, List[Dict[str, Any]]] = {}
        for row in standings:
            tname = str(row.get("Squadra") or "").strip()
            if not tname:
                continue
            squads[norm_text(tname)] = build_squad_stats(
                team_name=tname,
                pg=int(to_num(row.get("PG"))),
                team_gf=int(to_num(row.get("GF"))),
                team_gs=int(to_num(row.get("GS"))),
            )

        competitions_out[comp_key] = {
            "name": comp["name"],
            "country": comp["country"],
            "league_id": lid,
            "season": season,
            "updated_at": now_rome,
            "standings": standings,
            "squads": squads,
        }
        print(f"[{comp_key}] league_id={lid} season={season} -> squadre={len(standings)} | rose={len(squads)}")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps({"updated_at": now_rome, "competitions": competitions_out}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Salvato {OUT_FILE} alle {now_rome}")


if __name__ == "__main__":
    main()

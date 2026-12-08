from __future__ import annotations

import json
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright

ROME_TZ = ZoneInfo("Europe/Rome")
OUT_FILE = Path(__file__).resolve().parent.parent / "data" / "sofascore_cache.json"

COMPETITIONS_SOFASCORE = [
    {"key": "Serie A", "name": "Serie A", "country": "Italy", "tournament_id": 23},
    {"key": "Premier League", "name": "Premier League", "country": "England", "tournament_id": 17},
    {"key": "La Liga", "name": "La Liga", "country": "Spain", "tournament_id": 8},
    {"key": "Bundesliga", "name": "Bundesliga", "country": "Germany", "tournament_id": 35},
    {"key": "Ligue 1", "name": "Ligue 1", "country": "France", "tournament_id": 34},
    {"key": "Champions League", "name": "Champions League", "country": "Europe", "tournament_id": 7},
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


def sf_fetch_json(page: Any, url: str, retries: int = 2) -> Optional[dict]:
    for attempt in range(retries + 1):
        try:
            raw = page.evaluate(
                """async (targetUrl) => {
                    try {
                        const res = await fetch(targetUrl, {
                            headers: { "Accept": "application/json, text/plain, */*" }
                        });
                        if (!res.ok) return { __error_status: res.status };
                        return await res.json();
                    } catch (e) {
                        return { __error_msg: String(e) };
                    }
                }""",
                url,
            )
            if isinstance(raw, dict) and "__error_status" not in raw and "__error_msg" not in raw:
                return raw
            status = raw.get("__error_status") if isinstance(raw, dict) else None
            if status in (403, 429) or attempt < retries:
                time.sleep(2.0 * (attempt + 1))
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None


def get_current_season_id(page: Any, tournament_id: int) -> Optional[int]:
    data = sf_fetch_json(page, f"https://api.sofascore.com/api/v1/unique-tournament/{tournament_id}/seasons")
    seasons = (data or {}).get("seasons") or []
    if isinstance(seasons, list) and seasons:
        first = seasons[0]
        if isinstance(first, dict) and first.get("id") is not None:
            return int(first["id"])
    return None


def parse_form(form_raw: Any) -> str:
    if isinstance(form_raw, list):
        chars = []
        for x in form_raw:
            u = str(x).upper()
            if u in ("W", "V"):
                chars.append("V")
            elif u in ("D", "P"):
                chars.append("P")
            elif u in ("L", "S"):
                chars.append("S")
        return "-".join(chars[-5:]) if chars else "-"
    return "-"


def fetch_standings(page: Any, tournament_id: int, season_id: int) -> List[Dict[str, Any]]:
    data = sf_fetch_json(
        page,
        f"https://api.sofascore.com/api/v1/unique-tournament/{tournament_id}/season/{season_id}/standings/total",
    )
    standings_groups = (data or {}).get("standings") or []
    rows: List[Dict[str, Any]] = []

    for grp in standings_groups:
        if not isinstance(grp, dict):
            continue
        for item in grp.get("rows") or []:
            if not isinstance(item, dict):
                continue
            team_obj = item.get("team") or {}
            pg = int(to_num(item.get("matches")))
            v = int(to_num(item.get("wins")))
            p = int(to_num(item.get("draws")))
            s = int(to_num(item.get("losses")))
            gf = int(to_num(item.get("scoresFor")))
            gs = int(to_num(item.get("scoresAgainst")))
            dr = gf - gs
            pt = int(to_num(item.get("points")))
            rows.append(
                {
                    "Pos": int(to_num(item.get("position"))) or (len(rows) + 1),
                    "team_id": str(team_obj.get("id") or ""),
                    "Squadra": str(team_obj.get("name") or "-"),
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
                    "Forma": parse_form(item.get("form")),
                }
            )
    return rows


def fetch_team_players_and_stats(page: Any, team_id: str, tournament_id: int, season_id: int) -> List[Dict[str, Any]]:
    if not team_id or not str(team_id).isdigit():
        return []

    players_map: Dict[str, Dict[str, Any]] = {}

    sq_data = sf_fetch_json(page, f"https://api.sofascore.com/api/v1/team/{team_id}/players")
    for entry in (sq_data or {}).get("players") or []:
        pl = entry.get("player") if isinstance(entry, dict) and isinstance(entry.get("player"), dict) else (entry if isinstance(entry, dict) else {})
        pid = str(pl.get("id") or "")
        pname = str(pl.get("name") or pl.get("shortName") or "").strip()
        if not pname:
            continue
        key = pid or norm_text(pname)
        players_map[key] = {
            "Giocatore": pname,
            "Ruolo": str(pl.get("position") or "-"),
            "PG": 0,
            "Minuti": 0,
            "Gol": 0,
            "Assist": 0,
            "Tiri Tot.": 0,
            "Tiri Porta": 0,
            "Gialli": 0,
            "Rossi": 0,
            "Gol Subiti GK": 0,
            "Parate": 0,
        }

    st_data = sf_fetch_json(
        page,
        f"https://api.sofascore.com/api/v1/team/{team_id}/unique-tournament/{tournament_id}/season/{season_id}/statistics/overall",
    )
    for entry in (st_data or {}).get("statistics") or []:
        if not isinstance(entry, dict):
            continue
        pl = entry.get("player") if isinstance(entry.get("player"), dict) else {}
        stat = entry.get("statistics") if isinstance(entry.get("statistics"), dict) else entry
        pid = str(pl.get("id") or "")
        pname = str(pl.get("name") or pl.get("shortName") or "").strip()
        if not pname:
            continue
        key = pid or norm_text(pname)
        row = players_map.setdefault(
            key,
            {
                "Giocatore": pname,
                "Ruolo": str(pl.get("position") or "-"),
                "PG": 0,
                "Minuti": 0,
                "Gol": 0,
                "Assist": 0,
                "Tiri Tot.": 0,
                "Tiri Porta": 0,
                "Gialli": 0,
                "Rossi": 0,
                "Gol Subiti GK": 0,
                "Parate": 0,
            },
        )
        row["PG"] = int(to_num(stat.get("appearances")))
        row["Minuti"] = int(to_num(stat.get("minutesPlayed")))
        row["Gol"] = int(to_num(stat.get("goals")))
        row["Assist"] = int(to_num(stat.get("assists")))
        row["Tiri Tot."] = int(to_num(stat.get("totalShots")))
        row["Tiri Porta"] = int(to_num(stat.get("shotsOnTarget")))
        row["Gialli"] = int(to_num(stat.get("yellowCards")))
        row["Rossi"] = int(to_num(stat.get("redCards")))
        row["Gol Subiti GK"] = int(to_num(stat.get("goalsConceded")))
        row["Parate"] = int(to_num(stat.get("saves")))

    out = list(players_map.values())
    out.sort(key=lambda x: (x["Minuti"], x["PG"], x["Gol"]), reverse=True)
    return out


def main() -> None:
    now_rome = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    existing: Dict[str, Any] = {}
    if OUT_FILE.exists():
        try:
            existing = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    competitions_out: Dict[str, Any] = existing.get("competitions") if isinstance(existing.get("competitions"), dict) else {}
    synced_count = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            locale="it-IT",
        )
        page = context.new_page()
        page.set_default_timeout(20000)

        try:
            page.goto("https://www.sofascore.com/", wait_until="domcontentloaded", timeout=25000)
            time.sleep(2.0)
        except Exception as exc:
            print(f"Avviso apertura home Sofascore: {exc}")

        for comp in COMPETITIONS_SOFASCORE:
            comp_key = comp["key"]
            tid = int(comp["tournament_id"])
            prev_comp = competitions_out.get(comp_key) if isinstance(competitions_out.get(comp_key), dict) else {}

            season_id = get_current_season_id(page, tid)
            if not season_id:
                print(f"[{comp_key}] Stagione non trovata, mantengo eventuale cache precedente.")
                if prev_comp:
                    competitions_out[comp_key] = prev_comp
                continue

            standings = fetch_standings(page, tid, season_id)
            if not standings and prev_comp.get("standings"):
                standings = prev_comp["standings"]

            squads: Dict[str, List[Dict[str, Any]]] = dict(prev_comp.get("squads") or {})
            for st_row in standings:
                t_id = str(st_row.get("team_id") or "")
                t_name = str(st_row.get("Squadra") or "")
                if t_id and t_name:
                    pl_list = fetch_team_players_and_stats(page, t_id, tid, season_id)
                    if pl_list:
                        squads[norm_text(t_name)] = pl_list
                    time.sleep(0.25)

            if standings or squads:
                synced_count += 1

            competitions_out[comp_key] = {
                "name": comp["name"],
                "country": comp["country"],
                "tournament_id": tid,
                "season_id": season_id,
                "updated_at": now_rome,
                "standings": standings,
                "squads": squads,
            }
            print(f"[{comp_key}] season_id={season_id} | squadre={len(standings)} | rose={len(squads)}")
            time.sleep(0.4)

        browser.close()

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": now_rome,
        "competitions": competitions_out,
    }
    OUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Completato sync Sofascore alle {now_rome} (competizioni popolate: {synced_count}) -> {OUT_FILE}")


if __name__ == "__main__":
    main()

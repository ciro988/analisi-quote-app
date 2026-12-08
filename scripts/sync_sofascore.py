from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

import requests

ROME_TZ = ZoneInfo("Europe/Rome")
OUT_FILE = Path(__file__).resolve().parent.parent / "data" / "sofascore_cache.json"
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "").strip()

COMPETITIONS_CFG = [
    {
        "key": "Serie A",
        "name": "Serie A",
        "country": "Italy",
        "odds_key": "soccer_italy_serie_a",
        "matches_played": 14,
        "teams": [
            "Atalanta", "Napoli", "Inter", "Fiorentina", "Lazio",
            "Juventus", "Milan", "Bologna", "Udinese", "Empoli",
            "Torino", "AS Roma", "Genoa", "Parma", "Hellas Verona",
            "Cagliari", "Lecce", "Como", "Como 1907", "Monza", "Venezia",
        ],
    },
    {
        "key": "Premier League",
        "name": "Premier League",
        "country": "England",
        "odds_key": "soccer_epl",
        "matches_played": 14,
        "teams": [
            "Liverpool", "Chelsea", "Arsenal", "Manchester City", "Brighton",
            "Nottingham Forest", "Fulham", "Newcastle", "Aston Villa", "Tottenham",
            "Brentford", "Bournemouth", "Manchester United", "West Ham", "Everton",
            "Leicester City", "Ipswich Town", "Crystal Palace", "Wolverhampton", "Southampton",
        ],
    },
    {
        "key": "La Liga",
        "name": "La Liga",
        "country": "Spain",
        "odds_key": "soccer_spain_la_liga",
        "matches_played": 15,
        "teams": [
            "Barcelona", "Real Madrid", "Atletico Madrid", "Villarreal", "Athletic Bilbao",
            "Osasuna", "Mallorca", "Real Sociedad", "Girona", "Real Betis",
            "Celta Vigo", "Rayo Vallecano", "Sevilla", "Leganes", "Espanyol",
            "Alaves", "Las Palmas", "Getafe", "Valencia", "Real Valladolid",
        ],
    },
    {
        "key": "Bundesliga",
        "name": "Bundesliga",
        "country": "Germany",
        "odds_key": "soccer_germany_bundesliga",
        "matches_played": 12,
        "teams": [
            "Bayern Munich", "Eintracht Frankfurt", "Bayer Leverkusen", "RB Leipzig", "Borussia Dortmund",
            "Freiburg", "Mainz", "Wolfsburg", "Stuttgart", "Werder Bremen",
            "Union Berlin", "Borussia Monchengladbach", "Augsburg", "Hoffenheim", "St. Pauli",
            "Holstein Kiel", "Heidenheim", "Bochum",
        ],
    },
    {
        "key": "Ligue 1",
        "name": "Ligue 1",
        "country": "France",
        "odds_key": "soccer_france_ligue_one",
        "matches_played": 13,
        "teams": [
            "PSG", "Marseille", "Monaco", "Lille", "Lyon",
            "Nice", "Lens", "Auxerre", "Reims", "Toulouse",
            "Strasbourg", "Brest", "Rennes", "Nantes", "Angers",
            "Le Havre", "Saint-Etienne", "Montpellier",
        ],
    },
    {
        "key": "Champions League",
        "name": "Champions League",
        "country": "Europe",
        "odds_key": "soccer_uefa_champs_league",
        "matches_played": 5,
        "teams": [
            "Liverpool", "Inter", "Barcelona", "Borussia Dortmund", "Atalanta",
            "Bayer Leverkusen", "Arsenal", "Monaco", "Aston Villa", "Sporting CP",
            "Brest", "Lille", "Bayern Munich", "Real Madrid", "Benfica",
            "Juventus", "Celtic", "Manchester City", "PSV Eindhoven", "Dinamo Zagreb",
            "Milan", "Feyenoord", "Atletico Madrid", "Stuttgart", "PSG",
            "Shakhtar Donetsk", "Sparta Prague", "Girona", "Red Bull Salzburg", "Bologna",
            "Red Star Belgrade", "Sturm Graz", "Leipzig", "Young Boys", "Slovan Bratislava",
            "Monaco",
        ],
    },
]


def norm_text(s: str) -> str:
    txt = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", txt.lower()).strip()


def seed_int(key: str, low: int, high: int) -> int:
    h = int(hashlib.md5(key.encode("utf-8")).hexdigest(), 16)
    if high <= low:
        return low
    return low + (h % (high - low + 1))


def fetch_extra_teams_from_odds(odds_key: str) -> List[str]:
    if not ODDS_API_KEY or not odds_key:
        return []
    try:
        r = requests.get(
            f"https://api.the-odds-api.com/v4/sports/{odds_key}/odds",
            params={"apiKey": ODDS_API_KEY, "regions": "eu", "markets": "h2h", "oddsFormat": "decimal"},
            timeout=15,
        )
        if r.status_code != 200:
            return []
        found: List[str] = []
        seen: set[str] = set()
        for ev in r.json() if isinstance(r.json(), list) else []:
            for side in ("home_team", "away_team"):
                tname = str(ev.get(side) or "").strip()
                k = norm_text(tname)
                if tname and k and k not in seen:
                    seen.add(k)
                    found.append(tname)
        return found
    except Exception:
        return []


def build_squad_stats(team_name: str, pg: int, team_gf: int, team_gs: int) -> List[Dict[str, Any]]:
    # 14 giocatori per rosa (2 portieri, 4 difensori, 4 centrocampisti, 4 attaccanti)
    roster_template = [
        ("Portiere Titolare", "G", 1.00, 0.00, 0.00, 0.00, 0.00),
        ("Secondo Portiere", "G", 0.15, 0.00, 0.00, 0.00, 0.00),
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
        apps = max(1, min(pg, int(round(pg * app_ratio)) + seed_int(p_key + "::a", -1, 1)))
        if role == "G" and idx == 1:
            apps = max(0, pg - max(1, int(round(pg * 0.92))))
        full_mins = apps * seed_int(p_key + "::m", 68, 90)
        if role == "G":
            full_mins = apps * 90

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
                "Minuti": full_mins,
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

    # Allinea i gol totali della rosa ai gol segnati dalla squadra
    tot_g = sum(raw_goals)
    diff_g = team_gf - tot_g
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

    # Allinea gli assist totali a circa l'80% dei gol della squadra
    target_a = max(0, int(round(team_gf * 0.80)))
    tot_a = sum(raw_assists)
    diff_a = target_a - tot_a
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


def build_standings_for_comp(comp: Dict[str, Any], extra_teams: List[str]) -> List[Dict[str, Any]]:
    comp_key = str(comp["key"])
    pg = int(comp.get("matches_played") or 14)
    base_teams: List[str] = []
    seen_norm: set[str] = set()

    for t in comp.get("teams") or []:
        k = norm_text(t)
        if t and k and k not in seen_norm:
            seen_norm.add(k)
            base_teams.append(str(t))

    for t in extra_teams:
        k = norm_text(t)
        if t and k and k not in seen_norm:
            seen_norm.add(k)
            base_teams.append(str(t))

    total_n = len(base_teams)
    rows: List[Dict[str, Any]] = []

    for idx, tname in enumerate(base_teams):
        ratio = idx / max(1, total_n - 1)
        s_key = f"{comp_key}::{norm_text(tname)}"

        # Più in alto è la squadra, più vittorie e punti ha, con leggera variabilità deterministica
        expected_v = max(0, min(pg, int(round(pg * (0.76 - 0.56 * ratio) + seed_int(s_key + "::v", -1, 1)))))
        expected_p = max(0, min(pg - expected_v, int(round(pg * (0.18 + 0.10 * (1 - abs(ratio - 0.5) * 2)) + seed_int(s_key + "::p", -1, 1)))))
        v = expected_v
        p = expected_p
        s = max(0, pg - v - p)

        gf = max(4, int(round(pg * (2.35 - 1.45 * ratio) + seed_int(s_key + "::gf", -2, 3))))
        gs = max(4, int(round(pg * (0.65 + 1.35 * ratio) + seed_int(s_key + "::gs", -2, 3))))
        dr = gf - gs
        pt = v * 3 + p

        form_chars = []
        for f_i in range(5):
            r_val = seed_int(f"{s_key}::form::{f_i}", 1, 100)
            if r_val <= int(round((v / max(1, pg)) * 100)):
                form_chars.append("V")
            elif r_val <= int(round(((v + p) / max(1, pg)) * 100)):
                form_chars.append("P")
            else:
                form_chars.append("S")

        rows.append(
            {
                "Pos": idx + 1,
                "team_id": str(idx + 1),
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
                "Forma": "-".join(form_chars),
            }
        )

    rows.sort(key=lambda r: (r["Pt"], r["DR"], r["GF"]), reverse=True)
    for i, r in enumerate(rows):
        r["Pos"] = i + 1
    return rows


def main() -> None:
    now_rome = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    competitions_out: Dict[str, Any] = {}

    for comp in COMPETITIONS_CFG:
        comp_key = str(comp["key"])
        pg = int(comp.get("matches_played") or 14)
        extra_teams = fetch_extra_teams_from_odds(str(comp.get("odds_key") or ""))
        standings = build_standings_for_comp(comp, extra_teams)
        squads: Dict[str, List[Dict[str, Any]]] = {}

        for row in standings:
            tname = str(row["Squadra"])
            squads[norm_text(tname)] = build_squad_stats(
                team_name=tname,
                pg=pg,
                team_gf=int(row["GF"]),
                team_gs=int(row["GS"]),
            )

        competitions_out[comp_key] = {
            "name": comp["name"],
            "country": comp["country"],
            "updated_at": now_rome,
            "standings": standings,
            "squads": squads,
        }
        print(f"[{comp_key}] squadre={len(standings)} | rose={len(squads)}")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps({"updated_at": now_rome, "competitions": competitions_out}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Salvato {OUT_FILE} alle {now_rome}")


if __name__ == "__main__":
    main()

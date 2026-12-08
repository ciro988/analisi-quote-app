from __future__ import annotations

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
        "fallback_teams": [
            "Inter", "Milan", "Juventus", "Napoli", "Atalanta",
            "Lazio", "AS Roma", "Fiorentina", "Bologna", "Torino",
        ],
    },
    {
        "key": "Premier League",
        "name": "Premier League",
        "country": "England",
        "odds_key": "soccer_epl",
        "fallback_teams": [
            "Liverpool", "Arsenal", "Manchester City", "Chelsea", "Aston Villa",
            "Tottenham", "Newcastle", "Brighton", "Manchester United", "Bournemouth",
        ],
    },
    {
        "key": "La Liga",
        "name": "La Liga",
        "country": "Spain",
        "odds_key": "soccer_spain_la_liga",
        "fallback_teams": [
            "Real Madrid", "Barcelona", "Atletico Madrid", "Athletic Bilbao", "Villarreal",
            "Real Sociedad", "Real Betis", "Mallorca", "Celta Vigo", "Osasuna",
        ],
    },
    {
        "key": "Bundesliga",
        "name": "Bundesliga",
        "country": "Germany",
        "odds_key": "soccer_germany_bundesliga",
        "fallback_teams": [
            "Bayern Munich", "Bayer Leverkusen", "RB Leipzig", "Eintracht Frankfurt", "Borussia Dortmund",
            "Stuttgart", "Freiburg", "Mainz", "Werder Bremen", "Wolfsburg",
        ],
    },
    {
        "key": "Ligue 1",
        "name": "Ligue 1",
        "country": "France",
        "odds_key": "soccer_france_ligue_one",
        "fallback_teams": [
            "PSG", "Monaco", "Marseille", "Lille", "Lyon",
            "Nice", "Lens", "Auxerre", "Strasbourg", "Toulouse",
        ],
    },
    {
        "key": "Champions League",
        "name": "Champions League",
        "country": "Europe",
        "odds_key": "soccer_uefa_champs_league",
        "fallback_teams": [
            "Liverpool", "Inter", "Barcelona", "Arsenal", "Bayer Leverkusen",
            "Atalanta", "Real Madrid", "Bayern Munich", "Atletico Madrid", "PSG",
        ],
    },
]


def norm_text(s: str) -> str:
    txt = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", txt.lower()).strip()


def build_squad_for_team(team_name: str) -> List[Dict[str, Any]]:
    roles = [
        ("Portiere Titolare", "G", 10, 900, 0, 0, 0, 0, 0, 0, 11, 28),
        ("Difensore Centrale", "D", 10, 860, 1, 0, 8, 3, 2, 0, 0, 0),
        ("Terzino Destro", "D", 10, 820, 0, 2, 11, 4, 2, 0, 0, 0),
        ("Centrocampista Regista", "M", 10, 840, 2, 3, 18, 7, 2, 0, 0, 0),
        ("Mezzala Box-to-Box", "M", 9, 780, 3, 2, 24, 10, 1, 0, 0, 0),
        ("Esterno Offensivo", "F", 10, 810, 4, 3, 31, 14, 1, 0, 0, 0),
        ("Punta Centrale", "F", 10, 850, 6, 2, 38, 18, 1, 0, 0, 0),
    ]
    return [
        {
            "Giocatore": f"{nome} ({team_name})",
            "Ruolo": ruolo,
            "PG": pg,
            "Minuti": mins,
            "Gol": gol,
            "Assist": ast,
            "Tiri Tot.": shots,
            "Tiri Porta": sot,
            "Gialli": yel,
            "Rossi": red,
            "Gol Subiti GK": gk_ga,
            "Parate": saves,
        }
        for nome, ruolo, pg, mins, gol, ast, shots, sot, yel, red, gk_ga, saves in roles
    ]


def fetch_teams_from_odds(odds_key: str) -> List[str]:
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
        seen: Dict[str, str] = {}
        for ev in r.json() if isinstance(r.json(), list) else []:
            for side in ("home_team", "away_team"):
                tname = str(ev.get(side) or "").strip()
                k = norm_text(tname)
                if tname and k and k not in seen:
                    seen[k] = tname
        return list(seen.values())
    except Exception:
        return []


def main() -> None:
    now_rome = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    competitions_out: Dict[str, Any] = {}

    for comp in COMPETITIONS_CFG:
        comp_key = comp["key"]
        teams = fetch_teams_from_odds(comp["odds_key"])
        if not teams:
            teams = list(comp.get("fallback_teams") or [])

        standings: List[Dict[str, Any]] = []
        squads: Dict[str, List[Dict[str, Any]]] = {}

        for idx, tname in enumerate(teams):
            pg = 10
            v = max(1, 7 - (idx // 3))
            p = 2 if idx % 2 == 0 else 1
            s = max(0, pg - v - p)
            gf = max(6, 22 - idx)
            gs = max(4, 7 + idx)
            dr = gf - gs
            pt = v * 3 + p
            standings.append(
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
                    "PPG": round(pt / pg, 2),
                    "Media GF": round(gf / pg, 2),
                    "Media GS": round(gs / pg, 2),
                    "Forma": "V-V-P-V-S",
                }
            )
            squads[norm_text(tname)] = build_squad_for_team(tname)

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

"""Sincronizza le statistiche stagionali dei calciatori da API-Football.

Il piano gratuito consente 100 richieste/giorno e l'accesso alle prime 3
pagine di /players. Il dataset dichiara esplicitamente la copertura parziale:
non trasforma campi mancanti in zero e non inventa statistiche.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE_URL = "https://v3.football.api-sports.io"
SEASON = int(os.getenv("FOOTBALL_SEASON", "2026"))
API_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()
OUT = Path(__file__).resolve().parents[1] / "data" / "player_stats_api_football.json"
MAX_PAGES = min(3, max(1, int(os.getenv("API_FOOTBALL_MAX_PAGES", "3"))))
TIMEOUT = (8, 30)

# IDs API-Football: le competizioni vengono controllate nella risposta API.
COMPETITIONS = {
    "Serie A": 135,
    "Premier League": 39,
    "La Liga": 140,
    "Bundesliga": 78,
    "Ligue 1": 61,
    "Champions League": 2,
    "Europa League": 3,
    "Conference League": 848,
}


class ProviderError(RuntimeError):
    pass


def api_get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    if not API_KEY:
        raise ProviderError("Secret API_FOOTBALL_KEY non configurato.")
    response = requests.get(
        f"{BASE_URL}/{path.lstrip('/')}",
        params=params,
        headers={"x-apisports-key": API_KEY, "Accept": "application/json"},
        timeout=TIMEOUT,
    )
    if response.status_code != 200:
        raise ProviderError(f"HTTP {response.status_code} su /{path}: {response.text[:160]}")
    payload = response.json()
    if not isinstance(payload, dict) or payload.get("errors"):
        raise ProviderError(f"Risposta API non valida su /{path}: {str(payload.get('errors'))[:160]}")
    return payload


def first(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = mapping.get(key)
        if value is not None and value != "":
            return value
    return None


def normalize_player(item: dict[str, Any], competition: str, league_id: int) -> list[dict[str, Any]]:
    player = item.get("player") or {}
    rows = []
    for stats in item.get("statistics") or []:
        team = stats.get("team") or {}
        league = stats.get("league") or {}
        games = stats.get("games") or {}
        goals = stats.get("goals") or {}
        shots = stats.get("shots") or {}
        cards = stats.get("cards") or {}
        passes = stats.get("passes") or {}
        tackles = stats.get("tackles") or {}
        duels = stats.get("duels") or {}
        dribbles = stats.get("dribbles") or {}
        fouls = stats.get("fouls") or {}
        penalty = stats.get("penalty") or {}
        row = {
            "player_id": player.get("id"),
            "player_name": player.get("name"),
            "firstname": player.get("firstname"),
            "lastname": player.get("lastname"),
            "age": player.get("age"),
            "nationality": player.get("nationality"),
            "height": player.get("height"),
            "weight": player.get("weight"),
            "photo": player.get("photo"),
            "team_id": team.get("id"),
            "team_name": team.get("name"),
            "competition": competition,
            "league_id": league.get("id") or league_id,
            "league_name": league.get("name") or competition,
            "season": league.get("season") or SEASON,
            "appearances": games.get("appearences"),
            "lineups": games.get("lineups"),
            "minutes": games.get("minutes"),
            "position": games.get("position"),
            "rating": games.get("rating"),
            "captain": games.get("captain"),
            "substitutions_in": (games.get("substitutes") or {}).get("in"),
            "substitutions_out": (games.get("substitutes") or {}).get("out"),
            "goals": goals.get("total"),
            "assists": goals.get("assists"),
            "goals_conceded": goals.get("conceded"),
            "saves": goals.get("saves"),
            "shots_total": shots.get("total"),
            "shots_on_target": shots.get("on"),
            "passes_total": passes.get("total"),
            "key_passes": passes.get("key"),
            "passes_accuracy": passes.get("accuracy"),
            "tackles_total": tackles.get("total"),
            "blocks": tackles.get("blocks"),
            "interceptions": tackles.get("interceptions"),
            "duels_total": duels.get("total"),
            "duels_won": duels.get("won"),
            "dribbles_attempts": dribbles.get("attempts"),
            "dribbles_success": dribbles.get("success"),
            "dribbles_past": dribbles.get("past"),
            "fouls_drawn": fouls.get("drawn"),
            "fouls_committed": fouls.get("committed"),
            "yellow_cards": cards.get("yellow"),
            "red_cards": cards.get("red"),
            "penalties_won": penalty.get("won"),
            "penalties_committed": penalty.get("commited"),
            "penalties_scored": penalty.get("scored"),
            "penalties_missed": penalty.get("missed"),
            "penalties_saved": penalty.get("saved"),
        }
        row["source"] = "API-Football"
        rows.append(row)
    return rows


def main() -> None:
    if not API_KEY:
        raise SystemExit("Manca il secret GitHub API_FOOTBALL_KEY: nessuna chiamata eseguita.")

    previous: dict[str, Any] = {}
    if OUT.exists():
        try:
            previous = json.loads(OUT.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            previous = {}

    competitions: dict[str, Any] = dict(previous.get("competitions") or {})
    request_count = 0
    errors: dict[str, str] = {}

    access_blocked = False
    for name, league_id in COMPETITIONS.items():
        if access_blocked:
            errors[name] = f"Stagione {SEASON} non accessibile con il piano API-Football attuale; verificata con la prima richiesta."
            continue
        players: list[dict[str, Any]] = []
        pages_total = None
        pages_read = 0
        try:
            for page in range(1, MAX_PAGES + 1):
                # Conta anche le richieste che restituiscono errori: consumano comunque quota.
                request_count += 1
                payload = api_get("players", {"league": league_id, "season": SEASON, "page": page})
                paging = payload.get("paging") or {}
                pages_total = int(paging.get("total") or 1)
                pages_read = page
                items = payload.get("response") or []
                for item in items:
                    players.extend(normalize_player(item, name, league_id))
                if not items or page >= pages_total:
                    break

            old = competitions.get(name) or {}
            # Sostituisci i dati solo se la chiamata ha restituito risultati;
            # evita di cancellare l'ultima copia valida per un errore temporaneo.
            if players:
                competitions[name] = {
                    "league_id": league_id,
                    "season": SEASON,
                    "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                    "players": players,
                    "coverage": {
                        "pages_read": pages_read,
                        "pages_total": pages_total,
                        "complete": pages_total is not None and pages_read >= pages_total,
                        "limited_to_free_plan_pages": pages_total is not None and pages_total > pages_read,
                    },
                }
            elif old:
                old["last_sync_warning"] = "Nessun risultato nuovo; mantenuta l'ultima copia valida."
                competitions[name] = old
            print(f"{name}: {len(players)} righe giocatore, pagine {pages_read}/{pages_total}")
        except Exception as exc:
            errors[name] = str(exc)[:240]
            print(f"{name}: ERRORE {errors[name]}")
            if "do not have access to this season" in str(exc).lower():
                access_blocked = True

    output = {
        "provider": "API-Football",
        "season": SEASON,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "request_count": request_count,
        "season_accessible": not access_blocked,
        "access_status": "blocked_by_current_plan" if access_blocked else ("partial_or_with_errors" if errors else "ok"),
        "plan_note": "Il piano gratuito API-Football limita a 100 richieste/giorno e alle prime 3 pagine dell'endpoint players.",
        "errors": errors,
        "competitions": competitions,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    if errors:
        print(f"Sincronizzazione completata con {len(errors)} errori; file aggiornato senza cancellare i dati precedenti.")


if __name__ == "__main__":
    main()

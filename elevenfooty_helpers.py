"""Accesso locale al dataset pubblico 11footy (SQLite, CC BY-NC 4.0).

Scarica solo i database delle competizioni richieste e il database giocatori.
Non fa scraping di portali protetti e non usa API key. La freschezza della release
viene controllata: i dati vecchi non vengono etichettati come attuali.
"""
from __future__ import annotations

import json
import lzma
import math
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RELEASE_API = "https://api.github.com/repos/fm-devlab/11footy-dataset/releases/latest"
CACHE_DIR = Path(os.environ.get("WINPULSE_DATA_DIR", "/tmp/winpulse_11footy"))
TIMEOUT = (15, 180)
MAX_RELEASE_AGE_DAYS = 8

COMPETITION_ASSETS = {
    "Serie A": "italy.serie-a.db.xz",
    "Premier League": "england.premier-league.db.xz",
    "La Liga": "spain.la-liga.db.xz",
    "Bundesliga": "germany.bundesliga.db.xz",
    "Ligue 1": "france.ligue-1.db.xz",
    "Champions League": "european-cups.champions-league.db.xz",
    "Europa League": "european-cups.europa-league.db.xz",
    "Conference League": "european-cups.conference-league.db.xz",
}

class DatasetError(RuntimeError):
    pass


def _get_json(url: str) -> dict[str, Any]:
    try:
        import requests
        response = requests.get(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "WINPULSE-football-data-reader/1.0"}, timeout=TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        raise DatasetError(f"Fonte dati non raggiungibile ({type(exc).__name__}).") from None
    if not isinstance(payload, dict):
        raise DatasetError("Risposta della fonte non valida.")
    return payload


def latest_release() -> dict[str, Any]:
    payload = _get_json(RELEASE_API)
    tag = str(payload.get("tag_name") or "")
    published = str(payload.get("published_at") or "")
    if not tag or not published:
        raise DatasetError("La release non dichiara tag e data di pubblicazione.")
    try:
        published_dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
    except ValueError:
        raise DatasetError("Data della release non interpretabile.")
    age_days = max(0.0, (datetime.now(timezone.utc) - published_dt).total_seconds() / 86400)
    assets = {str(a.get("name")): str(a.get("browser_download_url")) for a in payload.get("assets", []) if a.get("name") and a.get("browser_download_url")}
    return {
        "tag": tag, "published_at": published, "age_days": round(age_days, 1),
        "fresh": age_days <= MAX_RELEASE_AGE_DAYS, "assets": assets,
        "html_url": str(payload.get("html_url") or "https://github.com/fm-devlab/11footy-dataset/releases"),
    }


def _download_xz(url: str, destination: Path) -> Path:
    try:
        import requests
    except ImportError:
        raise DatasetError("Lettore HTTP non disponibile nell'ambiente.") from None
    destination.parent.mkdir(parents=True, exist_ok=True)
    compressed = destination.with_suffix(destination.suffix + ".xz.part")
    try:
        with requests.get(url, stream=True, headers={"User-Agent": "WINPULSE-football-data-reader/1.0"}, timeout=TIMEOUT) as response:
            response.raise_for_status()
            with compressed.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        handle.write(chunk)
        with lzma.open(compressed, "rb") as source, destination.open("wb") as target:
            while True:
                chunk = source.read(1024 * 1024)
                if not chunk:
                    break
                target.write(chunk)
    except Exception as exc:
        compressed.unlink(missing_ok=True)
        destination.unlink(missing_ok=True)
        raise DatasetError(f"Download/estrazione non riusciti ({type(exc).__name__}).") from None
    compressed.unlink(missing_ok=True)
    return destination


def ensure_database(release: dict[str, Any], asset_name: str) -> Path:
    url = release["assets"].get(asset_name)
    if not url:
        raise DatasetError(f"Il file {asset_name} non è presente nella release {release['tag']}.")
    path = CACHE_DIR / release["tag"] / asset_name.removesuffix(".xz")
    if path.exists() and path.stat().st_size > 1024 * 1024:
        return path
    return _download_xz(url, path)


def connect_competition(competition: str, release: dict[str, Any]) -> sqlite3.Connection:
    if competition not in COMPETITION_ASSETS:
        raise DatasetError("Competizione non supportata dal dataset.")
    comp_path = ensure_database(release, COMPETITION_ASSETS[competition])
    players_path = ensure_database(release, "players.db.xz")
    connection = sqlite3.connect(f"file:{comp_path}?mode=ro", uri=True, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("ATTACH DATABASE ? AS playerdb", (str(players_path),))
    return connection


def _available_season(conn: sqlite3.Connection) -> int | None:
    row = conn.execute("SELECT MAX(season) AS season FROM seasons").fetchone()
    return int(row["season"]) if row and row["season"] is not None else None


def get_competition_snapshot(competition: str, release: dict[str, Any]) -> dict[str, Any]:
    conn = connect_competition(competition, release)
    try:
        season = _available_season(conn)
        if season is None:
            raise DatasetError("Nessuna stagione presente nel database.")
        matches = [dict(r) for r in conn.execute(
            """SELECT m.match_id, m.competition_name, m.local_date, m.kickoff_utc,
                      h.name AS home_team, a.name AS away_team,
                      m.home_goals, m.away_goals, m.status, m.season_id
               FROM matches m
               JOIN seasons s ON s.season_id=m.season_id
               LEFT JOIN teams h ON h.team_id=m.home_team_id
               LEFT JOIN teams a ON a.team_id=m.away_team_id
               WHERE s.season=? ORDER BY COALESCE(m.kickoff_utc,m.local_date)""",
            (season,),
        )]
        if not matches:
            raise DatasetError(f"Nessuna partita trovata per la stagione {season}.")
        return {"competition": competition, "season": season, "matches": matches, "release": release["tag"], "release_age_days": release["age_days"], "fresh": release["fresh"]}
    finally:
        conn.close()


def get_player_market_rows(competition: str, release: dict[str, Any], lookback: int = 10) -> list[dict[str, Any]]:
    conn = connect_competition(competition, release)
    try:
        season = _available_season(conn)
        rows = conn.execute(
            """SELECT pms.*, p.name AS player, t.name AS team,
                      m.local_date, m.kickoff_utc, s.season AS season
               FROM player_match_statistics pms
               JOIN matches m ON m.match_id=pms.match_id
               JOIN seasons s ON s.season_id=m.season_id
               LEFT JOIN teams t ON t.team_id=pms.team_id
               LEFT JOIN playerdb.players p ON p.player_id=pms.player_id
               WHERE s.season=? AND COALESCE(pms.appeared,0)=1
               ORDER BY pms.player_id, COALESCE(m.kickoff_utc,m.local_date)""",
            (season,),
        ).fetchall()
        grouped: dict[int, list[dict[str, Any]]] = {}
        names: dict[int, tuple[str, str]] = {}
        for raw in rows:
            row = dict(raw)
            pid = int(row["player_id"])
            grouped.setdefault(pid, []).append(row)
            names[pid] = (str(row.get("player") or ""), str(row.get("team") or ""))
        output: list[dict[str, Any]] = []
        for pid, history in grouped.items():
            history = history[-max(1, int(lookback)):]
            if len(history) < 5:
                continue
            name, team = names[pid]
            if not name or not team:
                continue
            metrics = {
                "Tiri totali": "shots", "Tiri in porta": "shots_on_target",
                "Gol": "goals", "Assist": "assists",
                "Ammonizioni": "yellow_cards", "Espulsioni": "red_cards",
                "Falli commessi": "fouls_committed", "Falli subiti": "fouls_suffered",
                "Passaggi chiave": "key_passes", "Fuorigioco": "offsides",
                "Parate": "saves", "Gol subiti": "goals_conceded",
                "Tiri affrontati": "shots_faced", "Contrasti": "tackles",
                "Intercetti": "interceptions", "Respinte": "clearances",
                "Tiri respinti": "blocked_shots",
                "Passaggi tentati": "passes", "Passaggi completati": "passes_accurate",
                "Duelli vinti": "duels_won", "Duelli aerei vinti": "aerial_duels_won",
                "Cross": "crosses", "Dribbling riusciti": "dribbles_successful",
                "Palle perse": "dispossessions", "Palle recuperate": "recoveries",
                "Rigori segnati": "penalties_scored", "Rigori sbagliati": "penalties_missed",
                "Rigori parati": "penalties_saved",
            }
            minutes = [float(r["minutes_played"] or 0) for r in history]
            avg_minutes = sum(minutes) / len(minutes)
            for label, field in metrics.items():
                values = [float(r[field]) for r in history if r.get(field) is not None]
                if len(values) < 5:
                    continue
                avg = sum(values) / len(values)
                threshold_map = {
                    "Tiri totali": {0.5, 1.5, 2.5, 3.5},
                    "Tiri in porta": {0.5, 1.5, 2.5, 3.5},
                    "Tiri affrontati": {0.5, 1.5, 2.5, 3.5, 4.5},
                    "Gol": {0.5, 1.5}, "Assist": {0.5, 1.5},
                    "Ammonizioni": {0.5, 1.5}, "Espulsioni": {0.5, 1.5},
                    "Falli commessi": {0.5, 1.5, 2.5, 3.5},
                    "Falli subiti": {0.5, 1.5, 2.5, 3.5},
                    "Passaggi chiave": {0.5, 1.5, 2.5},
                    "Parate": {0.5, 1.5, 2.5, 3.5, 4.5},
                    "Gol subiti": {0.5, 1.5, 2.5},
                    "Contrasti": {0.5, 1.5, 2.5, 3.5},
                    "Intercetti": {0.5, 1.5, 2.5, 3.5},
                    "Respinte": {0.5, 1.5, 2.5, 3.5, 4.5},
                    "Tiri respinti": {0.5, 1.5, 2.5},
                    "Fuorigioco": {0.5, 1.5},
                    "Passaggi tentati": {9.5, 19.5, 29.5, 39.5},
                    "Passaggi completati": {9.5, 19.5, 29.5, 39.5},
                    "Duelli vinti": {0.5, 1.5, 2.5, 3.5},
                    "Duelli aerei vinti": {0.5, 1.5, 2.5, 3.5},
                    "Cross": {0.5, 1.5, 2.5, 3.5},
                    "Dribbling riusciti": {0.5, 1.5, 2.5, 3.5},
                    "Palle perse": {4.5, 9.5, 14.5, 19.5},
                    "Palle recuperate": {0.5, 1.5, 2.5, 3.5},
                    "Rigori segnati": {0.5}, "Rigori sbagliati": {0.5}, "Rigori parati": {0.5},
                }
                thresholds = sorted(threshold_map.get(label, {0.5}))
                for line in thresholds:
                    hits = sum(v > line for v in values)
                    n = len(values)
                    # Stima empirica smussata; non è una probabilità calibrata.
                    probability = (hits + 1) / (n + 2)
                    output.append({
                        "Giocatore": name, "Squadra": team, "Mercato": label,
                        "Linea": line, "Media ultime partite": round(avg, 2),
                        "Superata": hits, "Campione": n,
                        "Probabilità empirica %": round(probability * 100, 1),
                        "Minuti medi": round(avg_minutes, 1),
                        "Ultima presenza": history[-1].get("local_date"),
                        "player_id": pid,
                    })
        output.sort(key=lambda r: (r["Probabilità empirica %"], r["Campione"], r["Media ultime partite"]), reverse=True)
        return output
    finally:
        conn.close()


def get_team_market_rows(competition: str, release: dict[str, Any]) -> list[dict[str, Any]]:
    """Legge statistiche squadra pubblicate, mantenendo NULL i campi assenti."""
    conn = connect_competition(competition, release)
    try:
        season = _available_season(conn)
        if season is None:
            return []
        available = {str(row["name"]) for row in conn.execute("PRAGMA table_info(match_team_statistics)")}
        # Whitelist di metriche calcistiche note: vengono selezionate solo se esistono davvero
        # nella tabella della release. Non vengono creati valori sostitutivi.
        candidates = (
            "corners", "shots", "shots_on_target", "shots_off_target",
            "fouls", "offsides", "yellow_cards", "red_cards",
            "possession", "passes", "passes_accurate", "tackles",
            "interceptions", "saves", "clearances", "blocked_shots",
        )
        metric_columns = [name for name in candidates if name in available]
        selections = [
            "m.match_id", "m.local_date", "m.home_goals", "m.away_goals",
            "h.name AS home_team", "a.name AS away_team",
        ]
        for name in metric_columns:
            selections.append(f'sh."{name}" AS "home_{name}"')
            selections.append(f'sa."{name}" AS "away_{name}"')
        if "layer" in available:
            home_join = """AND (sh.layer='report' OR (sh.layer='feed' AND NOT EXISTS
                (SELECT 1 FROM match_team_statistics sr WHERE sr.match_id=sh.match_id AND sr.team_id=sh.team_id AND sr.layer='report')))"""
            away_join = """AND (sa.layer='report' OR (sa.layer='feed' AND NOT EXISTS
                (SELECT 1 FROM match_team_statistics sr WHERE sr.match_id=sa.match_id AND sr.team_id=sa.team_id AND sr.layer='report')))"""
        else:
            home_join = ""
            away_join = ""
        query = f"""SELECT {", ".join(selections)}
            FROM matches m JOIN seasons s ON s.season_id=m.season_id
            LEFT JOIN teams h ON h.team_id=m.home_team_id
            LEFT JOIN teams a ON a.team_id=m.away_team_id
            LEFT JOIN match_team_statistics sh ON sh.match_id=m.match_id AND sh.team_id=m.home_team_id {home_join}
            LEFT JOIN match_team_statistics sa ON sa.match_id=m.match_id AND sa.team_id=m.away_team_id {away_join}
            WHERE s.season=? AND m.status IN ('played','awarded')
            ORDER BY COALESCE(m.kickoff_utc,m.local_date)"""
        return [dict(row) for row in conn.execute(query, (season,)).fetchall()]
    finally:
        conn.close()

def fair_odds(probability_pct: float) -> float | None:
    p = float(probability_pct) / 100
    return round(1 / p, 2) if 0 < p <= 1 else None



def get_player_match_history(competition: str, release: dict[str, Any]) -> list[dict[str, Any]]:
    """Return verified player appearances, preferring the lineup table.

    Some releases publish match_players (line-ups and minutes) even when a
    player_match_statistics row is absent. Starting from match_players keeps
    those real players visible; individual metrics remain NULL when unknown.
    """
    conn = connect_competition(competition, release)
    try:
        season = _available_season(conn)
        if season is None:
            return []
        rows = conn.execute(
            """SELECT mp.player_id, p.name AS player, t.name AS team,
                      m.match_id, m.local_date, m.kickoff_utc,
                      COALESCE(pms.minutes_played, mp.minutes_played) AS minutes_played,
                      pms.goals, pms.assists, pms.shots, pms.shots_on_target,
                      pms.key_passes, pms.fouls_committed, pms.fouls_suffered,
                      pms.yellow_cards, pms.red_cards, pms.saves,
                      pms.goals_conceded, pms.shots_faced, pms.offsides,
                      CASE WHEN COALESCE(pms.appeared,0)=1 OR COALESCE(pms.minutes_played,mp.minutes_played,0)>0 THEN 1 ELSE 0 END AS appeared,
                      mp.started, mp.on_bench, mp.shirt_number,
                      mp.position_code, mp.position_group, mp.minutes_played AS lineup_minutes,
                      CASE WHEN mp.team_id=m.home_team_id THEN 1 ELSE 0 END AS is_home
               FROM match_players mp
               JOIN matches m ON m.match_id=mp.match_id
               JOIN seasons s ON s.season_id=m.season_id
               LEFT JOIN player_match_statistics pms
                 ON pms.match_id=mp.match_id AND pms.team_id=mp.team_id
                AND pms.player_id=mp.player_id
               LEFT JOIN teams t ON t.team_id=mp.team_id
               LEFT JOIN playerdb.players p ON p.player_id=mp.player_id
               WHERE s.season=? AND m.status IN ('played','awarded')
               ORDER BY COALESCE(m.kickoff_utc,m.local_date), mp.player_id""",
            (season,),
        ).fetchall()

        # Older/partial releases may contain player statistics but no line-up
        # rows. Keep that valid source path as a fallback.
        if not rows:
            rows = conn.execute(
                """SELECT pms.player_id, p.name AS player, t.name AS team,
                          m.match_id, m.local_date, m.kickoff_utc,
                          pms.minutes_played, pms.goals, pms.assists, pms.shots,
                          pms.shots_on_target, pms.key_passes, pms.fouls_committed,
                          pms.fouls_suffered, pms.yellow_cards, pms.red_cards,
                          pms.saves, pms.goals_conceded, pms.shots_faced,
                          pms.offsides, pms.appeared,
                          NULL AS started, NULL AS on_bench, NULL AS shirt_number,
                          NULL AS position_code, NULL AS position_group,
                          NULL AS lineup_minutes, NULL AS is_home
                   FROM player_match_statistics pms
                   JOIN matches m ON m.match_id=pms.match_id
                   JOIN seasons s ON s.season_id=m.season_id
                   LEFT JOIN teams t ON t.team_id=pms.team_id
                   LEFT JOIN playerdb.players p ON p.player_id=pms.player_id
                   WHERE s.season=? AND COALESCE(pms.appeared,0)=1
                   ORDER BY COALESCE(m.kickoff_utc,m.local_date), pms.player_id""",
                (season,),
            ).fetchall()

        output = []
        for raw in rows:
            row = dict(raw)
            if not row.get("player_id") or not row.get("match_id") or not row.get("player") or not row.get("team"):
                continue
            row["competition"] = competition
            row["season"] = season
            output.append(row)
        return output
    finally:
        conn.close()

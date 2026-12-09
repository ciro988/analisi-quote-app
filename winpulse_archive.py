"""Small local SQLite archive for WINPULSE match/player observations.

The host must provide a persistent mounted volume for survival across redeploys.
On ephemeral Streamlit hosting this database is a cache, not durable cloud storage.
"""
from __future__ import annotations
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

DATA_DIR = Path(os.environ.get("WINPULSE_DATA_DIR", ".winpulse_data"))
DB_PATH = DATA_DIR / "winpulse_history.sqlite3"


def _connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""CREATE TABLE IF NOT EXISTS player_match_history (
        competition TEXT NOT NULL, match_id TEXT NOT NULL, player_id TEXT NOT NULL,
        match_date TEXT, player TEXT, team TEXT, payload TEXT NOT NULL,
        PRIMARY KEY (competition, match_id, player_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS team_match_history (
        competition TEXT NOT NULL, match_id TEXT NOT NULL, match_date TEXT,
        home_team TEXT, away_team TEXT, home_goals INTEGER, away_goals INTEGER,
        payload TEXT NOT NULL, PRIMARY KEY (competition, match_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS archive_runs (
        competition TEXT NOT NULL, source_tag TEXT, captured_at TEXT NOT NULL,
        player_rows INTEGER NOT NULL, team_rows INTEGER NOT NULL,
        PRIMARY KEY (competition, source_tag, captured_at))""")
    return conn


def save_player_match_rows(competition: str, rows: list[dict[str, Any]]) -> int:
    if not competition or not rows: return 0
    saved = 0
    with _connect() as conn:
        for row in rows:
            match_id, player_id = str(row.get("match_id") or ""), str(row.get("player_id") or "")
            if not match_id or not player_id: continue
            conn.execute("""INSERT INTO player_match_history
                (competition,match_id,player_id,match_date,player,team,payload)
                VALUES (?,?,?,?,?,?,?) ON CONFLICT(competition,match_id,player_id)
                DO UPDATE SET match_date=excluded.match_date,player=excluded.player,
                team=excluded.team,payload=excluded.payload""",
                (competition,match_id,player_id,str(row.get("local_date") or ""),
                 str(row.get("player") or ""),str(row.get("team") or ""),
                 json.dumps(row,ensure_ascii=False,default=str)))
            saved += 1
    return saved


def save_team_match_rows(competition: str, rows: list[dict[str, Any]]) -> int:
    if not competition or not rows: return 0
    saved = 0
    with _connect() as conn:
        for row in rows:
            match_id = str(row.get("match_id") or "")
            if not match_id: continue
            conn.execute("""INSERT INTO team_match_history
                (competition,match_id,match_date,home_team,away_team,home_goals,away_goals,payload)
                VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(competition,match_id)
                DO UPDATE SET match_date=excluded.match_date,home_team=excluded.home_team,
                away_team=excluded.away_team,home_goals=excluded.home_goals,
                away_goals=excluded.away_goals,payload=excluded.payload""",
                (competition,match_id,str(row.get("local_date") or ""),
                 str(row.get("home_team") or ""),str(row.get("away_team") or ""),
                 row.get("home_goals"),row.get("away_goals"),
                 json.dumps(row,ensure_ascii=False,default=str)))
            saved += 1
    return saved


def counts(competition: str | None = None) -> dict[str, int]:
    with _connect() as conn:
        if competition:
            p = conn.execute("SELECT COUNT(*) FROM player_match_history WHERE competition=?",(competition,)).fetchone()[0]
            t = conn.execute("SELECT COUNT(*) FROM team_match_history WHERE competition=?",(competition,)).fetchone()[0]
        else:
            p = conn.execute("SELECT COUNT(*) FROM player_match_history").fetchone()[0]
            t = conn.execute("SELECT COUNT(*) FROM team_match_history").fetchone()[0]
    return {"player_match_rows": int(p), "team_match_rows": int(t)}


def player_history(competition: str, player_id: str, limit: int = 20) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute("""SELECT payload FROM player_match_history
            WHERE competition=? AND player_id=? ORDER BY match_date DESC LIMIT ?""",
            (competition,str(player_id),max(1,min(100,int(limit))))).fetchall()
    return [json.loads(r[0]) for r in rows]

"""Lettore di dati calcistici da file web pubblici OpenFootball (CC0).

Non usa API key, endpoint commerciali o scraping di portali protetti.
Legge esclusivamente il JSON pubblico della stagione richiesta.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


BASE_URL = "https://raw.githubusercontent.com/openfootball/football.json/master"
TIMEOUT_SECONDS = 18

COMPETITIONS = {
    "Serie A": "it.1",
    "Premier League": "en.1",
    "La Liga": "es.1",
    "Bundesliga": "de.1",
    "Ligue 1": "fr.1",
}


class OpenFootballSourceError(RuntimeError):
    """Errore leggibile del lettore OpenFootball."""


def source_url(competition_code: str, season: str = "2026-27") -> str:
    if competition_code not in COMPETITIONS.values():
        raise OpenFootballSourceError("Competizione non supportata dalla fonte aperta.")
    if not season or not season.replace("-", "").isdigit():
        raise OpenFootballSourceError("Stagione non valida.")
    return f"{BASE_URL}/{season}/{competition_code}.json"


def _full_time_score(raw_match: dict[str, Any]) -> tuple[int, int] | None:
    score = raw_match.get("score")
    if not isinstance(score, dict):
        return None
    full_time = score.get("ft")
    if not isinstance(full_time, list) or len(full_time) != 2:
        return None
    try:
        home, away = int(full_time[0]), int(full_time[1])
    except (TypeError, ValueError):
        return None
    if home < 0 or away < 0:
        return None
    return home, away


def normalize_matches(payload: dict[str, Any]) -> list[dict[str, Any]]:
    raw_matches = payload.get("matches")
    if not isinstance(raw_matches, list):
        raise OpenFootballSourceError("Il file della fonte non contiene un elenco partite valido.")

    normalized: list[dict[str, Any]] = []
    for item in raw_matches:
        if not isinstance(item, dict):
            continue
        home = str(item.get("team1") or "").strip()
        away = str(item.get("team2") or "").strip()
        match_date = str(item.get("date") or "").strip()
        if not home or not away or not match_date:
            continue
        score = _full_time_score(item)
        normalized.append({
            "Data": match_date,
            "Ora": str(item.get("time") or "N/D"),
            "Turno": str(item.get("round") or "N/D"),
            "Casa": home,
            "Trasferta": away,
            "Risultato finale": f"{score[0]} - {score[1]}" if score is not None else "Da disputare / risultato non pubblicato",
            "_gol_casa": score[0] if score is not None else None,
            "_gol_trasferta": score[1] if score is not None else None,
            "_conclusa": score is not None,
        })
    normalized.sort(key=lambda row: (row["Data"], row["Ora"], row["Casa"]))
    return normalized


def build_standings(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    table: dict[str, dict[str, Any]] = {}
    for match in matches:
        if not match.get("_conclusa"):
            continue
        home, away = str(match["Casa"]), str(match["Trasferta"])
        hg, ag = int(match["_gol_casa"]), int(match["_gol_trasferta"])
        for team in (home, away):
            table.setdefault(team, {
                "Squadra": team, "PG": 0, "V": 0, "N": 0, "P": 0,
                "GF": 0, "GS": 0, "DR": 0, "Pt": 0,
            })
        h, a = table[home], table[away]
        h["PG"] += 1
        a["PG"] += 1
        h["GF"] += hg
        h["GS"] += ag
        a["GF"] += ag
        a["GS"] += hg
        if hg > ag:
            h["V"] += 1
            a["P"] += 1
            h["Pt"] += 3
        elif hg < ag:
            a["V"] += 1
            h["P"] += 1
            a["Pt"] += 3
        else:
            h["N"] += 1
            a["N"] += 1
            h["Pt"] += 1
            a["Pt"] += 1
    rows = list(table.values())
    for row in rows:
        row["DR"] = row["GF"] - row["GS"]
    rows.sort(key=lambda row: (-row["Pt"], -row["DR"], -row["GF"], row["Squadra"]))
    for position, row in enumerate(rows, start=1):
        row["Pos"] = position
    return rows


def fetch_competition(
    competition_code: str,
    season: str = "2026-27",
    session: Any = None,
) -> dict[str, Any]:
    url = source_url(competition_code, season)
    if session is None:
        try:
            import requests
            session = requests
        except ImportError:
            raise OpenFootballSourceError("Lettore HTTP non disponibile nell'ambiente.") from None
    try:
        response = session.get(
            url,
            headers={"Accept": "application/json", "User-Agent": "WINPULSE/1.0 (open football data reader)"},
            timeout=TIMEOUT_SECONDS,
        )
    except Exception as exc:
        raise OpenFootballSourceError(f"Fonte web non raggiungibile: {type(exc).__name__}.") from None

    if response.status_code == 404:
        raise OpenFootballSourceError(
            f"Il file della stagione {season} non è pubblicato per questa competizione. Nessun dato di altre stagioni verrà sostituito."
        )
    if response.status_code != 200:
        raise OpenFootballSourceError(f"La fonte web ha risposto HTTP {response.status_code}.")
    try:
        payload = response.json()
    except ValueError:
        raise OpenFootballSourceError("La fonte ha restituito un documento non JSON.") from None
    if not isinstance(payload, dict):
        raise OpenFootballSourceError("Formato del documento web non riconosciuto.")

    matches = normalize_matches(payload)
    if not matches:
        raise OpenFootballSourceError("Il documento è valido ma non contiene partite utilizzabili.")
    return {
        "competition": str(payload.get("name") or competition_code),
        "season": season,
        "source_url": url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "matches": matches,
        "standings": build_standings(matches),
        "finished_matches": sum(1 for match in matches if match["_conclusa"]),
    }

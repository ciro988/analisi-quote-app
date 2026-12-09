"""API Ninjas football data adapter for WINPULSE.

Uses the provider's documented endpoints. Free-tier live match scores/minute are
not available while a match is in progress; the adapter never fabricates them.
"""
from __future__ import annotations

from datetime import date
from typing import Any
import requests

BASE_URL = "https://api.api-ninjas.com/v1"
TIMEOUT = 15


class ApiNinjasError(RuntimeError):
    """Sanitized provider error; never includes API keys or request headers."""


def _get(endpoint: str, api_key: str, params: dict[str, Any]) -> Any:
    if not api_key or not str(api_key).strip():
        raise ApiNinjasError("Chiave API_NINJAS_KEY non configurata.")
    try:
        response = requests.get(
            f"{BASE_URL}/{endpoint.lstrip('/')}",
            params=params,
            headers={"X-Api-Key": api_key.strip(), "Accept": "application/json"},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise ApiNinjasError(f"Errore rete API Ninjas: {type(exc).__name__}.") from None
    if response.status_code == 401:
        raise ApiNinjasError("Chiave API Ninjas non valida (HTTP 401).")
    if response.status_code == 403:
        raise ApiNinjasError("Piano API Ninjas non autorizzato per questa richiesta (HTTP 403).")
    if response.status_code == 429:
        raise ApiNinjasError("Limite richieste API Ninjas raggiunto (HTTP 429).")
    if not response.ok:
        raise ApiNinjasError(f"API Ninjas HTTP {response.status_code}.")
    try:
        payload = response.json()
    except ValueError:
        raise ApiNinjasError("Risposta API Ninjas non valida (JSON).") from None
    if not isinstance(payload, list):
        raise ApiNinjasError("Formato risposta API Ninjas non riconosciuto.")
    return payload


def fetch_matches(
    league: str, api_key: str, season: int, season_start_iso: str = ""
) -> list[dict[str, Any]]:
    """Fetch a bounded window of current-season matches around today's season progress."""
    league = str(league or "").strip().lower()
    if not league:
        return []
    today = date.today()
    try:
        start = date.fromisoformat(str(season_start_iso)[:10])
    except ValueError:
        start = date(int(season), 7, 1)
    progress = max(0.0, min(1.0, (today - start).days / 365.0))
    expected_matches = 380 if league in {"epl", "seriea", "laliga", "bundesliga", "ligue1"} else 180
    center_page = int((progress * expected_matches) // 50)
    first_page = max(0, center_page - 2)
    rows: list[dict[str, Any]] = []
    # Four pages keep the provider request count bounded per selected competition.
    for offset in range(first_page * 50, (first_page + 4) * 50, 50):
        batch = _get("soccermatches", api_key, {
            "league": league, "season": int(season), "offset": offset,
        })
        if not batch:
            break
        rows.extend(item for item in batch if isinstance(item, dict))
        if len(batch) < 50:
            break
    return rows


def fetch_standings(
    league: str, api_key: str, season: int
) -> list[dict[str, Any]]:
    league = str(league or "").strip().lower()
    if not league:
        return []
    return [
        item for item in _get("soccerstandings", api_key, {
            "league": league, "season": int(season),
        }) if isinstance(item, dict)
    ]

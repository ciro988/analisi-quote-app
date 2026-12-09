"""BigBallsData football player-data adapter.

Uses only the documented Free-tier player directory and club-form route.
The requested season is enforced: rows from another season are never relabelled
as current. Missing statistics remain None (not fabricated zeroes).
"""
from __future__ import annotations

from typing import Any
import requests

BASE_URL = "https://api.bigballsdata.com/v1"


class BigBallsDataError(RuntimeError):
    """Sanitized provider error; never includes request headers or API keys."""


def _get(path: str, api_key: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    if not api_key or not str(api_key).strip():
        raise BigBallsDataError("Chiave BigBallsData non configurata.")
    try:
        response = requests.get(
            f"{BASE_URL}{path}",
            headers={"Authorization": f"Bearer {api_key.strip()}"},
            params=params or {},
            timeout=18,
        )
    except requests.RequestException as exc:
        raise BigBallsDataError(f"Errore di rete BigBallsData: {type(exc).__name__}.") from None
    if not response.ok:
        # Il gateway documenta error.message, error.code e suggested_fix.
        # Mostriamo solo questi campi: mai headers, URL completi o chiavi.
        try:
            error_payload = response.json()
        except ValueError:
            error_payload = {}
        error_obj = error_payload.get("error") if isinstance(error_payload, dict) else {}
        error_obj = error_obj if isinstance(error_obj, dict) else {}
        code = str(error_obj.get("code") or "").strip()
        message = str(error_obj.get("message") or "").strip()
        suggested = str(error_payload.get("suggested_fix") or "").strip() if isinstance(error_payload, dict) else ""
        details = "; ".join(part for part in (code, message, suggested) if part)
        if response.status_code == 401:
            prefix = "Autenticazione rifiutata (HTTP 401)"
        elif response.status_code == 403:
            prefix = "Accesso negato dal piano o dalla copertura (HTTP 403)"
        elif response.status_code == 429:
            prefix = "Limite richieste raggiunto (HTTP 429)"
        else:
            prefix = f"Risposta HTTP {response.status_code}"
        raise BigBallsDataError(f"BigBallsData: {prefix}" + (f" — {details}" if details else "."))
    try:
        payload = response.json()
    except ValueError:
        raise BigBallsDataError("Risposta BigBallsData non in formato JSON.") from None
    if not isinstance(payload, dict):
        raise BigBallsDataError("Formato risposta BigBallsData non riconosciuto.")
    return payload


def fetch_team_player_stats(team_name: str, api_key: str, season: int) -> tuple[list[dict[str, Any]], str]:
    """Fetch roster and exact-season club-form rows for one team.

    Free-tier football season data is exposed through /players/{id}/club-form.
    A player without a row for the requested season is omitted; old seasons are
    never passed off as the current season.
    """
    team_name = str(team_name or "").strip()
    if not team_name:
        return [], "Nome squadra mancante."
    payload = _get("/players", api_key, {"sport": "football", "team": team_name, "limit": 100})
    players = payload.get("data") if isinstance(payload.get("data"), list) else []
    if not players:
        return [], f"BigBallsData: nessun giocatore trovato per {team_name}."

    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    # The current UI analyses two teams; cap the roster defensively to protect
    # the free daily request allowance.
    for player in players[:40]:
        if not isinstance(player, dict):
            continue
        player_id = str(player.get("id") or "").strip()
        player_name = str(player.get("name") or "").strip()
        if not player_id or not player_name:
            continue
        try:
            stats_payload = _get(f"/players/{player_id}/club-form", api_key, {"season": int(season)})
        except BigBallsDataError as exc:
            errors.append(str(exc))
            if "HTTP 401" in str(exc) or "HTTP 403" in str(exc) or "HTTP 429" in str(exc):
                break
            continue
        stat_rows = stats_payload.get("data") if isinstance(stats_payload.get("data"), list) else []
        for stat in stat_rows:
            if not isinstance(stat, dict):
                continue
            try:
                row_season = int(stat.get("season"))
            except (TypeError, ValueError):
                continue
            if row_season != int(season):
                continue
            if stat.get("team") and team_name.casefold() not in str(stat.get("team")).casefold() and str(stat.get("team")).casefold() not in team_name.casefold():
                continue
            rows.append({
                "Giocatore": player_name,
                "Ruolo": player.get("position") or "N/D",
                "PG": stat.get("appearances"),
                "Minuti": stat.get("minutes"),
                "Gol": stat.get("goals"),
                "Assist": stat.get("assists"),
                # La route club-form documenta shots_on; total_shots/shots
                # vengono valorizzati solo se effettivamente presenti nella risposta.
                "Tiri Tot.": stat.get("shots") if stat.get("shots") is not None else stat.get("total_shots"),
                "Tiri Porta": stat.get("shots_on"),
                "Gialli": stat.get("yellow_cards"),
                "Rossi": stat.get("red_cards"),
                "Falli Fatti": None,
                "Falli Subiti": None,
                "Contrasti": None,
                "Passaggi": None,
                "Gol Subiti GK": None,
                "Parate": None,
                "Voto": stat.get("rating"),
                "Passaggi chiave": stat.get("passes_key"),
                "Fonte dati": "BigBallsData",
                "Stagione dati": f"{row_season}/{str(row_season + 1)[-2:]}",
            })
    if rows:
        return rows, f"BigBallsData · {len(rows)} giocatori con statistiche della stagione {season}/{str(season + 1)[-2:]}."

    # La directory giocatori e le statistiche stagionali sono due coperture distinte.
    # Non nascondere la rosa reale quando il provider non ha ancora pubblicato i numeri
    # della stagione richiesta: i campi statistici restano esplicitamente null.
    roster_rows: list[dict[str, Any]] = []
    for player in players:
        if not isinstance(player, dict):
            continue
        player_name = str(player.get("name") or "").strip()
        if not player_name:
            continue
        roster_rows.append({
            "Giocatore": player_name,
            "Ruolo": player.get("position") or "N/D",
            "PG": None, "Minuti": None, "Gol": None, "Assist": None,
            "Tiri Tot.": None, "Tiri Porta": None, "Gialli": None,
            "Rossi": None, "Falli Fatti": None, "Falli Subiti": None,
            "Contrasti": None, "Passaggi": None, "Gol Subiti GK": None,
            "Parate": None, "Voto": None, "Passaggi chiave": None,
            "Fonte dati": "BigBallsData · rosa",
            "Stagione dati": None,
        })
    if roster_rows:
        detail = errors[0] if errors else "Statistiche della stagione richiesta non ancora pubblicate."
        return roster_rows, f"BigBallsData · {len(roster_rows)} nominativi trovati; statistiche non disponibili: {detail}"
    if errors:
        return [], errors[0]
    return [], f"BigBallsData ha trovato {len(players)} record, ma nessun nominativo utilizzabile per {team_name}."

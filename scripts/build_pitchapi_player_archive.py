#!/usr/bin/env python3
"""Incremental PitchAPI player archive for WINPULSE's seven target leagues.

Team statistics and the separate 11footy season feed are intentionally untouched.
The API key is read only from the PITCHAPI_API_KEY environment variable.
"""
import json
import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests

BASE = "https://api.pitchapi.dev/v1"
KEY = os.environ.get("PITCHAPI_API_KEY", "").strip()
OUT = Path("site/data/pitchapi")
MATCH_DIR = OUT / "matches"
MAX_PLAYER_REQUESTS = max(1, int(os.environ.get("PITCHAPI_MAX_MATCH_REQUESTS", "300")))
REFRESH_DAYS = max(1, int(os.environ.get("PITCHAPI_REFRESH_DAYS", "4")))
RETRY_UNAVAILABLE_DAYS = max(1, int(os.environ.get("PITCHAPI_RETRY_UNAVAILABLE_DAYS", "7")))
QUOTA_RESERVE = max(0, int(os.environ.get("PITCHAPI_QUOTA_RESERVE", "10")))

# Country codes prevent collisions between competitions with the same display name.
TARGET_LEAGUES = {
    ("ITA", "Serie A"), ("GER", "Bundesliga"), ("ENG", "Premier League"), ("ESP", "LaLiga"), ("FRA", "Ligue 1"),
    ("POR", "Liga Portugal"), ("NED", "Eredivisie"),
    ("ITA", "Serie B"), ("ENG", "Championship"), ("GER", "2. Bundesliga"), ("ESP", "LaLiga2"), ("FRA", "Ligue 2"),
    ("BEL", "First Division A"), ("TUR", "Super Lig"), ("BRA", "Serie A"), ("ARG", "Liga Profesional"), ("USA", "MLS"),
    ("SCO", "Premiership"), ("AUT", "Bundesliga"), ("SUI", "Super League"), ("GRE", "Super League 1"),
    ("KSA", "Saudi Pro League"), ("JPN", "J. League"),
}
# UEFA club competitions: matched by name, whatever country code the catalogue uses.
TARGET_INTERNATIONAL = {
    "Champions League", "UEFA Champions League",
    "Europa League", "UEFA Europa League",
    "Conference League", "UEFA Conference League", "UEFA Europa Conference League",
}


def is_target(league):
    name = league.get("name") or league.get("title")
    return (str(league.get("country_code") or "").upper(), name) in TARGET_LEAGUES or name in TARGET_INTERNATIONAL

SESSION = requests.Session()
SESSION.headers.update({
    "X-API-KEY": KEY,
    "Accept": "application/json",
    "User-Agent": "WINPULSE/1.1",
})
requests_used = 0
quota_remaining = None
quota_limit = None
quota_reset = None


def api(path):
    """Call PitchAPI and track quota even when the response is an HTTP error."""
    global requests_used, quota_remaining, quota_limit, quota_reset
    response = SESSION.get(BASE + path, timeout=(15, 60))
    requests_used += 1
    remaining = response.headers.get("X-Quota-Remaining", "")
    limit = response.headers.get("X-Quota-Limit", "")
    reset = response.headers.get("X-Quota-Reset", "")
    if remaining.isdigit():
        quota_remaining = int(remaining)
    if limit.isdigit():
        quota_limit = int(limit)
    if reset:
        quota_reset = reset
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error"):
        raise RuntimeError(str(payload["error"])[:300])
    return payload.get("data", payload) if isinstance(payload, dict) else payload


def rows(value, *keys):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for key in keys:
            if isinstance(value.get(key), list):
                return value[key]
    return []


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def match_date(match):
    for key in ("date", "local_date", "kickoff", "time_utc", "kickoff_utc"):
        value = match.get(key)
        if isinstance(value, str) and value:
            return value[:10]
    return ""


def match_id(match):
    return match.get("id") or match.get("match_id")


def safe_match_path(mid):
    filename = re.sub(r"[^A-Za-z0-9_-]", "_", str(mid)) + ".json"
    return MATCH_DIR / filename


def saved_record(path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None


def retry_is_due(record, now):
    if not record:
        return True
    if record.get("available") and int(record.get("playerCount", 0) or 0) > 0:
        return False
    fetched = record.get("fetchedAt")
    if not fetched:
        return True
    try:
        fetched_at = datetime.fromisoformat(fetched.replace("Z", "+00:00"))
        if fetched_at.tzinfo is None:
            fetched_at = fetched_at.replace(tzinfo=timezone.utc)
        return now - fetched_at >= timedelta(days=RETRY_UNAVAILABLE_DAYS)
    except (TypeError, ValueError):
        return True


def api_error_detail(response):
    try:
        payload = response.json()
        if isinstance(payload, dict):
            return str(payload.get("error") or payload.get("message") or payload)[:300]
        return str(payload)[:300]
    except Exception:
        return (response.text or "")[:300]


def main():
    global quota_remaining
    if not KEY:
        raise SystemExit("PITCHAPI_API_KEY secret non configurato.")

    now = datetime.now(timezone.utc)
    today = now.date()
    OUT.mkdir(parents=True, exist_ok=True)
    MATCH_DIR.mkdir(parents=True, exist_ok=True)

    catalogue_data = api("/leagues")
    all_leagues = rows(catalogue_data, "leagues", "items", "results")
    if not all_leagues:
        raise RuntimeError("Risposta /leagues senza elenco competizioni riconoscibile.")

    leagues = [league for league in all_leagues if is_target(league)]
    uefa_found = sorted({league.get("name") or league.get("title") for league in leagues} & TARGET_INTERNATIONAL)
    print("Coppe UEFA trovate nel catalogo:", uefa_found or "nessuna")
    found = {
        (str(league.get("country_code") or "").upper(), league.get("name") or league.get("title"))
        for league in leagues
    }
    missing_leagues = sorted(TARGET_LEAGUES - found)
    if missing_leagues:
        print("ATTENZIONE: competizioni non trovate nel catalogo:", missing_leagues)
    if not leagues:
        raise RuntimeError("Nessuna delle sette competizioni richieste è presente nel catalogo PitchAPI.")

    atomic_json(OUT / "leagues.json", {
        "source": "PitchAPI",
        "fetchedAt": now.isoformat(),
        "scope": "Solo le sette competizioni selezionate per le statistiche individuali.",
        "leagues": leagues,
    })

    candidates = {}
    match_catalog = {}
    league_summary = []

    for league in leagues:
        lid = league.get("id")
        if not lid:
            continue
        name = league.get("name") or league.get("title") or lid
        country_code = str(league.get("country_code") or "").upper()
        try:
            data = api("/leagues/" + str(lid) + "/matches")
            matches = rows(data, "matches", "items", "results")
            league_summary.append({
                "id": lid, "name": name, "countryCode": country_code,
                "matchesListed": len(matches), "status": "ok",
            })
            for match in matches:
                mid = match_id(match)
                if not mid:
                    continue
                mid = str(mid)
                path = safe_match_path(mid)
                date = match_date(match)
                home = match.get("home_team") or match.get("home") or match.get("homeTeam") or match.get("home_name")
                away = match.get("away_team") or match.get("away") or match.get("awayTeam") or match.get("away_name")
                meta = {
                    "id": mid, "date": date or None, "home": home, "away": away,
                    "status": match.get("status"),
                    "competition": name, "countryCode": country_code,
                    "competitionId": lid, "file": path.name,
                }
                match_catalog[mid] = meta

                # Player match statistics are not ready for future or same-day fixtures.
                try:
                    parsed_date = datetime.fromisoformat(date[:10]).date() if date else None
                except ValueError:
                    parsed_date = None
                if parsed_date is None or parsed_date >= today:
                    continue

                existing = saved_record(path)
                recent_match = parsed_date >= (today - timedelta(days=REFRESH_DAYS))
                if existing is None or recent_match or retry_is_due(existing, now):
                    item = dict(match)
                    item["_league"] = {
                        "id": lid, "name": name, "country_code": country_code,
                    }
                    candidates[mid] = (date, item, path, existing is None)
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else 0
            league_summary.append({
                "id": lid, "name": name, "countryCode": country_code,
                "status": "http_error", "httpStatus": status, "error": str(exc)[:180],
            })
            if status in (401, 403, 429):
                print("Interruzione raccolta: errore API", status)
                break
        except Exception as exc:
            league_summary.append({
                "id": lid, "name": name, "countryCode": country_code,
                "status": "error", "error": str(exc)[:180],
            })

    # Prioritize the newest missing fixtures so current-form data becomes useful first.
    ordered = sorted(candidates.items(), key=lambda pair: (
        0 if pair[1][3] else 1,
        pair[1][0] or "",
        pair[0],
    ), reverse=False)
    ordered = sorted(ordered, key=lambda pair: (0 if pair[1][3] else 1, pair[1][0] or ""), reverse=False)
    # Within each new/refresh group, process the most recent match dates first.
    ordered = sorted(ordered, key=lambda pair: (pair[1][3], pair[1][0] or ""), reverse=True)
    processed = 0
    skipped = 0

    for position, (mid, (date, match, path, is_new)) in enumerate(ordered):
        if processed >= MAX_PLAYER_REQUESTS:
            skipped += len(ordered) - position
            break
        if quota_remaining is not None and quota_remaining <= QUOTA_RESERVE:
            skipped += len(ordered) - position
            print("Riserva quota raggiunta; le partite rimanenti saranno riprese al prossimo ciclo.")
            break
        try:
            stats = api("/matches/" + mid + "/players")
            player_rows = rows(stats, "players", "stats", "items", "results")
            fetched_at = datetime.now(timezone.utc).isoformat()
            record = {
                "source": "PitchAPI",
                "matchId": mid,
                "competition": match.get("_league"),
                "match": match,
                "matchDate": date or None,
                "fetchedAt": fetched_at,
                "playerStats": player_rows,
                "playerCount": len(player_rows),
                "available": bool(player_rows),
            }
            if not player_rows:
                record["reason"] = "La risposta API è valida ma non contiene righe statistiche individuali."
            atomic_json(path, record)
            processed += 1
        except requests.HTTPError as exc:
            response = exc.response
            status = response.status_code if response is not None else 0
            if status == 404:
                atomic_json(path, {
                    "source": "PitchAPI", "matchId": mid, "competition": match.get("_league"),
                    "match": match, "matchDate": date or None,
                    "fetchedAt": datetime.now(timezone.utc).isoformat(),
                    "available": False, "playerCount": 0, "httpStatus": 404,
                    "reason": api_error_detail(response) if response is not None else "HTTP 404",
                })
                processed += 1
            elif status == 429:
                skipped += len(ordered) - position
                print("Quota/rate limit raggiunto; le partite rimanenti saranno riprese al prossimo ciclo.")
                break
            elif status in (401, 403):
                skipped += len(ordered) - position
                print("Autenticazione/permessi API non validi; raccolta interrotta.")
                break
            else:
                print("Errore HTTP partita", mid, status, str(exc)[:160])
                skipped += 1
        except Exception as exc:
            print("Errore partita", mid, str(exc)[:160])
            skipped += 1

    manifest = []
    target_archived = 0
    for mid, meta in match_catalog.items():
        path = MATCH_DIR / meta["file"]
        saved = saved_record(path)
        if saved:
            target_archived += 1
            meta.update({
                "available": bool(saved.get("available")),
                "playerCount": int(saved.get("playerCount", 0) or 0),
                "fetchedAt": saved.get("fetchedAt"),
                "httpStatus": saved.get("httpStatus"),
            })
        else:
            meta.update({"available": False, "playerCount": 0})
        manifest.append(meta)

    manifest.sort(key=lambda x: (x.get("date") or "", str(x["id"])), reverse=True)
    index = {
        "source": "PitchAPI",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "catalogueCount": len(leagues),
        "leagueRequests": len(league_summary),
        "matchFiles": target_archived,
        "matches": manifest,
        "playerMatchesProcessedThisRun": processed,
        "pendingOrSkippedThisRun": skipped,
        "requestsUsedThisRun": requests_used,
        "quotaRemainingHeader": quota_remaining,
        "quotaLimitHeader": quota_limit,
        "quotaResetHeader": quota_reset,
        "refreshWindowDays": REFRESH_DAYS,
        "retryUnavailableDays": RETRY_UNAVAILABLE_DAYS,
        "quotaReserve": QUOTA_RESERVE,
        "maxPlayerMatchRequests": MAX_PLAYER_REQUESTS,
        "pendingNewMatches": sum(
            1 for meta in match_catalog.values()
            if not (MATCH_DIR / meta["file"]).exists()
            and meta.get("date") and meta["date"][:10] < today.isoformat()
        ),
        "competitions": league_summary,
        "note": "Archivio giocatori limitato a Serie A ITA, Bundesliga GER, Premier League ENG, LaLiga ESP, Ligue 1 FRA, Liga Portugal POR ed Eredivisie NED. Le statistiche delle squadre non vengono modificate.",
    }
    atomic_json(OUT / "index.json", index)
    print("PitchAPI completato:", json.dumps({
        key: index[key] for key in (
            "catalogueCount", "matchFiles", "playerMatchesProcessedThisRun",
            "pendingOrSkippedThisRun", "requestsUsedThisRun", "quotaRemainingHeader",
        )
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

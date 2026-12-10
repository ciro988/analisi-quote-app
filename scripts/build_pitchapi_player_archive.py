#!/usr/bin/env python3
"""Incremental player-match archive from PitchAPI. API key is read only from env."""
import json, os, re, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests

BASE = "https://api.pitchapi.dev/v1"
KEY = os.environ.get("PITCHAPI_API_KEY", "").strip()
OUT = Path("site/data/pitchapi")
MATCH_DIR = OUT / "matches"
MAX_PLAYER_REQUESTS = int(os.environ.get("PITCHAPI_MAX_MATCH_REQUESTS", "500"))
REFRESH_DAYS = int(os.environ.get("PITCHAPI_REFRESH_DAYS", "4"))
SESSION = requests.Session()
SESSION.headers.update({"X-API-KEY": KEY, "Accept": "application/json", "User-Agent": "WINPULSE/1.0"})
used = 0
quota_remaining = None

def api(path):
    global used, quota_remaining
    response = SESSION.get(BASE + path, timeout=(15, 60))
    if response.headers.get("X-Quota-Remaining", "").isdigit():
        quota_remaining = int(response.headers["X-Quota-Remaining"])
    response.raise_for_status()
    payload = response.json()
    if "error" in payload:
        raise RuntimeError(str(payload["error"])[:300])
    used += 1
    return payload.get("data", payload)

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

def main():
    if not KEY:
        raise SystemExit("PITCHAPI_API_KEY secret non configurato.")
    now = datetime.now(timezone.utc)
    OUT.mkdir(parents=True, exist_ok=True)
    MATCH_DIR.mkdir(parents=True, exist_ok=True)

    catalogue_data = api("/leagues")
    leagues = rows(catalogue_data, "leagues", "items", "results")
    if not leagues:
        raise RuntimeError("Risposta /leagues senza elenco competizioni riconoscibile.")
    atomic_json(OUT / "leagues.json", {"source":"PitchAPI","fetchedAt":now.isoformat(),"leagues":leagues})

    candidates = {}
    match_catalog = {}
    league_summary = []
    for league in leagues:
        lid = league.get("id")
        if not lid:
            continue
        name = league.get("name") or league.get("title") or lid
        try:
            data = api("/leagues/" + str(lid) + "/matches")
            matches = rows(data, "matches", "items", "results")
            league_summary.append({"id":lid,"name":name,"matchesListed":len(matches),"status":"ok"})
            for match in matches:
                mid = match_id(match)
                if not mid:
                    continue
                path = MATCH_DIR / (re.sub(r"[^A-Za-z0-9_-]", "_", str(mid)) + ".json")
                date = match_date(match)
                match_catalog[str(mid)] = {"id":str(mid),"date":date or None,"home":match.get("home_team") or match.get("home") or match.get("homeTeam") or match.get("home_name"),"away":match.get("away_team") or match.get("away") or match.get("awayTeam") or match.get("away_name"),"competition":name,"file":path.name}
                recent = False
                try:
                    recent = datetime.fromisoformat(date[:10]).date() >= (now - timedelta(days=REFRESH_DAYS)).date()
                except Exception:
                    pass
                if not path.exists() or recent:
                    item = dict(match)
                    item["_league"] = {"id":lid,"name":name,"country":league.get("country")}
                    # Backfill delle partite mancanti prima degli aggiornamenti recenti.
                    candidates[str(mid)] = (date, item, path, not path.exists())
        except requests.HTTPError as exc:
            league_summary.append({"id":lid,"name":name,"status":"http_error","error":str(exc)[:180]})
        except Exception as exc:
            league_summary.append({"id":lid,"name":name,"status":"error","error":str(exc)[:180]})

    # Prima le partite mai archiviate, dalla più vecchia; poi refresh recenti.
    ordered = sorted(candidates.items(), key=lambda pair: (
        0 if pair[1][3] else 1,
        pair[1][0] or ("9999-99-99" if pair[1][3] else ""),
        pair[0]
    ))
    processed, skipped = 0, 0
    for mid, (date, match, path, is_new) in ordered:
        if processed >= MAX_PLAYER_REQUESTS or (quota_remaining is not None and quota_remaining < 50):
            skipped += 1
            continue
        try:
            stats = api("/matches/" + mid + "/players")
            player_rows = rows(stats, "players", "stats", "items", "results")
            record = {
                "source":"PitchAPI",
                "matchId":mid,
                "competition":match.get("_league"),
                "match":match,
                "matchDate":date or None,
                "fetchedAt":datetime.now(timezone.utc).isoformat(),
                "playerStats":player_rows,
                "playerCount":len(player_rows),
                "available":True,
            }
            atomic_json(path, record)
            processed += 1
            if processed % 100 == 0:
                print("PitchAPI: archiviate", processed, "partite; richieste", used)
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else 0
            if status == 404:
                atomic_json(path, {"source":"PitchAPI","matchId":mid,"match":match,"matchDate":date or None,
                                   "fetchedAt":datetime.now(timezone.utc).isoformat(),"available":False,
                                   "reason":"Statistiche giocatori non disponibili per questa partita."})
                processed += 1
            elif status == 429:
                print("Quota/rate limit raggiunto; si riprenderà al prossimo ciclo.")
                skipped += 1
                break
            else:
                print("Errore partita", mid, str(exc)[:160])
                skipped += 1
        except Exception as exc:
            print("Errore partita", mid, str(exc)[:160])
            skipped += 1

    archived = sum(1 for p in MATCH_DIR.glob("*.json"))
    manifest = []
    for mid, meta in match_catalog.items():
        path = MATCH_DIR / meta["file"]
        if path.exists():
            try:
                saved = json.loads(path.read_text(encoding="utf-8"))
                meta.update({"available":bool(saved.get("available")),"playerCount":int(saved.get("playerCount",0) or 0),"fetchedAt":saved.get("fetchedAt")})
            except Exception:
                meta.update({"available":False,"playerCount":0})
        else:
            meta.update({"available":False,"playerCount":0})
        manifest.append(meta)
    manifest.sort(key=lambda x:(x.get("date") or "",str(x["id"])),reverse=True)
    index = {
        "source":"PitchAPI",
        "generatedAt":datetime.now(timezone.utc).isoformat(),
        "catalogueCount":len(leagues),
        "leagueRequests":len(league_summary),
        "matchFiles":archived,
        "matches":manifest,
        "playerMatchesProcessedThisRun":processed,
        "pendingOrSkippedThisRun":skipped,
        "requestsUsedThisRun":used,
        "quotaRemainingHeader":quota_remaining,
        "refreshWindowDays":REFRESH_DAYS,
        "maxPlayerMatchRequests":MAX_PLAYER_REQUESTS,
        "pendingNewMatches":sum(1 for _, (_, _, path, is_new) in ordered if is_new and not path.exists()),
        "competitions":league_summary,
        "note":"Ogni file contiene i dati per singola partita. I valori assenti non vengono trasformati in zero.",
    }
    atomic_json(OUT / "index.json", index)
    print("PitchAPI completato:", json.dumps({k:index[k] for k in ("catalogueCount","matchFiles","playerMatchesProcessedThisRun","pendingOrSkippedThisRun","requestsUsedThisRun","quotaRemainingHeader")}))
if __name__ == "__main__":
    main()

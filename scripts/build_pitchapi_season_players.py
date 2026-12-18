#!/usr/bin/env python3
"""Build a season-shaped WINPULSE player feed from archived PitchAPI match stats.

The output intentionally uses the existing front-end player schema. It does not
modify the legacy 11footy index or any team-statistics data.
"""
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path("site/data")
PITCH = ROOT / "pitchapi"
MATCH_DIR = PITCH / "matches"
OUT = ROOT / "players"
INDEX_PATH = PITCH / "index.json"
SEASON = "2026/2027"
READY_COVERAGE = 0.90
FRESH_DAYS = 7

# PitchAPI (country code, league name) -> WINPULSE competition name.
PITCH_MAP = {
    ("ITA", "Serie A"): "Serie A", ("ENG", "Premier League"): "Premier League", ("ESP", "LaLiga"): "La Liga",
    ("GER", "Bundesliga"): "Bundesliga", ("FRA", "Ligue 1"): "Ligue 1", ("NED", "Eredivisie"): "Eredivisie",
    ("POR", "Liga Portugal"): "Liga Portugal",
    ("ITA", "Serie B"): "Serie B", ("ENG", "Championship"): "Championship", ("GER", "2. Bundesliga"): "2. Bundesliga",
    ("ESP", "LaLiga2"): "Segunda División", ("FRA", "Ligue 2"): "Ligue 2", ("BEL", "First Division A"): "Belgian Pro League",
    ("TUR", "Super Lig"): "Süper Lig", ("BRA", "Serie A"): "Brasileirão Série A", ("ARG", "Liga Profesional"): "Liga Profesional Argentina",
    ("USA", "MLS"): "MLS", ("SCO", "Premiership"): "Scottish Premiership", ("AUT", "Bundesliga"): "Austrian Bundesliga",
    ("SUI", "Super League"): "Swiss Super League", ("GRE", "Super League 1"): "Greek Super League", ("KSA", "Saudi Pro League"): "Saudi Pro League",
    ("JPN", "J. League"): "J1 League",
}
CUP_NAMES = {
    "Champions League": "Champions League", "UEFA Champions League": "Champions League",
    "Europa League": "Europa League", "UEFA Europa League": "Europa League",
    "Conference League": "Conference League", "UEFA Conference League": "Conference League", "UEFA Europa Conference League": "Conference League",
}
# Backwards compatible name-only lookup (unambiguous names only).
LEAGUE_NAMES = {**{name: comp for (cc, name), comp in PITCH_MAP.items() if sum(1 for k in PITCH_MAP if k[1] == name) == 1}, **CUP_NAMES}


def resolve_comp(name, country_code=None):
    if name in CUP_NAMES:
        return CUP_NAMES[name]
    return PITCH_MAP.get((str(country_code or "").upper(), name)) or (LEAGUE_NAMES.get(name) if not country_code else None)

# Metric key -> (WINPULSE label, source field: value or total).
METRICS = {
    "goals": ("Gol", "value"),
    "assists": ("Assist", "value"),
    "expected_goals": ("xG", "value"),
    "expected_assists": ("xA", "value"),
    "rating_title": ("Valutazione", "value"),
    "total_shots": ("Tiri", "value"),
    "ShotsOnTarget": ("Tiri in porta", "value"),
    "ShotsOffTarget": ("Tiri fuori", "value"),
    "chances_created": ("Passaggi chiave", "value"),
    "fouls": ("Falli commessi", "value"),
    "was_fouled": ("Falli subiti", "value"),
    "accurate_passes": ("Passaggi completati", "value"),
    "tackles": ("Contrasti", "value"),
    "matchstats.headers.tackles": ("Contrasti", "value"),
    "interceptions": ("Intercetti", "value"),
    "clearances": ("Respinte", "value"),
    "shot_blocks": ("Tiri respinti", "value"),
    "duel_won": ("Duelli vinti", "value"),
    "aerials_won": ("Duelli aerei vinti", "value"),
    "dribbles_succeeded": ("Dribbling riusciti", "value"),
    "touches": ("Tocchi", "value"),
    "recoveries": ("Palle recuperate", "value"),
    "dispossessed": ("Palle perse", "value"),
    "corners": ("Calci d'angolo", "value"),
    "Offsides": ("Fuorigioco", "value"),
    "goals_conceded": ("Gol subiti", "value"),
    "saves": ("Parate", "value"),
    "owngoal": ("Autogol", "value"),
    "penalties_won": ("Rigori procurati", "value"),
    "conceded_penalties": ("Rigori causati", "value"),
    "big_chance_created_team_title": ("Grandi occasioni create", "value"),
    "big_chance_missed_title": ("Grandi occasioni mancate", "value"),
    "shots_woodwork": ("Pali e traverse", "value"),
    "expected_goals_on_target_variant": ("xGOT", "value"),
    "expected_goals_non_penalty": ("xG senza rigori", "value"),
    "long_balls_accurate": ("Lanci completati", "value"),
    "accurate_crosses": ("Cross riusciti", "value"),
    "player_throws": ("Rimesse", "value"),
    "keeper_diving_save": ("Parate in tuffo", "value"),
    "keeper_high_claim": ("Uscite alte", "value"),
    "punches": ("Pugni", "value"),
    "goals_prevented": ("Gol evitati", "value"),
    "errors_led_to_goal": ("Errori che portano al gol", "value"),
    "last_man_tackle": ("Interventi da ultimo uomo", "value"),
}
ATTEMPT_METRICS = {
    "accurate_passes": ("Passaggi tentati", "total"),
    "accurate_crosses": ("Cross tentati", "total"),
    "aerials_won": ("Duelli aerei", "total"),
    "ground_duels_won": ("Duelli a terra", "total"),
}

def stat_value(entry, field):
    stat = entry.get("stat") or {}
    value = stat.get(field)
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def metric_values(player_row):
    values = {}
    for group in player_row.get("stats") or []:
        for label, entry in (group.get("stats") or {}).items():
            key = (entry or {}).get("key") or label
            if key in METRICS:
                out, field = METRICS[key]
                val = stat_value(entry, field)
                if val is not None:
                    values[out] = val
            if key in ATTEMPT_METRICS:
                out, field = ATTEMPT_METRICS[key]
                val = stat_value(entry, field)
                if val is not None:
                    values[out] = val
    return values

def clean_role(player):
    for key in ("position", "position_name", "position_id"):
        value = player.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "Non disponibile"

def match_status_finished(status):
    return str(status or "").strip().lower() in {
        "finished", "ft", "ended", "full_time", "finished_after_extra_time",
        "finished_after_penalties", "aet", "pen",
    }

def aggregate_metric(rows, key):
    selected = [r for r in rows if key in r["values"]]
    if not selected:
        return None
    vals = [r["values"][key] for r in selected]
    total = sum(vals)
    minutes = sum(r["minutes"] for r in selected)
    return {
        "totale": round(total, 3),
        "media": round(total / len(vals), 3),
        "per90": round(total * 90 / minutes, 3) if minutes > 0 else None,
        "campione": len(vals),
        "ultimiValori": [round(v, 3) for v in vals[-10:]],
    }

def aggregate_block(rows):
    keys = sorted({k for r in rows for k in r["values"]})
    return {k: aggregate_metric(rows, k) for k in keys if aggregate_metric(rows, k) is not None}

def main():
    if not INDEX_PATH.exists():
        raise SystemExit("Indice PitchAPI non trovato.")
    index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    catalog = index.get("matches") or []
    by_comp = defaultdict(list)
    archived_ids = set()
    for meta in catalog:
        comp = resolve_comp(meta.get("competition"), meta.get("countryCode"))
        if not comp:
            continue
        if not match_status_finished(meta.get("status")):
            continue
        by_comp[comp].append(meta)
        path = MATCH_DIR / str(meta.get("file") or "")
        if path.exists():
            archived_ids.add(str(meta.get("id")))

    generated = datetime.now(timezone.utc)
    competition_index = {}
    global_latest = None
    all_ready = True
    for comp, matches in by_comp.items():
        finished = len(matches)
        player_match_files = 0
        players = {}
        latest = None
        for meta in matches:
            path = MATCH_DIR / str(meta.get("file") or "")
            if not path.exists():
                continue
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not record.get("available") or not record.get("playerStats"):
                continue
            player_match_files += 1
            match = record.get("match") or {}
            match_date = str(record.get("matchDate") or meta.get("date") or "")[:10]
            if match_date and (latest is None or match_date > latest):
                latest = match_date
            home = match.get("home_team") or {}
            away = match.get("away_team") or {}
            team_names = {
                home.get("id"): home.get("name"),
                away.get("id"): away.get("name"),
            }
            home_id = home.get("id")
            for row in record.get("playerStats") or []:
                player = row.get("player") or {}
                pid = str(player.get("id") or "")
                if not pid:
                    continue
                team_id = row.get("team_id")
                team = team_names.get(team_id) or "Squadra non disponibile"
                minutes_values = metric_values(row)
                minutes = minutes_values.pop("Minuti giocati", None)
                if minutes is None:
                    # Minutes are exposed in top_stats under a stable key.
                    for group in row.get("stats") or []:
                        for label, entry in (group.get("stats") or {}).items():
                            if (entry or {}).get("key") == "minutes_played":
                                minutes = stat_value(entry, "value")
                                break
                minutes = float(minutes or 0)
                if minutes <= 0:
                    continue
                item = players.setdefault(pid, {
                    "id": pid, "nome": player.get("name") or "Giocatore",
                    "squadra": team, "ruolo": clean_role(player),
                    "matches": [],
                })
                # A transfer within the season: use the team in the latest appearance.
                item["squadra"] = team
                if clean_role(player) != "Non disponibile":
                    item["ruolo"] = clean_role(player)
                item["matches"].append({
                    "date": match_date,
                    "home": team_id == home_id,
                    "minutes": minutes,
                    "values": minutes_values,
                })
        coverage = player_match_files / finished if finished else 0
        age = None
        if latest:
            try:
                age = (generated.date() - date.fromisoformat(latest)).days
            except ValueError:
                pass
        fresh = age is not None and age <= FRESH_DAYS
        ready_comp = finished > 0 and coverage >= READY_COVERAGE and fresh and len(players) > 0
        all_ready = all_ready and ready_comp
        if latest and (global_latest is None or latest > global_latest):
            global_latest = latest

        player_output = []
        for p in players.values():
            rows = sorted(p["matches"], key=lambda r: r["date"])
            home_rows = [r for r in rows if r["home"]]
            away_rows = [r for r in rows if not r["home"]]
            last5 = rows[-5:]
            last10 = rows[-10:]
            minutes = sum(r["minutes"] for r in rows)
            p_out = {
                "id": p["id"], "nome": p["nome"], "squadra": p["squadra"],
                "ruolo": p["ruolo"], "presenze": len(rows), "minuti": round(minutes),
                "minutiMedia": round(minutes / len(rows), 1) if rows else None,
                "ultimaPresenza": rows[-1]["date"] if rows else None,
                "stagione": aggregate_block(rows),
                "casa": aggregate_block(home_rows),
                "trasferta": aggregate_block(away_rows),
                "ultime5": aggregate_block(last5),
                "ultime10": aggregate_block(last10),
            }
            player_output.append(p_out)
        player_output.sort(key=lambda p: (p["squadra"].casefold(), p["nome"].casefold()))
        slug = re.sub(r"[^a-z0-9]+", "-", comp.casefold()).strip("-")
        filename = "pitchapi-" + slug + ".json"
        out_data = {
            "source": "PitchAPI", "season": SEASON, "available": bool(player_output),
            "matchesWithStats": player_match_files, "finishedMatches": finished,
            "coverage": round(coverage, 4), "latestMatchDate": latest,
            "stale": not fresh, "players": player_output,
        }
        (OUT / filename).write_text(json.dumps(out_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        competition_index[comp] = {
            "file": filename, "files": [filename], "available": bool(player_output),
            "season": SEASON, "playerCount": len(player_output),
            "matchesWithStats": player_match_files, "finishedMatches": finished,
            "coverage": round(coverage, 4), "latestMatchDate": latest,
            "stale": not fresh, "ready": ready_comp,
        }
    # Keep a stable seven-league index even before all competitions have data.
    for comp in sorted(set(PITCH_MAP.values()) | set(CUP_NAMES.values())):
        if comp not in competition_index:
            all_ready = False
            competition_index[comp] = {
                "file": None, "files": [], "available": False, "season": SEASON,
                "playerCount": 0, "matchesWithStats": 0, "finishedMatches": 0,
                "coverage": 0, "latestMatchDate": None, "stale": True, "ready": False,
            }
    fresh_dates = [v["latestMatchDate"] for v in competition_index.values() if v["latestMatchDate"]]
    index_age = None
    if fresh_dates:
        try:
            index_age = (generated.date() - date.fromisoformat(max(fresh_dates))).days
        except ValueError:
            pass
    output_index = {
        "source": "PitchAPI", "license": "PitchAPI API terms",
        "attribution": "Dati: PitchAPI", "release": "pitchapi-" + generated.strftime("%Y%m%d"),
        "publishedAt": generated.isoformat(), "generatedAt": generated.isoformat(),
        "ageDays": index_age, "fresh": index_age is not None and index_age <= FRESH_DAYS,
        "ready": all_ready, "season": SEASON, "competitions": competition_index,
        "coverageThreshold": READY_COVERAGE,
        "note": "La fonte PitchAPI diventa sostitutiva solo quando ogni competizione raggiunge almeno il 90% delle partite concluse con statistiche individuali e dati aggiornati entro 7 giorni.",
    }
    (OUT / "pitchapi-index.json").write_text(json.dumps(output_index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({
        "ready": all_ready, "latest": max(fresh_dates) if fresh_dates else None,
        "competitions": {k: {"players": v["playerCount"], "coverage": v["coverage"], "finished": v["finishedMatches"], "archived": v["matchesWithStats"], "latest": v["latestMatchDate"], "ready": v["ready"]} for k,v in competition_index.items()},
    }, ensure_ascii=False))

def post_process():
    """Team xG and weekly-style self-calibration of the model, run after every archive refresh."""
    import subprocess
    try:
        import build_pitchapi_discipline
        build_pitchapi_discipline.main()
    except Exception as error:  # never block the player feed
        print("Cartellini e ruoli non aggiornati:", error)
    try:
        import build_team_xg
        build_team_xg.main()
    except Exception as error:  # never block the player feed
        print("xG di squadra non aggiornato:", error)
    try:
        import build_stats_hub
        build_stats_hub.main()
    except Exception as error:  # never block the player feed
        print("Numeri squadre e campionati non aggiornati:", error)
    try:
        import build_pitchapi_upcoming
        build_pitchapi_upcoming.main()
    except Exception as error:
        print("Partite in arrivo non aggiornate:", error)
    try:
        import archive_market_odds
        archive_market_odds.main()
    except Exception as error:
        print("Archivio quote di mercato non aggiornato:", error)
    try:
        subprocess.run(["node", "scripts/tune_model.mjs"], check=False, timeout=900)
    except Exception as error:
        print("Ricalibrazione modello non eseguita:", error)


if __name__ == "__main__":
    main()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    post_process()

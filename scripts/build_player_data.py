#!/usr/bin/env python3
"""Build a compact, attributable player-statistics feed from 11footy SQLite releases.

Refreshes each competition independently to keep mobile downloads small.

11footy is CC BY-NC 4.0: non-commercial use only, with attribution.
Unknown values remain null; averages use only rows where the metric is known.
"""
import io, json, lzma, os, sqlite3, tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import requests

API = "https://api.github.com/repos/fm-devlab/11footy-dataset/releases/latest"
COMPS = {
    "Serie A": "italy.serie-a.db.xz",
    "Premier League": "england.premier-league.db.xz",
    "Bundesliga": "germany.bundesliga.db.xz",
    "La Liga": "spain.la-liga.db.xz",
    "Ligue 1": "france.ligue-1.db.xz",
    "Champions League": "european-cups.champions-league.db.xz",
    "Europa League": "european-cups.europa-league.db.xz",
    "Conference League": "european-cups.conference-league.db.xz",
}
METRICS = {
    "Gol": "goals", "Assist": "assists", "Autogol": "own_goals",
    "Tiri": "shots", "Tiri in porta": "shots_on_target",
    "Passaggi chiave": "key_passes", "Falli commessi": "fouls_committed",
    "Falli subiti": "fouls_suffered", "Ammonizioni": "yellow_cards",
    "Espulsioni": "red_cards", "Parate": "saves", "Gol subiti": "goals_conceded",
    "Tiri affrontati": "shots_faced", "Fuorigioco": "offsides",
    "Contrasti": "tackles", "Intercetti": "interceptions", "Respinte": "clearances",
    "Tiri respinti": "blocked_shots", "Passaggi tentati": "passes",
    "Passaggi completati": "passes_accurate", "Duelli vinti": "duels_won",
    "Duelli aerei vinti": "aerial_duels_won", "Cross": "crosses",
    "Dribbling riusciti": "dribbles_successful", "Palle perse": "dispossessions",
    "Palle recuperate": "recoveries", "Rigori sbagliati": "penalties_missed",
    "Rigori parati": "penalties_saved",
}
EVENTS = {
    "Tentativi": "attempts", "Tentativi in porta": "attempts_on_target",
    "Tentativi respinti": "attempts_blocked", "Tentativi fuori": "attempts_off_target",
    "Pali e traverse": "attempts_woodwork", "Tiri in area": "attempts_inside_box",
    "Tiri da fuori": "attempts_outside_box", "Colpi di testa": "headed_attempts",
    "Rigori calciati": "penalties_taken", "Rigori segnati": "penalties_scored",
    "Rigori procurati": "penalties_won", "Rigori causati": "penalties_conceded",
    "Calci d'angolo concessi": "corners_conceded", "Grandi occasioni": "big_chances",
}

def latest_release():
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "WINPULSE"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.get(API, headers=headers, timeout=30)
    response.raise_for_status()
    payload = response.json()
    assets = {a["name"]: a["browser_download_url"] for a in payload.get("assets", []) if a.get("name") and a.get("browser_download_url")}
    published = payload.get("published_at")
    age_days = None
    if published:
        try:
            dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
            age_days = max(0, (datetime.now(timezone.utc) - dt).total_seconds() / 86400)
        except ValueError:
            pass
    return payload, assets, age_days

def database(url, folder, name):
    path = folder / name.removesuffix(".xz")
    if path.exists() and path.stat().st_size > 1_000_000:
        return path
    response = requests.get(url, headers={"User-Agent": "WINPULSE"}, timeout=(20, 240))
    response.raise_for_status()
    with lzma.open(io.BytesIO(response.content), "rb") as source, path.open("wb") as target:
        while chunk := source.read(1024 * 1024):
            target.write(chunk)
    return path

def summarize(rows, mapping):
    result = {}
    for label, field in mapping.items():
        values = [float(row[field]) for row in rows if row.get(field) is not None]
        if values:
            valid_rows = [row for row in rows if row.get(field) is not None]
            valid_minutes = sum(float(row.get("minutes_played") or 0) for row in valid_rows)
            result[label] = {
                "totale": round(sum(values), 2),
                "media": round(sum(values) / len(values), 2),
                "per90": round(sum(values) * 90 / valid_minutes, 2) if valid_minutes > 0 else None,
                "campione": len(values),
                "ultimiValori": [round(v, 2) for v in values[-10:]],
            }
    return result

def build_competition(name, asset, assets, folder):
    if asset not in assets or "players.db.xz" not in assets:
        return {"available": False, "players": [], "reason": "File non presente nella release."}
    db_path = database(assets[asset], folder, asset)
    players_path = database(assets["players.db.xz"], folder, "players.db.xz")
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        con.execute("ATTACH DATABASE ? AS playerdb", (str(players_path),))
        season = con.execute("SELECT MAX(season) FROM seasons").fetchone()[0]
        if season is None:
            return {"available": False, "players": [], "reason": "Stagione non disponibile."}
        stats_columns = {r["name"] for r in con.execute("PRAGMA table_info(player_match_statistics)")}
        event_columns = {r["name"] for r in con.execute("PRAGMA table_info(player_match_event_counts)")}
        rows = con.execute("""
            SELECT s.*, p.name AS player_name, p.usual_position_group,
                   t.name AS team_name, m.local_date, m.kickoff_utc,
                   m.home_team_id, m.away_team_id
            FROM player_match_statistics s
            JOIN matches m ON m.match_id=s.match_id
            JOIN seasons se ON se.season_id=m.season_id
            LEFT JOIN teams t ON t.team_id=s.team_id
            LEFT JOIN playerdb.players p ON p.player_id=s.player_id
            WHERE se.season=? AND COALESCE(s.appeared,0)=1
            ORDER BY s.player_id, s.team_id, COALESCE(m.kickoff_utc,m.local_date)
        """, (season,)).fetchall()
        groups = defaultdict(list)
        for raw in rows:
            row = dict(raw)
            if not row.get("player_id") or not row.get("player_name") or not row.get("team_name"):
                continue
            if event_columns:
                event = con.execute(
                    "SELECT * FROM player_match_event_counts WHERE match_id=? AND player_id=? AND team_id=?",
                    (row["match_id"], row["player_id"], row["team_id"])
                ).fetchone()
                if event:
                    for key, value in dict(event).items():
                        if row.get(key) is None and value is not None:
                            row[key] = value
            groups[(int(row["player_id"]), int(row["team_id"]))].append(row)

        players = []
        mapping = {**{k:v for k,v in METRICS.items() if v in stats_columns},
                   **{k:v for k,v in EVENTS.items() if v in event_columns}}
        for (player_id, team_id), history in groups.items():
            first, last = history[0], history[-1]
            minutes = [float(x["minutes_played"]) for x in history if x.get("minutes_played") is not None]
            players.append({
                "id": player_id,
                "nome": first["player_name"],
                "squadra": first["team_name"],
                "ruolo": first.get("usual_position_group") or "N/D",
                "presenze": len(history),
                "minuti": round(sum(minutes), 1) if minutes else None,
                "minutiMedia": round(sum(minutes) / len(minutes), 1) if minutes else None,
                "ultimaPresenza": last.get("local_date"),
                "stagione": summarize(history, mapping),
                "casa": summarize([x for x in history if x.get("team_id") == x.get("home_team_id")], mapping),
                "trasferta": summarize([x for x in history if x.get("team_id") == x.get("away_team_id")], mapping),
                "ultime5": summarize(history[-5:], mapping),
                "ultime10": summarize(history[-10:], mapping),
                "foto": None,
            })
        players.sort(
            key=lambda p: (p["stagione"].get("Gol", {}).get("totale", 0), p["presenze"], p["nome"]),
            reverse=True
        )
        return {"available": True, "season": season, "players": players, "matchesWithStats": len(rows)}
    finally:
        con.close()

def main():
    release, assets, age_days = latest_release()
    published = release.get("published_at")
    tag = release.get("tag_name") or release.get("name") or (published[:10] if published else "N/D")
    index = {
        "source": "11footy",
        "license": "CC BY-NC 4.0",
        "attribution": "Dati: 11footy",
        "release": tag,
        "publishedAt": published,
        "ageDays": round(age_days, 1) if age_days is not None else None,
        "fresh": age_days is not None and age_days <= 8,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "competitions": {},
    }
    output_dir = Path("site/data/players")
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="winpulse-players-") as tmp:
        folder = Path(tmp)
        for name, asset in COMPS.items():
            try:
                data = build_competition(name, asset, assets, folder)
                previous_path = output_dir / ({
                    "Serie A":"serie-a", "Premier League":"premier-league", "Bundesliga":"bundesliga",
                    "La Liga":"la-liga", "Ligue 1":"ligue-1", "Champions League":"champions-league",
                    "Europa League":"europa-league", "Conference League":"conference-league"
                }[name] + ".json")
                if not data.get("available") or not data.get("players"):
                    if previous_path.exists():
                        previous = json.loads(previous_path.read_text(encoding="utf-8"))
                        if previous.get("available") and previous.get("players"):
                            data = previous
                            data["stale"] = True
                            data["refreshWarning"] = data.get("reason") or "Refresh non riuscito: mantenuta l'ultima copia valida."
                if not index["fresh"] and data.get("available"):
                    data["stale"] = True
                    data["refreshWarning"] = (
                        f"Release 11footy vecchia di {index['ageDays']} giorni; "
                        "i dati sono conservati ma non vanno considerati aggiornati."
                    )
                print(name, len(data.get("players", [])), "giocatori")
            except Exception as exc:
                print("ERRORE", name, type(exc).__name__, str(exc)[:180])
                slug_previous = {
                    "Serie A":"serie-a", "Premier League":"premier-league", "Bundesliga":"bundesliga",
                    "La Liga":"la-liga", "Ligue 1":"ligue-1", "Champions League":"champions-league",
                    "Europa League":"europa-league", "Conference League":"conference-league"
                }[name]
                previous_path = output_dir / (slug_previous + ".json")
                if previous_path.exists():
                    try:
                        data = json.loads(previous_path.read_text(encoding="utf-8"))
                        data["stale"] = True
                        data["refreshWarning"] = "Refresh fallito: mantenuta l'ultima copia valida."
                    except Exception:
                        data = {"available": False, "players": [], "reason": "Dati giocatori non disponibili."}
                else:
                    data = {"available": False, "players": [], "reason": "Dati giocatori non disponibili per questa release."}
            slug = {
                "Serie A":"serie-a", "Premier League":"premier-league", "Bundesliga":"bundesliga",
                "La Liga":"la-liga", "Ligue 1":"ligue-1", "Champions League":"champions-league",
                "Europa League":"europa-league", "Conference League":"conference-league"
            }[name]
            filename = slug + ".json"
            files = []
            players = data.get("players", [])
            # Cloudflare Pages rejects any single static asset larger than 25 MiB.
            # Split large competition feeds into independently downloadable shards.
            max_shard_bytes = 18 * 1024 * 1024
            if players:
                chunks, current, current_bytes = [], [], 0
                for player in players:
                    player_bytes = len(json.dumps(player, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) + 1
                    if current and current_bytes + player_bytes > max_shard_bytes:
                        chunks.append(current)
                        current, current_bytes = [], 0
                    current.append(player)
                    current_bytes += player_bytes
                if current:
                    chunks.append(current)
                for part, chunk in enumerate(chunks, 1):
                    shard_name = f"{slug}-{part:02d}.json" if len(chunks) > 1 else filename
                    shard = {key: value for key, value in data.items() if key != "players"}
                    shard["players"] = chunk
                    (output_dir / shard_name).write_text(
                        json.dumps(shard, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
                    )
                    files.append(shard_name)
                if len(chunks) > 1 and (output_dir / filename).exists():
                    (output_dir / filename).unlink()
            else:
                (output_dir / filename).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
                files.append(filename)
            index["competitions"][name] = {
                "file": filename, "files": files, "available": data.get("available", False),
                "season": data.get("season"), "playerCount": len(players),
                "matchesWithStats": data.get("matchesWithStats", 0), "reason": data.get("reason"), "stale": bool(data.get("stale", False)),
            }
    Path("site/data/players/index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Remove the previous monolithic 37 MB feed: the browser now downloads only the selected competition.
    Path("site/data/players.json").unlink(missing_ok=True)
    print("Indice giocatori creato. Release:", tag, "età giorni:", index["ageDays"], "aggiornata:", index["fresh"])

if __name__ == "__main__":
    main()

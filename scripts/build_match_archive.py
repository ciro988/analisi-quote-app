#!/usr/bin/env python3
"""Build per-match historical archives from 11footy. CC BY-NC 4.0, non-commercial."""
import io, json, lzma, os, sqlite3, tempfile, time
from datetime import datetime, timezone
from pathlib import Path
import requests

API = "https://api.github.com/repos/fm-devlab/11footy-dataset/releases/latest"
COMPS = {
    "serie-a": "italy.serie-a.db.xz",
    "premier-league": "england.premier-league.db.xz",
    "bundesliga": "germany.bundesliga.db.xz",
    "la-liga": "spain.la-liga.db.xz",
    "ligue-1": "france.ligue-1.db.xz",
    "champions-league": "european-cups.champions-league.db.xz",
    "europa-league": "european-cups.europa-league.db.xz",
    "conference-league": "european-cups.conference-league.db.xz",
}

def rows(con, sql, args=()):
    return [dict(x) for x in con.execute(sql, args).fetchall()]

def build(slug, asset, assets, folder, release):
    if asset not in assets or "players.db.xz" not in assets:
        return {"available": False, "reason": "Archivio non presente nella release.", "matches": []}
    path = folder / asset.removesuffix(".xz")
    if not path.exists():
        r = requests.get(assets[asset], timeout=(20, 300)); r.raise_for_status()
        with lzma.open(io.BytesIO(r.content), "rb") as src, path.open("wb") as dst:
            while chunk := src.read(1024 * 1024): dst.write(chunk)
    pp = folder / "players.db"
    if not pp.exists():
        r = requests.get(assets["players.db.xz"], timeout=(20, 300)); r.raise_for_status()
        with lzma.open(io.BytesIO(r.content), "rb") as src, pp.open("wb") as dst:
            while chunk := src.read(1024 * 1024): dst.write(chunk)
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True); con.row_factory = sqlite3.Row
    try:
        con.execute("ATTACH DATABASE ? AS playerdb", (str(pp),))
        season = con.execute("SELECT MAX(season) FROM seasons").fetchone()[0]
        if season is None: return {"available": False, "reason": "Stagione non disponibile.", "matches": []}
        matches = rows(con, """
          SELECT m.*, h.name home_team, a.name away_team, v.name venue_name,
                 v.city venue_city, ref.name referee
          FROM matches m
          LEFT JOIN teams h ON h.team_id=m.home_team_id
          LEFT JOIN teams a ON a.team_id=m.away_team_id
          LEFT JOIN venues v ON v.venue_id=m.venue_id
          LEFT JOIN match_officials mo ON mo.match_id=m.match_id AND mo.role='referee'
          LEFT JOIN referees ref ON ref.referee_id=mo.referee_id
          WHERE m.season_id IN (SELECT season_id FROM seasons WHERE season=?)
            AND m.home_goals IS NOT NULL AND m.away_goals IS NOT NULL
          ORDER BY COALESCE(m.kickoff_utc,m.local_date), m.match_id
        """, (season,))
        out = []
        for m in matches:
            mid = m["match_id"]
            ts = rows(con, """SELECT s.*, t.name team FROM match_team_statistics s
                              LEFT JOIN teams t ON t.team_id=s.team_id
                              WHERE s.match_id=? ORDER BY s.layer,s.team_id""", (mid,))
            # Prefer official report for domestic leagues; otherwise retain feed.
            if any(x["layer"] == "report" for x in ts):
                ts = [x for x in ts if x["layer"] == "report" or x["layer"] != "feed"]
            lineup = rows(con, """SELECT mp.*, p.name player, t.name team
                FROM match_players mp LEFT JOIN playerdb.players p ON p.player_id=mp.player_id
                LEFT JOIN teams t ON t.team_id=mp.team_id WHERE mp.match_id=?
                ORDER BY mp.team_id, mp.started DESC, mp.shirt_number""", (mid,))
            pstats = rows(con, """SELECT s.*, p.name player, t.name team
                FROM player_match_statistics s LEFT JOIN playerdb.players p ON p.player_id=s.player_id
                LEFT JOIN teams t ON t.team_id=s.team_id WHERE s.match_id=?""", (mid,))
            ev = rows(con, """SELECT e.*, p.name player, rp.name related_player, t.name team
                FROM match_events e LEFT JOIN playerdb.players p ON p.player_id=e.player_id
                LEFT JOIN playerdb.players rp ON rp.player_id=e.related_player_id
                LEFT JOIN teams t ON t.team_id=e.team_id
                WHERE e.match_id=? AND e.layer IN ('correction','summary','play_by_play')
                ORDER BY e.sequence""", (mid,))
            # Deduplicate goals/cards: correction > summary > play_by_play.
            chosen = {}
            other = []
            for e in ev:
                if e["kind"] in ("goal","penalty_goal","own_goal","yellow_card","red_card"):
                    key=(e["kind"],e["minute"],e["added_minute"],e["team_id"],e["player_id"])
                    rank={"play_by_play":1,"summary":2,"correction":3}.get(e["layer"],0)
                    if key not in chosen or rank > chosen[key][0]: chosen[key]=(rank,e)
                elif e["layer"] == "play_by_play": other.append(e)
            events = [x[1] for x in chosen.values()] + other
            events.sort(key=lambda x:(x.get("sequence") or 0))
            shots = rows(con, """SELECT s.*, p.name player, t.name team, ap.name assist_player
                FROM shots s LEFT JOIN playerdb.players p ON p.player_id=s.player_id
                LEFT JOIN teams t ON t.team_id=s.team_id
                LEFT JOIN playerdb.players ap ON ap.player_id=s.assist_player_id
                WHERE s.match_id=? ORDER BY s.period,s.minute,s.added_minute,s.shot_id""", (mid,))
            out.append({
              "id":mid,"competition":m["competition_name"],"stage":m["stage"],"group":m["group_name"],
              "date":m["local_date"],"kickoff":m["kickoff_utc"],"status":m["status"],
              "home":m["home_team"],"away":m["away_team"],"score":[m["home_goals"],m["away_goals"]],
              "halfTime":[m["home_goals_half_time"],m["away_goals_half_time"]],
              "regularTime":[m["home_goals_regular_time"],m["away_goals_regular_time"]],
              "extraTime":m["extra_time_played"],"shootout":[m["shootout_home_goals"],m["shootout_away_goals"]],
              "venue":m["venue_name"],"city":m["venue_city"],"attendance":m["attendance"],"referee":m["referee"],
              "teamStats":ts,"lineups":lineup,"playerStats":pstats,"events":events,"shots":shots
            })
        return {"available":True,"season":season,"release":release,"matchCount":len(out),"matches":out}
    finally: con.close()

def main():
    headers={"Accept":"application/vnd.github+json","User-Agent":"WINPULSE"}
    token=os.environ.get("GITHUB_TOKEN")
    if token: headers["Authorization"]=f"Bearer {token}"
    release = None
    for attempt in range(3):
        release = requests.get(API, headers=headers, timeout=30)
        if release.status_code not in (403, 429, 502, 503): break
        time.sleep(15 * (attempt + 1))
    if release.status_code in (403, 429):
        # Limite di richieste GitHub: si tiene l'archivio già pubblicato invece di far fallire tutta l'automazione.
        print("Limite richieste GitHub raggiunto: mantenuto l'archivio partite esistente.")
        return
    release.raise_for_status(); payload=release.json()
    assets={a["name"]:a["browser_download_url"] for a in payload.get("assets",[]) if a.get("name") and a.get("browser_download_url")}
    tag=payload.get("tag_name") or payload.get("published_at") or "N/D"
    published=payload.get("published_at")
    age_days=None
    if published:
        try:
            published_dt=datetime.fromisoformat(published.replace("Z","+00:00"))
            age_days=max(0.0,(datetime.now(timezone.utc)-published_dt).total_seconds()/86400)
        except ValueError:
            pass
    fresh=age_days is not None and age_days<=8
    outdir=Path("site/data/matches"); outdir.mkdir(parents=True,exist_ok=True)
    index={"source":"11footy","license":"CC BY-NC 4.0","attribution":"Dati: 11footy","release":tag,"publishedAt":published,"ageDays":round(age_days,1) if age_days is not None else None,"fresh":fresh,"generatedAt":datetime.now(timezone.utc).isoformat(),"competitions":{}}
    with tempfile.TemporaryDirectory(prefix="winpulse-matches-") as tmp:
        folder=Path(tmp)
        for slug,asset in COMPS.items():
            try:
                data=build(slug,asset,assets,folder,tag)
                previous_path = outdir / (slug + ".json")
                if not data.get("available") or not data.get("matches"):
                    if previous_path.exists():
                        previous = json.loads(previous_path.read_text(encoding="utf-8"))
                        if previous.get("available") and previous.get("matches"):
                            data = previous
                            data["stale"] = True
                            data["refreshWarning"] = data.get("reason") or "Refresh non riuscito: mantenuta l'ultima copia valida."
                print(slug, data.get("matchCount",0), "partite archiviate")
            except Exception as exc:
                print("ERRORE",slug,type(exc).__name__,str(exc)[:180])
                previous_path = outdir / (slug + ".json")
                if previous_path.exists():
                    try:
                        data = json.loads(previous_path.read_text(encoding="utf-8"))
                        data["stale"] = True
                        data["refreshWarning"] = "Refresh fallito: mantenuta l'ultima copia valida."
                    except Exception:
                        data={"available":False,"reason":"Archivio partite non disponibile.","matches":[]}
                else:
                    data={"available":False,"reason":"Archivio partite non disponibile in questa release.","matches":[]}
            if not fresh and data.get("available"):
                data["stale"]=True
                data["refreshWarning"]=f"Release 11footy vecchia di {round(age_days,1) if age_days is not None else 'N/D'} giorni; archivio conservato ma non aggiornato."
            filename=slug+".json"
            (outdir/filename).write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
            index["competitions"][slug]={"file":filename,"available":data.get("available",False),"season":data.get("season"),"matchCount":data.get("matchCount",len(data.get("matches",[]))),"reason":data.get("reason"),"stale":bool(data.get("stale",False))}
    (outdir/"index.json").write_text(json.dumps(index,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("Archivio partite generato:",tag)
if __name__=="__main__": main()

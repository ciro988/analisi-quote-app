#!/usr/bin/env python3
"""Build a static, attributable player-statistics feed from 11footy SQLite releases."""
import json, lzma, sqlite3, tempfile, io
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import requests
API="https://api.github.com/repos/fm-devlab/11footy-dataset/releases/latest"
COMPS={"Serie A":"italy.serie-a.db.xz","Premier League":"england.premier-league.db.xz","Bundesliga":"germany.bundesliga.db.xz","La Liga":"spain.la-liga.db.xz","Ligue 1":"france.ligue-1.db.xz","Champions League":"european-cups.champions-league.db.xz","Europa League":"european-cups.europa-league.db.xz","Conference League":"european-cups.conference-league.db.xz"}
METRICS={"Gol":"goals","Assist":"assists","Autogol":"own_goals","Tiri":"shots","Tiri in porta":"shots_on_target","Passaggi chiave":"key_passes","Falli commessi":"fouls_committed","Falli subiti":"fouls_suffered","Ammonizioni":"yellow_cards","Espulsioni":"red_cards","Parate":"saves","Gol subiti":"goals_conceded","Tiri affrontati":"shots_faced","Fuorigioco":"offsides"}
EVENTS={"Tentativi":"attempts","Tentativi in porta":"attempts_on_target","Tentativi respinti":"attempts_blocked","Tentativi fuori":"attempts_off_target","Pali e traverse":"attempts_woodwork","Tiri in area":"attempts_inside_box","Tiri da fuori":"attempts_outside_box","Colpi di testa":"headed_attempts","Rigori calciati":"penalties_taken","Rigori segnati":"penalties_scored","Rigori procurati":"penalties_won","Rigori causati":"penalties_conceded","Calci d'angolo concessi":"corners_conceded","Grandi occasioni":"big_chances"}
def release():
 r=requests.get(API,headers={"Accept":"application/vnd.github+json","User-Agent":"WINPULSE"},timeout=30);r.raise_for_status();p=r.json()
 return p,{a["name"]:a["browser_download_url"] for a in p.get("assets",[]) if a.get("name") and a.get("browser_download_url")}
def db(url,folder,name):
 out=folder/name.removesuffix(".xz")
 if out.exists() and out.stat().st_size>1000000:return out
 r=requests.get(url,headers={"User-Agent":"WINPULSE"},timeout=(20,240));r.raise_for_status()
 with lzma.open(io.BytesIO(r.content),"rb") as src,out.open("wb") as dst:
  while True:
   b=src.read(1024*1024)
   if not b:break
   dst.write(b)
 return out
def stats(rows,mapping):
 out={}
 for label,field in mapping.items():
  vals=[float(r[field]) for r in rows if r.get(field) is not None]
  if vals:out[label]={"totale":round(sum(vals),2),"media":round(sum(vals)/len(vals),2),"campione":len(vals)}
 return out
def competition(name,asset,assets,folder):
 if asset not in assets or "players.db.xz" not in assets:return {"available":False,"players":[],"reason":"File non presente nella release."}
 path=db(assets[asset],folder,asset);pp=db(assets["players.db.xz"],folder,"players.db.xz")
 con=sqlite3.connect(f"file:{path}?mode=ro",uri=True);con.row_factory=sqlite3.Row
 try:
  con.execute("ATTACH DATABASE ? AS playerdb",(str(pp),))
  season=con.execute("SELECT MAX(season) FROM seasons").fetchone()[0]
  if season is None:return {"available":False,"players":[],"reason":"Stagione non disponibile."}
  rows=con.execute("""SELECT s.*,p.name AS player_name,p.usual_position_group,t.name AS team_name,m.local_date
   FROM player_match_statistics s JOIN matches m ON m.match_id=s.match_id
   JOIN seasons se ON se.season_id=m.season_id LEFT JOIN teams t ON t.team_id=s.team_id
   LEFT JOIN playerdb.players p ON p.player_id=s.player_id
   WHERE se.season=? AND COALESCE(s.appeared,0)=1
   ORDER BY s.player_id,COALESCE(m.kickoff_utc,m.local_date)""",(season,)).fetchall()
  event_cols={r["name"] for r in con.execute("PRAGMA table_info(player_match_event_counts)")}
  stat_cols={r["name"] for r in con.execute("PRAGMA table_info(player_match_statistics)")}
  groups=defaultdict(list)
  for raw in rows:
   row=dict(raw)
   if not row.get("player_name") or not row.get("team_name"):continue
   if event_cols:
    ev=con.execute("SELECT * FROM player_match_event_counts WHERE match_id=? AND player_id=? AND team_id=?",(row["match_id"],row["player_id"],row["team_id"])).fetchone()
    if ev:
     for k,v in dict(ev).items():
      if k not in row:row[k]=v
   groups[int(row["player_id"])].append(row)
  result=[]
  for pid,hist in groups.items():
   first,last=hist[0],hist[-1]
   season_stats=stats(hist,{**{k:v for k,v in METRICS.items() if v in stat_cols},**{k:v for k,v in EVENTS.items() if v in event_cols}})
   recent5=stats(hist[-5:],{**{k:v for k,v in METRICS.items() if v in stat_cols},**{k:v for k,v in EVENTS.items() if v in event_cols}})
   recent10=stats(hist[-10:],{**{k:v for k,v in METRICS.items() if v in stat_cols},**{k:v for k,v in EVENTS.items() if v in event_cols}})
   mins=[float(x["minutes_played"]) for x in hist if x.get("minutes_played") is not None]
   teams=defaultdict(int)
   for x in hist:teams[x["team_name"]]+=1
   result.append({"id":pid,"nome":first["player_name"],"squadra":max(teams,key=teams.get),"ruolo":first.get("usual_position_group") or "N/D","presenze":len(hist),"minuti":sum(mins),"minutiMedia":round(sum(mins)/len(mins),1) if mins else None,"ultimaPresenza":last.get("local_date"),"stagione":season_stats,"ultime5":recent5,"ultime10":recent10,"foto":None})
  result.sort(key=lambda p:(p["stagione"].get("Gol",{}).get("totale",0),p["presenze"],p["nome"]),reverse=True)
  return {"available":True,"season":season,"players":result,"matchesWithStats":len(rows)}
 finally:con.close()
def main():
 rel,assets=release();out={"source":"11footy","license":"CC BY-NC 4.0","attribution":"Dati: 11footy","release":rel.get("tag"),"publishedAt":rel.get("published_at"),"generatedAt":datetime.now(timezone.utc).isoformat(),"competitions":{}}
 with tempfile.TemporaryDirectory(prefix="winpulse-players-") as tmp:
  folder=Path(tmp)
  for name,asset in COMPS.items():
   try:
    out["competitions"][name]=competition(name,asset,assets,folder);print(name,len(out["competitions"][name].get("players",[])),"giocatori")
   except Exception as exc:
    print("ERRORE",name,type(exc).__name__,str(exc)[:180]);out["competitions"][name]={"available":False,"players":[],"reason":"Dati giocatori non disponibili per questa release."}
 slugs={"Serie A":"serie-a","Premier League":"premier-league","Bundesliga":"bundesliga","La Liga":"la-liga","Ligue 1":"ligue-1","Champions League":"champions-league","Europa League":"europa-league","Conference League":"conference-league"}
 for name,payload in out["competitions"].items():
  target=Path("site/data/players")/(slugs[name]+".json");target.parent.mkdir(parents=True,exist_ok=True)
  document={"source":out["source"],"license":out["license"],"attribution":out["attribution"],"release":out["release"],"publishedAt":out["publishedAt"],"generatedAt":out["generatedAt"],"competition":name,**payload}
  target.write_text(json.dumps(document,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
  print("Creato",target,len(payload.get("players",[])),"giocatori")
 print("Release",out["release"])
if __name__=="__main__":main()

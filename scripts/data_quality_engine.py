#!/usr/bin/env python3
"""Read-only quality audit. Does not repair or delete source data."""
import csv,json
from datetime import datetime,timezone,date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"site"/"data"; OUT=DATA/"quality"/"report.json"
issues=[]; checks=[]
def issue(level,source,competition,message): issues.append({"level":level,"source":source,"competition":competition,"message":message})
def load(path):
 try:return json.loads(path.read_text(encoding="utf-8"))
 except Exception as exc: issue("error","JSON",path.name,str(exc)[:160]); return {}
def age(value):
 try:
  dt=datetime.fromisoformat(str(value).replace("Z","+00:00"))
  if dt.tzinfo is None:dt=dt.replace(tzinfo=timezone.utc)
  return max(0,(datetime.now(timezone.utc)-dt).total_seconds()/86400)
 except Exception:return None
teams=load(DATA/"teams"/"index.json"); audited=0
for name,meta in (teams.get("competitions") or {}).items():
 files=meta.get("files") or {}
 # Explicitly exclude Brazil per user request; no files are modified by this audit.
 if "BRA_" in str(files) or "brasileir" in name.casefold():continue
 audited+=1
 for kind,required in (("results",{"date","home","away","ft_home","ft_away"}),("fixtures",{"date","home","away"})):
  rel=files.get(kind)
  if not rel:
   if kind=="fixtures" and not int((meta.get("sourceRows") or {}).get("fixtures",0) or 0):issue("warning","Open Matchday",name,"Calendario assente o vuoto.")
   continue
  try:
   with (DATA/"teams"/rel).open(encoding="utf-8-sig",newline="") as stream:
    reader=csv.DictReader(stream); headers=set(reader.fieldnames or [])
    if not required.issubset(headers):issue("error","Open Matchday",name,kind+": colonne obbligatorie mancanti.");continue
    rows=list(reader)
   if not rows:issue("warning","Open Matchday",name,kind+": CSV vuoto.")
   declared=int((meta.get("sourceRows") or {}).get(kind,len(rows)) or 0)
   if declared!=len(rows):issue("warning","Open Matchday",name,f"{kind}: indice {declared} righe, file {len(rows)}.")
   keys=[(r.get("date",""),r.get("home",""),r.get("away","")) for r in rows]
   if len(keys)!=len(set(keys)):issue("warning","Open Matchday",name,kind+": possibili duplicati.")
   if kind=="results":
    missing=sum(1 for r in rows if not r.get("ft_home","").strip() or not r.get("ft_away","").strip())
    if missing:issue("warning","Open Matchday",name,f"Risultati senza punteggio completo: {missing}.")
  except FileNotFoundError:issue("error","Open Matchday",name,kind+": file referenziato ma assente.")
  except Exception as exc:issue("error","Open Matchday",name,kind+": "+str(exc)[:140])
teams_age=age(teams.get("sourceUpdatedAt"))
checks.append({"source":"Open Matchday","competitionsAudited":audited,"sourceAgeDays":round(teams_age,1) if teams_age is not None else None})
pitch=load(DATA/"players"/"pitchapi-index.json"); pitch_comps=pitch.get("competitions") or {}
pitch_ready={name for name,meta in pitch_comps.items() if meta.get("ready") and not meta.get("stale")}
players=load(DATA/"players"/"index.json"); total_players=0
for name,meta in (players.get("competitions") or {}).items():
 total_players+=int(meta.get("playerCount",0) or 0); files=meta.get("files") or ([meta.get("file")] if meta.get("file") else [])
 latest=None; loaded=0
 for filename in files:
  if not filename:continue
  feed=load(DATA/"players"/filename); rows=feed.get("players") or []; loaded+=len(rows)
  for p in rows:
   d=p.get("ultimaPresenza")
   if d and (latest is None or d>latest):latest=d
 if loaded!=int(meta.get("playerCount",0) or 0):issue("error","11footy",name,f"Indice {meta.get('playerCount',0)} giocatori; file {loaded}.")
 if latest:
  days=(datetime.now(timezone.utc).date()-date.fromisoformat(latest)).days
  if days>8 and name not in pitch_ready:issue("warning","11footy",name,f"Ultima presenza {latest} ({days} giorni fa); PitchAPI non disponibile per questa competizione.")
 else:issue("warning","11footy",name,"Ultima presenza non disponibile.")
checks.append({"source":"11footy","release":players.get("release"),"ageDays":players.get("ageDays"),"players":total_players})
pitch_players=0; comps=pitch_comps
for name,meta in comps.items():
 pitch_players+=int(meta.get("playerCount",0) or 0); cov=float(meta.get("coverage",0) or 0)
 if not meta.get("ready") or meta.get("stale"):issue("warning","PitchAPI",name,f"Non pronta: copertura {cov*100:.1f}%, {meta.get('matchesWithStats',0)}/{meta.get('finishedMatches',0)} gare con dati.")
checks.append({"source":"PitchAPI","release":pitch.get("release"),"players":pitch_players,"readyCompetitions":sum(1 for x in comps.values() if x.get("ready") and not x.get("stale")),"totalCompetitions":len(comps)})
# Audit the legacy match archive separately: it is still visible in the UI.
match_index=load(DATA/"matches"/"index.json"); match_age=age(match_index.get("publishedAt"))
if match_age is None:issue("warning","11footy matches","Archivio partite","Data di pubblicazione non disponibile.")
elif match_age>8:issue("warning","11footy matches","Archivio partite",f"Release {match_index.get('release') or 'N/D'} pubblicata {round(match_age,1)} giorni fa.")
checks.append({"source":"11footy matches","release":match_index.get("release"),"ageDays":round(match_age,1) if match_age is not None else None,"competitions":len(match_index.get("competitions") or {})})
OUT.parent.mkdir(parents=True,exist_ok=True)
report={"generatedAt":datetime.now(timezone.utc).isoformat(),"policy":"Audit in sola lettura; nessuna correzione automatica. Campionati brasiliani esclusi su richiesta.","summary":{"checks":len(checks),"issues":len(issues),"errors":sum(x["level"]=="error" for x in issues),"warnings":sum(x["level"]=="warning" for x in issues)},"sources":checks,"issues":issues}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report["summary"],ensure_ascii=False))

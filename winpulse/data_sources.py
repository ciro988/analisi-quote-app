"""Fonti aperte WINPULSE. Dati mancanti restano mancanti: mai inventati."""
from __future__ import annotations
from datetime import datetime, timezone
from io import StringIO
from typing import Any
import pandas as pd
import requests

BASE = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data"
SEASON = "2627"
TIMEOUT = (5, 10)
COMPETITIONS = {
    "Serie A": "ITA_1_serie-a", "Premier League": "ENG_1_premier-league",
    "Bundesliga": "GER_1_bundesliga", "La Liga": "ESP_1_la-liga",
    "Ligue 1": "FRA_1_ligue-1", "Champions League": "UEFA_1_champions-league",
    "Europa League": "UEFA_1_europa-league", "Conference League": "UEFA_1_conference-league",
}

class SourceError(RuntimeError):
    pass

def fetch_csv(competition: str, kind: str = "results", session: Any = requests) -> dict[str, Any]:
    if competition not in COMPETITIONS:
        raise SourceError("Competizione non supportata dalla fonte.")
    if kind not in {"results", "fixtures", "goals"}:
        raise SourceError("Tipo di archivio non supportato.")
    url = f"{BASE}/{COMPETITIONS[competition]}/{kind}_{SEASON}.csv"
    try:
        response = session.get(url, headers={"User-Agent":"WINPULSE/2.0 (open data client)", "Accept":"text/csv"}, timeout=TIMEOUT)
    except Exception as exc:
        raise SourceError(f"Fonte non raggiungibile ({type(exc).__name__}).") from None
    if response.status_code == 404:
        return {"competition":competition,"kind":kind,"url":url,"status":"non pubblicato","data":pd.DataFrame(),"retrieved_at_utc":datetime.now(timezone.utc).isoformat()}
    if response.status_code != 200:
        raise SourceError(f"Fonte {competition}: HTTP {response.status_code}.")
    try:
        frame = pd.read_csv(StringIO(response.text))
    except Exception as exc:
        raise SourceError(f"CSV non leggibile ({type(exc).__name__}).") from None
    required = {"date","home","away"}
    if not frame.empty and not required.issubset(frame.columns):
        raise SourceError("CSV privo dei campi minimi data/casa/trasferta.")
    if "date" in frame:
        frame["date"] = pd.to_datetime(frame["date"], errors="coerce", utc=True)
    for col in frame.columns:
        if col not in {"date","home","away","source","goal_minutes","ft_result","ht_result","time"}:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    if kind == "results" and not frame.empty:
        if {"ft_home","ft_away"}.issubset(frame.columns):
            frame["played"] = frame["ft_home"].notna() & frame["ft_away"].notna()
        else:
            frame["played"] = False
    return {"competition":competition,"kind":kind,"url":url,"status":"ok" if not frame.empty else "vuoto","data":frame,"retrieved_at_utc":datetime.now(timezone.utc).isoformat()}

def standings_from_results(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty or not {"home","away","ft_home","ft_away"}.issubset(frame.columns):
        return pd.DataFrame(columns=["Pos","Squadra","PG","V","N","P","GF","GS","DR","Pt"])
    teams: dict[str,dict[str,int|str]] = {}
    played = frame[frame["ft_home"].notna() & frame["ft_away"].notna()]
    for row in played.to_dict("records"):
        home, away = str(row["home"]).strip(), str(row["away"]).strip()
        if not home or not away: continue
        try: hg, ag = int(row["ft_home"]), int(row["ft_away"])
        except (TypeError,ValueError,OverflowError): continue
        for name in (home,away):
            teams.setdefault(name,{"Squadra":name,"PG":0,"V":0,"N":0,"P":0,"GF":0,"GS":0,"DR":0,"Pt":0})
        h,a=teams[home],teams[away]
        h["PG"]+=1; a["PG"]+=1; h["GF"]+=hg; h["GS"]+=ag; a["GF"]+=ag; a["GS"]+=hg
        if hg>ag: h["V"]+=1; a["P"]+=1; h["Pt"]+=3
        elif hg<ag: a["V"]+=1; h["P"]+=1; a["Pt"]+=3
        else: h["N"]+=1; a["N"]+=1; h["Pt"]+=1; a["Pt"]+=1
    rows=list(teams.values())
    for r in rows: r["DR"]=r["GF"]-r["GS"]
    rows.sort(key=lambda r:(-int(r["Pt"]),-int(r["DR"]),-int(r["GF"]),str(r["Squadra"])))
    for pos,row in enumerate(rows,1): row["Pos"]=pos
    return pd.DataFrame(rows,columns=["Pos","Squadra","PG","V","N","P","GF","GS","DR","Pt"])

def team_form(frame: pd.DataFrame, team: str, limit: int = 5) -> dict[str,Any]:
    if frame.empty or not {"home","away","ft_home","ft_away","date"}.issubset(frame.columns):
        return {"matches":0,"form":"N/D","gf":None,"ga":None}
    rows=frame[(frame["home"]==team)|(frame["away"]==team)].copy()
    rows=rows[rows["ft_home"].notna() & rows["ft_away"].notna()].sort_values("date",ascending=False).head(limit)
    form=[]; gf=ga=0
    for r in rows.to_dict("records"):
        is_home=r["home"]==team
        scored=int(r["ft_home"] if is_home else r["ft_away"]); conceded=int(r["ft_away"] if is_home else r["ft_home"])
        gf+=scored; ga+=conceded
        form.append("V" if scored>conceded else "N" if scored==conceded else "P")
    return {"matches":len(rows),"form":" · ".join(form) if form else "N/D","gf":gf if form else None,"ga":ga if form else None}

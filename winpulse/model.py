"""Modello Poisson trasparente: solo statistiche squadra verificate."""
from __future__ import annotations
from math import exp, factorial
from typing import Any

def _pois(k:int,lam:float)->float: return exp(-lam)*(lam**k)/factorial(k)

def estimate(home_name:str,away_name:str,table)->dict[str,Any]:
    if table is None or table.empty: return {"available":False,"reason":"Classifica non disponibile."}
    rows={str(r["Squadra"]):r for r in table.to_dict("records")}
    if home_name not in rows or away_name not in rows: return {"available":False,"reason":"Statistiche delle due squadre non disponibili."}
    h,a=rows[home_name],rows[away_name]
    if min(int(h["PG"]),int(a["PG"]))<5: return {"available":False,"reason":"Campione insufficiente: servono almeno 5 partite per squadra."}
    if min(int(h["GF"]),int(h["GS"]),int(a["GF"]),int(a["GS"]))<0: return {"available":False,"reason":"Statistiche gol non valide."}
    # Medie separate casa/trasferta non deducibili dalla classifica complessiva: stima prudente e dichiarata.
    league_matches=max(1,sum(int(x["PG"]) for x in rows.values())/2)
    league_goals=sum(int(x["GF"]) for x in rows.values())/(2*league_matches)
    if league_goals<=0: return {"available":False,"reason":"Media gol campionato non disponibile."}
    lh=max(.15,min(4.0,(int(h["GF"])/int(h["PG"])+int(a["GS"])/int(a["PG"]))/2))
    la=max(.15,min(4.0,(int(a["GF"])/int(a["PG"])+int(h["GS"])/int(h["PG"]))/2))
    probs=[]
    for i in range(8):
        for j in range(8): probs.append((i,j,_pois(i,lh)*_pois(j,la)))
    p1=sum(p for i,j,p in probs if i>j); px=sum(p for i,j,p in probs if i==j); p2=sum(p for i,j,p in probs if i<j)
    over15=sum(p for i,j,p in probs if i+j>=2); over25=sum(p for i,j,p in probs if i+j>=3)
    gg=sum(p for i,j,p in probs if i>0 and j>0)
    markets={"1":p1,"X":px,"2":p2,"1X":p1+px,"X2":px+p2,"12":p1+p2,"Over 1.5":over15,"Over 2.5":over25,"Goal":gg,"No Goal":1-gg}
    return {"available":True,"home_lambda":round(lh,2),"away_lambda":round(la,2),"markets":{k:round(v*100,1) for k,v in markets.items()},"sample":{"home":int(h["PG"]),"away":int(a["PG"])},"method":"Poisson su medie gol complessive di campionato; non corregge per rendimento specifico casa/trasferta."}

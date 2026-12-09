"""Modello Poisson basato su rendimento reale casa/trasferta."""
from __future__ import annotations
from math import exp, factorial
from typing import Any
import pandas as pd


def _pois(k: int, lam: float) -> float:
    return exp(-lam) * (lam ** k) / factorial(k)


def estimate(home_name: str, away_name: str, table, results: pd.DataFrame | None = None) -> dict[str, Any]:
    if table is None or table.empty:
        return {"available": False, "reason": "Classifica non disponibile."}
    rows = {str(r["Squadra"]): r for r in table.to_dict("records")}
    if home_name not in rows or away_name not in rows:
        return {"available": False, "reason": "Statistiche delle due squadre non disponibili."}
    if results is None or results.empty or not {"home", "away", "ft_home", "ft_away"}.issubset(results.columns):
        return {"available": False, "reason": "Dati reali delle partite casa/trasferta non disponibili."}
    played = results[results["ft_home"].notna() & results["ft_away"].notna()].copy()
    if played.empty:
        return {"available": False, "reason": "Nessuna partita conclusa disponibile."}
    home_matches = played[played["home"] == home_name]
    away_matches = played[played["away"] == away_name]
    home_n, away_n = len(home_matches), len(away_matches)
    if min(home_n, away_n) < 3:
        return {"available": False, "reason": "Campione casa/trasferta insufficiente: servono almeno 3 gare casalinghe per la squadra di casa e 3 trasferte per quella ospite."}
    league_home = float(pd.to_numeric(played["ft_home"], errors="coerce").mean())
    league_away = float(pd.to_numeric(played["ft_away"], errors="coerce").mean())
    if league_home <= 0 or league_away <= 0:
        return {"available": False, "reason": "Medie gol casa/trasferta del campionato non disponibili."}
    h_home_gf = float(home_matches["ft_home"].sum())
    h_home_ga = float(home_matches["ft_away"].sum())
    a_away_gf = float(away_matches["ft_away"].sum())
    a_away_ga = float(away_matches["ft_home"].sum())
    # Regolarizzazione leggera: tre gare equivalenti alla media del campionato.
    prior = 3.0
    h_attack = (h_home_gf + prior * league_home) / (home_n + prior) / league_home
    h_defence = (h_home_ga + prior * league_away) / (home_n + prior) / league_away
    a_attack = (a_away_gf + prior * league_away) / (away_n + prior) / league_away
    a_defence = (a_away_ga + prior * league_home) / (away_n + prior) / league_home
    lh = max(.10, min(4.5, league_home * h_attack * a_defence))
    la = max(.10, min(4.5, league_away * a_attack * h_defence))
    probs = [(i, j, _pois(i, lh) * _pois(j, la)) for i in range(9) for j in range(9)]
    p1 = sum(p for i, j, p in probs if i > j)
    px = sum(p for i, j, p in probs if i == j)
    p2 = sum(p for i, j, p in probs if i < j)
    over15 = sum(p for i, j, p in probs if i + j >= 2)
    over25 = sum(p for i, j, p in probs if i + j >= 3)
    gg = sum(p for i, j, p in probs if i > 0 and j > 0)
    markets = {"1": p1, "X": px, "2": p2, "1X": p1 + px, "X2": px + p2,
               "12": p1 + p2, "Over 1.5": over15, "Under 1.5": 1-over15,
               "Over 2.5": over25, "Under 2.5": 1-over25,
               "Goal": gg, "No Goal": 1-gg}
    return {
        "available": True,
        "home_lambda": round(lh, 2),
        "away_lambda": round(la, 2),
        "markets": {key: round(value * 100, 1) for key, value in markets.items()},
        "sample": {"home": home_n, "away": away_n},
        "method": "Poisson con rendimento offensivo/difensivo separato casa/trasferta e regolarizzazione verso le medie del campionato. Stima indicativa, non calibrata.",
    }

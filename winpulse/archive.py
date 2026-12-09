"""Verifica degli esiti delle schedine rispetto ai risultati pubblicati."""
from __future__ import annotations

from typing import Any
import pandas as pd


def evaluate_leg(leg: dict[str, Any], results: pd.DataFrame) -> dict[str, Any]:
    """Valuta una selezione solo quando trova la partita e il punteggio finale."""
    home = str(leg.get("home") or "").strip()
    away = str(leg.get("away") or "").strip()
    date_value = str(leg.get("fixture_date") or "")[:10]
    if not home or not away or results is None or results.empty:
        return {"status": "Da verificare", "result": None}
    required = {"home", "away", "ft_home", "ft_away"}
    if not required.issubset(results.columns):
        return {"status": "Da verificare", "result": None}
    matches = results[(results["home"].astype(str) == home) & (results["away"].astype(str) == away)].copy()
    competition = str(leg.get("competition") or "").strip()
    if competition and "competition" in matches.columns:
        matches = matches[matches["competition"].astype(str) == competition]
    if date_value and "date" in matches:
        dates = pd.to_datetime(matches["date"], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
        same_day = matches[dates == date_value]
        if same_day.empty:
            return {"status": "Da verificare", "result": None}
        matches = same_day
    if matches.empty:
        return {"status": "Da verificare", "result": None}
    match = matches.sort_values("date", ascending=False).iloc[0] if "date" in matches else matches.iloc[-1]
    if pd.isna(match["ft_home"]) or pd.isna(match["ft_away"]):
        return {"status": "In attesa", "result": None}
    hg, ag = int(match["ft_home"]), int(match["ft_away"])
    result = f"{hg}-{ag}"
    outcome = "1" if hg > ag else "X" if hg == ag else "2"
    market = str(leg.get("market") or "")
    selection = str(leg.get("selection") or "")
    won: bool | None = None
    if market == "Esito finale 1X2":
        won = selection == outcome
    elif market == "Doppia chance":
        allowed = {"1X": ("1", "X"), "X2": ("X", "2"), "12": ("1", "2")}
        won = outcome in allowed[selection] if selection in allowed else None
    elif market in {"Totale gol 1.5", "Totale gol 2.5", "Totale gol 3.5"}:
        threshold = float(market.rsplit(" ", 1)[1])
        over = hg + ag > threshold
        won = over if selection.startswith("Over") else not over if selection.startswith("Under") else None
    elif market == "Entrambe le squadre segnano":
        both = hg > 0 and ag > 0
        won = both if selection == "Goal" else not both if selection == "No Goal" else None
    if won is None:
        return {"status": "Da verificare", "result": result}
    return {"status": "Vinta" if won else "Persa", "result": result}


def evaluate_ticket(ticket: dict[str, Any], results: pd.DataFrame) -> dict[str, Any]:
    legs = [evaluate_leg(leg, results) for leg in ticket.get("legs", [])]
    statuses = [leg["status"] for leg in legs]
    if statuses and "Persa" in statuses:
        status = "Persa"
    elif statuses and all(value == "Vinta" for value in statuses):
        status = "Vinta"
    elif statuses and all(value in {"Vinta", "Persa"} for value in statuses):
        status = "Persa"
    elif statuses and all(value == "In attesa" for value in statuses):
        status = "In corso"
    else:
        status = "Da verificare"
    return {"status": status, "legs": legs}

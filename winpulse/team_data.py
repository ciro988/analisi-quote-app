"""Statistiche avanzate delle squadre da righe partita verificate 11footy."""
from __future__ import annotations

from typing import Any
import pandas as pd


def team_match_frame(rows: list[dict[str, Any]], team: str) -> pd.DataFrame:
    """Normalizza le partite della squadra; valori non pubblicati restano NaN."""
    if not rows:
        return pd.DataFrame()
    frame = pd.DataFrame(rows).copy()
    required = {"home_team", "away_team"}
    if not required.issubset(frame.columns):
        return pd.DataFrame()
    home = frame[frame["home_team"].astype(str) == str(team)].copy()
    away = frame[frame["away_team"].astype(str) == str(team)].copy()
    if not home.empty:
        home["Avversaria"] = home["away_team"]
        home["Sede"] = "Casa"
        home["Gol fatti"] = pd.to_numeric(home.get("home_goals"), errors="coerce")
        home["Gol subiti"] = pd.to_numeric(home.get("away_goals"), errors="coerce")
        home["Corner fatti"] = pd.to_numeric(home.get("home_corners"), errors="coerce")
        home["Corner concessi"] = pd.to_numeric(home.get("away_corners"), errors="coerce")
    if not away.empty:
        away["Avversaria"] = away["home_team"]
        away["Sede"] = "Trasferta"
        away["Gol fatti"] = pd.to_numeric(away.get("away_goals"), errors="coerce")
        away["Gol subiti"] = pd.to_numeric(away.get("home_goals"), errors="coerce")
        away["Corner fatti"] = pd.to_numeric(away.get("away_corners"), errors="coerce")
        away["Corner concessi"] = pd.to_numeric(away.get("home_corners"), errors="coerce")
    result = pd.concat([home, away], ignore_index=True)
    if "local_date" in result:
        result["Data"] = pd.to_datetime(result["local_date"], errors="coerce")
        result = result.sort_values("Data", ascending=False, na_position="last")
    else:
        result["Data"] = pd.NaT
    if {"Gol fatti", "Gol subiti"}.issubset(result.columns):
        valid = result["Gol fatti"].notna() & result["Gol subiti"].notna()
        result["Esito"] = result.apply(
            lambda row: "V" if pd.notna(row["Gol fatti"]) and pd.notna(row["Gol subiti"]) and row["Gol fatti"] > row["Gol subiti"]
            else "N" if pd.notna(row["Gol fatti"]) and pd.notna(row["Gol subiti"]) and row["Gol fatti"] == row["Gol subiti"]
            else "P" if pd.notna(row["Gol fatti"]) and pd.notna(row["Gol subiti"]) else "N/D", axis=1
        )
    return result.reset_index(drop=True)


def summarize_team_matches(frame: pd.DataFrame) -> dict[str, Any]:
    """Restituisce medie e conteggi solo sui campi realmente presenti."""
    if frame is None or frame.empty:
        return {"matches": 0}
    out: dict[str, Any] = {"matches": len(frame)}
    for field, key in [
        ("Gol fatti", "goals_for"), ("Gol subiti", "goals_against"),
        ("Corner fatti", "corners_for"), ("Corner concessi", "corners_against"),
    ]:
        values = pd.to_numeric(frame[field], errors="coerce").dropna() if field in frame else pd.Series(dtype=float)
        out[key] = round(float(values.mean()), 2) if not values.empty else None
        out[f"{key}_sample"] = int(values.count())
    if "Esito" in frame:
        out["wins"] = int((frame["Esito"] == "V").sum())
        out["draws"] = int((frame["Esito"] == "N").sum())
        out["losses"] = int((frame["Esito"] == "P").sum())
    return out


def split_team_matches(frame: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Statistiche distinte casa/trasferta senza imputare dati assenti."""
    output = {}
    if frame is None or frame.empty or "Sede" not in frame:
        return output
    for venue in ("Casa", "Trasferta"):
        subset = frame[frame["Sede"] == venue]
        output[venue] = summarize_team_matches(subset)
    return output

"""Normalizzazione dei dati individuali verificati dal dataset 11footy."""
from __future__ import annotations

from typing import Any
import pandas as pd

METRICS = {
    "Gol": "goals",
    "Assist": "assists",
    "Tiri": "shots",
    "Tiri in porta": "shots_on_target",
    "Minuti": "minutes_played",
    "Ammonizioni": "yellow_cards",
    "Espulsioni": "red_cards",
    "Falli commessi": "fouls_committed",
    "Falli subiti": "fouls_suffered",
    "Passaggi chiave": "key_passes",
    "Parate": "saves",
    "Fuorigioco": "offsides",
    "Gol subiti": "goals_conceded",
    "Tiri affrontati": "shots_faced",
    "Contrasti": "tackles",
    "Intercetti": "interceptions",
    "Respinte": "clearances",
    "Tiri respinti": "blocked_shots",
    "Passaggi tentati": "passes",
    "Passaggi completati": "passes_accurate",
    "Duelli vinti": "duels_won",
    "Duelli aerei vinti": "aerial_duels_won",
    "Cross": "crosses",
    "Dribbling riusciti": "dribbles_successful",
    "Palle perse": "dispossessions",
    "Palle recuperate": "recoveries",
    "Rigori segnati": "penalties_scored",
    "Rigori sbagliati": "penalties_missed",
    "Rigori parati": "penalties_saved",
}


def summarize_player_history(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Aggrega le presenze individuali della stagione senza trasformare null in zero."""
    columns = ["ID fonte", "Giocatore", "Squadra", "Ruolo", "Numero maglia", "Partite registrate",
               "Presenze", "Titolare", "Subentrato", "Panchina non entrato", "Minuti", "Minuti medi",
               "Gol", "Gol/90", "Assist", "Assist/90", "Tiri", "Tiri in porta",
               "Ammonizioni", "Espulsioni", "Falli commessi", "Falli subiti",
               "Passaggi chiave", "Parate", "Fuorigioco", "Gol subiti", "Tiri affrontati",
               "Contrasti", "Intercetti", "Respinte", "Tiri respinti", "Passaggi tentati",
               "Passaggi completati", "Duelli vinti", "Duelli aerei vinti", "Cross",
               "Dribbling riusciti", "Palle perse", "Palle recuperate", "Rigori segnati",
               "Rigori sbagliati", "Rigori parati"]
    if not rows:
        return pd.DataFrame(columns=columns)
    frame = pd.DataFrame(rows).copy()
    if not {"player_id", "player", "team"}.issubset(frame.columns):
        return pd.DataFrame(columns=columns)
    frame = frame[frame["player"].notna() & frame["team"].notna()].copy()
    if frame.empty:
        return pd.DataFrame(columns=columns)
    frame["player"] = frame["player"].astype(str).str.strip()
    frame["team"] = frame["team"].astype(str).str.strip()
    frame = frame[(frame["player"] != "") & (frame["team"] != "")]
    output = []
    for _, group in frame.groupby(["player_id", "player", "team"], dropna=False):
        item: dict[str, Any] = {
            "ID fonte": str(group.iloc[0]["player_id"]),
            "Giocatore": str(group.iloc[0]["player"]),
            "Squadra": str(group.iloc[0]["team"]),
            "Ruolo": next((str(v) for v in group.get("position_group", pd.Series(dtype=object)).dropna() if str(v).strip()), None),
            "Numero maglia": next((int(v) for v in group.get("shirt_number", pd.Series(dtype=object)).dropna() if str(v).strip()), None),
            "Partite registrate": int(len(group)),
            "Presenze": int(pd.to_numeric(group["appeared"], errors="coerce").fillna(0).clip(lower=0).sum()) if "appeared" in group.columns else int(len(group)),
            "Titolare": int(pd.to_numeric(group["started"], errors="coerce").fillna(0).clip(lower=0).sum()) if "started" in group.columns else None,
            "Subentrato": int(((pd.to_numeric(group["appeared"], errors="coerce").fillna(0) == 1) & (pd.to_numeric(group["started"], errors="coerce").fillna(0) == 0)).sum()) if {"appeared", "started"}.issubset(group.columns) else None,
            "Panchina non entrato": int(((pd.to_numeric(group["on_bench"], errors="coerce").fillna(0) == 1) & (pd.to_numeric(group["appeared"], errors="coerce").fillna(0) == 0)).sum()) if {"on_bench", "appeared"}.issubset(group.columns) else None,
        }
        for label, field in METRICS.items():
            if field not in group.columns:
                continue
            values = pd.to_numeric(group[field], errors="coerce").dropna()
            # Se il provider non ha pubblicato il dato, resta N/D e non diventa zero.
            item[label] = round(float(values.sum()), 1) if not values.empty else None
        minutes = item.get("Minuti")
        if minutes is not None:
            appearances = item["Presenze"]
            item["Minuti medi"] = round(float(minutes) / appearances, 1) if appearances else None
        for source_label, rate_label in (("Gol", "Gol/90"), ("Assist", "Assist/90")):
            metric, minutes = item.get(source_label), item.get("Minuti")
            item[rate_label] = round(float(metric) * 90 / float(minutes), 3) if metric is not None and minutes and float(minutes) > 0 else None
        output.append(item)
    result = pd.DataFrame(output)
    for col in columns:
        if col not in result.columns:
            result[col] = None
    return result[columns].sort_values(
        ["Gol", "Assist", "Minuti", "Giocatore"],
        ascending=[False, False, False, True],
        na_position="last",
    ).reset_index(drop=True)


def player_market_frame(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Restituisce esclusivamente stime empiriche già calcolate su almeno 5 gare."""
    columns = ["Giocatore", "Squadra", "Mercato", "Linea", "Media ultime partite",
               "Superata", "Campione", "Probabilità empirica %", "Minuti medi"]
    if not rows:
        return pd.DataFrame(columns=columns)
    frame = pd.DataFrame(rows)
    available = [column for column in columns if column in frame.columns]
    if not available:
        return pd.DataFrame(columns=columns)
    return frame[available].copy()

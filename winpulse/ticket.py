"""Calcoli puri per la schedina manuale WINPULSE."""
from __future__ import annotations
from math import prod
from typing import Any


def calculate_ticket(legs: list[dict[str, Any]], stake: float) -> dict[str, Any]:
    """Calcola una multipla solo da selezioni complete e quote inserite dall'utente."""
    if len(legs) < 2:
        raise ValueError("Seleziona almeno due eventi per una schedina multipla.")
    normalized = []
    for index, leg in enumerate(legs, start=1):
        event = str(leg.get("event") or "").strip()
        market = str(leg.get("market") or "").strip()
        selection = str(leg.get("selection") or "").strip()
        try:
            odds = float(str(leg.get("odds")).replace(",", "."))
        except (TypeError, ValueError):
            raise ValueError(f"Inserisci una quota valida per l'evento {index}.") from None
        if not event or not market or not selection:
            raise ValueError(f"Completa partita, mercato ed esito per l'evento {index}.")
        if odds <= 1 or odds > 1000:
            raise ValueError(f"La quota dell'evento {index} deve essere maggiore di 1 e non superiore a 1000.")
        normalized.append({**leg, "event": event, "market": market, "selection": selection, "odds": odds})
    try:
        stake_value = float(stake)
    except (TypeError, ValueError):
        raise ValueError("Inserisci una puntata valida.") from None
    if stake_value <= 0 or stake_value > 100000:
        raise ValueError("La puntata deve essere maggiore di zero e non superiore a 100.000.")
    total_odds = prod(leg["odds"] for leg in normalized)
    gross = stake_value * total_odds
    return {
        "legs": normalized,
        "events": len(normalized),
        "stake": round(stake_value, 2),
        "total_odds": round(total_odds, 4),
        "gross_return": round(gross, 2),
        "net_profit": round(gross - stake_value, 2),
    }

"""Selezione trasparente di eventi per la bolla WINPULSE."""
from __future__ import annotations

from datetime import datetime, date
from typing import Any

from advanced_prediction_engine import estimate_match_intelligence

# Mercati combinati con probabilità più stabili, senza usare quote inventate.
MARKET_CANDIDATES = ("1X", "X2", "12", "Over 1.5", "Under 3.5", "Goal", "No Goal")


def _date_key(value: Any) -> str:
    if value is None:
        return ""
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    return text[:10] if len(text) >= 10 else ""


def _explain(home: str, away: str, analysis: dict[str, Any], market: str) -> str:
    hp, ap = analysis.get("home_profile", {}), analysis.get("away_profile", {})
    def n(value: Any) -> str:
        return "N/D" if value is None else f"{float(value):.2f}"
    parts = [
        f"{home}: {hp.get('recent_count', 0)} partite casalinghe nel campione; "
        f"media gol fatti {n(hp.get('recent_gf'))}, subiti {n(hp.get('recent_ga'))}.",
        f"{away}: {ap.get('recent_count', 0)} partite in trasferta; "
        f"media gol fatti {n(ap.get('recent_gf'))}, subiti {n(ap.get('recent_ga'))}.",
        f"Forma punti ultime 5 gare disponibili: {hp.get('form_points_last5', 'N/D')} per {home}, "
        f"{ap.get('form_points_last5', 'N/D')} per {away}.",
        f"Il modello Poisson stima {analysis.get('lambda_home', 'N/D')} gol attesi per {home} "
        f"e {analysis.get('lambda_away', 'N/D')} per {away}.",
        f"Il mercato {market} è stato selezionato perché ha la probabilità più alta "
        f"fra i mercati combinati supportati che superano la soglia prudenziale.",
    ]
    return " ".join(parts)


def build_auto_candidates(competitions: list[dict[str, Any]], min_probability: float = 65.0) -> dict[str, Any]:
    """Esamina fixtures di più competizioni e restituisce suggerimenti solo con campione sufficiente."""
    candidates: list[dict[str, Any]] = []
    examined = 0
    unavailable = 0
    errors: list[str] = []
    for bundle in competitions:
        competition = str(bundle.get("competition") or "Competizione")
        fixtures = bundle.get("fixtures")
        results = bundle.get("results")
        table = bundle.get("table")
        if fixtures is None or results is None or table is None:
            errors.append(f"{competition}: archivio non disponibile")
            continue
        if getattr(fixtures, "empty", True):
            continue
        standings = {
            str(row.get("Squadra")): row
            for row in table.to_dict("records")
            if row.get("Squadra")
        } if not getattr(table, "empty", True) else {}
        played = []
        if not getattr(results, "empty", True):
            for row in results.to_dict("records"):
                hg, ag = row.get("ft_home"), row.get("ft_away")
                if hg is None or ag is None:
                    continue
                try:
                    if hg != hg or ag != ag:
                        continue
                    played.append({
                        "date": _date_key(row.get("date")),
                        "home": row.get("home"), "away": row.get("away"),
                        "home_goals": float(hg), "away_goals": float(ag),
                    })
                except (TypeError, ValueError):
                    continue
        for fixture in fixtures.to_dict("records"):
            home = str(fixture.get("home") or "").strip()
            away = str(fixture.get("away") or "").strip()
            if not home or not away:
                continue
            examined += 1
            analysis = estimate_match_intelligence(
                home, away, standings.get(home, {}), standings.get(away, {}), played
            )
            if not analysis.get("available"):
                unavailable += 1
                continue
            markets = analysis.get("markets") or {}
            options = [(m, float(markets[m])) for m in MARKET_CANDIDATES
                       if m in markets and float(markets[m]) >= min_probability]
            if not options:
                continue
            # Non si sceglie in base alla quota: è un ordinamento per probabilità statistica.
            market, probability = max(options, key=lambda item: item[1])
            date_key = _date_key(fixture.get("date"))
            time_label = str(fixture.get("time") or "").strip()
            event = f"{date_key} {time_label} · {home} - {away}".strip()
            candidates.append({
                "Competizione": competition, "Data": date_key, "Ora": time_label,
                "Partita": f"{home} - {away}", "Evento": event,
                "Mercato": market, "Probabilità modello %": round(probability, 1),
                "Quota equa teorica": round(100 / probability, 2) if probability else None,
                "Affidabilità campione": analysis.get("reliability", "N/D"),
                "Campione casa": analysis.get("home_profile", {}).get("recent_count", 0),
                "Campione trasferta": analysis.get("away_profile", {}).get("recent_count", 0),
                "Spiegazione": _explain(home, away, analysis, market),
                "Metodo": analysis.get("method", ""),
                "Limiti": analysis.get("limitations", []),
            })
    candidates.sort(key=lambda row: (
        row["Probabilità modello %"], row["Campione casa"] + row["Campione trasferta"]
    ), reverse=True)
    return {
        "candidates": candidates, "examined": examined,
        "unavailable": unavailable, "errors": errors,
        "threshold": float(min_probability),
    }


def build_suggested_ticket(candidates: list[dict[str, Any]], max_events: int = 3,
                           stake: float = 10.0) -> dict[str, Any]:
    """Costruisce automaticamente una multipla teorica da eventi distinti."""
    chosen: list[dict[str, Any]] = []
    used_fixtures: set[tuple[str, str, str]] = set()
    for item in candidates:
        fixture_key = (
            str(item.get("Competizione") or ""),
            str(item.get("Data") or ""),
            str(item.get("Partita") or ""),
        )
        if fixture_key in used_fixtures:
            continue
        used_fixtures.add(fixture_key)
        chosen.append(item)
        if len(chosen) >= max(1, int(max_events)):
            break
    if not chosen:
        return {"legs": [], "total_odds": None, "combined_probability": None,
                "gross_return": None, "net_profit": None, "stake": float(stake)}
    probabilities = [max(0.0, min(100.0, float(x["Probabilità modello %"]))) / 100
                     for x in chosen]
    fair_odds = [1.0 / p if p > 0 else None for p in probabilities]
    total_odds = 1.0
    for odd in fair_odds:
        if odd is None:
            total_odds = 0.0
            break
        total_odds *= odd
    combined = 1.0
    for probability in probabilities:
        combined *= probability
    stake_value = max(0.0, float(stake))
    return {
        "legs": [{**item, "Quota equa": round(odd, 2) if odd else None}
                 for item, odd in zip(chosen, fair_odds)],
        "total_odds": round(total_odds, 2),
        "combined_probability": round(combined * 100, 2),
        "gross_return": round(stake_value * total_odds, 2),
        "net_profit": round(stake_value * total_odds - stake_value, 2),
        "stake": stake_value,
        "method": "Prodotto delle probabilità dei singoli eventi; ipotesi di indipendenza statistica.",
    }

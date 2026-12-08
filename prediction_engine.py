"""Transparent, data-gated football probability estimates.

This module deliberately supports only markets that can be estimated from team
goal-for/goal-against data. It does not fabricate player, card, shot or half-time
statistics when those inputs are unavailable.
"""
from __future__ import annotations

from math import exp, factorial
from typing import Any, Dict, List, Optional


def _num(value: Any) -> float:
    try:
        return max(0.0, float(value or 0))
    except (TypeError, ValueError):
        return 0.0


def _poisson(lam: float, limit: int = 12) -> List[float]:
    lam = max(0.01, min(float(lam), 6.0))
    probs = [exp(-lam) * (lam ** k) / factorial(k) for k in range(limit + 1)]
    total = sum(probs)
    return [p / total for p in probs]


def estimate_match(home: Dict[str, Any], away: Dict[str, Any]) -> Dict[str, Any]:
    """Estimate full-time 1X2, totals and BTTS from actual season aggregates."""
    h_pg, a_pg = _num(home.get("PG")), _num(away.get("PG"))
    required = ("GF", "GS")
    if h_pg < 5 or a_pg < 5 or any(home.get(k) is None for k in required) or any(
        away.get(k) is None for k in required
    ):
        return {
            "available": False,
            "reason": "Dati stagionali insufficienti: servono almeno 5 partite e gol fatti/subiti per entrambe le squadre.",
        }

    h_attack, h_defence = _num(home["GF"]) / h_pg, _num(home["GS"]) / h_pg
    a_attack, a_defence = _num(away["GF"]) / a_pg, _num(away["GS"]) / a_pg

    # Blend each team's scoring rate with the opponent's goals-conceded rate.
    lambda_home = ((h_attack + a_defence) / 2.0) * 1.08
    lambda_away = ((a_attack + h_defence) / 2.0) / 1.08
    ph, pa = _poisson(lambda_home), _poisson(lambda_away)

    p1 = px = p2 = over15 = over25 = over35 = btts = 0.0
    for hg, hp in enumerate(ph):
        for ag, ap in enumerate(pa):
            p = hp * ap
            if hg > ag:
                p1 += p
            elif hg == ag:
                px += p
            else:
                p2 += p
            if hg + ag >= 2:
                over15 += p
            if hg + ag >= 3:
                over25 += p
            if hg + ag >= 4:
                over35 += p
            if hg > 0 and ag > 0:
                btts += p

    sample = min(h_pg, a_pg)
    reliability = "Bassa" if sample < 8 else "Media" if sample < 15 else "Migliore"
    return {
        "available": True,
        "lambda_home": round(lambda_home, 3),
        "lambda_away": round(lambda_away, 3),
        "expected_goals": round(lambda_home + lambda_away, 3),
        "1": round(p1 * 100, 1),
        "X": round(px * 100, 1),
        "2": round(p2 * 100, 1),
        "over_1_5": round(over15 * 100, 1),
        "over_2_5": round(over25 * 100, 1),
        "over_3_5": round(over35 * 100, 1),
        "under_2_5": round((1 - over25) * 100, 1),
        "under_3_5": round((1 - over35) * 100, 1),
        "dc_1x": round((p1 + px) * 100, 1),
        "dc_12": round((p1 + p2) * 100, 1),
        "dc_x2": round((px + p2) * 100, 1),
        "btts_yes": round(btts * 100, 1),
        "btts_no": round((1 - btts) * 100, 1),
        "sample_matches": int(sample),
        "reliability": reliability,
        "method": "Poisson indipendente su medie stagionali GF/GS, con correzione casa/trasferta.",
    }


def market_recommendation(market: str, home_name: str, away_name: str,
                          home: Dict[str, Any], away: Dict[str, Any]) -> Dict[str, Any]:
    result = estimate_match(home, away)
    if not result.get("available"):
        return {"supported": False, "reason": result.get("reason", "Dati non disponibili."),
                "pick": "N/D", "probability": None, "fair_odds": None, "model": result}

    key = market.strip().lower()
    choices = {
        "esito finale 1x2": [
            (result["1"], f"1 ({home_name})"), (result["X"], "X"),
            (result["2"], f"2 ({away_name})")
        ],
        "under/over": [
            (result["over_1_5"], "Over 1.5 gol"),
            (result["over_2_5"], "Over 2.5 gol"),
            (result["under_2_5"], "Under 2.5 gol"),
            (result["over_3_5"], "Over 3.5 gol")
        ],
        "goal/no goal": [
            (result["btts_yes"], "Goal (GG)"), (result["btts_no"], "No Goal (NG)")
        ],
        "doppia chance (1x, 12, x2)": [
            (result["1"] + result["X"], "1X"),
            (result["1"] + result["2"], "12"),
            (result["X"] + result["2"], "X2")
        ],
    }
    options = choices.get(key)
    if not options:
        return {"supported": False,
                "reason": "Questo mercato richiede dati specifici non ancora verificati (es. tiri, cartellini, giocatori o tempi).",
                "pick": "N/D", "probability": None, "fair_odds": None, "model": result}

    probability, pick = max(options, key=lambda x: x[0])
    return {
        "supported": True, "pick": pick, "probability": round(probability, 1),
        "fair_odds": round(100.0 / probability, 2) if probability > 0 else None,
        "reason": result["method"], "model": result,
    }


def shortlist_matches(matches: List[Dict[str, Any]], min_probability: float = 65.0,
                      limit: int = 4) -> List[Dict[str, Any]]:
    """Rank supported, non-duplicate full-time markets across supplied fixtures."""
    candidates: List[Dict[str, Any]] = []
    for match in matches:
        home, away = match.get("home_stats") or {}, match.get("away_stats") or {}
        hn, an = str(match.get("home_name") or ""), str(match.get("away_name") or "")
        if not hn or not an:
            continue
        model = estimate_match(home, away)
        if not model.get("available"):
            continue
        markets = [
            ("Over/Under", "over_1_5", "Over 1.5 gol"),
            ("Over/Under", "under_3_5", "Under 3.5 gol"),
            ("Over/Under", "under_2_5", "Under 2.5 gol"),
            ("Doppia Chance", "dc_1x", "1X"),
            ("Doppia Chance", "dc_x2", "X2"),
            ("Goal/No Goal", "btts_no", "No Goal (NG)"),
            ("Goal/No Goal", "btts_yes", "Goal (GG)"),
        ]
        for market, field, pick in markets:
            probability = model[field]
            if probability >= min_probability:
                candidates.append({
                    "match": f"{hn} - {an}", "market": market, "pick": pick,
                    "probability": probability, "fair_odds": round(100 / probability, 2),
                    "reliability": model["reliability"],
                    "sample_matches": model["sample_matches"],
                    "expected_goals": model["expected_goals"],
                })
    candidates.sort(key=lambda x: (x["probability"], x["sample_matches"]), reverse=True)
    selected: List[Dict[str, Any]] = []
    used_matches = set()
    for candidate in candidates:
        if candidate["match"] in used_matches:
            continue
        selected.append(candidate)
        used_matches.add(candidate["match"])
        if len(selected) >= limit:
            break
    return selected

"""Mercati partita basati su statistiche squadra realmente pubblicate da 11footy."""
from __future__ import annotations
from math import exp, factorial
from typing import Any


def _poisson_over(lam: float, line: float) -> float:
    # Per linee x.5, P(X > x.5) equivale a P(X >= floor(x.5)+1).
    cutoff = int(line) + 1
    cdf = sum(exp(-lam) * lam ** k / factorial(k) for k in range(cutoff))
    return max(0.0, min(1.0, 1.0 - cdf))


def _values(rows: list[dict[str, Any]], team: str, venue: str, field: str, own: bool) -> list[float]:
    out = []
    for row in rows:
        is_home = str(row.get("home_team") or "").casefold() == team.casefold()
        is_away = str(row.get("away_team") or "").casefold() == team.casefold()
        if venue == "home" and not is_home:
            continue
        if venue == "away" and not is_away:
            continue
        if not (is_home or is_away):
            continue
        side = "home" if is_home else "away"
        key = f"{side}_{field}" if own else f"{'away' if is_home else 'home'}_{field}"
        try:
            value = float(row.get(key))
            if value >= 0:
                out.append(value)
        except (TypeError, ValueError):
            continue
    return out[-10:]


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def analyze_match_team_markets(home: str, away: str, rows: list[dict[str, Any]],
                               minimum_sample: int = 5) -> dict[str, Any]:
    """Stima corner/tiri/cartellini con medie casa-trasferta e Poisson; no dati inventati."""
    metric_labels = {
        "corners": ("Calci d'angolo", [7.5, 8.5, 9.5, 10.5, 11.5]),
        "shots": ("Tiri totali", [17.5, 19.5, 21.5, 23.5, 25.5]),
        "shots_on_target": ("Tiri in porta", [5.5, 6.5, 7.5, 8.5, 9.5]),
        "yellow_cards": ("Ammonizioni", [2.5, 3.5, 4.5, 5.5]),
        "fouls": ("Falli", [19.5, 21.5, 23.5, 25.5, 27.5]),
        "shots_off_target": ("Tiri fuori", [7.5, 9.5, 11.5, 13.5]),
        "offsides": ("Fuorigioco", [1.5, 2.5, 3.5, 4.5]),
        "red_cards": ("Espulsioni", [0.5, 1.5]),
        "tackles": ("Contrasti", [25.5, 30.5, 35.5, 40.5]),
        "interceptions": ("Intercetti", [7.5, 9.5, 11.5, 13.5]),
        "saves": ("Parate", [5.5, 6.5, 7.5, 8.5]),
        "clearances": ("Respinte difensive", [20.5, 25.5, 30.5, 35.5]),
        "blocked_shots": ("Tiri respinti", [1.5, 2.5, 3.5, 4.5]),
    }
    output: list[dict[str, Any]] = []
    availability: dict[str, Any] = {}
    for field, (label, lines) in metric_labels.items():
        h_for = _values(rows, home, "home", field, True)
        h_against = _values(rows, home, "home", field, False)
        a_for = _values(rows, away, "away", field, True)
        a_against = _values(rows, away, "away", field, False)
        counts = [len(h_for), len(h_against), len(a_for), len(a_against)]
        if min(counts) < minimum_sample:
            availability[label] = {
                "available": False, "samples": counts,
                "reason": f"Dati insufficienti: campione richiesto {minimum_sample} per ciascuna media casa/trasferta.",
            }
            continue
        expected_home = (_mean(h_for) + _mean(a_against)) / 2
        expected_away = (_mean(a_for) + _mean(h_against)) / 2
        expected_total = expected_home + expected_away
        availability[label] = {
            "available": True, "samples": counts,
            "home_for_avg": round(_mean(h_for), 2),
            "away_conceded_avg": round(_mean(a_against), 2),
            "away_for_avg": round(_mean(a_for), 2),
            "home_conceded_avg": round(_mean(h_against), 2),
            "expected_home": round(expected_home, 2),
            "expected_away": round(expected_away, 2),
            "expected_total": round(expected_total, 2),
        }
        for line in lines:
            p_over = _poisson_over(expected_total, line)
            rationale = (
                f"{home}: media casa { _mean(h_for):.2f} a favore e { _mean(h_against):.2f} concessi; "
                f"{away}: media trasferta { _mean(a_for):.2f} a favore e { _mean(a_against):.2f} concessi. "
                f"Totale atteso stimato {expected_total:.2f}."
            )
            for side, probability in (("Over", p_over), ("Under", 1.0-p_over)):
                output.append({
                    "Mercato": f"{label} {side} {line}",
                    "Previsione": f"Media attesa {expected_total:.2f}",
                    "Probabilità %": round(probability * 100, 1),
                    "Campione": f"{counts[0]}/{counts[1]}/{counts[2]}/{counts[3]}",
                    "Motivazione": rationale,
                })
        for team, expected, side_counts in (
            (home, expected_home, (len(h_for), len(a_against))),
            (away, expected_away, (len(a_for), len(h_against))),
        ):
            for line in lines[:3]:
                p_over = _poisson_over(expected, line)
                for side, probability in (("Over", p_over), ("Under", 1.0-p_over)):
                    output.append({
                        "Mercato": f"{team} {label} {side} {line}",
                        "Previsione": f"Media attesa {expected:.2f}",
                        "Probabilità %": round(probability * 100, 1),
                        "Campione": f"{side_counts[0]}/{side_counts[1]}",
                        "Motivazione": f"Stima {team} basata sulla media della squadra nella propria sede e sui dati concessi dall'avversaria.",
                    })
    output.sort(key=lambda x: x["Probabilità %"], reverse=True)
    return {"markets": output, "availability": availability,
            "method": "Medie delle ultime 10 partite pertinenti casa/trasferta e distribuzione di Poisson. Percentuali modellistiche, non garanzie."}

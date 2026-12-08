"""Conservative odds helpers for soccer double-chance estimates.

The Odds API's standard soccer h2h market supplies 1X2 prices, not a bookmaker
price for double chance. This module removes the 1X2 overround and derives
transparent *fair/theoretical* double-chance prices. They must never be shown
as bookmaker-quoted odds.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List
import itertools


def _norm(value: Any) -> str:
    import re
    import unicodedata
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def odds_api_double_chance_candidates(
    events: List[Dict[str, Any]], start_date: str = "", after_time: str = ""
) -> List[Dict[str, Any]]:
    """Convert complete bookmaker h2h prices into margin-free DC fair prices."""
    candidates: List[Dict[str, Any]] = []
    for event in events or []:
        if not isinstance(event, dict):
            continue
        home = str(event.get("home_team") or "").strip()
        away = str(event.get("away_team") or "").strip()
        commence = str(event.get("commence_time") or "")
        event_date = commence[:10]
        if not home or not away or not event_date:
            continue
        if start_date and event_date < start_date:
            continue
        if after_time and commence:
            try:
                from datetime import datetime
                kickoff = datetime.fromisoformat(commence.replace("Z", "+00:00"))
                cutoff = datetime.fromisoformat(after_time.replace("Z", "+00:00"))
                if kickoff <= cutoff:
                    continue
            except ValueError:
                continue
        home_key, away_key = _norm(home), _norm(away)
        match_name = f"{home} vs {away}"
        for bookmaker in event.get("bookmakers") or []:
            book_name = str(bookmaker.get("title") or bookmaker.get("key") or "Bookmaker").strip()
            for market in bookmaker.get("markets") or []:
                if str(market.get("key") or "").lower() != "h2h":
                    continue
                prices: Dict[str, float] = {}
                for outcome in market.get("outcomes") or []:
                    name = str(outcome.get("name") or "").strip()
                    try:
                        price = float(outcome.get("price"))
                    except (TypeError, ValueError):
                        continue
                    if price <= 1.0:
                        continue
                    name_key = _norm(name)
                    if name_key == home_key:
                        prices["1"] = price
                    elif name_key == away_key:
                        prices["2"] = price
                    elif name_key in {"draw", "tie", "pareggio"}:
                        prices["X"] = price
                if set(prices) != {"1", "X", "2"}:
                    continue
                raw = {key: 1.0 / prices[key] for key in ("1", "X", "2")}
                total = sum(raw.values())
                if total <= 0:
                    continue
                probs = {key: value / total for key, value in raw.items()}
                dc = {
                    "1X": probs["1"] + probs["X"],
                    "12": probs["1"] + probs["2"],
                    "X2": probs["X"] + probs["2"],
                }
                for selection, probability in dc.items():
                    if probability <= 0:
                        continue
                    candidates.append({
                        "Data": event_date,
                        "Partita": match_name,
                        "Bookmaker": f"Quota equa stimata da {book_name}",
                        "Mercato": "Doppia Chance (derivata dal mercato 1X2)",
                        "Categoria": "Doppia Chance — quota equa teorica",
                        "Selezione": selection,
                        "Quota": round(1.0 / probability, 2),
                        "Probabilità implicita stimata %": round(probability * 100.0, 2),
                    })
    return candidates


def build_double_chance_accumulator(
    candidates: List[Dict[str, Any]], stake: float, max_legs: int = 4
) -> Dict[str, Any] | None:
    """Build up to four same-source DC legs and calculate theoretical returns."""
    if stake <= 0 or not candidates:
        return None
    by_source: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    for row in candidates:
        source = str(row.get("Bookmaker") or "")
        match = str(row.get("Partita") or "")
        try:
            probability = float(row.get("Probabilità implicita stimata %"))
            odd = float(row.get("Quota"))
        except (TypeError, ValueError):
            continue
        if not source or not match or not (0 < probability <= 100) or odd <= 1:
            continue
        current = by_source[source].get(match)
        if current is None or probability > float(current["Probabilità implicita stimata %"]):
            by_source[source][match] = row
    if not by_source:
        return None

    options = []
    for source, match_rows in by_source.items():
        legs = sorted(match_rows.values(), key=lambda row: (str(row.get("Data") or ""), str(row.get("Partita") or "")))[:max_legs]
        if not legs:
            continue
        combined_odds = 1.0
        combined_probability = 1.0
        for leg in legs:
            combined_odds *= float(leg["Quota"])
            combined_probability *= float(leg["Probabilità implicita stimata %"]) / 100.0
        displayed_odds = round(combined_odds, 2)
        options.append({
            "Bookmaker": source,
            "Selezioni": legs,
            "Numero partite": len(legs),
            "Quota complessiva equa": displayed_odds,
            "Probabilità indicativa %": round(combined_probability * 100.0, 2),
            "Puntata": round(float(stake), 2),
            "Ritorno lordo teorico": round(float(stake) * displayed_odds, 2),
            "Profitto netto teorico": round(float(stake) * (displayed_odds - 1.0), 2),
        })
    if not options:
        return None
    options.sort(key=lambda item: (item["Numero partite"], item["Probabilità indicativa %"]), reverse=True)
    return options[0]


def odds_api_match_outcome_candidates(events: List[Dict[str, Any]], start_date: str = "", after_time: str = "") -> List[Dict[str, Any]]:
    """Restituisce esiti 1X2 con quote reali del bookmaker, senza inventare prezzi."""
    from datetime import datetime
    rows: List[Dict[str, Any]] = []
    for event in events or []:
        if not isinstance(event, dict):
            continue
        home = str(event.get("home_team") or "").strip()
        away = str(event.get("away_team") or "").strip()
        commence = str(event.get("commence_time") or "")
        event_date = commence[:10]
        if not home or not away or not event_date or (start_date and event_date < start_date):
            continue
        if after_time:
            try:
                kickoff = datetime.fromisoformat(commence.replace("Z", "+00:00"))
                cutoff = datetime.fromisoformat(after_time.replace("Z", "+00:00"))
                if kickoff <= cutoff:
                    continue
            except ValueError:
                continue
        home_key, away_key = _norm(home), _norm(away)
        for bookmaker in event.get("bookmakers") or []:
            book = str(bookmaker.get("title") or bookmaker.get("key") or "").strip()
            for market in bookmaker.get("markets") or []:
                if str(market.get("key") or "").lower() != "h2h":
                    continue
                found: Dict[str, float] = {}
                for outcome in market.get("outcomes") or []:
                    name = str(outcome.get("name") or "").strip()
                    try:
                        price = float(outcome.get("price"))
                    except (TypeError, ValueError):
                        continue
                    if price <= 1.0:
                        continue
                    key = _norm(name)
                    if key == home_key:
                        found["1"] = price
                    elif key == away_key:
                        found["2"] = price
                    elif key in {"draw", "tie", "pareggio"}:
                        found["X"] = price
                if set(found) != {"1", "X", "2"}:
                    continue
                implied = {key: 1.0 / value for key, value in found.items()}
                total = sum(implied.values())
                match = f"{home} vs {away}"
                for key, label in (("1", f"1 — {home}"), ("X", "X — Pareggio"), ("2", f"2 — {away}")):
                    rows.append({
                        "ID partita": f"{event_date}|{home}|{away}", "Data": event_date,
                        "Partita": match, "Bookmaker": book, "Mercato": "Esito finale 1X2",
                        "Selezione": label, "Quota": round(found[key], 2),
                        "Probabilità implicita stimata %": round(implied[key] / total * 100.0, 2),
                    })
    return rows


def calculate_manual_accumulator(legs: List[Dict[str, Any]], stake: float) -> Dict[str, Any] | None:
    """Calcola la multipla scelta dall'utente, con una selezione per partita e bookmaker unico."""
    if not legs or stake <= 0:
        return None
    ids = [str(row.get("ID partita") or "") for row in legs]
    books = {str(row.get("Bookmaker") or "") for row in legs}
    if any(not value for value in ids) or len(set(ids)) != len(ids) or len(books) != 1:
        return None
    total_odd = 1.0
    probability = 1.0
    for leg in legs:
        try:
            odd = float(leg.get("Quota"))
            prob = float(leg.get("Probabilità implicita stimata %")) / 100.0
        except (TypeError, ValueError):
            return None
        if odd <= 1.0 or not (0 < prob <= 1):
            return None
        total_odd *= odd
        probability *= prob
    return {
        "Bookmaker": next(iter(books)), "Numero eventi": len(legs),
        "Quota complessiva": round(total_odd, 2), "Puntata": round(float(stake), 2),
        "Vincita lorda potenziale": round(float(stake) * total_odd, 2),
        "Profitto netto potenziale": round(float(stake) * (total_odd - 1.0), 2),
        "Probabilità indicativa %": round(probability * 100.0, 2),
    }

# Public API: keep these names importable by all WINPULSE entrypoints.
__all__ = [
    "odds_api_double_chance_candidates",
    "build_double_chance_accumulator",
    "odds_api_match_outcome_candidates",
    "calculate_manual_accumulator",
]

def odds_api_ai_candidates(events: List[Dict[str, Any]], league_name: str = "") -> List[Dict[str, Any]]:
    """Extract only real h2h and totals selections returned by The Odds API."""
    rows: List[Dict[str, Any]] = []
    from datetime import datetime, timezone
    for event in events or []:
        if not isinstance(event, dict):
            continue
        home, away = str(event.get("home_team") or "").strip(), str(event.get("away_team") or "").strip()
        commence = str(event.get("commence_time") or "")
        if not home or not away or not commence:
            continue
        try:
            if datetime.fromisoformat(commence.replace("Z", "+00:00")) <= datetime.now(timezone.utc):
                continue
        except ValueError:
            continue
        for bookmaker in event.get("bookmakers") or []:
            book = str(bookmaker.get("title") or bookmaker.get("key") or "").strip()
            for market in bookmaker.get("markets") or []:
                key = str(market.get("key") or "").lower()
                groups: Dict[str, List[Dict[str, Any]]] = {}
                if key == "h2h":
                    group = []
                    for outcome in market.get("outcomes") or []:
                        name = str(outcome.get("name") or "").strip()
                        try:
                            odd = float(outcome.get("price"))
                        except (TypeError, ValueError):
                            continue
                        if name and odd > 1.01:
                            group.append({"name": name, "odd": odd})
                    if len(group) >= 2:
                        groups["Esito finale 1X2"] = group
                elif key == "totals":
                    for outcome in market.get("outcomes") or []:
                        name = str(outcome.get("name") or "").strip()
                        try:
                            odd, line = float(outcome.get("price")), float(outcome.get("point"))
                        except (TypeError, ValueError):
                            continue
                        if odd > 1.01 and name.lower() in {"over", "under"}:
                            groups.setdefault(f"Totale gol {line:g}", []).append({"name": f"{name} {line:g}", "odd": odd})
                else:
                    continue
                for market_label, group in groups.items():
                    if len(group) < 2:
                        continue
                    inverse = [1.0 / item["odd"] for item in group]
                    total = sum(inverse)
                    if total <= 0:
                        continue
                    for item, raw_prob in zip(group, inverse):
                        rows.append({
                            "Data": commence[:10], "Partita": f"{home} vs {away}",
                            "Campionato": league_name or str(event.get("sport_title") or event.get("sport_key") or "Competizione"),
                            "Bookmaker": book, "Mercato": market_label, "Selezione": item["name"],
                            "Quota": round(item["odd"], 2),
                            "Probabilità implicita stimata %": round(raw_prob / total * 100.0, 2),
                        })
    return rows


def generate_targeted_accumulator(
    candidates: List[Dict[str, Any]], stake: float, target_amount: float,
    target_type: str = "Profitto netto", risk_mode: str = "Bilanciata", max_legs: int = 4,
) -> Dict[str, Any] | None:
    """Find a same-bookmaker combo meeting the requested gross or net target."""
    if stake <= 0 or target_amount <= 0 or not candidates:
        return None
    target_odds = target_amount / stake if target_type == "Vincita lorda" else (stake + target_amount) / stake
    by_book: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
    for row in candidates:
        book, match = str(row.get("Bookmaker") or "").strip(), str(row.get("Partita") or "").strip()
        try:
            odd, prob = float(row.get("Quota")), float(row.get("Probabilità implicita stimata %"))
        except (TypeError, ValueError):
            continue
        if book and match and odd > 1.01 and 0 < prob < 100:
            by_book.setdefault(book, {}).setdefault(match, []).append(row)
    options = []
    for book, match_map in by_book.items():
        match_items = [(match, sorted(items, key=lambda row: float(row.get("Probabilità implicita stimata %", 0)), reverse=True)[:5]) for match, items in list(match_map.items())[:10]]
        for count in range(1, min(max_legs, len(match_items)) + 1):
            for selected_matches in itertools.combinations(match_items, count):
                for picks in itertools.product(*(items for _, items in selected_matches)):
                    combined_odds = 1.0
                    probability = 1.0
                    for leg in picks:
                        combined_odds *= float(leg["Quota"])
                        probability *= float(leg["Probabilità implicita stimata %"]) / 100.0
                    if combined_odds < target_odds:
                        continue
                    gross = round(stake * combined_odds, 2)
                    options.append({
                        "Bookmaker": book, "Selezioni": list(picks), "Numero eventi": len(picks),
                        "Quota complessiva": round(combined_odds, 2), "Puntata": round(stake, 2),
                        "Vincita lorda potenziale": gross, "Profitto netto potenziale": round(gross - stake, 2),
                        "Probabilità indicativa %": round(probability * 100.0, 3),
                        "_excess": combined_odds - target_odds,
                    })
    if not options:
        return None
    if risk_mode == "Ambiziosa":
        options.sort(key=lambda item: (item["Numero eventi"], -item["Quota complessiva"], -item["Probabilità indicativa %"]))
    else:
        options.sort(key=lambda item: (-item["Probabilità indicativa %"], item["_excess"], item["Numero eventi"]))
    best = options[0]
    best.pop("_excess", None)
    return best

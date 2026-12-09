"""WINPULSE match intelligence: recent form + season aggregates + bookmaker value.

Only uses completed match scores and standings actually supplied by the app.
Missing injury/line-up/player markets are explicitly reported as unavailable.
"""
from __future__ import annotations

from math import exp, factorial
from typing import Any


def _number(value: Any) -> float | None:
    try:
        n = float(value)
        return n if n >= 0 else None
    except (TypeError, ValueError):
        return None


def _poisson(lam: float, limit: int = 10) -> list[float]:
    lam = max(0.05, min(float(lam), 5.5))
    values = [exp(-lam) * lam ** k / factorial(k) for k in range(limit + 1)]
    total = sum(values)
    return [v / total for v in values]


def _team_history(matches: list[dict[str, Any]], team: str, venue: str, limit: int = 10) -> list[dict[str, Any]]:
    key = str(team or "").casefold().strip()
    rows = []
    seen_fixtures = set()
    for row in matches or []:
        home = str(row.get("home") or "").casefold().strip()
        away = str(row.get("away") or "").casefold().strip()
        fixture_key = (str(row.get("date") or ""), home, away)
        if fixture_key in seen_fixtures:
            continue
        seen_fixtures.add(fixture_key)
        if venue == "home" and home != key:
            continue
        if venue == "away" and away != key:
            continue
        if venue == "all" and key not in (home, away):
            continue
        if home != key and away != key:
            continue
        hg, ag = _number(row.get("home_goals")), _number(row.get("away_goals"))
        if hg is None or ag is None:
            continue
        own, conceded = (hg, ag) if home == key else (ag, hg)
        rows.append({"date": str(row.get("date") or ""), "gf": own, "ga": conceded})
    rows.sort(key=lambda x: x["date"], reverse=True)
    return rows[:limit]


def _weighted_average(values: list[float]) -> float | None:
    if not values:
        return None
    weights = [0.88 ** i for i in range(len(values))]
    return sum(v * w for v, w in zip(values, weights)) / sum(weights)


def build_team_profile(team: str, venue: str, matches: list[dict[str, Any]], standings: dict[str, Any]) -> dict[str, Any]:
    recent = _team_history(matches, team, venue, 10)
    all_rows = _team_history(matches, team, "all", 20)
    gf_recent = _weighted_average([r["gf"] for r in recent])
    ga_recent = _weighted_average([r["ga"] for r in recent])
    gf_season = _number(standings.get("GF"))
    ga_season = _number(standings.get("GS"))
    played = _number(standings.get("PG"))
    season_gf = gf_season / played if gf_season is not None and played and played > 0 else None
    season_ga = ga_season / played if ga_season is not None and played and played > 0 else None
    # Prefer the venue-specific recent sample, but blend it with season baseline.
    venue_recent = recent if venue in {"home", "away"} else all_rows
    venue_gf = _weighted_average([r["gf"] for r in venue_recent])
    venue_ga = _weighted_average([r["ga"] for r in venue_recent])
    attack = (0.55 * venue_gf + 0.45 * season_gf) if venue_gf is not None and season_gf is not None else (venue_gf if venue_gf is not None else season_gf)
    defence = (0.55 * venue_ga + 0.45 * season_ga) if venue_ga is not None and season_ga is not None else (venue_ga if venue_ga is not None else season_ga)
    form_points = sum(3 if r["gf"] > r["ga"] else 1 if r["gf"] == r["ga"] else 0 for r in all_rows[:5])
    return {
        "attack": attack, "defence": defence, "recent_count": len(recent),
        "all_count": len(all_rows), "form_points_last5": form_points,
        "recent_gf": gf_recent, "recent_ga": ga_recent,
        "season_gf": season_gf, "season_ga": season_ga,
        "form": str(standings.get("Forma") or "N/D"),
    }


def estimate_match_intelligence(home: str, away: str, home_standings: dict[str, Any],
                                away_standings: dict[str, Any], played_matches: list[dict[str, Any]]) -> dict[str, Any]:
    hp = build_team_profile(home, "home", played_matches, home_standings or {})
    ap = build_team_profile(away, "away", played_matches, away_standings or {})
    # Fallback to season rates when venue-specific form is unavailable.
    if hp["attack"] is None or hp["defence"] is None or ap["attack"] is None or ap["defence"] is None:
        return {"available": False, "reason": "Storico recente o medie stagionali insufficienti per una o entrambe le squadre.", "home_profile": hp, "away_profile": ap}
    league_home = (hp["attack"] + ap["defence"]) / 2
    league_away = (ap["attack"] + hp["defence"]) / 2
    # Small home-field adjustment, capped to avoid dominating the source data.
    lh = max(0.15, min(4.5, league_home * 1.07))
    la = max(0.15, min(4.5, league_away / 1.07))
    ph, pa = _poisson(lh), _poisson(la)
    p1 = px = p2 = over15 = over25 = over35 = under15 = under25 = under35 = gg = 0.0
    for hg, hprob in enumerate(ph):
        for ag, aprob in enumerate(pa):
            p = hprob * aprob
            if hg > ag: p1 += p
            elif hg == ag: px += p
            else: p2 += p
            total = hg + ag
            if total >= 2: over15 += p
            if total >= 3: over25 += p
            if total >= 4: over35 += p
            if total < 2: under15 += p
            if total < 3: under25 += p
            if total < 4: under35 += p
            if hg > 0 and ag > 0: gg += p
    sample = min(hp["recent_count"], ap["recent_count"])
    # Il modello non deve mostrare percentuali se manca un campione minimo
    # specifico per il rendimento casa della squadra di casa e trasferta
    # della squadra ospite. Le medie stagionali da sole non sostituiscono
    # questo requisito.
    if sample < 5:
        return {
            "available": False,
            "reason": (
                "Campione insufficiente: servono almeno 5 partite concluse "
                "in casa per la squadra ospitante e 5 in trasferta per quella ospite. "
                f"Campione verificato: {hp['recent_count']} / {ap['recent_count']}."
            ),
            "home_profile": hp, "away_profile": ap,
            "sample_matches": sample, "reliability": "Insufficiente",
        }
    reliability = "Media" if sample < 8 else "Buona"
    markets = {
        "1": p1, "X": px, "2": p2, "1X": p1 + px, "12": p1 + p2, "X2": px + p2,
        "Over 1.5": over15, "Under 1.5": under15,
        "Over 2.5": over25, "Under 2.5": under25,
        "Over 3.5": over35, "Under 3.5": under35,
        "Goal": gg, "No Goal": 1 - gg,
    }
    # Mercati gol squadra: probabilità calcolate dalle distribuzioni Poisson
    # specifiche di casa e trasferta, senza usare quote o valori inventati.
    for team_name, distribution in ((home, ph), (away, pa)):
        for line in (0.5, 1.5, 2.5):
            threshold = int(line) + 1
            over_team = sum(distribution[threshold:])
            markets[f"{team_name} Over {line} gol"] = over_team
            markets[f"{team_name} Under {line} gol"] = 1.0 - over_team
    return {
        "available": True, "home": home, "away": away,
        "lambda_home": round(lh, 3), "lambda_away": round(la, 3),
        "expected_goals": round(lh + la, 3),
        "markets": {k: round(v * 100, 2) for k, v in markets.items()},
        "home_profile": hp, "away_profile": ap,
        "sample_matches": sample, "reliability": reliability,
        "method": "Poisson con medie stagionali e ultime 10 partite ponderate, rendimento casa/trasferta.",
        "limitations": ["Infortuni e squalifiche non sono inclusi se la fonte non li fornisce.",
                        "Le formazioni ufficiali non sono state verificate dal modello.",
                        "Non vengono stimati mercati giocatore, corner o cartellini senza dati specifici."],
    }


def compare_bookmaker_prices(model: dict[str, Any], odds_event: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not model.get("available") or not isinstance(odds_event, dict):
        return []
    home, away = str(model.get("home") or ""), str(model.get("away") or "")
    probabilities = model.get("markets") or {}
    candidates = []
    for book in odds_event.get("bookmakers") or []:
        book_name = str(book.get("title") or book.get("key") or "Bookmaker")
        for market in book.get("markets") or []:
            key = str(market.get("key") or "").lower()
            outcomes = market.get("outcomes") or []
            raw = []
            for item in outcomes:
                name = str(item.get("name") or "").strip()
                try: price = float(item.get("price"))
                except (TypeError, ValueError): continue
                if price <= 1.01: continue
                prob_key = None
                if key in {"h2h", "h2h_3_way"}:
                    if name.casefold() == home.casefold(): prob_key = "1"
                    elif name.casefold() == away.casefold(): prob_key = "2"
                    elif name.casefold() in {"draw", "tie", "pareggio"}: prob_key = "X"
                elif key in {"totals", "alternate_totals"}:
                    side = name.casefold()
                    point = item.get("point")
                    if point is not None:
                        try: line = float(point)
                        except (TypeError, ValueError): line = -1
                        if line == 2.5 and side in {"over", "under"}: prob_key = "Over 2.5" if side == "over" else "Under 2.5"
                        if line == 3.5 and side in {"over", "under"}: prob_key = "Over 3.5" if side == "over" else "Under 3.5"
                        if line == 1.5 and side in {"over", "under"}: prob_key = "Over 1.5" if side == "over" else "Under 1.5"
                if prob_key and prob_key in probabilities:
                    raw.append((name, price, prob_key, float(probabilities[prob_key])))
            # normalize bookmaker implied probabilities within each complete market to remove overround
            total_implied = sum(1 / x[1] for x in raw)
            for name, price, prob_key, model_pct in raw:
                if total_implied <= 0: continue
                market_implied = (1 / price) / total_implied
                model_prob = model_pct / 100
                edge = model_prob - market_implied
                value = model_prob * price - 1
                candidates.append({
                    "Bookmaker": book_name, "Mercato": market.get("key"),
                    "Selezione": name, "Quota bookmaker": round(price, 2),
                    "Probabilità modello %": round(model_pct, 1),
                    "Probabilità quota depurata %": round(market_implied * 100, 1),
                    "Differenza probabilità pp": round(edge * 100, 1),
                    "Valore atteso teorico %": round(value * 100, 1),
                    "Quota equa modello": round(1 / model_prob, 2) if model_prob > 0 else None,
                    "Campione": model.get("sample_matches"),
                    "Affidabilità": model.get("reliability"),
                })
    candidates.sort(key=lambda x: (x["Valore atteso teorico %"], x["Differenza probabilità pp"], x["Campione"] or 0), reverse=True)
    return candidates

#!/usr/bin/env python3
"""Statistiche complete di campionati e squadre per la pagina "Numeri" di WINPULSE.

Legge l'archivio partite PitchAPI (site/data/pitchapi/matches) e i cartellini
(site/data/pitchapi/discipline.json) e scrive site/data/pitchapi/stats-hub.json:
per ogni campionato le medie e le percentuali dei mercati principali, per ogni
squadra totale / casa / trasferta / ultime 5 con gol, xG, tiri, corner, falli,
cartellini, possesso stimato e percentuali Over, GG, porta inviolata.
Viene rifatto in automatico dopo ogni aggiornamento dell'archivio.
"""
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pitchapi_season_players import MATCH_DIR, PITCH, match_status_finished, metric_values, resolve_comp  # noqa: E402

OUT = PITCH / "stats-hub.json"
DISCIPLINE = PITCH / "discipline.json"

# metrica PitchAPI -> chiave corta nel file
METRICS = {"xG": "xg", "Tiri": "sh", "Tiri in porta": "sot", "Calci d'angolo": "co", "Falli commessi": "fo",
           "Fuorigioco": "off", "Passaggi completati": "pc", "Passaggi tentati": "pa", "Grandi occasioni create": "bc",
           "Parate": "sv", "Dribbling riusciti": "dr", "Palle recuperate": "rec"}


def load_cards():
    try:
        data = json.loads(DISCIPLINE.read_text(encoding="utf-8")).get("matches") or {}
    except (OSError, ValueError):
        return {}
    out = {}
    for mid, row in data.items():
        per = defaultdict(lambda: [0, 0])
        for ev in row.get("k") or []:
            if len(ev) >= 4:
                per[ev[3]][0 if ev[1] == "Y" else 1] += 1
        out[mid] = per
    return out


def team_match_rows():
    cards = load_cards()
    rows = []
    for path in sorted(MATCH_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        match = data.get("match") or {}
        lg = data.get("competition") or match.get("_league") or {}
        comp = resolve_comp(lg.get("name"), lg.get("country_code"))
        if not comp or not match_status_finished(match.get("status")):
            continue
        sh, sa = match.get("score_home"), match.get("score_away")
        if not isinstance(sh, int) or not isinstance(sa, int):
            continue
        home, away = match.get("home_team") or {}, match.get("away_team") or {}
        totals = {home.get("id"): defaultdict(float), away.get("id"): defaultdict(float)}
        has_stats = bool(data.get("playerStats"))
        for player in data.get("playerStats") or []:
            team = totals.get(player.get("team_id"))
            if team is None:
                continue
            values = metric_values(player)
            for name, key in METRICS.items():
                team[key] += values.get(name, 0.0) or 0.0
        mid = match.get("id") or data.get("matchId")
        mc = cards.get(mid)
        rows.append({
            "comp": comp, "date": match.get("date") or data.get("matchDate") or "",
            "home": home, "away": away, "gh": sh, "ga": sa,
            "st": {home.get("id"): dict(totals[home.get("id")]), away.get("id"): dict(totals[away.get("id")])} if has_stats else None,
            "cards": {tid: list(mc[tid]) for tid in (home.get("id"), away.get("id"))} if mc is not None else None,
        })
    rows.sort(key=lambda r: r["date"])
    return rows


def r1(x, n=2):
    return round(x, n)


def pct(a, b):
    return round(100 * a / b) if b else None


def summarise(games):
    """games: lista di partite viste da una squadra (gf, gs, propri numeri, numeri avversari, cartellini)."""
    n = len(games)
    if not n:
        return None
    gf = sum(g["gf"] for g in games)
    gs = sum(g["gs"] for g in games)
    w = sum(g["gf"] > g["gs"] for g in games)
    d = sum(g["gf"] == g["gs"] for g in games)
    tot = [g["gf"] + g["gs"] for g in games]
    out = {
        "n": n, "w": w, "d": d, "l": n - w - d, "pts": 3 * w + d,
        "gf": r1(gf / n), "gs": r1(gs / n),
        "o15": pct(sum(t > 1.5 for t in tot), n), "o25": pct(sum(t > 2.5 for t in tot), n), "o35": pct(sum(t > 3.5 for t in tot), n),
        "gg": pct(sum(g["gf"] > 0 and g["gs"] > 0 for g in games), n),
        "cs": pct(sum(g["gs"] == 0 for g in games), n), "fts": pct(sum(g["gf"] == 0 for g in games), n),
        "form": "".join("V" if g["gf"] > g["gs"] else "N" if g["gf"] == g["gs"] else "P" for g in games[-5:]),
    }
    st = [g for g in games if g["me"] is not None]
    if st:
        k = len(st)
        for key in ("xg", "sh", "sot", "co", "fo", "off", "bc", "sv"):
            out[key] = r1(sum(g["me"].get(key, 0) for g in st) / k)
            out[key + "_a"] = r1(sum(g["opp"].get(key, 0) for g in st) / k)
        pa = sum(g["me"].get("pa", 0) for g in st)
        pao = sum(g["opp"].get("pa", 0) for g in st)
        out["poss"] = pct(pa, pa + pao)
        out["pacc"] = pct(sum(g["me"].get("pc", 0) for g in st), pa)
        co_tot = [g["me"].get("co", 0) + g["opp"].get("co", 0) for g in st]
        out["co_tot"] = r1(sum(co_tot) / k)
        out["co_o95"] = pct(sum(c > 9.5 for c in co_tot), k)
        out["nst"] = k
    cd = [g for g in games if g["cards"] is not None]
    if cd:
        k = len(cd)
        out["yc"] = r1(sum(g["cards"][0] for g in cd) / k)
        out["rc"] = r1(sum(g["cards"][1] for g in cd) / k, 3)
        out["yc_a"] = r1(sum(g["cards_opp"][0] for g in cd) / k)
        out["nc"] = k
    return out


def main():
    rows = team_match_rows()
    leagues = defaultdict(list)
    teams = {}
    for r in rows:
        leagues[r["comp"]].append(r)
        for side, tid, oid in (("h", r["home"].get("id"), r["away"].get("id")), ("a", r["away"].get("id"), r["home"].get("id"))):
            if not tid:
                continue
            info = r["home"] if side == "h" else r["away"]
            t = teams.setdefault((r["comp"], tid), {"name": info.get("name") or "", "img": info.get("image_url") or "", "games": []})
            gf, gs = (r["gh"], r["ga"]) if side == "h" else (r["ga"], r["gh"])
            t["games"].append({
                "side": side, "date": r["date"], "gf": gf, "gs": gs,
                "opp_name": (r["away"] if side == "h" else r["home"]).get("name") or "",
                "me": r["st"].get(tid) if r["st"] else None, "opp": r["st"].get(oid) if r["st"] else None,
                "cards": r["cards"].get(tid) if r["cards"] else None, "cards_opp": r["cards"].get(oid) if r["cards"] else None,
            })

    out_leagues = []
    for comp, games in leagues.items():
        n = len(games)
        if n < 5:
            continue
        tot = [g["gh"] + g["ga"] for g in games]
        st = [g for g in games if g["st"]]
        cd = [g for g in games if g["cards"]]

        def both(g, key):
            return sum((v or {}).get(key, 0) for v in g["st"].values())
        row = {
            "comp": comp, "n": n, "goals": r1(sum(tot) / n), "gh": r1(sum(g["gh"] for g in games) / n), "ga": r1(sum(g["ga"] for g in games) / n),
            "home": pct(sum(g["gh"] > g["ga"] for g in games), n), "draw": pct(sum(g["gh"] == g["ga"] for g in games), n), "away": pct(sum(g["gh"] < g["ga"] for g in games), n),
            "o15": pct(sum(t > 1.5 for t in tot), n), "o25": pct(sum(t > 2.5 for t in tot), n), "o35": pct(sum(t > 3.5 for t in tot), n),
            "gg": pct(sum(g["gh"] > 0 and g["ga"] > 0 for g in games), n), "nil": pct(sum(t == 0 for t in tot), n),
        }
        if st:
            k = len(st)
            row.update({"xg": r1(sum(both(g, "xg") for g in st) / k), "sh": r1(sum(both(g, "sh") for g in st) / k),
                        "sot": r1(sum(both(g, "sot") for g in st) / k), "co": r1(sum(both(g, "co") for g in st) / k),
                        "co_o95": pct(sum(both(g, "co") > 9.5 for g in st), k), "fo": r1(sum(both(g, "fo") for g in st) / k)})
        if cd:
            k = len(cd)
            yc = [sum(v[0] for v in g["cards"].values()) for g in cd]
            row.update({"yc": r1(sum(yc) / k), "yc_o45": pct(sum(y > 4.5 for y in yc), k),
                        "rc": pct(sum(any(v[1] for v in g["cards"].values()) for g in cd), k)})
        score = defaultdict(int)
        for g in games:
            score[f"{g['gh']}-{g['ga']}"] += 1
        row["scores"] = [[s, pct(c, n)] for s, c in sorted(score.items(), key=lambda x: -x[1])[:5]]
        row["latest"] = games[-1]["date"]
        out_leagues.append(row)
    out_leagues.sort(key=lambda x: -x["n"])

    out_teams = []
    for (comp, tid), t in teams.items():
        games = t["games"]
        if len(games) < 3:
            continue
        home = [g for g in games if g["side"] == "h"]
        away = [g for g in games if g["side"] == "a"]
        out_teams.append({
            "id": tid, "name": t["name"], "comp": comp, "img": t["img"],
            "all": summarise(games), "home": summarise(home), "away": summarise(away), "last5": summarise(games[-5:]),
            "recent": [[g["date"], g["side"], g["opp_name"], g["gf"], g["gs"]] for g in games[-6:]][::-1],
        })
    out_teams.sort(key=lambda x: (x["comp"], -x["all"]["pts"]))

    OUT.write_text(json.dumps({
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "matches": len(rows), "leagues": out_leagues, "teams": out_teams,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"stats-hub.json: {len(out_leagues)} campionati, {len(out_teams)} squadre, {len(rows)} partite")


if __name__ == "__main__":
    main()

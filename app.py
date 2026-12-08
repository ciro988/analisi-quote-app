import datetime
import requests
import streamlit as st
from groq import Groq

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")
st.title("⚽ QuotaRadar")
st.caption("Scanner quote, selezione esiti, esito più probabile IA, Over giocatori, storico e medie per sezione.")

try:
    GROQ_KEY = st.secrets["GROQ_API_KEY"]
    ODDS_KEY = st.secrets["ODDS_API_KEY"]
    SPORTAPI_KEY = st.secrets["SPORTAPI_KEY"]
except Exception as e:
    st.error(f"Errore Secrets: {e}")
    st.stop()

client = Groq(api_key=GROQ_KEY)

LEAGUES = {
    "Serie A": ("soccer_italy_serie_a", 3),
    "Premier League": ("soccer_epl", 24),
    "LaLiga": ("soccer_spain_la_liga", 1),
    "Bundesliga": ("soccer_germany_bundesliga", 2),
    "Ligue 1": ("soccer_france_ligue_one", 9),
    "Champions League": ("soccer_uefa_champs_league", 18),
    "Europa League": ("soccer_uefa_europa_league", 22),
    "Conference League": ("soccer_uefa_europa_conference_league", 23),
}

MARKETS = {
    "h2h": "1X2 Finale",
    "totals": "Under / Over Gol",
    "double_chance": "Doppia Chance",
    "btts": "Gol / No Gol",
    "h2h_h1": "1X2 1° Tempo",
    "totals_h1": "Under / Over Gol 1° Tempo",
    "correct_score": "Risultato Esatto",
    "alternate_corners": "Under / Over Angoli",
    "h1_corners": "Angoli 1° Tempo",
    "player_shots_on_target": "Tiri in Porta Giocatori",
}

ROLES = {
    "attacker": "Attaccante",
    "forward": "Attaccante",
    "fw": "Attaccante",
    "midfielder": "Centrocampista",
    "mf": "Centrocampista",
    "defender": "Difensore",
    "df": "Difensore",
    "goalkeeper": "Portiere",
    "gk": "Portiere",
}

FOCUS_MODES = {
    "shots": "Tiri (in porta e totali)",
    "fouls": "Falli (fatti e subiti)",
    "cards": "Ammonizioni ed Espulsioni",
    "all": "Tutto insieme",
}

SORT_OPTS = {
    "shots_on": ("Media Tiri in Porta", lambda x: (x["avg_on"], x["shots_on"], x["games_shots"])),
    "shots_total": ("Media Tiri Totali", lambda x: (x["avg_tot"], x["shots_total"], x["games_shots"])),
    "fouls_committed": ("Media Falli Fatti", lambda x: (x["avg_fc"], x["fouls_committed"], x["games_fouls"])),
    "fouls_drawn": ("Media Falli Subiti", lambda x: (x["avg_fd"], x["fouls_drawn"], x["games_fouls"])),
    "yellow": ("Media Ammonizioni", lambda x: (x["avg_yel"], x["yellow"], x["games_cards"])),
    "red": ("Media Espulsioni", lambda x: (x["avg_red"], x["red"], x["games_cards"])),
}


def norm(s):
    return " ".join((s or "").lower().replace("-", " ").replace(".", " ").split())


def role_it(r):
    return ROLES.get(str(r or "").strip().lower(), str(r or "Ruolo N/D").strip().title())


def match_team(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    skip = {"calcio", "club", "fc", "ac", "as", "ss", "us", "ssc", "cf", "rc", "ud", "cd"}
    return bool({w for w in na.split() if len(w) > 2 and w not in skip} & {w for w in nb.split() if len(w) > 2 and w not in skip})


def grab_list(p):
    if isinstance(p, list):
        return p
    if isinstance(p, dict):
        for k in (
            "data", "response", "leagues", "fixtures", "matches", "recent_matches",
            "standings", "table", "squad", "players", "lineups", "statistics", "stats", "items", "results",
        ):
            if isinstance(p.get(k), list):
                return p[k]
    return []


def walk_teams(obj, out):
    if isinstance(obj, list):
        for it in obj:
            walk_teams(it, out)
    elif isinstance(obj, dict):
        t = obj.get("team") if isinstance(obj.get("team"), dict) else None
        if t and (t.get("id") or t.get("team_id")) and (t.get("name") or t.get("team_name") or t.get("full_name")):
            out.append((t.get("id") or t.get("team_id"), str(t.get("name") or t.get("team_name") or t.get("full_name"))))
        for hk in ("home_team", "home", "away_team", "away"):
            ht = obj.get(hk)
            if isinstance(ht, dict) and (ht.get("id") or ht.get("team_id")) and (ht.get("name") or ht.get("team_name") or ht.get("full_name")):
                out.append((ht.get("id") or ht.get("team_id"), str(ht.get("name") or ht.get("team_name") or ht.get("full_name"))))
        if not t and (obj.get("id") or obj.get("team_id")) and (obj.get("name") or obj.get("team_name") or obj.get("full_name")) and any(
            k in obj for k in ("logo", "logo_file", "crest", "country", "code", "short_name", "rank", "position", "points", "league_id")
        ):
            out.append((obj.get("id") or obj.get("team_id"), str(obj.get("name") or obj.get("team_name") or obj.get("full_name"))))
        for v in obj.values():
            if isinstance(v, (list, dict)):
                walk_teams(v, out)


def _to_int(v):
    if v is None or isinstance(v, bool):
        return 0
    if isinstance(v, (int, float)):
        return int(v)
    try:
        return int(float(str(v).strip()))
    except Exception:
        return 0


def _pick_int(dicts, keys):
    for d in dicts:
        if not isinstance(d, dict):
            continue
        for k in keys:
            if k in d and d[k] is not None:
                val = _to_int(d[k])
                if val != 0 or d[k] in (0, "0"):
                    return val
    return 0


def fmt_pick(mkt, name, pt, desc, h, a):
    sn, low = str(name or ""), str(name or "").lower()
    if mkt in ("h2h", "h2h_h1"):
        s = " (1°T)" if mkt == "h2h_h1" else ""
        return f"1 - Vittoria {h}{s}" if sn == h else (f"2 - Vittoria {a}{s}" if sn == a else (f"X - Pareggio{s}" if low == "draw" else f"{sn}{s}"))
    if mkt == "double_chance":
        return f"DC {sn}"
    if mkt == "btts":
        return f"Gol/NoGol: {sn}"
    if mkt == "correct_score":
        return f"Risultato Esatto {sn}"
    if mkt in ("totals", "totals_h1", "alternate_corners", "h1_corners"):
        u = "Angoli 1°T" if mkt == "h1_corners" else ("Angoli" if mkt == "alternate_corners" else ("Gol 1°T" if mkt == "totals_h1" else "Gol"))
        side = "Over" if low == "over" else ("Under" if low == "under" else sn)
        return f"{side} {pt} {u}" if pt is not None else f"{side} {u}"
    if mkt == "player_shots_on_target":
        return f"{desc or sn} - {sn} {pt} tiri in porta".strip()
    return f"{sn} ({pt})" if pt is not None else sn


def fetch_odds(sk, mkts):
    r = requests.get(
        f"https://api.the-odds-api.com/v4/sports/{sk}/odds",
        params={"apiKey": ODDS_KEY, "regions": "eu,uk", "markets": ",".join(mkts), "oddsFormat": "decimal"},
        timeout=25,
    )
    if r.status_code == 422:
        r = requests.get(
            f"https://api.the-odds-api.com/v4/sports/{sk}/odds",
            params={"apiKey": ODDS_KEY, "regions": "eu,uk", "markets": ",".join([m for m in mkts if m in ("h2h", "totals")] or ["h2h"]), "oddsFormat": "decimal"},
            timeout=25,
        )
    if r.status_code != 200:
        return None, [], f"Errore API Quote ({r.status_code}): {r.text}"
    ev = r.json()
    return ev, sorted({bk.get("title") for e in ev for bk in e.get("bookmakers", []) if bk.get("title")}), None


def filter_ev(raw_ev, mkts, bookie, min_o, max_o):
    bn = norm(bookie) if bookie and bookie != "Tutti" else ""
    out = []
    for e in raw_ev or []:
        h, a, picks = e.get("home_team", ""), e.get("away_team", ""), {}
        for bk in e.get("bookmakers", []):
            bname = bk.get("title", "Bookmaker")
            if bn and bn not in norm(bname):
                continue
            for m in bk.get("markets", []):
                mk = m.get("key", "")
                if mkts and mk not in mkts:
                    continue
                for o in m.get("outcomes", []):
                    if o.get("price") is None:
                        continue
                    odd = float(o["price"])
                    if min_o <= odd <= max_o:
                        lbl = fmt_pick(mk, o.get("name", ""), o.get("point"), o.get("description", ""), h, a)
                        if lbl not in picks or odd > picks[lbl]["odd"]:
                            picks[lbl] = {"pick": lbl, "odd": odd, "prob": round(100.0 / odd, 1), "bookmaker": bname}
        if picks:
            out.append({"id": e.get("id", ""), "match": f"{h} vs {a}", "commence": e.get("commence_time", ""), "picks": sorted(picks.values(), key=lambda x: x["prob"], reverse=True)})
    return out


def get_events(sk):
    r = requests.get(f"https://api.the-odds-api.com/v4/sports/{sk}/events", params={"apiKey": ODDS_KEY}, timeout=20)
    return (r.json(), None) if r.status_code == 200 else (None, f"Errore partite ({r.status_code}): {r.text}")


def get_player_odds(sk, eid, bookie="Tutti"):
    r = requests.get(
        f"https://api.the-odds-api.com/v4/sports/{sk}/events/{eid}/odds",
        params={"apiKey": ODDS_KEY, "regions": "eu,uk,us", "markets": "player_shots_on_target", "oddsFormat": "decimal"},
        timeout=20,
    )
    if r.status_code != 200:
        return {}, f"Quote tiri in porta non disponibili ({r.status_code})."
    bn = norm(bookie) if bookie and bookie != "Tutti" else ""
    mp = {}
    for bk in r.json().get("bookmakers", []):
        bname = bk.get("title", "Bookmaker")
        if bn and bn not in norm(bname):
            continue
        for m in bk.get("markets", []):
            if m.get("key") != "player_shots_on_target":
                continue
            for o in m.get("outcomes", []):
                pname, side, pt, pr = o.get("description") or o.get("name", ""), o.get("name", ""), o.get("point"), o.get("price")
                if not pname or pr is None:
                    continue
                odd, k, ov = float(pr), norm(pname), str(side).lower() == "over"
                cur = mp.get(k)
                if cur is None or (ov and not cur["ov"]) or (ov == cur["ov"] and odd > cur["odd"]):
                    mp[k] = {"line": f"{side} {pt} in porta".strip() if pt is not None else side, "odd": odd, "bookmaker": bname, "ov": ov}
    return mp, None


def find_odd(pname, mp):
    if not mp or not pname:
        return None
    ke = norm(pname)
    if ke in mp:
        return mp[ke]
    parts = [p for p in ke.split() if len(p) > 1]
    if not parts:
        return None
    best, bsc = None, 0
    for k, v in mp.items():
        kt = k.split()
        sc = (2 if parts[-1] in kt else 0) + sum(1 for p in parts if p in kt)
        if sc > bsc:
            bsc, best = sc, v
    return best if bsc >= 2 else None


def parse_pl(rec, team, yr):
    po = rec.get("player") if isinstance(rec.get("player"), dict) else rec
    st_raw = rec.get("statistics") or rec.get("stats") or rec
    g = so = stot = fc = fd = gl = ast = yel = red = 0
    pos = po.get("position") or rec.get("position")
    blocks = st_raw if isinstance(st_raw, list) else ([st_raw] if isinstance(st_raw, dict) else [])
    for s in blocks:
        if not isinstance(s, dict):
            continue
        go = s.get("games") if isinstance(s.get("games"), dict) else {}
        sho = s.get("shots") if isinstance(s.get("shots"), dict) else {}
        fo = s.get("fouls") if isinstance(s.get("fouls"), dict) else {}
        glo = s.get("goals") if isinstance(s.get("goals"), dict) else {}
        cao = s.get("cards") if isinstance(s.get("cards"), dict) else {}
        pos = pos or go.get("position") or s.get("position")
        g += _pick_int([go, s, rec], ("appearences", "appearances", "games", "matches", "played"))
        so += _pick_int([sho, s, rec], ("on", "shots_on_target", "shotsOnTarget", "on_target"))
        stot += _pick_int([sho, s, rec], ("total", "shots_total", "shotsTotal", "shots"))
        fc += _pick_int([fo, s, rec], ("committed", "fouls_committed", "foulsCommitted", "fouls"))
        fd += _pick_int([fo, s, rec], ("drawn", "fouls_drawn", "foulsDrawn", "was_fouled"))
        gl += _pick_int([glo, s, rec], ("total", "goals", "scored"))
        ast += _pick_int([glo, s, rec], ("assists", "assist"))
        yel += _pick_int([cao, s, rec], ("yellow", "yellow_cards", "yellowCards"))
        red += _pick_int([cao, s, rec], ("red", "red_cards", "redCards"))
    has_stats = any(x > 0 for x in (g, so, stot, fc, fd, gl, ast, yel, red))
    slug = po.get("slug") or rec.get("slug")
    return {
        "id": po.get("id") or rec.get("id"),
        "slug": str(slug) if slug else "",
        "player": str(po.get("full_name") or po.get("name") or rec.get("player_name") or rec.get("name") or "Giocatore"),
        "role": role_it(pos),
        "team": team,
        "season": yr,
        "games": g,
        "games_shots": g,
        "games_fouls": g,
        "games_cards": g,
        "shots_on": so,
        "shots_total": stot,
        "fouls_committed": fc,
        "fouls_drawn": fd,
        "goals": gl,
        "assists": ast,
        "yellow": yel,
        "red": red,
        "has_stats": has_stats,
        "avg_on": round(so / g, 2) if g > 0 else 0.0,
        "avg_tot": round(stot / g, 2) if g > 0 else 0.0,
        "avg_fc": round(fc / g, 2) if g > 0 else 0.0,
        "avg_fd": round(fd / g, 2) if g > 0 else 0.0,
        "avg_yel": round(yel / g, 2) if g > 0 else 0.0,
        "avg_red": round(red / g, 2) if g > 0 else 0.0,
    }


def extract_fixture_player_stats(lineups_payload, events_payload, team_name, tid, yr):
    by_name = {}
    for it in grab_list(lineups_payload):
        if not isinstance(it, dict):
            continue
        t_obj = it.get("team") if isinstance(it.get("team"), dict) else it
        t_id = t_obj.get("id") or t_obj.get("team_id")
        t_nm = str(t_obj.get("name") or t_obj.get("team_name") or "")
        if tid and t_id and str(t_id) != str(tid) and t_nm and not match_team(team_name, t_nm):
            continue
        pl_list = []
        for k in ("players", "startXI", "starting_xi", "substitutes", "bench", "lineup"):
            v = it.get(k)
            if isinstance(v, list):
                for entry in v:
                    pl_list.append(entry.get("player") if isinstance(entry, dict) and isinstance(entry.get("player"), dict) else entry)
        for p in pl_list:
            if not isinstance(p, dict):
                continue
            parsed = parse_pl(p, t_nm or team_name, yr)
            by_name[norm(parsed["player"])] = parsed

    for ev in grab_list(events_payload):
        if not isinstance(ev, dict):
            continue
        ev_type = norm(ev.get("type") or ev.get("event_type") or ev.get("detail") or "")
        p_obj = ev.get("player") if isinstance(ev.get("player"), dict) else ev
        pname = str(p_obj.get("full_name") or p_obj.get("name") or ev.get("player_name") or "")
        if not pname:
            continue
        row = by_name.get(norm(pname))
        if not row:
            continue
        if "goal" in ev_type:
            row["goals"] += 1
            row["has_stats"] = True
        elif "yellow" in ev_type:
            row["yellow"] += 1
            row["has_stats"] = True
        elif "red" in ev_type:
            row["red"] += 1
            row["has_stats"] = True

    return list(by_name.values())


def summarize_fixture_stats(stats_payload):
    raw = grab_list(stats_payload)
    if not raw:
        return None
    parts = []
    for entry in raw[:2]:
        if not isinstance(entry, dict):
            continue
        t_obj = entry.get("team") if isinstance(entry.get("team"), dict) else entry
        t_lbl = str(t_obj.get("name") or t_obj.get("team_name") or "")
        st_items = entry.get("statistics") or entry.get("stats") or entry
        kv = {}
        if isinstance(st_items, list):
            for s in st_items:
                if isinstance(s, dict):
                    k = norm(s.get("type") or s.get("name") or s.get("label") or "")
                    if k:
                        kv[k] = s.get("value")
        elif isinstance(st_items, dict):
            kv = {norm(k): v for k, v in st_items.items()}
        so = kv.get("shots on target") or kv.get("shots_on_target") or kv.get("on target") or "-"
        sh = kv.get("total shots") or kv.get("shots") or kv.get("shots_total") or "-"
        fl = kv.get("fouls") or kv.get("total fouls") or "-"
        parts.append(f"**{t_lbl or 'Squadra'}**: Tiri porta `{so}` · Tiri `{sh}` · Falli `{fl}`")
    return "  |  ".join(parts) if parts else None


@st.cache_data(ttl=1800, show_spinner=False)
def get_shooters_sportapi(team_name, league_id=None, mdate="", opponent_name=""):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    log, tid, res_name, matched_fixture_id = [], None, team_name, None
    recent_ft_ids = []
    today = datetime.date.today()

    if league_id:
        for path in (f"/standings/{league_id}", f"/leagues/{league_id}"):
            try:
                rs = requests.get(f"{base}{path}", headers=hdr, timeout=15)
                if rs.status_code in (401, 403):
                    return [], None, False, f"Chiave SportAPI non valida ({rs.status_code}).", rs.text[:200]
                if rs.status_code == 200:
                    cands = []
                    walk_teams(rs.json(), cands)
                    for cid, cname in cands:
                        if match_team(team_name, cname):
                            tid, res_name = cid, cname
                            break
                else:
                    log.append(f"{path}->{rs.status_code}")
                if tid:
                    break
            except Exception as ex:
                log.append(f"{path}->{ex}")

    dates = []
    for d in (-21, -14, -10, -7, -5, -3, -2, -1, 0, 1):
        ds = (today + datetime.timedelta(days=d)).isoformat()
        if ds not in dates:
            dates.append(ds)
    if mdate and len(str(mdate)) >= 10:
        try:
            d0 = datetime.date.fromisoformat(str(mdate)[:10])
            for d in (-14, -7, -3, -1, 0, 1):
                ds = (d0 + datetime.timedelta(days=d)).isoformat()
                if ds not in dates:
                    dates.append(ds)
        except Exception:
            pass

    for ds in dates[:12]:
        try:
            r = requests.get(f"{base}/fixtures/date/{ds}", headers=hdr, timeout=15)
            if r.status_code in (401, 403):
                return [], None, False, f"Chiave SportAPI non valida ({r.status_code}).", r.text[:200]
            if r.status_code == 200:
                for fx in grab_list(r.json()):
                    if not isinstance(fx, dict):
                        continue
                    fx_id = fx.get("id") or fx.get("fixture_id")
                    st_code = str(fx.get("status") or "").upper()
                    cands = []
                    walk_teams(fx, cands)
                    hit_self = any(match_team(team_name, cname) for _, cname in cands)
                    hit_opp = bool(opponent_name and any(match_team(opponent_name, cname) for _, cname in cands))
                    if hit_self and hit_opp and fx_id:
                        matched_fixture_id = fx_id
                    if hit_self and fx_id and st_code in ("FT", "AET", "PEN", "FINISHED") and fx_id not in recent_ft_ids:
                        recent_ft_ids.append(fx_id)
                    if hit_self and not tid:
                        for cid, cname in cands:
                            if match_team(team_name, cname):
                                tid, res_name = cid, cname
                                break
            else:
                log.append(f"/fixtures/date/{ds}->{r.status_code}")
        except Exception as ex:
            log.append(f"/fixtures/date/{ds}->{ex}")

    if not tid:
        return [], None, False, f"Squadra {team_name} non trovata su SportAPI.", " | ".join(log[:8]) or "nessun ID"

    match_summary = None
    rows = []
    team_payload = None

    try:
        rt = requests.get(f"{base}/teams/{tid}", headers=hdr, timeout=15)
        if rt.status_code == 200 and isinstance(rt.json(), dict):
            team_payload = rt.json()
            t_obj = team_payload.get("team") if isinstance(team_payload.get("team"), dict) else team_payload
            if isinstance(t_obj, dict) and (t_obj.get("name") or t_obj.get("full_name")):
                res_name = str(t_obj.get("name") or t_obj.get("full_name"))
            for m_item in grab_list(team_payload):
                if not isinstance(m_item, dict):
                    continue
                mid = m_item.get("id") or m_item.get("fixture_id")
                st_code = str(m_item.get("status") or "").upper()
                m_cands = []
                walk_teams(m_item, m_cands)
                if mid and opponent_name and not matched_fixture_id and any(match_team(opponent_name, cname) for _, cname in m_cands):
                    matched_fixture_id = mid
                if mid and st_code in ("FT", "AET", "PEN", "FINISHED") and mid not in recent_ft_ids:
                    recent_ft_ids.append(mid)
        elif rt.status_code != 200:
            log.append(f"/teams/{tid}->{rt.status_code}")
    except Exception as ex:
        log.append(f"/teams/{tid}->{ex}")

    if matched_fixture_id:
        try:
            rst = requests.get(f"{base}/fixtures/{matched_fixture_id}/stats", headers=hdr, timeout=15)
            if rst.status_code == 200:
                match_summary = summarize_fixture_stats(rst.json())
            else:
                log.append(f"/fixtures/{matched_fixture_id}/stats->{rst.status_code}")
        except Exception as ex:
            log.append(f"/fixtures/{matched_fixture_id}/stats->{ex}")

    agg_players = {}
    past_ids = recent_ft_ids[:10]
    for fx_id in past_ids:
        try:
            rln = requests.get(f"{base}/fixtures/{fx_id}/lineups", headers=hdr, timeout=15)
            if rln.status_code != 200:
                log.append(f"/fixtures/{fx_id}/lineups->{rln.status_code}")
                continue
            rev = requests.get(f"{base}/fixtures/{fx_id}/events", headers=hdr, timeout=15)
            ev_payload = rev.json() if rev.status_code == 200 else []
            fx_rows = extract_fixture_player_stats(rln.json(), ev_payload, res_name, tid, today.year)
            for pr in fx_rows:
                key_p = norm(pr["player"])
                if key_p not in agg_players:
                    agg_players[key_p] = dict(pr)
                    agg_players[key_p]["games"] = 1
                    agg_players[key_p]["games_shots"] = 1 if (pr["shots_on"] > 0 or pr["shots_total"] > 0) else 0
                    agg_players[key_p]["games_fouls"] = 1 if (pr["fouls_committed"] > 0 or pr["fouls_drawn"] > 0) else 0
                    agg_players[key_p]["games_cards"] = 1 if (pr["yellow"] > 0 or pr["red"] > 0) else 0
                else:
                    dst = agg_players[key_p]
                    dst["games"] += 1
                    if pr["shots_on"] > 0 or pr["shots_total"] > 0:
                        dst["games_shots"] += 1
                    if pr["fouls_committed"] > 0 or pr["fouls_drawn"] > 0:
                        dst["games_fouls"] += 1
                    if pr["yellow"] > 0 or pr["red"] > 0:
                        dst["games_cards"] += 1
                    for fk in ("shots_on", "shots_total", "fouls_committed", "fouls_drawn", "goals", "assists", "yellow", "red"):
                        dst[fk] += pr[fk]
                    dst["has_stats"] = dst["has_stats"] or pr["has_stats"]
        except Exception as ex:
            log.append(f"/fixtures/{fx_id}->{ex}")

    if agg_players:
        for pr in agg_players.values():
            g = max(pr["games"], 1)
            gs = pr["games_shots"] if pr["games_shots"] > 0 else g
            gf = pr["games_fouls"] if pr["games_fouls"] > 0 else g
            gc = pr["games_cards"] if pr["games_cards"] > 0 else g
            pr["avg_on"] = round(pr["shots_on"] / gs, 2) if (pr["shots_on"] > 0 or pr["games_shots"] > 0) else 0.0
            pr["avg_tot"] = round(pr["shots_total"] / gs, 2) if (pr["shots_total"] > 0 or pr["games_shots"] > 0) else 0.0
            pr["avg_fc"] = round(pr["fouls_committed"] / gf, 2) if (pr["fouls_committed"] > 0 or pr["games_fouls"] > 0) else 0.0
            pr["avg_fd"] = round(pr["fouls_drawn"] / gf, 2) if (pr["fouls_drawn"] > 0 or pr["games_fouls"] > 0) else 0.0
            pr["avg_yel"] = round(pr["yellow"] / gc, 2) if (pr["yellow"] > 0 or pr["games_cards"] > 0) else 0.0
            pr["avg_red"] = round(pr["red"] / gc, 2) if (pr["red"] > 0 or pr["games_cards"] > 0) else 0.0
        rows = list(agg_players.values())

    if not rows:
        squad_sources = []
        if isinstance(team_payload, dict) and isinstance(team_payload.get("squad"), list):
            squad_sources.append(team_payload["squad"])
        for path in (f"/teams/{tid}/squad",):
            try:
                r = requests.get(f"{base}{path}", headers=hdr, timeout=15)
                if r.status_code == 200:
                    lst = grab_list(r.json())
                    if lst:
                        squad_sources.append(lst)
                else:
                    log.append(f"{path}->{r.status_code}")
            except Exception as ex:
                log.append(f"{path}->{ex}")

        for lst in squad_sources:
            parsed = [parse_pl(x, res_name, today.year) for x in lst if isinstance(x, dict)]
            if parsed:
                rows = parsed
                break

    if not rows:
        return [], match_summary, False, f"Nessun giocatore trovato su SportAPI per {res_name}.", " | ".join(log[:8]) or "rosa vuota"

    any_real_stats = any(r.get("has_stats") for r in rows)
    rows.sort(key=SORT_OPTS["shots_on"][1], reverse=True)
    info_tag = f"Partite passate analizzate: {len(past_ids)}" + (f" | {' | '.join(log[:5])}" if log else "")
    return rows, match_summary, any_real_stats, None, info_tag


def ask_ai(prompt):
    return client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    ).choices[0].message.content


def fmt_metric_lines(p, focus_mode):
    g = max(p.get("games", 0), 1)
    gs = p["games_shots"] if p.get("games_shots", 0) > 0 else g
    gf = p["games_fouls"] if p.get("games_fouls", 0) > 0 else g
    gc = p["games_cards"] if p.get("games_cards", 0) > 0 else g

    shots_line = (
        f"🎯 **Tiri:** **{p['shots_on']}** in porta su **{gs}** gare (**{p['avg_on']}/g**) · "
        f"**{p['shots_total']}** totali (**{p['avg_tot']}/g**)"
    )
    fouls_line = (
        f"🟨 **Falli:** **{p['fouls_committed']}** fatti su **{gf}** gare (**{p['avg_fc']}/g**) · "
        f"**{p['fouls_drawn']}** subiti (**{p['avg_fd']}/g**)"
    )
    cards_line = (
        f"🟥 **Ammonizioni / Espulsioni:** **{p['yellow']}** gialli su **{gc}** gare (**{p['avg_yel']}/g**) · "
        f"**{p['red']}** rossi (**{p['avg_red']}/g**)"
    )

    if focus_mode == "shots":
        return shots_line, None
    if focus_mode == "fouls":
        return fouls_line, None
    if focus_mode == "cards":
        return cards_line, None
    return shots_line, f"{fouls_line}  |  {cards_line}"


def render_col(title, players, has_real_stats, err, dbg, match_s, league_s, tag, only_over, focus_mode):
    st.subheader(title)
    if err:
        st.warning(err)
    if dbg:
        with st.expander("Dettaglio risposta SportAPI"):
            st.code(dbg)
    filtered = [p for p in (players or []) if (not only_over or p.get("ov"))]
    if not filtered:
        st.info("Nessun giocatore disponibile con i filtri attivi.")
        return
    if not has_real_stats:
        st.caption("ℹ️ SportAPI non ha restituito statistiche storiche dettagliate per queste partite: vengono mostrati i giocatori trovati e l'eventuale quota Over.")

    top = filtered[0]
    qt = f"Quota: **{top['odd']:.2f}** ({top['line']} - {top['bookmaker']})" if top.get("odd") else "Quota: N/D"
    if focus_mode == "fouls":
        st.success(f"Top Falli ({top['role']}): **{top['player']}** | Fatti: **{top['avg_fc']}**/g ({top['fouls_committed']}) · Subiti: **{top['avg_fd']}**/g ({top['fouls_drawn']}) | {qt}")
    elif focus_mode == "cards":
        st.success(f"Top Cartellini ({top['role']}): **{top['player']}** | Gialli: **{top['avg_yel']}**/g ({top['yellow']}) · Rossi: **{top['avg_red']}**/g ({top['red']}) | {qt}")
    else:
        st.success(f"Top Tiri ({top['role']}): **{top['player']}** | In porta: **{top['avg_on']}**/g ({top['shots_on']}) · Totali: **{top['avg_tot']}**/g ({top['shots_total']}) | {qt}")

    for i, p in enumerate(filtered):
        with st.container(border=True):
            qs = f"**Quota: {p['odd']:.2f}** ({p['line']} - {p['bookmaker']})" if p.get("odd") else "Quota: N/D"
            st.write(f"**{i+1}. {p['player']}** — *{p['role']}* ({p['games']} gare nello storico) | {qs}")
            main_l, extra_l = fmt_metric_lines(p, focus_mode)
            st.markdown(main_l)
            if extra_l:
                st.caption(extra_l)
            if st.button("Analizza rischio giocatore con IA", key=f"aip_{tag}_{i}_{p['player']}"):
                with st.spinner("Analisi IA in corso..."):
                    st.markdown(ask_ai(
                        f"Analizza in 3 punti brevi in italiano questo giocatore ({p['role']}) focalizzandoti su '{FOCUS_MODES.get(focus_mode, 'Tutto')}': "
                        f"{league_s} | {match_s} | {p['player']} ({p['team']}) | Gare storico: {p['games']} | "
                        f"Tiri in porta: {p['shots_on']} ({p['avg_on']}/g), Tiri totali: {p['shots_total']} ({p['avg_tot']}/g) | "
                        f"Falli fatti: {p['fouls_committed']} ({p['avg_fc']}/g), Falli subiti: {p['fouls_drawn']} ({p['avg_fd']}/g) | "
                        f"Gialli/Rossi: {p['yellow']} ({p['avg_yel']}/g) / {p['red']} ({p['avg_red']}/g) | "
                        f"Quota Over: {p['odd'] or 'N/D'} ({p.get('line') or 'N/D'}). "
                        "Indica: 1) Media storica e soglie Over raggiungibili, 2) Coerenza con la quota, 3) Sintesi prudente."
                    ))


def run():
    league_name = st.selectbox("Campionato / Coppa", list(LEAGUES.keys()))
    sk, league_id = LEAGUES[league_name]
    t1, t2 = st.tabs(["Scanner Quote & Esito", "Giocatori (Sezioni, Storico & Medie)"])

    with t1:
        sel_mkts = st.multiselect("Mercati da cercare", list(MARKETS.keys()), default=["h2h", "totals"], format_func=lambda x: MARKETS.get(x, x))
        c1, c2 = st.columns(2)
        with c1:
            min_o, max_o = st.slider("Fascia Quota", 1.01, 10.00, (1.10, 1.25), 0.01)
        with c2:
            bookie_c = st.text_input("Filtro Bookmaker (es. Tutti, Pinnacle, Unibet)", value="Tutti")

        if st.button("Cerca partite e esito consigliato", type="primary", use_container_width=True):
            if not sel_mkts:
                st.warning("Seleziona almeno un mercato.")
            else:
                with st.spinner("Scansione quote in corso..."):
                    raw_ev, blist, err = fetch_odds(sk, sel_mkts)
                st.session_state.update({
                    "raw_ev": raw_ev, "blist": blist, "m_err": err,
                    "m_league": league_name, "m_mkts": sel_mkts,
                    "m_bookie": bookie_c, "m_min": min_o, "m_max": max_o,
                })

        if st.session_state.get("m_err"):
            st.error(st.session_state["m_err"])
        elif "raw_ev" in st.session_state:
            if st.session_state.get("blist"):
                st.caption("Bookmaker presenti: " + ", ".join(st.session_state["blist"][:12]))
            matches = filter_ev(
                st.session_state.get("raw_ev"),
                st.session_state.get("m_mkts") or [],
                st.session_state.get("m_bookie", "Tutti"),
                st.session_state.get("m_min", 1.10),
                st.session_state.get("m_max", 1.25),
            )
            if not matches:
                st.info("Nessuna partita trovata con questi filtri.")
            for i, ev in enumerate(matches):
                with st.container(border=True):
                    st.subheader(ev["match"])
                    st.caption(f"Orario UTC: {ev['commence']}")
                    lmap = {f"{p['pick']} (@ {p['odd']:.2f} - {p['prob']}%)": p for p in ev["picks"]}
                    chosen = st.multiselect("Scegli gli esiti da visualizzare", options=list(lmap.keys()), default=list(lmap.keys())[:1], key=f"sel_{i}_{ev['id']}")
                    if st.button("Estrai esito più probabile con IA", key=f"best_{i}_{ev['id']}"):
                        with st.spinner("Analisi IA in corso..."):
                            lines = "\n".join(f"- {p['pick']} | Quota: {p['odd']:.2f} | Prob. implicita: {p['prob']}% | {p['bookmaker']}" for p in ev["picks"])
                            st.session_state[f"btxt_{i}_{ev['id']}"] = ask_ai(
                                f"Analizza questi esiti disponibili ed estrai UN SOLO risultato principale più probabile da valutare.\n"
                                f"Competizione: {st.session_state.get('m_league','')}\nPartita: {ev['match']}\nEsiti:\n{lines}\n"
                                "Rispondi in italiano in 3 punti brevi: 1) Esito più probabile (uno solo), 2) Motivazione, 3) Rischio principale."
                            )
                    if st.session_state.get(f"btxt_{i}_{ev['id']}"):
                        st.info(st.session_state[f"btxt_{i}_{ev['id']}"])
                    for j, pk in enumerate([lmap[x] for x in chosen if x in lmap]):
                        st.success(f"Esito: **{pk['pick']}** | Quota: **{pk['odd']:.2f}** ({pk['bookmaker']}) | Prob. implicita: **{pk['prob']}%**")
                        if st.button("Analizza rischio con IA", key=f"risk_{i}_{j}_{ev['id']}"):
                            with st.spinner("Analisi IA in corso..."):
                                st.markdown(ask_ai(
                                    f"Analizza in 3 punti brevi in italiano: {st.session_state.get('m_league','')} | "
                                    f"{ev['match']} | {pk['pick']} @ {pk['odd']:.2f}. Indica: 1) Rischio, 2) Fattori chiave, 3) Sintesi prudente."
                                ))

    with t2:
        st.write("Scegli la sezione da analizzare (**Tiri**, **Falli**, **Ammonizioni ed Espulsioni** oppure **Tutto insieme**) con storico e medie per partita.")
        c1, c2, c3 = st.columns(3)
        with c1:
            focus_mode = st.selectbox("Sezione statistica", list(FOCUS_MODES.keys()), format_func=lambda k: FOCUS_MODES[k])
        with c2:
            skey = st.selectbox("Ordina per", list(SORT_OPTS.keys()), format_func=lambda k: SORT_OPTS[k][0])
        with c3:
            bfp = st.text_input("Filtro Bookmaker", value="Tutti", key="bfp")

        only_over = st.checkbox("Mostra solo giocatori con quota Over disponibile", value=False)

        if st.button("Carica partite della competizione", use_container_width=True):
            with st.spinner("Caricamento calendario..."):
                ev_list, ev_err = get_events(sk)
            st.session_state.update({"ev_list": ev_list or [], "ev_err": ev_err})

        if st.session_state.get("ev_err"):
            st.error(st.session_state["ev_err"])
        elif st.session_state.get("ev_list"):
            emap = {f"{e.get('home_team')} vs {e.get('away_team')} ({str(e.get('commence_time', ''))[:10]})": e for e in st.session_state["ev_list"]}
            ch = emap[st.selectbox("Seleziona la partita", list(emap.keys()))]
            if st.button("Analizza Giocatori (Storico, Medie & Over)", type="primary", use_container_width=True):
                ht, at, eid, mdate = ch.get("home_team", ""), ch.get("away_team", ""), ch.get("id", ""), str(ch.get("commence_time", ""))[:10]
                with st.spinner("Analisi storico partite passate, medie e quote Over in corso..."):
                    hl, sh, rh, eh, dh = get_shooters_sportapi(ht, league_id, mdate, at)
                    al, sa, ra, ea, da = get_shooters_sportapi(at, league_id, mdate, ht)
                    omap, eodd = get_player_odds(sk, eid, bfp)

                st.session_state.update({
                    "p_raw_home": hl,
                    "p_raw_away": al,
                    "p_rh": rh,
                    "p_ra": ra,
                    "p_sum": sh or sa,
                    "p_ht": ht,
                    "p_at": at,
                    "p_eh": eh,
                    "p_ea": ea,
                    "p_dh": dh,
                    "p_da": da,
                    "p_eodd": eodd,
                    "p_match": f"{ht} vs {at}",
                    "p_league": league_name,
                    "p_omap": omap,
                })

        if "p_raw_home" in st.session_state or "p_raw_away" in st.session_state:
            omap_cur = st.session_state.get("p_omap") or {}

            def prep(lst):
                out = []
                for s in (lst or []):
                    it, mo = dict(s), find_odd(s["player"], omap_cur)
                    it.update({
                        "odd": mo["odd"] if mo else None,
                        "line": mo["line"] if mo else None,
                        "bookmaker": mo["bookmaker"] if mo else None,
                        "ov": bool(mo and mo.get("ov")),
                    })
                    out.append(it)
                return sorted(out, key=SORT_OPTS[skey][1], reverse=True)

            home_ready = prep(st.session_state.get("p_raw_home"))
            away_ready = prep(st.session_state.get("p_raw_away"))

            if st.session_state.get("p_sum"):
                st.info(f"Statistiche match SportAPI: {st.session_state['p_sum']}")
            if st.session_state.get("p_eodd"):
                st.info(st.session_state["p_eodd"])
            c1, c2 = st.columns(2)
            with c1:
                render_col(f"🏠 Casa: {st.session_state.get('p_ht', 'Squadra Casa')}", home_ready, st.session_state.get("p_rh", False), st.session_state.get("p_eh"), st.session_state.get("p_dh"), st.session_state.get("p_match", ""), st.session_state.get("p_league", ""), "home", only_over, focus_mode)
            with c2:
                render_col(f"✈️ Trasferta: {st.session_state.get('p_at', 'Squadra Trasferta')}", away_ready, st.session_state.get("p_ra", False), st.session_state.get("p_ea"), st.session_state.get("p_da"), st.session_state.get("p_match", ""), st.session_state.get("p_league", ""), "away", only_over, focus_mode)


try:
    run()
except Exception as e:
    st.error(f"Errore runtime: {e}")

import datetime
import requests
import streamlit as st
from groq import Groq

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")
st.title("⚽ QuotaRadar")
st.caption("Scanner quote, giocatori, tiri, falli, cartellini, classifiche, risultati, H2H e corner casa/trasferta.")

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
    "attacking midfielder": "Trequartista / Centrocampista",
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
    "shots": "Tiri (totali e in porta)",
    "fouls": "Falli e Contrasti",
    "cards": "Ammonizioni ed Espulsioni",
    "all": "Tutte le voci giocatore",
}

SORT_OPTS = {
    "shots_total": ("Media Tiri Totali", lambda x: (x["has_shots_tot"], x["avg_tot"], x["shots_total"], x["games_used"])),
    "shots_on": ("Media Tiri in Porta", lambda x: (x["has_shots_on"], x["avg_on"], x["shots_on"], x["games_used"])),
    "fouls_committed": ("Media Falli / Contrasti", lambda x: (x["has_fouls_c"], x["avg_fc"], x["fouls_committed"], x["games_used"])),
    "fouls_drawn": ("Media Falli Subiti", lambda x: (x["has_fouls_d"], x["avg_fd"], x["fouls_drawn"], x["games_used"])),
    "yellow": ("Media Ammonizioni", lambda x: (x["has_yel"], x["avg_yel"], x["yellow"], x["games_used"])),
    "red": ("Media Espulsioni", lambda x: (x["has_red"], x["avg_red"], x["red"], x["games_used"])),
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
            "recent_results", "upcoming_fixtures", "results", "upcoming",
            "standings", "table", "squad", "teams", "players", "lineups",
            "statistics", "stats", "events", "items", "form",
        ):
            if isinstance(p.get(k), list):
                return p[k]
        if isinstance(p.get("data"), dict):
            for k in ("home", "away", "standings", "table", "teams", "results", "matches"):
                if isinstance(p["data"].get(k), list):
                    return p["data"][k]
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
        return None
    if isinstance(v, (int, float)):
        return int(v)
    try:
        return int(float(str(v).strip()))
    except Exception:
        return None


def _pick_num(dicts, keys):
    for d in dicts:
        if not isinstance(d, dict):
            continue
        for k in keys:
            if k in d and d[k] is not None:
                val = _to_int(d[k])
                if val is not None:
                    return val, True
    return 0, False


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


def parse_roster_entry(rec, team_name):
    po = rec.get("player") if isinstance(rec.get("player"), dict) else rec
    name = str(po.get("full_name") or po.get("name") or rec.get("player_name") or rec.get("name") or "").strip()
    if not name:
        return None
    pos = po.get("position") or rec.get("position") or ""
    shirt = po.get("shirt_number") or po.get("jersey_number") or rec.get("shirt_number") or rec.get("jersey_number")
    return {
        "player": name,
        "role": role_it(pos),
        "shirt": _to_int(shirt),
        "team": team_name,
    }


def fetch_player_stats_endpoint(base, hdr, player_name, tid, shirt_num=None, hist_limit=10):
    params = {"name": player_name, "team_id": tid}
    if shirt_num:
        params["shirt_number"] = shirt_num
    r = requests.get(f"{base}/players/stats", headers=hdr, params=params, timeout=12)
    if r.status_code != 200:
        return None, f"/players/stats({player_name})->{r.status_code}"
    payload = r.json() if isinstance(r.json(), dict) else {}
    p_obj = payload.get("player") if isinstance(payload.get("player"), dict) else {}
    role = role_it(p_obj.get("position") or "")

    matches_list = payload.get("matches") if isinstance(payload.get("matches"), list) else []
    recent_matches = matches_list[:hist_limit] if matches_list else []

    so = stot = fc = fd = gl = ast = yel = red = mins = 0
    h_so = h_stot = h_fc = h_fd = h_gl = h_ast = h_yel = h_red = False

    if recent_matches:
        games_used = len(recent_matches)
        for m in recent_matches:
            if not isinstance(m, dict):
                continue
            v, ok = _pick_num([m], ("shots_on_target", "shotsOnTarget", "on_target"))
            if ok:
                so += v
                h_so = True
            v, ok = _pick_num([m], ("shots_total", "shotsTotal", "shots"))
            if ok:
                stot += v
                h_stot = True
            v, ok = _pick_num([m], ("fouls_committed", "foulsCommitted", "fouls", "tackles"))
            if ok:
                fc += v
                h_fc = True
            v, ok = _pick_num([m], ("fouls_drawn", "foulsDrawn", "was_fouled"))
            if ok:
                fd += v
                h_fd = True
            v, ok = _pick_num([m], ("goals", "scored"))
            if ok:
                gl += v
                h_gl = True
            v, ok = _pick_num([m], ("assists", "assist"))
            if ok:
                ast += v
                h_ast = True
            v, ok = _pick_num([m], ("yellow_cards", "yellowCards", "yellow"))
            if ok:
                yel += v
                h_yel = True
            v, ok = _pick_num([m], ("red_cards", "redCards", "red"))
            if ok:
                red += v
                h_red = True
            v, _ = _pick_num([m], ("mins_played", "minutes_played", "minutes"))
            mins += v
    else:
        tot = payload.get("totals") if isinstance(payload.get("totals"), dict) else {}
        games_used, _ = _pick_num([tot], ("appearances", "appearences", "games", "matches"))
        v, ok = _pick_num([tot], ("shots_on_target", "shotsOnTarget", "on_target"))
        if ok:
            so, h_so = v, True
        v, ok = _pick_num([tot], ("shots_total", "shotsTotal", "shots"))
        if ok:
            stot, h_stot = v, True
        v, ok = _pick_num([tot], ("fouls_committed", "foulsCommitted", "fouls", "tackles"))
        if ok:
            fc, h_fc = v, True
        v, ok = _pick_num([tot], ("fouls_drawn", "foulsDrawn", "was_fouled"))
        if ok:
            fd, h_fd = v, True
        v, ok = _pick_num([tot], ("goals", "scored"))
        if ok:
            gl, h_gl = v, True
        v, ok = _pick_num([tot], ("assists", "assist"))
        if ok:
            ast, h_ast = v, True
        v, ok = _pick_num([tot], ("yellow_cards", "yellowCards", "yellow"))
        if ok:
            yel, h_yel = v, True
        v, ok = _pick_num([tot], ("red_cards", "redCards", "red"))
        if ok:
            red, h_red = v, True
        mins, _ = _pick_num([tot], ("mins_played", "minutes_played", "minutes"))

    g = max(games_used, 0)
    return {
        "role": role,
        "games_used": g,
        "mins_played": mins,
        "shots_on": so,
        "shots_total": stot,
        "fouls_committed": fc,
        "fouls_drawn": fd,
        "goals": gl,
        "assists": ast,
        "yellow": yel,
        "red": red,
        "has_shots_on": h_so,
        "has_shots_tot": h_stot,
        "has_fouls_c": h_fc,
        "has_fouls_d": h_fd,
        "has_yel": h_yel,
        "has_red": h_red,
        "has_any": any((h_so, h_stot, h_fc, h_fd, h_gl, h_ast, h_yel, h_red, g > 0)),
        "avg_on": round(so / g, 2) if g > 0 and h_so else 0.0,
        "avg_tot": round(stot / g, 2) if g > 0 and h_stot else 0.0,
        "avg_fc": round(fc / g, 2) if g > 0 and h_fc else 0.0,
        "avg_fd": round(fd / g, 2) if g > 0 and h_fd else 0.0,
        "avg_yel": round(yel / g, 2) if g > 0 and h_yel else 0.0,
        "avg_red": round(red / g, 2) if g > 0 and h_red else 0.0,
    }, None


def resolve_team_id(base, hdr, team_name, league_id=None, mdate=""):
    today = datetime.date.today()
    if league_id:
        for path in (f"/standings/{league_id}", f"/leagues/{league_id}"):
            try:
                rs = requests.get(f"{base}{path}", headers=hdr, timeout=15)
                if rs.status_code == 200:
                    cands = []
                    walk_teams(rs.json(), cands)
                    for cid, cname in cands:
                        if match_team(team_name, cname):
                            return cid, cname
            except Exception:
                pass
    dates = []
    for d in (-5, -3, -1, 0, 1, 2):
        ds = (today + datetime.timedelta(days=d)).isoformat()
        if ds not in dates:
            dates.append(ds)
    if mdate and len(str(mdate)) >= 10:
        try:
            d0 = datetime.date.fromisoformat(str(mdate)[:10])
            for d in (-2, -1, 0, 1):
                ds = (d0 + datetime.timedelta(days=d)).isoformat()
                if ds not in dates:
                    dates.append(ds)
        except Exception:
            pass
    for ds in dates[:7]:
        try:
            r = requests.get(f"{base}/fixtures/date/{ds}", headers=hdr, timeout=15)
            if r.status_code == 200:
                for fx in grab_list(r.json()):
                    if not isinstance(fx, dict):
                        continue
                    cands = []
                    walk_teams(fx, cands)
                    for cid, cname in cands:
                        if match_team(team_name, cname):
                            return cid, cname
        except Exception:
            pass
    return None, team_name


@st.cache_data(ttl=1800, show_spinner=False)
def get_shooters_sportapi(team_name, league_id=None, mdate="", opponent_name="", hist_limit=10):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    log = []
    tid, res_name = resolve_team_id(base, hdr, team_name, league_id, mdate)
    if not tid:
        return [], False, f"Squadra {team_name} non trovata su SportAPI.", "nessun ID squadra"

    team_payload = None
    try:
        rt = requests.get(f"{base}/teams/{tid}", headers=hdr, timeout=15)
        if rt.status_code == 200 and isinstance(rt.json(), dict):
            team_payload = rt.json()
            t_obj = team_payload.get("team") if isinstance(team_payload.get("team"), dict) else team_payload
            if isinstance(t_obj, dict) and (t_obj.get("name") or t_obj.get("full_name")):
                res_name = str(t_obj.get("name") or t_obj.get("full_name"))
        else:
            log.append(f"/teams/{tid}->{rt.status_code}")
    except Exception as ex:
        log.append(f"/teams/{tid}->{ex}")

    roster = []
    seen_names = set()
    squad_raw = team_payload.get("squad") if isinstance(team_payload, dict) and isinstance(team_payload.get("squad"), list) else []
    if not squad_raw:
        try:
            rsq = requests.get(f"{base}/teams/{tid}/squad", headers=hdr, timeout=15)
            if rsq.status_code == 200:
                squad_raw = grab_list(rsq.json())
            else:
                log.append(f"/teams/{tid}/squad->{rsq.status_code}")
        except Exception as ex:
            log.append(f"/teams/{tid}/squad->{ex}")

    for item in squad_raw:
        if not isinstance(item, dict):
            continue
        pr = parse_roster_entry(item, res_name)
        if pr and norm(pr["player"]) not in seen_names:
            seen_names.add(norm(pr["player"]))
            roster.append(pr)

    if not roster:
        return [], False, f"Rosa non trovata per {res_name} (ID {tid}).", " | ".join(log[:6]) or "rosa vuota"

    rows = []
    stats_hits = 0
    for pl in roster[:16]:
        st_data, st_err = fetch_player_stats_endpoint(base, hdr, pl["player"], tid, pl.get("shirt"), hist_limit=hist_limit)
        if st_err:
            log.append(st_err)
        row = {
            "player": pl["player"],
            "role": st_data["role"] if (st_data and st_data.get("role") and st_data["role"] != "Ruolo N/D") else pl["role"],
            "team": pl["team"],
            "games_used": st_data["games_used"] if st_data else 0,
            "mins_played": st_data["mins_played"] if st_data else 0,
            "shots_on": st_data["shots_on"] if st_data else 0,
            "shots_total": st_data["shots_total"] if st_data else 0,
            "fouls_committed": st_data["fouls_committed"] if st_data else 0,
            "fouls_drawn": st_data["fouls_drawn"] if st_data else 0,
            "goals": st_data["goals"] if st_data else 0,
            "assists": st_data["assists"] if st_data else 0,
            "yellow": st_data["yellow"] if st_data else 0,
            "red": st_data["red"] if st_data else 0,
            "has_shots_on": st_data["has_shots_on"] if st_data else False,
            "has_shots_tot": st_data["has_shots_tot"] if st_data else False,
            "has_fouls_c": st_data["has_fouls_c"] if st_data else False,
            "has_fouls_d": st_data["has_fouls_d"] if st_data else False,
            "has_yel": st_data["has_yel"] if st_data else False,
            "has_red": st_data["has_red"] if st_data else False,
            "has_any": st_data["has_any"] if st_data else False,
            "avg_on": st_data["avg_on"] if st_data else 0.0,
            "avg_tot": st_data["avg_tot"] if st_data else 0.0,
            "avg_fc": st_data["avg_fc"] if st_data else 0.0,
            "avg_fd": st_data["avg_fd"] if st_data else 0.0,
            "avg_yel": st_data["avg_yel"] if st_data else 0.0,
            "avg_red": st_data["avg_red"] if st_data else 0.0,
        }
        if row["has_any"]:
            stats_hits += 1
        rows.append(row)

    rows.sort(key=SORT_OPTS["shots_total"][1], reverse=True)
    dbg_txt = f"Team ID: {tid} ({res_name}) | Giocatori: {len(rows)} (con storico: {stats_hits})" + (f" | {' | '.join(log[:4])}" if log else "")
    return rows, stats_hits > 0, None, dbg_txt


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_standings_data(league_id):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    r = requests.get(f"https://sportapi.ai/api/standings/{league_id}", headers=hdr, timeout=15)
    if r.status_code != 200:
        return [], None, f"Classifica non disponibile ({r.status_code})."
    payload = r.json() if isinstance(r.json(), dict) else {}
    season = payload.get("season") or ""
    raw_rows = grab_list(payload)
    out = []
    for idx, it in enumerate(raw_rows):
        if not isinstance(it, dict):
            continue
        t_obj = it.get("team") if isinstance(it.get("team"), dict) else {}
        t_name = str(t_obj.get("name") or it.get("team_name") or it.get("name") or f"Squadra {idx+1}")
        pos = _to_int(it.get("position") or it.get("rank")) or (idx + 1)
        pld = _to_int(it.get("played")) or 0
        won = _to_int(it.get("won")) or 0
        drw = _to_int(it.get("draw")) or 0
        lst = _to_int(it.get("lost")) or 0
        gf = _to_int(it.get("goals_for"))
        ga = _to_int(it.get("goals_against"))
        pts = _to_int(it.get("points"))
        form_items = it.get("form") if isinstance(it.get("form"), list) else []
        form_str = "".join(str(x.get("result") or "") for x in form_items if isinstance(x, dict))
        out.append({
            "Pos": pos,
            "Squadra": t_name,
            "G": pld,
            "V": won,
            "P": drw,
            "S": lst,
            "GF": gf if gf is not None else "N/D",
            "GS": ga if ga is not None else "N/D",
            "Pt": pts if pts is not None else "N/D",
            "Forma": form_str or "N/D",
        })
    return out, season, None


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_league_hub_data(league_id, date_str):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    out = {"teams_count": 0, "recent": [], "upcoming": [], "by_date": [], "leaders": []}

    try:
        rl = requests.get(f"{base}/leagues/{league_id}", headers=hdr, timeout=15)
        if rl.status_code == 200 and isinstance(rl.json(), dict):
            ld = rl.json()
            if isinstance(ld.get("teams"), list):
                out["teams_count"] = len(ld["teams"])
            for m in (ld.get("recent_results") or []):
                if isinstance(m, dict):
                    out["recent"].append(f"{m.get('date','')} | {m.get('home_team','')} {m.get('home_score','-')} - {m.get('away_score','-')} {m.get('away_team','')}")
            for m in (ld.get("upcoming_fixtures") or []):
                if isinstance(m, dict):
                    out["upcoming"].append(f"{m.get('date','')} | {m.get('home_team','')} vs {m.get('away_team','')}")
    except Exception:
        pass

    try:
        rd = requests.get(f"{base}/fixtures/date/{date_str}", headers=hdr, timeout=15)
        if rd.status_code == 200:
            for fx in grab_list(rd.json()):
                if isinstance(fx, dict) and str(fx.get("league_id") or "") == str(league_id):
                    st_lbl = fx.get("status") or ""
                    sc = f"{fx.get('home_score','-')} - {fx.get('away_score','-')}" if fx.get("home_score") is not None else "vs"
                    out["by_date"].append(f"{fx.get('home_team','')} {sc} {fx.get('away_team','')} [{st_lbl}]")
    except Exception:
        pass

    for ep, lbl, key_val in (
        ("topscorers", "Gol", "goals"),
        ("topassists", "Assist", "assists"),
        ("topcards", "Cartellini", "total_cards"),
    ):
        try:
            rr = requests.get(f"{base}/leagues/{league_id}/{ep}", headers=hdr, params={"limit": 5}, timeout=12)
            if rr.status_code == 200:
                for row in grab_list(rr.json())[:5]:
                    if isinstance(row, dict):
                        out["leaders"].append(f"[{lbl}] {row.get('player_name','')} ({row.get('team_name','')}) -> {row.get(key_val, 'N/D')}")
        except Exception:
            pass

    return out


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_h2h_data(team_a, team_b, league_id=None):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    id1, n1 = resolve_team_id(base, hdr, team_a, league_id)
    id2, n2 = resolve_team_id(base, hdr, team_b, league_id)
    if not id1 or not id2:
        return [], f"Impossibile trovare entrambi gli ID squadra ({team_a} / {team_b})."
    r = requests.get(f"{base}/fixtures/h2h/{id1}/{id2}", headers=hdr, timeout=15)
    if r.status_code != 200:
        return [], f"H2H non disponibile ({r.status_code})."
    items = []
    for fx in grab_list(r.json()):
        if isinstance(fx, dict):
            items.append(f"{fx.get('date','')} | {fx.get('home_team', n1)} {fx.get('home_score','-')} - {fx.get('away_score','-')} {fx.get('away_team', n2)} [{fx.get('status','')}]")
    return items, None


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_corners_home_away(league_id, date_str):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    dates = [date_str]
    try:
        d0 = datetime.date.fromisoformat(date_str[:10])
        for d in (-1, -2, -3, -4, -5):
            dates.append((d0 + datetime.timedelta(days=d)).isoformat())
    except Exception:
        pass

    fixture_ids = []
    for ds in dates[:6]:
        try:
            r = requests.get(f"{base}/fixtures/date/{ds}", headers=hdr, timeout=15)
            if r.status_code == 200:
                for fx in grab_list(r.json()):
                    if isinstance(fx, dict) and str(fx.get("league_id") or "") == str(league_id):
                        fid = fx.get("id") or fx.get("fixture_id")
                        if fid and fid not in fixture_ids:
                            fixture_ids.append(fid)
            if len(fixture_ids) >= 8:
                break
        except Exception:
            pass

    home_corners = []
    away_corners = []
    matches_with_corners = 0

    for fid in fixture_ids[:8]:
        try:
            rst = requests.get(f"{base}/fixtures/{fid}/stats", headers=hdr, timeout=12)
            if rst.status_code != 200:
                continue
            payload = rst.json() if isinstance(rst.json(), dict) else {}
            data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
            h_block = data.get("home") if isinstance(data.get("home"), dict) else {}
            a_block = data.get("away") if isinstance(data.get("away"), dict) else {}
            hc, h_ok = _pick_num([h_block], ("corners", "corner_kicks", "corners_total", "total_corners"))
            ac, a_ok = _pick_num([a_block], ("corners", "corner_kicks", "corners_total", "total_corners"))
            if h_ok or a_ok:
                matches_with_corners += 1
                if h_ok:
                    home_corners.append(hc)
                if a_ok:
                    away_corners.append(ac)
        except Exception:
            pass

    return {
        "fixtures_checked": len(fixture_ids[:8]),
        "matches_with_corners": matches_with_corners,
        "home_total": sum(home_corners) if home_corners else None,
        "home_avg": round(sum(home_corners) / len(home_corners), 2) if home_corners else None,
        "away_total": sum(away_corners) if away_corners else None,
        "away_avg": round(sum(away_corners) / len(away_corners), 2) if away_corners else None,
    }


def ask_ai(prompt):
    return client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    ).choices[0].message.content


def fmt_metric_lines(p, focus_mode):
    g = p.get("games_used", 0)
    g_lbl = f"{g} gare" if g > 0 else "0 gare"
    tot_s = f"**{p['shots_total']}** in {g_lbl} (**{p['avg_tot']}/g**)" if p.get("has_shots_tot") else "N/D"
    on_s = f"**{p['shots_on']}** in {g_lbl} (**{p['avg_on']}/g**)" if p.get("has_shots_on") else "N/D"
    fc_s = f"**{p['fouls_committed']}** in {g_lbl} (**{p['avg_fc']}/g**)" if p.get("has_fouls_c") else "N/D"
    fd_s = f"**{p['fouls_drawn']}** in {g_lbl} (**{p['avg_fd']}/g**)" if p.get("has_fouls_d") else "N/D"
    yel_s = f"**{p['yellow']}** in {g_lbl} (**{p['avg_yel']}/g**)" if p.get("has_yel") else "N/D"
    red_s = f"**{p['red']}** in {g_lbl} (**{p['avg_red']}/g**)" if p.get("has_red") else "N/D"

    shots_line = f"🎯 **Tiri totali:** {tot_s}  |  **Tiri in porta:** {on_s}"
    fouls_line = f"🛡️ **Falli/Contrasti:** {fc_s}  |  **Falli subiti:** {fd_s}"
    cards_line = f"🟨 **Ammonizioni:** {yel_s}  |  🟥 **Espulsioni:** {red_s}"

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
        st.caption("ℹ️ SportAPI non ha restituito partite/statistiche in `/api/players/stats` per questa squadra al momento.")

    top = filtered[0]
    qt = f"Quota: **{top['odd']:.2f}** ({top['line']} - {top['bookmaker']})" if top.get("odd") else "Quota: N/D"
    if focus_mode == "fouls":
        st.success(f"Top ({top['role']}): **{top['player']}** | Falli/Contrasti: **{top['avg_fc']}**/g ({top['fouls_committed']}) · Subiti: **{top['avg_fd']}**/g ({top['fouls_drawn']}) | {qt}")
    elif focus_mode == "cards":
        st.success(f"Top ({top['role']}): **{top['player']}** | Gialli: **{top['avg_yel']}**/g ({top['yellow']}) · Rossi: **{top['avg_red']}**/g ({top['red']}) | {qt}")
    else:
        st.success(f"Top ({top['role']}): **{top['player']}** | Tiri tot: **{top['avg_tot']}**/g ({top['shots_total']} in {top['games_used']}g) · In porta: **{top['avg_on']}**/g | {qt}")

    for i, p in enumerate(filtered):
        with st.container(border=True):
            qs = f"**Quota: {p['odd']:.2f}** ({p['line']} - {p['bookmaker']})" if p.get("odd") else "Quota: N/D"
            st.write(f"**{i+1}. {p['player']}** — *{p['role']}* ({p['games_used']} gare · {p['mins_played']} min) | {qs}")
            main_l, extra_l = fmt_metric_lines(p, focus_mode)
            st.markdown(main_l)
            if extra_l:
                st.caption(extra_l)
            if st.button("Analizza rischio giocatore con IA", key=f"aip_{tag}_{i}_{p['player']}"):
                with st.spinner("Analisi IA in corso..."):
                    st.markdown(ask_ai(
                        f"Analizza in 3 punti brevi in italiano questo giocatore ({p['role']}) focalizzandoti su '{FOCUS_MODES.get(focus_mode, 'Tutto')}': "
                        f"{league_s} | {match_s} | {p['player']} ({p['team']}) | Gare: {p['games_used']}, Minuti: {p['mins_played']} | "
                        f"Tiri totali: {p['shots_total']} ({p['avg_tot']}/g, disp={p['has_shots_tot']}), "
                        f"Tiri in porta: {p['shots_on']} ({p['avg_on']}/g, disp={p['has_shots_on']}) | "
                        f"Falli/Contrasti: {p['fouls_committed']} ({p['avg_fc']}/g, disp={p['has_fouls_c']}), "
                        f"Falli subiti: {p['fouls_drawn']} ({p['avg_fd']}/g, disp={p['has_fouls_d']}) | "
                        f"Gialli: {p['yellow']} ({p['avg_yel']}/g, disp={p['has_yel']}), Rossi: {p['red']} ({p['avg_red']}/g, disp={p['has_red']}) | "
                        f"Quota Over: {p['odd'] or 'N/D'} ({p.get('line') or 'N/D'}). "
                        "Indica: 1) Media storica e soglie Over raggiungibili (segnalando i campi N/D), 2) Coerenza con la quota, 3) Sintesi prudente."
                    ))


def run():
    league_name = st.selectbox("Campionato / Coppa", list(LEAGUES.keys()))
    sk, league_id = LEAGUES[league_name]

    t1, t2, t3, t4, t5 = st.tabs([
        "1. Quote & Esito",
        "2. Giocatori (Tiri/Falli/Cartellini)",
        "3. Classifica",
        "4. Campionati, Risultati & H2H",
        "5. Corner Casa/Trasferta",
    ])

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
        st.write("Casella dedicata ai giocatori: scegli **Tiri**, **Falli e Contrasti**, **Ammonizioni ed Espulsioni** oppure **Tutte le voci giocatore**.")
        c1, c2, c3 = st.columns(3)
        with c1:
            focus_mode = st.selectbox("Casella metrica", list(FOCUS_MODES.keys()), format_func=lambda k: FOCUS_MODES[k])
        with c2:
            skey = st.selectbox("Ordina per", list(SORT_OPTS.keys()), format_func=lambda k: SORT_OPTS[k][0])
        with c3:
            bfp = st.text_input("Filtro Bookmaker", value="Tutti", key="bfp")

        c4, c5 = st.columns(2)
        with c4:
            hist_limit = st.slider("Partite storiche da analizzare", 1, 20, 10)
        with c5:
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
            if st.button("Interroga Giocatori (Tiri, Falli, Cartellini & Over)", type="primary", use_container_width=True):
                ht, at, eid, mdate = ch.get("home_team", ""), ch.get("away_team", ""), ch.get("id", ""), str(ch.get("commence_time", ""))[:10]
                with st.spinner("Interrogazione dati giocatori in corso..."):
                    hl, rh, eh, dh = get_shooters_sportapi(ht, league_id, mdate, at, hist_limit=hist_limit)
                    al, ra, ea, da = get_shooters_sportapi(at, league_id, mdate, ht, hist_limit=hist_limit)
                    omap, eodd = get_player_odds(sk, eid, bfp)

                st.session_state.update({
                    "p_raw_home": hl, "p_raw_away": al,
                    "p_rh": rh, "p_ra": ra,
                    "p_ht": ht, "p_at": at,
                    "p_eh": eh, "p_ea": ea,
                    "p_dh": dh, "p_da": da,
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

            if st.session_state.get("p_eodd"):
                st.info(st.session_state["p_eodd"])
            c1, c2 = st.columns(2)
            with c1:
                render_col(f"🏠 Casa: {st.session_state.get('p_ht', 'Squadra Casa')}", home_ready, st.session_state.get("p_rh", False), st.session_state.get("p_eh"), st.session_state.get("p_dh"), st.session_state.get("p_match", ""), st.session_state.get("p_league", ""), "home", only_over, focus_mode)
            with c2:
                render_col(f"✈️ Trasferta: {st.session_state.get('p_at', 'Squadra Trasferta')}", away_ready, st.session_state.get("p_ra", False), st.session_state.get("p_ea"), st.session_state.get("p_da"), st.session_state.get("p_match", ""), st.session_state.get("p_league", ""), "away", only_over, focus_mode)

    with t3:
        st.write("Casella classifica e forma recente della competizione selezionata.")
        if st.button("Interroga Classifica Campionato", type="primary", use_container_width=True):
            with st.spinner("Caricamento classifica..."):
                st_rows, st_season, st_err = fetch_standings_data(league_id)
            st.session_state.update({"st_rows": st_rows, "st_season": st_season, "st_err": st_err, "st_league": league_name})

        if st.session_state.get("st_err"):
            st.warning(st.session_state["st_err"])
        elif st.session_state.get("st_rows"):
            s_lbl = f" ({st.session_state['st_season']})" if st.session_state.get("st_season") else ""
            st.subheader(f"Classifica {st.session_state.get('st_league', league_name)}{s_lbl}")
            st.dataframe(st.session_state["st_rows"], use_container_width=True, hide_index=True)

    with t4:
        st.write("Casella campionati, risultati recenti, partite del giorno e scontri diretti (H2H).")
        ref_date = st.date_input("Data riferimento risultati/partite", value=datetime.date.today(), key="hub_date")
        c1, c2 = st.columns(2)
        with c1:
            t_h2h_1 = st.text_input("Squadra 1 (H2H)", value="", placeholder="Es. Arsenal o Inter")
        with c2:
            t_h2h_2 = st.text_input("Squadra 2 (H2H)", value="", placeholder="Es. Liverpool o Milan")

        if st.button("Interroga Dati Campionato & Risultati", type="primary", use_container_width=True):
            with st.spinner("Caricamento dati campionato e risultati..."):
                hub_d = fetch_league_hub_data(league_id, ref_date.isoformat())
                h2h_list, h2h_err = ([], None)
                if t_h2h_1.strip() and t_h2h_2.strip():
                    h2h_list, h2h_err = fetch_h2h_data(t_h2h_1.strip(), t_h2h_2.strip(), league_id)
            st.session_state.update({"hub_d": hub_d, "h2h_list": h2h_list, "h2h_err": h2h_err})

        if "hub_d" in st.session_state:
            hd = st.session_state["hub_d"]
            st.caption(f"Squadre censite nella competizione: {hd.get('teams_count', 0)}")
            if hd.get("by_date"):
                st.markdown("**Partite / Risultati nella data selezionata:**")
                for line in hd["by_date"][:20]:
                    st.write(f"- {line}")
            if hd.get("recent"):
                st.markdown("**Risultati recenti competizione:**")
                for line in hd["recent"][:10]:
                    st.write(f"- {line}")
            if hd.get("upcoming"):
                st.markdown("**Prossime partite competizione:**")
                for line in hd["upcoming"][:10]:
                    st.write(f"- {line}")
            if hd.get("leaders"):
                st.markdown("**Top marcatori / assist / cartellini:**")
                for line in hd["leaders"]:
                    st.write(f"- {line}")
            if st.session_state.get("h2h_err"):
                st.warning(st.session_state["h2h_err"])
            elif st.session_state.get("h2h_list"):
                st.markdown("**Scontri diretti (H2H):**")
                for line in st.session_state["h2h_list"][:10]:
                    st.write(f"- {line}")

    with t5:
        st.write("Casella dedicata ai **corner in casa e fuori casa** calcolati sulle gare disponibili della competizione.")
        c_date = st.date_input("Data base per ricerca corner", value=datetime.date.today(), key="c_date")
        if st.button("Interroga Corner Casa / Trasferta", type="primary", use_container_width=True):
            with st.spinner("Calcolo corner casa e trasferta..."):
                c_res = fetch_corners_home_away(league_id, c_date.isoformat())
            st.session_state["c_res"] = c_res

        if "c_res" in st.session_state:
            cr = st.session_state["c_res"]
            st.caption(f"Partite controllate: {cr['fixtures_checked']} | Con dato corner esposto: {cr['matches_with_corners']}")
            col_h, col_a = st.columns(2)
            with col_h:
                h_avg_s = f"{cr['home_avg']}/gara" if cr["home_avg"] is not None else "N/D"
                h_tot_s = f"Totale: {cr['home_total']}" if cr["home_total"] is not None else "Totale: N/D"
                st.metric("🏠 Corner Casa (media)", h_avg_s, h_tot_s)
            with col_a:
                a_avg_s = f"{cr['away_avg']}/gara" if cr["away_avg"] is not None else "N/D"
                a_tot_s = f"Totale: {cr['away_total']}" if cr["away_total"] is not None else "Totale: N/D"
                st.metric("✈️ Corner Trasferta (media)", a_avg_s, a_tot_s)


try:
    run()
except Exception as e:
    st.error(f"Errore runtime: {e}")

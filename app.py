import datetime
import requests
import streamlit as st

ROLE_MAP = {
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

LEAGUE_HINTS = {
    "soccer_italy_serie_a": ("serie a", "italy"),
    "soccer_epl": ("premier league", "england"),
    "soccer_spain_la_liga": ("la liga", "laliga", "spain"),
    "soccer_germany_bundesliga": ("bundesliga", "germany"),
    "soccer_france_ligue_one": ("ligue 1", "france"),
    "soccer_uefa_champs_league": ("champions league", "uefa"),
    "soccer_uefa_europa_league": ("europa league", "uefa"),
    "soccer_uefa_europa_conference_league": ("conference league", "uefa"),
}


def norm(s):
    return " ".join((s or "").lower().replace("-", " ").replace(".", " ").split())


def fmt_role(raw_pos):
    if not raw_pos:
        return "Ruolo N/D"
    low = str(raw_pos).strip().lower()
    return ROLE_MAP.get(low, str(raw_pos).strip().title())


def match_team(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    skip = {"calcio", "club", "fc", "ac", "as", "ss", "us", "ssc"}
    sa = {w for w in na.split() if len(w) > 2 and w not in skip}
    sb = {w for w in nb.split() if len(w) > 2 and w not in skip}
    return bool(sa and sb and (sa & sb))


def grab_list(p):
    if isinstance(p, list):
        return p
    if isinstance(p, dict):
        for k in ("data", "response", "leagues", "fixtures", "matches", "standings", "table", "squad", "players", "items", "results"):
            if isinstance(p.get(k), list):
                return p[k]
    return []


def walk_dict_teams(obj, out):
    if isinstance(obj, list):
        for it in obj:
            walk_dict_teams(it, out)
    elif isinstance(obj, dict):
        t = obj.get("team") if isinstance(obj.get("team"), dict) else None
        if t and (t.get("id") or t.get("team_id")) and (t.get("name") or t.get("team_name")):
            out.append((t.get("id") or t.get("team_id"), str(t.get("name") or t.get("team_name"))))
        for hk in ("home_team", "home", "away_team", "away"):
            ht = obj.get(hk)
            if isinstance(ht, dict) and (ht.get("id") or ht.get("team_id")) and (ht.get("name") or ht.get("team_name")):
                out.append((ht.get("id") or ht.get("team_id"), str(ht.get("name") or ht.get("team_name"))))
        if not t and (obj.get("id") or obj.get("team_id")) and (obj.get("name") or obj.get("team_name")) and any(
            k in obj for k in ("logo", "crest", "country", "code", "short_name", "rank", "position", "points")
        ):
            out.append((obj.get("id") or obj.get("team_id"), str(obj.get("name") or obj.get("team_name"))))
        for v in obj.values():
            if isinstance(v, (list, dict)):
                walk_dict_teams(v, out)


def _to_int(val):
    if val is None or isinstance(val, bool):
        return 0
    if isinstance(val, (int, float)):
        return int(val)
    try:
        return int(float(str(val).strip()))
    except Exception:
        return 0


def _pick_int(dicts, keys):
    for d in dicts:
        if not isinstance(d, dict):
            continue
        for k in keys:
            if k in d and d[k] is not None:
                v = _to_int(d[k])
                if v != 0 or d[k] in (0, "0"):
                    return v
    return 0


def find_league_ids(base, hdr, sk, log):
    hints = LEAGUE_HINTS.get(sk, ())
    if not hints:
        return []
    try:
        r = requests.get(f"{base}/leagues", headers=hdr, timeout=15)
        if r.status_code != 200:
            log.append(f"/leagues->{r.status_code}")
            return []
        ids = []
        for it in grab_list(r.json()):
            if not isinstance(it, dict):
                continue
            lg = it.get("league") if isinstance(it.get("league"), dict) else it
            lid = lg.get("id") or lg.get("league_id") or it.get("id")
            lname = norm(f"{lg.get('name', '')} {lg.get('country', '')} {it.get('country', '')}")
            if lid and any(h in lname for h in hints) and lid not in ids:
                ids.append(lid)
        log.append(f"/leagues->ok({len(ids)} match)")
        return ids[:3]
    except Exception as ex:
        log.append(f"/leagues->{ex}")
        return []


def parse_player_full(rec, team, yr):
    po = rec.get("player") if isinstance(rec.get("player"), dict) else rec
    st_raw = rec.get("statistics") or rec.get("stats") or rec

    games = 0
    shots_on = 0
    shots_total = 0
    fouls_committed = 0
    fouls_drawn = 0
    goals = 0
    assists = 0
    yellow = 0
    red = 0
    pos = po.get("position") or rec.get("position")

    blocks = st_raw if isinstance(st_raw, list) else ([st_raw] if isinstance(st_raw, dict) else [])
    for s in blocks:
        if not isinstance(s, dict):
            continue
        go = s.get("games") if isinstance(s.get("games"), dict) else {}
        sho = s.get("shots") if isinstance(s.get("shots"), dict) else {}
        fo = s.get("fouls") if isinstance(s.get("fouls"), dict) else {}
        go_al = s.get("goals") if isinstance(s.get("goals"), dict) else {}
        ca = s.get("cards") if isinstance(s.get("cards"), dict) else {}

        pos = pos or go.get("position") or s.get("position")
        games += _pick_int([go, s, rec], ("appearences", "appearances", "games", "matches", "played"))
        shots_on += _pick_int([sho, s, rec], ("on", "shots_on_target", "shotsOnTarget", "on_target"))
        shots_total += _pick_int([sho, s, rec], ("total", "shots_total", "shotsTotal", "shots"))
        fouls_committed += _pick_int([fo, s, rec], ("committed", "fouls_committed", "foulsCommitted", "fouls"))
        fouls_drawn += _pick_int([fo, s, rec], ("drawn", "fouls_drawn", "foulsDrawn", "was_fouled"))
        goals += _pick_int([go_al, s, rec], ("total", "goals", "scored"))
        assists += _pick_int([go_al, s, rec], ("assists", "assist"))
        yellow += _pick_int([ca, s, rec], ("yellow", "yellow_cards", "yellowCards"))
        red += _pick_int([ca, s, rec], ("red", "red_cards", "redCards"))

    avg_on = round(shots_on / games, 2) if games > 0 else 0.0
    avg_tot = round(shots_total / games, 2) if games > 0 else 0.0
    avg_fc = round(fouls_committed / games, 2) if games > 0 else 0.0
    avg_fd = round(fouls_drawn / games, 2) if games > 0 else 0.0

    return {
        "id": po.get("id") or rec.get("id"),
        "player": str(po.get("name") or rec.get("player_name") or rec.get("name") or "Giocatore"),
        "role": fmt_role(pos),
        "team": team,
        "season": yr,
        "games": games,
        "shots_on": shots_on,
        "shots_total": shots_total,
        "fouls_committed": fouls_committed,
        "fouls_drawn": fouls_drawn,
        "goals": goals,
        "assists": assists,
        "yellow": yellow,
        "red": red,
        "avg": avg_on,
        "avg_shots_total": avg_tot,
        "avg_fouls_committed": avg_fc,
        "avg_fouls_drawn": avg_fd,
    }


@st.cache_data(ttl=1800, show_spinner=False)
def get_shooters_sportapi(team_name, api_key, sk="", mdate=""):
    hdr = {"X-Api-Key": (api_key or "").strip()}
    base = "https://sportapi.ai/api"
    log, tid, res_name = [], None, team_name
    today = datetime.date.today()

    for lid in find_league_ids(base, hdr, sk, log):
        try:
            r = requests.get(f"{base}/standings/{lid}", headers=hdr, timeout=15)
            if r.status_code == 200:
                cands = []
                walk_dict_teams(r.json(), cands)
                for cid, cname in cands:
                    if match_team(team_name, cname):
                        tid, res_name = cid, cname
                        break
            else:
                log.append(f"/standings/{lid}->{r.status_code}")
            if tid:
                break
        except Exception as ex:
            log.append(f"/standings/{lid}->{ex}")

    if not tid:
        dates = []
        if mdate and len(str(mdate)) >= 10:
            try:
                d0 = datetime.date.fromisoformat(str(mdate)[:10])
                dates = [(d0 + datetime.timedelta(days=d)).isoformat() for d in (-1, 0, 1, 2)]
            except Exception:
                pass
        for d in (-2, -1, 0, 1, 2, 3):
            ds = (today + datetime.timedelta(days=d)).isoformat()
            if ds not in dates:
                dates.append(ds)
        for ds in dates[:6]:
            try:
                r = requests.get(f"{base}/fixtures/date/{ds}", headers=hdr, timeout=15)
                if r.status_code in (401, 403):
                    return [], f"Chiave SportAPI non valida ({r.status_code}).", r.text[:200]
                if r.status_code == 200:
                    cands = []
                    walk_dict_teams(r.json(), cands)
                    for cid, cname in cands:
                        if match_team(team_name, cname):
                            tid, res_name = cid, cname
                            break
                else:
                    log.append(f"/fixtures/date/{ds}->{r.status_code}")
                if tid:
                    break
            except Exception as ex:
                log.append(f"/fixtures/date/{ds}->{ex}")

    if not tid:
        return [], f"Squadra {team_name} non trovata su SportAPI.", " | ".join(log[:8]) or "nessun ID"

    rows = []
    for path in (f"/teams/{tid}/squad", f"/teams/{tid}/players/statistics", f"/teams/{tid}"):
        try:
            r = requests.get(f"{base}{path}", headers=hdr, timeout=15)
            if r.status_code != 200:
                log.append(f"{path}->{r.status_code}")
                continue
            lst = grab_list(r.json())
            if not lst and isinstance(r.json(), dict):
                obj = r.json().get("data") or r.json().get("response") or r.json()
                if isinstance(obj, dict) and isinstance(obj.get("squad"), list):
                    lst = obj["squad"]
            parsed = [parse_player_full(x, res_name, today.year) for x in lst if isinstance(x, dict)]
            if parsed:
                rows = parsed
                break
        except Exception as ex:
            log.append(f"{path}->{ex}")

    if not rows:
        return [], f"Nessun giocatore in rosa trovato su SportAPI per {res_name}.", " | ".join(log[:8]) or "rosa vuota"

    rows.sort(key=lambda x: (x["avg"], x["shots_on"], x["games"]), reverse=True)
    return rows, None, ""
    import requests
import streamlit as st
from groq import Groq
from sportapi_client import get_shooters_sportapi, norm

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")
st.title("⚽ QuotaRadar")
st.caption("Scanner quote, selezione esiti, esito più probabile IA, Over giocatori, tiri e falli.")

try:
    GROQ_KEY = st.secrets["GROQ_API_KEY"]
    ODDS_KEY = st.secrets["ODDS_API_KEY"]
    SPORTAPI_KEY = st.secrets["SPORTAPI_KEY"]
except Exception as e:
    st.error(f"Errore Secrets: {e}")
    st.stop()

client = Groq(api_key=GROQ_KEY)

LEAGUES = {
    "Serie A": "soccer_italy_serie_a",
    "Premier League": "soccer_epl",
    "LaLiga": "soccer_spain_la_liga",
    "Bundesliga": "soccer_germany_bundesliga",
    "Ligue 1": "soccer_france_ligue_one",
    "Champions League": "soccer_uefa_champs_league",
    "Europa League": "soccer_uefa_europa_league",
    "Conference League": "soccer_uefa_europa_conference_league",
}

ALL_MARKETS = {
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

SORT_OPTIONS = {
    "avg": ("Media Tiri in Porta", lambda x: (x["avg"], x["shots_on"], x["games"])),
    "shots_total": ("Tiri Totali (media)", lambda x: (x["avg_shots_total"], x["shots_total"], x["games"])),
    "fouls_committed": ("Falli Fatti (media)", lambda x: (x["avg_fouls_committed"], x["fouls_committed"], x["games"])),
    "fouls_drawn": ("Falli Subiti (media)", lambda x: (x["avg_fouls_drawn"], x["fouls_drawn"], x["games"])),
}


def fmt_outcome(mkt, name, point, desc, home, away):
    sn = str(name or "")
    low = sn.lower()
    if mkt in ("h2h", "h2h_h1"):
        suf = " (1°T)" if mkt == "h2h_h1" else ""
        if sn == home:
            return f"1 - Vittoria {home}{suf}"
        if sn == away:
            return f"2 - Vittoria {away}{suf}"
        if low == "draw":
            return f"X - Pareggio{suf}"
        return f"{sn}{suf}"
    if mkt == "double_chance":
        return f"DC {sn}"
    if mkt == "btts":
        return f"Gol/NoGol: {sn}"
    if mkt == "correct_score":
        return f"Risultato Esatto {sn}"
    if mkt in ("totals", "totals_h1", "alternate_corners", "h1_corners"):
        u = (
            "Angoli 1°T"
            if mkt == "h1_corners"
            else ("Angoli" if mkt == "alternate_corners" else ("Gol 1°T" if mkt == "totals_h1" else "Gol"))
        )
        side = "Over" if low == "over" else ("Under" if low == "under" else sn)
        return f"{side} {point} {u}" if point is not None else f"{side} {u}"
    if mkt == "player_shots_on_target":
        return f"{desc or sn} - {sn} {point} tiri in porta".strip()
    return f"{sn} ({point})" if point is not None else sn


def fetch_odds_events(sport_key, markets_list):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds"
    params = {"apiKey": ODDS_KEY, "regions": "eu,uk", "markets": ",".join(markets_list), "oddsFormat": "decimal"}
    r = requests.get(url, params=params, timeout=25)
    if r.status_code == 422:
        fb = [m for m in markets_list if m in ("h2h", "totals")] or ["h2h"]
        params["markets"] = ",".join(fb)
        r = requests.get(url, params=params, timeout=25)
    if r.status_code != 200:
        return None, [], f"Errore API Quote ({r.status_code}): {r.text}"
    raw_ev = r.json()
    bookies = sorted({bk.get("title") for ev in raw_ev for bk in ev.get("bookmakers", []) if bk.get("title")})
    return raw_ev, bookies, None


def filter_matches(raw_ev, sel_mkts, bookie_filter, min_o, max_o):
    out = []
    bn = norm(bookie_filter) if bookie_filter and bookie_filter != "Tutti" else ""
    for ev in raw_ev or []:
        home, away = ev.get("home_team", ""), ev.get("away_team", "")
        picks = {}
        for bk in ev.get("bookmakers", []):
            bname = bk.get("title", "Bookmaker")
            if bn and bn not in norm(bname):
                continue
            for m in bk.get("markets", []):
                mkey = m.get("key", "")
                if sel_mkts and mkey not in sel_mkts:
                    continue
                for o in m.get("outcomes", []):
                    price = o.get("price")
                    if price is None:
                        continue
                    odd = float(price)
                    if min_o <= odd <= max_o:
                        lbl = fmt_outcome(mkey, o.get("name", ""), o.get("point"), o.get("description", ""), home, away)
                        if lbl not in picks or odd > picks[lbl]["odd"]:
                            picks[lbl] = {"pick": lbl, "odd": odd, "prob": round(100.0 / odd, 1), "bookmaker": bname}
        if picks:
            ordered = sorted(picks.values(), key=lambda x: x["prob"], reverse=True)
            out.append({"id": ev.get("id", ""), "match": f"{home} vs {away}", "commence": ev.get("commence_time", ""), "picks": ordered})
    return out


def get_events(sport_key):
    r = requests.get(f"https://api.the-odds-api.com/v4/sports/{sport_key}/events", params={"apiKey": ODDS_KEY}, timeout=20)
    if r.status_code != 200:
        return None, f"Errore partite ({r.status_code}): {r.text}"
    return r.json(), None


def get_player_odds_map(sport_key, event_id, bookie_filter="Tutti"):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
    r = requests.get(
        url,
        params={"apiKey": ODDS_KEY, "regions": "eu,uk,us", "markets": "player_shots_on_target", "oddsFormat": "decimal"},
        timeout=20,
    )
    if r.status_code != 200:
        return {}, f"Quote tiri in porta non disponibili ({r.status_code})."
    bn = norm(bookie_filter) if bookie_filter and bookie_filter != "Tutti" else ""
    mp = {}
    for bk in r.json().get("bookmakers", []):
        bname = bk.get("title", "Bookmaker")
        if bn and bn not in norm(bname):
            continue
        for m in bk.get("markets", []):
            if m.get("key") != "player_shots_on_target":
                continue
            for o in m.get("outcomes", []):
                pname = o.get("description") or o.get("name", "")
                side, point, price = o.get("name", ""), o.get("point"), o.get("price")
                if not pname or price is None:
                    continue
                odd = float(price)
                k = norm(pname)
                is_over = str(side).lower() == "over"
                line = f"{side} {point} in porta".strip() if point is not None else side
                cur = mp.get(k)
                if cur is None or (is_over and not cur["is_over"]) or (is_over == cur["is_over"] and odd > cur["odd"]):
                    mp[k] = {"line": line, "odd": odd, "bookmaker": bname, "is_over": is_over}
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
    last = parts[-1]
    best, best_sc = None, 0
    for k, v in mp.items():
        kt = k.split()
        sc = (2 if last in kt else 0) + sum(1 for p in parts if p in kt)
        if sc > best_sc:
            best_sc, best = sc, v
    return best if best_sc >= 2 else None


def ask_ai(prompt):
    res = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    )
    return res.choices[0].message.content


def ai_most_probable(league_name, match_name, picks):
    lines = "\n".join(f"- {p['pick']} | Quota: {p['odd']:.2f} | Prob. implicita: {p['prob']}% | {p['bookmaker']}" for p in picks)
    return ask_ai(
        f"Analizza questi esiti disponibili ed estrai UN SOLO risultato principale più probabile da valutare.\n"
        f"Competizione: {league_name}\nPartita: {match_name}\nEsiti:\n{lines}\n"
        "Rispondi in italiano in 3 punti brevi: 1) Esito più probabile (uno solo), 2) Motivazione, 3) Rischio principale."
    )


def render_team_column(title_prefix, team_players, err_msg, dbg_msg, match_str, league_str, side_tag, only_over):
    st.subheader(title_prefix)
    if err_msg:
        st.warning(err_msg)
    if dbg_msg:
        with st.expander("Dettaglio risposta SportAPI"):
            st.code(dbg_msg)

    filtered = [p for p in (team_players or []) if (not only_over or p.get("is_over"))]
    if not filtered:
        st.info("Nessun giocatore disponibile con i filtri attivi.")
        return

    top = filtered[0]
    q_top = f"Quota: **{top['odd']:.2f}** ({top['line']} - {top['bookmaker']})" if top.get("odd") else "Quota: N/D"
    st.success(
        f"Top ({top['role']}): **{top['player']}** | "
        f"Tir. in porta: **{top['avg']}**/g ({top['shots_on']}) | "
        f"Tir. tot: **{top['avg_shots_total']}**/g ({top['shots_total']}) | "
        f"Falli F/S: **{top['fouls_committed']}/{top['fouls_drawn']}** | {q_top}"
    )

    for idx, p in enumerate(filtered):
        with st.container(border=True):
            q_str = f"**Quota: {p['odd']:.2f}** ({p['line']} - {p['bookmaker']})" if p.get("odd") else "Quota: N/D"
            st.write(
                f"**{idx + 1}. {p['player']}** — *{p['role']}* | "
                f"Tir. in porta: **{p['avg']}**/g ({p['shots_on']}/{p['games']}) | "
                f"Tir. tot: **{p['avg_shots_total']}**/g ({p['shots_total']}) | {q_str}"
            )
            st.caption(
                f"Falli fatti: **{p['fouls_committed']}** ({p['avg_fouls_committed']}/g) · "
                f"Falli subiti: **{p['fouls_drawn']}** ({p['avg_fouls_drawn']}/g) · "
                f"Gol/Ass: {p['goals']}/{p['assists']} · Cartellini G/R: {p['yellow']}/{p['red']}"
            )
            if st.button("Analizza rischio giocatore con IA", key=f"aip_{side_tag}_{idx}_{p['player']}"):
                with st.spinner("Analisi IA in corso..."):
                    st.markdown(ask_ai(
                        f"Analizza in 3 punti brevi in italiano questo giocatore ({p['role']}): "
                        f"{league_str} | {match_str} | {p['player']} ({p['team']}) | "
                        f"Tiri in porta: {p['avg']}/g ({p['shots_on']} in {p['games']} gare), "
                        f"Tiri totali: {p['shots_total']}, Falli fatti/subiti: {p['fouls_committed']}/{p['fouls_drawn']} | "
                        f"Quota: {p['odd'] or 'N/D'} ({p.get('line') or 'N/D'}). "
                        "Indica: 1) Rischio statistico, 2) Coerenza media/Over/quota, 3) Sintesi prudente."
                    ))


def run():
    league_name = st.selectbox("Campionato / Coppa", list(LEAGUES.keys()))
    sport_key = LEAGUES[league_name]
    tab1, tab2 = st.tabs(["Scanner Quote & Esito", "Giocatori (Over, Tiri & Falli)"])

    with tab1:
        sel_mkts = st.multiselect(
            "Mercati da cercare",
            list(ALL_MARKETS.keys()),
            default=["h2h", "totals"],
            format_func=lambda x: ALL_MARKETS.get(x, x),
        )
        c1, c2 = st.columns(2)
        with c1:
            min_o, max_o = st.slider("Fascia Quota", 1.01, 10.00, (1.10, 1.25), 0.01)
        with c2:
            bookie_choice = st.text_input("Filtro Bookmaker (es. Tutti, Pinnacle, Unibet)", value="Tutti")

        if st.button("Cerca partite e esito consigliato", type="primary", use_container_width=True):
            if not sel_mkts:
                st.warning("Seleziona almeno un mercato.")
            else:
                with st.spinner("Scansione quote in corso..."):
                    raw_ev, b_list, err = fetch_odds_events(sport_key, sel_mkts)
                st.session_state.update({
                    "raw_ev": raw_ev, "b_list": b_list, "m_err": err,
                    "m_league": league_name, "m_mkts": sel_mkts,
                    "m_bookie": bookie_choice, "m_min": min_o, "m_max": max_o,
                })

        if st.session_state.get("m_err"):
            st.error(st.session_state["m_err"])
        elif "raw_ev" in st.session_state:
            b_avail = st.session_state.get("b_list") or []
            if b_avail:
                st.caption("Bookmaker presenti: " + ", ".join(b_avail[:12]))
            matches = filter_matches(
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
                    lbl_map = {f"{p['pick']} (@ {p['odd']:.2f} - {p['prob']}%)": p for p in ev["picks"]}
                    all_lbls = list(lbl_map.keys())
                    chosen_lbls = st.multiselect(
                        "Scegli gli esiti da visualizzare",
                        options=all_lbls,
                        default=all_lbls[:1],
                        key=f"sel_{i}_{ev['id']}",
                    )

                    if st.button("Estrai esito più probabile con IA", key=f"best_{i}_{ev['id']}"):
                        with st.spinner("Analisi IA in corso..."):
                            st.session_state[f"best_txt_{i}_{ev['id']}"] = ai_most_probable(
                                st.session_state.get("m_league", ""),
                                ev["match"],
                                ev["picks"],
                            )
                    if st.session_state.get(f"best_txt_{i}_{ev['id']}"):
                        st.info(st.session_state[f"best_txt_{i}_{ev['id']}"])

                    for j, pk in enumerate([lbl_map[x] for x in chosen_lbls if x in lbl_map]):
                        st.success(
                            f"Esito: **{pk['pick']}** | Quota: **{pk['odd']:.2f}** "
                            f"({pk['bookmaker']}) | Prob. implicita: **{pk['prob']}%**"
                        )
                        if st.button("Analizza rischio con IA", key=f"risk_{i}_{j}_{ev['id']}"):
                            with st.spinner("Analisi IA in corso..."):
                                st.markdown(ask_ai(
                                    f"Analizza in 3 punti brevi in italiano: {st.session_state.get('m_league','')} | "
                                    f"{ev['match']} | {pk['pick']} @ {pk['odd']:.2f}. Indica: 1) Rischio, 2) Fattori chiave, 3) Sintesi prudente."
                                ))

    with tab2:
        st.write("Giocatori divisi tra Casa e Trasferta con ruolo, quota Over, tiri in porta, tiri totali, falli fatti e falli subiti.")
        c1, c2 = st.columns(2)
        with c1:
            b_filter_p = st.text_input("Filtro Bookmaker Giocatori", value="Tutti", key="bfp")
        with c2:
            sort_key = st.selectbox(
                "Ordina per",
                list(SORT_OPTIONS.keys()),
                format_func=lambda k: SORT_OPTIONS[k][0],
            )
        only_over = st.checkbox("Mostra solo giocatori con quota Over disponibile", value=False)

        if st.button("Carica partite della competizione", use_container_width=True):
            with st.spinner("Caricamento calendario..."):
                ev_list, ev_err = get_events(sport_key)
            st.session_state.update({"ev_list": ev_list or [], "ev_err": ev_err})

        if st.session_state.get("ev_err"):
            st.error(st.session_state["ev_err"])
        elif st.session_state.get("ev_list"):
            ev_map = {
                f"{e.get('home_team')} vs {e.get('away_team')} ({str(e.get('commence_time', ''))[:10]})": e
                for e in st.session_state["ev_list"]
            }
            sel_ev = st.selectbox("Seleziona la partita", list(ev_map.keys()))
            chosen = ev_map[sel_ev]

            if st.button("Analizza Giocatori (Over, Tiri & Falli)", type="primary", use_container_width=True):
                ht, at, eid = chosen.get("home_team", ""), chosen.get("away_team", ""), chosen.get("id", "")
                mdate = str(chosen.get("commence_time", ""))[:10]
                with st.spinner("Analisi rose casa/trasferta, Over, tiri e falli in corso..."):
                    hl, eh, dh = get_shooters_sportapi(ht, SPORTAPI_KEY, sport_key, mdate)
                    al, ea, da = get_shooters_sportapi(at, SPORTAPI_KEY, sport_key, mdate)
                    omap, eodd = get_player_odds_map(sport_key, eid, b_filter_p)

                def attach_and_sort(plist):
                    res = []
                    for s in plist:
                        item = dict(s)
                        mo = find_odd(s["player"], omap)
                        item.update({
                            "odd": mo["odd"] if mo else None,
                            "line": mo["line"] if mo else None,
                            "bookmaker": mo["bookmaker"] if mo else None,
                            "is_over": bool(mo and mo.get("is_over")),
                        })
                        res.append(item)
                    key_fn = SORT_OPTIONS[sort_key][1]
                    res.sort(key=key_fn, reverse=True)
                    return res

                st.session_state.update({
                    "p_home": attach_and_sort(hl),
                    "p_away": attach_and_sort(al),
                    "p_ht": ht, "p_at": at, "p_eh": eh, "p_ea": ea, "p_dh": dh, "p_da": da,
                    "p_eodd": eodd, "p_match": f"{ht} vs {at}", "p_league": league_name,
                })

        if "p_home" in st.session_state or "p_away" in st.session_state:
            if st.session_state.get("p_eodd"):
                st.info(st.session_state["p_eodd"])
            match_str = st.session_state.get("p_match", "")
            league_str = st.session_state.get("p_league", "")
            col_h, col_a = st.columns

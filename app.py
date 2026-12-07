import datetime
import requests
import streamlit as st
from groq import Groq

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")
st.title("⚽ QuotaRadar")
st.caption("Scanner quote, selezione esiti, esito più probabile IA e tiri in porta giocatori.")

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


def norm(s):
    return " ".join((s or "").lower().replace("-", " ").replace(".", " ").split())


def fmt_role(raw_pos):
    if not raw_pos:
        return "Ruolo N/D"
    low = str(raw_pos).strip().lower()
    return ROLE_MAP.get(low, str(raw_pos).strip().title())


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
    params = {
        "apiKey": ODDS_KEY,
        "regions": "eu,uk",
        "markets": ",".join(markets_list),
        "oddsFormat": "decimal",
    }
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
                        lbl = fmt_outcome(
                            mkey,
                            o.get("name", ""),
                            o.get("point"),
                            o.get("description", ""),
                            home,
                            away,
                        )
                        if lbl not in picks or odd > picks[lbl]["odd"]:
                            picks[lbl] = {
                                "pick": lbl,
                                "odd": odd,
                                "prob": round(100.0 / odd, 1),
                                "bookmaker": bname,
                            }
        if picks:
            ordered = sorted(picks.values(), key=lambda x: x["prob"], reverse=True)
            out.append({
                "id": ev.get("id", ""),
                "match": f"{home} vs {away}",
                "commence": ev.get("commence_time", ""),
                "picks": ordered,
            })
    return out


def get_events(sport_key):
    r = requests.get(
        f"https://api.the-odds-api.com/v4/sports/{sport_key}/events",
        params={"apiKey": ODDS_KEY},
        timeout=20,
    )
    if r.status_code != 200:
        return None, f"Errore partite ({r.status_code}): {r.text}"
    return r.json(), None


def get_player_odds_map(sport_key, event_id, bookie_filter="Tutti"):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
    r = requests.get(
        url,
        params={
            "apiKey": ODDS_KEY,
            "regions": "eu,uk,us",
            "markets": "player_shots_on_target",
            "oddsFormat": "decimal",
        },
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
                line = f"{side} {point} in porta".strip() if point is not None else side
                is_over = str(side).lower() == "over"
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


def queries_for_team(name):
    base = (name or "").strip()
    out = [base]
    for pref in ("AS ", "AC ", "FC ", "SS ", "US ", "SSC ", "CF ", "RC ", "SC ", "OGC ", "FK ", "SK ", "BK ", "IF ", "AFC "):
        if base.upper().startswith(pref):
            base = base[len(pref):].strip()
            out.append(base)
            break
    for suf in (" FK", " FC", " SK", " BK", " IF", " CF", " AFC", " SC", " AC", " AS"):
        if base.upper().endswith(suf):
            tr = base[:-len(suf)].strip()
            if tr:
                out.append(tr)
    words = base.split()
    if len(words) > 1:
        out.extend([words[0], words[-1]])
    uniq = []
    for x in out:
        if x and x not in uniq:
            uniq.append(x)
    return uniq


def extract_list_from_payload(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for k in ("data", "response", "players", "squad", "teams", "items", "results", "fixtures", "matches"):
            v = payload.get(k)
            if isinstance(v, list):
                return v
    return []


def parse_player_record(rec, default_team, season):
    p_obj = rec.get("player") if isinstance(rec.get("player"), dict) else rec
    stats = rec.get("statistics") or rec.get("stats") or rec
    if isinstance(stats, list):
        tot_g = 0
        tot_so = 0
        pos_val = p_obj.get("position") or rec.get("position")
        for s_item in stats:
            if not isinstance(s_item, dict):
                continue
            g_obj = s_item.get("games") if isinstance(s_item.get("games"), dict) else s_item
            sh_obj = s_item.get("shots") if isinstance(s_item.get("shots"), dict) else s_item
            g_v = g_obj.get("appearences") or g_obj.get("appearances") or g_obj.get("games") or g_obj.get("matches") or 0
            so_v = (
                sh_obj.get("on")
                or sh_obj.get("shots_on_target")
                or sh_obj.get("shotsOnTarget")
                or s_item.get("shots_on_target")
                or 0
            )
            tot_g += int(g_v or 0)
            tot_so += int(so_v or 0)
            if not pos_val and (g_obj.get("position") or s_item.get("position")):
                pos_val = g_obj.get("position") or s_item.get("position")
        games = tot_g
        shots_on = tot_so
    else:
        pos_val = p_obj.get("position") or rec.get("position") or (stats.get("position") if isinstance(stats, dict) else None)
        g_raw = (
            stats.get("appearances")
            or stats.get("appearences")
            or stats.get("matches")
            or stats.get("games")
            or rec.get("appearances")
            or rec.get("games")
            or 0
        ) if isinstance(stats, dict) else 0
        so_raw = (
            stats.get("shots_on_target")
            or stats.get("shotsOnTarget")
            or stats.get("shots_on")
            or ((stats.get("shots") or {}).get("on") if isinstance(stats.get("shots"), dict) else None)
            or rec.get("shots_on_target")
            or 0
        ) if isinstance(stats, dict) else 0
        games = int(g_raw or 0)
        shots_on = int(so_raw or 0)

    pname = p_obj.get("name") or rec.get("player_name") or rec.get("name") or "Giocatore"
    avg_on = round(shots_on / games, 2) if games > 0 else 0.0
    return {
        "id": p_obj.get("id") or rec.get("id"),
        "player": pname,
        "role": fmt_role(pos_val),
        "team": default_team,
        "season": season,
        "games": games,
        "shots_on": shots_on,
        "avg_shots_on": avg_on,
    }


@st.cache_data(ttl=1800, show_spinner=False)
def get_shooters_sportapi(team_name):
    headers = {"X-Api-Key": (SPORTAPI_KEY or "").strip()}
    base_url = "https://sportapi.ai/api"
    tid, resolved, debug_log = None, team_name, []

    for q in queries_for_team(team_name):
        for path, params in [
            ("/teams", {"search": q}),
            ("/teams", {"name": q}),
            ("/teams", {}),
        ]:
            try:
                r = requests.get(f"{base_url}{path}", headers=headers, params=params, timeout=15)
            except Exception as ex:
                debug_log.append(f"{path}({params}) -> {ex}")
                continue
            if r.status_code in (401, 403):
                return [], f"Chiave SportAPI non valida o non autorizzata ({r.status_code}).", f"HTTP {r.status_code}: {r.text[:200]}"
            if r.status_code != 200:
                debug_log.append(f"{path}({params}) -> HTTP {r.status_code}")
                continue
            try:
                raw_json = r.json()
            except Exception:
                debug_log.append(f"{path}({params}) -> non-JSON: {r.text[:120]}")
                continue
            items = extract_list_from_payload(raw_json)
            if not items and isinstance(raw_json, dict):
                debug_log.append(f"{path}({params}) -> chiavi: {list(raw_json.keys())}")
            for it in items:
                if not isinstance(it, dict):
                    continue
                t_obj = it.get("team") if isinstance(it.get("team"), dict) else it
                cand_id = t_obj.get("id") or it.get("id")
                cand_name = t_obj.get("name") or it.get("name")
                if cand_id and cand_name:
                    if norm(q) in norm(cand_name) or norm(cand_name) in norm(team_name):
                        tid = cand_id
                        resolved = cand_name
                        break
            if tid:
                break
        if tid:
            break

    if not tid:
        dbg_txt = " | ".join(debug_log[:6]) if debug_log else "nessuna risposta utile"
        return [], f"Squadra {team_name} non trovata su SportAPI.", dbg_txt

    yr = datetime.date.today().year
    rows = []

    candidate_calls = [
        (f"/teams/{tid}/squad", {}),
        (f"/teams/{tid}/players", {}),
        (f"/teams/{tid}/players/statistics", {}),
        ("/players", {"team_id": tid}),
    ]
    for path, prm in candidate_calls:
        r = requests.get(f"{base_url}{path}", headers=headers, params=prm, timeout=20)
        if r.status_code != 200:
            debug_log.append(f"{path} -> HTTP {r.status_code}")
            continue
        raw_list = extract_list_from_payload(r.json())
        if raw_list:
            parsed = [parse_player_record(x, resolved, yr) for x in raw_list if isinstance(x, dict)]
            if parsed:
                rows = parsed
                break

    if not rows:
        dbg_txt = " | ".join(debug_log[:8]) if debug_log else "rosa vuota"
        return [], f"Nessun giocatore in rosa trovato su SportAPI per {resolved}.", dbg_txt

    rows.sort(key=lambda x: (x["avg_shots_on"], x["shots_on"], x["games"]), reverse=True)
    return rows, None, ""


def ask_ai(prompt):
    res = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    )
    return res.choices[0].message.content


def ai_most_probable(league_name, match_name, picks):
    lines = "\n".join(
        f"- {p['pick']} | Quota: {p['odd']:.2f} | Prob. implicita: {p['prob']}% | {p['bookmaker']}"
        for p in picks
    )
    prompt = (
        "Analizza questi esiti disponibili ed estrai UN SOLO risultato principale più probabile da valutare.\n"
        f"Competizione: {league_name}\nPartita: {match_name}\nEsiti:\n{lines}\n"
        "Rispondi in italiano in 3 punti brevi: 1) Esito più probabile (uno solo), 2) Motivazione, 3) Rischio principale."
    )
    return ask_ai(prompt)


def render_team_column(title_prefix, team_players, err_msg, dbg_msg, match_str, league_str, side_tag):
    st.subheader(title_prefix)
    if err_msg:
        st.warning(err_msg)
    if dbg_msg:
        with st.expander("Dettaglio risposta SportAPI"):
            st.code(dbg_msg)
    if not team_players:
        st.info("Nessun giocatore disponibile per questa squadra.")
        return

    top = team_players[0]
    q_top = f"Quota: **{top['odd']:.2f}** ({top['line']} - {top['bookmaker']})" if top["odd"] else "Quota: N/D"
    st.success(
        f"Top tiratore ({top['role']}): **{top['player']}** | "
        f"Media: **{top['avg_shots_on']}** tiri in porta/partita "
        f"({top['shots_on']} in {top['games']} gare) | {q_top}"
    )

    for idx, p in enumerate(team_players):
        with st.container(border=True):
            q_str = f"**Quota: {p['odd']:.2f}** ({p['line']} - {p['bookmaker']})" if p["odd"] else "Quota: N/D"
            st.write(
                f"**{idx + 1}. {p['player']}** — *{p['role']}* | "
                f"Media tiri in porta: **{p['avg_shots_on']}** "
                f"({p['shots_on']} in porta / {p['games']} gare) | {q_str}"
            )
            if st.button("Analizza rischio giocatore con IA", key=f"aip_{side_tag}_{idx}_{p['player']}"):
                with st.spinner("Analisi IA in corso..."):
                    pt = (
                        f"Analizza in 3 punti brevi in italiano questo giocatore ({p['role']}) della rosa: "
                        f"{league_str} | {match_str} | {p['player']} ({p['team']}) | "
                        f"Media tiri in porta: {p['avg_shots_on']} ({p['shots_on']} in {p['games']} gare) | "
                        f"Quota: {p['odd'] or 'N/D'}. Indica: 1) Rischio statistico, 2) Coerenza media/quota, 3) Sintesi prudente."
                    )
                    st.markdown(ask_ai(pt))


def run():
    league_name = st.selectbox("Campionato / Coppa", list(LEAGUES.keys()))
    sport_key = LEAGUES[league_name]
    tab1, tab2 = st.tabs(["Scanner Quote & Esito", "Tiri in Porta Giocatori"])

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
                    "raw_ev": raw_ev,
                    "b_list": b_list,
                    "m_err": err,
                    "m_league": league_name,
                    "m_mkts": sel_mkts,
                    "m_bookie": bookie_choice,
                    "m_min": min_o,
                    "m_max": max_o,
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
                                pt = (
                                    f"Analizza in 3 punti brevi in italiano: "
                                    f"{st.session_state.get('m_league','')} | {ev['match']} | "
                                    f"{pk['pick']} @ {pk['odd']:.2f}. Indica: 1) Rischio, 2) Fattori chiave, 3) Sintesi prudente."
                                )
                                st.markdown(ask_ai(pt))

    with tab2:
        st.write("Giocatori divisi tra squadra in casa e squadra fuori casa, con ruolo e ordinati da chi tira di più a chi tira di meno in porta.")
        b_filter_p = st.text_input("Filtro Bookmaker Giocatori", value="Tutti", key="bfp")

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

            if st.button("Analizza Tiri in Porta Giocatori", type="primary", use_container_width=True):
                ht, at, eid = chosen.get("home_team", ""), chosen.get("away_team", ""), chosen.get("id", "")
                with st.spinner("Analisi rose casa/trasferta, ruoli e quote in corso..."):
                    hl, eh, dh = get_shooters_sportapi(ht)
                    al, ea, da = get_shooters_sportapi(at)
                    omap, eodd = get_player_odds_map(sport_key, eid, b_filter_p)

                def attach_odds_and_sort(plist):
                    res = []
                    for s in plist:
                        item = dict(s)
                        mo = find_odd(s["player"], omap)
                        item.update({
                            "odd": mo["odd"] if mo else None,
                            "line": mo["line"] if mo else None,
                            "bookmaker": mo["bookmaker"] if mo else None,
                        })
                        res.append(item)
                    res.sort(key=lambda x: (x["avg_shots_on"], x["shots_on"], x["games"]), reverse=True)
                    return res

                st.session_state.update({
                    "p_home": attach_odds_and_sort(hl),
                    "p_away": attach_odds_and_sort(al),
                    "p_ht": ht,
                    "p_at": at,
                    "p_eh": eh,
                    "p_ea": ea,
                    "p_dh": dh,
                    "p_da": da,
                    "p_eodd": eodd,
                    "p_match": f"{ht} vs {at}",
                    "p_league": league_name,
                })

        if "p_home" in st.session_state or "p_away" in st.session_state:
            if st.session_state.get("p_eodd"):
                st.info(st.session_state["p_eodd"])
            match_str = st.session_state.get("p_match", "")
            league_str = st.session_state.get("p_league", "")
            ht_lbl = st.session_state.get("p_ht", "Squadra Casa")
            at_lbl = st.session_state.get("p_at", "Squadra Trasferta")

            col_h, col_a = st.columns(2)
            with col_h:
                render_team_column(
                    f"🏠 Casa: {ht_lbl}",
                    st.session_state.get("p_home") or [],
                    st.session_state.get("p_eh"),
                    st.session_state.get("p_dh"),
                    match_str,
                    league_str,
                    "home",
                )
            with col_a:
                render_team_column(
                    f"✈️ Trasferta: {at_lbl}",
                    st.session_state.get("p_away") or [],
                    st.session_state.get("p_ea"),
                    st.session_state.get("p_da"),
                    match_str,
                    league_str,
                    "away",
                )


try:
    run()
except Exception as e:
    st.error(f"Errore runtime: {e}")

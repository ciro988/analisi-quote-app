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
    FOOTBALL_KEY = st.secrets["FOOTBALL_API_KEY"]
except Exception as e:
    st.error(f"Errore Secrets: {e}")
    st.stop()

client = Groq(api_key=GROQ_KEY)

LEAGUES = {
    "Serie A": {"odds_key": "soccer_italy_serie_a", "af_id": 135},
    "Premier League": {"odds_key": "soccer_epl", "af_id": 39},
    "LaLiga": {"odds_key": "soccer_spain_la_liga", "af_id": 140},
    "Bundesliga": {"odds_key": "soccer_germany_bundesliga", "af_id": 78},
    "Ligue 1": {"odds_key": "soccer_france_ligue_one", "af_id": 61},
    "Champions League": {"odds_key": "soccer_uefa_champs_league", "af_id": 2},
    "Europa League": {"odds_key": "soccer_uefa_europa_league", "af_id": 3},
    "Conference League": {"odds_key": "soccer_uefa_europa_conference_league", "af_id": 848},
}

ALL_MARKETS = {
    "h2h": "1X2 Finale",
    "totals": "Under / Over Gol",
    "double_chance": "Doppia Chance",
    "btts": "Gol / No Gol (Entrambe a segno)",
    "h2h_h1": "1X2 1° Tempo",
    "totals_h1": "Under / Over Gol 1° Tempo",
    "correct_score": "Risultato Esatto",
    "alternate_corners": "Under / Over Angoli",
    "h1_corners": "Angoli 1° Tempo",
    "player_shots_on_target": "Tiri in Porta Giocatori",
}


def norm(s):
    return " ".join((s or "").lower().replace("-", " ").replace(".", " ").split())


def fmt_outcome(mkt, name, point, desc, home, away):
    s_name = str(name or "")
    low = s_name.lower()
    if mkt in ("h2h", "h2h_h1"):
        suffix = " (1° Tempo)" if mkt == "h2h_h1" else ""
        if s_name == home:
            return f"1 - Vittoria {home}{suffix}"
        if s_name == away:
            return f"2 - Vittoria {away}{suffix}"
        if low == "draw":
            return f"X - Pareggio{suffix}"
        return f"{s_name}{suffix}"
    if mkt == "double_chance":
        return f"DC {s_name}"
    if mkt == "btts":
        return f"Gol/NoGol: {s_name}"
    if mkt == "correct_score":
        return f"Risultato Esatto {s_name}"
    if mkt in ("totals", "totals_h1", "alternate_corners", "h1_corners"):
        unit = (
            "Angoli 1°T"
            if mkt == "h1_corners"
            else ("Angoli" if mkt == "alternate_corners" else ("Gol 1°T" if mkt == "totals_h1" else "Gol"))
        )
        side = "Over" if low == "over" else ("Under" if low == "under" else s_name)
        return f"{side} {point} {unit}" if point is not None else f"{side} {unit}"
    if mkt == "player_shots_on_target":
        p_label = desc or s_name
        return f"{p_label} - {s_name} {point} tiri in porta".strip()
    return f"{s_name} ({point})" if point is not None else s_name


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
        fallback = [m for m in markets_list if m in ("h2h", "totals")] or ["h2h"]
        params["markets"] = ",".join(fallback)
        r = requests.get(url, params=params, timeout=25)
    if r.status_code != 200:
        return None, [], f"Errore API Quote ({r.status_code}): {r.text}"

    raw_events = r.json()
    bookies_found = set()
    for ev in raw_events:
        for bk in ev.get("bookmakers", []):
            title = bk.get("title")
            if title:
                bookies_found.add(title)
    return raw_events, sorted(bookies_found), None


def filter_matches_by_criteria(raw_events, selected_markets, bookie_filter, min_o, max_o):
    out = []
    b_norm = norm(bookie_filter) if bookie_filter and bookie_filter != "Tutti" else ""

    for ev in raw_events or []:
        home = ev.get("home_team", "")
        away = ev.get("away_team", "")
        picks = {}

        for bk in ev.get("bookmakers", []):
            bname = bk.get("title", "Bookmaker")
            if b_norm and b_norm not in norm(bname):
                continue
            for m in bk.get("markets", []):
                mkey = m.get("key", "")
                if mkey not in selected_markets:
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
            ordered_picks = sorted(picks.values(), key=lambda x: x["prob"], reverse=True)
            out.append({
                "id": ev.get("id", ""),
                "match": f"{home} vs {away}",
                "commence": ev.get("commence_time", ""),
                "picks": ordered_picks,
            })
    return out


def get_events(sport_key):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events"
    r = requests.get(url, params={"apiKey": ODDS_KEY}, timeout=20)
    if r.status_code != 200:
        return None, f"Errore partite ({r.status_code}): {r.text}"
    return r.json(), None


def get_player_odds_map(sport_key, event_id, bookie_filter="Tutti"):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
    params = {
        "apiKey": ODDS_KEY,
        "regions": "eu,uk,us",
        "markets": "player_shots_on_target",
        "oddsFormat": "decimal",
    }
    r = requests.get(url, params=params, timeout=20)
    if r.status_code != 200:
        return {}, f"Quote tiri in porta non disponibili ({r.status_code})."

    b_norm = norm(bookie_filter) if bookie_filter and bookie_filter != "Tutti" else ""
    mp = {}
    for bk in r.json().get("bookmakers", []):
        bname = bk.get("title", "Bookmaker")
        if b_norm and b_norm not in norm(bname):
            continue
        for m in bk.get("markets", []):
            if m.get("key") != "player_shots_on_target":
                continue
            for o in m.get("outcomes", []):
                pname = o.get("description") or o.get("name", "")
                side = o.get("name", "")
                point = o.get("point")
                price = o.get("price")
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
            trimmed = base[:-len(suf)].strip()
            if trimmed:
                out.append(trimmed)
    words = base.split()
    if len(words) > 1:
        out.extend([words[0], words[-1]])
    uniq = []
    for x in out:
        if x and x not in uniq:
            uniq.append(x)
    return uniq


@st.cache_data(ttl=3600, show_spinner=False)
def get_current_squad_players(base_url, headers, team_id):
    r = requests.get(f"{base_url}/players/squads", headers=headers, params={"team": team_id}, timeout=15)
    if r.status_code != 200:
        return []
    resp = r.json().get("response", [])
    if not resp:
        return []
    return resp[0].get("players", [])


@st.cache_data(ttl=3600, show_spinner=False)
def get_shooters(team_name, league_id, include_full_squad=True):
    headers = {"x-apisports-key": (FOOTBALL_KEY or "").strip()}
    base_url = "https://v3.football.api-sports.io"
    tid, resolved = None, team_name
    last_api_err = ""

    for q in queries_for_team(team_name):
        r = requests.get(f"{base_url}/teams", headers=headers, params={"search": q}, timeout=15)
        if r.status_code in (401, 403):
            return [], f"Chiave API-Football non attiva ({r.status_code})."
        if r.status_code != 200:
            last_api_err = f"HTTP {r.status_code}"
            continue
        payload = r.json()
        if payload.get("errors"):
            last_api_err = str(payload.get("errors"))
            continue
        arr = payload.get("response", [])
        if arr:
            tid = arr[0]["team"]["id"]
            resolved = arr[0]["team"]["name"]
            break

    if not tid:
        extra = f" ({last_api_err})" if last_api_err else ""
        return [], f"Squadra {team_name} non trovata su API-Football{extra}."

    squad_players = get_current_squad_players(base_url, headers, tid)
    squad_ids = {p.get("id") for p in squad_players if p.get("id") is not None}
    yr = datetime.date.today().year

    best_rows = []
    chosen_season = yr

    for season in (yr, yr - 1, yr - 2):
        r = requests.get(
            f"{base_url}/players",
            headers=headers,
            params={"team": tid, "league": league_id, "season": season},
            timeout=20,
        )
        if r.status_code != 200:
            continue
        temp = []
        for item in r.json().get("response", []):
            pinfo = item.get("player", {})
            pid = pinfo.get("id")
            if squad_ids and pid not in squad_ids:
                continue
            st_list = item.get("statistics", [])
            if not st_list:
                continue
            s0 = st_list[0]
            games = s0.get("games", {}).get("appearences") or 0
            shots_on = s0.get("shots", {}).get("on") or 0
            avg_on = round(shots_on / games, 2) if games > 0 else 0.0
            temp.append({
                "id": pid,
                "player": pinfo.get("name", "Giocatore"),
                "team": resolved,
                "season": season,
                "games": games,
                "shots_on": shots_on,
                "avg_shots_on": avg_on,
                "in_squad": True,
            })
        if temp:
            best_rows = temp
            chosen_season = season
            break

    if include_full_squad and squad_players:
        existing_ids = {x["id"] for x in best_rows if x.get("id") is not None}
        existing_names = {norm(x["player"]) for x in best_rows}
        for sp in squad_players:
            sp_id = sp.get("id")
            sp_name = sp.get("name", "Giocatore")
            if (sp_id is not None and sp_id in existing_ids) or (norm(sp_name) in existing_names):
                continue
            best_rows.append({
                "id": sp_id,
                "player": sp_name,
                "team": resolved,
                "season": chosen_season,
                "games": 0,
                "shots_on": 0,
                "avg_shots_on": 0.0,
                "in_squad": True,
            })

    if not best_rows:
        return [], f"Nessun giocatore in rosa trovato per {resolved}."

    best_rows.sort(key=lambda x: (x["avg_shots_on"], x["shots_on"], x["games"]), reverse=True)
    return best_rows, None


def ask_ai(prompt):
    res = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    )
    return res.choices[0].message.content


def pick_most_probable_ai(league_name, match_name, picks):
    summary_lines = [
        f"- {p['pick']} | Quota: {p['odd']:.2f} | Prob. implicita: {p['prob']}% | Bookmaker: {p['bookmaker']}"
        for p in picks
    ]
    prompt = (
        "Sei un analista sportivo. Analizza questi esiti disponibili per la partita ed estrapola UN SOLO risultato "
        "principale più probabile e coerente da valutare, senza elencare tutti gli altri come consigliati.\n"
        f"Competizione: {league_name}\n"
        f"Partita: {match_name}\n"
        "Esiti disponibili:\n" + "\n".join(summary_lines) + "\n"
        "Rispondi in italiano in modo conciso con:\n"
        "1) Esito più probabile estratto (uno solo)\n"
        "2) Motivazione statistica e di probabilità implicita\n"
        "3) Rischio principale da tenere d'occhio (senza incitare al gioco)."
    )
    return ask_ai(prompt)


def render_app():
    league_name = st.selectbox("Campionato / Coppa", list(LEAGUES.keys()))
    league = LEAGUES[league_name]
    tab1, tab2 = st.tabs(["Scanner Quote & Esito", "Tiri in Porta Giocatori"])

    with tab1:
        selected_mkts = st.multiselect(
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

        st.caption("Nota: The Odds API non include Sisal tra i bookmaker supportati; lascia 'Tutti' per vedere i bookmaker disponibili.")

        if st.button("Cerca partite e esito consigliato", type="primary", use_container_width=True):
            if not selected_mkts:
                st.warning("Seleziona almeno un mercato.")
            else:
                with st.spinner("Scansione quote in corso..."):
                    raw_ev, b_list, err = fetch_odds_events(league["odds_key"], selected_mkts)
                st.session_state.update({
                    "raw_ev": raw_ev,
                    "b_list": b_list,
                    "m_err": err,
                    "m_league": league_name,
                    "m_mkts": selected_mkts,
                    "m_bookie": bookie_choice,
                    "m_min": min_o,
                    "m_max": max_o,
                })

        if st.session_state.get("m_err"):
            st.error(st.session_state["m_err"])
        elif "raw_ev" in st.session_state:
            b_avail = st.session_state.get("b_list") or []
            if b_avail:
                st.caption("Bookmaker presenti nel feed: " + ", ".join(b_avail[:12]))
            matches = filter_matches_by_criteria(
                st.session_state.get("raw_ev"),
                st.session_state.get("m_mkts") or ["h2h"],
                st.session_state.get("m_bookie", "Tutti"),
                st.session_state.get("m_min", 1.10),
                st.session_state.get("m_max", 1.25),
            )
            if not matches:
                st.info("Nessuna partita trovata con questi filtri di quota, mercato o bookmaker.")

            for i, ev in enumerate(matches):
                with st.container(border=True):
                    st.subheader(ev["match"])
                    st.caption(f"Orario UTC: {ev['commence']}")

                    all_labels = [f"{p['pick']} (@ {p['odd']:.2f} - {p['prob']}%)" for p in ev["picks"]]
                    label_to_pick = {f"{p['pick']} (@ {p['odd']:.2f} - {p['prob']}%)": p for p in ev["picks"]}

                    chosen_labels = st.multiselect(
                        "Seleziona gli esiti da mostrare per questa partita",
                        options=all_labels,
                        default=all_labels[:1],
                        key=f"sel_picks_{i}_{ev['id']}",
                    )

                    if st.button("Estrai esito più probabile con IA", key=f"ai_best_{i}_{ev['id']}"):
                        with st.spinner("Analisi IA per estrarre l'esito più probabile..."):
                            best_txt = pick_most_probable_ai(
                                st.session_state.get("m_league", ""),
                                ev["match"],
                                ev["picks"],
                            )
                        st.session_state[f"best_out_{i}_{ev['id']}"] = best_txt

                    if st.session_state.get(f"best_out_{i}_{ev['id']}"):
                        st.info(st.session_state[f"best_out_{i}_{ev['id']}"])

                    shown_picks = [label_to_pick[lbl] for lbl in chosen_labels if lbl in label_to_pick]
                    for j, pk in enumerate(shown_picks):
                        st.success(
                            f"Esito selezionato: **{pk['pick']}** | "
                            f"Quota: **{pk['odd']:.2f}** ({pk['bookmaker']}) | "
                            f"Prob. implicita: **{pk['prob']}%**"
                        )
                        if st.button("Analizza rischio esito con IA", key=f"ai_m_{i}_{j}_{ev['id']}"):
                            with st.spinner("Analisi IA in corso..."):
                                pt = (
                                    f"Analizza in 3 punti brevi in italiano: "
                                    f"{st.session_state.get('m_league','')} | {ev['match']} | "
                                    f"{pk['pick']} @ {pk['odd']:.2f} ({pk['bookmaker']}). "
                                    f"Indica: 1) Rischio, 2) Fattori chiave, 3) Sintesi prudente."
                                )
                                st.markdown(ask_ai(pt))

    with tab2:
        st.write("Giocatori della rosa attuale ordinati da chi tira di più a chi tira di meno in porta.")
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            b_filter_p = st.text_input("Filtro Bookmaker Tiri Giocatori", value="Tutti", key="b_filter_p")
        with c_p2:
            max_show = st.slider("Giocatori da mostrare", 5, 25, 10, 1)

        if st.button("Carica partite della competizione", use_container_width=True):
            with st.spinner("Caricamento calendario..."):
                ev_list, ev_err = get_events(league["odds_key"])
            st.session_state.update({"ev_list": ev_list or [], "ev_err": ev_err})

        if st.session_state.get("ev_err"):
            st.error(st.session_state["ev_err"])
        elif st.session_state.get("ev_list"):
            ev_map = {
                f"{e.get('home_team')} vs {e.get('away_team')} ({str(e.get('commence_time',''))[:10]})": e
                for e in st.session_state["ev_list"]
            }
            chosen = ev_map[st.selectbox("Seleziona la partita", list(ev_map.key

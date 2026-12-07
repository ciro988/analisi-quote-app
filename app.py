import datetime
import requests
import streamlit as st
from groq import Groq

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")
st.title("⚽ QuotaRadar")
st.caption("Scanner quote 1.10 - 1.20, coppe europee e tiri in porta giocatori.")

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

MARKET_LABELS = {
    "h2h": "1X2 Finale (Esito secco)",
    "totals": "Under / Over Gol",
}


def clean_name(s):
    return " ".join((s or "").lower().replace("-", " ").replace(".", " ").split())


def format_outcome(market_key, name, point, home, away):
    if market_key == "h2h":
        if name == home:
            return f"1 - Vittoria {home}"
        if name == away:
            return f"2 - Vittoria {away}"
        if str(name).lower() == "draw":
            return "X - Pareggio"
        return str(name)
    if market_key == "totals":
        low = str(name).lower()
        side = "Over" if low == "over" else ("Under" if low == "under" else str(name))
        return f"{side} {point} Gol" if point is not None else side
    return f"{name} ({point})" if point is not None else str(name)


def fetch_matches(sport_key, market_key, min_odd, max_odd):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds"
    params = {"apiKey": ODDS_KEY, "regions": "eu", "markets": market_key, "oddsFormat": "decimal"}
    r = requests.get(url, params=params, timeout=20)
    if r.status_code != 200:
        return None, f"Errore The Odds API ({r.status_code}): {r.text}"

    out = []
    for ev in r.json():
        home = ev.get("home_team", "")
        away = ev.get("away_team", "")
        commence = ev.get("commence_time", "")
        picks = {}
        for bk in ev.get("bookmakers", []):
            bname = bk.get("title", "Bookmaker")
            for m in bk.get("markets", []):
                if m.get("key") != market_key:
                    continue
                for o in m.get("outcomes", []):
                    price = o.get("price")
                    if price is None:
                        continue
                    odd = float(price)
                    if min_odd <= odd <= max_odd:
                        label = format_outcome(market_key, o.get("name", ""), o.get("point"), home, away)
                        if label not in picks or odd > picks[label]["odd"]:
                            picks[label] = {
                                "pick": label,
                                "odd": odd,
                                "prob": round(100.0 / odd, 1),
                                "bookmaker": bname,
                            }
        if picks:
            out.append({
                "id": ev.get("id", ""),
                "match": f"{home} vs {away}",
                "commence": commence,
                "picks": list(picks.values()),
            })
    return out, None


def fetch_events(sport_key):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events"
    r = requests.get(url, params={"apiKey": ODDS_KEY}, timeout=20)
    if r.status_code != 200:
        return None, f"Errore calendario ({r.status_code}): {r.text}"
    return r.json(), None


def fetch_player_odds_map(sport_key, event_id):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
    params = {"apiKey": ODDS_KEY, "regions": "eu,uk,us", "markets": "player_shots_on_target", "oddsFormat": "decimal"}
    r = requests.get(url, params=params, timeout=20)
    if r.status_code != 200:
        return {}, f"Quote tiri in porta non disponibili ({r.status_code})."

    mapping = {}
    for bk in r.json().get("bookmakers", []):
        bname = bk.get("title", "Bookmaker")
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
                key = clean_name(pname)
                line = f"{side} {point} in porta".strip() if point is not None else side
                is_over = str(side).lower() == "over"
                cur = mapping.get(key)
                if cur is None or (is_over and not cur["is_over"]) or (is_over == cur["is_over"] and odd > cur["odd"]):
                    mapping[key] = {"line": line, "odd": odd, "bookmaker": bname, "is_over": is_over}
    return mapping, None


def match_odd(player_name, mapping):
    if not mapping or not player_name:
        return None
    k_exact = clean_name(player_name)
    if k_exact in mapping:
        return mapping[k_exact]
    parts = [p for p in k_exact.split() if len(p) > 1]
    if not parts:
        return None
    last = parts[-1]
    best = None
    best_score = 0
    for k, v in mapping.items():
        ktok = k.split()
        score = (2 if last in ktok else 0) + sum(1 for p in parts if p in ktok)
        if score > best_score:
            best_score = score
            best = v
    return best if best_score >= 2 else None


def team_queries(name):
    base = (name or "").strip()
    out = [base]
    for pref in ("AS ", "AC ", "FC ", "SS ", "US ", "SSC ", "CF ", "RC ", "SC ", "OGC "):
        if base.upper().startswith(pref):
            base = base[len(pref):].strip()
            out.append(base)
            break
    words = base.split()
    if len(words) > 1:
        out.append(words[0])
        out.append(words[-1])
    uniq = []
    for item in out:
        if item and item not in uniq:
            uniq.append(item)
    return uniq


@st.cache_data(ttl=3600, show_spinner=False)
def get_shooters(team_name, league_id):
    headers = {"x-apisports-key": FOOTBALL_KEY}
    base_url = "https://v3.football.api-sports.io"
    team_id = None
    resolved = team_name

    for q in team_queries(team_name):
        r = requests.get(f"{base_url}/teams", headers=headers, params={"search": q}, timeout=15)
        if r.status_code in (401, 403):
            return [], f"Chiave API-Football non attiva ({r.status_code})."
        if r.status_code != 200:
            continue
        arr = r.json().get("response", [])
        if arr:
            team_id = arr[0]["team"]["id"]
            resolved = arr[0]["team"]["name"]
            break

    if not team_id:
        return [], f"Squadra {team_name} non trovata su API-Football."

    yr = datetime.date.today().year
    for season in (yr, yr - 1, yr - 2):
        r = requests.get(
            f"{base_url}/players",
            headers=headers,
            params={"team": team_id, "league": league_id, "season": season},
            timeout=20,
        )
        if r.status_code != 200:
            continue
        rows = r.json().get("response", [])
        temp = []
        for item in rows:
            pinfo = item.get("player", {})
            st_list = item.get("statistics", [])
            if not st_list:
                continue
            s0 = st_list[0]
            games = s0.get("games", {}).get("appearences") or 0
            shots_on = s0.get("shots", {}).get("on") or 0
            if shots_on > 0 and games > 0:
                temp.append({
                    "player": pinfo.get("name", "Giocatore"),
                    "team": resolved,
                    "season": season,
                    "games": games,
                    "shots_on": shots_on,
                    "avg_shots_on": round(shots_on / games, 2),
                })
        if temp:
            temp.sort(key=lambda x: (x["avg_shots_on"], x["shots_on"]), reverse=True)
            return temp[:6], None

    return [], f"Nessuna statistica tiri in porta trovata per {resolved}."


def ask_ai(prompt):
    res = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    )
    return res.choices[0].message.content


try:
    league_name = st.selectbox("Campionato / Coppa", list(LEAGUES.keys()))
    league = LEAGUES[league_name]
    tab1, tab2 = st.tabs(["Scanner Quote & Esito", "Tiri in Porta Giocatori"])

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            min_o, max_o = st.slider("Fascia Quota", 1.01, 2.50, (1.10, 1.20), 0.01)
        with c2:
            mkt = st.selectbox("Mercato base", ["h2h", "totals"], format_func=lambda x: MARKET_LABELS.get(x, x))

        if st.button("Cerca partite e esito consigliato", type="primary", use_container_width=True):
            with st.spinner("Scansione quote in corso..."):
                matches, err = fetch_matches(league["odds_key"], mkt, min_o, max_o)
            st.session_state["m_res"] = matches
            st.session_state["m_err"] = err
            st.session_state["m_league"] = league_name
            st.session_state["m_label"] = MARKET_LABELS.get(mkt, mkt)

        if st.session_state.get("m_err"):
            st.error(st.session_state["m_err"])
        elif "m_res" in st.session_state:
            matches = st.session_state["m_res"]
            if not matches:
                st.info("Nessuna partita trovata nella fascia quota selezionata.")
            for i, ev in enumerate(matches):
                with st.container(border=True):
                    st.subheader(ev["match"])
                    st.caption(f"Orario UTC: {ev['commence']}")
                    for j, pk in enumerate(ev["picks"]):
                        st.success(
                            f"Esito consigliato: **{pk['pick']}** | "
                            f"Quota: **{pk['odd']:.2f}** ({pk['bookmaker']}) | "
                            f"Prob. implicita: **{pk['prob']}%**"
                        )
                        if st.button("Analizza rischio con IA", key=f"ai_m_{i}_{j}_{ev['id']}"):
                            with st.spinner("Analisi IA in corso..."):
                                p_txt = (
                                    f"Analizza in italiano in 3 punti brevi questa giocata:\n"
                                    f"Competizione: {st.session_state.get('m_league', '')}\n"
                                    f"Partita: {ev['match']}\n"
                                    f"Mercato: {st.session_state.get('m_label', '')}\n"
                                    f"Esito: {pk['pick']} @ {pk['odd']:.2f}\n"
                                    f"Indica: 1) Rischio (Basso/Medio/Alto), 2) Fattori chiave, 3) Sintesi prudente."
                                )
                                st.markdown(ask_ai(p_txt))

    with tab2:
        st.write("Media tiri in porta a partita dei giocatori e quota associata.")
        if st.button("Carica partite della competizione", use_container_width=True):
            with st.spinner("Caricamento calendario..."):
                ev_list, ev_err = fetch_events(league["odds_key"])
            st.session_state["ev_list"] = ev_list or []
            st.session_state["ev_err"] = ev_err

        if st.session_state.get("ev_err"):
            st.error(st.session_state["ev_err"])
        elif st.session_state.get("ev_list"):
            ev_map = {
                f"{e.get('home_team')} vs {e.get('away_team')} ({str(e.get('commence_time', ''))[:10]})": e
                for e in st.session_state["ev_list"]
            }
            sel = st.selectbox("Seleziona la partita", list(ev_map.keys()))
            chosen = ev_map[sel]

            if st.button("Analizza Tiri in Porta Giocatori", type="primary", use_container_width=True):
                h_team = chosen.get("home_team", "")
                a_team = chosen.get("away_team", "")
                ev_id = chosen.get("id", "")
                with st.spinner("Analisi giocatori e quote in corso..."):
                    h_list, eh = get_shooters(h_team, league["af_id"])
                    a_list, ea = get_shooters(a_team, league["af_id"])
                    omap, eodd = fetch_player_odds_map(league["odds_key"], ev_id)

                merged = []
                for s in (h_list + a_list):
                    item = dict(s)
                    m_odd = match_odd(s["player"], omap)
                    item["odd"] = m_odd["odd"] if m_odd else None
                    item["line"] = m_odd["line"] if m_odd else None
                    item["bookmaker"] = m_odd["bookmaker"] if m_odd else None
                    merged.append(item)

                merged.sort(key=lambda x: (x["avg_shots_on"], x["shots_on"]), reverse=True)
                st.session_state["p_merged"] = merged
                st.session_state["p_eh"] = eh
                st.session_state["p_ea"] = ea
                st.session_state["p_eodd"] = eodd
                st.session_state["p_match"] = f"{h_team} vs {a_team}"
                st.session_state["p_league"] = league_name

        if "p_merged" in st.session_state:
            merged = st.session_state["p_merged"]
            if merged:
                top = merged[0]
                q_top = f"Quota: **{top['odd']:.2f}** ({top['line']} - {top['bookmaker']})" if top["odd"] else "Quota: N/D"
                st.success(
                    f"Top media tiri in porta: **{top['player']}** ({top['team']}) | "
                    f"Media: **{top['avg_shots_on']}** tiri in porta/partita "
                    f"({top['shots_on']} in {top['games']} gare) | {q_top}"
                )
                for idx, p in enumerate(merged[:8]):
                    with st.container(border=True):
                        q_str = f"**Quota: {p['odd']:.2f}** ({p['line']} - {p['bookmaker']})" if p["odd"] else "Quota: N/D"
                        st.write(
                            f"**{idx + 1}. {p['player']}** ({p['team']}) — "
                            f"Media tiri in porta: **{p['avg_shots_on']}** "
                            f"({p['shots_on']} in porta / {p['games']} gare) | {q_str}"
                        )
                        if st.button("Analizza rischio giocatore con IA", key=f"ai_p_{idx}_{p['player']}"):
                            with st.spinner("Analisi IA giocatore in corso..."):
                                p_txt = (
                                    f"Analizza in italiano in 3 punti brevi questo giocatore sui tiri in porta:\n"
                                    f"Competizione: {st.session_state.get('p_league', '')}\n"
                                    f"Partita: {st.session_state.get('p_match', '')}\n"
                                    f"Giocatore: {p['player']} ({p['team']})\n"
                                    f"Media tiri in porta: {p['avg_shots_on']} ({p['shots_on']} in {p['games']} gare)\n"
                                    f"Quota: {p['odd'] if p['odd'] else 'N/D'}\n"
                                    f"Indica: 1) Rischio statistico, 2) Coerenza media/quota, 3) Sintesi prudente."
                                )
                                st.markdown(ask_ai(p_txt))
            else:
                if st.session_state.get("p_eh"):
                    st.warning(st.session_state["p_eh"])
                if st.session_state.get("p_ea"):
                    st.warning(st.session_state["p_ea"])
                if st.session_state.get("p_eodd"):
                    st.info(st.session_state["p_eodd"])

except Exception as e:
    st.error(f"Errore runtime: {e}")

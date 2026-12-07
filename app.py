import datetime
import requests
import streamlit as st
from groq import Groq

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")

st.title("⚽ QuotaRadar")
st.caption("Scanner quote 1.10 - 1.20, esiti consigliati e tiri in porta giocatori.")

try:
    GROQ_KEY = st.secrets["GROQ_API_KEY"]
    ODDS_KEY = st.secrets["ODDS_API_KEY"]
    FOOTBALL_KEY = st.secrets["FOOTBALL_API_KEY"]
except Exception:
    st.error("Chiavi API mancanti. Controlla la sezione Secrets di Streamlit.")
    st.stop()

client = Groq(api_key=GROQ_KEY)

LEAGUES = {
    "Serie A": {"odds_key": "soccer_italy_serie_a", "af_id": 135},
    "Premier League": {"odds_key": "soccer_epl", "af_id": 39},
    "LaLiga": {"odds_key": "soccer_spain_la_liga", "af_id": 140},
    "Bundesliga": {"odds_key": "soccer_germany_bundesliga", "af_id": 78},
    "Ligue 1": {"odds_key": "soccer_france_ligue_one", "af_id": 61},
}

MARKET_LABELS = {
    "h2h": "1X2 Finale (Esito secco)",
    "totals": "Under / Over Gol",
}


def format_readable_outcome(market_key, outcome_name, point, home_team, away_team):
    if market_key == "h2h":
        if outcome_name == home_team:
            return f"1 - Vittoria {home_team}"
        if outcome_name == away_team:
            return f"2 - Vittoria {away_team}"
        if outcome_name.lower() == "draw":
            return "X - Pareggio"
        return outcome_name
    if market_key == "totals":
        low = outcome_name.lower()
        side = "Over" if low == "over" else ("Under" if low == "under" else outcome_name)
        return f"{side} {point} Gol" if point is not None else side
    return f"{outcome_name} ({point})" if point is not None else outcome_name


def fetch_filtered_matches(sport_key, market_key, min_odd, max_odd):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds"
    params = {
        "apiKey": ODDS_KEY,
        "regions": "eu",
        "markets": market_key,
        "oddsFormat": "decimal",
    }
    resp = requests.get(url, params=params, timeout=20)
    if resp.status_code != 200:
        return None, f"Errore API Quote ({resp.status_code}): {resp.text}"

    matches = []
    for event in resp.json():
        home = event.get("home_team", "")
        away = event.get("away_team", "")
        commence = event.get("commence_time", "")

        best_picks = {}
        for bookie in event.get("bookmakers", []):
            b_title = bookie.get("title", "Bookmaker")
            for m in bookie.get("markets", []):
                if m.get("key") != market_key:
                    continue
                for outcome in m.get("outcomes", []):
                    name = outcome.get("name", "")
                    point = outcome.get("point")
                    price = outcome.get("price")
                    if price is None:
                        continue
                    odd_val = float(price)
                    if min_odd <= odd_val <= max_odd:
                        readable = format_readable_outcome(market_key, name, point, home, away)
                        current = best_picks.get(readable)
                        if current is None or odd_val > current["odd"]:
                            best_picks[readable] = {
                                "pick": readable,
                                "odd": odd_val,
                                "implied_prob": round(100.0 / odd_val, 1),
                                "bookmaker": b_title,
                            }

        if best_picks:
            matches.append({
                "id": event.get("id", ""),
                "home": home,
                "away": away,
                "match": f"{home} vs {away}",
                "commence_time": commence,
                "picks": list(best_picks.values()),
            })

    return matches, None


def fetch_upcoming_events(sport_key):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events"
    resp = requests.get(url, params={"apiKey": ODDS_KEY}, timeout=20)
    if resp.status_code != 200:
        return None, f"Errore caricamento partite ({resp.status_code}): {resp.text}"
    return resp.json(), None


def fetch_player_shots_odds(sport_key, event_id):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
    params = {
        "apiKey": ODDS_KEY,
        "regions": "eu,uk,us",
        "markets": "player_shots_on_target",
        "oddsFormat": "decimal",
    }
    resp = requests.get(url, params=params, timeout=20)
    if resp.status_code != 200:
        return [], f"Quote tiri in porta non disponibili per questo evento ({resp.status_code})."

    data = resp.json()
    best_props = {}
    for bookie in data.get("bookmakers", []):
        b_title = bookie.get("title", "Bookmaker")
        for m in bookie.get("markets", []):
            if m.get("key") != "player_shots_on_target":
                continue
            for outcome in m.get("outcomes", []):
                player = outcome.get("description") or outcome.get("name", "Giocatore")
                side = outcome.get("name", "")
                point = outcome.get("point", "")
                price = outcome.get("price")
                if price is None:
                    continue
                odd_val = float(price)
                key = (player, side, point)
                if key not in best_props or odd_val > best_props[key]["odd"]:
                    best_props[key] = {
                        "player": player,
                        "line": f"{side} {point} Tiri in Porta".strip(),
                        "odd": odd_val,
                        "bookmaker": b_title,
                    }

    props_list = sorted(best_props.values(), key=lambda x: x["odd"])
    return props_list, None


@st.cache_data(ttl=3600, show_spinner=False)
def get_top_shooters_api_football(team_name, league_id):
    headers = {"x-apisports-key": FOOTBALL_KEY}
    base_url = "https://v3.football.api-sports.io"

    t_resp = requests.get(f"{base_url}/teams", headers=headers, params={"search": team_name}, timeout=15)
    if t_resp.status_code != 200:
        return [], f"Errore API-Football ({t_resp.status_code})"

    teams_data = t_resp.json().get("response", [])
    if not teams_data:
        short_name = team_name.split()[0]
        t_resp = requests.get(f"{base_url}/teams", headers=headers, params={"search": short_name}, timeout=15)
        teams_data = t_resp.json().get("response", []) if t_resp.status_code == 200 else []

    if not teams_data:
        return [], f"Squadra {team_name} non trovata su API-Football."

    team_id = teams_data[0]["team"]["id"]
    resolved_team = teams_data[0]["team"]["name"]

    current_year = datetime.date.today().year
    seasons_to_try = [current_year, current_year - 1, current_year - 2]

    players_ranked = []

    for season in seasons_to_try:
        p_resp = requests.get(
            f"{base_url}/players",
            headers=headers,
            params={"team": team_id, "league": league_id, "season": season},
            timeout=20,
        )
        if p_resp.status_code != 200:
            continue
        p_data = p_resp.json().get("response", [])
        if not p_data:
            continue

        temp = []
        for entry in p_data:
            p_info = entry.get("player", {})
            stats_list = entry.get("statistics", [])
            if not stats_list:
                continue
            st_main = stats_list[0]
            games = st_main.get("games", {}).get("appearences") or 0
            shots_on = st_main.get("shots", {}).get("on") or 0
            shots_tot = st_main.get("shots", {}).get("total") or 0
            goals = st_main.get("goals", {}).get("total") or 0

            if shots_on > 0 and games > 0:
                temp.append({
                    "player": p_info.get("name", "Giocatore"),
                    "team": resolved_team,
                    "season": season,
                    "games": games,
                    "shots_on": shots_on,
                    "shots_tot": shots_tot,
                    "shots_on_per_game": round(shots_on / games, 2),
                    "goals": goals,
                })

        if temp:
            players_ranked = sorted(temp, key=lambda x: (x["shots_on_per_game"], x["shots_on"]), reverse=True)
            break

    if not players_ranked:
        return [], f"Nessuna statistica tiri trovata per {resolved_team}."

    return players_ranked[:5], None


def analyze_risk_with_ai(match_name, league_name, market_label, pick_label, odd):
    lines = [
        "Analizza questa giocata calcistica in italiano in modo oggettivo e schematico:",
        f"- Campionato: {league_name}",
        f"- Partita: {match_name}",
        f"- Mercato: {market_label}",
        f"- Esito selezionato: {pick_label}",
        f"- Quota: {odd:.2f}",
        "Indica in 3 punti brevi:",
        "1) Livello di rischio (Basso / Medio / Alto)",
        "2) Fattori di attenzione principali su questa quota",
        "3) Valutazione sintetica sull'affidabilita dell'esito (senza incitare al gioco).",
    ]
    prompt = "\n".join(lines)
    completion = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    )
    return completion.choices[0].message.content


selected_league_name = st.selectbox("Campionato", list(LEAGUES.keys()))
league_cfg = LEAGUES[selected_league_name]

tab_quote, tab_tiri = st.tabs(["Scanner Quote & Esito", "Tiri in Porta Giocatori"])

with tab_quote:
    col1, col2 = st.columns(2)
    with col1:
        min_odd, max_odd = st.slider(
            "Fascia Quota",
            min_value=1.01,
            max_value=2.50,
            value=(1.10, 1.20),
            step=0.01,
        )
    with col2:
        market = st.selectbox(
            "Mercato base",
            ["h2h", "totals"],
            format_func=lambda x: MARKET_LABELS.get(x, x),
        )

    if st.button("Cerca partite e esito consigliato", type="primary", use_container_width=True):
        with st.spinner("Scansione quote in corso..."):
            results, err = fetch_filtered_matches(
                league_cfg["odds_key"],
                market,
                min_odd,
                max_odd,
            )
        st.session_state["scan_results"] = results
        st.session_state["scan_error"] = err
        st.session_state["scan_league"] = selected_league_name
        st.session_state["scan_market_label"] = MARKET_LABELS.get(market, market)

    if st.session_state.get("scan_error"):
        st.error(st.session_state["scan_error"])
    elif "scan_results" in st.session_state:
        results = st.session_state["scan_results"]
        if not results:
            st.info("Nessuna partita trovata nella fascia quota selezionata.")
        else:
            for idx, item in enumerate(results):
                with st.container(border=True):
                    st.subheader(item["match"])
                    st.caption(f"Orario UTC: {item['commence_time']}")
                    for p_idx, pick in enumerate(item["picks"]):
                        msg_esito = (
                            f"Esito consigliato: **{pick['pick']}** | "
                            f"Quota: **{pick['odd']:.2f}** ({pick['bookmaker']}) | "
                            f"Prob. implicita: **{pick['implied_prob']}%**"
                        )
                        st.success(msg_esito)
                        btn_key = f"ai_{idx}_{p_idx}_{item['id']}_{pick['pick']}"
                        if st.button("Analizza rischio con IA", key=btn_key):
                            with st.spinner("Valutazione IA in corso..."):
                                ai_text = analyze_risk_with_ai(
                                    item["match"],
                                    st.session_state.get("scan_league", ""),
                                    st.session_state.get("scan_market_label", ""),
                                    pick["pick"],
                                    pick["odd"],
                                )
                            st.markdown(ai_text)

with tab_tiri:
    st.write("Trova il calciatore con le migliori statistiche di tiri in porta e controlla le quote.")
    if st.button("Carica partite del campionato", use_container_width=True):
        with st.spinner("Caricamento calendario partite..."):
            ev_list, ev_err = fetch_upcoming_events(league_cfg["odds_key"])
        st.session_state["events_list"] = ev_list or []
        st.session_state["events_err"] = ev_err

    if st.session_state.get("events_err"):
        st.error(st.session_state["events_err"])
    elif st.session_state.get("events_list"):
        events = st.session_state["events_list"]
        event_map = {
            f"{e.get('home_team')} vs {e.get('away_team')} ({e.get('commence_time', '')[:10]})": e
            for e in events
        }
        chosen_label = st.selectbox("Seleziona la partita", list(event_map.keys()))
        chosen_ev = event_map[chosen_label]

        if st.button("Analizza Tiri in Porta Giocatori", type="primary", use_container_width=True):
            home_t = chosen_ev.get("home_team", "")
            away_t = chosen_ev.get("away_team", "")
            ev_id = chosen_ev.get("id", "")

            with st.spinner("Analisi statistiche giocatori e quote in corso..."):
                home_shooters, err_h = get_top_shooters_api_football(home_t, league_cfg["af_id"])
                away_shooters, err_a = get_top_shooters_api_football(away_t, league_cfg["af_id"])
                props_odds, err_props = fetch_player_shots_odds(league_cfg["odds_key"], ev_id)

            all_shooters = home_shooters + away_shooters
            all_shooters.sort(key=lambda x: (x["shots_on_per_game"], x["shots_on"]), reverse=True)

            if all_shooters:
                best = all_shooters[0]
                msg_top = (
                    f"Top Tiratore in Porta: **{best['player']}** ({best['team']}) | "
                    f"Media: **{best['shots_on_per_game']}** tiri in porta/partita "
                    f"({best['shots_on']} in porta su {best['shots_tot']} totali in {best['games']} gare - stag. {best['season']})"
                )
                st.success(msg_top)
                st.markdown("**Classifica migliori tiratori delle due squadre:**")
                for s in all_shooters[:6]:
                    riga = (
                        f"- **{s['player']}** ({s['team']}): **{s['shots_on_per_game']}** tiri in porta/partita "
                        f"({s['shots_on']} in porta, {s['goals']} gol, {s['games']} presenze)"
                    )
                    st.write(riga)
            else:
                if err_h:
                    st.warning(err_h)
                if err_a:
                    st.warning(err_a)

            st.divider()
            st.markdown("**Quote Bookmaker - Tiri in Porta:**")
            if props_odds:
                for p in props_odds[:12]:
                    st.write(f"- **{p['player']}** - {p['line']} @ **{p['odd']:.2f}** ({p['bookmaker']})")
            else:
                st.info(err_props or "Nessuna quota tiri in porta pubblicata per questa partita al momento.")

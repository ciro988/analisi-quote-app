import requests
import streamlit as st
from groq import Groq

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")

st.title("⚽ QuotaRadar")
st.caption("Scanner quote 1.10 - 1.20 sui campionati maggiori con analisi del rischio tramite IA.")

try:
    GROQ_KEY = st.secrets["GROQ_API_KEY"]
    ODDS_KEY = st.secrets["ODDS_API_KEY"]
    FOOTBALL_KEY = st.secrets["FOOTBALL_API_KEY"]
except Exception:
    st.error("⚠️ Chiavi API mancanti. Controlla la sezione Secrets di Streamlit.")
    st.stop()

client = Groq(api_key=GROQ_KEY)

LEAGUES = {
    "🇮🇹 Serie A": "soccer_italy_serie_a",
    "🏴 Premier League": "soccer_epl",
    "🇪🇸 LaLiga": "soccer_spain_la_liga",
    "🇩🇪 Bundesliga": "soccer_germany_bundesliga",
    "🇫🇷 Ligue 1": "soccer_france_ligue_one",
}

MARKET_LABELS = {
    "h2h": "1X2 Finale (Esito secco)",
    "totals": "Under / Over Gol",
}


def fetch_filtered_matches(sport_key: str, market_key: str, min_odd: float, max_odd: float):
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
                    label = f"{name} ({point})" if point is not None else name
                    if min_odd <= float(price) <= max_odd:
                        current = best_picks.get(label)
                        if current is None or float(price) > current["odd"]:
                            best_picks[label] = {
                                "pick": label,
                                "odd": float(price),
                                "bookmaker": b_title,
                            }

        if best_picks:
            matches.append({
                "match": f"{home} vs {away}",
                "commence_time": commence,
                "picks": list(best_picks.values()),
            })

    return matches, None


def analyze_risk_with_ai(match_name: str, league_name: str, market_label: str, pick_label: str, odd: float):
    prompt = (
        f"Analizza il rischio di questa selezione calcistica in modo sintetico, oggettivo e prudente in italiano:\n"
        f"- Campionato: {league_name}\n"
        f"- Partita: {match_name}\n"
        f"- Mercato: {market_label}\n"
        f"- Selezione: {pick_label}\n"
        f"- Quota: {odd:.2f}\n\n"
        f"Indica: 1) Livello di rischio (Basso/Medio/Alto), 2) Principali fattori di attenzione su una quota così bassa, "
        f"3) Sintesi finale (senza incitamento al gioco)."
    )
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=350,
    )
    return completion.choices[0].message.content


col1, col2 = st.columns(2)
with col1:
    selected_league_name = st.selectbox("Campionato", list(LEAGUES.keys()))
with col2:
    min_odd, max_odd = st.slider(
        "Fascia Quota",
        min_value=1.01,
        max_value=2.00,
        value=(1.10, 1.20),
        step=0.01,
    )

market = st.selectbox(
    "Mercato base (The Odds API)",
    ["h2h", "totals"],
    format_func=lambda x: MARKET_LABELS.get(x, x),
)

if st.button("🔍 Cerca partite nella fascia quota", type="primary", use_container_width=True):
    with st.spinner("Scansione quote in corso..."):
        results, err = fetch_filtered_matches(
            LEAGUES[selected_league_name],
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
        st.info("Nessuna partita trovata nella fascia quota selezionata per questo campionato e mercato.")
    else:
        for idx, item in enumerate(results):
            with st.container(border=True):
                st.subheader(item["match"])
                st.caption(f"Orario UTC: {item['commence_time']}")
                for p_idx, pick in enumerate(item["picks"]):
                    st.write(f"**Esito:** {pick['pick']} — **Quota:** {pick['odd']:.2f} ({pick['bookmaker']})")
                    btn_key = f"ai_{idx}_{p_idx}_{item['match']}_{pick['pick']}"
                    if st.button("🤖 Analizza rischio con IA", key=btn_key):
                        with st.spinner("Valutazione IA in corso..."):
                            ai_text = analyze_risk_with_ai(
                                item["match"],
                                st.session_state.get("scan_league", ""),
                                st.session_state.get("scan_market_label", ""),
                                pick["pick"],
                                pick["odd"],
                            )
                        st.markdown(ai_text)

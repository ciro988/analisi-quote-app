import streamlit as st
import requests
from groq import Groq

st.set_page_config(page_title="Scanner Quote & IA", page_icon="⚽", layout="centered")

st.title("⚽ Scanner Quote 1.10 - 1.20 + IA")
st.caption("Filtro automatico sui campionati maggiori con analisi contestuale.")

try:
    GROQ_KEY = st.secrets["GROQ_API_KEY"]
    ODDS_KEY = st.secrets["ODDS_API_KEY"]
    FOOTBALL_KEY = st.secrets["FOOTBALL_API_KEY"]
except Exception:
    st.error("⚠️ Chiavi API mancanti. Configurale nella sezione Secrets di Streamlit.")
    st.stop()

LEAGUES = {
    "🇮🇹 Serie A": "soccer_italy_serie_a",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": "soccer_epl",
    "🇪🇸 LaLiga": "soccer_spain_la_liga",
    "🇩🇪 Bundesliga": "soccer_germany_bundesliga",
    "🇫🇷 Ligue 1": "soccer_france_ligue_one",
}

col1, col2 = st.columns(2)
with col1:
    selected_league_name = st.selectbox("Campionato", list(LEAGUES.keys()))
with col2:
    min_odd, max_odd = st.slider("Fascia Quota", 1.05, 1.35, (1.10, 1.20), step=0.01)

market = st.selectbox(
    "Mercato base (The Odds API)",
    ["double_chance", "h2h", "totals"],
    format_func=lambda x: {
        "double_chance": "Doppia Chance (1X / X2 / 12)",
        "h2h": "1X2 Finale (Esito secco)",
        "totals": "Under / Over Gol"
    }[x]
)

def fetch_filtered_matches(sport_key, market_key, q_min, q_max):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds/"
    params = {
        "apiKey": ODDS_KEY,
        "regions": "eu",
        "markets": market_key,
        "oddsFormat": "decimal"
    }
    resp = requests.get(url, params=params, timeout=15)
    if resp.status_code != 200:
        return None, f"Errore API Quote ({resp.status_code}): {resp.text}"

    matches = []
    for event in resp.json():
        home = event.get("home_team", "")
        away = event.get("away_team", "")
        commence = event.get("commence_time", "")[:16].replace("T", " ")

        best_picks = {}
        for bookie in event.get("bookmakers", []):
            b_title = bookie.get("title", "")
            for m in bookie.get("markets", []):
                if m.get("key") != market_key:
                    continue
                for outcome in m.get("outcomes", []):
                    price = outcome.get("price", 0)
                    name = outcome.get("name", "")
                    point = outcome.get("point", "")
                    label = f"{name} {point}".strip()
                    if q_min <= price <= q_max:
                        if label not in best_picks or price > best_picks[label]["price"]:
                            best_picks[label] = {"price": price, "bookie": b_title}

        if best_picks:
            matches.append({
                "match": f"{home} vs {away}",
                "time": commence,
                "picks": best_picks
            })
    return matches, None

def ask_groq_analysis(match_info, pick_label, odd_value):
    client = Groq(api_key=GROQ_KEY)
    prob_implicita = round(100 / odd_value, 1)
    prompt = (
        f"Partita: {match_info['match']} (Data UTC: {match_info['time']}).\n"
        f"Esito individuato: '{pick_label}' a quota {odd_value} (probabilità implicita {prob_implicita}%).\n"
        "Agisci come un analista calcistico prudente e obiettivo. In massimo 4 punti elenco brevi in italiano:\n"
        "1. Valuta se il contesto tecnico giustifica una probabilità reale superiore alla soglia di pareggio.\n"
        "2. Indica i principali rischi nascosti (turnover per coppe, assenze chiave, stanchezza, squadra avversaria chiusa).\n"
        "3. Dai un giudizio sintetico (Basso rischio / Rischio medio / Da evitare).\n"
        "Non inventare risultati recenti che non conosci con certezza."
    )
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=350,
    )
    return completion.choices[0].message.content

if st.button("🔍 Cerca partite nella fascia quota", type="primary", use_container_width=True):
    with st.spinner("Scansione quote in corso..."):
        results, err = fetch_filtered_matches(LEAGUES[selected_league_name], market, min_odd, max_odd)

    if err:
        st.error(err)
    elif not results:
        st.info("Nessuna partita trovata in questa fascia quota per il campionato e mercato selezionati.")
    else:
        st.success(f"Trovate {len(results)} partite con quote tra {min_odd:.2f} e {max_odd:.2f}")
        for idx, item in enumerate(results):
            with st.container(border=True):
                st.subheader(item["match"])
                st.caption(f"🕒 Orario (UTC): {item['time']}")
                for label, info in item["picks"].items():
                    break_even = round(100 / info["price"], 1)
                    st.markdown(
                        f"**Esito:** `{label}` — **Quota:** `{info['price']}` "
                        f"*(Bookie: {info['bookie']} | Soglia pareggio: {break_even}%)*"
                    )
                    if st.button(f"🤖 Analizza rischio con IA ({label})", key=f"ai_{idx}_{label}"):
                        with st.spinner("Analisi IA in corso..."):
                            analysis = ask_groq_analysis(item, label, info["price"])
                            st.markdown(analysis)

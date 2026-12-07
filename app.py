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
        if p_resp.

import datetime
import re
import unicodedata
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
    "Champions League": {"odds_key": "soccer_uefa_champs_league", "af_id": 2},
    "Europa League": {"odds_key": "soccer_uefa_europa_league", "af_id": 3},
    "Conference League": {"odds_key": "soccer_uefa_europa_conference_league", "af_id": 848},
}

MARKET_LABELS = {
    "h2h": "1X2 Finale (Esito secco)",
    "totals": "Under / Over Gol",
}


def _norm_text(text):
    nfkd = unicodedata.normalize("NFKD", text or "")
    ascii_only = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9\s]", " ", ascii_only.lower()).strip()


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


def fetch_player_shots_odds_map(sport_key, event_id):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
    params = {
        "apiKey": ODDS_KEY,
        "regions": "eu,uk,us",
        "markets": "player_shots_on_target",
        "oddsFormat": "decimal",
    }
    resp = requests.get(url, params=params, timeout=20)
    if resp.status_code != 200:
        return {}, f"Quote tiri in porta non disponibili ({resp.status_code})."

    data = resp.json()
    best_by_player = {}

    for bookie in data.get("bookmakers", []):
        b_title = bookie.get("title", "Bookmaker")
        for m in bookie.get("markets", []):
            if m.get("key") != "player_shots_on_target":
                continue
            for outcome in m.get("outcomes", []):
                raw_player = outcome.get("description") or outcome.get("name", "")
                side = outcome.get("name", "")
                point = outcome.get("point")
                price = outcome.get("price")
                if not raw_player or price is None:
                    continue

                odd_val = float(price)
                norm_p = _norm_text(raw_player)
                line_label = f"{side} {point} in porta".strip() if point is not None else side
                is_over = side.lower() == "over"

                existing = best_by_player.get(norm_p)
                if existing is None:
                    best_by_player[norm_p] = {
                        "raw_name": raw_player,
                        "line": line_label,
                        "odd": odd_val,
                        "bookmaker": b_title,
                        "is_over": is_over,
                    }
                else:
                    if (is_over and not existing["is_over"]) or (
                        is_over == existing["is_over"] and odd_val > existing["odd"]
                    ):
                        best_by_player[norm_p] = {
                            "raw_name": raw_player,
                            "line": line_label,
                            "odd": odd_val,
                            "bookmaker": b_title,
                            "is_over": is_over,
                        }

    return best_by_player, None


def _match_player_odd(player_name, odds_map):
    if not odds_map or not player_name:
        return None
    norm_player = _norm_text(player_name)
    if norm_player in odds_map:
        return odds_map[norm_player]

    p_tokens = [t for t in norm_player.split() if len(t) > 1]
    if not p_tokens:
        return None

    last_name = p_tokens[-1]
    best_candidate = None
    best_score = 0

    for k, val in odds_map.items():
        k_tokens = k.split()
        score = 0
        if last_name in k_tokens:
            score += 2
        for tok in p_tokens:
            if tok in k_tokens:
                score += 1
        if score > best_score:
            best_score = score
            best_candidate = val

    return best_candidate if best_score >= 2 else None


def _clean_team_queries(team_name):
    queries = [team_name.strip()]
    prefixes = ["AS ", "AC ", "FC ", "SS ", "US ", "SSC ", "CF ", "RC ", "SC ", "OGC "]
    cleaned = team_name.strip()
    for p in prefixes:
        if cleaned.upper().startswith(p):
            cleaned = cleaned[len(p):].strip()
            queries.append(cleaned)
            break
    words = cleaned.split()
    if len(words) > 1:
        queries.append(words[0])
        queries.append(words[-1])
    seen = []
    for q in queries:
        if q and q not in seen:
            seen.append(q)
    return seen


@st.cache_data(ttl=3600, show_spinner=False)
def get_top_shooters_api_football(team_name, league_id):
    headers = {"x-apisports-key": FOOTBALL_KEY}
    base_url = "https://v3.football.api-sports.io"

    team_id = None
    resolved_team = team_name

    for q in _clean_team_queries(team_name):
        t_resp = requests.get(f"{base_url}/teams", headers=headers, params={"search": q}, timeout=15)
        if t_resp.status_code in (401, 403):
            return [], f"Chiave API-Football non attiva o non valida ({t_resp.status_code})."
        if t_resp.status_code != 200:
            continue
        teams_data = t_resp.json().get("response", [])
        if teams_data:
            team_id = teams_data[0]["team"]["id"]
            resolved_team = teams_data[0]["team"]["name"]
            break

    if not team_id:
        return [], f"Squadra {team_name} non trovata su API-Football."

    current_year = datetime.date.today().year
    seasons_to_try = [current_year, current_year - 1, current_year - 2]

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

            if shots_on > 0 and games > 0:
                temp.append({
                    "player": p_info.get("name", "Giocatore"),
                    "team": resolved_team,
                    "season": season,
                    "games": games,
                    "shots_on": shots_on,
                    "avg_shots_on": round(shots_on / games, 2),
                })

        if temp:
            ranked = sorted(temp, key=lambda x: (x["avg_shots_on"], x["shots_on"]), reverse=True)
            return ranked[:6], None

    return [], f"Nessuna statistica tiri in porta trovata per {resolved_team}."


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


def analyze_player_shots_risk_with_ai(match_name, league_name, player_stat):
    odd_info = (
        f"{player_stat['odd']:.2f} ({player_stat['line']} su {player_stat['bookmaker']})"
        if player_stat.get("odd") is not None
        else "Non disponibile"
    )
    lines = [
        "Analizza il rischio statistico e di quota di questo calciatore sui tiri in porta in italiano:",
        f"- Campionato: {league_name}",
        f"- Partita: {match_name}",
        f"- Calciatore: {player_stat['player']} ({player_stat['team']})",
        f"- Media tiri in porta a partita: {player_stat['avg_shots_on']}",
        f"- Tiri in porta totali: {player_stat['shots_on']} in {player_stat['games']} presenze (stag. {player_stat['season']})",
        f"- Quota tiri in porta: {odd_info}",
        "Indica in 3 punti brevi:",
        "1) Livello di rischio (Basso / Medio / Alto)",
        "2) Coerenza tra media tiri in porta e quota",
        "3) Sintesi finale oggettiva (senza incitare al gioco).",
    ]
    prompt = "\n".join(lines)
    completion = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    )
    return completion

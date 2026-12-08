import json
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from groq import Groq

# ==============================================================================
# CONFIGURAZIONE PAGINA & TEMA VISIVO
# ==============================================================================
st.set_page_config(
    page_title="QuotaRadar — Highlightly Pro Dashboard",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROME_TZ = ZoneInfo("Europe/Rome")

st.markdown(
    """
    <style>
        .stApp {
            background: radial-gradient(circle at top left, #0f172a 0%, #090d16 55%, #060911 100%);
            color: #e2e8f0;
        }
        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 3rem;
            max-width: 1280px;
        }
        .qr-hero {
            background: linear-gradient(125deg, #0b2538 0%, #0d3b2e 55%, #111827 100%);
            border: 1px solid rgba(52, 211, 153, 0.25);
            border-radius: 20px;
            padding: 22px 24px;
            margin-bottom: 18px;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.45);
        }
        .qr-badge {
            display: inline-block;
            background: rgba(16, 185, 129, 0.16);
            border: 1px solid rgba(52, 211, 153, 0.4);
            color: #6ee7b7;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            padding: 4px 10px;
            border-radius: 999px;
            margin-bottom: 8px;
        }
        .qr-title {
            font-size: 1.9rem;
            font-weight: 800;
            color: #f8fafc;
            margin: 0;
            line-height: 1.2;
        }
        .qr-sub {
            color: #cbd5e1;
            font-size: 0.94rem;
            margin-top: 6px;
            margin-bottom: 0;
        }
        .qr-card {
            background: rgba(17, 24, 39, 0.78);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 16px;
            padding: 16px 18px;
            margin-bottom: 14px;
            backdrop-filter: blur(8px);
        }
        .qr-card-title {
            font-size: 1rem;
            font-weight: 700;
            color: #f1f5f9;
            margin-bottom: 8px;
        }
        .qr-pill {
            display: inline-block;
            background: rgba(59, 130, 246, 0.15);
            border: 1px solid rgba(96, 165, 250, 0.35);
            color: #93c5fd;
            padding: 3px 9px;
            border-radius: 999px;
            font-size: 0.78rem;
            margin-right: 6px;
            margin-bottom: 6px;
        }
        div[data-testid="stMetric"] {
            background: rgba(15, 23, 42, 0.85);
            border: 1px solid rgba(148, 163, 184, 0.16);
            padding: 12px 14px;
            border-radius: 14px;
        }
        .stButton > button {
            border-radius: 12px;
            font-weight: 700;
            padding: 0.55rem 1rem;
            border: 1px solid rgba(52, 211, 153, 0.35);
            background: linear-gradient(90deg, #059669 0%, #0d9488 100%);
            color: #ffffff;
        }
        .stButton > button:hover {
            filter: brightness(1.08);
            border-color: #6ee7b7;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# GESTIONE SECRETS & CHIAVI API
# ==============================================================================
def get_secret(key_name: str, default: str = "") -> str:
    try:
        val = st.secrets.get(key_name, default)
        return str(val).strip() if val is not None else default
    except Exception:
        return default


GROQ_API_KEY = get_secret("GROQ_API_KEY")
ODDS_API_KEY = get_secret("ODDS_API_KEY")
HIGHLIGHTLY_API_KEY = get_secret("HIGHLIGHTLY_API_KEY") or get_secret("SPORTAPI_KEY")


# ==============================================================================
# OROLOGIO REAL-TIME (HTML/JS INJECTION)
# ==============================================================================
def render_header() -> None:
    now_str = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    st.markdown(
        f"""
        <div class="qr-hero">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                    <div class="qr-badge">⚡ QUOTARADAR PRO · HIGHLIGHTLY ENGINE</div>
                    <h1 class="qr-title">⚽ QuotaRadar</h1>
                    <p class="qr-sub">Quote live, tiri totali e in porta, cartellini, minuti, classifiche, formazioni, box score, corner, meteo e pronostici IA.</p>
                </div>
                <div id="qr-live-clock" style="background:rgba(2,6,23,0.68); border:1px solid rgba(52,211,153,0.35); color:#a7f3d0; padding:8px 14px; border-radius:999px; font-family:monospace; font-size:0.9rem; font-weight:700;">
                    🕒 Ora: {now_str}
                </div>
            </div>
        </div>
        <script>
            (function() {{
                function updateClock() {{
                    const el = document.getElementById("qr-live-clock");
                    if (!el) return;
                    const now = new Date();
                    const fmt = new Intl.DateTimeFormat("it-IT", {{
                        timeZone: "Europe/Rome",
                        day: "2-digit",
                        month: "2-digit",
                        year: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit"
                    }});
                    el.textContent = "🕒 Ora: " + fmt.format(now).replace(", ", " · ");
                }}
                updateClock();
                if (window.__qrClockInterval) clearInterval(window.__qrClockInterval);
                window.__qrClockInterval = setInterval(updateClock, 1000);
            }})();
        </script>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# CLIENT HIGHLIGHTLY (SOCCER + FALLBACK ALL-SPORTS FOOTBALL)
# ==============================================================================
HIGHLIGHTLY_BASES = [
    ("https://soccer.highlightly.net", "soccer"),
    ("https://sports.highlightly.net/football", "all_sports"),
]


class HighlightlyError(Exception):
    pass


def _build_headers(api_key: str, is_rapid: bool = False) -> dict:
    headers = {"Accept": "application/json"}
    if not api_key:
        return headers
    if is_rapid or api_key.startswith("rapid_"):
        headers["x-rapidapi-key"] = api_key
    else:
        headers["x-api-key"] = api_key
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


@st.cache_data(ttl=120, show_spinner=False)
def hl_get(path: str, params_json: str = "{}", api_key: str = "") -> dict:
    if not api_key:
        raise HighlightlyError("Chiave HIGHLIGHTLY_API_KEY non impostata nei Secrets.")

    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    last_error = "Nessuna risposta valida da Highlightly."

    for base_url, mode in HIGHLIGHTLY_BASES:
        url = f"{base_url}{clean_path}"
        for is_rapid in (False, True):
            try:
                resp = requests.get(
                    url,
                    params=params,
                    headers=_build_headers(api_key, is_rapid=is_rapid),
                    timeout=18,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if isinstance(data, dict):
                        return data
                    if isinstance(data, list):
                        return {"data": data}
                elif resp.status_code in (401, 403):
                    last_error = f"HTTP {resp.status_code} su {url} (verifica API Key / piano)."
                elif resp.status_code == 404:
                    last_error = f"HTTP 404 su {url} ({mode})."
                elif resp.status_code == 429:
                    last_error = "Limite richieste Highlightly raggiunto (HTTP 429)."
                else:
                    last_error = f"HTTP {resp.status_code} su {url}: {resp.text[:180]}"
            except requests.RequestException as exc:
                last_error = f"Errore di rete su {url}: {exc}"

    raise HighlightlyError(last_error)


def extract_items(payload: dict | list) -> list:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("data", "matches", "fixtures", "items", "results", "players", "teams", "leagues", "standings"):
        val = payload.get(key)
        if isinstance(val, list):
            return val
        if isinstance(val, dict):
            for sub_key in ("data", "items", "list", "matches", "standings"):
                if isinstance(val.get(sub_key), list):
                    return val[sub_key]
    return []


# ==============================================================================
# HELPER CAMPIONATI, PARTITE, STATISTICHE, GIOCATORI, QUOTE & METEO
# ==============================================================================
POPULAR_LEAGUES = [
    ("Serie A (Italia)", "Italy", "Serie A"),
    ("Premier League (Inghilterra)", "England", "Premier League"),
    ("La Liga (Spagna)", "Spain", "La Liga"),
    ("Bundesliga (Germania)", "Germany", "Bundesliga"),
    ("Ligue 1 (Francia)", "France", "Ligue 1"),
    ("UEFA Champions League", "", "Champions League"),
]

STADIUM_COORDS = {
    "inter": (45.4781, 9.1240, "Milano"),
    "ac milan": (45.4781, 9.1240, "Milano"),
    "milan": (45.4781, 9.1240, "Milano"),
    "juventus": (45.1096, 7.6413, "Torino"),
    "torino": (45.0418, 7.6500, "Torino"),
    "roma": (41.9341, 12.4547, "Roma"),
    "lazio": (41.9341, 12.4547, "Roma"),
    "napoli": (40.8280, 14.1931, "Napoli"),
    "atalanta": (45.7089, 9.6808, "Bergamo"),
    "fiorentina": (43.7808, 11.2826, "Firenze"),
    "bologna": (44.4922, 11.3099, "Bologna"),
    "udinese": (46.0815, 13.2002, "Udine"),
    "frosinone": (41.6480, 13.3420, "Frosinone"),
    "cagliari": (39.2007, 9.1381, "Cagliari"),
    "venezia": (45.4408, 12.3155, "Venezia"),
    "lecce": (40.3653, 18.2098, "Lecce"),
    "sassuolo": (44.5311, 10.8644, "Sassuolo"),
    "como": (45.8104, 9.0778, "Como"),
    "parma": (44.7959, 10.3383, "Parma"),
    "genoa": (44.4165, 8.9525, "Genova"),
    "monza": (45.6156, 9.2811, "Monza"),
}


@st.cache_data(ttl=1800, show_spinner=False)
def resolve_league_info(country: str, league_name: str, api_key: str) -> dict:
    params = {"limit": 50}
    if league_name:
        params["leagueName"] = league_name
    if country:
        params["countryName"] = country
    res = hl_get("/leagues", json.dumps(params), api_key)
    items = extract_items(res)
    if not items and country:
        res = hl_get("/leagues", json.dumps({"limit": 100, "leagueName": league_name}), api_key)
        items = extract_items(res)

    chosen = items[0] if items else {}
    seasons = chosen.get("seasons") or []
    latest_season = datetime.now(ROME_TZ).year
    if isinstance(seasons, list) and seasons:
        parsed_seasons = []
        for s in seasons:
            if isinstance(s, dict):
                yr = s.get("season") or s.get("year")
            else:
                yr = s
            try:
                parsed_seasons.append(int(str(yr)[:4]))
            except Exception:
                pass
        if parsed_seasons:
            latest_season = max(parsed_seasons)

    return {
        "id": chosen.get("id"),
        "name": chosen.get("name") or league_name,
        "country": (chosen.get("country") or {}).get("name", country) if isinstance(chosen.get("country"), dict) else country,
        "season": latest_season,
        "raw": chosen,
    }


def _match_team_name(obj: dict, side: str) -> str:
    if not isinstance(obj, dict):
        return ""
    for k in (f"{side}Team", side, f"{side}_team"):
        sub = obj.get(k)
        if isinstance(sub, dict) and sub.get("name"):
            return str(sub["name"])
        if isinstance(sub, str) and sub:
            return sub
    return str(obj.get(f"{side}TeamName") or obj.get(f"{side}_name") or "")


def _match_score(obj: dict) -> str:
    for k in ("score", "result", "ftScore", "fullTimeScore"):
        val = obj.get(k)
        if isinstance(val, dict):
            h = val.get("home")
            a = val.get("away")
            if h is not None and a is not None:
                return f"{h} - {a}"
        elif isinstance(val, str) and val:
            return val
    hg = obj.get("homeGoals") if obj.get("homeGoals") is not None else obj.get("homeScore")
    ag = obj.get("awayGoals") if obj.get("awayGoals") is not None else obj.get("awayScore")
    if hg is not None and ag is not None:
        return f"{hg} - {ag}"
    return "-"


def _match_date_str(obj: dict) -> str:
    for k in ("date", "startDate", "timestamp", "utcDate", "matchDate"):
        val = obj.get(k)
        if val:
            return str(val)[:10]
    return ""


@st.cache_data(ttl=300, show_spinner=False)
def fetch_matches_for_league(league_id: int | None, season: int, date_from: str, date_to: str, api_key: str) -> list[dict]:
    params: dict = {"limit": 100}
    if league_id:
        params["leagueId"] = league_id
    if season:
        params["season"] = season
    if date_from:
        params["date"] = date_from
        params["fromDate"] = date_from
    if date_to:
        params["toDate"] = date_to

    try:
        res = hl_get("/matches", json.dumps(params), api_key)
        items = extract_items(res)
        if items:
            return items
    except HighlightlyError:
        pass

    fallback_params = {"limit": 100}
    if league_id:
        fallback_params["leagueId"] = league_id
    if season:
        fallback_params["season"] = season
    res = hl_get("/matches", json.dumps(fallback_params), api_key)
    return extract_items(res)


@st.cache_data(ttl=300, show_spinner=False)
def fetch_weather(team_home: str, match_date_str: str) -> dict:
    key_norm = (team_home or "").lower()
    lat, lon, city = 41.9028, 12.4964, "Roma"
    for k, coords in STADIUM_COORDS.items():
        if k in key_norm:
            lat, lon, city = coords
            break

    try:
        target_dt = datetime.strptime(match_date_str[:10], "%Y-%m-%d").date()
    except Exception:
        target_dt = datetime.now(ROME_TZ).date()

    today_dt = datetime.now(ROME_TZ).date()
    try:
        if target_dt < today_dt:
            url = "https://archive-api.open-meteo.com/v1/archive"
        else:
            url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": target_dt.isoformat(),
            "end_date": target_dt.isoformat(),
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
            "timezone": "Europe/Rome",
        }
        r = requests.get(url, params=params, timeout=12)
        if r.status_code == 200:
            daily = (r.json() or {}).get("daily") or {}
            tmax = (daily.get("temperature_2m_max") or ["N/D"])[0]
            tmin = (daily.get("temperature_2m_min") or ["N/D"])[0]
            rain = (daily.get("precipitation_sum") or ["N/D"])[0]
            wind = (daily.get("wind_speed_10m_max") or ["N/D"])[0]
            return {
                "citta": city,
                "data": target_dt.isoformat(),
                "temp_min": tmin,
                "temp_max": tmax,
                "pioggia_mm": rain,
                "vento_kmh": wind,
            }
    except Exception:
        pass

    return {
        "citta": city,
        "data": target_dt.isoformat(),
        "temp_min": "N/D",
        "temp_max": "N/D",
        "pioggia_mm": "N/D",
        "vento_kmh": "N/D",
    }


@st.cache_data(ttl=120, show_spinner=False)
def fetch_odds_football(odds_key: str) -> list[dict]:
    if not odds_key:
        return []
    try:
        r = requests.get(
            "https://api.the-odds-api.com/v4/sports/soccer_italy_serie_a/odds",
            params={
                "apiKey": odds_key,
                "regions": "eu",
                "markets": "h2h,totals",
                "oddsFormat": "decimal",
            },
            timeout=14,
        )
        if r.status_code == 200 and isinstance(r.json(), list):
            return r.json()
    except Exception:
        pass
    return []


def parse_number_safe(val) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace("%", "").replace(",", ".").strip()
    m = re.search(r"-?\d+(\.\d+)?", s)
    return float(m.group(0)) if m else 0.0


def extract_corners_from_stats_payload(stats_payload: dict) -> tuple[float, float]:
    home_c, away_c = 0.0, 0.0
    teams_block = stats_payload.get("data") if isinstance(stats_payload.get("data"), list) else stats_payload
    if isinstance(teams_block, list):
        for idx, team_entry in enumerate(teams_block[:2]):
            st_list = team_entry.get("statistics") or team_entry.get("stats") or []
            c_val = 0.0
            if isinstance(st_list, list):
                for item in st_list:
                    label = str(item.get("displayName") or item.get("name") or item.get("type") or "").lower()
                    if "corner" in label:
                        c_val = parse_number_safe(item.get("value"))
                        break
            elif isinstance(st_list, dict):
                for k, v in st_list.items():
                    if "corner" in str(k).lower():
                        c_val = parse_number_safe(v)
                        break
            if idx == 0:
                home_c = c_val
            else:
                away_c = c_val
    return home_c, away_c


def ask_groq_forecast(prompt: str, groq_key: str) -> str:
    if not groq_key:
        return "⚠️ Chiave `GROQ_API_KEY` non configurata nei Secrets: impossibile generare i pronostici IA."
    try:
        client = Groq(api_key=groq_key)
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Sei un analista sportivo quantitativo esperto di calcio e quote. "
                        "Rispondi in italiano in modo chiaro, sintetico e strutturato, fornendo 2-3 pronostici "
                        "con motivazione statistica e percentuale stimata di esattezza."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.35,
            max_tokens=750,
        )
        return completion.choices[0].message.content or "Nessuna risposta generata dal modello."
    except Exception as exc:
        return f"⚠️ Errore chiamata Groq IA: {exc}"


# ==============================================================================
# INTESTAZIONE & CONTROLLI GLOBALI CON AGGIORNAMENTO AUTOMATICO
# ==============================================================================
render_header()

SECTIONS = [
    "1. Quote Live & Mercati",
    "2. Tiri, Partite, Minuti & Cartellini (Box Score)",
    "3. Classifica Campionato",
    "4. Risultati, Prossime Partite & H2H",
    "5. Corner Prossime Partite, Meteo & Pronostici IA",
    "6. Giocatori, Formazioni & Statistiche Squadra",
]

with st.container():
    st.markdown('<div class="qr-card"><div class="qr-card-title">🎛️ Navigazione Rapida & Selezione Competizione</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([2.2, 1.5, 0.8])

    with c1:
        selected_section = st.selectbox(
            "Sezione attiva (aggiornamento istantaneo)",
            options=SECTIONS,
            index=0,
            key="qr_active_section",
        )

    with c2:
        league_labels = [x[0] for x in POPULAR_LEAGUES] + ["Personalizzata..."]
        selected_league_label = st.selectbox(
            "Campionato / Coppa",
            options=league_labels,
            index=0,
            key="qr_league_select",
        )

    with c3:
        st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
        if st.button("🔄 Svuota Cache", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    custom_country, custom_league = "", ""
    if selected_league_label == "Personalizzata...":
        cc1, cc2 = st.columns(2)
        with cc1:
            custom_country = st.text_input("Nazione (es. Italy, England)", value="Italy")
        with cc2:
            custom_league = st.text_input("Nome competizione (es. Serie A)", value="Serie A")

    st.markdown("</div>", unsafe_allow_html=True)

if not HIGHLIGHTLY_API_KEY:
    st.error("Chiave `HIGHLIGHTLY_API_KEY` mancante nei Secrets di Streamlit. Aggiungila per interrogare Highlightly.")
    st.stop()

if selected_league_label == "Personalizzata...":
    target_country, target_league_name = custom_country.strip(), custom_league.strip()
else:
    _, target_country, target_league_name = next(x for x in POPULAR_LEAGUES if x[0] == selected_league_label)

try:
    league_info = resolve_league_info(target_country, target_league_name, HIGHLIGHTLY_API_KEY)
except HighlightlyError as err:
    st.error(f"Errore recupero campionato Highlightly: {err}")
    st.stop()

active_league_id = league_info.get("id")
active_season = league_info.get("season") or datetime.now(ROME_TZ).year

m1, m2, m3, m4 = st.columns(4)
m1.metric("Competizione", league_info.get("name") or target_league_name)
m2.metric("Paese / Area", league_info.get("country") or target_country or "Internazionale")
m3.metric("Stagione", str(active_season))
m4.metric("Provider Statistiche", "Highlightly")


# ==============================================================================
# SEZIONE 1: QUOTE LIVE & MERCATI
# ==============================================================================
if selected_section == "1. Quote Live & Mercati":
    st.markdown("### 📊 Quote Live & Mercati (The Odds API)")
    bookmaker_filter = st.text_input("Filtro Bookmaker (opzionale, es. Bet365, Pinnacle, Unibet)", value="")

    odds_events = fetch_odds_football(ODDS_API_KEY)
    if not ODDS_API_KEY:
        st.warning("Chiave `ODDS_API_KEY` non configurata nei Secrets. Aggiungila per visualizzare le quote live.")
    elif not odds_events:
        st.info("Nessuna quota disponibile al momento o quota mensile The Odds API esaurita.")
    else:
        rows = []
        for ev in odds_events:
            home_t = ev.get("home_team", "")
            away_t = ev.get("away_team", "")
            commence = str(ev.get("commence_time", ""))[:16].replace("T", " ")
            for bk in ev.get("bookmakers", []):
                bk_title = bk.get("title", "")
                if bookmaker_filter.strip() and bookmaker_filter.strip().lower() not in bk_title.lower():
                    continue
                h2h_str = "-"
                ou_str = "-"
                for mkt in bk.get("markets", []):
                    mkey = mkt.get("key")
                    outcomes = mkt.get("outcomes", [])
                    if mkey == "h2h" and outcomes:
                        h2h_str = " | ".join(f"{o.get('name')}: {o.get('price')}" for o in outcomes[:3])
                    elif mkey == "totals" and outcomes:
                        ou_str = " | ".join(
                            f"{o.get('name')} {o.get('point', '')}: {o.get('price')}" for o in outcomes[:2]
                        )
                rows.append(
                    {
                        "Data/Ora": commence,
                        "Partita": f"{home_t} vs {away_t}",
                        "Bookmaker": bk_title,
                        "1X2 (H2H)": h2h_str,
                        "Over/Under": ou_str,
                    }
                )
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun bookmaker corrisponde al filtro inserito.")


# ==============================================================================
# SEZIONE 2: TIRI, PARTITE, MINUTI & CARTELLINI (BOX SCORE + MATCH STATS)
# ==============================================================================
elif selected_section == "2. Tiri, Partite, Minuti & Cartellini (Box Score)":
    st.markdown("### 🎯 Tiri Totali & In Porta, Minuti Giocati e Cartellini (Highlightly Box Score)")

    try:
        matches_list = fetch_matches_for_league(active_league_id, active_season, "", "", HIGHLIGHTLY_API_KEY)
    except HighlightlyError as err:
        st.error(f"Errore caricamento partite: {err}")
        matches_list = []

    if not matches_list:
        st.warning("Nessuna partita trovata per la competizione selezionata.")
    else:
        match_options = {}
        for idx, m in enumerate(matches_list):
            mid = m.get("id") or m.get("matchId") or idx
            h_name = _match_team_name(m, "home") or "Squadra Casa"
            a_name = _match_team_name(m, "away") or "Squadra Trasferta"
            d_str = _match_date_str(m)
            sc_str = _match_score(m)
            label = f"[{mid}] {d_str} · {h_name} vs {a_name} ({sc_str})"
            match_options[label] = str(mid)

        chosen_label = st.selectbox("Seleziona una partita", options=list(match_options.keys()), key="qr_box_match")
        selected_match_id = match_options[chosen_label]

        try:
            box_data = hl_get(f"/box-score/{selected_match_id}", "{}", HIGHLIGHTLY_API_KEY)
            player_rows = []
            teams_arr = box_data.get("data") if isinstance(box_data.get("data"), list) else []
            if not teams_arr and isinstance(box_data, dict):
                for k, v in box_data.items():
                    if isinstance(v, list) and v and isinstance(v[0], dict) and ("players" in v[0] or "team" in v[0]):
                        teams_arr = v
                        break

            for team_block in teams_arr:
                t_info = team_block.get("team") if isinstance(team_block.get("team"), dict) else {}
                t_name = t_info.get("name") or team_block.get("teamName") or "Squadra"
                for p in team_block.get("players") or []:
                    p_info = p.get("player") if isinstance(p.get("player"), dict) else p
                    st_block = p.get("statistics") if isinstance(p.get("statistics"), dict) else p

                    p_name = p_info.get("name") or p_info.get("fullName") or p.get("name") or "Giocatore"
                    pos = p.get("position") or p_info.get("position") or "-"
                    mins = p.get("minutesPlayed") if p.get("minutesPlayed") is not None else st_block.get("minutesPlayed", 0)
                    shots_tot = st_block.get("shotsTotal", st_block.get("totalShots", 0))
                    shots_on = st_block.get("shotsOnTarget", st_block.get("shotsOnGoal", 0))
                    goals = st_block.get("goalsScored", st_block.get("goals", 0))
                    assists = st_block.get("assists", 0)
                    yc = st_block.get("yellowCards", st_block.get("cardsYellow", 0))
                    syc = st_block.get("secondYellowCards", 0)
                    rc = st_block.get("redCards", st_block.get("cardsRed", 0))
                    fouls = st_block.get("foulsCommitted", st_block.get("fouledOthers", 0))

                    player_rows.append(
                        {
                            "Squadra": t_name,
                            "Giocatore": p_name,
                            "Ruolo": pos,
                            "Minuti": mins,
                            "Tiri": shots_tot,
                            "In Porta": shots_on,
                            "Gol": goals,
                            "Assist": assists,
                            "Gialli": yc,
                            "2° Giallo": syc,
                            "Rossi": rc,
                            "Falli": fouls,
                        }
                    )

            if player_rows:
                df_box = pd.DataFrame(player_rows)
                st.dataframe(df_box, use_container_width=True, hide_index=True)
            else:
                st.info("Box Score non ancora disponibile o vuoto per questo match ID (spesso popolato a partita avviata o conclusa).")

            try:
                ms_data = hl_get(f"/statistics/{selected_match_id}", "{}", HIGHLIGHTLY_API_KEY)
                ms_items = extract_items(ms_data)
                if ms_items:
                    st.markdown("#### 📈 Statistiche Aggregato Squadra (Match Statistics)")
                    ms_rows = []
                    for entry in ms_items:
                        t_name = (entry.get("team") or {}).get("name") if isinstance(entry.get("team"), dict) else "Squadra"
                        for stat in entry.get("statistics") or []:
                            ms_rows.append(
                                {
                                    "Squadra": t_name,
                                    "Voce": stat.get("displayName") or stat.get("name") or "-",
                                    "Valore": stat.get("value"),
                                }
                            )
                    if ms_rows:
                        st.dataframe(pd.DataFrame(ms_rows), use_container_width=True, hide_index=True)
            except HighlightlyError:
                pass

        except HighlightlyError as err:
            st.warning(f"Dettaglio Box Score non disponibile per questa partita: {err}")


# ==============================================================================
# SEZIONE 3: CLASSIFICA CAMPIONATO
# ==============================================================================
elif selected_section == "3. Classifica Campionato":
    st.markdown("### 🏆 Classifica Campionato (Highlightly Standings)")
    if not active_league_id:
        st.warning("ID campionato non trovato su Highlightly.")
    else:
        try:
            st_res = hl_get(
                "/standings",
                json.dumps({"leagueId": active_league_id, "season": active_season}),
                HIGHLIGHTLY_API_KEY,
            )
            groups = st_res.get("groups") or extract_items(st_res)
            if not groups and isinstance(st_res.get("data"), dict):
                groups = st_res["data"].get("groups") or []

            table_rows = []
            for grp in groups:
                grp_name = grp.get("name") or "Classifica"
                for row in grp.get("standings") or []:
                    team_obj = row.get("team") if isinstance(row.get("team"), dict) else {}
                    tot = row.get("total") if isinstance(row.get("total"), dict) else row
                    table_rows.append(
                        {
                            "Gruppo": grp_name,
                            "Pos": row.get("position", tot.get("position", "-")),
                            "Squadra": team_obj.get("name") or row.get("teamName") or "-",
                            "PG": tot.get("games", tot.get("played", 0)),
                            "V": tot.get("wins", 0),
                            "P": tot.get("draws", 0),
                            "S": tot.get("loses", tot.get("losses", 0)),
                            "GF": tot.get("scoredGoals", tot.get("goalsFor", 0)),
                            "GS": tot.get("receivedGoals", tot.get("goalsAgainst", 0)),
                            "Pt": row.get("points", tot.get("points", 0)),
                        }
                    )

            if table_rows:
                st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
            else:
                st.info("Classifica non disponibile per la stagione selezionata.")
        except HighlightlyError as err:
            st.error(f"Errore lettura classifica: {err}")


# ==============================================================================
# SEZIONE 4: RISULTATI, PROSSIME PARTITE & H2H
# ==============================================================================
elif selected_section == "4. Risultati, Prossime Partite & H2H":
    st.markdown("### 📅 Risultati Recenti, Prossime Partite & Scontri Diretti (H2H)")

    try:
        all_matches = fetch_matches_for_league(active_league_id, active_season, "", "", HIGHLIGHTLY_API_KEY)
    except HighlightlyError as err:
        st.error(f"Errore caricamento partite: {err}")
        all_matches = []

    today_iso = datetime.now(ROME_TZ).date().isoformat()
    upcoming, recent = [], []
    for m in all_matches:
        d_s = _match_date_str(m)
        h_n = _match_team_name(m, "home")
        a_n = _match_team_name(m, "away")
        sc = _match_score(m)
        if d_s and d_s >= today_iso and sc in ("-", "0 - 0") and str(m.get("status", "")).upper() not in ("FINISHED", "FT"):
            upcoming.append({"Data": d_s, "Partita": f"{h_n} vs {a_n}", "Stato/Esito": sc})
        else:
            recent.append({"Data": d_s, "Partita": f"{h_n} vs {a_n}", "Risultato": sc})

    col_u, col_r = st.columns(2)
    with col_u:
        st.markdown("#### ⏭️ Prossime Partite")
        if upcoming:
            st.dataframe(pd.DataFrame(upcoming[:20]), use_container_width=True, hide_index=True)
        else:
            st.info("Nessuna prossima partita filtrata.")

    with col_r:
        st.markdown("#### ✅ Risultati Recenti")
        if recent:
            st.dataframe(pd.DataFrame(recent[-20:][::-1]), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun risultato recente trovato.")

    st.markdown("#### ⚔️ Head-to-Head (H2H)")
    h1, h2 = st.columns(2)
    with h1:
        t1_id = st.text_input("Team ID Squadra 1 (es. da tab 6)", value="")
    with h2:
        t2_id = st.text_input("Team ID Squadra 2 (es. da tab 6)", value="")

    if t1_id.strip().isdigit() and t2_id.strip().isdigit():
        try:
            h2h_res = hl_get(
                "/head-to-head",
                json.dumps({"teamIdOne": int(t1_id.strip()), "teamIdTwo": int(t2_id.strip())}),
                HIGHLIGHTLY_API_KEY,
            )
            h2h_items = extract_items(h2h_res)
            if h2h_items:
                h2h_rows = [
                    {
                        "Data": _match_date_str(x),
                        "Partita": f"{_match_team_name(x, 'home')} vs {_match_team_name(x, 'away')}",
                        "Risultato": _match_score(x),
                    }
                    for x in h2h_items[:15]
                ]
                st.dataframe(pd.DataFrame(h2h_rows), use_container_width=True, hide_index=True)
            else:
                st.info("Nessun precedente H2H trovato per questi ID.")
        except HighlightlyError as err:
            st.warning(f"Errore H2H: {err}")


# ==============================================================================
# SEZIONE 5: CORNER PROSSIME PARTITE, METEO & PRONOSTICI IA
# ==============================================================================
elif selected_section == "5. Corner Prossime Partite, Meteo & Pronostici IA":
    st.markdown("### 🚩 Corner, Meteo Giornata & 2-3 Pronostici IA")

    try:
        matches_pool = fetch_matches_for_league(active_league_id, active_season, "", "", HIGHLIGHTLY_API_KEY)
    except HighlightlyError as err:
        st.error(f"Errore recupero partite: {err}")
        matches_pool = []

    if not matches_pool:
        st.warning("Nessuna partita disponibile per elaborare corner, meteo e pronostici.")
    else:
        options_map = {}
        for idx, m in enumerate(matches_pool):
            mid = m.get("id") or m.get("matchId") or idx
            hn = _match_team_name(m, "home") or "Casa"
            an = _match_team_name(m, "away") or "Trasferta"
            ds = _match_date_str(m) or datetime.now(ROME_TZ).date().isoformat()
            lbl = f"{hn} vs {an} ({ds}) [ID {mid}]"
            options_map[lbl] = (str(mid), hn, an, ds)

        pick_lbl = st.selectbox("Seleziona partita", options=list(options_map.keys()), key="qr_corner_pick")
        sel_mid, sel_home, sel_away, sel_date = options_map[pick_lbl]

        home_c, away_c = 0.0, 0.0
        try:
            st_payload = hl_get(f"/statistics/{sel_mid}", "{}", HIGHLIGHTLY_API_KEY)
            home_c, away_c = extract_corners_from_stats_payload(st_payload)
        except HighlightlyError:
            home_c, away_c = 0.0, 0.0

        weather = fetch_weather(sel_home, sel_date)

        c_a, c_b, c_c, c_d = st.columns(4)
        c_a.metric(f"Corner {sel_home}", f"{home_c:g}")
        c_b.metric(f"Corner {sel_away}", f"{away_c:g}")
        c_c.metric("Differenza Corner", f"{(home_c - away_c):+g}")
        c_d.metric(
            f"Meteo ({weather['citta']})",
            f"{weather['temp_min']}° / {weather['temp_max']}°C",
            f"Pioggia {weather['pioggia_mm']} mm · Vento {weather['vento_kmh']} km/h",
        )

        if st.button("🤖 Genera 2-3 Pronostici con % Esattezza", key="qr_run_ai"):
            prompt = (
                f"Analizza la partita {sel_home} vs {sel_away} in data {sel_date} ({league_info.get('name')}).\n"
                f"Corner rilevati su match ID {sel_mid}: {sel_home}={home_c:g}, {sel_away}={away_c:g} (diff {(home_c - away_c):+g}).\n"
                f"Meteo a {weather['citta']}: min {weather['temp_min']}°C, max {weather['temp_max']}°C, "
                f"pioggia {weather['pioggia_mm']} mm, vento {weather['vento_kmh']} km/h.\n"
                "Fornisci 3 pronostici concreti (es. 1X2/Doppia Chance, Gol/Over/Corner) con percentuale stimata di esattezza."
            )
            with st.spinner("Elaborazione pronostici con Groq..."):
                ai_out = ask_groq_forecast(prompt, GROQ_API_KEY)
            st.markdown(f'<div class="qr-card"><div class="qr-card-title">🧠 Analisi & Pronostici IA</div>{ai_out}</div>', unsafe_allow_html=True)


# ==============================================================================
# SEZIONE 6: GIOCATORI, FORMAZIONI & STATISTICHE SQUADRA
# ==============================================================================
elif selected_section == "6. Giocatori, Formazioni & Statistiche Squadra":
    st.markdown("### 👥 Giocatori, Formazioni & Statistiche Squadra (Highlightly)")

    sub_mode = st.radio(
        "Cosa vuoi interrogare?",
        options=["Cerca Giocatore & Statistiche Carriera", "Formazioni Partita (Lineups)", "Statistiche Squadra"],
        horizontal=True,
        key="qr_sub_mode",
    )

    if sub_mode == "Cerca Giocatore & Statistiche Carriera":
        p_query = st.text_input("Nome giocatore (es. Barella, Pulisic, Perisic)", value="Barella")
        if p_query.strip():
            try:
                p_res = hl_get("/players", json.dumps({"name": p_query.strip(), "limit": 20}), HIGHLIGHTLY_API_KEY)
                p_items = extract_items(p_res)
                if not p_items:
                    st.info("Nessun giocatore trovato con questo nome.")
                else:
                    p_map = {
                        f"{x.get('fullName') or x.get('name')} [ID {x.get('id')}]": x.get("id")
                        for x in p_items
                        if x.get("id") is not None
                    }
                    chosen_p = st.selectbox("Seleziona giocatore", options=list(p_map.keys()))
                    pid = p_map[chosen_p]
                    st_p = hl_get(f"/players/{pid}/statistics", "{}", HIGHLIGHTLY_API_KEY)

                    per_comp = st_p.get("perCompetition") or []
                    if isinstance(per_comp, list) and per_comp:
                        comp_rows = [
                            {
                                "Stagione": c.get("season", "-"),
                                "Competizione": c.get("league") or c.get("competition") or "-",
                                "Squadra": c.get("club") or c.get("team") or "-",
                                "Presenze": c.get("gamesPlayed", 0),
                                "Minuti": c.get("minutesPlayed", 0),
                                "Gol": c.get("goals", 0),
                                "Assist": c.get("assists", 0),
                                "Gialli": c.get("yellowCards", 0),
                                "2° Giallo": c.get("secondYellowCards", 0),
                                "Rossi": c.get("redCards", 0),
                            }
                            for c in per_comp
                        ]
                        st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)
                    else:
                        st.json(st_p)
            except HighlightlyError as err:
                st.error(f"Errore dati giocatore: {err}")

    elif sub_mode == "Formazioni Partita (Lineups)":
        try:
            m_list = fetch_matches_for_league(active_league_id, active_season, "", "", HIGHLIGHTLY_API_KEY)
        except HighlightlyError:
            m_list = []
        if m_list:
            m_dict = {
                f"[{m.get('id')}] {_match_date_str(m)} · {_match_team_name(m, 'home')} vs {_match_team_name(m, 'away')}": str(m.get("id"))
                for m in m_list
                if m.get("id") is not None
            }
            sel_m_lbl = st.selectbox("Seleziona partita", options=list(m_dict.keys()))
            try:
                lu = hl_get(f"/lineups/{m_dict[sel_m_lbl]}", "{}", HIGHLIGHTLY_API_KEY)
                col_h, col_a = st.columns(2)
                for col_box, side_key in ((col_h, "homeTeam"), (col_a, "awayTeam")):
                    t_block = lu.get(side_key) if isinstance(lu.get(side_key), dict) else {}
                    with col_box:
                        st.markdown(f"**{t_block.get('name', side_key)}** · Modulo: `{t_block.get('formation', 'N/D')}`")
                        init_list = t_block.get("initialLineup") or []
                        sub_list = t_block.get("substitutes") or []
                        flat_players = []
                        for row_item in init_list:
                            if isinstance(row_item, list):
                                for pl in row_item:
                                    flat_players.append({"Tipo": "Titolare", "N°": pl.get("number", "-"), "Nome": pl.get("name", "-"), "Ruolo": pl.get("position", "-")})
                            elif isinstance(row_item, dict):
                                flat_players.append({"Tipo": "Titolare", "N°": row_item.get("number", "-"), "Nome": row_item.get("name", "-"), "Ruolo": row_item.get("position", "-")})
                        for pl in sub_list:
                            if isinstance(pl, dict):
                                flat_players.append({"Tipo": "Panchina", "N°": pl.get("number", "-"), "Nome": pl.get("name", "-"), "Ruolo": pl.get("position", "-")})
                        if flat_players:
                            st.dataframe(pd.DataFrame(flat_players), use_container_width=True, hide_index=True)
                        else:
                            st.info("Formazione non ancora pubblicata per questa partita.")
            except HighlightlyError as err:
                st.warning(f"Formazioni non disponibili: {err}")

    else:
        t_search = st.text_input("Nome squadra (es. Inter, Milan, Juventus, Roma)", value="Inter")
        from_dt_str = st.text_input("From Date (YYYY-MM-DD)", value=f"{active_season}-08-01")
        if t_search.strip():
            try:
                t_res = hl_get("/teams", json.dumps({"name": t_search.strip(), "limit": 20}), HIGHLIGHTLY_API_KEY)
                t_items = extract_items(t_res)
                if t_items:
                    t_map = {f"{x.get('name')} [ID {x.get('id')}]": x.get("id") for x in t_items if x.get("id") is not None}
                    chosen_t = st.selectbox("Seleziona squadra", options=list(t_map.keys()))
                    tid = t_map[chosen_t]
                    st_t = hl_get(
                        f"/teams/statistics/{tid}",
                        json.dumps({"fromDate": from_dt_str.strip()}),
                        HIGHLIGHTLY_API_KEY,
                    )
                    st.json(st_t)
                else:
                    st.info("Nessuna squadra trovata.")
            except HighlightlyError as err:
                st.error(f"Errore statistiche squadra: {err}")

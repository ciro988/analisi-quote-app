import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from groq import Groq

# ==============================================================================
# CONFIGURAZIONE PAGINA & GRAFICA CHIARA AD ALTO CONTRASTO
# ==============================================================================
st.set_page_config(
    page_title="QuotaRadar Pro — Analisi Quote & Statistiche",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROME_TZ = ZoneInfo("Europe/Rome")

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #f4f7fb 0%, #eef2f7 100%);
            color: #0f172a;
        }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 3rem;
            max-width: 1320px;
        }
        .qr-banner {
            background: linear-gradient(120deg, #064e3b 0%, #0f766e 55%, #1e3a8a 100%);
            color: #ffffff;
            border-radius: 18px;
            padding: 20px 24px;
            margin-bottom: 16px;
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14);
        }
        .qr-chip {
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #ecfdf5;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            padding: 4px 10px;
            border-radius: 999px;
            margin-bottom: 8px;
        }
        .qr-h1 {
            font-size: 1.85rem;
            font-weight: 800;
            margin: 0;
            color: #ffffff;
        }
        .qr-sub {
            margin: 6px 0 0 0;
            color: #e2e8f0;
            font-size: 0.94rem;
        }
        .qr-box {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
        }
        .qr-box-title {
            font-size: 1.02rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 10px;
        }
        div[data-testid="stMetric"] {
            background: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 14px !important;
            padding: 12px 14px !important;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.05);
        }
        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
            color: #0f172a !important;
        }
        .stButton > button {
            background: linear-gradient(90deg, #047857 0%, #0f766e 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
        }
        .stButton > button:hover {
            filter: brightness(1.06);
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# SECRETS & CHIAVI API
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
# HEADER + OROLOGIO REAL-TIME
# ==============================================================================
def render_header() -> None:
    now_str = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    st.markdown(
        f"""
        <div class="qr-banner">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                    <div class="qr-chip">⚡ QUOTARADAR · MOTORE STATISTICO & QUOTE</div>
                    <h1 class="qr-h1">⚽ QuotaRadar</h1>
                    <p class="qr-sub">Prossime partite, filtro quote, pronostici ad alta % probabilità, medie statistiche e tutti gli eventi giocabili.</p>
                </div>
                <div id="qr-clock" style="background:rgba(15,23,42,0.55); border:1px solid rgba(255,255,255,0.3); color:#ffffff; padding:8px 14px; border-radius:999px; font-family:monospace; font-weight:700; font-size:0.9rem;">
                    🕒 Ora: {now_str}
                </div>
            </div>
        </div>
        <script>
            (function() {{
                function tick() {{
                    const el = document.getElementById("qr-clock");
                    if (!el) return;
                    const now = new Date();
                    const s = new Intl.DateTimeFormat("it-IT", {{
                        timeZone: "Europe/Rome",
                        day: "2-digit", month: "2-digit", year: "numeric",
                        hour: "2-digit", minute: "2-digit", second: "2-digit"
                    }}).format(now).replace(", ", " · ");
                    el.textContent = "🕒 Ora: " + s;
                }}
                tick();
                if (window.__qrTimer) clearInterval(window.__qrTimer);
                window.__qrTimer = setInterval(tick, 1000);
            }})();
        </script>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# CLIENT HIGHLIGHTLY
# ==============================================================================
HIGHLIGHTLY_BASES = [
    "https://soccer.highlightly.net",
    "https://sports.highlightly.net/football",
]


class HighlightlyError(Exception):
    pass


def _hl_headers(api_key: str, rapid: bool = False) -> dict:
    h = {"Accept": "application/json"}
    if not api_key:
        return h
    if rapid:
        h["x-rapidapi-key"] = api_key
    else:
        h["x-api-key"] = api_key
        h["Authorization"] = f"Bearer {api_key}"
    return h


@st.cache_data(ttl=180, show_spinner=False)
def hl_get(path: str, params_json: str = "{}", api_key: str = "") -> dict:
    if not api_key:
        raise HighlightlyError("Chiave HIGHLIGHTLY_API_KEY mancante nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean = "/" + path.lstrip("/")
    last_err = "Nessuna risposta da Highlightly."

    for base in HIGHLIGHTLY_BASES:
        url = f"{base}{clean}"
        for is_rapid in (False, True):
            try:
                r = requests.get(url, params=params, headers=_hl_headers(api_key, is_rapid), timeout=18)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict):
                        return data
                    if isinstance(data, list):
                        return {"data": data}
                else:
                    last_err = f"HTTP {r.status_code} su {url}: {r.text[:160]}"
            except requests.RequestException as exc:
                last_err = f"Errore rete su {url}: {exc}"
    raise HighlightlyError(last_err)


def extract_list(payload: dict | list) -> list:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for k in ("data", "matches", "fixtures", "items", "results", "players", "teams", "leagues", "standings"):
        v = payload.get(k)
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            for sk in ("data", "items", "list", "matches", "standings"):
                if isinstance(v.get(sk), list):
                    return v[sk]
    return []


# ==============================================================================
# HELPER CAMPIONATI, PARTITE, STATISTICHE, QUOTE & METEO
# ==============================================================================
LEAGUES_CATALOG = [
    ("Serie A (Italia)", "Italy", "Serie A", "soccer_italy_serie_a"),
    ("Premier League (Inghilterra)", "England", "Premier League", "soccer_epl"),
    ("La Liga (Spagna)", "Spain", "La Liga", "soccer_spain_la_liga"),
    ("Bundesliga (Germania)", "Germany", "Bundesliga", "soccer_germany_bundesliga"),
    ("Ligue 1 (Francia)", "France", "Ligue 1", "soccer_france_ligue_one"),
    ("UEFA Champions League", "", "Champions League", "soccer_uefa_champs_league"),
]

STADIUM_COORDS = {
    "inter": (45.4781, 9.1240, "Milano"),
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
def get_league_meta(country: str, league_name: str, api_key: str) -> dict:
    params = {"limit": 50}
    if league_name:
        params["leagueName"] = league_name
    if country:
        params["countryName"] = country
    res = hl_get("/leagues", json.dumps(params), api_key)
    items = extract_list(res)
    if not items and league_name:
        res = hl_get("/leagues", json.dumps({"limit": 100, "leagueName": league_name}), api_key)
        items = extract_list(res)

    chosen = items[0] if items else {}
    seasons = chosen.get("seasons") or []
    latest_season = datetime.now(ROME_TZ).year
    yrs = []
    for s in seasons if isinstance(seasons, list) else []:
        val = s.get("season") if isinstance(s, dict) else s
        try:
            yrs.append(int(str(val)[:4]))
        except Exception:
            pass
    if yrs:
        latest_season = max(yrs)

    return {
        "id": chosen.get("id"),
        "name": chosen.get("name") or league_name,
        "country": (chosen.get("country") or {}).get("name", country) if isinstance(chosen.get("country"), dict) else country,
        "season": latest_season,
    }


def team_name(m: dict, side: str) -> str:
    if not isinstance(m, dict):
        return ""
    for k in (f"{side}Team", side, f"{side}_team"):
        sub = m.get(k)
        if isinstance(sub, dict) and sub.get("name"):
            return str(sub["name"])
        if isinstance(sub, str) and sub:
            return sub
    return str(m.get(f"{side}TeamName") or m.get(f"{side}_name") or "")


def match_date(m: dict) -> str:
    for k in ("date", "startDate", "timestamp", "utcDate", "matchDate"):
        if m.get(k):
            return str(m[k])[:10]
    return ""


def match_score(m: dict) -> str:
    for k in ("score", "result", "ftScore", "fullTimeScore"):
        v = m.get(k)
        if isinstance(v, dict) and v.get("home") is not None and v.get("away") is not None:
            return f"{v['home']} - {v['away']}"
        if isinstance(v, str) and v:
            return v
    hg = m.get("homeGoals") if m.get("homeGoals") is not None else m.get("homeScore")
    ag = m.get("awayGoals") if m.get("awayGoals") is not None else m.get("awayScore")
    if hg is not None and ag is not None:
        return f"{hg} - {ag}"
    return "-"


@st.cache_data(ttl=300, show_spinner=False)
def get_matches(league_id: int | None, season: int, api_key: str) -> list[dict]:
    params: dict = {"limit": 100}
    if league_id:
        params["leagueId"] = league_id
    if season:
        params["season"] = season
    res = hl_get("/matches", json.dumps(params), api_key)
    items = extract_list(res)
    if not items and league_id:
        res = hl_get("/matches", json.dumps({"limit": 100, "leagueId": league_id}), api_key)
        items = extract_list(res)
    return items


@st.cache_data(ttl=120, show_spinner=False)
def get_odds_list(sport_key: str, odds_key: str) -> list[dict]:
    if not odds_key or not sport_key:
        return []
    try:
        r = requests.get(
            f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds",
            params={"apiKey": odds_key, "regions": "eu", "markets": "h2h,totals", "oddsFormat": "decimal"},
            timeout=14,
        )
        if r.status_code == 200 and isinstance(r.json(), list):
            return r.json()
    except Exception:
        pass
    return []


@st.cache_data(ttl=300, show_spinner=False)
def get_weather(home_team: str, d_str: str) -> dict:
    low = (home_team or "").lower()
    lat, lon, city = 41.9028, 12.4964, "Roma"
    for k, coords in STADIUM_COORDS.items():
        if k in low:
            lat, lon, city = coords
            break
    try:
        dt = datetime.strptime(d_str[:10], "%Y-%m-%d").date()
    except Exception:
        dt = datetime.now(ROME_TZ).date()
    today = datetime.now(ROME_TZ).date()
    base = "https://archive-api.open-meteo.com/v1/archive" if dt < today else "https://api.open-meteo.com/v1/forecast"
    try:
        r = requests.get(
            base,
            params={
                "latitude": lat,
                "longitude": lon,
                "start_date": dt.isoformat(),
                "end_date": dt.isoformat(),
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
                "timezone": "Europe/Rome",
            },
            timeout=12,
        )
        if r.status_code == 200:
            d = (r.json() or {}).get("daily") or {}
            return {
                "citta": city,
                "tmin": (d.get("temperature_2m_min") or ["N/D"])[0],
                "tmax": (d.get("temperature_2m_max") or ["N/D"])[0],
                "pioggia": (d.get("precipitation_sum") or ["N/D"])[0],
                "vento": (d.get("wind_speed_10m_max") or ["N/D"])[0],
            }
    except Exception:
        pass
    return {"citta": city, "tmin": "N/D", "tmax": "N/D", "pioggia": "N/D", "vento": "N/D"}


def num_val(v) -> float:
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d+(\.\d+)?", str(v).replace(",", "."))
    return float(m.group(0)) if m else 0.0


def implied_prob_from_odd(odd: float) -> float:
    if odd <= 1.0:
        return 0.0
    return round((1.0 / odd) * 100.0, 1)


def pick_groq_model(client: Groq) -> str:
    preferred = [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
    ]
    try:
        models_resp = client.models.list()
        available = [m.id for m in (getattr(models_resp, "data", None) or []) if getattr(m, "id", None)]
        for p in preferred:
            if p in available:
                return p
        for mid in available:
            low = mid.lower()
            if "whisper" not in low and "guard" not in low:
                return mid
    except Exception:
        pass
    return "openai/gpt-oss-20b"


def ask_groq(prompt: str, groq_key: str) -> str:
    if not groq_key:
        return "⚠️ Chiave `GROQ_API_KEY` non configurata nei Secrets."
    try:
        client = Groq(api_key=groq_key)
        model_id = pick_groq_model(client)
        resp = client.chat.completions.create(
            model=model_id,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Sei un analista calcistico e di quote. Rispondi in italiano in modo chiaro e pratico, "
                        "evidenziando i pronostici con maggiore percentuale di uscita, le medie statistiche e "
                        "gli eventi consigliati (1X2, Doppia Chance, Gol/Over, 1T, Corner, Tiri, Cartellini)."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=900,
        )
        return resp.choices[0].message.content or "Nessuna risposta generata."
    except Exception as exc:
        return f"⚠️ Errore Groq IA: {exc}"


# ==============================================================================
# INTESTAZIONE & MENÙ A TENDINA CON AGGIORNAMENTO AUTOMATICO
# ==============================================================================
render_header()

MENU_SECTIONS = [
    "1. Prossime Partite, Quote & Filtro Quota (Alta %)",
    "2. Tutti gli Eventi Giocabili (1X2, Gol, 1T, Corner, Tiri, Cartellini)",
    "3. Medie Statistiche & Analisi Partite (Box Score / Match Stats)",
    "4. Classifica, Risultati & Scontri Diretti (H2H)",
    "5. Giocatori, Formazioni & Squadre",
    "6. Meteo Giornata & Pronostici IA",
]

st.markdown('<div class="qr-box"><div class="qr-box-title">🎛️ Menù Sezioni & Campionato (Aggiornamento Automatico)</div>', unsafe_allow_html=True)
col_s, col_l, col_b = st.columns([2.3, 1.5, 0.7])
with col_s:
    active_section = st.selectbox("Seleziona sezione", options=MENU_SECTIONS, index=0, key="qr_menu_sel")
with col_l:
    league_opts = [x[0] for x in LEAGUES_CATALOG] + ["Altro campionato..."]
    sel_league_lbl = st.selectbox("Campionato / Coppa", options=league_opts, index=0, key="qr_league_sel")
with col_b:
    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
    if st.button("🔄 Aggiorna", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

custom_c, custom_l = "", ""
if sel_league_lbl == "Altro campionato...":
    c1, c2 = st.columns(2)
    with c1:
        custom_c = st.text_input("Nazione", value="Italy")
    with c2:
        custom_l = st.text_input("Nome Campionato", value="Serie A")
st.markdown("</div>", unsafe_allow_html=True)

if not HIGHLIGHTLY_API_KEY:
    st.error("Chiave `HIGHLIGHTLY_API_KEY` non trovata nei Secrets.")
    st.stop()

if sel_league_lbl == "Altro campionato...":
    t_country, t_league, odds_sport_key = custom_c.strip(), custom_l.strip(), "soccer_italy_serie_a"
else:
    _, t_country, t_league, odds_sport_key = next(x for x in LEAGUES_CATALOG if x[0] == sel_league_lbl)

try:
    meta = get_league_meta(t_country, t_league, HIGHLIGHTLY_API_KEY)
except HighlightlyError as e:
    st.error(f"Errore recupero campionato Highlightly: {e}")
    st.stop()

league_id = meta.get("id")
season_yr = meta.get("season") or datetime.now(ROME_TZ).year

m1, m2, m3, m4 = st.columns(4)
m1.metric("Campionato", meta.get("name") or t_league)
m2.metric("Paese", meta.get("country") or t_country or "Coppa/Internazionale")
m3.metric("Stagione", str(season_yr))
m4.metric("Stato Chiavi", f"HL:{'OK' if HIGHLIGHTLY_API_KEY else 'NO'} · Odds:{'OK' if ODDS_API_KEY else 'NO'} · IA:{'OK' if GROQ_API_KEY else 'NO'}")


# ==============================================================================
# 1. PROSSIME PARTITE, QUOTE & FILTRO QUOTA (ALTA %)
# ==============================================================================
if active_section == "1. Prossime Partite, Quote & Filtro Quota (Alta %)":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🎯 Prossime Partite, Filtro Fascia Quote & Pronostici ad Alta %</div>', unsafe_allow_html=True)

    f1, f2, f3 = st.columns(3)
    with f1:
        min_odd = st.number_input("Quota Minima", min_value=1.01, max_value=20.0, value=1.10, step=0.05)
    with f2:
        max_odd = st.number_input("Quota Massima", min_value=1.05, max_value=30.0, value=1.50, step=0.05)
    with f3:
        bk_filter = st.text_input("Bookmaker (opzionale)", value="")

    try:
        matches = get_matches(league_id, season_yr, HIGHLIGHTLY_API_KEY)
    except HighlightlyError as e:
        st.error(f"Errore partite Highlightly: {e}")
        matches = []

    today_str = datetime.now(ROME_TZ).date().isoformat()
    upcoming_rows = []
    for m in matches:
        d = match_date(m)
        hn, an = team_name(m, "home"), team_name(m, "away")
        sc = match_score(m)
        if hn or an:
            upcoming_rows.append({"Data": d, "Partita": f"{hn} vs {an}", "Esito/Stato": sc})

    st.markdown("#### 📅 Prossime Partite & Calendario Competizione")
    if upcoming_rows:
        df_m = pd.DataFrame(upcoming_rows)
        future_df = df_m[df_m["Data"] >= today_str]
        st.dataframe(future_df if not future_df.empty else df_m.head(25), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna partita trovata per questo campionato.")

    st.markdown(f"#### 💰 Quote nel Range [{min_odd:.2f} – {max_odd:.2f}] ordinate per % Probabilità")
    odds_raw = get_odds_list(odds_sport_key, ODDS_API_KEY)
    filtered_picks = []

    for ev in odds_raw:
        match_lbl = f"{ev.get('home_team', '')} vs {ev.get('away_team', '')}"
        dt_lbl = str(ev.get("commence_time", ""))[:16].replace("T", " ")
        for bk in ev.get("bookmakers", []):
            bk_name = bk.get("title", "")
            if bk_filter.strip() and bk_filter.strip().lower() not in bk_name.lower():
                continue
            for mkt in bk.get("markets", []):
                m_type = mkt.get("key", "")
                for oc in mkt.get("outcomes", []):
                    price = num_val(oc.get("price"))
                    if min_odd <= price <= max_odd:
                        pt = f" ({oc.get('point')})" if oc.get("point") is not None else ""
                        prob = implied_prob_from_odd(price)
                        filtered_picks.append(
                            {
                                "% Probabilità": prob,
                                "Quota": round(price, 2),
                                "Partita": match_lbl,
                                "Mercato": m_type.upper(),
                                "Esito / Selezione": f"{oc.get('name')}{pt}",
                                "Bookmaker": bk_name,
                                "Data/Ora": dt_lbl,
                            }
                        )

    if filtered_picks:
        df_picks = pd.DataFrame(filtered_picks).sort_values(by=["% Probabilità", "Quota"], ascending=[False, True])
        st.dataframe(df_picks, use_container_width=True, hide_index=True)

        if st.button("🤖 Analizza Top Pronostici nel Range Quota Selezionato"):
            top_txt = "\n".join(
                f"- {r['Partita']} | {r['Mercato']} {r['Esito / Selezione']} @ {r['Quota']} (Prob. implicita {r['% Probabilità']}%, {r['Bookmaker']})"
                for _, r in df_picks.head(12).iterrows()
            )
            prompt = (
                f"Campionato: {meta.get('name')}. Fascia quote richiesta: {min_odd:.2f} - {max_odd:.2f}.\n"
                f"Selezioni trovate ordinate per probabilità:\n{top_txt}\n"
                "Dammi i migliori pronostici con % stimata di uscita e breve analisi."
            )
            with st.spinner("Analisi pronostici in corso..."):
                st.markdown(f'<div class="qr-box"><div class="qr-box-title">🧠 Analisi Pronostici Alta %</div>{ask_groq(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna quota rientra nella fascia selezionata (oppure imposta ODDS_API_KEY nei Secrets).")

    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 2. TUTTI GLI EVENTI GIOCABILI
# ==============================================================================
elif active_section == "2. Tutti gli Eventi Giocabili (1X2, Gol, 1T, Corner, Tiri, Cartellini)":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🎲 Tutti gli Eventi Giocabili & Mercati</div>', unsafe_allow_html=True)

    event_family = st.selectbox(
        "Scegli la famiglia di eventi da analizzare",
        options=[
            "Esito Finale 1X2 & Doppia Chance",
            "Gol / NoGol & Over/Under Gol",
            "Primo Tempo (1° Tempo / HT)",
            "Corner (Angoli Squadra & Totali)",
            "Tiri Totali & Tiri in Porta",
            "Cartellini (Gialli / Rossi / Disciplina)",
        ],
        key="qr_event_family",
    )

    try:
        matches = get_matches(league_id, season_yr, HIGHLIGHTLY_API_KEY)
    except HighlightlyError:
        matches = []

    if matches:
        m_opts = {
            f"[{m.get('id')}] {match_date(m)} · {team_name(m, 'home')} vs {team_name(m, 'away')}": str(m.get("id"))
            for m in matches
            if m.get("id") is not None
        }
        chosen_m = st.selectbox("Seleziona partita per analisi evento", options=list(m_opts.keys()))
        mid = m_opts[chosen_m]

        event_rows = []
        if event_family in ("Corner (Angoli Squadra & Totali)", "Tiri Totali & Tiri in Porta", "Cartellini (Gialli / Rossi / Disciplina)"):
            try:
                st_res = hl_get(f"/statistics/{mid}", "{}", HIGHLIGHTLY_API_KEY)
                for entry in extract_list(st_res):
                    t_lbl = (entry.get("team") or {}).get("name") if isinstance(entry.get("team"), dict) else "Squadra"
                    for s in entry.get("statistics") or []:
                        sname = str(s.get("displayName") or s.get("name") or "")
                        sval = s.get("value")
                        low_s = sname.lower()
                        match_fam = (
                            ("corner" in low_s and "Corner" in event_family)
                            or (("shot" in low_s or "tir" in low_s) and "Tiri" in event_family)
                            or (("card" in low_s or "yellow" in low_s or "red" in low_s or "cartellin" in low_s) and "Cartellini" in event_family)
                        )
                        if match_fam:
                            event_rows.append({"Squadra": t_lbl, "Evento / Statistica": sname, "Valore Rilevato": sval})
            except HighlightlyError as e:
                st.warning(f"Statistiche dettaglio non disponibili per questo match: {e}")

        if event_rows:
            st.dataframe(pd.DataFrame(event_rows), use_container_width=True, hide_index=True)
        else:
            st.info(f"Seleziona un match concluso/live o usa il pulsante qui sotto per ottenere le idee evento su **{event_family}**.")

        if st.button("⚡ Genera Idee & % Probabilità per questo Evento"):
            prompt = (
                f"Partita: {chosen_m} ({meta.get('name')}). Categoria evento scelta: {event_family}.\n"
                f"Dati statistici raccolti: {event_rows if event_rows else 'Valori medi di campionato/stagione'}.\n"
                "Proponi 3 opzioni giocabili per questo evento con % stimata di probabilità e motivazione."
            )
            with st.spinner("Calcolo opzioni evento..."):
                st.markdown(f'<div class="qr-box"><div class="qr-box-title">📌 Suggerimenti Evento: {event_family}</div>{ask_groq(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 3. MEDIE STATISTICHE & ANALISI PARTITE
# ==============================================================================
elif active_section == "3. Medie Statistiche & Analisi Partite (Box Score / Match Stats)":
    st.markdown('<div class="qr-box"><div class="qr-box-title">📈 Medie Statistiche Giocatori & Squadre</div>', unsafe_allow_html=True)

    try:
        matches = get_matches(league_id, season_yr, HIGHLIGHTLY_API_KEY)
    except HighlightlyError:
        matches = []

    if matches:
        m_opts = {
            f"[{m.get('id')}] {match_date(m)} · {team_name(m, 'home')} vs {team_name(m, 'away')} ({match_score(m)})": str(m.get("id"))
            for m in matches
            if m.get("id") is not None
        }
        sel_m = st.selectbox("Partita di riferimento per Box Score e Medie", options=list(m_opts.keys()))
        mid = m_opts[sel_m]

        try:
            box = hl_get(f"/box-score/{mid}", "{}", HIGHLIGHTLY_API_KEY)
            teams_arr = box.get("data") if isinstance(box.get("data"), list) else []
            rows = []
            for tb in teams_arr:
                tname = ((tb.get("team") or {}).get("name")) if isinstance(tb.get("team"), dict) else "Squadra"
                for p in tb.get("players") or []:
                    pinfo = p.get("player") if isinstance(p.get("player"), dict) else p
                    sb = p.get("statistics") if isinstance(p.get("statistics"), dict) else p
                    rows.append(
                        {
                            "Squadra": tname,
                            "Giocatore": pinfo.get("name") or pinfo.get("fullName") or p.get("name") or "-",
                            "Minuti": num_val(p.get("minutesPlayed") if p.get("minutesPlayed") is not None else sb.get("minutesPlayed")),
                            "Tiri": num_val(sb.get("shotsTotal")),
                            "In Porta": num_val(sb.get("shotsOnTarget")),
                            "Gol": num_val(sb.get("goalsScored") if sb.get("goalsScored") is not None else sb.get("goals")),
                            "Assist": num_val(sb.get("assists")),
                            "Gialli": num_val(sb.get("yellowCards") if sb.get("yellowCards") is not None else sb.get("cardsYellow")),
                            "Rossi": num_val(sb.get("redCards") if sb.get("redCards") is not None else sb.get("cardsRed")),
                        }
                    )
            if rows:
                df_b = pd.DataFrame(rows)
                st.markdown("#### 📊 Media Statistiche per Giocatore (nel match selezionato)")
                a1, a2, a3, a4, a5 = st.columns(5)
                a1.metric("Media Minuti", f"{df_b['Minuti'].mean():.1f}")
                a2.metric("Media Tiri", f"{df_b['Tiri'].mean():.2f}")
                a3.metric("Media In Porta", f"{df_b['In Porta'].mean():.2f}")
                a4.metric("Media Gol", f"{df_b['Gol'].mean():.2f}")
                a5.metric("Media Cartellini", f"{(df_b['Gialli'] + df_b['Rossi']).mean():.2f}")
                st.dataframe(df_b, use_container_width=True, hide_index=True)
            else:
                st.info("Nessun dato Box Score disponibile per questa partita.")
        except HighlightlyError as e:
            st.warning(f"Box score non disponibile: {e}")
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 4. CLASSIFICA, RISULTATI & SCONTRI DIRETTI (H2H)
# ==============================================================================
elif active_section == "4. Classifica, Risultati & Scontri Diretti (H2H)":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🏆 Classifica, Risultati & H2H</div>', unsafe_allow_html=True)

    if league_id:
        try:
            st_res = hl_get("/standings", json.dumps({"leagueId": league_id, "season": season_yr}), HIGHLIGHTLY_API_KEY)
            groups = st_res.get("groups") or extract_list(st_res)
            t_rows = []
            for g in groups:
                for r in g.get("standings") or []:
                    t_obj = r.get("team") if isinstance(r.get("team"), dict) else {}
                    tot = r.get("total") if isinstance(r.get("total"), dict) else r
                    t_rows.append(
                        {
                            "Pos": r.get("position", "-"),
                            "Squadra": t_obj.get("name") or "-",
                            "PG": tot.get("games", 0),
                            "V": tot.get("wins", 0),
                            "P": tot.get("draws", 0),
                            "S": tot.get("loses", 0),
                            "GF": tot.get("scoredGoals", 0),
                            "GS": tot.get("receivedGoals", 0),
                            "Pt": r.get("points", 0),
                        }
                    )
            if t_rows:
                st.dataframe(pd.DataFrame(t_rows), use_container_width=True, hide_index=True)
            else:
                st.info("Classifica non disponibile al momento.")
        except HighlightlyError as e:
            st.warning(f"Errore classifica: {e}")

    try:
        ms = get_matches(league_id, season_yr, HIGHLIGHTLY_API_KEY)
        res_rows = [
            {"Data": match_date(x), "Partita": f"{team_name(x, 'home')} vs {team_name(x, 'away')}", "Risultato": match_score(x)}
            for x in ms
            if match_score(x) != "-"
        ]
        if res_rows:
            st.markdown("#### ✅ Risultati Registrati")
            st.dataframe(pd.DataFrame(res_rows[-20:][::-1]), use_container_width=True, hide_index=True)
    except HighlightlyError:
        pass
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 5. GIOCATORI, FORMAZIONI & SQUADRE
# ==============================================================================
elif active_section == "5. Giocatori, Formazioni & Squadre":
    st.markdown('<div class="qr-box"><div class="qr-box-title">👥 Giocatori, Formazioni & Squadre</div>', unsafe_allow_html=True)
    q_name = st.text_input("Cerca giocatore (es. Barella, Dimarco, Lautaro)", value="Barella")
    if q_name.strip():
        try:
            pres = hl_get("/players", json.dumps({"name": q_name.strip(), "limit": 15}), HIGHLIGHTLY_API_KEY)
            pitems = extract_list(pres)
            if pitems:
                pmap = {f"{x.get('fullName') or x.get('name')} [ID {x.get('id')}]": x.get("id") for x in pitems if x.get("id")}
                sel_p = st.selectbox("Seleziona giocatore", options=list(pmap.keys()))
                pstats = hl_get(f"/players/{pmap[sel_p]}/statistics", "{}", HIGHLIGHTLY_API_KEY)
                per_c = pstats.get("perCompetition") or []
                if per_c:
                    st.dataframe(pd.DataFrame(per_c), use_container_width=True)
                else:
                    st.json(pstats)
            else:
                st.info("Nessun giocatore trovato.")
        except HighlightlyError as e:
            st.warning(f"Errore ricerca giocatore: {e}")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 6. METEO GIORNATA & PRONOSTICI IA
# ==============================================================================
elif active_section == "6. Meteo Giornata & Pronostici IA":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🌤️ Meteo Giornata & Pronostici IA (Groq)</div>', unsafe_allow_html=True)
    try:
        ms = get_matches(league_id, season_yr, HIGHLIGHTLY_API_KEY)
    except HighlightlyError:
        ms = []

    if ms:
        mmap = {
            f"{team_name(m, 'home')} vs {team_name(m, 'away')} ({match_date(m)})": (
                team_name(m, "home"),
                team_name(m, "away"),
                match_date(m),
            )
            for m in ms
        }
        pick = st.selectbox("Seleziona partita", options=list(mmap.keys()))
        hn, an, dt_m = mmap[pick]
        w = get_weather(hn, dt_m)

        w1, w2, w3, w4 = st.columns(4)
        w1.metric("Città / Stadio", w["citta"])
        w2.metric("Temp. Min / Max", f"{w['tmin']}° / {w['tmax']}°C")
        w3.metric("Pioggia", f"{w['pioggia']} mm")
        w4.metric("Vento Max", f"{w['vento']} km/h")

        if st.button("🤖 Genera Pronostici Completi con % Esattezza"):
            prompt = (
                f"Partita: {hn} vs {an} in data {dt_m} ({meta.get('name')}).\n"
                f"Meteo {w['citta']}: min {w['tmin']}°C, max {w['tmax']}°C, pioggia {w['pioggia']} mm, vento {w['vento']} km/h.\n"
                "Dammi i 3 pronostici con maggiore probabilità di uscita (1X2/Doppia Chance, Gol/Over, Corner/Tiri) con % stimata."
            )
            with st.spinner("Generazione pronostici IA..."):
                st.markdown(f'<div class="qr-box"><div class="qr-box-title">🧠 Pronostici IA</div>{ask_groq(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)

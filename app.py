import json
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from groq import Groq

# ==============================================================================
# CONFIGURAZIONE PAGINA & STILE CLASSICO QUOTARADAR (ALTO CONTRASTO)
# ==============================================================================
st.set_page_config(
    page_title="QuotaRadar — Highlightly Stats & Quote",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROME_TZ = ZoneInfo("Europe/Rome")

st.markdown(
    """
    <style>
        .stApp {
            background-color: #f8fafc;
            color: #0f172a;
        }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 3rem;
            max-width: 1280px;
        }
        .qr-top-card {
            background: linear-gradient(125deg, #064e3b 0%, #065f46 55%, #0f172a 100%);
            color: #ffffff;
            border-radius: 18px;
            padding: 20px 24px;
            margin-bottom: 16px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.14);
        }
        .qr-top-badge {
            display: inline-block;
            background: rgba(16, 185, 129, 0.22);
            border: 1px solid rgba(110, 231, 183, 0.45);
            color: #a7f3d0;
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.06em;
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 8px;
        }
        .qr-top-title {
            font-size: 1.85rem;
            font-weight: 800;
            margin: 0;
            color: #ffffff;
        }
        .qr-top-sub {
            margin: 6px 0 0 0;
            color: #e2e8f0;
            font-size: 0.92rem;
        }
        .qr-panel {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
        }
        .qr-panel-title {
            font-size: 1.04rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 10px;
        }
        div[data-testid="stMetric"] {
            background: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 12px !important;
            padding: 10px 14px !important;
        }
        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
            color: #0f172a !important;
        }
        .stButton > button {
            background-color: #991b1b !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
        }
        .stButton > button:hover {
            background-color: #7f1d1d !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# SECRETS & CHIAVI
# ==============================================================================
def get_secret(name: str, default: str = "") -> str:
    try:
        v = st.secrets.get(name, default)
        return str(v).strip() if v is not None else default
    except Exception:
        return default


GROQ_API_KEY = get_secret("GROQ_API_KEY")
ODDS_API_KEY = get_secret("ODDS_API_KEY")
HIGHLIGHTLY_API_KEY = get_secret("HIGHLIGHTLY_API_KEY") or get_secret("SPORTAPI_KEY")


# ==============================================================================
# BANNER + OROLOGIO LIVE
# ==============================================================================
def render_banner() -> None:
    now_str = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    st.markdown(
        f"""
        <div class="qr-top-card">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                    <div class="qr-top-badge">⚡ QUOTARADAR PRO DASHBOARD · HIGHLIGHTLY</div>
                    <h1 class="qr-top-title">⚽ QuotaRadar</h1>
                    <p class="qr-top-sub">Prossima giornata, quote & fascia quote alta %, giocatori casa/ospite (gol fatti/subiti, cartellini, presenze, minuti), medie statistiche, tutti gli eventi, meteo e pronostici IA.</p>
                </div>
                <div id="qr-live-time" style="background:rgba(2,6,23,0.65); border:1px solid rgba(255,255,255,0.28); color:#ffffff; padding:7px 14px; border-radius:999px; font-family:monospace; font-weight:700; font-size:0.88rem;">
                    🕒 Ora: {now_str}
                </div>
            </div>
        </div>
        <script>
            (function() {{
                function runClock() {{
                    const el = document.getElementById("qr-live-time");
                    if (!el) return;
                    const d = new Date();
                    const txt = new Intl.DateTimeFormat("it-IT", {{
                        timeZone: "Europe/Rome",
                        day: "2-digit", month: "2-digit", year: "numeric",
                        hour: "2-digit", minute: "2-digit", second: "2-digit"
                    }}).format(d).replace(", ", " · ");
                    el.textContent = "🕒 Ora: " + txt;
                }}
                runClock();
                if (window.__qrClockId) clearInterval(window.__qrClockId);
                window.__qrClockId = setInterval(runClock, 1000);
            }})();
        </script>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# CLIENT HIGHLIGHTLY
# ==============================================================================
HL_BASES = [
    "https://soccer.highlightly.net",
    "https://sports.highlightly.net/football",
]


class HLAPIError(Exception):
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
def hl_request(path: str, params_json: str = "{}", api_key: str = "") -> dict:
    if not api_key:
        raise HLAPIError("Chiave HIGHLIGHTLY_API_KEY mancante nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    last_err = "Nessuna risposta valida da Highlightly."

    for base in HL_BASES:
        url = f"{base}{clean_path}"
        for is_rapid in (False, True):
            try:
                resp = requests.get(url, params=params, headers=_hl_headers(api_key, is_rapid), timeout=18)
                if resp.status_code == 200:
                    payload = resp.json()
                    if isinstance(payload, dict):
                        return payload
                    if isinstance(payload, list):
                        return {"data": payload}
                else:
                    last_err = f"HTTP {resp.status_code} su {url}: {resp.text[:160]}"
            except requests.RequestException as exc:
                last_err = f"Errore rete su {url}: {exc}"
    raise HLAPIError(last_err)


def extract_rows(payload: dict | list) -> list:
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
# HELPER DATI CAMPIONATO, PARTITE, GIOCATORI, QUOTE & METEO
# ==============================================================================
COMPETITIONS = [
    ("Serie A", "Italy", "Serie A", "soccer_italy_serie_a"),
    ("Premier League", "England", "Premier League", "soccer_epl"),
    ("La Liga", "Spain", "La Liga", "soccer_spain_la_liga"),
    ("Bundesliga", "Germany", "Bundesliga", "soccer_germany_bundesliga"),
    ("Ligue 1", "France", "Ligue 1", "soccer_france_ligue_one"),
    ("Champions League", "", "Champions League", "soccer_uefa_champs_league"),
]

STADIUM_LOCATIONS = {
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


def to_num(val) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"-?\d+(\.\d+)?", str(val).replace(",", "."))
    return float(m.group(0)) if m else 0.0


def prob_pct(odd: float) -> float:
    return round((1.0 / odd) * 100.0, 1) if odd > 1.0 else 0.0


@st.cache_data(ttl=1800, show_spinner=False)
def resolve_league(country: str, league_name: str, api_key: str) -> dict:
    params = {"limit": 50}
    if league_name:
        params["leagueName"] = league_name
    if country:
        params["countryName"] = country
    res = hl_request("/leagues", json.dumps(params), api_key)
    rows = extract_rows(res)
    if not rows and league_name:
        res = hl_request("/leagues", json.dumps({"limit": 100, "leagueName": league_name}), api_key)
        rows = extract_rows(res)
    item = rows[0] if rows else {}
    seasons = item.get("seasons") or []
    latest_yr = datetime.now(ROME_TZ).year
    yrs = []
    for s in seasons if isinstance(seasons, list) else []:
        raw_s = s.get("season") if isinstance(s, dict) else s
        try:
            yrs.append(int(str(raw_s)[:4]))
        except Exception:
            pass
    if yrs:
        latest_yr = max(yrs)
    return {
        "id": item.get("id"),
        "name": item.get("name") or league_name,
        "country": (item.get("country") or {}).get("name", country) if isinstance(item.get("country"), dict) else country,
        "season": latest_yr,
    }


def get_side_info(match: dict, side: str) -> tuple[str, str]:
    if not isinstance(match, dict):
        return "", ""
    for k in (f"{side}Team", side, f"{side}_team"):
        sub = match.get(k)
        if isinstance(sub, dict):
            tid = str(sub.get("id") or sub.get("teamId") or "")
            tname = str(sub.get("name") or "")
            if tname or tid:
                return tname, tid
        elif isinstance(sub, str) and sub:
            return sub, ""
    return str(match.get(f"{side}TeamName") or ""), str(match.get(f"{side}TeamId") or "")


def get_m_date(match: dict) -> str:
    for k in ("date", "startDate", "timestamp", "utcDate", "matchDate"):
        if match.get(k):
            return str(match[k])[:10]
    return ""


def get_m_score(match: dict) -> str:
    for k in ("score", "result", "ftScore", "fullTimeScore"):
        v = match.get(k)
        if isinstance(v, dict) and v.get("home") is not None and v.get("away") is not None:
            return f"{v['home']} - {v['away']}"
        if isinstance(v, str) and v:
            return v
    hg = match.get("homeGoals") if match.get("homeGoals") is not None else match.get("homeScore")
    ag = match.get("awayGoals") if match.get("awayGoals") is not None else match.get("awayScore")
    if hg is not None and ag is not None:
        return f"{hg} - {ag}"
    return "-"


@st.cache_data(ttl=300, show_spinner=False)
def load_matches(league_id: int | None, season: int, api_key: str) -> list[dict]:
    params: dict = {"limit": 100}
    if league_id:
        params["leagueId"] = league_id
    if season:
        params["season"] = season
    res = hl_request("/matches", json.dumps(params), api_key)
    rows = extract_rows(res)
    if not rows and league_id:
        res = hl_request("/matches", json.dumps({"limit": 100, "leagueId": league_id}), api_key)
        rows = extract_rows(res)
    return rows


def filter_and_sort_matches(matches: list[dict], mode: str = "next_round") -> list[dict]:
    today_dt = datetime.now(ROME_TZ).date()
    today_iso = today_dt.isoformat()
    horizon_14 = (today_dt + timedelta(days=14)).isoformat()

    with_dates = []
    for m in matches:
        ds = get_m_date(m) or "9999-12-31"
        with_dates.append((ds, m))

    upcoming = [(ds, m) for ds, m in with_dates if ds >= today_iso]
    upcoming.sort(key=lambda x: x[0])

    past = [(ds, m) for ds, m in with_dates if ds < today_iso]
    past.sort(key=lambda x: x[0], reverse=True)

    if mode == "next_round":
        near = [m for ds, m in upcoming if ds <= horizon_14]
        return near if near else [m for _, m in upcoming[:12]]
    if mode == "upcoming_all":
        return [m for _, m in upcoming]
    if mode == "recent":
        return [m for _, m in past[:25]]
    return [m for _, m in (upcoming + past)]


@st.cache_data(ttl=600, show_spinner=False)
def find_team_id_by_name(t_name: str, api_key: str) -> str:
    if not t_name:
        return ""
    try:
        res = hl_request("/teams", json.dumps({"name": t_name, "limit": 10}), api_key)
        rows = extract_rows(res)
        if rows:
            for r in rows:
                if t_name.lower() in str(r.get("name") or "").lower():
                    return str(r.get("id") or "")
            return str(rows[0].get("id") or "")
    except Exception:
        pass
    return ""


@st.cache_data(ttl=600, show_spinner=False)
def load_team_players(team_id: str, team_name_lbl: str, league_name: str, match_id: str, side_key: str, api_key: str) -> list[dict]:
    resolved_id = team_id or find_team_id_by_name(team_name_lbl, api_key)
    rows = []

    if resolved_id:
        for params in ({"teamId": int(resolved_id), "limit": 50}, {"team": int(resolved_id), "limit": 50}):
            try:
                res = hl_request("/players", json.dumps(params), api_key)
                found = extract_rows(res)
                if found:
                    rows = found
                    break
            except Exception:
                pass

    if not rows and match_id:
        try:
            lu = hl_request(f"/lineups/{match_id}", "{}", api_key)
            side_obj = lu.get("homeTeam" if side_key == "home" else "awayTeam") or {}
            if isinstance(side_obj, dict):
                for r in side_obj.get("initialLineup") or []:
                    if isinstance(r, list):
                        rows.extend(r)
                    elif isinstance(r, dict):
                        rows.append(r)
                rows.extend(side_obj.get("substitutes") or [])
        except Exception:
            pass

    enriched = []
    for p in rows[:22]:
        pid = p.get("id") or p.get("playerId")
        pname = p.get("fullName") or p.get("name") or "Giocatore"
        pos = (p.get("position") or {}).get("main") if isinstance(p.get("position"), dict) else (p.get("position") or "-")
        gp = mins = gf = gs_c = ast = yc = syc = rc = 0

        if pid is not None and str(pid).isdigit():
            try:
                st_raw = hl_request(f"/players/{pid}/statistics", "{}", api_key)
                p_objs = extract_rows(st_raw)
                p_obj = p_objs[0] if p_objs else (st_raw if isinstance(st_raw, dict) else {})
                per_comp = p_obj.get("perCompetition") or []
                if isinstance(per_comp, list) and per_comp:
                    matching = [
                        c for c in per_comp
                        if league_name and league_name.lower() in str(c.get("league") or c.get("competition") or "").lower()
                    ]
                    entries = matching if matching else per_comp
                    for e in entries:
                        gp += int(to_num(e.get("gamesPlayed")))
                        mins += int(to_num(e.get("minutesPlayed")))
                        gf += int(to_num(e.get("goals")))
                        gs_c += int(to_num(e.get("goalsConceded")))
                        ast += int(to_num(e.get("assists")))
                        yc += int(to_num(e.get("yellowCards")))
                        syc += int(to_num(e.get("secondYellowCards")))
                        rc += int(to_num(e.get("redCards")))
            except Exception:
                pass

        enriched.append(
            {
                "Giocatore": pname,
                "Ruolo": pos,
                "Partite Giocate": gp,
                "Minuti Giocati": mins,
                "Gol Fatti": gf,
                "Gol Subiti": gs_c,
                "Assist": ast,
                "Gialli": yc,
                "2° Giallo": syc,
                "Rossi": rc,
                "Tot. Cartellini": yc + syc + rc,
            }
        )
    return enriched


@st.cache_data(ttl=120, show_spinner=False)
def load_odds(sport_key: str, odds_key: str) -> list[dict]:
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
def load_weather(home_team: str, d_str: str) -> dict:
    low = (home_team or "").lower()
    lat, lon, city = 41.9028, 12.4964, "Roma"
    for k, coords in STADIUM_LOCATIONS.items():
        if k in low:
            lat, lon, city = coords
            break
    try:
        dt = datetime.strptime(d_str[:10], "%Y-%m-%d").date()
    except Exception:
        dt = datetime.now(ROME_TZ).date()
    today = datetime.now(ROME_TZ).date()
    endpoint = "https://archive-api.open-meteo.com/v1/archive" if dt < today else "https://api.open-meteo.com/v1/forecast"
    try:
        r = requests.get(
            endpoint,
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
            daily = (r.json() or {}).get("daily") or {}
            return {
                "citta": city,
                "tmin": (daily.get("temperature_2m_min") or ["N/D"])[0],
                "tmax": (daily.get("temperature_2m_max") or ["N/D"])[0],
                "pioggia": (daily.get("precipitation_sum") or ["N/D"])[0],
                "vento": (daily.get("wind_speed_10m_max") or ["N/D"])[0],
            }
    except Exception:
        pass
    return {"citta": city, "tmin": "N/D", "tmax": "N/D", "pioggia": "N/D", "vento": "N/D"}


def choose_groq_model(client: Groq) -> str:
    candidates = [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
    ]
    try:
        res = client.models.list()
        ids = [m.id for m in (getattr(res, "data", None) or []) if getattr(m, "id", None)]
        for c in candidates:
            if c in ids:
                return c
        for mid in ids:
            if "whisper" not in mid.lower() and "guard" not in mid.lower():
                return mid
    except Exception:
        pass
    return "openai/gpt-oss-20b"


def ask_ai(prompt: str, groq_key: str) -> str:
    if not groq_key:
        return "⚠️ Chiave `GROQ_API_KEY` non configurata nei Secrets."
    try:
        client = Groq(api_key=groq_key)
        model_name = choose_groq_model(client)
        out = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Sei un analista sportivo specializzato in calcio, quote e medie statistiche. "
                        "Rispondi in italiano in modo chiaro, diretto e strutturato, indicando i pronostici "
                        "con maggiore percentuale di uscita, le motivazioni statistiche e gli eventi giocabili."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=900,
        )
        return out.choices[0].message.content or "Nessuna risposta generata."
    except Exception as exc:
        return f"⚠️ Errore Groq IA: {exc}"


# ==============================================================================
# INTESTAZIONE & SELETTORI CON AGGIORNAMENTO AUTOMATICO
# ==============================================================================
render_banner()

SECTIONS_MENU = [
    "1. Prossima Giornata, Quote & Filtro Quota (Alta %)",
    "2. Giocatori Casa & Ospite (Gol, Cartellini, Partite, Minuti)",
    "3. Tutti gli Eventi Giocabili (1X2, Gol, 1T, Corner, Tiri, Cartellini)",
    "4. Medie Statistiche & Analisi Match",
    "5. Classifica, Risultati & H2H",
    "6. Meteo Giornata & Pronostici IA",
]

st.markdown('<div class="qr-panel"><div class="qr-panel-title">🏆 Competizione & Navigazione (Aggiornamento Automatico)</div>', unsafe_allow_html=True)
c_comp, c_sec, c_win, c_btn = st.columns([1.3, 2.0, 1.0, 0.7])
with c_comp:
    comp_labels = [x[0] for x in COMPETITIONS] + ["Personalizzata..."]
    sel_comp = st.selectbox("Campionato / Coppa", options=comp_labels, index=0, key="qr_comp")
with c_sec:
    sel_section = st.selectbox("Seleziona funzione", options=SECTIONS_MENU, index=0, key="qr_sec")
with c_win:
    date_mode = st.selectbox(
        "Finestra partite",
        options=["next_round", "upcoming_all", "recent", "all"],
        format_func=lambda x: {
            "next_round": "Prossima giornata (14gg)",
            "upcoming_all": "Tutte le prossime",
            "recent": "Risultati recenti",
            "all": "Tutto il calendario",
        }[x],
        index=0,
        key="qr_date_mode",
    )
with c_btn:
    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
    if st.button("🔄 Aggiorna", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

cust_country, cust_league = "", ""
if sel_comp == "Personalizzata...":
    p1, p2 = st.columns(2)
    with p1:
        cust_country = st.text_input("Nazione", value="Italy")
    with p2:
        cust_league = st.text_input("Campionato", value="Serie A")
st.markdown("</div>", unsafe_allow_html=True)

if not HIGHLIGHTLY_API_KEY:
    st.error("Chiave `HIGHLIGHTLY_API_KEY` non trovata nei Secrets.")
    st.stop()

if sel_comp == "Personalizzata...":
    t_country, t_league, odds_key = cust_country.strip(), cust_league.strip(), "soccer_italy_serie_a"
else:
    _, t_country, t_league, odds_key = next(x for x in COMPETITIONS if x[0] == sel_comp)

try:
    lg_info = resolve_league(t_country, t_league, HIGHLIGHTLY_API_KEY)
except HLAPIError as err:
    st.error(f"Errore campionato Highlightly: {err}")
    st.stop()

lg_id = lg_info.get("id")
lg_season = lg_info.get("season") or datetime.now(ROME_TZ).year

try:
    raw_matches = load_matches(lg_id, lg_season, HIGHLIGHTLY_API_KEY)
except HLAPIError as err:
    st.error(f"Errore partite Highlightly: {err}")
    raw_matches = []

ms = filter_and_sort_matches(raw_matches, mode=date_mode)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Competizione Attiva", lg_info.get("name") or t_league)
m2.metric("Paese", lg_info.get("country") or t_country or "Internazionale")
m3.metric("Stagione", str(lg_season))
m4.metric("Partite Filtrate", str(len(ms)))


# ==============================================================================
# 1. PROSSIMA GIORNATA, QUOTE & FILTRO QUOTA (ALTA %)
# ==============================================================================
if sel_section == "1. Prossima Giornata, Quote & Filtro Quota (Alta %)":
    st.markdown('<div class="qr-panel"><div class="qr-panel-title">🎯 Prossima Giornata, Quote & Filtro Fascia Quote</div>', unsafe_allow_html=True)

    f1, f2, f3 = st.columns(3)
    with f1:
        q_min = st.number_input("Quota Minima", min_value=1.01, max_value=25.0, value=1.10, step=0.05)
    with f2:
        q_max = st.number_input("Quota Massima", min_value=1.05, max_value=35.0, value=1.50, step=0.05)
    with f3:
        q_bk = st.text_input("Bookmaker (opzionale)", value="")

    upcoming_rows = []
    for m in ms:
        hn, _ = get_side_info(m, "home")
        an, _ = get_side_info(m, "away")
        ds = get_m_date(m)
        sc = get_m_score(m)
        if hn or an:
            upcoming_rows.append({"Data": ds, "Partita": f"{hn} vs {an}", "Esito/Stato": sc})

    st.markdown("#### 📅 Partite Selezionate")
    if upcoming_rows:
        st.dataframe(pd.DataFrame(upcoming_rows), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna partita disponibile nella finestra scelta.")

    st.markdown(f"#### 💰 Quote nella Fascia [{q_min:.2f} – {q_max:.2f}] (Ordinate per Alta % Probabilità)")
    odds_list = load_odds(odds_key, ODDS_API_KEY)
    picks = []
    for ev in odds_list:
        match_str = f"{ev.get('home_team', '')} vs {ev.get('away_team', '')}"
        dt_str = str(ev.get("commence_time", ""))[:16].replace("T", " ")
        for bk in ev.get("bookmakers", []):
            bk_title = bk.get("title", "")
            if q_bk.strip() and q_bk.strip().lower() not in bk_title.lower():
                continue
            for mkt in bk.get("markets", []):
                m_code = mkt.get("key", "")
                for oc in mkt.get("outcomes", []):
                    val_q = to_num(oc.get("price"))
                    if q_min <= val_q <= q_max:
                        pt = f" ({oc.get('point')})" if oc.get("point") is not None else ""
                        picks.append(
                            {
                                "% Probabilità": prob_pct(val_q),
                                "Quota": round(val_q, 2),
                                "Partita": match_str,
                                "Mercato": m_code.upper(),
                                "Evento": f"{oc.get('name')}{pt}",
                                "Bookmaker": bk_title,
                                "Data/Ora": dt_str,
                            }
                        )

    if picks:
        df_p = pd.DataFrame(picks).sort_values(by=["% Probabilità", "Quota"], ascending=[False, True])
        st.dataframe(df_p, use_container_width=True, hide_index=True)
        if st.button("🤖 Analizza Pronostici con Maggiore % nel Range Quota"):
            txt = "\n".join(
                f"- {r['Partita']} | {r['Mercato']} {r['Evento']} @ {r['Quota']} (Prob. {r['% Probabilità']}%, {r['Bookmaker']})"
                for _, r in df_p.head(12).iterrows()
            )
            prompt = (
                f"Competizione: {lg_info.get('name')}. Fascia quote: {q_min:.2f} - {q_max:.2f}.\n"
                f"Quote trovate:\n{txt}\n"
                "Indica i pronostici con maggiore probabilità di uscita, % stimata e analisi."
            )
            with st.spinner("Analisi in corso..."):
                st.markdown(f'<div class="qr-panel"><div class="qr-panel-title">🧠 Analisi Pronostici Alta %</div>{ask_ai(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna quota nella fascia impostata (oppure imposta ODDS_API_KEY nei Secrets).")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 2. GIOCATORI CASA & OSPITE (GOL FATTI/SUBITI, CARTELLINI, PARTITE, MINUTI)
# ==============================================================================
elif sel_section == "2. Giocatori Casa & Ospite (Gol, Cartellini, Partite, Minuti)":
    st.markdown('<div class="qr-panel"><div class="qr-panel-title">👥 Giocatori Squadra Casa & Ospite (Gol Fatti/Subiti, Cartellini, Presenze, Minuti)</div>', unsafe_allow_html=True)

    if not ms:
        st.warning("Nessuna partita disponibile nella finestra selezionata.")
    else:
        m_choices = {}
        for idx, m in enumerate(ms):
            hn, hid = get_side_info(m, "home")
            an, aid = get_side_info(m, "away")
            mid = str(m.get("id") or m.get("matchId") or idx)
            lbl = f"[{mid}] {get_m_date(m)} · {hn} vs {an} ({get_m_score(m)})"
            m_choices[lbl] = (mid, hn, hid, an, aid)

        picked_m = st.selectbox("Seleziona partita (evento)", options=list(m_choices.keys()), key="qr_ev_players")
        mid, h_name, h_id, a_name, a_id = m_choices[picked_m]

        col_h, col_a = st.columns(2)
        with col_h:
            st.markdown(f"#### 🏠 Casa: {h_name or 'Squadra Casa'}")
            h_players = load_team_players(h_id, h_name, lg_info.get("name") or t_league, mid, "home", HIGHLIGHTLY_API_KEY)
            if h_players:
                st.dataframe(pd.DataFrame(h_players), use_container_width=True, hide_index=True)
            else:
                st.info("Giocatori casa non ancora disponibili per questa partita/squadra.")

        with col_a:
            st.markdown(f"#### ✈️ Ospite: {a_name or 'Squadra Ospite'}")
            a_players = load_team_players(a_id, a_name, lg_info.get("name") or t_league, mid, "away", HIGHLIGHTLY_API_KEY)
            if a_players:
                st.dataframe(pd.DataFrame(a_players), use_container_width=True, hide_index=True)
            else:
                st.info("Giocatori ospite non ancora disponibili per questa partita/squadra.")

        try:
            box = hl_request(f"/box-score/{mid}", "{}", HIGHLIGHTLY_API_KEY)
            box_teams = box.get("data") if isinstance(box.get("data"), list) else []
            box_rows = []
            for tb in box_teams:
                t_lbl = ((tb.get("team") or {}).get("name")) if isinstance(tb.get("team"), dict) else "Squadra"
                for p in tb.get("players") or []:
                    pi = p.get("player") if isinstance(p.get("player"), dict) else p
                    sb = p.get("statistics") if isinstance(p.get("statistics"), dict) else p
                    box_rows.append(
                        {
                            "Squadra": t_lbl,
                            "Giocatore": pi.get("name") or pi.get("fullName") or p.get("name") or "-",
                            "Minuti": to_num(p.get("minutesPlayed") if p.get("minutesPlayed") is not None else sb.get("minutesPlayed")),
                            "Gol": to_num(sb.get("goalsScored") if sb.get("goalsScored") is not None else sb.get("goals")),
                            "Subiti": to_num(sb.get("goalsConceded")),
                            "Tiri": to_num(sb.get("shotsTotal")),
                            "In Porta": to_num(sb.get("shotsOnTarget")),
                            "Gialli": to_num(sb.get("yellowCards") if sb.get("yellowCards") is not None else sb.get("cardsYellow")),
                            "Rossi": to_num(sb.get("redCards") if sb.get("redCards") is not None else sb.get("cardsRed")),
                        }
                    )
            if box_rows:
                st.markdown("#### 📋 Box Score Specifico del Match Selezionato")
                st.dataframe(pd.DataFrame(box_rows), use_container_width=True, hide_index=True)
        except HLAPIError:
            pass

    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 3. TUTTI GLI EVENTI GIOCABILI
# ==============================================================================
elif sel_section == "3. Tutti gli Eventi Giocabili (1X2, Gol, 1T, Corner, Tiri, Cartellini)":
    st.markdown('<div class="qr-panel"><div class="qr-panel-title">🎲 Tutti gli Eventi Giocabili</div>', unsafe_allow_html=True)

    ev_type = st.selectbox(
        "Seleziona evento da giocare",
        options=[
            "1X2 & Doppia Chance",
            "Gol / NoGol & Over/Under Gol",
            "1° Tempo (Esito / Gol / Over)",
            "Corner (Squadra / Totali / Over-Under)",
            "Tiri Totali & Tiri in Porta",
            "Cartellini (Gialli / Rossi / Totali)",
        ],
    )

    if ms:
        m_map = {
            f"[{m.get('id')}] {get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": str(m.get("id"))
            for m in ms
            if m.get("id") is not None
        }
        chosen_m = st.selectbox("Partita", options=list(m_map.keys()))
        mid = m_map[chosen_m]

        stats_found = []
        if ev_type in ("Corner (Squadra / Totali / Over-Under)", "Tiri Totali & Tiri in Porta", "Cartellini (Gialli / Rossi / Totali)"):
            try:
                st_res = hl_request(f"/statistics/{mid}", "{}", HIGHLIGHTLY_API_KEY)
                for entry in extract_rows(st_res):
                    tname = ((entry.get("team") or {}).get("name")) if isinstance(entry.get("team"), dict) else "Squadra"
                    for s in entry.get("statistics") or []:
                        sname = str(s.get("displayName") or s.get("name") or "")
                        low = sname.lower()
                        ok = (
                            ("corner" in low and "Corner" in ev_type)
                            or (("shot" in low or "tir" in low) and "Tiri" in ev_type)
                            or (("card" in low or "yellow" in low or "red" in low) and "Cartellini" in ev_type)
                        )
                        if ok:
                            stats_found.append({"Squadra": tname, "Voce": sname, "Valore": s.get("value")})
            except HLAPIError:
                pass

        if stats_found:
            st.dataframe(pd.DataFrame(stats_found), use_container_width=True, hide_index=True)

        if st.button("⚡ Calcola Pronostici & % per questo Evento"):
            prompt = (
                f"Partita: {chosen_m} ({lg_info.get('name')}). Evento: {ev_type}.\n"
                f"Statistiche rilevate: {stats_found if stats_found else 'Usa valori medi della competizione'}.\n"
                "Suggerisci 3 giocate mirate su questo evento con % stimata di probabilità e motivazione."
            )
            with st.spinner("Calcolo pronostici evento..."):
                st.markdown(f'<div class="qr-panel"><div class="qr-panel-title">📌 Pronostici Evento: {ev_type}</div>{ask_ai(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 4. MEDIE STATISTICHE & ANALISI MATCH
# ==============================================================================
elif sel_section == "4. Medie Statistiche & Analisi Match":
    st.markdown('<div class="qr-panel"><div class="qr-panel-title">📈 Medie Statistiche Squadre & Giocatori</div>', unsafe_allow_html=True)
    if ms:
        m_map = {
            f"[{m.get('id')}] {get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]} ({get_m_score(m)})": str(m.get("id"))
            for m in ms
            if m.get("id") is not None
        }
        sel_m = st.selectbox("Seleziona partita", options=list(m_map.keys()))
        mid = m_map[sel_m]
        try:
            box = hl_request(f"/box-score/{mid}", "{}", HIGHLIGHTLY_API_KEY)
            rows = []
            for tb in (box.get("data") or []):
                tname = ((tb.get("team") or {}).get("name")) if isinstance(tb.get("team"), dict) else "Squadra"
                for p in tb.get("players") or []:
                    pi = p.get("player") if isinstance(p.get("player"), dict) else p
                    sb = p.get("statistics") if isinstance(p.get("statistics"), dict) else p
                    rows.append(
                        {
                            "Squadra": tname,
                            "Giocatore": pi.get("name") or pi.get("fullName") or p.get("name") or "-",
                            "Minuti": to_num(p.get("minutesPlayed") if p.get("minutesPlayed") is not None else sb.get("minutesPlayed")),
                            "Tiri": to_num(sb.get("shotsTotal")),
                            "In Porta": to_num(sb.get("shotsOnTarget")),
                            "Gol Fatti": to_num(sb.get("goalsScored") if sb.get("goalsScored") is not None else sb.get("goals")),
                            "Gol Subiti": to_num(sb.get("goalsConceded")),
                            "Gialli": to_num(sb.get("yellowCards") if sb.get("yellowCards") is not None else sb.get("cardsYellow")),
                            "Rossi": to_num(sb.get("redCards") if sb.get("redCards") is not None else sb.get("cardsRed")),
                        }
                    )
            if rows:
                df_m = pd.DataFrame(rows)
                c1, c2, c3, c4, c5 = st.columns(5)
                c1.metric("Media Minuti", f"{df_m['Minuti'].mean():.1f}")
                c2.metric("Media Tiri", f"{df_m['Tiri'].mean():.2f}")
                c3.metric("Media In Porta", f"{df_m['In Porta'].mean():.2f}")
                c4.metric("Media Gol Fatti", f"{df_m['Gol Fatti'].mean():.2f}")
                c5.metric("Media Cartellini", f"{(df_m['Gialli'] + df_m['Rossi']).mean():.2f}")
                st.dataframe(df_m, use_container_width=True, hide_index=True)
            else:
                st.info("Statistiche box score non ancora disponibili per questa partita.")
        except HLAPIError as err:
            st.warning(f"Dettaglio non disponibile: {err}")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 5. CLASSIFICA, RISULTATI & H2H
# ==============================================================================
elif sel_section == "5. Classifica, Risultati & H2H":
    st.markdown('<div class="qr-panel"><div class="qr-panel-title">🏆 Classifica, Risultati & Scontri Diretti (H2H)</div>', unsafe_allow_html=True)
    if lg_id:
        try:
            st_res = hl_request("/standings", json.dumps({"leagueId": lg_id, "season": lg_season}), HIGHLIGHTLY_API_KEY)
            groups = st_res.get("groups") or extract_rows(st_res)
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
        except HLAPIError as err:
            st.warning(f"Errore classifica: {err}")

    recent_list = filter_and_sort_matches(raw_matches, mode="recent")
    res_rows = [
        {
            "Data": get_m_date(x),
            "Partita": f"{get_side_info(x, 'home')[0]} vs {get_side_info(x, 'away')[0]}",
            "Risultato": get_m_score(x),
        }
        for x in recent_list
        if get_m_score(x) != "-"
    ]
    if res_rows:
        st.markdown("#### ✅ Risultati Recenti")
        st.dataframe(pd.DataFrame(res_rows), use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 6. METEO GIORNATA & PRONOSTICI IA
# ==============================================================================
elif sel_section == "6. Meteo Giornata & Pronostici IA":
    st.markdown('<div class="qr-panel"><div class="qr-panel-title">🌤️ Meteo Giornata & Pronostici IA</div>', unsafe_allow_html=True)
    if ms:
        m_sel = {
            f"{get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]} ({get_m_date(m)})": (
                get_side_info(m, "home")[0],
                get_side_info(m, "away")[0],
                get_m_date(m),
            )
            for m in ms
        }
        chosen = st.selectbox("Seleziona prossima partita", options=list(m_sel.keys()))
        hn, an, dt_m = m_sel[chosen]
        w = load_weather(hn, dt_m)

        w1, w2, w3, w4 = st.columns(4)
        w1.metric("Luogo / Stadio", w["citta"])
        w2.metric("Temp. Min / Max", f"{w['tmin']}° / {w['tmax']}°C")
        w3.metric("Pioggia", f"{w['pioggia']} mm")
        w4.metric("Vento Max", f"{w['vento']} km/h")

        if st.button("🤖 Genera Pronostici Più Adatti con % Esattezza"):
            prompt = (
                f"Partita: {hn} vs {an} in data {dt_m} ({lg_info.get('name')}).\n"
                f"Meteo a {w['citta']}: min {w['tmin']}°C, max {w['tmax']}°C, pioggia {w['pioggia']} mm, vento {w['vento']} km/h.\n"
                "Indica i 3 pronostici più adatti con % stimata di probabilità e motivazione."
            )
            with st.spinner("Elaborazione pronostici IA..."):
                st.markdown(f'<div class="qr-panel"><div class="qr-panel-title">🧠 Pronostici Consigliati</div>{ask_ai(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)

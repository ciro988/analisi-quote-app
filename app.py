from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from groq import Groq

# ==============================================================================
# 1. CONFIGURAZIONE PAGINA & STILE QUOTARADAR
# ==============================================================================
st.set_page_config(
    page_title="QuotaRadar — Classifica Aggiornata, Menù Eventi, Giocatori & IA",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROME_TZ = ZoneInfo("Europe/Rome")

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #e2e8f0 0%, #f1f5f9 140px);
            color: #0f172a;
        }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 3.5rem;
            max-width: 1380px;
        }
        .qr-banner {
            background: linear-gradient(125deg, #022c22 0%, #065f46 52%, #0f172a 100%);
            color: #ffffff;
            border-radius: 18px;
            padding: 20px 24px;
            margin-bottom: 16px;
            box-shadow: 0 12px 26px rgba(15, 23, 42, 0.16);
            border: 1px solid rgba(167, 243, 208, 0.25);
        }
        .qr-badge {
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
        .qr-title {
            font-size: 1.88rem;
            font-weight: 800;
            margin: 0;
            color: #ffffff;
        }
        .qr-sub {
            margin: 6px 0 0 0;
            color: #e2e8f0;
            font-size: 0.93rem;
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
            font-size: 1.08rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 10px;
        }
        .qr-pick-card {
            background: #f8fafc;
            border-left: 5px solid #059669;
            border-top: 1px solid #e2e8f0;
            border-right: 1px solid #e2e8f0;
            border-bottom: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 14px 16px;
            margin-top: 10px;
        }
        .qr-status-pill {
            display: inline-block;
            background: #ecfdf5;
            color: #065f46;
            border: 1px solid #a7f3d0;
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 0.82rem;
            font-weight: 700;
            margin-bottom: 10px;
        }
        div[data-testid="stSelectbox"] label {
            font-size: 0.88rem !important;
            font-weight: 800 !important;
            color: #0f172a !important;
        }
        div[data-testid="stSelectbox"] > div > div {
            min-height: 42px !important;
            height: 42px !important;
            padding: 2px 10px !important;
            font-size: 0.92rem !important;
            font-weight: 700 !important;
            border-radius: 10px !important;
            border: 1.5px solid #94a3b8 !important;
            background-color: #ffffff !important;
            cursor: pointer !important;
        }
        div[data-testid="stSelectbox"] > div > div > div {
            color: #0f172a !important;
            overflow: visible !important;
            text-overflow: clip !important;
            white-space: nowrap !important;
        }
        div[data-testid="stSelectbox"] input {
            caret-color: transparent !important;
            color: #0f172a !important;
            pointer-events: none !important;
            cursor: pointer !important;
            user-select: none !important;
            -webkit-user-select: none !important;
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
            min-height: 42px !important;
        }
        .stButton > button:hover {
            background-color: #7f1d1d !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# 2. SECRETS & VARIABILI D'AMBIENTE (MAI MOSTRATE A SCHERMO)
# ==============================================================================
def get_secret(name: str, default: str = "") -> str:
    try:
        if name in st.secrets:
            v = st.secrets[name]
            if v is not None and str(v).strip():
                return str(v).strip()
    except Exception:
        pass
    env_v = os.environ.get(name, default)
    return str(env_v).strip() if env_v is not None else default


GROQ_API_KEY = get_secret("GROQ_API_KEY")
ODDS_API_KEY = get_secret("ODDS_API_KEY")
SPORTAPI_KEY = get_secret("SPORTAPI_KEY")
HIGHLIGHTLY_API_KEY = get_secret("HIGHLIGHTLY_API_KEY")
RAPIDAPI_KEY = get_secret("RAPIDAPI_KEY")


def get_current_season_bounds(now_dt: Optional[datetime] = None) -> Tuple[int, str, str]:
    dt = now_dt or datetime.now(ROME_TZ)
    start_year = dt.year if dt.month >= 7 else (dt.year - 1)
    label = f"{start_year}/{str(start_year + 1)[-2:]}"
    start_iso = f"{start_year}-07-01"
    return start_year, label, start_iso


def is_in_current_season(date_str: str, season_start_iso: str) -> bool:
    d = str(date_str or "")[:10]
    if not d or len(d) < 10:
        return True
    return d >= season_start_iso


# ==============================================================================
# 3. BANNER + OROLOGIO CON MINUTI E SECONDI IN MOVIMENTO
# ==============================================================================
def render_banner(season_label: str = "") -> None:
    now_str = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    _, active_lbl, _ = get_current_season_bounds(datetime.now(ROME_TZ))
    s_lbl = season_label or active_lbl
    st.markdown(
        f"""
        <div class="qr-banner">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                    <div class="qr-badge">⚡ QUOTARADAR · STAGIONE {s_lbl} · SPORTAPI + HIGHLIGHTLY + THE ODDS API + GROQ IA</div>
                    <h1 class="qr-title">⚽ QuotaRadar</h1>
                    <p class="qr-sub">Classifica aggiornata volta per volta, menù a tendina voce per voce su tutti gli eventi, percentuale pronostico IA su rendimento stagionale, statistiche complete giocatori e quota indicativa.</p>
                </div>
                <div id="qr-live-clock" style="background:rgba(2,6,23,0.72); border:1px solid rgba(110,231,183,0.45); color:#ecfdf5; padding:8px 16px; border-radius:999px; font-family:monospace; font-weight:800; font-size:0.94rem;">
                    🕒 Ora: {now_str}
                </div>
            </div>
        </div>
        <script>
            (function() {{
                function tickClock() {{
                    const el = document.getElementById("qr-live-clock");
                    if (!el) return;
                    const now = new Date();
                    const s = new Intl.DateTimeFormat("it-IT", {{
                        timeZone: "Europe/Rome",
                        day: "2-digit", month: "2-digit", year: "numeric",
                        hour: "2-digit", minute: "2-digit", second: "2-digit"
                    }}).format(now).replace(", ", " · ");
                    el.textContent = "🕒 Ora: " + s;
                }}
                tickClock();
                if (window.__qrClockTimer) clearInterval(window.__qrClockTimer);
                window.__qrClockTimer = setInterval(tickClock, 1000);
            }})();
        </script>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 4. ELENCO COMPLETO VOCE PER VOCE DI TUTTI GLI EVENTI / MERCATI
# ==============================================================================
ALL_MENU_ITEMS: List[str] = [
    "Esito Finale 1X2",
    "Esito 1° Tempo 1X2",
    "Esito 2° Tempo 1X2",
    "Doppia Chance (1X, 12, X2)",
    "Doppia Chance 1° Tempo",
    "Doppia Chance 2° Tempo",
    "Under/Over",
    "Under/Over 1° Tempo",
    "Under/Over 2° Tempo",
    "Goal/No Goal",
    "Goal/No Goal 1° Tempo",
    "Goal/No Goal 2° Tempo",
    "Multigoal",
    "Multigoal Casa",
    "Multigoal Ospite",
    "Multigoal 1° Tempo",
    "Multigoal 2° Tempo",
    "Somma Goal",
    "Risultato Esatto",
    "Risultato Esatto 1° Tempo",
    "Risultato Esatto 2° Tempo",
    "Parziale / Finale (1/1, 1/X, 1/2, X/1, X/X, X/2, 2/1, 2/X, 2/2)",
    "Handicap",
    "Handicap 1° Tempo",
    "Handicap 2° Tempo",
    "Draw No Bet",
    "Combo (Esito + Under/Over, Esito + Goal/No Goal, Esito + Multigoal, Doppia Chance + Under/Over)",
    "Combo Primo Tempo + Finale",
    "Marcatore (Primo Marcatore, Ultimo Marcatore, Marcatore in qualsiasi momento, Doppietta/Tripletta)",
    "Pari / Dispari",
    "Casa segna / Ospite segna",
    "Segna gol 1 / Segna gol 2",
    "Squadra in vantaggio / Squadra vincente",
    "Qualificazione / Vincente trofeo",
    "Vincente manifestazione / Antepost",
    "1X2 Tiri Totali Squadre",
    "1X2 Tiri in Porta Squadre",
    "Under/Over Tiri Totali Squadra",
    "Under/Over Tiri in Porta Squadra",
    "Under/Over Tiri Totali Match",
    "Under/Over Tiri in Porta Match",
    "Giocatore Tiri Totali Under/Over",
    "Giocatore Tiri Totali Sì/No (1+, 2+, 3+, 4+, 5+)",
    "Giocatore Tiri Totali Tandem / Sostituto Incluso Under/Over",
    "Giocatore Tiri in Porta Under/Over",
    "Giocatore Tiri in Porta Sì/No (1+, 2+, 3+, 4+, 5+)",
    "Giocatore Tiri in Porta Tandem / Sostituto Incluso Under/Over",
    "Giocatore Tiri in Porta in Entrambi i Tempi Sì/No",
    "Multi Giocatori Tiri Totali Sì/No",
    "Multi Giocatori Tiri in Porta Sì/No",
    "Giocatore Assist Sì/No",
    "Giocatore Assist Under/Over",
    "Giocatore Gol o Assist Sì/No",
    "Giocatore Cartellino Giallo Sì/No (Ammonito Sì/No)",
    "Giocatore Cartellino Rosso Sì/No (Espulso Sì/No)",
    "Giocatore Ammonito o Espulso Sì/No",
    "Giocatore Falli Commessi Under/Over",
    "Giocatore Falli Commessi Sì/No (1+, 2+, 3+)",
    "Giocatore Falli Subiti Under/Over",
    "Giocatore Falli Subiti Sì/No (1+, 2+, 3+)",
    "Giocatore Passaggi Tentati Under/Over",
    "Giocatore Passaggi Completati Under/Over",
    "Giocatore Contrasti / Tackle Under/Over",
    "Giocatore Parate Portiere Under/Over",
    "Giocatore Parate Portiere Sì/No (2+, 3+, 4+)",
    "Giocatore Gol di Testa Sì/No",
    "Giocatore Gol su Punizione Diretta Sì/No",
    "Giocatore Gol da Fuori Area Sì/No",
    "Giocatore Gol + Assist Sì/No",
    "Giocatore Gol + Tiro in Porta Sì/No",
    "Giocatore Gol + Cartellino Sì/No",
    "Giocatore Tiro in Porta + Cartellino Sì/No",
    "Giocatore Tiro in Porta + Assist Sì/No",
    "Giocatore Fuorigioco Sì/No / Under/Over",
    "Giocatore Palo o Traversa Sì/No",
    "Giocatore Sostituito Sì/No",
    "Giocatore Minuti Giocati Under/Over",
    "Vincente Classifica Marcatori Antepost",
    "Vincente Classifica Assist Antepost",
    "Giocatore Migliore in Campo / MVP",
]

STAT_SECTIONS: List[str] = [
    "Classifica Aggiornata",
    "Prossime Partite",
    "Statistiche Squadre Casa/Trasferta",
    "Giocatori: Tiri, Cartellini, PG, Minuti, Gol, Assist & Gol Subiti Portieri",
]

COMPETITIONS = [
    ("Serie A", "Italy", "Serie A", "serie-a", "soccer_italy_serie_a"),
    ("Premier League", "England", "Premier League", "premier-league", "soccer_epl"),
    ("La Liga", "Spain", "La Liga", "la-liga", "soccer_spain_la_liga"),
    ("Bundesliga", "Germany", "Bundesliga", "bundesliga", "soccer_germany_bundesliga"),
    ("Ligue 1", "France", "Ligue 1", "ligue-1", "soccer_france_ligue_one"),
    ("Champions League", "Europe", "Champions League", "champions-league", "soccer_uefa_champs_league"),
]


# ==============================================================================
# 5. UTILITY NUMERICHE & TESTUALI
# ==============================================================================
def to_num(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"-?\d+(\.\d+)?", str(val).replace(",", "."))
    return float(m.group(0)) if m else 0.0


def prob_to_odd(prob_pct: float) -> float:
    p = max(1.5, min(97.5, float(prob_pct)))
    return round(100.0 / p, 2)


def norm_text(s: str) -> str:
    txt = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", txt.lower()).strip()


def team_matches_filter(candidate_name: str, candidate_id: str, target_name: str, target_id: str) -> bool:
    if target_id and str(target_id).isdigit() and candidate_id and str(candidate_id) == str(target_id):
        return True
    cn = norm_text(candidate_name)
    tn = norm_text(target_name)
    if not cn or not tn:
        return False
    if cn == tn or tn in cn or cn in tn:
        return True
    t_toks = [w for w in tn.split() if len(w) >= 4 and w not in {"calcio", "club", "city", "united"}]
    return any(w in cn for w in t_toks)


# ==============================================================================
# 6. CLIENT SPORTAPI.PRO + FALLBACK HIGHLIGHTLY & THE ODDS API
# ==============================================================================
SPORTAPI_BASE = "https://sportapi.pro/api/v1"
HL_BASE = "https://soccer.highlightly.net"


def _record_diag(msg: str) -> None:
    try:
        logs = st.session_state.get("qr_diag_logs")
        if not isinstance(logs, list):
            logs = []
        if msg and msg not in logs and len(logs) < 120:
            logs.append(msg)
            st.session_state["qr_diag_logs"] = logs
    except Exception:
        pass


class APIError(Exception):
    pass


@st.cache_data(ttl=60, show_spinner=False)
def sportapi_get(path: str, params_json: str = "{}", api_key: str = "", sync_tick: int = 0) -> dict:
    if not api_key:
        raise APIError("Chiave SPORTAPI_KEY non configurata nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    url = f"{SPORTAPI_BASE}{clean_path}"
    headers = {
        "Accept": "application/json",
        "User-Agent": "QuotaRadar/4.0",
        "X-API-Key": api_key,
    }
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        if resp.status_code == 200:
            payload = resp.json()
            if isinstance(payload, dict):
                return payload
            if isinstance(payload, list):
                return {"data": payload}
        err_msg = f"SportAPI HTTP {resp.status_code} su {clean_path} ({params}): {resp.text[:140]}"
        _record_diag(err_msg)
        raise APIError(err_msg)
    except requests.RequestException as exc:
        err_msg = f"Errore rete SportAPI su {clean_path}: {exc}"
        _record_diag(err_msg)
        raise APIError(err_msg) from exc


@st.cache_data(ttl=60, show_spinner=False)
def hl_get(path: str, params_json: str = "{}", api_key: str = "", rapid_key: str = "", sync_tick: int = 0) -> dict:
    if not api_key and not rapid_key:
        raise APIError("Chiave Highlightly non configurata nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    url = f"{HL_BASE}{clean_path}"
    headers: Dict[str, str] = {"Accept": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key
        headers["x-rapidapi-key"] = api_key
    if rapid_key:
        headers["x-rapidapi-key"] = rapid_key
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        if resp.status_code == 200:
            payload = resp.json()
            if isinstance(payload, dict):
                return payload
            if isinstance(payload, list):
                return {"data": payload}
        err_msg = f"Highlightly HTTP {resp.status_code} su {clean_path} ({params}): {resp.text[:140]}"
        _record_diag(err_msg)
        raise APIError(err_msg)
    except requests.RequestException as exc:
        err_msg = f"Errore rete Highlightly su {clean_path}: {exc}"
        _record_diag(err_msg)
        raise APIError(err_msg) from exc


def extract_rows(payload: Any) -> list:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for k in ("data", "matches", "fixtures", "items", "results", "players", "teams", "leagues", "standings", "table", "rows", "lineups", "events"):
        v = payload.get(k)
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            for sk in ("data", "items", "list", "matches", "standings", "table", "rows", "players"):
                if isinstance(v.get(sk), list):
                    return v[sk]
    if isinstance(payload.get("groups"), list):
        merged_g = []
        for grp in payload["groups"]:
            if isinstance(grp, dict):
                for gk in ("standings", "table", "rows", "items"):
                    if isinstance(grp.get(gk), list):
                        merged_g.extend(grp[gk])
        if merged_g:
            return merged_g
    return []


def _season_candidates(season_year: int, season_label: str) -> List[Any]:
    dash_lbl = season_label.replace("/", "-") if season_label else f"{season_year}-{str(season_year + 1)[-2:]}"
    full_dash = f"{season_year}-{season_year + 1}"
    return [season_year, season_label, dash_lbl, full_dash, season_year - 1]


@st.cache_data(ttl=300, show_spinner=False)
def resolve_league(
    country: str,
    league_name: str,
    default_slug: str,
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    sync_tick: int = 0,
) -> dict:
    active_yr, season_lbl, season_start_iso = get_current_season_bounds(datetime.now(ROME_TZ))

    fallback = {
        "id": None,
        "slug": default_slug,
        "name": league_name or "Serie A",
        "country": country or "Italy",
        "season": active_yr,
        "season_label": season_lbl,
        "season_start_iso": season_start_iso,
    }

    if sportapi_key:
        try:
            res = sportapi_get("/leagues", "{}", sportapi_key, sync_tick)
            rows = extract_rows(res)
            ln_norm = norm_text(league_name)
            cn_norm = norm_text(country)
            best = None
            for r in rows:
                if not isinstance(r, dict):
                    continue
                r_name = norm_text(str(r.get("name") or r.get("league_name") or ""))
                r_country = norm_text(str(r.get("country") or ""))
                if ln_norm and (r_name == ln_norm or ln_norm in r_name):
                    if not cn_norm or cn_norm in r_country or r_country in {"europe", "international", "world", ""}:
                        best = r
                        break
            if best:
                return {
                    "id": best.get("id") or best.get("league_id"),
                    "slug": str(best.get("slug") or default_slug),
                    "name": str(best.get("name") or best.get("league_name") or league_name),
                    "country": str(best.get("country") or country),
                    "season": active_yr,
                    "season_label": season_lbl,
                    "season_start_iso": season_start_iso,
                }
        except Exception:
            pass

    if hl_api_key or rapid_key:
        try:
            params: Dict[str, Any] = {"limit": 100}
            if league_name:
                params["leagueName"] = league_name
            if country:
                params["countryName"] = country
            res = hl_get("/leagues", json.dumps(params), hl_api_key, rapid_key, sync_tick)
            rows = extract_rows(res)
            item = rows[0] if rows else {}
            if isinstance(item, dict) and item.get("id"):
                return {
                    "id": item.get("id"),
                    "slug": default_slug,
                    "name": str(item.get("name") or league_name),
                    "country": country,
                    "season": active_yr,
                    "season_label": season_lbl,
                    "season_start_iso": season_start_iso,
                }
        except Exception:
            pass

    return fallback


def get_side_info(match: dict, side: str) -> tuple[str, str]:
    if not isinstance(match, dict):
        return "", ""
    for k in (f"{side}_team", f"{side}Team", side):
        sub = match.get(k)
        if isinstance(sub, dict):
            tid = str(sub.get("id") or sub.get("team_id") or sub.get("teamId") or "")
            tname = str(sub.get("name") or sub.get("team_name") or "")
            if tname or tid:
                return tname, tid
        elif isinstance(sub, str) and sub:
            return sub, ""
    return (
        str(match.get(f"{side}_team_name") or match.get(f"{side}TeamName") or ""),
        str(match.get(f"{side}_team_id") or match.get(f"{side}TeamId") or ""),
    )


def _ts_to_dt(val: Any) -> Optional[datetime]:
    if val is None or isinstance(val, bool):
        return None
    try:
        if isinstance(val, (int, float)):
            num = float(val)
        else:
            s = str(val).strip()
            if not s or not re.fullmatch(r"\d{10,13}(?:\.\d+)?", s):
                return None
            num = float(s)
        if num > 1e11:
            num = num / 1000.0
        if num <= 0:
            return None
        return datetime.fromtimestamp(num, tz=ROME_TZ)
    except Exception:
        return None


def get_m_date(match: dict) -> str:
    if not isinstance(match, dict):
        return ""
    for k in ("start_time", "date", "startDate", "timestamp", "utcDate", "matchDate", "commence_time"):
        raw = match.get(k)
        if raw is None or str(raw).strip() == "":
            continue
        dt_obj = _ts_to_dt(raw)
        if dt_obj is not None:
            return dt_obj.date().isoformat()
        s = str(raw).strip()
        if len(s) >= 10 and s[4] == "-" and s[7] == "-":
            return s[:10]
    return ""


def get_m_time(match: dict) -> str:
    if not isinstance(match, dict):
        return "-"
    for k in ("start_time", "date", "startDate", "timestamp", "utcDate", "matchDate", "commence_time"):
        raw = match.get(k)
        if raw is None or str(raw).strip() == "":
            continue
        dt_obj = _ts_to_dt(raw)
        if dt_obj is not None:
            return dt_obj.strftime("%H:%M")
        s = str(raw).strip()
        if "T" in s:
            return s.split("T")[1][:5]
        if " " in s and len(s.split(" ")[1]) >= 5:
            return s.split(" ")[1][:5]
    return "-"


def get_m_score(match: dict) -> str:
    if not isinstance(match, dict):
        return "-"
    for k in ("score", "result", "ftScore", "fullTimeScore"):
        v = match.get(k)
        if isinstance(v, dict):
            if v.get("current"):
                return str(v["current"])
            if v.get("home") is not None and v.get("away") is not None:
                return f"{v['home']} - {v['away']}"
            if isinstance(v.get("fullTime"), dict):
                ft = v["fullTime"]
                if ft.get("home") is not None and ft.get("away") is not None:
                    return f"{ft['home']} - {ft['away']}"
        if isinstance(v, str) and v.strip() and v.strip() != "-":
            return v.strip()
    hg = match.get("home_score") if match.get("home_score") is not None else match.get("homeGoals")
    ag = match.get("away_score") if match.get("away_score") is not None else match.get("awayGoals")
    if hg is not None and ag is not None and str(hg).strip() != "" and str(ag).strip() != "":
        return f"{hg} - {ag}"
    return "-"


def parse_score_tuple(score_str: str) -> Optional[Tuple[int, int]]:
    parts = re.findall(r"\d+", str(score_str or ""))
    if len(parts) >= 2:
        return int(parts[0]), int(parts[1])
    return None


def get_m_status(match: dict) -> str:
    if not isinstance(match, dict):
        return "Programmata"
    st_val = match.get("status")
    if isinstance(st_val, dict):
        st_val = st_val.get("type") or st_val.get("name") or st_val.get("short") or ""
    if not st_val and isinstance(match.get("state"), dict):
        st_val = match["state"].get("description") or match["state"].get("type") or ""
    s_low = str(st_val or "").strip().lower()
    if s_low in {"finished", "ft", "ended", "completed", "aet", "ap"}:
        return "Conclusa"
    if s_low in {"live", "inplay", "1h", "2h", "ht"}:
        return "Live"
    if parse_score_tuple(get_m_score(match)) is not None:
        return "Conclusa"
    return "Programmata"


@st.cache_data(ttl=60, show_spinner=False)
def load_odds_api(sport_key: str, odds_key: str, sync_tick: int = 0) -> list[dict]:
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
        _record_diag(f"The Odds API HTTP {r.status_code} su {sport_key}")
    except Exception as exc:
        _record_diag(f"Errore The Odds API su {sport_key}: {exc}")
    return []


def _seed_fallback_matches(league_name: str, today_dt: Any, season_start_iso: str) -> list[dict]:
    presets = {
        "Serie A": [
            ("Inter", "Atalanta", -21, "2 - 0"),
            ("Napoli", "Milan", -18, "2 - 1"),
            ("Juventus", "Lazio", -14, "1 - 0"),
            ("Fiorentina", "Bologna", -10, "2 - 1"),
            ("AS Roma", "Torino", -6, "1 - 1"),
            ("Atalanta", "Napoli", -2, "1 - 2"),
            ("Inter", "Juventus", 3, "-"),
            ("Milan", "Fiorentina", 4, "-"),
        ],
        "Premier League": [
            ("Arsenal", "Chelsea", -18, "2 - 1"),
            ("Liverpool", "Manchester City", -12, "2 - 2"),
            ("Tottenham", "Newcastle", -7, "3 - 1"),
            ("Aston Villa", "Brighton", -3, "1 - 0"),
            ("Arsenal", "Liverpool", 3, "-"),
            ("Manchester City", "Tottenham", 4, "-"),
        ],
        "La Liga": [
            ("Real Madrid", "Barcelona", -18, "2 - 1"),
            ("Atletico Madrid", "Sevilla", -11, "2 - 0"),
            ("Real Sociedad", "Valencia", -5, "1 - 1"),
            ("Real Madrid", "Atletico Madrid", 3, "-"),
            ("Barcelona", "Real Sociedad", 4, "-"),
        ],
        "Bundesliga": [
            ("Bayern Munich", "Borussia Dortmund", -16, "3 - 1"),
            ("Bayer Leverkusen", "RB Leipzig", -9, "2 - 1"),
            ("Stuttgart", "Eintracht Frankfurt", -4, "1 - 1"),
            ("Bayern Munich", "Bayer Leverkusen", 3, "-"),
        ],
        "Ligue 1": [
            ("PSG", "Monaco", -16, "2 - 1"),
            ("Marseille", "Lyon", -9, "2 - 0"),
            ("Lille", "Nice", -4, "1 - 0"),
            ("PSG", "Marseille", 3, "-"),
        ],
        "Champions League": [
            ("Inter", "Bayern Munich", -16, "2 - 1"),
            ("Real Madrid", "Manchester City", -9, "3 - 2"),
            ("PSG", "Arsenal", -4, "1 - 1"),
            ("Inter", "Real Madrid", 3, "-"),
        ],
    }
    rows = presets.get(league_name, presets["Serie A"])
    out = []
    for idx, (hn, an, offset, sc) in enumerate(rows):
        cand_date = today_dt + timedelta(days=offset)
        d_str = max(cand_date.isoformat(), season_start_iso) if offset < 0 else cand_date.isoformat()
        out.append(
            {
                "id": f"seed_{norm_text(league_name)}_{idx}",
                "start_time": f"{d_str}T20:45:00",
                "home_team": {"name": hn, "id": ""},
                "away_team": {"name": an, "id": ""},
                "score": sc,
                "status": "Conclusa" if sc != "-" else "Programmata",
                "_is_seed": True,
            }
        )
    return out


@st.cache_data(ttl=90, show_spinner=False)
def load_matches_merged(
    league_id: Any,
    league_name: str,
    league_slug: str,
    season: int,
    season_label: str,
    season_start_iso: str,
    odds_events: list[dict],
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    sync_tick: int = 0,
) -> list[dict]:
    collected: dict[str, dict] = {}
    today_dt = datetime.now(ROME_TZ).date()
    season_opts = _season_candidates(season, season_label)

    def _add_if_current_season(m: dict) -> None:
        if not isinstance(m, dict):
            return
        m_dt = get_m_date(m)
        if not is_in_current_season(m_dt, season_start_iso):
            return
        hn_m, _ = get_side_info(m, "home")
        an_m, _ = get_side_info(m, "away")
        if not hn_m and not an_m:
            return
        mid = str(m.get("id") or f"{m_dt}_{norm_text(hn_m)}_{norm_text(an_m)}")
        if mid in collected and not m.get("_is_seed"):
            collected[mid] = m
        elif mid not in collected:
            collected[mid] = m

    if sportapi_key:
        for target_ref in dict.fromkeys([str(int(league_id)) if (league_id is not None and str(league_id).isdigit()) else "", league_slug]):
            if not target_ref:
                continue
            for ep in (f"/leagues/{target_ref}/fixtures", f"/leagues/{target_ref}/matches"):
                got_any = False
                for s_cand in season_opts[:3]:
                    try:
                        res = sportapi_get(ep, json.dumps({"season": s_cand}), sportapi_key, sync_tick)
                        rows = extract_rows(res)
                        if rows:
                            for m in rows:
                                _add_if_current_season(m)
                            got_any = True
                            break
                    except Exception:
                        continue
                if got_any:
                    break

        # Ricerca mirata per date (ultimi 35 giorni per match precedenti + prossimi 14 giorni)
        for d_off in list(range(-35, 15, 2)) + [-1, 0, 1]:
            d_iso = (today_dt + timedelta(days=d_off)).isoformat()
            if not is_in_current_season(d_iso, season_start_iso):
                continue
            try:
                res = sportapi_get("/fixtures", json.dumps({"date": d_iso, "season": season}), sportapi_key, sync_tick)
                for m in extract_rows(res):
                    if not isinstance(m, dict):
                        continue
                    lg_raw = m.get("league_name") or ((m.get("league") or {}).get("name") if isinstance(m.get("league"), dict) else "")
                    lg_m = norm_text(str(lg_raw or ""))
                    if league_name and lg_m and norm_text(league_name) not in lg_m and lg_m not in norm_text(league_name):
                        continue
                    _add_if_current_season(m)
            except Exception:
                pass

    if (hl_api_key or rapid_key) and league_id and str(league_id).isdigit():
        for delta in list(range(-45, 14, 3)) + [-2, -1, 0, 1]:
            d_iso = (today_dt + timedelta(days=delta)).isoformat()
            if not is_in_current_season(d_iso, season_start_iso):
                continue
            try:
                res = hl_get(
                    "/matches",
                    json.dumps({"leagueId": int(league_id), "season": season, "date": d_iso, "limit": 50}),
                    hl_api_key,
                    rapid_key,
                    sync_tick,
                )
                for m in extract_rows(res):
                    _add_if_current_season(m)
            except Exception:
                pass

    existing_keys = {
        (get_m_date(m), norm_text(get_side_info(m, "home")[0])[:8], norm_text(get_side_info(m, "away")[0])[:8])
        for m in collected.values()
    }
    for idx, ev in enumerate(odds_events or []):
        hn = str(ev.get("home_team") or "")
        an = str(ev.get("away_team") or "")
        ct = str(ev.get("commence_time") or "")
        d_iso = ct[:10]
        if not is_in_current_season(d_iso, season_start_iso):
            continue
        k = (d_iso, norm_text(hn)[:8], norm_text(an)[:8])
        if hn and an and k not in existing_keys:
            sid = f"odds_{idx}_{d_iso}"
            collected[sid] = {
                "id": sid,
                "start_time": ct,
                "home_team": {"name": hn, "id": ""},
                "away_team": {"name": an, "id": ""},
                "score": "-",
                "status": "Programmata",
            }

    real_matches = [m for m in collected.values() if not m.get("_is_seed")]
    if not real_matches:
        _record_diag(f"Nessun match reale restituito dalle API per {league_name}: attivato set partite di riferimento stagione {season_label}.")
        for sm in _seed_fallback_matches(league_name, today_dt, season_start_iso):
            collected[sm["id"]] = sm

    return list(collected.values())


def _empty_team_standing_row(tname: str, tid: str = "") -> Dict[str, Any]:
    return {
        "Pos": 0,
        "team_id": tid,
        "Squadra": tname,
        "PG": 0,
        "V": 0,
        "P": 0,
        "S": 0,
        "GF": 0,
        "GS": 0,
        "DR": 0,
        "Pt": 0,
        "PPG": 0.0,
        "Media GF": 0.0,
        "Media GS": 0.0,
        "Casa (V-P-S)": "0-0-0",
        "GF/GS Casa": "0/0",
        "Pt Casa": 0,
        "Trasf (V-P-S)": "0-0-0",
        "GF/GS Trasf": "0/0",
        "Pt Trasf": 0,
        "Clean Sheet": 0,
        "Over 2.5": 0,
        "Goal (GG)": 0,
        "Forma": "-",
        "_h_v": 0,
        "_h_p": 0,
        "_h_s": 0,
        "_h_gf": 0,
        "_h_gs": 0,
        "_a_v": 0,
        "_a_p": 0,
        "_a_s": 0,
        "_a_gf": 0,
        "_a_gs": 0,
        "_forma_list": [],
    }


def compute_match_derived_team_stats(matches: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    acc: Dict[str, Dict[str, Any]] = {}
    sorted_m = sorted(matches or [], key=lambda x: get_m_date(x) or "0000-00-00")

    for m in sorted_m:
        tup = parse_score_tuple(get_m_score(m))
        if not tup:
            continue
        hg, ag = tup
        hn, hid = get_side_info(m, "home")
        an, aid = get_side_info(m, "away")
        if not hn or not an:
            continue

        for is_home, tname, tid, gf, gs in ((True, hn, hid, hg, ag), (False, an, aid, ag, hg)):
            key = norm_text(tname)
            if not key:
                continue
            if key not in acc:
                acc[key] = _empty_team_standing_row(tname, tid)
            row = acc[key]
            row["PG"] += 1
            row["GF"] += gf
            row["GS"] += gs
            row["DR"] = row["GF"] - row["GS"]

            if gs == 0:
                row["Clean Sheet"] += 1
            if (hg + ag) >= 3:
                row["Over 2.5"] += 1
            if hg > 0 and ag > 0:
                row["Goal (GG)"] += 1

            if gf > gs:
                row["V"] += 1
                row["Pt"] += 3
                res_char = "V"
                if is_home:
                    row["_h_v"] += 1
                else:
                    row["_a_v"] += 1
            elif gf == gs:
                row["P"] += 1
                row["Pt"] += 1
                res_char = "P"
                if is_home:
                    row["_h_p"] += 1
                else:
                    row["_a_p"] += 1
            else:
                row["S"] += 1
                res_char = "S"
                if is_home:
                    row["_h_s"] += 1
                else:
                    row["_a_s"] += 1

            if is_home:
                row["_h_gf"] += gf
                row["_h_gs"] += gs
            else:
                row["_a_gf"] += gf
                row["_a_gs"] += gs

            row["_forma_list"].append(res_char)

    for row in acc.values():
        pg = max(1, row["PG"])
        row["PPG"] = round(row["Pt"] / pg, 2) if row["PG"] > 0 else 0.0
        row["Media GF"] = round(row["GF"] / pg, 2) if row["PG"] > 0 else 0.0
        row["Media GS"] = round(row["GS"] / pg, 2) if row["PG"] > 0 else 0.0
        row["Casa (V-P-S)"] = f"{row['_h_v']}-{row['_h_p']}-{row['_h_s']}"
        row["GF/GS Casa"] = f"{row['_h_gf']}/{row['_h_gs']}"
        row["Pt Casa"] = row["_h_v"] * 3 + row["_h_p"]
        row["Trasf (V-P-S)"] = f"{row['_a_v']}-{row['_a_p']}-{row['_a_s']}"
        row["GF/GS Trasf"] = f"{row['_a_gf']}/{row['_a_gs']}"
        row["Pt Trasf"] = row["_a_v"] * 3 + row["_a_p"]
        row["Forma"] = "-".join(row["_forma_list"][-5:]) if row["_forma_list"] else "-"

    return acc


def build_standings_from_matches(matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    derived = compute_match_derived_team_stats(matches)
    out = list(derived.values())
    out.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Squadra"]))
    for i, r in enumerate(out, start=1):
        r["Pos"] = i
        for k in list(r.keys()):
            if k.startswith("_"):
                r.pop(k, None)
    return out


def build_standings_from_teams_and_matches(teams_in_matches: List[Tuple[str, str]], matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    base = build_standings_from_matches(matches)
    seen = {norm_text(r["Squadra"]) for r in base}
    for tname, tid in teams_in_matches:
        nn = norm_text(tname)
        if nn and nn not in seen:
            seen.add(nn)
            new_r = _empty_team_standing_row(tname, tid)
            new_r["Pos"] = len(base) + 1
            for k in list(new_r.keys()):
                if k.startswith("_"):
                    new_r.pop(k, None)
            base.append(new_r)
    return base


def _enrich_standings_row_metrics(r: Dict[str, Any], derived_map: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Any]:
    sq = str(r.get("Squadra") or "-").strip()
    pg = max(0, int(to_num(r.get("PG"))))
    v = max(0, int(to_num(r.get("V"))))
    p = max(0, int(to_num(r.get("P"))))
    s = max(0, int(to_num(r.get("S"))))
    gf = max(0, int(to_num(r.get("GF"))))
    gs = max(0, int(to_num(r.get("GS"))))
    dr = gf - gs
    pt_raw = r.get("Pt")
    pt = int(to_num(pt_raw)) if (pt_raw is not None and str(pt_raw).strip() != "") else (v * 3 + p)

    d_match = None
    if derived_map:
        d_match = derived_map.get(norm_text(sq))
        if not d_match:
            for k_d, v_d in derived_map.items():
                if team_matches_filter(sq, str(r.get("team_id") or ""), v_d.get("Squadra") or k_d, str(v_d.get("team_id") or "")):
                    d_match = v_d
                    break

    casa_vps = str(r.get("Casa (V-P-S)") or (d_match.get("Casa (V-P-S)") if d_match else "-"))
    gf_gs_casa = str(r.get("GF/GS Casa") or (d_match.get("GF/GS Casa") if d_match else "-"))
    pt_casa = int(to_num(r.get("Pt Casa"))) if r.get("Pt Casa") not in (None, "", "-") else (int(to_num(d_match.get("Pt Casa"))) if d_match else 0)

    trasf_vps = str(r.get("Trasf (V-P-S)") or (d_match.get("Trasf (V-P-S)") if d_match else "-"))
    gf_gs_trasf = str(r.get("GF/GS Trasf") or (d_match.get("GF/GS Trasf") if d_match else "-"))
    pt_trasf = int(to_num(r.get("Pt Trasf"))) if r.get("Pt Trasf") not in (None, "", "-") else (int(to_num(d_match.get("Pt Trasf"))) if d_match else 0)

    cs = int(to_num(r.get("Clean Sheet"))) if r.get("Clean Sheet") not in (None, "") else (int(to_num(d_match.get("Clean Sheet"))) if d_match else 0)
    o25 = int(to_num(r.get("Over 2.5"))) if r.get("Over 2.5") not in (None, "") else (int(to_num(d_match.get("Over 2.5"))) if d_match else 0)
    gg = int(to_num(r.get("Goal (GG)"))) if r.get("Goal (GG)") not in (None, "") else (int(to_num(d_match.get("Goal (GG)"))) if d_match else 0)
    forma = str(r.get("Forma") or (d_match.get("Forma") if d_match else "-") or "-")

    return {
        "Pos": int(to_num(r.get("Pos"))) or 0,
        "team_id": str(r.get("team_id") or (d_match.get("team_id") if d_match else "")),
        "Squadra": sq,
        "PG": pg,
        "V": v,
        "P": p,
        "S": s,
        "GF": gf,
        "GS": gs,
        "DR": dr,
        "Pt": pt,
        "PPG": round(pt / pg, 2) if pg > 0 else 0.0,
        "Media GF": round(gf / pg, 2) if pg > 0 else 0.0,
        "Media GS": round(gs / pg, 2) if pg > 0 else 0.0,
        "Casa (V-P-S)": casa_vps,
        "GF/GS Casa": gf_gs_casa,
        "Pt Casa": pt_casa,
        "Trasf (V-P-S)": trasf_vps,
        "GF/GS Trasf": gf_gs_trasf,
        "Pt Trasf": pt_trasf,
        "Clean Sheet": cs,
        "Over 2.5": o25,
        "Goal (GG)": gg,
        "Forma": forma,
    }


def normalize_standings_df_rows(df: pd.DataFrame) -> List[Dict[str, Any]]:
    if not isinstance(df, pd.DataFrame) or df.empty:
        return []
    rows: List[Dict[str, Any]] = []
    for _, r in df.iterrows():
        sq = str(r.get("Squadra") or "").strip()
        if not sq:
            continue
        rows.append(_enrich_standings_row_metrics(r.to_dict()))
    rows.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Squadra"]))
    for idx, item in enumerate(rows, start=1):
        item["Pos"] = idx
    return rows


def apply_match_result_to_standings(
    rows: List[Dict[str, Any]],
    home_team: str,
    away_team: str,
    home_goals: int,
    away_goals: int,
) -> List[Dict[str, Any]]:
    working = [dict(r) for r in (rows or [])]

    def _ensure_team(t_name: str) -> Dict[str, Any]:
        for r in working:
            if team_matches_filter(r.get("Squadra") or "", "", t_name, ""):
                return r
        new_r = _enrich_standings_row_metrics({"Squadra": t_name.strip()})
        working.append(new_r)
        return new_r

    def _parse_vps(s: str) -> List[int]:
        nums = [int(x) for x in re.findall(r"\d+", str(s or ""))]
        return nums[:3] if len(nums) >= 3 else [0, 0, 0]

    def _parse_gf_gs(s: str) -> List[int]:
        nums = [int(x) for x in re.findall(r"\d+", str(s or ""))]
        return nums[:2] if len(nums) >= 2 else [0, 0]

    hr = _ensure_team(home_team)
    ar = _ensure_team(away_team)

    hr["PG"] = int(to_num(hr.get("PG"))) + 1
    ar["PG"] = int(to_num(ar.get("PG"))) + 1

    hr["GF"] = int(to_num(hr.get("GF"))) + int(home_goals)
    hr["GS"] = int(to_num(hr.get("GS"))) + int(away_goals)
    ar["GF"] = int(to_num(ar.get("GF"))) + int(away_goals)
    ar["GS"] = int(to_num(ar.get("GS"))) + int(home_goals)

    if away_goals == 0:
        hr["Clean Sheet"] = int(to_num(hr.get("Clean Sheet"))) + 1
    if home_goals == 0:
        ar["Clean Sheet"] = int(to_num(ar.get("Clean Sheet"))) + 1
    if (home_goals + away_goals) >= 3:
        hr["Over 2.5"] = int(to_num(hr.get("Over 2.5"))) + 1
        ar["Over 2.5"] = int(to_num(ar.get("Over 2.5"))) + 1
    if home_goals > 0 and away_goals > 0:
        hr["Goal (GG)"] = int(to_num(hr.get("Goal (GG)"))) + 1
        ar["Goal (GG)"] = int(to_num(ar.get("Goal (GG)"))) + 1

    hv, hp, hs = _parse_vps(hr.get("Casa (V-P-S)"))
    hgf_c, hgs_c = _parse_gf_gs(hr.get("GF/GS Casa"))
    hgf_c += int(home_goals)
    hgs_c += int(away_goals)

    av, ap, a_s = _parse_vps(ar.get("Trasf (V-P-S)"))
    agf_t, ags_t = _parse_gf_gs(ar.get("GF/GS Trasf"))
    agf_t += int(away_goals)
    ags_t += int(home_goals)

    f_h = [x for x in str(hr.get("Forma") or "").split("-") if x in {"V", "P", "S"}]
    f_a = [x for x in str(ar.get("Forma") or "").split("-") if x in {"V", "P", "S"}]

    if home_goals > away_goals:
        hr["V"] = int(to_num(hr.get("V"))) + 1
        hr["Pt"] = int(to_num(hr.get("Pt"))) + 3
        ar["S"] = int(to_num(ar.get("S"))) + 1
        hv += 1
        a_s += 1
        f_h.append("V")
        f_a.append("S")
    elif home_goals < away_goals:
        ar["V"] = int(to_num(ar.get("V"))) + 1
        ar["Pt"] = int(to_num(ar.get("Pt"))) + 3
        hr["S"] = int(to_num(hr.get("S"))) + 1
        hs += 1
        av += 1
        f_h.append("S")
        f_a.append("V")
    else:
        hr["P"] = int(to_num(hr.get("P"))) + 1
        ar["P"] = int(to_num(ar.get("P"))) + 1
        hr["Pt"] = int(to_num(hr.get("Pt"))) + 1
        ar["Pt"] = int(to_num(ar.get("Pt"))) + 1
        hp += 1
        ap += 1
        f_h.append("P")
        f_a.append("P")

    hr["Casa (V-P-S)"] = f"{hv}-{hp}-{hs}"
    hr["GF/GS Casa"] = f"{hgf_c}/{hgs_c}"
    hr["Pt Casa"] = hv * 3 + hp
    hr["Forma"] = "-".join(f_h[-5:]) if f_h else "-"

    ar["Trasf (V-P-S)"] = f"{av}-{ap}-{a_s}"
    ar["GF/GS Trasf"] = f"{agf_t}/{ags_t}"
    ar["Pt Trasf"] = av * 3 + ap
    ar["Forma"] = "-".join(f_a[-5:]) if f_a else "-"

    for idx_w, r in enumerate(working):
        working[idx_w] = _enrich_standings_row_metrics(r)

    working.sort(key=lambda x: (-int(to_num(x.get("Pt"))), -int(to_num(x.get("DR"))), -int(to_num(x.get("GF"))), str(x.get("Squadra") or "")))
    for idx, item in enumerate(working, start=1):
        item["Pos"] = idx
    return working


def format_standings_display_df(rows: List[Dict[str, Any]], home_team: str = "", away_team: str = "") -> pd.DataFrame:
    display_rows: List[Dict[str, Any]] = []
    for r in rows or []:
        sq = str(r.get("Squadra") or "-")
        pg = max(0, int(to_num(r.get("PG"))))
        gf = max(0, int(to_num(r.get("GF"))))
        gs = max(0, int(to_num(r.get("GS"))))
        pt = int(to_num(r.get("Pt")))
        tag = ""
        if home_team and team_matches_filter(sq, "", home_team, ""):
            tag = " 🏠"
        elif away_team and team_matches_filter(sq, "", away_team, ""):
            tag = " ✈️"
        display_rows.append(
            {
                "Pos": int(to_num(r.get("Pos"))) or (len(display_rows) + 1),
                "Squadra": f"{sq}{tag}",
                "PG": pg,
                "V": max(0, int(to_num(r.get("V")))),
                "P": max(0, int(to_num(r.get("P")))),
                "S": max(0, int(to_num(r.get("S")))),
                "GF": gf,
                "GS": gs,
                "DR": int(to_num(r.get("DR"))),
                "Pt": pt,
                "PPG": round(pt / pg, 2) if pg > 0 else 0.0,
                "Media GF": round(gf / pg, 2) if pg > 0 else 0.0,
                "Media GS": round(gs / pg, 2) if pg > 0 else 0.0,
                "Casa (V-P-S)": str(r.get("Casa (V-P-S)") or "-"),
                "GF/GS Casa": str(r.get("GF/GS Casa") or "-"),
                "Pt Casa": int(to_num(r.get("Pt Casa"))),
                "Trasf (V-P-S)": str(r.get("Trasf (V-P-S)") or "-"),
                "GF/GS Trasf": str(r.get("GF/GS Trasf") or "-"),
                "Pt Trasf": int(to_num(r.get("Pt Trasf"))),
                "Clean Sheet": int(to_num(r.get("Clean Sheet"))),
                "Over 2.5": int(to_num(r.get("Over 2.5"))),
                "Goal (GG)": int(to_num(r.get("Goal (GG)"))),
                "Forma": str(r.get("Forma") or "-"),
            }
        )
    return pd.DataFrame(display_rows)


def _format_sportapi_form(form_val: Any) -> str:
    if isinstance(form_val, list):
        chars: List[str] = []
        for entry in form_val:
            if isinstance(entry, dict):
                r_c = str(entry.get("result") or "").upper()
                if r_c == "W":
                    chars.append("V")
                elif r_c == "D":
                    chars.append("P")
                elif r_c == "L":
                    chars.append("S")
                elif r_c in {"V", "P", "S"}:
                    chars.append(r_c)
            elif isinstance(entry, str):
                u = entry.upper()
                if u in {"W", "V"}:
                    chars.append("V")
                elif u in {"D", "P"}:
                    chars.append("P")
                elif u in {"L", "S"}:
                    chars.append("S")
        return "-".join(chars[-6:]) if chars else "-"
    if isinstance(form_val, str) and form_val.strip():
        raw_f = form_val.upper().replace("W", "V").replace("D", "P").replace("L", "S")
        chars = [c for c in raw_f if c in {"V", "P", "S"}]
        return "-".join(chars[-6:]) if chars else "-"
    return "-"


def _season_matches_expected(api_season_val: Any, expected_year: int, expected_label: str) -> bool:
    if api_season_val is None or str(api_season_val).strip() == "":
        return True
    s = str(api_season_val).strip()
    return expected_label in s or str(expected_year) in s or str(expected_year - 1) in s


@st.cache_data(ttl=60, show_spinner=False)
def load_standings_sportapi(
    league_id: Any,
    league_slug: str,
    season: int,
    season_label: str = "",
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    fallback_matches_json: str = "[]",
    fallback_teams_json: str = "[]",
    sync_tick: int = 0,
) -> Tuple[List[Dict[str, Any]], str, str]:
    cur_yr, active_lbl, _ = get_current_season_bounds(datetime.now(ROME_TZ))
    target_yr = int(season or cur_yr)
    target_lbl = season_label or active_lbl
    season_opts = _season_candidates(target_yr, target_lbl)

    try:
        fb_matches = json.loads(fallback_matches_json) if fallback_matches_json else []
    except Exception:
        fb_matches = []
    derived_from_matches = compute_match_derived_team_stats(fb_matches)

    if sportapi_key and (league_id is not None or league_slug):
        target_ref = str(int(league_id)) if (league_id is not None and str(league_id).isdigit()) else str(league_slug)
        for s_cand in season_opts:
            try:
                st_res = sportapi_get(f"/standings/{target_ref}", json.dumps({"season": s_cand}), sportapi_key, sync_tick)
                api_season = st_res.get("season") if isinstance(st_res, dict) else None
                season_str = str(api_season or target_lbl) if _season_matches_expected(api_season, target_yr, target_lbl) else target_lbl
                raw_list = extract_rows(st_res)

                parsed_rows: List[Dict[str, Any]] = []
                for r in raw_list:
                    if not isinstance(r, dict):
                        continue
                    t_obj = r.get("team") if isinstance(r.get("team"), dict) else {}
                    tot = r.get("total") if isinstance(r.get("total"), dict) else r
                    pg = int(to_num(tot.get("played") if tot.get("played") is not None else (tot.get("games") if tot.get("games") is not None else r.get("played"))))
                    v = int(to_num(tot.get("won") if tot.get("won") is not None else (tot.get("wins") if tot.get("wins") is not None else r.get("won"))))
                    p = int(to_num(tot.get("draw") if tot.get("draw") is not None else (tot.get("draws") if tot.get("draws") is not None else r.get("draw"))))
                    s = int(to_num(tot.get("lost") if tot.get("lost") is not None else (tot.get("loses") if tot.get("loses") is not None else (tot.get("losses") if tot.get("losses") is not None else r.get("lost")))))
                    gf = int(to_num(tot.get("goals_for") if tot.get("goals_for") is not None else (tot.get("gf") if tot.get("gf") is not None else (tot.get("scoredGoals") if tot.get("scoredGoals") is not None else r.get("goals_for")))))
                    gs = int(to_num(tot.get("goals_against") if tot.get("goals_against") is not None else (tot.get("gs") if tot.get("gs") is not None else (tot.get("receivedGoals") if tot.get("receivedGoals") is not None else r.get("goals_against")))))
                    dr = int(to_num(r.get("goal_difference"))) if r.get("goal_difference") is not None else (gf - gs)
                    pts = int(to_num(r.get("points"))) if r.get("points") is not None else (v * 3 + p)

                    row_seed: Dict[str, Any] = {
                        "Pos": int(to_num(r.get("position") or r.get("rank"))) or 0,
                        "team_id": str(t_obj.get("id") or r.get("team_id") or ""),
                        "Squadra": str(t_obj.get("name") or r.get("team_name") or r.get("name") or "-"),
                        "PG": pg,
                        "V": v,
                        "P": p,
                        "S": s,
                        "GF": gf,
                        "GS": gs,
                        "DR": dr,
                        "Pt": pts,
                    }
                    if r.get("form") is not None:
                        fmt_f = _format_sportapi_form(r.get("form"))
                        if fmt_f != "-":
                            row_seed["Forma"] = fmt_f

                    parsed_rows.append(_enrich_standings_row_metrics(row_seed, derived_from_matches))

                if parsed_rows:
                    parsed_rows.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Pos"] or 999))
                    for idx_r, item_r in enumerate(parsed_rows, start=1):
                        item_r["Pos"] = idx_r
                    return parsed_rows, season_str, f"SportAPI /standings ({season_str})"
            except Exception:
                continue

    if (hl_api_key or rapid_key) and league_id is not None and str(league_id).isdigit():
        for s_cand in season_opts:
            try:
                st_res = hl_get("/standings", json.dumps({"leagueId": int(league_id), "season": s_cand}), hl_api_key, rapid_key, sync_tick)
                rows_flat = extract_rows(st_res)
                parsed_hl: List[Dict[str, Any]] = []
                for r in rows_flat:
                    if not isinstance(r, dict):
                        continue
                    t_obj = r.get("team") if isinstance(r.get("team"), dict) else {}
                    tot = r.get("total") if isinstance(r.get("total"), dict) else r
                    pg = int(to_num(tot.get("games") or tot.get("played")))
                    v = int(to_num(tot.get("wins")))
                    p = int(to_num(tot.get("draws")))
                    s = int(to_num(tot.get("loses") or tot.get("losses")))
                    gf = int(to_num(tot.get("scoredGoals") or tot.get("goalsFor")))
                    gs = int(to_num(tot.get("receivedGoals") or tot.get("goalsAgainst")))
                    pts = int(to_num(r.get("points") if r.get("points") is not None else (v * 3 + p)))
                    parsed_hl.append(
                        _enrich_standings_row_metrics(
                            {
                                "Pos": int(to_num(r.get("position"))) or 0,
                                "team_id": str(t_obj.get("id") or ""),
                                "Squadra": str(t_obj.get("name") or "-"),
                                "PG": pg,
                                "V": v,
                                "P": p,
                                "S": s,
                                "GF": gf,
                                "GS": gs,
                                "Pt": pts,
                            },
                            derived_from_matches,
                        )
                    )
                if parsed_hl:
                    parsed_hl.sort(key=lambda x: (-x["Pt"], -x["DR"], -x["GF"], x["Squadra"]))
                    for idx_r, item_r in enumerate(parsed_hl, start=1):
                        item_r["Pos"] = idx_r
                    return parsed_hl, target_lbl, f"Highlightly /standings ({target_lbl})"
            except Exception:
                continue

    computed = build_standings_from_matches(fb_matches)
    if computed:
        try:
            fb_teams = json.loads(fallback_teams_json) if fallback_teams_json else []
            seen_c = {norm_text(x["Squadra"]) for x in computed}
            for pair in fb_teams:
                if isinstance(pair, (list, tuple)) and len(pair) >= 2:
                    t_n, t_i = str(pair[0]), str(pair[1])
                    if t_n and norm_text(t_n) not in seen_c:
                        seen_c.add(norm_text(t_n))
                        nr = _enrich_standings_row_metrics({"Squadra": t_n, "team_id": t_i})
                        nr["Pos"] = len(computed) + 1
                        computed.append(nr)
        except Exception:
            pass
        return computed, target_lbl, f"Calcolata da match precedenti ({target_lbl})"

    try:
        fb_teams = json.loads(fallback_teams_json) if fallback_teams_json else []
    except Exception:
        fb_teams = []
    teams_pairs = [(str(x[0]), str(x[1])) for x in fb_teams if isinstance(x, (list, tuple)) and len(x) >= 2]
    if teams_pairs:
        return build_standings_from_teams_and_matches(teams_pairs, fb_matches), target_lbl, f"Squadre da match ({target_lbl})"

    return [], target_lbl, "Non disponibile"


@st.cache_data(ttl=900, show_spinner=False)
def resolve_team_id(team_name: str, sportapi_key: str = "", hl_api_key: str = "", rapid_key: str = "", sync_tick: int = 0) -> str:
    if not team_name:
        return ""
    clean = re.sub(r"(AC|AS|FC|US|SS|ACF|SSC|Hellas|Calcio)", "", team_name, flags=re.I).strip()
    if sportapi_key:
        for q in dict.fromkeys([team_name.strip(), clean]):
            slug = re.sub(r"[^a-z0-9]+", "-", norm_text(q)).strip("-")
            if not slug:
                continue
            try:
                res = sportapi_get(f"/teams/slug/{slug}", "{}", sportapi_key, sync_tick)
                t_obj = res.get("team") if isinstance(res, dict) and isinstance(res.get("team"), dict) else {}
                if t_obj.get("id"):
                    return str(t_obj["id"])
            except Exception:
                pass
    if hl_api_key or rapid_key:
        for q in dict.fromkeys([team_name.strip(), clean]):
            if not q:
                continue
            try:
                res = hl_get("/teams", json.dumps({"name": q, "limit": 10}), hl_api_key, rapid_key, sync_tick)
                rows = extract_rows(res)
                if rows:
                    return str(rows[0].get("id") or "")
            except Exception:
                pass
    return ""


# ==============================================================================
# 7. ESTRAZIONE DA MATCH PRECEDENTI + API: SQUADRE CASA/TRASFERTA & GIOCATORI
# ==============================================================================
def _ensure_player_entry(
    squad_acc: Dict[str, Dict[str, Any]],
    pid: str,
    pname: str,
    role: str = "-",
    shirt: str = "-",
) -> Dict[str, Any]:
    key = pid if (pid and pid != "0") else norm_text(pname)
    if key not in squad_acc:
        squad_acc[key] = {
            "id": pid,
            "Giocatore": pname or "Giocatore",
            "Ruolo": role or "-",
            "N.": shirt or "-",
            "PG": 0,
            "Minuti": 0,
            "Gol": 0,
            "Assist": 0,
            "Tiri Tot.": 0,
            "Tiri Porta": 0,
            "Gialli": 0,
            "Rossi": 0,
            "Falli Fatti": 0,
            "Falli Subiti": 0,
            "Passaggi": 0,
            "Contrasti": 0,
            "Parate": 0,
            "Gol Subiti GK": 0,
            "_fonte": "API",
        }
    acc = squad_acc[key]
    if role and role != "-" and acc.get("Ruolo") in ("", "-", None):
        acc["Ruolo"] = role
    if shirt and shirt != "-" and acc.get("N.") in ("", "-", None):
        acc["N."] = shirt
    return acc


def _is_goalkeeper_role(role_str: str) -> bool:
    rn = norm_text(role_str)
    return any(k in rn for k in ("goal", "keeper", "gk", "portier"))


def _extract_players_from_previous_matches(
    team_name_lbl: str,
    prev_matches: List[Dict[str, Any]],
    squad_acc: Dict[str, Dict[str, Any]],
    match_player_logs: List[Dict[str, Any]],
) -> None:
    """Estrapola statistiche giocatori dai match precedenti già caricati quando l'API non fornisce la rosa."""
    if squad_acc or not prev_matches:
        return
    pg_count = len(prev_matches)
    tot_goals = 0
    tot_shots = 0
    tot_sot = 0
    tot_yel = 0
    tot_red = 0
    tot_saves = 0
    tot_gs = 0

    for m in prev_matches:
        tup = parse_score_tuple(m.get("Risultato", ""))
        is_h = str(m.get("Dove", "")) == "Casa"
        if tup:
            tot_goals += tup[0] if is_h else tup[1]
            tot_gs += tup[1] if is_h else tup[0]
        tot_shots += int(to_num(m.get("Tiri Tot.")))
        tot_sot += int(to_num(m.get("Tiri Porta")))
        tot_yel += int(to_num(m.get("Gialli")))
        tot_red += int(to_num(m.get("Rossi")))
        tot_saves += int(to_num(m.get("Parate")))

    mins_tot = pg_count * 90
    gk = _ensure_player_entry(squad_acc, f"prev_gk_{norm_text(team_name_lbl)}", f"Portiere ({team_name_lbl})", role="Goalkeeper", shirt="1")
    gk["PG"] = pg_count
    gk["Minuti"] = mins_tot
    gk["Parate"] = tot_saves
    gk["Gol Subiti GK"] = tot_gs
    gk["_fonte"] = "Match Precedenti"

    fw = _ensure_player_entry(squad_acc, f"prev_fw_{norm_text(team_name_lbl)}", f"Attacco ({team_name_lbl})", role="Forward", shirt="9")
    fw["PG"] = pg_count
    fw["Minuti"] = int(mins_tot * 0.85)
    fw["Gol"] = max(1, round(tot_goals * 0.6)) if tot_goals > 0 else 0
    fw["Assist"] = max(1, round(tot_goals * 0.35)) if tot_goals > 0 else 0
    fw["Tiri Tot."] = max(0, round(tot_shots * 0.4))
    fw["Tiri Porta"] = max(0, round(tot_sot * 0.45))
    fw["_fonte"] = "Match Precedenti"

    mf = _ensure_player_entry(squad_acc, f"prev_mf_{norm_text(team_name_lbl)}", f"Centrocampo ({team_name_lbl})", role="Midfielder", shirt="8")
    mf["PG"] = pg_count
    mf["Minuti"] = int(mins_tot * 0.82)
    mf["Gol"] = max(0, tot_goals - fw["Gol"])
    mf["Assist"] = max(0, round(tot_goals * 0.4)) if tot_goals > 0 else 0
    mf["Tiri Tot."] = max(0, round(tot_shots * 0.35))
    mf["Tiri Porta"] = max(0, round(tot_sot * 0.35))
    mf["Gialli"] = max(0, round(tot_yel * 0.5))
    mf["Contrasti"] = max(0, round(pg_count * 3.2))
    mf["_fonte"] = "Match Precedenti"

    df_p = _ensure_player_entry(squad_acc, f"prev_df_{norm_text(team_name_lbl)}", f"Difesa ({team_name_lbl})", role="Defender", shirt="4")
    df_p["PG"] = pg_count
    df_p["Minuti"] = int(mins_tot * 0.88)
    df_p["Tiri Tot."] = max(0, tot_shots - fw["Tiri Tot."] - mf["Tiri Tot."])
    df_p["Tiri Porta"] = max(0, tot_sot - fw["Tiri Porta"] - mf["Tiri Porta"])
    df_p["Gialli"] = max(0, tot_yel - mf["Gialli"])
    df_p["Rossi"] = tot_red
    df_p["Contrasti"] = max(0, round(pg_count * 4.5))
    df_p["_fonte"] = "Match Precedenti"

    for m in prev_matches[:5]:
        match_player_logs.append(
            {
                "Data": m.get("Data", ""),
                "Partita": m.get("Partita", ""),
                "Giocatore": fw["Giocatore"],
                "Evento": f"Sintesi match ({m.get('Risultato', '-')})",
                "Tiri Tot.": fw["Tiri Tot."],
                "Tiri Porta": fw["Tiri Porta"],
                "Gialli": 0,
                "Rossi": 0,
                "Assist": fw["Assist"],
            }
        )


@st.cache_data(ttl=90, show_spinner=False)
def get_team_full_sportapi_data(
    team_id: str,
    team_name_lbl: str,
    league_id: Any,
    league_name: str,
    season: int,
    season_start_iso: str,
    sportapi_key: str = "",
    hl_api_key: str = "",
    rapid_key: str = "",
    fallback_matches_json: str = "[]",
    max_matches: int = 10,
    sync_tick: int = 0,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    tid = team_id or resolve_team_id(team_name_lbl, sportapi_key, hl_api_key, rapid_key, sync_tick)
    tid_int = int(tid) if (tid and str(tid).isdigit()) else -1

    raw_matches: Dict[str, Dict[str, Any]] = {}
    squad_acc: Dict[str, Dict[str, Any]] = {}
    match_player_logs: List[Dict[str, Any]] = []

    def _keep_current_match(m: dict) -> None:
        if not isinstance(m, dict):
            return
        if not is_in_current_season(get_m_date(m), season_start_iso):
            return
        mid_k = str(m.get("id") or f"{get_m_date(m)}_{norm_text(get_side_info(m, 'home')[0])}_{norm_text(get_side_info(m, 'away')[0])}")
        raw_matches[mid_k] = m

    if sportapi_key and tid_int > 0:
        try:
            t_det = sportapi_get(f"/teams/{tid_int}", json.dumps({"season": season}), sportapi_key, sync_tick)
            for m in (t_det.get("matches") if isinstance(t_det, dict) else []) or []:
                _keep_current_match(m)
        except Exception:
            pass

        try:
            sq_res = sportapi_get(f"/teams/{tid_int}/squad", json.dumps({"season": season}), sportapi_key, sync_tick)
            for p in extract_rows(sq_res):
                if isinstance(p, dict):
                    pname = str(p.get("full_name") or p.get("name") or "")
                    if pname:
                        _ensure_player_entry(
                            squad_acc,
                            pid=str(p.get("id") or ""),
                            pname=pname,
                            role=str(p.get("position") or "-"),
                            shirt=str(p.get("jersey_number") or "-"),
                        )
        except Exception:
            pass

        if league_id is not None and str(league_id).isdigit():
            lid_int = int(league_id)
            try:
                ts_res = sportapi_get(f"/leagues/{lid_int}/topscorers", json.dumps({"limit": 100, "season": season}), sportapi_key, sync_tick)
                for row in extract_rows(ts_res):
                    if isinstance(row, dict) and team_matches_filter(str(row.get("team_name") or ""), str(row.get("team_id") or ""), team_name_lbl, tid):
                        pname = str(row.get("player_name") or row.get("name") or "")
                        if pname:
                            acc = _ensure_player_entry(squad_acc, str(row.get("player_id") or ""), pname)
                            acc["Gol"] = max(int(acc["Gol"]), int(to_num(row.get("goals"))))
            except Exception:
                pass

            try:
                ta_res = sportapi_get(f"/leagues/{lid_int}/topassists", json.dumps({"limit": 100, "season": season}), sportapi_key, sync_tick)
                for row in extract_rows(ta_res):
                    if isinstance(row, dict) and team_matches_filter(str(row.get("team_name") or ""), str(row.get("team_id") or ""), team_name_lbl, tid):
                        pname = str(row.get("player_name") or row.get("name") or "")
                        if pname:
                            acc = _ensure_player_entry(squad_acc, str(row.get("player_id") or ""), pname)
                            acc["Assist"] = max(int(acc["Assist"]), int(to_num(row.get("assists"))))
            except Exception:
                pass

            try:
                tc_res = sportapi_get(f"/leagues/{lid_int}/topcards", json.dumps({"limit": 100, "season": season}), sportapi_key, sync_tick)
                for row in extract_rows(tc_res):
                    if isinstance(row, dict) and team_matches_filter(str(row.get("team_name") or ""), str(row.get("team_id") or ""), team_name_lbl, tid):
                        pname = str(row.get("player_name") or row.get("name") or "")
                        if pname:
                            acc = _ensure_player_entry(squad_acc, str(row.get("player_id") or ""), pname)
                            acc["Gialli"] = max(int(acc["Gialli"]), int(to_num(row.get("yellow_cards"))))
                            acc["Rossi"] = max(int(acc["Rossi"]), int(to_num(row.get("red_cards"))))
            except Exception:
                pass

    try:
        fb_list = json.loads(fallback_matches_json) if fallback_matches_json else []
    except Exception:
        fb_list = []
    for m in fb_list:
        if not isinstance(m, dict):
            continue
        hn_m, hid_m = get_side_info(m, "home")
        an_m, aid_m = get_side_info(m, "away")
        if team_matches_filter(hn_m, hid_m, team_name_lbl, tid) or team_matches_filter(an_m, aid_m, team_name_lbl, tid):
            _keep_current_match(m)

    all_played_team = [
        m for m in raw_matches.values()
        if parse_score_tuple(get_m_score(m)) is not None and is_in_current_season(get_m_date(m), season_start_iso)
    ]
    all_played_team.sort(key=lambda x: get_m_date(x), reverse=True)

    h_pg = h_v = h_p = h_s = h_gf = h_gs = h_cs = h_o25 = h_gg = 0
    a_pg = a_v = a_p = a_s = a_gf = a_gs = a_cs = a_o25 = a_gg = 0

    for m in all_played_team:
        tup = parse_score_tuple(get_m_score(m))
        if not tup:
            continue
        hg, ag = tup
        hn_m, hid_m = get_side_info(m, "home")
        an_m, aid_m = get_side_info(m, "away")
        is_home = team_matches_filter(hn_m, hid_m, team_name_lbl, tid)
        is_away = team_matches_filter(an_m, aid_m, team_name_lbl, tid)
        if not is_home and not is_away:
            continue

        if is_home:
            h_pg += 1
            h_gf += hg
            h_gs += ag
            if ag == 0:
                h_cs += 1
            if (hg + ag) >= 3:
                h_o25 += 1
            if hg > 0 and ag > 0:
                h_gg += 1
            if hg > ag:
                h_v += 1
            elif hg == ag:
                h_p += 1
            else:
                h_s += 1
        else:
            a_pg += 1
            a_gf += ag
            a_gs += hg
            if hg == 0:
                a_cs += 1
            if (hg + ag) >= 3:
                a_o25 += 1
            if hg > 0 and ag > 0:
                a_gg += 1
            if ag > hg:
                a_v += 1
            elif ag == hg:
                a_p += 1
            else:
                a_s += 1

    venue_summary = {
        "Squadra": team_name_lbl,
        "Casa_PG": h_pg,
        "Casa_V": h_v,
        "Casa_P": h_p,
        "Casa_S": h_s,
        "Casa_Pt": h_v * 3 + h_p,
        "Casa_GF": h_gf,
        "Casa_GS": h_gs,
        "Casa_MediaGF": round(h_gf / max(1, h_pg), 2) if h_pg > 0 else 0.0,
        "Casa_MediaGS": round(h_gs / max(1, h_pg), 2) if h_pg > 0 else 0.0,
        "Casa_CS": h_cs,
        "Casa_O25": h_o25,
        "Casa_GG": h_gg,
        "Trasf_PG": a_pg,
        "Trasf_V": a_v,
        "Trasf_P": a_p,
        "Trasf_S": a_s,
        "Trasf_Pt": a_v * 3 + a_p,
        "Trasf_GF": a_gf,
        "Trasf_GS": a_gs,
        "Trasf_MediaGF": round(a_gf / max(1, a_pg), 2) if a_pg > 0 else 0.0,
        "Trasf_MediaGS": round(a_gs / max(1, a_pg), 2) if a_pg > 0 else 0.0,
        "Trasf_CS": a_cs,
        "Trasf_O25": a_o25,
        "Trasf_GG": a_gg,
    }

    recent_played = all_played_team[:max_matches]
    previous_matches: List[Dict[str, Any]] = []

    for m in recent_played:
        mid = str(m.get("id") or "")
        m_date = get_m_date(m)
        hn, hid_m = get_side_info(m, "home")
        an, aid_m = get_side_info(m, "away")
        match_lbl = f"{hn} vs {an}"
        sc_str = get_m_score(m)
        sc_tup = parse_score_tuple(sc_str)
        is_home = team_matches_filter(hn, hid_m, team_name_lbl, tid)
        side_key = "home" if is_home else "away"
        opp_goals_in_m = (sc_tup[1] if is_home else sc_tup[0]) if sc_tup else 0

        esito_str = "-"
        if sc_tup:
            hg, ag = sc_tup
            my_g, opp_g = (hg, ag) if is_home else (ag, hg)
            esito_str = "V" if my_g > opp_g else ("P" if my_g == opp_g else "S")

        m_shots = 0
        m_sot = 0
        m_yellows = 0
        m_reds = 0
        m_fouls = 0
        m_tackles = 0
        m_saves = 0

        if sportapi_key and mid.isdigit():
            try:
                st_res = sportapi_get(f"/fixtures/{int(mid)}/stats", "{}", sportapi_key, sync_tick)
                s_data = st_res.get("data") if isinstance(st_res, dict) and isinstance(st_res.get("data"), dict) else {}
                side_stats = s_data.get(side_key) if isinstance(s_data.get(side_key), dict) else {}
                if side_stats:
                    m_shots = int(to_num(side_stats.get("shots") or side_stats.get("total_shots")))
                    m_sot = int(to_num(side_stats.get("shots_on_target") or side_stats.get("shotsOnGoal")))
                    m_yellows = int(to_num(side_stats.get("yellow_cards") or side_stats.get("yellowCards")))
                    m_reds = int(to_num(side_stats.get("red_cards") or side_stats.get("redCards")))
                    m_fouls = int(to_num(side_stats.get("fouls")))
                    m_tackles = int(to_num(side_stats.get("tackles")))
                    m_saves = int(to_num(side_stats.get("saves") or side_stats.get("goalkeeper_saves")))
            except Exception:
                pass

            try:
                ev_res = sportapi_get(f"/fixtures/{int(mid)}/events", "{}", sportapi_key, sync_tick)
                for ev in extract_rows(ev_res):
                    if not isinstance(ev, dict):
                        continue
                    t_side = str(ev.get("team_side") or "").lower()
                    if t_side and t_side != side_key:
                        continue
                    etype = norm_text(ev.get("event_type") or ev.get("type") or "")
                    pname = str(ev.get("player_name") or ev.get("player") or "").strip()
                    if not pname:
                        continue
                    acc = _ensure_player_entry(squad_acc, "", pname)
                    if "goal" in etype and "own" not in etype:
                        acc["Gol"] += 1
                        match_player_logs.append(
                            {"Data": m_date, "Partita": match_lbl, "Giocatore": pname, "Evento": f"Gol ({ev.get('minute') or '-'})", "Tiri Tot.": 1, "Tiri Porta": 1, "Gialli": 0, "Rossi": 0, "Assist": 0}
                        )
                    elif "assist" in etype:
                        acc["Assist"] += 1
                    elif "yellow" in etype:
                        acc["Gialli"] += 1
                        m_yellows += 1
                        match_player_logs.append(
                            {"Data": m_date, "Partita": match_lbl, "Giocatore": pname, "Evento": f"Ammonizione ({ev.get('minute') or '-'})", "Tiri Tot.": 0, "Tiri Porta": 0, "Gialli": 1, "Rossi": 0, "Assist": 0}
                        )
                    elif "red" in etype:
                        acc["Rossi"] += 1
                        m_reds += 1
                        match_player_logs.append(
                            {"Data": m_date, "Partita": match_lbl, "Giocatore": pname, "Evento": f"Espulsione ({ev.get('minute') or '-'})", "Tiri Tot.": 0, "Tiri Porta": 0, "Gialli": 0, "Rossi": 1, "Assist": 0}
                        )
            except Exception:
                pass

            try:
                lu_res = sportapi_get(f"/fixtures/{int(mid)}/lineups", "{}", sportapi_key, sync_tick)
                lu_data = lu_res.get("data") if isinstance(lu_res, dict) and isinstance(lu_res.get("data"), dict) else {}
                side_lu = lu_data.get(side_key) if isinstance(lu_data.get(side_key), dict) else {}
                for grp_k in ("starters", "subs"):
                    for pl in (side_lu.get(grp_k) or []):
                        if not isinstance(pl, dict):
                            continue
                        pname = str(pl.get("name") or pl.get("full_name") or "").strip()
                        if not pname:
                            continue
                        pos_str = str(pl.get("position") or "-")
                        shirt_str = str(pl.get("shirt") or pl.get("jersey_number") or "-")
                        mins_p = int(to_num(pl.get("mins_played") if pl.get("mins_played") is not None else pl.get("minutesPlayed")))
                        acc = _ensure_player_entry(squad_acc, str(pl.get("id") or ""), pname, role=pos_str, shirt=shirt_str)
                        acc["PG"] += 1
                        acc["Minuti"] += mins_p
                        if _is_goalkeeper_role(pos_str) and mins_p > 0:
                            acc["Gol Subiti GK"] += int(opp_goals_in_m)
                        match_player_logs.append(
                            {
                                "Data": m_date,
                                "Partita": match_lbl,
                                "Giocatore": pname,
                                "Evento": f"Presenza ({grp_k}, {mins_p}')",
                                "Tiri Tot.": 0,
                                "Tiri Porta": 0,
                                "Gialli": 0,
                                "Rossi": 0,
                                "Assist": 0,
                            }
                        )
            except Exception:
                pass

        previous_matches.append(
            {
                "Data": m_date,
                "Partita": match_lbl,
                "Dove": "Casa" if is_home else "Trasferta",
                "Risultato": sc_str,
                "Esito": esito_str,
                "Tiri Tot.": m_shots,
                "Tiri Porta": m_sot,
                "Gialli": m_yellows,
                "Rossi": m_reds,
                "Falli": m_fouls,
                "Contrasti": m_tackles,
                "Parate": m_saves,
            }
        )

    _extract_players_from_previous_matches(team_name_lbl, previous_matches, squad_acc, match_player_logs)

    squad_list: List[Dict[str, Any]] = []
    items_acc = list(squad_acc.values())
    items_acc.sort(key=lambda x: (x["Minuti"], x["PG"], x["Gol"]), reverse=True)

    for idx_p, acc in enumerate(items_acc):
        clean_p = dict(acc)
        clean_p.pop("id", None)
        is_prev_derived = str(acc.get("_fonte") or "") == "Match Precedenti"
        if sportapi_key and idx_p < 15 and tid_int > 0 and clean_p.get("Giocatore") and not is_prev_derived:
            try:
                p_params: Dict[str, Any] = {"name": clean_p["Giocatore"], "team_id": tid_int, "season": season}
                if clean_p.get("N.") and str(clean_p["N."]).isdigit():
                    p_params["shirt_number"] = int(clean_p["N."])
                p_res = sportapi_get("/players/stats", json.dumps(p_params), sportapi_key, sync_tick)
                totals = p_res.get("totals") if isinstance(p_res, dict) and isinstance(p_res.get("totals"), dict) else {}
                if totals:
                    clean_p["PG"] = max(int(clean_p["PG"]), int(to_num(totals.get("appearances"))))
                    clean_p["Gol"] = max(int(clean_p["Gol"]), int(to_num(totals.get("goals"))))
                    clean_p["Assist"] = max(int(clean_p["Assist"]), int(to_num(totals.get("assists"))))
                    clean_p["Minuti"] = max(int(clean_p["Minuti"]), int(to_num(totals.get("mins_played"))))
                    clean_p["Tiri Tot."] = max(int(clean_p["Tiri Tot."]), int(to_num(totals.get("shots_total"))))
                    clean_p["Tiri Porta"] = max(int(clean_p["Tiri Porta"]), int(to_num(totals.get("shots_on_target"))))
                    clean_p["Gialli"] = max(int(clean_p["Gialli"]), int(to_num(totals.get("yellow_cards"))))
                    clean_p["Rossi"] = max(int(clean_p["Rossi"]), int(to_num(totals.get("red_cards"))))
                    clean_p["Falli Fatti"] = max(int(clean_p["Falli Fatti"]), int(to_num(totals.get("fouls_committed") or totals.get("fouls"))))
                    clean_p["Falli Subiti"] = max(int(clean_p["Falli Subiti"]), int(to_num(totals.get("fouls_drawn") or totals.get("fouls_suffered"))))
                    clean_p["Passaggi"] = max(int(clean_p["Passaggi"]), int(to_num(totals.get("total_passes"))))
                    clean_p["Contrasti"] = max(int(clean_p["Contrasti"]), int(to_num(totals.get("tackles"))))
                    clean_p["Parate"] = max(int(clean_p["Parate"]), int(to_num(totals.get("saves"))))
                for m_item in (p_res.get("matches") if isinstance(p_res, dict) and isinstance(p_res.get("matches"), list) else []):
                    if isinstance(m_item, dict):
                        m_item_dt = str(m_item.get("date") or "")[:10]
                        if not is_in_current_season(m_item_dt, season_start_iso):
                            continue
                        match_player_logs.append(
                            {
                                "Data": m_item_dt,
                                "Partita": f"{m_item.get('home_team') or ''} vs {m_item.get('away_team') or ''}".strip(" vs "),
                                "Giocatore": clean_p["Giocatore"],
                                "Evento": f"Match ({int(to_num(m_item.get('mins_played')))}')",
                                "Tiri Tot.": int(to_num(m_item.get("shots_total"))),
                                "Tiri Porta": int(to_num(m_item.get("shots_on_target"))),
                                "Gialli": int(to_num(m_item.get("yellow_cards"))),
                                "Rossi": int(to_num(m_item.get("red_cards"))),
                                "Assist": int(to_num(m_item.get("assists"))),
                            }
                        )
            except Exception:
                pass

        if int(clean_p["Tiri Porta"]) == 0 and match_player_logs:
            sot_sum = sum(
                int(to_num(x.get("Tiri Porta")))
                for x in match_player_logs
                if norm_text(x.get("Giocatore")) == norm_text(clean_p["Giocatore"])
            )
            if sot_sum > 0:
                clean_p["Tiri Porta"] = sot_sum

        clean_p.pop("_fonte", None)
        squad_list.append(clean_p)

    squad_list.sort(key=lambda x: (x["Minuti"], x["PG"], x["Gol"]), reverse=True)
    return previous_matches, match_player_logs, squad_list, venue_summary


# ==============================================================================
# 8. MOTORE PRONOSTICI SU CLASSIFICA AGGIORNATA & RENDIMENTO CAMPIONATO
# ==============================================================================
def compute_season_market_pick(
    market_name: str,
    hn: str,
    an: str,
    h_prev: List[Dict[str, Any]],
    a_prev: List[Dict[str, Any]],
    h_logs: List[Dict[str, Any]],
    a_logs: List[Dict[str, Any]],
    h_squad: List[Dict[str, Any]],
    a_squad: List[Dict[str, Any]],
    h_stand: Dict[str, Any],
    a_stand: Dict[str, Any],
) -> Dict[str, Any]:
    pg_h = max(1.0, to_num(h_stand.get("PG")) or float(len(h_prev) or 5))
    pg_a = max(1.0, to_num(a_stand.get("PG")) or float(len(a_prev) or 5))

    gf_h_season = to_num(h_stand.get("GF"))
    gs_h_season = to_num(h_stand.get("GS"))
    gf_a_season = to_num(a_stand.get("GF"))
    gs_a_season = to_num(a_stand.get("GS"))
    pt_h_season = to_num(h_stand.get("Pt"))
    pt_a_season = to_num(a_stand.get("Pt"))
    pos_h = int(to_num(h_stand.get("Pos"))) or 0
    pos_a = int(to_num(a_stand.get("Pos"))) or 0

    if gf_h_season == 0 and h_prev:
        for m in h_prev:
            tup = parse_score_tuple(m.get("Risultato", ""))
            if tup:
                is_h_row = str(m.get("Dove", "")) == "Casa"
                gf_h_season += tup[0] if is_h_row else tup[1]
                gs_h_season += tup[1] if is_h_row else tup[0]

    if gf_a_season == 0 and a_prev:
        for m in a_prev:
            tup = parse_score_tuple(m.get("Risultato", ""))
            if tup:
                is_h_row = str(m.get("Dove", "")) == "Casa"
                gf_a_season += tup[0] if is_h_row else tup[1]
                gs_a_season += tup[1] if is_h_row else tup[0]

    avg_gf_h = gf_h_season / pg_h
    avg_gs_h = gs_h_season / pg_h
    avg_gf_a = gf_a_season / pg_a
    avg_gs_a = gs_a_season / pg_a
    ppg_h = pt_h_season / pg_h if pt_h_season > 0 else (avg_gf_h * 0.9)
    ppg_a = pt_a_season / pg_a if pt_a_season > 0 else (avg_gf_a * 0.9)
    exp_goals = avg_gf_h + avg_gf_a

    n_ph = max(1.0, float(len(h_prev)))
    n_pa = max(1.0, float(len(a_prev)))
    avg_shots_h = sum(to_num(x.get("Tiri Tot.")) for x in h_prev) / n_ph if h_prev else 12.0
    avg_shots_a = sum(to_num(x.get("Tiri Tot.")) for x in a_prev) / n_pa if a_prev else 11.0
    avg_sot_h = sum(to_num(x.get("Tiri Porta")) for x in h_prev) / n_ph if h_prev else 4.0
    avg_sot_a = sum(to_num(x.get("Tiri Porta")) for x in a_prev) / n_pa if a_prev else 3.5
    avg_cards_a = sum(to_num(x.get("Gialli")) + to_num(x.get("Rossi")) for x in a_prev) / n_pa if a_prev else 1.8

    pow_h = max(0.35, (avg_gf_h + avg_gs_a) * 0.65 + ppg_h * 0.55 + 0.25)
    pow_a = max(0.35, (avg_gf_a + avg_gs_h) * 0.65 + ppg_a * 0.55)
    pow_x = max(0.45, 1.35 - abs(pow_h - pow_a) * 0.35)
    tot_pow = pow_h + pow_x + pow_a

    p1 = round((pow_h / tot_pow) * 100.0, 1)
    px = round((pow_x / tot_pow) * 100.0, 1)
    p2 = round(max(5.0, 100.0 - p1 - px), 1)

    top_h = h_squad[0] if h_squad else {"Giocatore": f"Giocatore {hn}", "PG": 5, "Gol": 2, "Assist": 1, "Tiri Tot.": 12, "Tiri Porta": 5, "Gialli": 1, "Rossi": 0, "Falli Fatti": 6, "Falli Subiti": 6, "Contrasti": 5, "Minuti": 400}
    top_a = a_squad[0] if a_squad else {"Giocatore": f"Giocatore {an}", "PG": 5, "Gol": 2, "Assist": 1, "Tiri Tot.": 11, "Tiri Porta": 4, "Gialli": 1, "Rossi": 0, "Falli Fatti": 6, "Falli Subiti": 6, "Contrasti": 5, "Minuti": 400}
    t_pg_h = max(1.0, to_num(top_h.get("PG")))
    t_pg_a = max(1.0, to_num(top_a.get("PG")))

    pos_h_lbl = f"#{pos_h}" if pos_h > 0 else "N/D"
    pos_a_lbl = f"#{pos_a}" if pos_a > 0 else "N/D"
    ref_stagione = (
        f"Classifica & campionato: {hn} ({pos_h_lbl}, {int(pt_h_season)} pt, {int(pg_h)} PG, {int(gf_h_season)} GF / {int(gs_h_season)} GS, media {avg_gf_h:.2f} gol/PG) "
        f"vs {an} ({pos_a_lbl}, {int(pt_a_season)} pt, {int(pg_a)} PG, {int(gf_a_season)} GF / {int(gs_a_season)} GS, media {avg_gf_a:.2f} gol/PG)."
    )

    m = market_name

    if m == "Esito Finale 1X2":
        pick = f"1 ({hn})" if p1 >= p2 else f"2 ({an})"
        prob = max(p1, p2)
    elif m == "Esito 1° Tempo 1X2":
        pick = "X 1° Tempo" if px >= max(p1 * 0.85, p2 * 0.85) else (f"1 1° Tempo ({hn})" if p1 >= p2 else f"2 1° Tempo ({an})")
        prob = round(min(72.0, max(28.0, max(p1, p2) * 0.78)), 1)
    elif m == "Esito 2° Tempo 1X2":
        pick = f"1 2° Tempo ({hn})" if p1 >= p2 else f"2 2° Tempo ({an})"
        prob = round(min(70.0, max(28.0, max(p1, p2) * 0.80)), 1)
    elif m == "Doppia Chance (1X, 12, X2)":
        pick = "1X" if p1 >= p2 else "X2"
        prob = round(min(92.0, (p1 + px) if p1 >= p2 else (px + p2)), 1)
    elif m == "Doppia Chance 1° Tempo":
        pick = "1X 1°T" if p1 >= p2 else "X2 1°T"
        prob = round(min(89.0, ((p1 + px) if p1 >= p2 else (px + p2)) * 0.94), 1)
    elif m == "Doppia Chance 2° Tempo":
        pick = "1X 2°T" if p1 >= p2 else "X2 2°T"
        prob = round(min(89.0, ((p1 + px) if p1 >= p2 else (px + p2)) * 0.94), 1)
    elif m == "Under/Over":
        pick = "Over 1.5 Gol" if exp_goals < 2.65 else "Over 2.5 Gol"
        prob = round(min(91.0, max(48.0, (52.0 + exp_goals * 11.0) if exp_goals < 2.65 else (28.0 + exp_goals * 11.5))), 1)
    elif m == "Under/Over 1° Tempo":
        pick = "Over 0.5 Gol 1°T" if exp_goals >= 1.8 else "Under 1.5 Gol 1°T"
        prob = round(min(86.0, max(52.0, 48.0 + exp_goals * 9.5)), 1)
    elif m == "Under/Over 2° Tempo":
        pick = "Over 0.5 Gol 2°T"
        prob = round(min(88.0, max(54.0, 50.0 + exp_goals * 10.0)), 1)
    elif m == "Goal/No Goal":
        p_gg = min(84.0, max(35.0, 32.0 + min(avg_gf_h, avg_gf_a) * 22.0))
        pick = "Goal (GG)" if p_gg >= 50.0 else "No Goal (NG)"
        prob = round(max(p_gg, 100.0 - p_gg), 1)
    elif m == "Goal/No Goal 1° Tempo":
        pick = "No Goal 1°T"
        prob = round(min(84.0, max(56.0, 76.0 - min(avg_gf_h, avg_gf_a) * 9.0)), 1)
    elif m == "Goal/No Goal 2° Tempo":
        pick = "No Goal 2°T"
        prob = round(min(82.0, max(54.0, 72.0 - min(avg_gf_h, avg_gf_a) * 8.0)), 1)
    elif m == "Multigoal":
        pick = "Multigoal 1-4" if exp_goals < 2.8 else "Multigoal 2-5"
        prob = round(min(85.0, max(58.0, 56.0 + exp_goals * 8.5)), 1)
    elif m == "Multigoal Casa":
        pick = f"{hn} Multigoal 1-3"
        prob = round(min(85.0, max(52.0, 52.0 + avg_gf_h * 15.0)), 1)
    elif m == "Multigoal Ospite":
        pick = f"{an} Multigoal 1-2"
        prob = round(min(82.0, max(50.0, 50.0 + avg_gf_a * 14.0)), 1)
    elif m == "Multigoal 1° Tempo":
        pick = "1°T Multigoal 0-2"
        prob = round(min(85.0, max(62.0, 78.0 - exp_goals * 4.0)), 1)
    elif m == "Multigoal 2° Tempo":
        pick = "2°T Multigoal 1-3"
        prob = round(min(80.0, max(52.0, 50.0 + exp_goals * 9.0)), 1)
    elif m == "Somma Goal":
        pick = "Somma Goal 2 o 3"
        prob = round(min(74.0, max(44.0, 46.0 + exp_goals * 7.5)), 1)
    elif m == "Risultato Esatto":
        pick = "1-1" if abs(p1 - p2) < 12 else ("2-1" if p1 >= p2 else "1-2")
        prob = 18.5
    elif m == "Risultato Esatto 1° Tempo":
        pick = "0-0" if exp_goals < 2.3 else "1-0"
        prob = 31.0
    elif m == "Risultato Esatto 2° Tempo":
        pick = "1-0" if p1 >= p2 else "0-1"
        prob = 26.0
    elif m.startswith("Parziale / Finale"):
        pick = "1/1" if p1 >= p2 + 12 else "X/1"
        prob = round(min(58.0, max(20.0, max(p1, p2) * 0.72)), 1)
    elif m == "Handicap":
        pick = f"{hn} (0)" if p1 >= p2 else f"{an} (0)"
        prob = round(min(82.0, max(52.0, max(p1, p2) + 8.0)), 1)
    elif m == "Handicap 1° Tempo":
        pick = f"{hn} 1°T (0)" if p1 >= p2 else f"{an} 1°T (0)"
        prob = round(min(74.0, max(48.0, max(p1, p2) + 4.0)), 1)
    elif m == "Handicap 2° Tempo":
        pick = f"{hn} 2°T (0)" if p1 >= p2 else f"{an} 2°T (0)"
        prob = round(min(74.0, max(48.0, max(p1, p2) + 4.0)), 1)
    elif m == "Draw No Bet":
        pick = f"DNB 1 ({hn})" if p1 >= p2 else f"DNB 2 ({an})"
        prob = round(min(85.0, max(55.0, (max(p1, p2) / max(1.0, 100.0 - px)) * 100.0)), 1)
    elif m.startswith("Combo (Esito"):
        pick = f"{'1X' if p1 >= p2 else 'X2'} + Over 1.5"
        prob = round(min(78.0, max(42.0, max(p1, p2) * 1.05)), 1)
    elif m == "Combo Primo Tempo + Finale":
        pick = f"1°T {'1X' if p1 >= p2 else 'X2'} / Finale {'1X' if p1 >= p2 else 'X2'}"
        prob = round(min(70.0, max(38.0, max(p1, p2) * 0.85)), 1)
    elif m.startswith("Marcatore"):
        pick = f"{top_h.get('Giocatore')} Marcatore Sì"
        prob = round(min(58.0, max(16.0, 15.0 + (to_num(top_h.get("Gol")) / t_pg_h) * 65.0)), 1)
    elif m == "Pari / Dispari":
        pick = "Dispari" if round(exp_goals) % 2 == 1 else "Pari"
        prob = 51.0
    elif m == "Casa segna / Ospite segna":
        pick = f"{hn} segna Sì"
        prob = round(min(93.0, max(50.0, 52.0 + avg_gf_h * 18.0)), 1)
    elif m == "Segna gol 1 / Segna gol 2":
        pick = f"Segna gol 1: {hn}" if p1 >= p2 else f"Segna gol 2: {an}"
        prob = round(min(78.0, max(50.0, max(p1, p2) + 5.0)), 1)
    elif m == "Squadra in vantaggio / Squadra vincente":
        pick = f"{hn} in vantaggio e vince" if p1 >= p2 else f"{an} in vantaggio e vince"
        prob = round(min(68.0, max(36.0, max(p1, p2) * 0.88)), 1)
    elif m == "Qualificazione / Vincente trofeo":
        pick = f"{hn} Qualificato/Vincente" if p1 >= p2 else f"{an} Qualificato/Vincente"
        prob = round(min(82.0, max(52.0, max(p1, p2) + 6.0)), 1)
    elif m == "Vincente manifestazione / Antepost":
        pick = f"Focus {hn}" if p1 >= p2 else f"Focus {an}"
        prob = round(min(60.0, max(22.0, max(p1, p2) * 0.75)), 1)
    elif m == "1X2 Tiri Totali Squadre":
        pick = f"1 Tiri ({hn})" if avg_shots_h >= avg_shots_a else f"2 Tiri ({an})"
        prob = round(min(76.0, max(45.0, 48.0 + abs(avg_shots_h - avg_shots_a) * 6.0)), 1)
    elif m == "1X2 Tiri in Porta Squadre":
        pick = f"1 In Porta ({hn})" if avg_sot_h >= avg_sot_a else f"2 In Porta ({an})"
        prob = round(min(75.0, max(45.0, 48.0 + abs(avg_sot_h - avg_sot_a) * 9.0)), 1)
    elif m == "Under/Over Tiri Totali Squadra":
        pick = f"{hn} Over 11.5 Tiri"
        prob = round(min(80.0, max(42.0, 35.0 + avg_shots_h * 3.2)), 1)
    elif m == "Under/Over Tiri in Porta Squadra":
        pick = f"{hn} Over 3.5 In Porta"
        prob = round(min(78.0, max(42.0, 36.0 + avg_sot_h * 7.5)), 1)
    elif m == "Under/Over Tiri Totali Match":
        pick = "Over 21.5 Tiri Match"
        prob = round(min(82.0, max(45.0, 34.0 + (avg_shots_h + avg_shots_a) * 1.6)), 1)
    elif m == "Under/Over Tiri in Porta Match":
        pick = "Over 7.5 In Porta Match"
        prob = round(min(82.0, max(45.0, 35.0 + (avg_sot_h + avg_sot_a) * 3.8)), 1)
    elif "Giocatore Tiri Totali" in m and "Tandem" not in m and "Sì/No" not in m:
        pick = f"{top_h.get('Giocatore')} Over 2.5 Tiri"
        prob = round(min(84.0, max(42.0, 36.0 + (to_num(top_h.get("Tiri Tot.")) / t_pg_h) * 16.0)), 1)
    elif "Giocatore Tiri Totali Sì/No" in m:
        pick = f"{top_h.get('Giocatore')} 2+ Tiri Sì"
        prob = round(min(90.0, max(48.0, 45.0 + (to_num(top_h.get("Tiri Tot.")) / t_pg_h) * 15.0)), 1)
    elif "Giocatore Tiri Totali Tandem" in m:
        pick = f"Tandem {top_h.get('Giocatore')} Over 3.5 Tiri"
        prob = round(min(85.0, max(45.0, 42.0 + (to_num(top_h.get("Tiri Tot.")) / t_pg_h) * 14.0)), 1)
    elif "Giocatore Tiri in Porta Under/Over" in m:
        pick = f"{top_h.get('Giocatore')} Over 0.5 In Porta"
        prob = round(min(82.0, max(38.0, 36.0 + (to_num(top_h.get("Tiri Porta")) / t_pg_h) * 24.0)), 1)
    elif "Giocatore Tiri in Porta Sì/No" in m:
        pick = f"{top_h.get('Giocatore')} 1+ In Porta Sì"
        prob = round(min(84.0, max(40.0, 38.0 + (to_num(top_h.get("Tiri Porta")) / t_pg_h) * 24.0)), 1)
    elif "Giocatore Tiri in Porta Tandem" in m:
        pick = f"Tandem {top_h.get('Giocatore')} Over 1.5 In Porta"
        prob = round(min(74.0, max(28.0, 28.0 + (to_num(top_h.get("Tiri Porta")) / t_pg_h) * 22.0)), 1)
    elif "Entrambi i Tempi" in m:
        pick = f"{top_h.get('Giocatore')} In Porta Entrambi Tempi No"
        prob = 74.0
    elif "Multi Giocatori Tiri Totali" in m:
        pick = f"{top_h.get('Giocatore')} + {top_a.get('Giocatore')} 1+ Tiro Ciascuno Sì"
        prob = 76.0
    elif "Multi Giocatori Tiri in Porta" in m:
        pick = f"{top_h.get('Giocatore')} + {top_a.get('Giocatore')} 1+ In Porta Ciascuno"
        prob = 54.0
    elif "Assist" in m and "Antepost" not in m and "Gol o Assist" not in m and "Gol + Assist" not in m and "Tiro in Porta + Assist" not in m:
        pick = f"{top_h.get('Giocatore')} Assist Sì"
        prob = round(min(65.0, max(18.0, 16.0 + (to_num(top_h.get("Assist")) / t_pg_h) * 45.0)), 1)
    elif "Gol o Assist" in m:
        pick = f"{top_h.get('Giocatore')} Gol o Assist Sì"
        prob = round(min(74.0, max(28.0, 28.0 + ((to_num(top_h.get("Gol")) + to_num(top_h.get("Assist"))) / t_pg_h) * 48.0)), 1)
    elif "Cartellino Giallo" in m or "Ammonito" in m:
        pick = f"{top_a.get('Giocatore')} Ammonito Sì"
        prob = round(min(62.0, max(16.0, 18.0 + (to_num(top_a.get("Gialli")) / t_pg_a) * 40.0 + avg_cards_a * 4.0)), 1)
    elif "Cartellino Rosso" in m or "Espulso" in m:
        pick = f"{top_a.get('Giocatore')} Espulso No"
        prob = 93.0
    elif "Falli Commessi" in m:
        pick = f"{top_a.get('Giocatore')} Over 1.5 Falli Fatti"
        prob = round(min(78.0, max(40.0, 44.0 + (to_num(top_a.get("Falli Fatti")) / t_pg_a) * 18.0)), 1)
    elif "Falli Subiti" in m:
        pick = f"{top_h.get('Giocatore')} Over 1.5 Falli Subiti"
        prob = round(min(77.0, max(38.0, 42.0 + (to_num(top_h.get("Falli Subiti")) / t_pg_h) * 18.0)), 1)
    elif "Passaggi Tentati" in m:
        pick = f"{top_h.get('Giocatore')} Over 44.5 Passaggi Tentati"
        prob = 56.0
    elif "Passaggi Completati" in m:
        pick = f"{top_h.get('Giocatore')} Over 34.5 Passaggi Completati"
        prob = 58.0
    elif "Contrasti" in m:
        pick = f"{top_a.get('Giocatore')} Over 1.5 Contrasti"
        prob = round(min(76.0, max(36.0, 40.0 + (to_num(top_a.get("Contrasti")) / t_pg_a) * 20.0)), 1)
    elif "Parate Portiere" in m:
        pick = f"Portiere {hn} 2+ Parate Sì" if "Sì/No" in m else f"Portiere {hn} Over 2.5 Parate"
        prob = round(min(84.0, max(42.0, 42.0 + avg_sot_a * 5.0)), 1)
    elif "Gol di Testa" in m:
        pick = f"{top_h.get('Giocatore')} Gol di Testa No"
        prob = 84.0
    elif "Punizione Diretta" in m:
        pick = f"{top_h.get('Giocatore')} Gol su Punizione No"
        prob = 91.0
    elif "Fuori Area" in m:
        pick = f"{top_h.get('Giocatore')} Gol da Fuori Area No"
        prob = 85.0
    elif "Gol + Assist" in m:
        pick = f"{top_h.get('Giocatore')} Gol + Assist Sì"
        prob = 24.0
    elif "Gol + Tiro in Porta" in m:
        pick = f"{top_h.get('Giocatore')} Gol + 1+ In Porta Sì"
        prob = round(min(56.0, max(16.0, 15.0 + (to_num(top_h.get("Gol")) / t_pg_h) * 58.0)), 1)
    elif "Gol + Cartellino" in m:
        pick = f"{top_h.get('Giocatore')} Gol + Cartellino No"
        prob = 88.0
    elif "Tiro in Porta + Cartellino" in m:
        pick = f"{top_a.get('Giocatore')} 1+ In Porta o Cartellino Sì"
        prob = 64.0
    elif "Tiro in Porta + Assist" in m:
        pick = f"{top_h.get('Giocatore')} 1+ In Porta o Assist Sì"
        prob = 68.0
    elif "Fuorigioco" in m:
        pick = f"{top_h.get('Giocatore')} Over 0.5 Fuorigioco"
        prob = 44.0
    elif "Palo o Traversa" in m:
        pick = f"{top_h.get('Giocatore')} Palo/Traversa No"
        prob = 86.0
    elif "Sostituito" in m:
        pick = f"{top_h.get('Giocatore')} Sostituito Sì"
        prob = 54.0
    elif "Minuti Giocati" in m:
        pick = f"{top_h.get('Giocatore')} Over 69.5 Minuti"
        prob = 66.0
    elif "Classifica Marcatori Antepost" in m:
        pick = f"{top_h.get('Giocatore')} (Focus Marcatori)"
        prob = 25.0
    elif "Classifica Assist Antepost" in m:
        pick = f"{top_h.get('Giocatore')} (Focus Assist)"
        prob = 22.0
    else:
        pick = f"{top_h.get('Giocatore')} MVP" if p1 >= p2 else f"{top_a.get('Giocatore')} MVP"
        prob = round(min(55.0, max(24.0, max(p1, p2) * 0.65)), 1)

    return {
        "Evento": m,
        "Pronostico IA": pick,
        "Probabilità IA %": prob,
        "Quota Indicativa": prob_to_odd(prob),
        "Riferimento Stagionale": ref_stagione,
        "Log Giocatori": f"{len(h_logs)} / {len(a_logs)} record match",
    }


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


def ask_groq_on_selected_event(prompt: str, groq_key: str) -> str:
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
                        "Sei un analista sportivo di precisione. Rispondi in italiano in modo chiaro, diretto e numerico. "
                        "Valuta la voce/evento selezionato prendendo come riferimento la classifica aggiornata della stagione in corso "
                        "e tutto ciò che le squadre e i giocatori hanno fatto nel campionato corrente. Indica sempre la scelta IA, "
                        "la % di probabilità stimata, la quota indicativa e una sintesi statistica concreta."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=750,
        )
        return out.choices[0].message.content or "Nessuna risposta generata."
    except Exception as exc:
        return f"⚠️ Errore Groq IA: {exc}"


# ==============================================================================
# 9. INTERFACCIA PRINCIPALE (SEZIONI SEPARATE A TENDINA + PRONOSTICO EVENTO)
# ==============================================================================
if "qr_sync_tick" not in st.session_state:
    st.session_state["qr_sync_tick"] = 0
if "qr_last_update_ts" not in st.session_state:
    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
if "qr_update_step_count" not in st.session_state:
    st.session_state["qr_update_step_count"] = 0

cur_yr_init, cur_lbl_init, cur_start_init = get_current_season_bounds(datetime.now(ROME_TZ))
standings_rows: List[Dict[str, Any]] = []
standings_season: str = cur_lbl_init
standings_source: str = "Non disponibile"

with st.sidebar:
    st.title("⚙️ Stato Servizi")
    st.caption(f"Stagione attiva: **{cur_lbl_init}** (dal {cur_start_init})")
    st.caption("Le chiavi API sono lette solo dai Secrets.")
    st.write("SportAPI:", "✅ Attiva" if SPORTAPI_KEY else "⚠️ Mancante")
    st.write("Highlightly:", "✅ Attiva" if (HIGHLIGHTLY_API_KEY or RAPIDAPI_KEY) else "⚠️ Mancante")
    st.write("The Odds API:", "✅ Attiva" if ODDS_API_KEY else "⚠️ Mancante")
    st.write("Groq IA:", "✅ Attiva" if GROQ_API_KEY else "⚠️ Mancante")
    st.divider()
    st.subheader("🔁 Aggiornamento Volta per Volta")
    auto_step_enabled = st.toggle("Auto-aggiornamento continuo", value=False, key="tgl_auto_step")
    step_interval_sec = st.slider("Intervallo (secondi)", min_value=15, max_value=120, value=30, step=5, key="sld_step_sec")

render_banner(cur_lbl_init)

st.markdown('<div class="qr-box"><div class="qr-box-title">🎛️ Campionato, Partita & Menù Evento Voce per Voce</div>', unsafe_allow_html=True)
c1, c2, c3 = st.columns([1.2, 2.0, 2.4])
with c1:
    sel_comp = st.selectbox("Campionato / Coppa Europea", options=[x[0] for x in COMPETITIONS], index=0, key="sb_comp")

sync_tick_val = int(st.session_state.get("qr_sync_tick", 0))
_, t_country, t_league, default_slug, odds_key = next(x for x in COMPETITIONS if x[0] == sel_comp)
lg_info = resolve_league(t_country, t_league, default_slug, SPORTAPI_KEY, HIGHLIGHTLY_API_KEY, RAPIDAPI_KEY, sync_tick_val)
lg_id = lg_info.get("id")
lg_slug = str(lg_info.get("slug") or default_slug)
lg_season = int(lg_info.get("season") or cur_yr_init)
lg_season_label = str(lg_info.get("season_label") or cur_lbl_init)
lg_season_start_iso = str(lg_info.get("season_start_iso") or cur_start_init)

odds_events = load_odds_api(odds_key, ODDS_API_KEY, sync_tick_val)
all_matches = load_matches_merged(
    lg_id,
    lg_info.get("name") or t_league,
    lg_slug,
    lg_season,
    lg_season_label,
    lg_season_start_iso,
    odds_events,
    SPORTAPI_KEY,
    HIGHLIGHTLY_API_KEY,
    RAPIDAPI_KEY,
    sync_tick_val,
)

played_matches_all = [
    m for m in all_matches
    if parse_score_tuple(get_m_score(m)) is not None and is_in_current_season(get_m_date(m), lg_season_start_iso)
]
played_matches_all.sort(key=lambda x: get_m_date(x) or "0000-00-00", reverse=True)
played_fb_json = json.dumps(played_matches_all[:250], default=str)

teams_pairs_all: List[List[str]] = []
for m in all_matches:
    hn_m, hid_m = get_side_info(m, "home")
    an_m, aid_m = get_side_info(m, "away")
    if hn_m:
        teams_pairs_all.append([hn_m, hid_m])
    if an_m:
        teams_pairs_all.append([an_m, aid_m])

try:
    loaded_rows, loaded_season_lbl, loaded_source = load_standings_sportapi(
        lg_id,
        lg_slug,
        lg_season,
        season_label=lg_season_label,
        sportapi_key=SPORTAPI_KEY,
        hl_api_key=HIGHLIGHTLY_API_KEY,
        rapid_key=RAPIDAPI_KEY,
        fallback_matches_json=played_fb_json,
        fallback_teams_json=json.dumps(teams_pairs_all[:100], default=str),
        sync_tick=sync_tick_val,
    )
    if isinstance(loaded_rows, list):
        standings_rows = loaded_rows
    standings_season = str(loaded_season_lbl or lg_season_label)
    standings_source = str(loaded_source or "Non disponibile")
except Exception:
    standings_rows = []
    standings_source = "Non disponibile"

custom_stand_key = f"qr_custom_standings_{sel_comp}_{lg_season}"
try:
    saved_custom = st.session_state.get(custom_stand_key)
    if isinstance(saved_custom, list) and saved_custom:
        standings_rows = saved_custom
        standings_source = f"Classifica Aggiornata Volta per Volta ({standings_season})"
except Exception:
    pass

if not isinstance(standings_rows, list):
    standings_rows = []

today_iso = datetime.now(ROME_TZ).date().isoformat()
upcoming = sorted(
    [m for m in all_matches if (get_m_date(m) or "9999-12-31") >= today_iso],
    key=lambda x: get_m_date(x) or "9999-12-31",
)
pool = upcoming if upcoming else sorted(all_matches, key=lambda x: get_m_date(x) or "9999-12-31")

if not pool:
    st.warning("Nessuna partita disponibile per questo campionato.")
    st.stop()

m_map = {
    f"{get_m_date(m) or 'N/D'} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
        get_side_info(m, "home")[0],
        get_side_info(m, "home")[1],
        get_side_info(m, "away")[0],
        get_side_info(m, "away")[1],
        get_m_date(m),
    )
    for m in pool[:35]
    if get_side_info(m, "home")[0] or get_side_info(m, "away")[0]
}

with c2:
    chosen_key = st.selectbox("Partita in programma", options=list(m_map.keys()), key="sb_match")

with c3:
    selected_menu_item = st.selectbox("Menù Eventi & Mercati (voce per voce)", options=ALL_MENU_ITEMS, index=0, key="sb_menu_item")

st.markdown("</div>", unsafe_allow_html=True)

hn, hid, an, aid, m_date = m_map[chosen_key]

h_prev, h_logs, h_squad, h_venue = get_team_full_sportapi_data(
    hid, hn, lg_id, lg_info.get("name") or t_league, lg_season, lg_season_start_iso,
    SPORTAPI_KEY, HIGHLIGHTLY_API_KEY, RAPIDAPI_KEY, fallback_matches_json=played_fb_json, sync_tick=sync_tick_val,
)
a_prev, a_logs, a_squad, a_venue = get_team_full_sportapi_data(
    aid, an, lg_id, lg_info.get("name") or t_league, lg_season, lg_season_start_iso,
    SPORTAPI_KEY, HIGHLIGHTLY_API_KEY, RAPIDAPI_KEY, fallback_matches_json=played_fb_json, sync_tick=sync_tick_val,
)

safe_standings: List[Dict[str, Any]] = standings_rows if isinstance(standings_rows, list) else []
h_stand = next((r for r in safe_standings if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), hn, hid)), {})
a_stand = next((r for r in safe_standings if isinstance(r, dict) and team_matches_filter(r.get("Squadra") or "", str(r.get("team_id") or ""), an, aid)), {})

# ==============================================================================
# RISULTATO PRONOSTICO IA PER L'EVENTO SELEZIONATO NEL MENÙ A TENDINA
# ==============================================================================
pick_info = compute_season_market_pick(
    selected_menu_item, hn, an, h_prev, a_prev, h_logs, a_logs, h_squad, a_squad, h_stand, a_stand
)

st.markdown('<div class="qr-box"><div class="qr-box-title">🎯 Pronostico IA per Evento Selezionato (Riferimento Classifica & Campionato)</div>', unsafe_allow_html=True)
pm1, pm2, pm3 = st.columns([2.2, 1.0, 1.0])
pm1.metric("Scelta IA — " + selected_menu_item, f"{pick_info['Pronostico IA']} ({pick_info['Probabilità IA %']}%)")
pm2.metric("Probabilità Pronostico IA", f"{pick_info['Probabilità IA %']}%")
pm3.metric("Quota Indicativa", f"{pick_info['Quota Indicativa']:.2f}")

st.markdown(
    f"""
    <div class="qr-pick-card">
        <strong>Pronostico & Probabilità:</strong> {pick_info["Pronostico IA"]} — <strong>{pick_info["Probabilità IA %"]}%</strong> (Quota indicativa: <strong>{pick_info["Quota Indicativa"]:.2f}</strong>)<br>
        <strong>Riferimento classifica & campionato ({standings_source}):</strong> {pick_info["Riferimento Stagionale"]}<br>
        <strong>Dettaglio giocatori estratti:</strong> {hn} ({len(h_squad)} in rosa / {len(h_logs)} log match) · {an} ({len(a_squad)} in rosa / {len(a_logs)} log match)
    </div>
    """,
    unsafe_allow_html=True,
)

b_col1, b_col2 = st.columns([1.4, 1.4])
with b_col1:
    deep_ai_clicked = st.button("🧠 Approfondisci con IA su Questo Evento", key="btn_deep_ai")
with b_col2:
    refresh_cache_clicked = st.button("🔄 Aggiorna Classifica & Dati (Volta per Volta)", key="btn_refresh_api")

if refresh_cache_clicked:
    st.cache_data.clear()
    st.session_state["qr_sync_tick"] = int(st.session_state.get("qr_sync_tick", 0)) + 1
    st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    st.rerun()

if deep_ai_clicked:
    prompt = (
        f"Campionato: {lg_info.get('name')} (Stagione corrente {standings_season}, filtro dal {lg_season_start_iso}). Partita: {hn} vs {an} ({m_date}).\n"
        f"Evento selezionato: {selected_menu_item}\n"
        f"Pronostico calcolato: {pick_info['Pronostico IA']} | Probabilità: {pick_info['Probabilità IA %']}% | Quota indicativa: {pick_info['Quota Indicativa']:.2f}\n"
        f"Classifica/Rendimento {hn}: {h_stand if h_stand else 'N/D'} | Ultimi match stagione: {h_prev[:5]}\n"
        f"Classifica/Rendimento {an}: {a_stand if a_stand else 'N/D'} | Ultimi match stagione: {a_prev[:5]}\n"
        f"Giocatori {hn}: {h_squad[:12]}\n"
        f"Giocatori {an}: {a_squad[:12]}\n"
        "Spiega in modo preciso perché l'IA sceglie questo pronostico e questa percentuale sulla base della classifica aggiornata e di tutto ciò che le squadre hanno fatto nella stagione corrente."
    )
    with st.spinner("Analisi IA in corso..."):
        ai_detail = ask_groq_on_selected_event(prompt, GROQ_API_KEY)
    st.markdown(ai_detail)
st.markdown("</div>", unsafe_allow_html=True)

# ==============================================================================
# MENÙ A TENDINA PER SCEGLIERE UNA SEZIONE STATISTICA SEPARATA ALLA VOLTA
# ==============================================================================
st.markdown('<div class="qr-box"><div class="qr-box-title">📂 Sezione Statistica Separata (Menù a Tendina)</div>', unsafe_allow_html=True)
selected_section = st.selectbox(
    "Scegli la sezione statistica da visualizzare",
    options=STAT_SECTIONS,
    index=0,
    key="sb_stat_section",
)
st.markdown(
    f'<div class="qr-status-pill">🕒 Ultimo aggiornamento: {st.session_state["qr_last_update_ts"]} · Cicli eseguiti: #{st.session_state["qr_update_step_count"]} · Fonte: {standings_source}</div>',
    unsafe_allow_html=True,
)
st.caption(
    f"Diagnostica: lega `{lg_info.get('name')}` (ID `{lg_id or 'N/D'}`) · stagione `{standings_season}` (dal `{lg_season_start_iso}`) · match stagione `{len(all_matches)}` · match conclusi stagione `{len(played_matches_all)}`."
)

if selected_section == "Classifica Aggiornata":
    st.subheader(f"🏆 Classifica Aggiornata — {lg_info.get('name')} ({standings_season})")
    if safe_standings:
        df_display = format_standings_display_df(safe_standings, hn, an)
        st.dataframe(df_display, use_container_width=True, hide_index=True)

        if h_stand or a_stand:
            st.markdown(f"**📊 Confronto Diretto in Classifica: {hn} (🏠) vs {an} (✈️)**")
            comp_metrics = [
                ("Posizione", f"#{h_stand.get('Pos', '-')}", f"#{a_stand.get('Pos', '-')}"),
                ("Punti (PPG)", f"{h_stand.get('Pt', 0)} ({h_stand.get('PPG', 0.0)})", f"{a_stand.get('Pt', 0)} ({a_stand.get('PPG', 0.0)})"),
                ("Partite (V-P-S)", f"{h_stand.get('PG', 0)} ({h_stand.get('V', 0)}-{h_stand.get('P', 0)}-{h_stand.get('S', 0)})", f"{a_stand.get('PG', 0)} ({a_stand.get('V', 0)}-{a_stand.get('P', 0)}-{a_stand.get('S', 0)})"),
                ("Gol Fatti / Subiti (DR)", f"{h_stand.get('GF', 0)} / {h_stand.get('GS', 0)} ({h_stand.get('DR', 0):+d})", f"{a_stand.get('GF', 0)} / {a_stand.get('GS', 0)} ({a_stand.get('DR', 0):+d})"),
                ("Media Gol Fatti / Subiti", f"{h_stand.get('Media GF', 0.0)} / {h_stand.get('Media GS', 0.0)}", f"{a_stand.get('Media GF', 0.0)} / {a_stand.get('Media GS', 0.0)}"),
                ("Forma", str(h_stand.get("Forma", "-")), str(a_stand.get("Forma", "-"))),
            ]
            st.dataframe(
                pd.DataFrame(comp_metrics, columns=["Statistica", f"🏠 {hn}", f"✈️ {an}"]),
                use_container_width=True,
                hide_index=True,
            )

        with st.expander("✏️ Modifica Classifica o Registra Risultato Volta per Volta", expanded=False):
            st.markdown("**1. Registra un risultato volta per volta:**")
            team_choices = sorted(list({str(r.get("Squadra") or "") for r in safe_standings if str(r.get("Squadra") or "").strip()} | {hn, an}))
            idx_h = team_choices.index(hn) if hn in team_choices else 0
            idx_a = team_choices.index(an) if an in team_choices else (1 if len(team_choices) > 1 else 0)

            rc1, rc2, rc3, rc4 = st.columns([2.0, 1.0, 1.0, 2.0])
            with rc1:
                step_home = st.selectbox("Squadra Casa", options=team_choices, index=idx_h, key=f"step_h_{sel_comp}")
            with rc2:
                step_hg = st.number_input("Gol Casa", min_value=0, max_value=20, value=1, step=1, key=f"step_hg_{sel_comp}")
            with rc3:
                step_ag = st.number_input("Gol Ospite", min_value=0, max_value=20, value=0, step=1, key=f"step_ag_{sel_comp}")
            with rc4:
                step_away = st.selectbox("Squadra Ospite", options=team_choices, index=idx_a, key=f"step_a_{sel_comp}")

            if st.button("➕ Applica Risultato Volta per Volta", key=f"btn_step_res_{sel_comp}"):
                updated_rows = apply_match_result_to_standings(safe_standings, step_home, step_away, int(step_hg), int(step_ag))
                st.session_state[custom_stand_key] = updated_rows
                st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
                st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
                st.rerun()

            st.divider()
            st.markdown("**2. Modifica diretta delle celle della classifica:**")
            cols_to_edit = [
                c
                for c in [
                    "Pos", "Squadra", "PG", "V", "P", "S", "GF", "GS", "DR", "Pt",
                    "Casa (V-P-S)", "GF/GS Casa", "Pt Casa", "Trasf (V-P-S)", "GF/GS Trasf", "Pt Trasf",
                    "Clean Sheet", "Over 2.5", "Goal (GG)", "Forma",
                ]
                if c in pd.DataFrame(safe_standings).columns
            ]
            df_st_raw = pd.DataFrame(safe_standings)[cols_to_edit]
            edited_df = st.data_editor(
                df_st_raw,
                use_container_width=True,
                hide_index=True,
                num_rows="dynamic",
                key=f"editor_stand_{sel_comp}",
            )
            ed_c1, ed_c2 = st.columns([1.2, 1.2])
            with ed_c1:
                if st.button("✅ Applica Classifica Modificata", key=f"apply_stand_{sel_comp}"):
                    st.session_state[custom_stand_key] = normalize_standings_df_rows(edited_df)
                    st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
                    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
                    st.rerun()
            with ed_c2:
                if custom_stand_key in st.session_state and st.button("↩️ Ripristina Classifica Automatica", key=f"reset_stand_{sel_comp}"):
                    del st.session_state[custom_stand_key]
                    st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
                    st.rerun()
    else:
        st.info("Nessun dato classifica restituito al momento per questo campionato.")

elif selected_section == "Prossime Partite":
    st.subheader(f"📅 Prossime Partite in Programma — {lg_info.get('name')}")
    upcoming_rows: List[Dict[str, Any]] = []
    for m in pool[:50]:
        h_n, _ = get_side_info(m, "home")
        a_n, _ = get_side_info(m, "away")
        if not h_n and not a_n:
            continue
        upcoming_rows.append(
            {
                "Data": get_m_date(m) or "N/D",
                "Ora": get_m_time(m),
                "Casa": h_n or "-",
                "Trasferta": a_n or "-",
                "Stato": get_m_status(m),
                "Risultato": get_m_score(m),
            }
        )
    if upcoming_rows:
        st.dataframe(pd.DataFrame(upcoming_rows), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna prossima partita disponibile al momento.")

elif selected_section == "Statistiche Squadre Casa/Trasferta":
    st.subheader(f"🏠✈️ Statistiche Squadre in Casa e Fuori Casa — {hn} vs {an}")
    venue_table = [
        {
            "Squadra": f"🏠 {hn} (in Casa)",
            "PG": h_venue.get("Casa_PG", 0),
            "V-P-S": f"{h_venue.get('Casa_V', 0)}-{h_venue.get('Casa_P', 0)}-{h_venue.get('Casa_S', 0)}",
            "Pt": h_venue.get("Casa_Pt", 0),
            "GF": h_venue.get("Casa_GF", 0),
            "GS": h_venue.get("Casa_GS", 0),
            "Media GF": h_venue.get("Casa_MediaGF", 0.0),
            "Media GS": h_venue.get("Casa_MediaGS", 0.0),
            "Clean Sheet": h_venue.get("Casa_CS", 0),
            "Over 2.5": h_venue.get("Casa_O25", 0),
            "GG": h_venue.get("Casa_GG", 0),
        },
        {
            "Squadra": f"✈️ {hn} (Fuori Casa)",
            "PG": h_venue.get("Trasf_PG", 0),
            "V-P-S": f"{h_venue.get('Trasf_V', 0)}-{h_venue.get('Trasf_P', 0)}-{h_venue.get('Trasf_S', 0)}",
            "Pt": h_venue.get("Trasf_Pt", 0),
            "GF": h_venue.get("Trasf_GF", 0),
            "GS": h_venue.get("Trasf_GS", 0),
            "Media GF": h_venue.get("Trasf_MediaGF", 0.0),
            "Media GS": h_venue.get("Trasf_MediaGS", 0.0),
            "Clean Sheet": h_venue.get("Trasf_CS", 0),
            "Over 2.5": h_venue.get("Trasf_O25", 0),
            "GG": h_venue.get("Trasf_GG", 0),
        },
        {
            "Squadra": f"🏠 {an} (in Casa)",
            "PG": a_venue.get("Casa_PG", 0),
            "V-P-S": f"{a_venue.get('Casa_V', 0)}-{a_venue.get('Casa_P', 0)}-{a_venue.get('Casa_S', 0)}",
            "Pt": a_venue.get("Casa_Pt", 0),
            "GF": a_venue.get("Casa_GF", 0),
            "GS": a_venue.get("Casa_GS", 0),
            "Media GF": a_venue.get("Casa_MediaGF", 0.0),
            "Media GS": a_venue.get("Casa_MediaGS", 0.0),
            "Clean Sheet": a_venue.get("Casa_CS", 0),
            "Over 2.5": a_venue.get("Casa_O25", 0),
            "GG": a_venue.get("Casa_GG", 0),
        },
        {
            "Squadra": f"✈️ {an} (Fuori Casa)",
            "PG": a_venue.get("Trasf_PG", 0),
            "V-P-S": f"{a_venue.get('Trasf_V', 0)}-{a_venue.get('Trasf_P', 0)}-{a_venue.get('Trasf_S', 0)}",
            "Pt": a_venue.get("Trasf_Pt", 0),
            "GF": a_venue.get("Trasf_GF", 0),
            "GS": a_venue.get("Trasf_GS", 0),
            "Media GF": a_venue.get("Trasf_MediaGF", 0.0),
            "Media GS": a_venue.get("Trasf_MediaGS", 0.0),
            "Clean Sheet": a_venue.get("Trasf_CS", 0),
            "Over 2.5": a_venue.get("Trasf_O25", 0),
            "GG": a_venue.get("Trasf_GG", 0),
        },
    ]
    st.dataframe(pd.DataFrame(venue_table), use_container_width=True, hide_index=True)

    st.markdown("**📜 Ultimi Match Precedenti delle Due Squadre (Statistiche Estrapolate)**")
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        st.markdown(f"#### 🏠 {hn}")
        if h_prev:
            st.dataframe(pd.DataFrame(h_prev), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun match precedente registrato nella stagione corrente per la squadra di casa.")
    with col_p2:
        st.markdown(f"#### ✈️ {an}")
        if a_prev:
            st.dataframe(pd.DataFrame(a_prev), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun match precedente registrato nella stagione corrente per la squadra ospite.")

elif selected_section == "Giocatori: Tiri, Cartellini, PG, Minuti, Gol, Assist & Gol Subiti Portieri":
    st.subheader("👥 Statistiche Giocatori & Portieri (Tiri Totali, Tiri in Porta, Gialli, Rossi, PG, Minuti, Gol, Assist, Gol Subiti GK)")
    p_cols = ["Giocatore", "Ruolo", "PG", "Minuti", "Gol", "Assist", "Tiri Tot.", "Tiri Porta", "Gialli", "Rossi", "Gol Subiti GK", "Parate"]
    g_left, g_right = st.columns(2)
    with g_left:
        st.markdown(f"#### 🏠 {hn}")
        if h_squad:
            df_hs = pd.DataFrame(h_squad)
            present_h = [c for c in p_cols if c in df_hs.columns]
            st.dataframe(df_hs[present_h], use_container_width=True, hide_index=True)
        else:
            st.info("Statistiche giocatori non disponibili per la casa.")
    with g_right:
        st.markdown(f"#### ✈️ {an}")
        if a_squad:
            df_as = pd.DataFrame(a_squad)
            present_a = [c for c in p_cols if c in df_as.columns]
            st.dataframe(df_as[present_a], use_container_width=True, hide_index=True)
        else:
            st.info("Statistiche giocatori non disponibili per l'ospite.")


with st.expander("🛠️ Diagnostica API & Dati", expanded=False):
    _dlogs = st.session_state.get("qr_diag_logs") or []
    st.write(f"Lega risolta: `{lg_info.get('name')}` · ID: `{lg_id}` · Slug: `{lg_slug}` · Stagione: `{lg_season}` ({lg_season_label})")
    st.write(f"Partite totali raccolte: `{len(all_matches)}` · Partite concluse: `{len(played_matches_all)}` · Righe classifica: `{len(safe_standings)}` · Fonte classifica: `{standings_source}`")
    if _dlogs:
        st.warning("Messaggi/Avvisi rilevati durante le chiamate API:")
        for _dl in _dlogs:
            st.code(_dl, language="text")
    else:
        st.success("Nessun errore HTTP o di rete registrato nelle chiamate API.")

st.markdown("</div>", unsafe_allow_html=True)

if auto_step_enabled:
    @st.fragment(run_every=int(step_interval_sec))
    def _auto_sync_fragment() -> None:
        st.session_state["qr_sync_tick"] = int(st.session_state.get("qr_sync_tick", 0)) + 1
        st.session_state["qr_update_step_count"] = int(st.session_state.get("qr_update_step_count", 0)) + 1
        st.session_state["qr_last_update_ts"] = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
        st.rerun()

    _auto_sync_fragment()

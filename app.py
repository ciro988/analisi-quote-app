from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import date, datetime, timedelta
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
    page_title="QuotaRadar Pro — 3 API: Statistiche, Quote & Pronostici IA",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROME_TZ = ZoneInfo("Europe/Rome")

st.markdown(
    """
    <style>
        .stApp {
            background-color: #f1f5f9;
            color: #0f172a;
        }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 3.5rem;
            max-width: 1320px;
        }
        .qr-banner {
            background: linear-gradient(125deg, #064e3b 0%, #065f46 55%, #0f172a 100%);
            color: #ffffff;
            border-radius: 18px;
            padding: 20px 24px;
            margin-bottom: 16px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.14);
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
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
        }
        .qr-box-title {
            font-size: 1.06rem;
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
HIGHLIGHTLY_API_KEY = get_secret("HIGHLIGHTLY_API_KEY") or get_secret("SPORTAPI_KEY")


# ==============================================================================
# 3. COSTANTI & SPECIFICHE
# ==============================================================================
MATCH_STATES = [
    "Not started",
    "First half",
    "Second half",
    "Half time",
    "Extra time",
    "Break time",
    "Penalties",
    "Finished",
    "Finished after penalties",
    "Finished after extra time",
    "Postponed",
    "Suspended",
    "Cancelled",
    "Awarded",
    "Interrupted",
    "Abandoned",
    "In progress",
    "Unknown",
    "To be announced",
]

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
    "verona": (45.4354, 10.9686, "Verona"),
    "empoli": (43.7263, 10.9550, "Empoli"),
}


# ==============================================================================
# 4. BANNER + OROLOGIO REAL-TIME
# ==============================================================================
def render_banner() -> None:
    now_str = datetime.now(ROME_TZ).strftime("%d/%m/%Y · %H:%M:%S")
    st.markdown(
        f"""
        <div class="qr-banner">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                    <div class="qr-badge">⚡ QUOTARADAR 3-API · HIGHLIGHTLY + THE ODDS API + GROQ IA</div>
                    <h1 class="qr-title">⚽ QuotaRadar</h1>
                    <p class="qr-sub">Prossime partite, quote complete, giocatori casa/ospite, medie statistiche, classifica, H2H, eventi giocabili, meteo e pronostico IA da statistiche con quota accanto.</p>
                </div>
                <div id="qr-live-clock" style="background:rgba(2,6,23,0.65); border:1px solid rgba(255,255,255,0.28); color:#ffffff; padding:7px 14px; border-radius:999px; font-family:monospace; font-weight:700; font-size:0.88rem;">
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
# 5. UTILITY NUMERICHE, TESTI & RUOLI
# ==============================================================================
def to_num(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"-?\d+(\.\d+)?", str(val).replace(",", "."))
    return float(m.group(0)) if m else 0.0


def prob_pct(odd: float) -> float:
    return round((1.0 / odd) * 100.0, 1) if odd > 1.0 else 0.0


def norm_text(s: str) -> str:
    txt = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", txt.lower()).strip()


def is_goalkeeper(role: str) -> bool:
    r = (role or "").strip().upper()
    return r in {"G", "GK", "GOALKEEPER", "PORTIERE"}


# ==============================================================================
# 6. API 1 — HIGHLIGHTLY CLIENT & DATA FETCHERS
# ==============================================================================
HL_BASE = "https://soccer.highlightly.net"


class HLAPIError(Exception):
    pass


@st.cache_data(ttl=180, show_spinner=False)
def hl_get(path: str, params_json: str = "{}", api_key: str = "") -> dict:
    if not api_key:
        raise HLAPIError("Chiave Highlightly non configurata nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    url = f"{HL_BASE}{clean_path}"
    headers = {"Accept": "application/json", "x-api-key": api_key}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        if resp.status_code == 200:
            payload = resp.json()
            if isinstance(payload, dict):
                return payload
            if isinstance(payload, list):
                return {"data": payload}
        raise HLAPIError(f"HTTP {resp.status_code} su {url}: {resp.text[:150]}")
    except requests.RequestException as exc:
        raise HLAPIError(f"Errore rete su {url}: {exc}") from exc


def extract_rows(payload: Any) -> list:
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


@st.cache_data(ttl=1800, show_spinner=False)
def resolve_league(country: str, league_name: str, api_key: str) -> dict:
    fallback = {
        "id": None,
        "name": league_name or "Serie A",
        "country": country or "Italy",
        "season": datetime.now(ROME_TZ).year,
    }
    if not api_key:
        return fallback
    try:
        params: Dict[str, Any] = {"limit": 50}
        if league_name:
            params["leagueName"] = league_name
        if country:
            params["countryName"] = country
        res = hl_get("/leagues", json.dumps(params), api_key)
        rows = extract_rows(res)
        if not rows and league_name:
            res = hl_get("/leagues", json.dumps({"limit": 100, "leagueName": league_name}), api_key)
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
            "name": item.get("name") or league_name or "Serie A",
            "country": (item.get("country") or {}).get("name", country) if isinstance(item.get("country"), dict) else (country or "Internazionale"),
            "season": latest_yr,
        }
    except Exception:
        return fallback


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
    for k in ("date", "startDate", "timestamp", "utcDate", "matchDate", "commence_time"):
        if match.get(k):
            return str(match[k])[:10]
    return ""


def get_m_time(match: dict) -> str:
    for k in ("date", "startDate", "timestamp", "utcDate", "matchDate", "commence_time"):
        v = str(match.get(k) or "")
        if len(v) >= 16 and "T" in v:
            return v[11:16]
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


def get_m_state(match: dict) -> str:
    st_obj = match.get("state")
    if isinstance(st_obj, dict) and st_obj.get("description"):
        return str(st_obj["description"])
    return str(match.get("status") or "-")


# ==============================================================================
# 7. API 2 — THE ODDS API CLIENT & MERGE PARTITE
# ==============================================================================
@st.cache_data(ttl=120, show_spinner=False)
def load_odds_api(sport_key: str, odds_key: str) -> list[dict]:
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
def load_matches_merged(league_id: int | None, season: int, odds_events: list[dict], api_key: str) -> list[dict]:
    collected: dict[str, dict] = {}
    today_dt = datetime.now(ROME_TZ).date()

    if api_key and league_id:
        for delta in range(-5, 14):
            d_iso = (today_dt + timedelta(days=delta)).isoformat()
            try:
                res = hl_get("/matches", json.dumps({"leagueId": league_id, "date": d_iso, "limit": 50}), api_key)
                for m in extract_rows(res):
                    mid = str(m.get("id") or f"{get_m_date(m)}_{norm_text(get_side_info(m, 'home')[0])}_{norm_text(get_side_info(m, 'away')[0])}")
                    collected[mid] = m
            except Exception:
                pass

        if len(collected) < 15:
            for off in (0, 100, 200):
                try:
                    res = hl_get("/matches", json.dumps({"leagueId": league_id, "season": season, "limit": 100, "offset": off}), api_key)
                    rows = extract_rows(res)
                    if not rows:
                        break
                    for m in rows:
                        mid = str(m.get("id") or f"{get_m_date(m)}_{norm_text(get_side_info(m, 'home')[0])}_{norm_text(get_side_info(m, 'away')[0])}")
                        collected[mid] = m
                except Exception:
                    break

    existing_keys = {
        (get_m_date(m), norm_text(get_side_info(m, "home")[0])[:8], norm_text(get_side_info(m, "away")[0])[:8])
        for m in collected.values()
    }
    for idx, ev in enumerate(odds_events or []):
        hn = str(ev.get("home_team") or "")
        an = str(ev.get("away_team") or "")
        ct = str(ev.get("commence_time") or "")
        d_iso = ct[:10]
        k = (d_iso, norm_text(hn)[:8], norm_text(an)[:8])
        if hn and an and k not in existing_keys:
            sid = f"odds_{idx}_{d_iso}"
            collected[sid] = {
                "id": sid,
                "date": ct,
                "homeTeam": {"name": hn, "id": ""},
                "awayTeam": {"name": an, "id": ""},
                "score": "-",
            }

    return list(collected.values())


@st.cache_data(ttl=300, show_spinner=False)
def load_standings_hl(league_id: int | None, season: int, api_key: str) -> list[dict]:
    if not api_key or not league_id:
        return []
    try:
        st_res = hl_get("/standings", json.dumps({"leagueId": league_id, "season": season}), api_key)
        groups = st_res.get("groups") or extract_rows(st_res)
        rows = []
        for g in groups:
            for r in g.get("standings") or []:
                t_obj = r.get("team") if isinstance(r.get("team"), dict) else {}
                tot = r.get("total") if isinstance(r.get("total"), dict) else r
                home_d = r.get("home") if isinstance(r.get("home"), dict) else {}
                away_d = r.get("away") if isinstance(r.get("away"), dict) else {}
                pg = int(to_num(tot.get("games")))
                gf = int(to_num(tot.get("scoredGoals")))
                gs = int(to_num(tot.get("receivedGoals")))
                gfc = int(to_num(home_d.get("scoredGoals")))
                gsc = int(to_num(home_d.get("receivedGoals")))
                gft = int(to_num(away_d.get("scoredGoals")))
                gst = int(to_num(away_d.get("receivedGoals")))
                rows.append(
                    {
                        "Pos": int(to_num(r.get("position"))) or len(rows) + 1,
                        "Squadra": t_obj.get("name") or "-",
                        "PG": pg,
                        "V": int(to_num(tot.get("wins"))),
                        "P": int(to_num(tot.get("draws"))),
                        "S": int(to_num(tot.get("loses"))),
                        "GF": gf,
                        "GS": gs,
                        "GF Casa": gfc,
                        "GS Casa": gsc,
                        "GF Trasf": gft,
                        "GS Trasf": gst,
                        "Media GF": round(gf / pg, 2) if pg > 0 else 0.0,
                        "Media GS": round(gs / pg, 2) if pg > 0 else 0.0,
                        "Pt": int(to_num(r.get("points"))),
                    }
                )
        rows.sort(key=lambda x: x["Pos"])
        return rows
    except Exception:
        return []


@st.cache_data(ttl=900, show_spinner=False)
def resolve_team_id(team_name: str, api_key: str) -> str:
    if not api_key or not team_name:
        return ""
    clean = re.sub(r"\b(AC|AS|FC|US|SS|ACF|SSC|Hellas)\b", "", team_name, flags=re.I).strip()
    for q in dict.fromkeys([team_name.strip(), clean]):
        if not q:
            continue
        try:
            res = hl_get("/teams", json.dumps({"name": q, "limit": 10}), api_key)
            rows = extract_rows(res)
            if rows:
                qn = norm_text(q)
                for r in rows:
                    if qn and qn in norm_text(r.get("name") or ""):
                        return str(r.get("id") or "")
                return str(rows[0].get("id") or "")
        except Exception:
            pass
    return ""


@st.cache_data(ttl=600, show_spinner=False)
def get_players_clean(team_id: str, team_name_lbl: str, league_name: str, api_key: str) -> list[dict]:
    if not api_key:
        return []
    tid = team_id or resolve_team_id(team_name_lbl, api_key)
    match_ids: list[str] = []

    if tid and str(tid).isdigit():
        tid_int = int(tid)
        try:
            l5 = hl_get("/last-five-games", json.dumps({"teamId": tid_int}), api_key)
            for m in extract_rows(l5):
                if m.get("id"):
                    match_ids.append(str(m["id"]))
        except Exception:
            pass

        if len(match_ids) < 3:
            for sp in ("homeTeamId", "awayTeamId"):
                try:
                    ms = hl_get("/matches", json.dumps({sp: tid_int, "limit": 12}), api_key)
                    rows = extract_rows(ms)
                    rows.sort(key=lambda x: get_m_date(x), reverse=True)
                    for m in rows:
                        if get_m_score(m) != "-" and m.get("id"):
                            s_id = str(m["id"])
                            if s_id not in match_ids:
                                match_ids.append(s_id)
                except Exception:
                    pass
    else:
        tid_int = -1

    p_map: dict[str, dict] = {}
    t_prefix = norm_text(team_name_lbl)[:6]

    for mid in match_ids[:3]:
        try:
            box = hl_get(f"/box-score/{mid}", "{}", api_key)
            for tb in (box.get("data") or []):
                t_obj = tb.get("team") if isinstance(tb.get("team"), dict) else {}
                tb_id_s = str(t_obj.get("id") or "")
                tb_nm_s = norm_text(t_obj.get("name") or "")
                if tid_int > 0 and tb_id_s != str(tid_int) and (not t_prefix or t_prefix not in tb_nm_s):
                    continue
                for p in tb.get("players") or []:
                    pi = p.get("player") if isinstance(p.get("player"), dict) else p
                    sb = p.get("statistics") if isinstance(p.get("statistics"), dict) else p
                    pid = str(pi.get("id") or p.get("id") or "")
                    pname = pi.get("fullName") or pi.get("name") or p.get("name") or "Giocatore"
                    role = str(p.get("position") or pi.get("position") or "-")
                    key = pid if pid and pid != "0" else norm_text(pname)
                    if key not in p_map:
                        p_map[key] = {
                            "id": pid,
                            "Giocatore": pname,
                            "Ruolo": role,
                            "PG": 0,
                            "Minuti": 0,
                            "Gol Fatti": 0,
                            "Gol Subiti": 0,
                            "Assist": 0,
                            "Tiri": 0,
                            "In Porta": 0,
                            "Gialli": 0,
                            "Rossi": 0,
                        }
                    rec = p_map[key]
                    mins = int(to_num(p.get("minutesPlayed") if p.get("minutesPlayed") is not None else sb.get("minutesPlayed")))
                    if mins > 0:
                        rec["PG"] += 1
                    rec["Minuti"] += mins
                    rec["Gol Fatti"] += int(to_num(sb.get("goalsScored") if sb.get("goalsScored") is not None else sb.get("goals")))
                    if is_goalkeeper(role):
                        rec["Gol Subiti"] += int(to_num(sb.get("goalsConceded")))
                    rec["Assist"] += int(to_num(sb.get("assists")))
                    rec["Tiri"] += int(to_num(sb.get("shotsTotal")))
                    rec["In Porta"] += int(to_num(sb.get("shotsOnTarget")))
                    rec["Gialli"] += int(to_num(sb.get("yellowCards") if sb.get("yellowCards") is not None else sb.get("cardsYellow")))
                    rec["Rossi"] += int(to_num(sb.get("redCards") if sb.get("redCards") is not None else sb.get("cardsRed")))
        except Exception:
            pass

    if not p_map and match_ids:
        try:
            lu = hl_get(f"/lineups/{match_ids[0]}", "{}", api_key)
            for side_k in ("homeTeam", "awayTeam"):
                t_obj = lu.get(side_k) if isinstance(lu.get(side_k), dict) else {}
                if (tid_int > 0 and str(t_obj.get("id") or "") == str(tid_int)) or (
                    t_prefix and t_prefix in norm_text(t_obj.get("name") or "")
                ):
                    all_p = []
                    for r in t_obj.get("initialLineup") or []:
                        if isinstance(r, list):
                            all_p.extend(r)
                        elif isinstance(r, dict):
                            all_p.append(r)
                    all_p.extend(t_obj.get("substitutes") or [])
                    for pl in all_p:
                        pname = pl.get("name") or "Giocatore"
                        k = norm_text(pname)
                        if k not in p_map:
                            p_map[k] = {
                                "id": str(pl.get("id") or ""),
                                "Giocatore": pname,
                                "Ruolo": str(pl.get("position") or "-"),
                                "PG": 1,
                                "Minuti": 0,
                                "Gol Fatti": 0,
                                "Gol Subiti": 0,
                                "Assist": 0,
                                "Tiri": 0,
                                "In Porta": 0,
                                "Gialli": 0,
                                "Rossi": 0,
                            }
        except Exception:
            pass

    if not p_map and team_name_lbl:
        try:
            pres = hl_get("/players", json.dumps({"name": team_name_lbl.split()[0], "limit": 15}), api_key)
            for pl in extract_rows(pres):
                pid = str(pl.get("id") or "")
                pname = pl.get("fullName") or pl.get("name") or "Giocatore"
                role = str(pl.get("position") or "-")
                k = pid if pid and pid != "0" else norm_text(pname)
                if k not in p_map:
                    p_map[k] = {
                        "id": pid,
                        "Giocatore": pname,
                        "Ruolo": role,
                        "PG": 0,
                        "Minuti": 0,
                        "Gol Fatti": 0,
                        "Gol Subiti": 0,
                        "Assist": 0,
                        "Tiri": 0,
                        "In Porta": 0,
                        "Gialli": 0,
                        "Rossi": 0,
                    }
        except Exception:
            pass

    out = []
    for rec in list(p_map.values())[:25]:
        pid = rec.pop("id", "")
        role = rec["Ruolo"]
        if pid and pid.isdigit() and int(pid) > 0:
            try:
                pst = hl_get(f"/players/{pid}/statistics", "{}", api_key)
                p_objs = extract_rows(pst)
                p_obj = p_objs[0] if p_objs else (pst if isinstance(pst, dict) else {})
                per_comp = p_obj.get("perCompetition") or []
                if isinstance(per_comp, list) and per_comp:
                    exact_league = [
                        c for c in per_comp
                        if league_name and norm_text(league_name) in norm_text(c.get("league") or c.get("competition") or "")
                    ]
                    target_entries = exact_league[:1] if exact_league else per_comp[:1]
                    for e in target_entries:
                        rec["PG"] = int(to_num(e.get("gamesPlayed"))) or rec["PG"]
                        rec["Minuti"] = int(to_num(e.get("minutesPlayed"))) or rec["Minuti"]
                        rec["Gol Fatti"] = int(to_num(e.get("goals"))) or rec["Gol Fatti"]
                        rec["Gol Subiti"] = int(to_num(e.get("goalsConceded"))) if is_goalkeeper(role) else 0
                        rec["Assist"] = int(to_num(e.get("assists"))) or rec["Assist"]
                        rec["Gialli"] = int(to_num(e.get("yellowCards"))) or rec["Gialli"]
                        rec["Rossi"] = int(to_num(e.get("redCards")) + to_num(e.get("secondYellowCards"))) or rec["Rossi"]
            except Exception:
                pass
        if not is_goalkeeper(role):
            rec["Gol Subiti"] = 0
        rec["Tot. Cartellini"] = rec["Gialli"] + rec["Rossi"]
        out.append(rec)

    out.sort(key=lambda x: (x["Minuti"], x["PG"]), reverse=True)
    return out


@st.cache_data(ttl=300, show_spinner=False)
def get_team_stats_summary(team_id: str, team_name_lbl: str, standings_row: dict, api_key: str) -> dict:
    pg = max(1, int(to_num(standings_row.get("PG")))) if standings_row else 10
    gf_tot = to_num(standings_row.get("GF")) if standings_row else 0.0
    gs_tot = to_num(standings_row.get("GS")) if standings_row else 0.0
    avg_gf = round(gf_tot / pg, 2)
    avg_gs = round(gs_tot / pg, 2)

    corners_list, shots_list, sot_list, cards_list = [], [], [], []
    tid = team_id or resolve_team_id(team_name_lbl, api_key)
    t_prefix = norm_text(team_name_lbl)[:6]

    if api_key and tid and str(tid).isdigit():
        try:
            ms = hl_get("/matches", json.dumps({"homeTeamId": int(tid), "limit": 8}), api_key)
            for m in extract_rows(ms):
                if get_m_score(m) != "-" and m.get("id"):
                    try:
                        st_res = hl_get(f"/statistics/{m['id']}", "{}", api_key)
                        for entry in extract_rows(st_res):
                            t_obj = entry.get("team") if isinstance(entry.get("team"), dict) else {}
                            if str(t_obj.get("id") or "") == str(tid) or (t_prefix and t_prefix in norm_text(t_obj.get("name") or "")):
                                for s in entry.get("statistics") or []:
                                    nm = norm_text(s.get("displayName") or s.get("name") or "")
                                    val = to_num(s.get("value"))
                                    if "corner" in nm:
                                        corners_list.append(val)
                                    elif "on target" in nm or "in porta" in nm:
                                        sot_list.append(val)
                                    elif "shot" in nm or "tir" in nm:
                                        shots_list.append(val)
                                    elif "yellow" in nm or "card" in nm or "cartellin" in nm:
                                        cards_list.append(val)
                    except Exception:
                        pass
        except Exception:
            pass

    avg_corners = round(sum(corners_list) / len(corners_list), 2) if corners_list else round(4.2 + avg_gf * 0.8, 2)
    avg_shots = round(sum(shots_list) / len(shots_list), 2) if shots_list else round(10.5 + avg_gf * 2.2, 2)
    avg_sot = round(sum(sot_list) / len(sot_list), 2) if sot_list else round(3.4 + avg_gf * 1.1, 2)
    avg_cards = round(sum(cards_list) / len(cards_list), 2) if cards_list else 1.8
    over05_prob = min(96.0, round(100.0 * (1.0 - (2.71828 ** (-max(0.2, avg_gf)))), 1))

    return {
        "Squadra": team_name_lbl or standings_row.get("Squadra") or "-",
        "Media Gol Fatti": avg_gf,
        "Media Gol Subiti": avg_gs,
        "Stima Over 0.5 %": over05_prob,
        "Media Corner": avg_corners,
        "Media Tiri": avg_shots,
        "Media In Porta": avg_sot,
        "Media Cartellini": avg_cards,
    }


# ==============================================================================
# 8. METEO & API 3 — GROQ IA (STATISTICHE INNANZITUTTO + QUOTA ACCANTO)
# ==============================================================================
@st.cache_data(ttl=300, show_spinner=False)
def load_weather(home_team: str, d_str: str) -> dict:
    low = norm_text(home_team)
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


def ask_groq_stats_and_odd(prompt: str, groq_key: str) -> str:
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
                        "Sei un analista calcistico e statistico. Rispondi in italiano in modo chiaro, diretto e coerente. "
                        "REGOLA: prima valuta tutte le statistiche (classifica, gol fatti/subiti casa/trasferta, "
                        "medie gol/over 0.5/corner/tiri/cartellini, H2H, giocatori, meteo) per individuare il risultato/pronostico "
                        "più probabile. Metti SEMPRE accanto all'analisi e a ciascun pronostico la quota corrispondente "
                        "e la % stimata, senza filtrare o scartare quote alte o basse."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=1100,
        )
        return out.choices[0].message.content or "Nessuna risposta generata."
    except Exception as exc:
        return f"⚠️ Errore Groq IA: {exc}"


def build_statistical_picks(hs: dict, as_: dict, hn: str, an: str, match_odds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    picks: List[Dict[str, Any]] = []
    tot_gf = to_num(hs.get("Media Gol Fatti")) + to_num(as_.get("Media Gol Fatti"))
    tot_corners = to_num(hs.get("Media Corner")) + to_num(as_.get("Media Corner"))
    tot_sot = to_num(hs.get("Media In Porta")) + to_num(as_.get("Media In Porta"))

    if to_num(hs.get("Stima Over 0.5 %")) >= 65.0:
        picks.append(
            {
                "Mercato": "Over 0.5 Squadra",
                "Selezione": f"{hn} Over 0.5 Gol",
                "Prob. Stimata %": to_num(hs.get("Stima Over 0.5 %")),
                "Quota Rif.": "-",
                "Motivo Statistico": f"Media GF {hn}: {hs.get('Media Gol Fatti')}",
            }
        )
    if to_num(as_.get("Stima Over 0.5 %")) >= 65.0:
        picks.append(
            {
                "Mercato": "Over 0.5 Squadra",
                "Selezione": f"{an} Over 0.5 Gol",
                "Prob. Stimata %": to_num(as_.get("Stima Over 0.5 %")),
                "Quota Rif.": "-",
                "Motivo Statistico": f"Media GF {an}: {as_.get('Media Gol Fatti')}",
            }
        )
    if tot_gf >= 2.2:
        p_ov15 = min(92.0, round(58.0 + (tot_gf - 2.2) * 14.0, 1))
        picks.append(
            {
                "Mercato": "Over/Under Gol",
                "Selezione": "Over 1.5 Gol",
                "Prob. Stimata %": p_ov15,
                "Quota Rif.": "-",
                "Motivo Statistico": f"Somma medie gol: {tot_gf:.2f}",
            }
        )
    if tot_corners >= 9.0:
        p_cor = min(88.0, round(60.0 + (tot_corners - 9.0) * 6.0, 1))
        picks.append(
            {
                "Mercato": "Calci d'Angolo",
                "Selezione": "Over 8.5 Corner",
                "Prob. Stimata %": p_cor,
                "Quota Rif.": "-",
                "Motivo Statistico": f"Corner medi totali: {tot_corners:.2f}",
            }
        )
    if tot_sot >= 8.0:
        p_sot = min(87.0, round(61.0 + (tot_sot - 8.0) * 5.0, 1))
        picks.append(
            {
                "Mercato": "Tiri in Porta",
                "Selezione": "Over 7.5 Tiri in Porta",
                "Prob. Stimata %": p_sot,
                "Quota Rif.": "-",
                "Motivo Statistico": f"Tiri in porta medi totali: {tot_sot:.2f}",
            }
        )

    for m_o in match_odds or []:
        for blk in m_o.get("odds", []) or []:
            mkt = blk.get("market", "Mercato")
            bm = blk.get("bookmakerName", "Bookmaker")
            for v in blk.get("values", []) or []:
                odd_val = to_num(v.get("odd"))
                if odd_val > 1.01:
                    picks.append(
                        {
                            "Mercato": mkt,
                            "Selezione": str(v.get("value", "")),
                            "Prob. Stimata %": prob_pct(odd_val),
                            "Quota Rif.": f"{odd_val:.2f}",
                            "Motivo Statistico": f"Quota {bm}",
                        }
                    )

    picks.sort(key=lambda x: x["Prob. Stimata %"], reverse=True)
    return picks


# ==============================================================================
# 9. SIDEBAR FILTRI (SENZA MOSTRARE KEY) & SELETTORI PRINCIPALI
# ==============================================================================
with st.sidebar:
    st.title("⚙️ Filtri QuotaRadar")
    st.caption("Le chiavi API vengono lette solo da Secrets / ambiente.")
    st.write("Highlightly:", "✅ Configurata" if HIGHLIGHTLY_API_KEY else "⚠️ Non configurata")
    st.write("The Odds API:", "✅ Configurata" if ODDS_API_KEY else "⚠️ Non configurata")
    st.write("Groq IA:", "✅ Configurata" if GROQ_API_KEY else "⚠️ Non configurata")
    st.divider()
    state_filter = st.multiselect("Filtra stati partita", options=MATCH_STATES, default=[])

render_banner()

SINGLE_SECTIONS = [
    "1. Prossime Partite",
    "2. Quote Complete",
    "3. Giocatori Casa & Ospite",
    "4. Medie Statistiche",
    "5. Classifica",
    "6. Scontri Diretti (H2H)",
    "7. Eventi Giocabili",
    "8. Meteo Giornata",
    "9. Pronostico IA (Statistiche + Quota)",
]

st.markdown('<div class="qr-box"><div class="qr-box-title">🎛️ Campionato & Sezione Singola</div>', unsafe_allow_html=True)
c1, c2, c3 = st.columns([1.4, 2.2, 0.7])
with c1:
    comp_opts = [x[0] for x in COMPETITIONS] + ["Altro..."]
    sel_comp = st.selectbox("Campionato", options=comp_opts, index=0, key="qr_comp_3api")
with c2:
    sel_sec = st.selectbox("Sezione", options=SINGLE_SECTIONS, index=0, key="qr_sec_3api")
with c3:
    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
    if st.button("🔄 Aggiorna", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

cust_c, cust_l = "", ""
if sel_comp == "Altro...":
    a1, a2 = st.columns(2)
    with a1:
        cust_c = st.text_input("Nazione", value="Italy")
    with a2:
        cust_l = st.text_input("Campionato", value="Serie A")
st.markdown("</div>", unsafe_allow_html=True)

if sel_comp == "Altro...":
    t_country, t_league, odds_key = cust_c.strip(), cust_l.strip(), "soccer_italy_serie_a"
else:
    _, t_country, t_league, odds_key = next(x for x in COMPETITIONS if x[0] == sel_comp)

lg_info = resolve_league(t_country, t_league, HIGHLIGHTLY_API_KEY)
lg_id = lg_info.get("id")
lg_season = lg_info.get("season") or datetime.now(ROME_TZ).year
odds_events = load_odds_api(odds_key, ODDS_API_KEY)
all_matches = load_matches_merged(lg_id, lg_season, odds_events, HIGHLIGHTLY_API_KEY)
if state_filter:
    all_matches = [m for m in all_matches if get_m_state(m) in state_filter]
standings_rows = load_standings_hl(lg_id, lg_season, HIGHLIGHTLY_API_KEY)

today_iso = datetime.now(ROME_TZ).date().isoformat()
upcoming_matches = sorted(
    [m for m in all_matches if (get_m_date(m) or "9999-12-31") >= today_iso],
    key=lambda x: get_m_date(x) or "9999-12-31",
)
match_pool = upcoming_matches if upcoming_matches else sorted(all_matches, key=lambda x: get_m_date(x) or "9999-12-31")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Campionato", lg_info.get("name") or t_league)
k2.metric("Paese", lg_info.get("country") or t_country or "Internazionale")
k3.metric("Stagione", str(lg_season))
k4.metric("Prossime Partite", str(len(upcoming_matches)))


# ==============================================================================
# 1. PROSSIME PARTITE
# ==============================================================================
if sel_sec == "1. Prossime Partite":
    st.markdown('<div class="qr-box"><div class="qr-box-title">📅 Prossime Partite</div>', unsafe_allow_html=True)
    rows = []
    for m in upcoming_matches[:25]:
        hn, _ = get_side_info(m, "home")
        an, _ = get_side_info(m, "away")
        if hn or an:
            rows.append(
                {
                    "Data": get_m_date(m),
                    "Ora": get_m_time(m) or "-",
                    "Casa": hn,
                    "Trasferta": an,
                    "Stato": get_m_state(m),
                }
            )
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna prossima partita trovata.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 2. QUOTE COMPLETE (SENZA FILTRI SU QUOTA ALTA O BASSA)
# ==============================================================================
elif sel_sec == "2. Quote Complete":
    st.markdown('<div class="qr-box"><div class="qr-box-title">💰 Quote Complete</div>', unsafe_allow_html=True)
    bk_q = st.text_input("Filtra per Bookmaker (opzionale)", value="")
    all_q = []
    for ev in odds_events:
        m_lbl = f"{ev.get('home_team', '')} vs {ev.get('away_team', '')}"
        dt_lbl = str(ev.get("commence_time", ""))[:16].replace("T", " ")
        for bk in ev.get("bookmakers", []):
            bk_name = bk.get("title", "")
            if bk_q.strip() and bk_q.strip().lower() not in bk_name.lower():
                continue
            for mkt in bk.get("markets", []):
                m_key = mkt.get("key", "")
                for oc in mkt.get("outcomes", []):
                    val_q = to_num(oc.get("price"))
                    if val_q > 1.0:
                        pt = f" ({oc.get('point')})" if oc.get("point") is not None else ""
                        all_q.append(
                            {
                                "Partita": m_lbl,
                                "Mercato": m_key.upper(),
                                "Selezione": f"{oc.get('name')}{pt}",
                                "Quota": round(val_q, 2),
                                "Prob. Impl. %": prob_pct(val_q),
                                "Bookmaker": bk_name,
                                "Data/Ora": dt_lbl,
                            }
                        )
    if all_q:
        st.dataframe(pd.DataFrame(all_q), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna quota disponibile al momento.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 3. GIOCATORI CASA & OSPITE
# ==============================================================================
elif sel_sec == "3. Giocatori Casa & Ospite":
    st.markdown('<div class="qr-box"><div class="qr-box-title">👥 Giocatori Casa & Ospite (PG, Minuti, Gol Fatti/Subiti, Assist, Tiri, Cartellini)</div>', unsafe_allow_html=True)
    if not match_pool:
        st.info("Nessuna partita disponibile.")
    else:
        m_map = {
            f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
                get_side_info(m, "home")[0],
                get_side_info(m, "home")[1],
                get_side_info(m, "away")[0],
                get_side_info(m, "away")[1],
            )
            for m in match_pool[:20]
        }
        chosen = st.selectbox("Seleziona partita", options=list(m_map.keys()))
        hn, hid, an, aid = m_map[chosen]

        c_left, c_right = st.columns(2)
        with c_left:
            st.markdown(f"#### 🏠 {hn}")
            hp = get_players_clean(hid, hn, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY)
            if hp:
                st.dataframe(pd.DataFrame(hp), use_container_width=True, hide_index=True)
            else:
                st.info("Giocatori casa non disponibili per questo match.")
        with c_right:
            st.markdown(f"#### ✈️ {an}")
            ap = get_players_clean(aid, an, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY)
            if ap:
                st.dataframe(pd.DataFrame(ap), use_container_width=True, hide_index=True)
            else:
                st.info("Giocatori ospite non disponibili per questo match.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 4. MEDIE STATISTICHE
# ==============================================================================
elif sel_sec == "4. Medie Statistiche":
    st.markdown('<div class="qr-box"><div class="qr-box-title">📊 Medie Statistiche (Gol, Over 0.5 Casa/Ospite, Corner, Tiri Totali & In Porta, Cartellini)</div>', unsafe_allow_html=True)
    if match_pool:
        m_map = {
            f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
                get_side_info(m, "home")[0],
                get_side_info(m, "home")[1],
                get_side_info(m, "away")[0],
                get_side_info(m, "away")[1],
            )
            for m in match_pool[:20]
        }
        chosen = st.selectbox("Seleziona partita per medie squadre", options=list(m_map.keys()))
        hn, hid, an, aid = m_map[chosen]

        h_st = next((r for r in standings_rows if norm_text(hn)[:6] in norm_text(r.get("Squadra") or "")), {})
        a_st = next((r for r in standings_rows if norm_text(an)[:6] in norm_text(r.get("Squadra") or "")), {})

        hs = get_team_stats_summary(hid, hn, h_st, HIGHLIGHTLY_API_KEY)
        as_ = get_team_stats_summary(aid, an, a_st, HIGHLIGHTLY_API_KEY)

        df_m = pd.DataFrame([hs, as_])
        st.dataframe(df_m, use_container_width=True, hide_index=True)
        st.bar_chart(df_m.set_index("Squadra")[["Media Gol Fatti", "Media Gol Subiti", "Media Corner", "Media In Porta", "Media Cartellini"]], height=290)

        m1_s, m2_s, m3_s, m4_s = st.columns(4)
        m1_s.metric("Corner Medi Totali", f"{hs['Media Corner'] + as_['Media Corner']:.2f}")
        m2_s.metric("Tiri Totali Medi", f"{hs['Media Tiri'] + as_['Media Tiri']:.2f}")
        m3_s.metric("Tiri in Porta Medi", f"{hs['Media In Porta'] + as_['Media In Porta']:.2f}")
        m4_s.metric("Cartellini Medi Totali", f"{hs['Media Cartellini'] + as_['Media Cartellini']:.2f}")
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 5. CLASSIFICA
# ==============================================================================
elif sel_sec == "5. Classifica":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🏆 Classifica</div>', unsafe_allow_html=True)
    if standings_rows:
        df_cl = pd.DataFrame(standings_rows)[["Pos", "Squadra", "PG", "V", "P", "S", "GF", "GS", "GF Casa", "GS Casa", "GF Trasf", "GS Trasf", "Pt"]]
        st.dataframe(df_cl, use_container_width=True, hide_index=True)
    else:
        st.info("Classifica non disponibile al momento.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 6. SCONTRI DIRETTI (H2H)
# ==============================================================================
elif sel_sec == "6. Scontri Diretti (H2H)":
    st.markdown('<div class="qr-box"><div class="qr-box-title">⚔️ Scontri Diretti (H2H)</div>', unsafe_allow_html=True)
    if match_pool:
        m_map = {
            f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
                get_side_info(m, "home")[0],
                get_side_info(m, "home")[1],
                get_side_info(m, "away")[0],
                get_side_info(m, "away")[1],
            )
            for m in match_pool[:20]
        }
        chosen = st.selectbox("Seleziona partita", options=list(m_map.keys()))
        hn, hid, an, aid = m_map[chosen]
        h_id_res = hid or resolve_team_id(hn, HIGHLIGHTLY_API_KEY)
        a_id_res = aid or resolve_team_id(an, HIGHLIGHTLY_API_KEY)
        if HIGHLIGHTLY_API_KEY and h_id_res and a_id_res:
            try:
                h2h_res = hl_get("/head-to-head", json.dumps({"homeTeamId": int(h_id_res), "awayTeamId": int(a_id_res)}), HIGHLIGHTLY_API_KEY)
                h2h_rows = extract_rows(h2h_res)
                if h2h_rows:
                    parsed = [
                        {
                            "Data": get_m_date(x),
                            "Partita": f"{get_side_info(x, 'home')[0]} vs {get_side_info(x, 'away')[0]}",
                            "Risultato": get_m_score(x),
                        }
                        for x in h2h_rows
                    ]
                    st.dataframe(pd.DataFrame(parsed), use_container_width=True, hide_index=True)
                else:
                    st.info("Nessun precedente H2H restituito per queste due squadre.")
            except HLAPIError as err:
                st.info(f"H2H non disponibile: {err}")
        else:
            st.info("Dati H2H non disponibili per questo confronto.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 7. EVENTI GIOCABILI
# ==============================================================================
elif sel_sec == "7. Eventi Giocabili":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🎲 Eventi Giocabili (Gol/NoGol, Over/Under, Over 0.5 Casa/Ospite, Corner, Tiri, Cartellini)</div>', unsafe_allow_html=True)
    ev_choice = st.selectbox(
        "Evento",
        options=[
            "Gol / NoGol & Over/Under Gol",
            "Over 0.5 Casa / Over 0.5 Ospite",
            "Calci d'Angolo Casa / Ospite / Totali",
            "Tiri Totali & Tiri in Porta",
            "1X2 & Doppia Chance",
            "1° Tempo (Esito / Gol)",
            "Cartellini",
        ],
    )
    if match_pool:
        m_opts = [f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}" for m in match_pool[:20]]
        picked_match = st.selectbox("Partita", options=m_opts)
        if st.button("⚡ Genera Miglior Opzione Evento + Quota Accanto"):
            prompt = (
                f"Competizione: {lg_info.get('name')}. Partita: {picked_match}. Evento: {ev_choice}.\n"
                "Basati sulle statistiche e indica il risultato/opzione più probabile su questo evento, "
                "la % stimata e la quota corrispondente accanto senza filtrare quote alte o basse."
            )
            with st.spinner("Calcolo in corso..."):
                st.markdown(f'<div class="qr-box"><div class="qr-box-title">📌 Esito Evento: {ev_choice}</div>{ask_groq_stats_and_odd(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 8. METEO GIORNATA
# ==============================================================================
elif sel_sec == "8. Meteo Giornata":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🌤️ Meteo Giornata</div>', unsafe_allow_html=True)
    if match_pool:
        m_dict = {
            f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
                get_side_info(m, "home")[0],
                get_m_date(m),
            )
            for m in match_pool[:20]
        }
        p_m = st.selectbox("Partita", options=list(m_dict.keys()))
        hn, d_m = m_dict[p_m]
        w = load_weather(hn, d_m)
        w1, w2, w3, w4 = st.columns(4)
        w1.metric("Città / Stadio", w["citta"])
        w2.metric("Temp. Min / Max", f"{w['tmin']}° / {w['tmax']}°C")
        w3.metric("Pioggia", f"{w['pioggia']} mm")
        w4.metric("Vento Max", f"{w['vento']} km/h")
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 9. PRONOSTICO IA (STATISTICHE INNANZITUTTO + QUOTA ACCANTO)
# ==============================================================================
elif sel_sec == "9. Pronostico IA (Statistiche + Quota)":
    st.markdown('<div class="qr-box"><div class="qr-box-title">🧠 Pronostico IA (Analisi Statistica + Quota Accanto)</div>', unsafe_allow_html=True)
    if match_pool:
        m_info = {
            f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
                get_side_info(m, "home")[0],
                get_side_info(m, "home")[1],
                get_side_info(m, "away")[0],
                get_side_info(m, "away")[1],
                get_m_date(m),
            )
            for m in match_pool[:20]
        }
        sel_p = st.selectbox("Seleziona partita", options=list(m_info.keys()))
        hn, hid, an, aid, d_m = m_info[sel_p]

        h_stand = next((r for r in standings_rows if norm_text(hn)[:6] in norm_text(r.get("Squadra") or "")), {})
        a_stand = next((r for r in standings_rows if norm_text(an)[:6] in norm_text(r.get("Squadra") or "")), {})
        hs = get_team_stats_summary(hid, hn, h_stand, HIGHLIGHTLY_API_KEY)
        as_ = get_team_stats_summary(aid, an, a_stand, HIGHLIGHTLY_API_KEY)
        w = load_weather(hn, d_m)

        available_odds = []
        for ev in odds_events:
            if norm_text(hn)[:5] in norm_text(ev.get("home_team") or "") and norm_text(an)[:5] in norm_text(ev.get("away_team") or ""):
                for bk in ev.get("bookmakers", [])[:4]:
                    for mkt in bk.get("markets", []):
                        for oc in mkt.get("outcomes", []):
                            pr = to_num(oc.get("price"))
                            if pr > 1.0:
                                pt = f" ({oc.get('point')})" if oc.get("point") is not None else ""
                                available_odds.append(f"{mkt.get('key')} {oc.get('name')}{pt} @ {pr:.2f} [{bk.get('title')}]")

        stat_picks = build_statistical_picks(hs, as_, hn, an, [])
        if stat_picks:
            df_sp = pd.DataFrame(stat_picks)
            st.markdown("#### 📈 Segnali Statistici Calcolati")
            st.dataframe(df_sp, use_container_width=True, hide_index=True)
            st.bar_chart(df_sp.set_index("Selezione")[["Prob. Stimata %"]], height=250)

        if st.button("🎯 Genera Pronostico da Statistiche con Quota Accanto"):
            prompt = (
                f"Campionato: {lg_info.get('name')} (Stagione {lg_season}). Partita: {hn} vs {an} in data {d_m}.\n"
                f"Classifica/Dati {hn}: {h_stand if h_stand else 'N/D'} | Medie: {hs}\n"
                f"Classifica/Dati {an}: {a_stand if a_stand else 'N/D'} | Medie: {as_}\n"
                f"Meteo {w['citta']}: min {w['tmin']}°C, max {w['tmax']}°C, pioggia {w['pioggia']} mm, vento {w['vento']} km/h.\n"
                f"Quote disponibili (tutte, senza filtro): {available_odds[:14] if available_odds else 'Stima quota realistica dai mercati'}.\n"
                "Prima analizza le statistiche per determinare il risultato/pronostico più probabile e coerente; "
                "accanto all'analisi e a ogni pronostico (esito, gol/nogol, over/under, over 0.5 casa/ospite, corner, tiri) "
                "indica sempre la quota e la % stimata senza filtrare quote alte o basse."
            )
            with st.spinner("Elaborazione pronostico da statistiche e quota..."):
                st.markdown(f'<div class="qr-box"><div class="qr-box-title">✅ Pronostico & Quota per {hn} vs {an}</div>{ask_groq_stats_and_odd(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)

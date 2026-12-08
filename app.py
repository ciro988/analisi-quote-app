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
    page_title="QuotaRadar — Risultati Precedenti, Giocatori, Eventi & IA",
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
            max-width: 1340px;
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
            font-size: 1.85rem;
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
            font-size: 1.08rem;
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
# 3. BANNER + OROLOGIO REAL-TIME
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
                    <p class="qr-sub">Risultati precedenti, statistiche giocatori nei match (ammonizioni, espulsioni, tiri totali & in porta), statistiche rosa, pronostici per evento con quota & pronostico IA.</p>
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
# 4. COSTANTI & UTILITY
# ==============================================================================
COMPETITIONS = [
    ("Serie A", "Italy", "Serie A", "soccer_italy_serie_a"),
    ("Premier League", "England", "Premier League", "soccer_epl"),
    ("La Liga", "Spain", "La Liga", "soccer_spain_la_liga"),
    ("Bundesliga", "Germany", "Bundesliga", "soccer_germany_bundesliga"),
    ("Ligue 1", "France", "Ligue 1", "soccer_france_ligue_one"),
    ("Champions League", "", "Champions League", "soccer_uefa_champs_league"),
]


def to_num(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"-?\d+(\.\d+)?", str(val).replace(",", "."))
    return float(m.group(0)) if m else 0.0


def prob_to_odd(prob_pct: float) -> float:
    p = max(1.0, min(99.0, float(prob_pct)))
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
# 5. CLIENT HIGHLIGHTLY & THE ODDS API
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
        raise HLAPIError(f"HTTP {resp.status_code} su {url}: {resp.text[:140]}")
    except requests.RequestException as exc:
        raise HLAPIError(f"Errore rete su {url}: {exc}") from exc


def extract_rows(payload: Any) -> list:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for k in ("data", "matches", "fixtures", "items", "results", "players", "teams", "leagues", "standings", "lineups"):
        v = payload.get(k)
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            for sk in ("data", "items", "list", "matches", "standings", "players"):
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


def get_m_score(match: dict) -> str:
    if not isinstance(match, dict):
        return "-"
    st_obj = match.get("state")
    if isinstance(st_obj, dict) and isinstance(st_obj.get("score"), dict):
        sc = st_obj["score"]
        if sc.get("current"):
            return str(sc["current"])
        if sc.get("home") is not None and sc.get("away") is not None:
            return f"{sc['home']} - {sc['away']}"
    for k in ("score", "result", "ftScore", "fullTimeScore"):
        v = match.get(k)
        if isinstance(v, dict) and v.get("home") is not None and v.get("away") is not None:
            return f"{v['home']} - {v['away']}"
        if isinstance(v, str) and v and v != "-":
            return v
    hg = match.get("homeGoals") if match.get("homeGoals") is not None else match.get("homeScore")
    ag = match.get("awayGoals") if match.get("awayGoals") is not None else match.get("awayScore")
    if hg is not None and ag is not None:
        return f"{hg} - {ag}"
    return "-"


def parse_score_tuple(score_str: str) -> Optional[Tuple[int, int]]:
    parts = re.findall(r"\d+", str(score_str or ""))
    if len(parts) >= 2:
        return int(parts[0]), int(parts[1])
    return None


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
        for delta in range(-15, 14):
            d_iso = (today_dt + timedelta(days=delta)).isoformat()
            try:
                res = hl_get("/matches", json.dumps({"leagueId": league_id, "date": d_iso, "limit": 50}), api_key)
                for m in extract_rows(res):
                    mid = str(m.get("id") or f"{get_m_date(m)}_{norm_text(get_side_info(m, 'home')[0])}_{norm_text(get_side_info(m, 'away')[0])}")
                    collected[mid] = m
            except Exception:
                pass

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


@st.cache_data(ttl=900, show_spinner=False)
def resolve_team_id(team_name: str, api_key: str) -> str:
    if not api_key or not team_name:
        return ""
    clean = re.sub(r"\b(AC|AS|FC|US|SS|ACF|SSC|Hellas|Calcio)\b", "", team_name, flags=re.I).strip()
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


# ==============================================================================
# 6. RISULTATI PRECEDENTI & STATISTICHE GIOCATORI (PER MATCH GIOCATO + ROSA)
# ==============================================================================
def _collect_players_from_box_block(
    tb: Dict[str, Any],
    m_date: str,
    match_lbl: str,
    match_player_logs: List[Dict[str, Any]],
    squad_acc: Dict[str, Dict[str, Any]],
) -> None:
    for p in tb.get("players") or []:
        if not isinstance(p, dict):
            continue
        pi = p.get("player") if isinstance(p.get("player"), dict) else p
        sb = p.get("statistics") if isinstance(p.get("statistics"), dict) else p
        pid = str(pi.get("id") or p.get("id") or "")
        pname = pi.get("fullName") or pi.get("name") or p.get("name") or "Giocatore"
        role = str(p.get("position") or pi.get("position") or "-")
        mins = int(to_num(p.get("minutesPlayed") if p.get("minutesPlayed") is not None else sb.get("minutesPlayed")))
        goals = int(to_num(sb.get("goalsScored") if sb.get("goalsScored") is not None else sb.get("goals")))
        assists = int(to_num(sb.get("assists")))
        shots = int(to_num(sb.get("shotsTotal")))
        sot = int(to_num(sb.get("shotsOnTarget")))
        yc = int(to_num(sb.get("yellowCards") if sb.get("yellowCards") is not None else sb.get("cardsYellow")))
        rc = int(to_num(sb.get("redCards") if sb.get("redCards") is not None else sb.get("cardsRed")))

        match_player_logs.append(
            {
                "Data": m_date,
                "Partita": match_lbl,
                "Giocatore": pname,
                "Ruolo": role,
                "Min": mins,
                "Gol": goals,
                "Assist": assists,
                "Tiri": shots,
                "In Porta": sot,
                "Ammonizioni": yc,
                "Espulsioni": rc,
            }
        )

        key = pid if pid and pid != "0" else norm_text(pname)
        if key:
            if key not in squad_acc:
                squad_acc[key] = {
                    "id": pid,
                    "Giocatore": pname,
                    "Ruolo": role,
                    "PG": 0,
                    "Minuti": 0,
                    "Gol": 0,
                    "Assist": 0,
                    "Tiri": 0,
                    "In Porta": 0,
                    "Ammonizioni": 0,
                    "Espulsioni": 0,
                }
            acc = squad_acc[key]
            acc["PG"] += 1
            acc["Minuti"] += mins
            acc["Gol"] += goals
            acc["Assist"] += assists
            acc["Tiri"] += shots
            acc["In Porta"] += sot
            acc["Ammonizioni"] += yc
            acc["Espulsioni"] += rc


@st.cache_data(ttl=300, show_spinner=False)
def get_previous_matches_and_player_logs(
    team_id: str,
    team_name_lbl: str,
    league_name: str,
    api_key: str,
    fallback_matches_json: str = "[]",
    max_matches: int = 6,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    tid = team_id or (resolve_team_id(team_name_lbl, api_key) if api_key else "")
    tid_int = int(tid) if (tid and str(tid).isdigit()) else -1

    raw_matches: Dict[str, Dict[str, Any]] = {}

    if api_key and tid_int > 0:
        try:
            l5 = hl_get("/last-five-games", json.dumps({"teamId": tid_int}), api_key)
            for m in extract_rows(l5):
                if m.get("id"):
                    raw_matches[str(m["id"])] = m
        except Exception:
            pass
        for sp in ("homeTeamId", "awayTeamId"):
            try:
                ms = hl_get("/matches", json.dumps({sp: tid_int, "limit": 15}), api_key)
                for m in extract_rows(ms):
                    if m.get("id") and str(m["id"]) not in raw_matches:
                        raw_matches[str(m["id"])] = m
            except Exception:
                pass

    if api_key and len(raw_matches) < 3 and team_name_lbl:
        for sp in ("homeTeamName", "awayTeamName"):
            try:
                ms = hl_get("/matches", json.dumps({sp: team_name_lbl, "limit": 15}), api_key)
                for m in extract_rows(ms):
                    if m.get("id") and str(m["id"]) not in raw_matches:
                        raw_matches[str(m["id"])] = m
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
            mid_k = str(m.get("id") or f"{get_m_date(m)}_{norm_text(hn_m)}_{norm_text(an_m)}")
            if mid_k not in raw_matches:
                raw_matches[mid_k] = m

    played_list = [m for m in raw_matches.values() if parse_score_tuple(get_m_score(m)) is not None]
    played_list.sort(key=lambda x: get_m_date(x), reverse=True)
    played_list = played_list[:max_matches]

    previous_matches: List[Dict[str, Any]] = []
    match_player_logs: List[Dict[str, Any]] = []
    squad_acc: Dict[str, Dict[str, Any]] = {}

    for m in played_list:
        mid = str(m.get("id") or "")
        m_date = get_m_date(m)
        hn, hid_m = get_side_info(m, "home")
        an, aid_m = get_side_info(m, "away")
        match_lbl = f"{hn} vs {an}"
        sc_str = get_m_score(m)
        sc_tup = parse_score_tuple(sc_str)

        esito_str = "-"
        if sc_tup:
            hg, ag = sc_tup
            is_home = team_matches_filter(hn, hid_m, team_name_lbl, tid)
            my_g, opp_g = (hg, ag) if is_home else (ag, hg)
            esito_str = "V" if my_g > opp_g else ("P" if my_g == opp_g else "S")

        m_shots = 0
        m_sot = 0
        m_corners = 0
        m_yellows = 0
        m_reds = 0

        if api_key and mid.isdigit():
            try:
                st_res = hl_get(f"/statistics/{mid}", "{}", api_key)
                for entry in extract_rows(st_res):
                    t_obj = entry.get("team") if isinstance(entry.get("team"), dict) else {}
                    if team_matches_filter(t_obj.get("name") or "", str(t_obj.get("id") or ""), team_name_lbl, tid):
                        for s in entry.get("statistics") or []:
                            nm = norm_text(s.get("displayName") or s.get("name") or "")
                            val = int(to_num(s.get("value")))
                            if "on target" in nm or "in porta" in nm:
                                m_sot += val
                            elif "shot" in nm or "tir" in nm:
                                m_shots += val
                            elif "corner" in nm:
                                m_corners += val
                            elif "yellow" in nm or "giall" in nm:
                                m_yellows += val
                            elif "red" in nm or "ross" in nm:
                                m_reds += val
            except Exception:
                pass

            try:
                box = hl_get(f"/box-score/{mid}", "{}", api_key)
                blocks = extract_rows(box) or (box.get("data") if isinstance(box, dict) else []) or []
                for tb in blocks:
                    if not isinstance(tb, dict):
                        continue
                    t_obj = tb.get("team") if isinstance(tb.get("team"), dict) else {}
                    if team_matches_filter(t_obj.get("name") or "", str(t_obj.get("id") or ""), team_name_lbl, tid):
                        _collect_players_from_box_block(tb, m_date, match_lbl, match_player_logs, squad_acc)
            except Exception:
                pass

        previous_matches.append(
            {
                "Data": m_date,
                "Partita": match_lbl,
                "Risultato": sc_str,
                "Esito": esito_str,
                "Tiri": m_shots,
                "In Porta": m_sot,
                "Corner": m_corners,
                "Ammonizioni": m_yellows,
                "Espulsioni": m_reds,
            }
        )

    squad_list: List[Dict[str, Any]] = []
    for acc in list(squad_acc.values())[:25]:
        pid = acc.pop("id", "")
        if api_key and pid and pid.isdigit() and int(pid) > 0:
            try:
                pst = hl_get(f"/players/{pid}/statistics", "{}", api_key)
                p_objs = extract_rows(pst)
                p_obj = p_objs[0] if p_objs else (pst if isinstance(pst, dict) else {})
                per_comp = p_obj.get("perCompetition") or []
                if isinstance(per_comp, list) and per_comp:
                    exact = [
                        c for c in per_comp
                        if league_name and norm_text(league_name) in norm_text(c.get("league") or c.get("competition") or "")
                    ]
                    e = (exact or per_comp)[0]
                    acc["PG"] = int(to_num(e.get("gamesPlayed"))) or acc["PG"]
                    acc["Minuti"] = int(to_num(e.get("minutesPlayed"))) or acc["Minuti"]
                    acc["Gol"] = int(to_num(e.get("goals"))) or acc["Gol"]
                    acc["Assist"] = int(to_num(e.get("assists"))) or acc["Assist"]
                    acc["Ammonizioni"] = int(to_num(e.get("yellowCards"))) or acc["Ammonizioni"]
                    acc["Espulsioni"] = int(to_num(e.get("redCards")) + to_num(e.get("secondYellowCards"))) or acc["Espulsioni"]
            except Exception:
                pass
        squad_list.append(acc)

    squad_list.sort(key=lambda x: (x["Minuti"], x["PG"]), reverse=True)
    return previous_matches, match_player_logs, squad_list


# ==============================================================================
# 7. GENERATORE PRONOSTICI PER OGNI EVENTO & PRONOSTICO IA PIÙ FATTIBILE
# ==============================================================================
def build_event_predictions(
    hn: str,
    an: str,
    h_prev: List[Dict[str, Any]],
    a_prev: List[Dict[str, Any]],
    h_logs: List[Dict[str, Any]],
    a_logs: List[Dict[str, Any]],
    odds_events: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    n_h = max(1, len(h_prev))
    n_a = max(1, len(a_prev))

    h_gf, h_gs = 0.0, 0.0
    for m in h_prev:
        tup = parse_score_tuple(m.get("Risultato", ""))
        if tup:
            if norm_text(hn)[:5] in norm_text(m.get("Partita", "").split(" vs ")[0]):
                h_gf += tup[0]
                h_gs += tup[1]
            else:
                h_gf += tup[1]
                h_gs += tup[0]

    a_gf, a_gs = 0.0, 0.0
    for m in a_prev:
        tup = parse_score_tuple(m.get("Risultato", ""))
        if tup:
            if norm_text(an)[:5] in norm_text(m.get("Partita", "").split(" vs ")[0]):
                a_gf += tup[0]
                a_gs += tup[1]
            else:
                a_gf += tup[1]
                a_gs += tup[0]

    avg_h_gf = h_gf / n_h if h_prev else 1.3
    avg_a_gf = a_gf / n_a if a_prev else 1.2
    avg_h_gs = h_gs / n_h if h_prev else 1.1
    avg_a_gs = a_gs / n_a if a_prev else 1.1

    avg_corners = (
        (sum(to_num(x.get("Corner")) for x in h_prev) / n_h if h_prev else 4.8)
        + (sum(to_num(x.get("Corner")) for x in a_prev) / n_a if a_prev else 4.5)
    )
    avg_shots = (
        (sum(to_num(x.get("Tiri")) for x in h_prev) / n_h if h_prev else 12.0)
        + (sum(to_num(x.get("Tiri")) for x in a_prev) / n_a if a_prev else 11.0)
    )
    avg_sot = (
        (sum(to_num(x.get("In Porta")) for x in h_prev) / n_h if h_prev else 4.2)
        + (sum(to_num(x.get("In Porta")) for x in a_prev) / n_a if a_prev else 3.8)
    )
    avg_cards = (
        (sum(to_num(x.get("Ammonizioni")) + to_num(x.get("Espulsioni")) for x in h_prev) / n_h if h_prev else 1.8)
        + (sum(to_num(x.get("Ammonizioni")) + to_num(x.get("Espulsioni")) for x in a_prev) / n_a if a_prev else 1.8)
    )

    exp_goals = avg_h_gf + avg_a_gf
    h_strength = (avg_h_gf + avg_a_gs) + 0.25
    a_strength = (avg_a_gf + avg_h_gs)
    tot_str = max(0.5, h_strength + a_strength)
    p_1 = max(20.0, min(78.0, round((h_strength / tot_str) * 82.0, 1)))
    p_2 = max(18.0, min(75.0, round((a_strength / tot_str) * 78.0, 1)))
    if p_1 >= p_2:
        sel_1x2 = f"1 ({hn}) o Doppia Chance 1X"
        prob_1x2 = min(88.0, round(p_1 + 10.0, 1))
    else:
        sel_1x2 = f"2 ({an}) o Doppia Chance X2"
        prob_1x2 = min(88.0, round(p_2 + 10.0, 1))

    sel_gol = "Over 1.5 Gol" if exp_goals < 2.5 else "Over 1.5 Gol (o Over 2.5 Gol)"
    prob_gol = min(89.0, max(60.0, round(62.0 + (exp_goals - 2.0) * 9.0, 1)))

    p_h05 = min(92.0, max(55.0, round(52.0 + avg_h_gf * 18.0, 1)))
    p_a05 = min(92.0, max(55.0, round(52.0 + avg_a_gf * 18.0, 1)))
    if p_h05 >= p_a05:
        sel_05 = f"{hn} Over 0.5 Gol"
        prob_05 = p_h05
    else:
        sel_05 = f"{an} Over 0.5 Gol"
        prob_05 = p_a05

    sel_cor = "Over 8.5 Corner" if avg_corners >= 8.8 else "Under 10.5 Corner"
    prob_cor = min(86.0, max(60.0, round(60.0 + abs(avg_corners - 9.0) * 4.5, 1)))

    sel_sot = "Over 7.5 Tiri in Porta Totali" if avg_sot >= 7.5 else "Over 19.5 Tiri Totali"
    prob_sot = min(85.0, max(60.0, round(61.0 + max(0.0, avg_sot - 6.5) * 4.0, 1)))

    sel_card = "Over 3.5 Cartellini" if avg_cards >= 3.6 else "Under 5.5 Cartellini"
    prob_card = min(84.0, max(60.0, round(60.0 + abs(avg_cards - 3.6) * 5.0, 1)))

    real_odd_hint = ""
    for ev in odds_events or []:
        if norm_text(hn)[:5] in norm_text(ev.get("home_team") or "") and norm_text(an)[:5] in norm_text(ev.get("away_team") or ""):
            for bk in ev.get("bookmakers", [])[:1]:
                for mkt in bk.get("markets", []):
                    for oc in mkt.get("outcomes", []):
                        pr = to_num(oc.get("price"))
                        if pr > 1.0:
                            real_odd_hint = f" (Rif. bookmaker {oc.get('name')} @ {pr:.2f})"
                            break
                    if real_odd_hint:
                        break

    rows = [
        {
            "Sezione / Evento": "1X2 / Doppia Chance",
            "Pronostico": sel_1x2,
            "Prob. Stimata %": prob_1x2,
            "Quota Stimata": prob_to_odd(prob_1x2),
            "Base Statistica": f"Gol fatti medi: {hn} {avg_h_gf:.2f} / {an} {avg_a_gf:.2f}{real_odd_hint}",
        },
        {
            "Sezione / Evento": "Gol / Over-Under",
            "Pronostico": sel_gol,
            "Prob. Stimata %": prob_gol,
            "Quota Stimata": prob_to_odd(prob_gol),
            "Base Statistica": f"Media gol match attesi: {exp_goals:.2f}",
        },
        {
            "Sezione / Evento": "Over 0.5 Squadra",
            "Pronostico": sel_05,
            "Prob. Stimata %": prob_05,
            "Quota Stimata": prob_to_odd(prob_05),
            "Base Statistica": f"Media gol: {hn} {avg_h_gf:.2f}, {an} {avg_a_gf:.2f}",
        },
        {
            "Sezione / Evento": "Calci d'Angolo",
            "Pronostico": sel_cor,
            "Prob. Stimata %": prob_cor,
            "Quota Stimata": prob_to_odd(prob_cor),
            "Base Statistica": f"Corner medi partite precedenti: {avg_corners:.2f} (Tiri tot medi: {avg_shots:.1f})",
        },
        {
            "Sezione / Evento": "Tiri Totali & In Porta",
            "Pronostico": sel_sot,
            "Prob. Stimata %": prob_sot,
            "Quota Stimata": prob_to_odd(prob_sot),
            "Base Statistica": f"In porta medi: {avg_sot:.2f} | Tiri medi: {avg_shots:.1f}",
        },
        {
            "Sezione / Evento": "Ammonizioni & Espulsioni",
            "Pronostico": sel_card,
            "Prob. Stimata %": prob_card,
            "Quota Stimata": prob_to_odd(prob_card),
            "Base Statistica": f"Cartellini medi match precedenti: {avg_cards:.2f} | Log giocatori casa/ospite: {len(h_logs)}/{len(a_logs)}",
        },
    ]
    rows.sort(key=lambda x: x["Prob. Stimata %"], reverse=True)
    return rows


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


def ask_groq_best_pick(prompt: str, groq_key: str) -> str:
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
                        "Sei un analista sportivo esperto di statistica calcistica. Rispondi in italiano in modo chiaro e diretto. "
                        "Analizza i risultati precedenti, le statistiche dei giocatori nei match giocati (ammonizioni, espulsioni, "
                        "tiri totali, tiri in porta, gol) e i pronostici per evento. "
                        "Individua esplicitamente: 1) IL PRONOSTICO PIÙ FATTIBILE E CON ALTA PROBABILITÀ DI USCITA (con % stimata e quota), "
                        "2) Una mini-selezione di eventi coerenti con quota complessiva indicativa."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=1000,
        )
        return out.choices[0].message.content or "Nessuna risposta generata."
    except Exception as exc:
        return f"⚠️ Errore Groq IA: {exc}"


# ==============================================================================
# 8. INTERFACCIA PRINCIPALE (SENZA MOSTRARE KEY)
# ==============================================================================
with st.sidebar:
    st.title("⚙️ Stato Servizi")
    st.caption("Le chiavi API sono caricate solo dai Secrets.")
    st.write("Highlightly:", "✅ Attiva" if HIGHLIGHTLY_API_KEY else "⚠️ Mancante")
    st.write("The Odds API:", "✅ Attiva" if ODDS_API_KEY else "⚠️ Mancante")
    st.write("Groq IA:", "✅ Attiva" if GROQ_API_KEY else "⚠️ Mancante")

render_banner()

st.markdown('<div class="qr-box"><div class="qr-box-title">🎛️ Seleziona Campionato e Partita</div>', unsafe_allow_html=True)
c1, c2 = st.columns([1.4, 2.6])
with c1:
    sel_comp = st.selectbox("Campionato", options=[x[0] for x in COMPETITIONS], index=0)
    if st.button("🔄 Aggiorna Dati", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

_, t_country, t_league, odds_key = next(x for x in COMPETITIONS if x[0] == sel_comp)
lg_info = resolve_league(t_country, t_league, HIGHLIGHTLY_API_KEY)
lg_id = lg_info.get("id")
lg_season = lg_info.get("season") or datetime.now(ROME_TZ).year
odds_events = load_odds_api(odds_key, ODDS_API_KEY)
all_matches = load_matches_merged(lg_id, lg_season, odds_events, HIGHLIGHTLY_API_KEY)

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
    for m in pool[:30]
    if get_side_info(m, "home")[0] or get_side_info(m, "away")[0]
}

with c2:
    chosen_key = st.selectbox("Partita da analizzare", options=list(m_map.keys()))

st.markdown("</div>", unsafe_allow_html=True)

hn, hid, an, aid, m_date = m_map[chosen_key]

played_fb_json = json.dumps(
    [m for m in all_matches if parse_score_tuple(get_m_score(m)) is not None][:60],
    default=str,
)

h_prev, h_logs, h_squad = get_previous_matches_and_player_logs(
    hid, hn, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY, fallback_matches_json=played_fb_json
)
a_prev, a_logs, a_squad = get_previous_matches_and_player_logs(
    aid, an, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY, fallback_matches_json=played_fb_json
)

tab_prev, tab_squad, tab_events_ia = st.tabs(
    [
        "1️⃣ Risultati Precedenti & Statistiche Giocatori nei Match",
        "2️⃣ Statistiche Giocatori in Rosa",
        "3️⃣ Pronostici per Evento, Quota & Pronostico IA",
    ]
)

with tab_prev:
    st.markdown('<div class="qr-box"><div class="qr-box-title">📜 Risultati Precedenti delle Squadre</div>', unsafe_allow_html=True)
    p_left, p_right = st.columns(2)
    with p_left:
        st.markdown(f"#### 🏠 {hn}")
        if h_prev:
            st.dataframe(pd.DataFrame(h_prev), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun risultato precedente trovato per la squadra di casa.")
    with p_right:
        st.markdown(f"#### ✈️ {an}")
        if a_prev:
            st.dataframe(pd.DataFrame(a_prev), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun risultato precedente trovato per la squadra ospite.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        '<div class="qr-box"><div class="qr-box-title">🎯 Statistiche Giocatori nelle Partite Giocate (Ammonizioni, Espulsioni, Tiri Totali, Tiri in Porta)</div>',
        unsafe_allow_html=True,
    )
    l_left, l_right = st.columns(2)
    with l_left:
        st.markdown(f"#### 🏠 Log Giocatori Match — {hn}")
        if h_logs:
            st.dataframe(pd.DataFrame(h_logs), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun log giocatori nei match precedenti per la casa.")
    with l_right:
        st.markdown(f"#### ✈️ Log Giocatori Match — {an}")
        if a_logs:
            st.dataframe(pd.DataFrame(a_logs), use_container_width=True, hide_index=True)
        else:
            st.info("Nessun log giocatori nei match precedenti per l'ospite.")
    st.markdown("</div>", unsafe_allow_html=True)

with tab_squad:
    st.markdown('<div class="qr-box"><div class="qr-box-title">👥 Statistiche dei Giocatori in Rosa</div>', unsafe_allow_html=True)
    s_left, s_right = st.columns(2)
    with s_left:
        st.markdown(f"#### 🏠 Rosa {hn}")
        if h_squad:
            st.dataframe(pd.DataFrame(h_squad), use_container_width=True, hide_index=True)
        else:
            st.info("Statistiche giocatori in rosa non disponibili per la casa.")
    with s_right:
        st.markdown(f"#### ✈️ Rosa {an}")
        if a_squad:
            st.dataframe(pd.DataFrame(a_squad), use_container_width=True, hide_index=True)
        else:
            st.info("Statistiche giocatori in rosa non disponibili per l'ospite.")
    st.markdown("</div>", unsafe_allow_html=True)

with tab_events_ia:
    st.markdown(
        '<div class="qr-box"><div class="qr-box-title">📊 Pronostici per Ogni Evento e Sezione (Probabilità % e Quota Indicativa)</div>',
        unsafe_allow_html=True,
    )
    ev_rows = build_event_predictions(hn, an, h_prev, a_prev, h_logs, a_logs, odds_events)
    df_ev = pd.DataFrame(ev_rows)
    st.dataframe(df_ev, use_container_width=True, hide_index=True)
    st.bar_chart(df_ev.set_index("Sezione / Evento")[["Prob. Stimata %"]], height=270)

    selected_events = st.multiselect(
        "Seleziona gli eventi da includere nella tua quota / giocata",
        options=df_ev["Pronostico"].tolist(),
        default=df_ev["Pronostico"].tolist()[:2],
    )
    if selected_events:
        chosen_df = df_ev[df_ev["Pronostico"].isin(selected_events)]
        prob_comb = 1.0
        for p_val in chosen_df["Prob. Stimata %"]:
            prob_comb *= max(0.05, min(0.95, float(p_val) / 100.0))
        prob_comb_pct = round(prob_comb * 100.0, 1)
        quota_comb = prob_to_odd(prob_comb_pct)
        c_q1, c_q2 = st.columns(2)
        c_q1.metric("Probabilità Combinata Stimata", f"{prob_comb_pct}%")
        c_q2.metric("Quota Indicativa Giocata", f"{quota_comb:.2f}")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        '<div class="qr-box"><div class="qr-box-title">🤖 Calcolo IA: Pronostico Più Fattibile e ad Alta Probabilità di Uscita</div>',
        unsafe_allow_html=True,
    )
    if st.button("⚡ Calcola Pronostico IA Più Fattibile"):
        prompt = (
            f"Campionato: {lg_info.get('name')} ({lg_season}). Partita: {hn} vs {an} ({m_date}).\n"
            f"Risultati precedenti {hn}: {h_prev}\n"
            f"Risultati precedenti {an}: {a_prev}\n"
            f"Statistiche giocatori in rosa {hn}: {h_squad[:15]}\n"
            f"Statistiche giocatori in rosa {an}: {a_squad[:15]}\n"
            f"Pronostici calcolati per evento: {ev_rows}\n"
            "Indica in modo chiaro qual è il pronostico più fattibile e con alta probabilità di uscita, "
            "mostrando % di probabilità stimata, quota indicativa e una proposta di quota combinata coerente."
        )
        with st.spinner("L'IA sta valutando statistiche, giocatori ed eventi..."):
            ai_out = ask_groq_best_pick(prompt, GROQ_API_KEY)
        st.markdown(ai_out)
    st.markdown("</div>", unsafe_allow_html=True)

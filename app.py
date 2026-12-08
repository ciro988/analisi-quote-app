import json
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from groq import Groq

# ==============================================================================
# CONFIGURAZIONE PAGINA & STILE QUOTARADAR (CHIARO, LEGGIBILE, MOBILE-READY)
# ==============================================================================
st.set_page_config(
    page_title="QuotaRadar Pro — Quote, Giocatori & Statistiche",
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
            padding-bottom: 3rem;
            max-width: 1280px;
        }
        .qr-header {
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
            font-size: 0.92rem;
        }
        .qr-card {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
        }
        .qr-card-title {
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
        <div class="qr-header">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                    <div class="qr-badge">⚡ QUOTARADAR PRO · HIGHLIGHTLY + ODDS + GROQ IA</div>
                    <h1 class="qr-title">⚽ QuotaRadar</h1>
                    <p class="qr-sub">Prossime partite reali, filtro fascia quote alta %, giocatori casa/ospite (gol fatti/subiti, cartellini, minuti, tiri), medie statistiche, tutti gli eventi, meteo e pronostici IA.</p>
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


def _hl_headers(api_key: str, mode: int = 0) -> dict:
    h = {"Accept": "application/json"}
    if not api_key:
        return h
    if mode == 0:
        h["x-rapidapi-key"] = api_key
    elif mode == 1:
        h["x-api-key"] = api_key
    else:
        h["Authorization"] = f"Bearer {api_key}"
    return h


@st.cache_data(ttl=180, show_spinner=False)
def hl_get(path: str, params_json: str = "{}", api_key: str = "") -> dict:
    if not api_key:
        raise HLAPIError("Chiave HIGHLIGHTLY_API_KEY mancante nei Secrets.")
    params = json.loads(params_json) if params_json else {}
    clean_path = "/" + path.lstrip("/")
    last_err = "Nessuna risposta valida da Highlightly."

    for base in HL_BASES:
        url = f"{base}{clean_path}"
        for mode in (0, 1, 2):
            try:
                resp = requests.get(url, params=params, headers=_hl_headers(api_key, mode), timeout=16)
                if resp.status_code == 200:
                    payload = resp.json()
                    if isinstance(payload, dict):
                        return payload
                    if isinstance(payload, list):
                        return {"data": payload}
                else:
                    last_err = f"HTTP {resp.status_code} su {url}: {resp.text[:140]}"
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
# CATALOGO COMPETIZIONI & STADI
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
    "verona": (45.4354, 10.9686, "Verona"),
    "empoli": (43.7263, 10.9550, "Empoli"),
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


# ==============================================================================
# RISOLUZIONE CAMPIONATO & PARTITE (INCROCIO HIGHLIGHTLY + THE ODDS API)
# ==============================================================================
@st.cache_data(ttl=1800, show_spinner=False)
def resolve_league(country: str, league_name: str, api_key: str) -> dict:
    params = {"limit": 50}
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
    for k in ("date", "startDate", "timestamp", "utcDate", "matchDate", "commence_time"):
        if match.get(k):
            return str(match[k])[:10]
    return ""


def get_m_time(match: dict) -> str:
    for k in ("date", "startDate", "timestamp", "utcDate", "commence_time"):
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
def load_smart_matches(league_id: int | None, season: int, odds_events: list[dict], api_key: str) -> list[dict]:
    """
    Carica le partite da Highlightly interrogando sia la finestra date dei prossimi giorni
    sia il calendario generale, e arricchisce con le partite reali della prossima giornata
    da The Odds API (cosi' non mostra mai solo partite lontane del 2027).
    """
    collected: dict[str, dict] = {}
    today_dt = datetime.now(ROME_TZ).date()

    # 1. Cerca su Highlightly per date specifiche dei prossimi 10 giorni
    if league_id:
        for delta in range(-3, 11):
            d_iso = (today_dt + timedelta(days=delta)).isoformat()
            try:
                res = hl_get(
                    "/matches",
                    json.dumps({"leagueId": league_id, "date": d_iso, "limit": 40}),
                    api_key,
                )
                for m in extract_rows(res):
                    mid = str(m.get("id") or f"{get_m_date(m)}_{get_side_info(m, 'home')[0]}_{get_side_info(m, 'away')[0]}")
                    collected[mid] = m
            except Exception:
                pass

    # 2. Se poche partite, interroga anche /matches con leagueId e season (piu' offset)
    if len(collected) < 15 and league_id:
        for off in (0, 100, 200):
            try:
                params = {"leagueId": league_id, "season": season, "limit": 100, "offset": off}
                res = hl_get("/matches", json.dumps(params), api_key)
                rows = extract_rows(res)
                if not rows:
                    break
                for m in rows:
                    mid = str(m.get("id") or f"{get_m_date(m)}_{get_side_info(m, 'home')[0]}_{get_side_info(m, 'away')[0]}")
                    collected[mid] = m
            except Exception:
                break

    # 3. Integra anche le partite della prossima giornata reale da The Odds API se mancano
    existing_pairs = {
        (get_m_date(m), get_side_info(m, "home")[0].lower()[:6], get_side_info(m, "away")[0].lower()[:6])
        for m in collected.values()
    }
    for idx, ev in enumerate(odds_events or []):
        hn = str(ev.get("home_team") or "")
        an = str(ev.get("away_team") or "")
        c_time = str(ev.get("commence_time") or "")
        d_iso = c_time[:10]
        pair_key = (d_iso, hn.lower()[:6], an.lower()[:6])
        if hn and an and pair_key not in existing_pairs:
            syn_id = f"odds_{idx}_{d_iso}"
            collected[syn_id] = {
                "id": syn_id,
                "date": c_time,
                "homeTeam": {"name": hn, "id": ""},
                "awayTeam": {"name": an, "id": ""},
                "score": "-",
                "_source": "odds_api",
            }

    return list(collected.values())


def select_matches_window(matches: list[dict], mode: str) -> list[dict]:
    today_iso = datetime.now(ROME_TZ).date().isoformat()
    upcoming = [m for m in matches if (get_m_date(m) or "9999-12-31") >= today_iso]
    upcoming.sort(key=lambda x: get_m_date(x) or "9999-12-31")

    recent = [m for m in matches if (get_m_date(m) or "0000-01-01") < today_iso]
    recent.sort(key=lambda x: get_m_date(x) or "0000-01-01", reverse=True)

    if mode == "next_round":
        return upcoming[:15] if upcoming else recent[:15]
    if mode == "recent":
        return recent[:25]
    return upcoming + recent


# ==============================================================================
# GIOCATORI CASA & OSPITE (DA ULTIMI MATCH / BOX SCORE / LINEUPS / PLAYER STATS)
# ==============================================================================
@st.cache_data(ttl=900, show_spinner=False)
def resolve_team_id(team_name: str, api_key: str) -> str:
    if not team_name:
        return ""
    clean = re.sub(r"\b(AC|AS|FC|US|SS|ACF|SSC|Hellas)\b", "", team_name, flags=re.I).strip()
    for query_name in dict.fromkeys([team_name.strip(), clean]):
        if not query_name:
            continue
        try:
            res = hl_get("/teams", json.dumps({"name": query_name, "limit": 10}), api_key)
            rows = extract_rows(res)
            if rows:
                for r in rows:
                    if query_name.lower() in str(r.get("name") or "").lower():
                        return str(r.get("id") or "")
                return str(rows[0].get("id") or "")
        except Exception:
            pass
    return ""


@st.cache_data(ttl=600, show_spinner=False)
def get_roster_with_stats(team_id: str, team_name_lbl: str, league_name: str, api_key: str) -> list[dict]:
    """
    Recupera i giocatori reali della squadra dagli ultimi match giocati (box-score / lineups)
    e li arricchisce con le statistiche stagionali / giocatori (gol fatti, gol subiti,
    cartellini gialli/rossi, presenze, minuti giocati).
    """
    tid = team_id or resolve_team_id(team_name_lbl, api_key)
    if not tid or not str(tid).isdigit():
        return []

    tid_int = int(tid)
    recent_match_ids: list[str] = []

    # 1. Prova /last-five-games?teamId=...
    try:
        l5 = hl_get("/last-five-games", json.dumps({"teamId": tid_int}), api_key)
        for m in extract_rows(l5):
            if m.get("id"):
                recent_match_ids.append(str(m["id"]))
    except Exception:
        pass

    # 2. Integra con /matches?homeTeamId=... e awayTeamId=...
    if len(recent_match_ids) < 3:
        for side_param in ("homeTeamId", "awayTeamId"):
            try:
                ms = hl_get("/matches", json.dumps({side_param: tid_int, "limit": 15}), api_key)
                rows = extract_rows(ms)
                rows.sort(key=lambda x: get_m_date(x), reverse=True)
                for m in rows:
                    if get_m_score(m) != "-" and m.get("id"):
                        mid_s = str(m["id"])
                        if mid_s not in recent_match_ids:
                            recent_match_ids.append(mid_s)
            except Exception:
                pass

    players_map: dict[str, dict] = {}

    # 3. Estrae giocatori e statistiche da /box-score/{mid} degli ultimi match disputati
    for mid in recent_match_ids[:3]:
        try:
            box = hl_get(f"/box-score/{mid}", "{}", api_key)
            teams_arr = box.get("data") if isinstance(box.get("data"), list) else []
            for tb in teams_arr:
                t_obj = tb.get("team") if isinstance(tb.get("team"), dict) else {}
                tb_id = str(t_obj.get("id") or "")
                tb_name = str(t_obj.get("name") or "").lower()
                if tb_id != str(tid_int) and team_name_lbl.lower()[:5] not in tb_name:
                    continue
                for p in tb.get("players") or []:
                    pi = p.get("player") if isinstance(p.get("player"), dict) else p
                    sb = p.get("statistics") if isinstance(p.get("statistics"), dict) else p
                    pid = str(pi.get("id") or p.get("id") or "")
                    pname = pi.get("fullName") or pi.get("name") or p.get("name") or "Giocatore"
                    key = pid if pid and pid != "0" else pname
                    if key not in players_map:
                        players_map[key] = {
                            "id": pid,
                            "Giocatore": pname,
                            "Ruolo": p.get("position") or pi.get("position") or "-",
                            "Partite Giocate": 0,
                            "Minuti Giocati": 0,
                            "Gol Fatti": 0,
                            "Gol Subiti": 0,
                            "Assist": 0,
                            "Tiri": 0,
                            "In Porta": 0,
                            "Gialli": 0,
                            "Rossi": 0,
                        }
                    rec = players_map[key]
                    mins = int(to_num(p.get("minutesPlayed") if p.get("minutesPlayed") is not None else sb.get("minutesPlayed")))
                    if mins > 0:
                        rec["Partite Giocate"] += 1
                    rec["Minuti Giocati"] += mins
                    rec["Gol Fatti"] += int(to_num(sb.get("goalsScored") if sb.get("goalsScored") is not None else sb.get("goals")))
                    rec["Gol Subiti"] += int(to_num(sb.get("goalsConceded")))
                    rec["Assist"] += int(to_num(sb.get("assists")))
                    rec["Tiri"] += int(to_num(sb.get("shotsTotal")))
                    rec["In Porta"] += int(to_num(sb.get("shotsOnTarget")))
                    rec["Gialli"] += int(to_num(sb.get("yellowCards") if sb.get("yellowCards") is not None else sb.get("cardsYellow")))
                    rec["Rossi"] += int(to_num(sb.get("redCards") if sb.get("redCards") is not None else sb.get("cardsRed")))
        except Exception:
            pass

    # 4. Fallback su /lineups/{mid} se il box-score non era disponibile
    if not players_map and recent_match_ids:
        try:
            lu = hl_get(f"/lineups/{recent_match_ids[0]}", "{}", api_key)
            for side_k in ("homeTeam", "awayTeam"):
                t_obj = lu.get(side_k) if isinstance(lu.get(side_k), dict) else {}
                if str(t_obj.get("id") or "") == str(tid_int) or team_name_lbl.lower()[:5] in str(t_obj.get("name") or "").lower():
                    all_p = []
                    for r in t_obj.get("initialLineup") or []:
                        if isinstance(r, list):
                            all_p.extend(r)
                        elif isinstance(r, dict):
                            all_p.append(r)
                    all_p.extend(t_obj.get("substitutes") or [])
                    for pl in all_p:
                        pname = pl.get("name") or "Giocatore"
                        players_map[pname] = {
                            "id": str(pl.get("id") or ""),
                            "Giocatore": pname,
                            "Ruolo": pl.get("position") or "-",
                            "Partite Giocate": 0,
                            "Minuti Giocati": 0,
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

    # 5. Integra totali stagionali da /players/{id}/statistics quando disponibili
    final_rows = []
    for rec in list(players_map.values())[:22]:
        pid = rec.pop("id", "")
        if pid and pid.isdigit() and int(pid) > 0:
            try:
                pst = hl_get(f"/players/{pid}/statistics", "{}", api_key)
                p_objs = extract_rows(pst)
                p_obj = p_objs[0] if p_objs else (pst if isinstance(pst, dict) else {})
                per_comp = p_obj.get("perCompetition") or []
                if isinstance(per_comp, list) and per_comp:
                    matching = [
                        c for c in per_comp
                        if league_name and league_name.lower() in str(c.get("league") or c.get("competition") or "").lower()
                    ]
                    target_entries = matching[:1] if matching else per_comp[:1]
                    for e in target_entries:
                        rec["Partite Giocate"] = int(to_num(e.get("gamesPlayed"))) or rec["Partite Giocate"]
                        rec["Minuti Giocati"] = int(to_num(e.get("minutesPlayed"))) or rec["Minuti Giocati"]
                        rec["Gol Fatti"] = int(to_num(e.get("goals"))) or rec["Gol Fatti"]
                        rec["Gol Subiti"] = int(to_num(e.get("goalsConceded"))) or rec["Gol Subiti"]
                        rec["Assist"] = int(to_num(e.get("assists"))) or rec["Assist"]
                        rec["Gialli"] = int(to_num(e.get("yellowCards"))) or rec["Gialli"]
                        rec["Rossi"] = int(to_num(e.get("redCards")) + to_num(e.get("secondYellowCards"))) or rec["Rossi"]
            except Exception:
                pass
        rec["Tot. Cartellini"] = rec["Gialli"] + rec["Rossi"]
        final_rows.append(rec)

    final_rows.sort(key=lambda x: (x["Minuti Giocati"], x["Partite Giocate"]), reverse=True)
    return final_rows


# ==============================================================================
# METEO & GROQ IA
# ==============================================================================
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

st.markdown('<div class="qr-card"><div class="qr-card-title">🏆 Competizione & Navigazione (Aggiornamento Automatico)</div>', unsafe_allow_html=True)
c_comp, c_sec, c_win, c_btn = st.columns([1.3, 2.0, 1.0, 0.7])
with c_comp:
    comp_labels = [x[0] for x in COMPETITIONS] + ["Personalizzata..."]
    sel_comp = st.selectbox("Campionato / Coppa", options=comp_labels, index=0, key="qr_comp")
with c_sec:
    sel_section = st.selectbox("Seleziona funzione", options=SECTIONS_MENU, index=0, key="qr_sec")
with c_win:
    win_mode = st.selectbox(
        "Partite da mostrare",
        options=["next_round", "recent", "all"],
        format_func=lambda x: {"next_round": "Prossime partite", "recent": "Risultati recenti", "all": "Tutte"}[x],
        index=0,
        key="qr_win_mode",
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

odds_events_live = load_odds(odds_key, ODDS_API_KEY)
all_matches_pool = load_smart_matches(lg_id, lg_season, odds_events_live, HIGHLIGHTLY_API_KEY)
ms = select_matches_window(all_matches_pool, mode=win_mode)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Competizione Attiva", lg_info.get("name") or t_league)
m2.metric("Paese", lg_info.get("country") or t_country or "Internazionale")
m3.metric("Stagione", str(lg_season))
m4.metric("Partite Disponibili", str(len(ms)))


# ==============================================================================
# 1. PROSSIMA GIORNATA, QUOTE & FILTRO QUOTA (ALTA %)
# ==============================================================================
if sel_section == "1. Prossima Giornata, Quote & Filtro Quota (Alta %)":
    st.markdown('<div class="qr-card"><div class="qr-card-title">🎯 Prossima Giornata, Quote & Filtro Fascia Quote</div>', unsafe_allow_html=True)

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
        tm = get_m_time(m)
        sc = get_m_score(m)
        if hn or an:
            upcoming_rows.append({"Data": ds, "Ora": tm or "-", "Partita": f"{hn} vs {an}", "Esito/Stato": sc})

    st.markdown("#### 📅 Prossime Partite della Giornata")
    if upcoming_rows:
        st.dataframe(pd.DataFrame(upcoming_rows), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna partita disponibile nella finestra scelta.")

    st.markdown(f"#### 💰 Quote nella Fascia [{q_min:.2f} – {q_max:.2f}] (Ordinate per Alta % Probabilità)")
    picks = []
    for ev in odds_events_live:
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
                st.markdown(f'<div class="qr-card"><div class="qr-card-title">🧠 Analisi Pronostici Alta %</div>{ask_ai(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna quota nella fascia impostata (oppure prova ad allargare il range, es. 1.10 – 2.20).")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 2. GIOCATORI CASA & OSPITE (GOL FATTI/SUBITI, CARTELLINI, PARTITE, MINUTI)
# ==============================================================================
elif sel_section == "2. Giocatori Casa & Ospite (Gol, Cartellini, Partite, Minuti)":
    st.markdown('<div class="qr-card"><div class="qr-card-title">👥 Giocatori Squadra Casa & Ospite (Gol Fatti/Subiti, Cartellini, Presenze, Minuti, Tiri)</div>', unsafe_allow_html=True)

    if not ms:
        st.warning("Nessuna partita disponibile.")
    else:
        m_choices = {}
        for idx, m in enumerate(ms):
            hn, hid = get_side_info(m, "home")
            an, aid = get_side_info(m, "away")
            mid = str(m.get("id") or idx)
            lbl = f"{get_m_date(m)} · {hn} vs {an} ({get_m_score(m)})"
            m_choices[lbl] = (mid, hn, hid, an, aid)

        picked_m = st.selectbox("Seleziona partita della prossima giornata", options=list(m_choices.keys()), key="qr_ev_players")
        mid, h_name, h_id, a_name, a_id = m_choices[picked_m]

        col_h, col_a = st.columns(2)
        with col_h:
            st.markdown(f"#### 🏠 Casa: {h_name or 'Squadra Casa'}")
            with st.spinner(f"Caricamento giocatori {h_name}..."):
                h_players = get_roster_with_stats(h_id, h_name, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY)
            if h_players:
                st.dataframe(pd.DataFrame(h_players), use_container_width=True, hide_index=True)
            else:
                st.info("Nessun dato giocatore trovato per la squadra di casa.")

        with col_a:
            st.markdown(f"#### ✈️ Ospite: {a_name or 'Squadra Ospite'}")
            with st.spinner(f"Caricamento giocatori {a_name}..."):
                a_players = get_roster_with_stats(a_id, a_name, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY)
            if a_players:
                st.dataframe(pd.DataFrame(a_players), use_container_width=True, hide_index=True)
            else:
                st.info("Nessun dato giocatore trovato per la squadra ospite.")

    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 3. TUTTI GLI EVENTI GIOCABILI
# ==============================================================================
elif sel_section == "3. Tutti gli Eventi Giocabili (1X2, Gol, 1T, Corner, Tiri, Cartellini)":
    st.markdown('<div class="qr-card"><div class="qr-card-title">🎲 Tutti gli Eventi Giocabili</div>', unsafe_allow_html=True)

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
            f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
                str(m.get("id") or ""),
                get_side_info(m, "home")[0],
                get_side_info(m, "away")[0],
            )
            for m in ms
        }
        chosen_m = st.selectbox("Partita", options=list(m_map.keys()))
        mid, hn, an = m_map[chosen_m]

        stats_found = []
        if mid.isdigit() and ev_type in ("Corner (Squadra / Totali / Over-Under)", "Tiri Totali & Tiri in Porta", "Cartellini (Gialli / Rossi / Totali)"):
            try:
                st_res = hl_get(f"/statistics/{mid}", "{}", HIGHLIGHTLY_API_KEY)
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
                f"Partita: {hn} vs {an} ({chosen_m}, {lg_info.get('name')}). Evento: {ev_type}.\n"
                f"Statistiche rilevate: {stats_found if stats_found else 'Usa medie storiche della competizione'}.\n"
                "Suggerisci 3 giocate mirate su questo evento con % stimata di probabilità e motivazione."
            )
            with st.spinner("Calcolo pronostici evento..."):
                st.markdown(f'<div class="qr-card"><div class="qr-card-title">📌 Pronostici Evento: {ev_type}</div>{ask_ai(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 4. MEDIE STATISTICHE & ANALISI MATCH
# ==============================================================================
elif sel_section == "4. Medie Statistiche & Analisi Match":
    st.markdown('<div class="qr-card"><div class="qr-card-title">📈 Medie Statistiche Squadre & Giocatori</div>', unsafe_allow_html=True)
    if ms:
        m_map = {
            f"{get_m_date(m)} · {get_side_info(m, 'home')[0]} vs {get_side_info(m, 'away')[0]}": (
                get_side_info(m, "home")[0],
                get_side_info(m, "home")[1],
                get_side_info(m, "away")[0],
                get_side_info(m, "away")[1],
            )
            for m in ms
        }
        sel_m = st.selectbox("Seleziona partita", options=list(m_map.keys()))
        hn, hid, an, aid = m_map[sel_m]
        h_r = get_roster_with_stats(hid, hn, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY)
        a_r = get_roster_with_stats(aid, an, lg_info.get("name") or t_league, HIGHLIGHTLY_API_KEY)
        combined = [dict(Squadra=hn, **x) for x in h_r] + [dict(Squadra=an, **x) for x in a_r]

        if combined:
            df_m = pd.DataFrame(combined)
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Media Minuti", f"{df_m['Minuti Giocati'].mean():.1f}")
            c2.metric("Media Tiri", f"{df_m['Tiri'].mean():.2f}")
            c3.metric("Media In Porta", f"{df_m['In Porta'].mean():.2f}")
            c4.metric("Media Gol Fatti", f"{df_m['Gol Fatti'].mean():.2f}")
            c5.metric("Media Cartellini", f"{df_m['Tot. Cartellini'].mean():.2f}")
            st.dataframe(df_m, use_container_width=True, hide_index=True)
        else:
            st.info("Statistiche giocatori non ancora disponibili per le due squadre.")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 5. CLASSIFICA, RISULTATI & H2H
# ==============================================================================
elif sel_section == "5. Classifica, Risultati & H2H":
    st.markdown('<div class="qr-card"><div class="qr-card-title">🏆 Classifica & Risultati Recenti</div>', unsafe_allow_html=True)
    if lg_id:
        try:
            st_res = hl_get("/standings", json.dumps({"leagueId": lg_id, "season": lg_season}), HIGHLIGHTLY_API_KEY)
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

    recent_list = select_matches_window(all_matches_pool, mode="recent")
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
    st.markdown('<div class="qr-card"><div class="qr-card-title">🌤️ Meteo Giornata & Pronostici IA</div>', unsafe_allow_html=True)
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
                st.markdown(f'<div class="qr-card"><div class="qr-card-title">🧠 Pronostici Consigliati</div>{ask_ai(prompt, GROQ_API_KEY)}</div>', unsafe_allow_html=True)
    else:
        st.info("Nessuna partita disponibile.")
    st.markdown("</div>", unsafe_allow_html=True)

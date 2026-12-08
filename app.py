import datetime
import io
import requests
import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
from PIL import Image

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="wide")

st.markdown(
    """
    <style>
        .qr-hero {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #065f46 100%);
            padding: 20px 24px;
            border-radius: 16px;
            color: #f8fafc;
            border: 1px solid rgba(255,255,255,0.12);
            margin-bottom: 16px;
        }
        .qr-hero-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
        }
        .qr-hero h1 {
            margin: 0;
            font-size: 1.85rem;
            font-weight: 800;
            letter-spacing: -0.02em;
        }
        .qr-hero p {
            margin: 6px 0 0 0;
            color: #cbd5e1;
            font-size: 0.95rem;
        }
        .qr-badge {
            display: inline-block;
            background: rgba(16, 185, 129, 0.2);
            color: #6ee7b7;
            border: 1px solid rgba(110, 231, 183, 0.35);
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .qr-subbox {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-left: 4px solid #10b981;
            border-radius: 10px;
            padding: 10px 12px;
            margin: 6px 0;
            color: #0f172a;
        }
        .qr-subbox-alt {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-left: 4px solid #3b82f6;
            border-radius: 10px;
            padding: 10px 12px;
            margin: 6px 0;
            color: #0f172a;
        }
        .qr-team-banner {
            display: flex;
            align-items: center;
            gap: 12px;
            background: #f1f5f9;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 10px 14px;
            margin-bottom: 10px;
            color: #0f172a;
        }
        .qr-weather-box {
            background: #eff6ff;
            border: 1px solid #bfdbfe;
            border-left: 4px solid #0284c7;
            border-radius: 10px;
            padding: 10px 14px;
            margin: 8px 0 12px 0;
            color: #0f172a;
            font-size: 0.92rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="qr-hero">
        <div class="qr-hero-top">
            <div>
                <div class="qr-badge">⚡ QUOTARADAR PRO DASHBOARD</div>
                <h1>⚽ QuotaRadar</h1>
            </div>
            <div id="qr-live-clock-host"></div>
        </div>
        <p>Quote live, tiri totali e in porta, partite/minuti/ammonizioni/espulsioni giocatori, classifiche, risultati, H2H, corner prossime partite, meteo giornata e 2-3 pronostici con % di esattezza.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

components.html(
    """
    <script>
    (function() {
        function updateClock() {
            const doc = window.parent.document;
            const host = doc.getElementById("qr-live-clock-host");
            if (!host) return;
            let badge = doc.getElementById("qr-clock-display");
            if (!badge) {
                badge = doc.createElement("div");
                badge.id = "qr-clock-display";
                badge.style.cssText = [
                    "background: rgba(15, 23, 42, 0.72)",
                    "border: 1px solid rgba(110, 231, 183, 0.45)",
                    "color: #a7f3d0",
                    "padding: 8px 14px",
                    "border-radius: 12px",
                    "font-family: monospace",
                    "font-size: 0.95rem",
                    "font-weight: 700"
                ].join(";");
                host.appendChild(badge);
            }
            const now = new Date();
            const pad = (n) => String(n).padStart(2, "0");
            const dateStr = pad(now.getDate()) + "/" + pad(now.getMonth() + 1) + "/" + now.getFullYear();
            const timeStr = pad(now.getHours()) + ":" + pad(now.getMinutes()) + ":" + pad(now.getSeconds());
            badge.textContent = "🕒 Ora: " + dateStr + " · " + timeStr;
        }
        updateClock();
        setInterval(updateClock, 1000);
    })();
    </script>
    """,
    height=0,
)

try:
    GROQ_KEY = st.secrets["GROQ_API_KEY"]
    ODDS_KEY = st.secrets["ODDS_API_KEY"]
    SPORTAPI_KEY = st.secrets["SPORTAPI_KEY"]
except Exception as e:
    st.error(f"Errore Secrets: {e}")
    st.stop()

BBS_KEY = st.secrets.get("BIGBALLS_API_KEY", "").strip()
client = Groq(api_key=GROQ_KEY)

LEAGUES = {
    "🇮🇹 Serie A": ("soccer_italy_serie_a", 3, "serie-a", "Rome"),
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": ("soccer_epl", 24, "epl", "London"),
    "🇪🇸 LaLiga": ("soccer_spain_la_liga", 1, "la-liga", "Madrid"),
    "🇩🇪 Bundesliga": ("soccer_germany_bundesliga", 2, "bundesliga", "Berlin"),
    "🇫🇷 Ligue 1": ("soccer_france_ligue_one", 9, "ligue-1", "Paris"),
    "🏆 Champions League": ("soccer_uefa_champs_league", 18, "champions-league", "Nyon"),
    "🥈 Europa League": ("soccer_uefa_europa_league", 22, "europa-league", "Nyon"),
    "🥉 Conference League": ("soccer_uefa_europa_conference_league", 23, "conference-league", "Nyon"),
}

TEAM_CITIES = {
    "inter": "Milan", "milan": "Milan", "atalanta": "Bergamo", "como": "Como", "monza": "Monza",
    "juventus": "Turin", "torino": "Turin", "lazio": "Rome", "roma": "Rome",
    "napoli": "Naples", "fiorentina": "Florence", "bologna": "Bologna",
    "genoa": "Genoa", "sampdoria": "Genoa", "parma": "Parma", "verona": "Verona",
    "hellas verona": "Verona", "udinese": "Udine", "cagliari": "Cagliari",
    "empoli": "Empoli", "lecce": "Lecce", "venezia": "Venice", "sassuolo": "Sassuolo",
    "arsenal": "London", "chelsea": "London", "tottenham": "London", "spurs": "London",
    "west ham": "London", "crystal palace": "London", "fulham": "London", "brentford": "London",
    "manchester city": "Manchester", "man city": "Manchester",
    "manchester united": "Manchester", "man utd": "Manchester",
    "liverpool": "Liverpool", "everton": "Liverpool", "aston villa": "Birmingham",
    "newcastle": "Newcastle upon Tyne", "brighton": "Brighton", "wolves": "Wolverhampton",
    "wolverhampton": "Wolverhampton", "nottingham forest": "Nottingham", "bournemouth": "Bournemouth",
    "leicester": "Leicester", "ipswich": "Ipswich", "southampton": "Southampton",
    "real madrid": "Madrid", "atletico madrid": "Madrid", "getafe": "Getafe", "rayo vallecano": "Madrid",
    "barcelona": "Barcelona", "espanyol": "Barcelona", "sevilla": "Seville", "real betis": "Seville",
    "betis": "Seville", "valencia": "Valencia", "villarreal": "Villarreal",
    "athletic bilbao": "Bilbao", "athletic club": "Bilbao", "real sociedad": "San Sebastian",
    "celta vigo": "Vigo", "osasuna": "Pamplona", "mallorca": "Palma", "girona": "Girona",
    "alaves": "Vitoria-Gasteiz", "las palmas": "Las Palmas", "valladolid": "Valladolid",
    "bayern munich": "Munich", "bayern": "Munich", "borussia dortmund": "Dortmund", "dortmund": "Dortmund",
    "rb leipzig": "Leipzig", "leipzig": "Leipzig", "bayer leverkusen": "Leverkusen", "leverkusen": "Leverkusen",
    "stuttgart": "Stuttgart", "eintracht frankfurt": "Frankfurt", "frankfurt": "Frankfurt",
    "wolfsburg": "Wolfsburg", "freiburg": "Freiburg", "hoffenheim": "Sinsheim",
    "mainz": "Mainz", "augsburg": "Augsburg", "union berlin": "Berlin",
    "werder bremen": "Bremen", "borussia monchengladbach": "Monchengladbach",
    "paris saint germain": "Paris", "psg": "Paris", "marseille": "Marseille",
    "lyon": "Lyon", "monaco": "Monaco", "lille": "Lille", "nice": "Nice",
    "rennes": "Rennes", "lens": "Lens", "strasbourg": "Strasbourg", "toulouse": "Toulouse",
    "nantes": "Nantes", "brest": "Brest", "montpellier": "Montpellier", "reims": "Reims",
}

MARKETS = {
    "h2h": "1X2 Finale",
    "totals": "Under / Over Gol",
    "double_chance": "Doppia Chance",
    "btts": "Gol / No Gol",
    "h2h_h1": "1X2 1° Tempo",
    "totals_h1": "Under / Over Gol 1° Tempo",
    "correct_score": "Risultato Esatto",
    "alternate_corners": "Under / Over Angoli",
    "h1_corners": "Angoli 1° Tempo",
}

ROLES = {
    "attacker": "Attaccante",
    "attacking midfielder": "Trequartista / Centrocampista",
    "forward": "Attaccante",
    "fw": "Attaccante",
    "midfielder": "Centrocampista",
    "mf": "Centrocampista",
    "defender": "Difensore",
    "df": "Difensore",
    "goalkeeper": "Portiere",
    "gk": "Portiere",
}

SHOT_VIEW_MODES = {
    "both": "Entrambi (Tiri Totali + Tiri in Porta)",
    "total": "Solo Tiri Totali",
    "on_target": "Solo Tiri in Porta",
}

SHOT_SORT_MODES = {
    "total_shots": ("Più Tiri Totali", lambda x: (x["has_shots_tot"], x["shots_total"], x["games_used"])),
    "on_target_shots": ("Più Tiri in Porta", lambda x: (x["has_shots_on"], x["shots_on"], x["games_used"])),
    "games_played": ("Più Partite Giocate", lambda x: (x["games_used"], x["mins_played"])),
    "mins_played": ("Più Minuti Giocati", lambda x: (x["has_mins"], x["mins_played"], x["games_used"])),
    "yellow_cards": ("Più Ammonizioni", lambda x: (x["has_yel"], x["yellow"], x["games_used"])),
    "red_cards": ("Più Espulsioni", lambda x: (x["has_red"], x["red"], x["games_used"])),
}


def norm(s):
    return " ".join((s or "").lower().replace("-", " ").replace(".", " ").split())


def role_it(r):
    return ROLES.get(str(r or "").strip().lower(), str(r or "Ruolo N/D").strip().title())


def match_team(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    skip = {"calcio", "club", "fc", "ac", "as", "ss", "us", "ssc", "cf", "rc", "ud", "cd"}
    return bool({w for w in na.split() if len(w) > 2 and w not in skip} & {w for w in nb.split() if len(w) > 2 and w not in skip})


def grab_list(p):
    if isinstance(p, list):
        return p
    if isinstance(p, dict):
        for k in (
            "data", "response", "leagues", "fixtures", "matches", "recent_matches",
            "recent_results", "upcoming_fixtures", "results", "upcoming",
            "standings", "table", "squad", "teams", "players", "lineups",
            "statistics", "stats", "events", "items", "form",
        ):
            if isinstance(p.get(k), list):
                return p[k]
        if isinstance(p.get("data"), dict):
            for k in ("home", "away", "standings", "table", "teams", "results", "matches"):
                if isinstance(p["data"].get(k), list):
                    return p["data"][k]
    return []


def walk_teams(obj, out):
    if isinstance(obj, list):
        for it in obj:
            walk_teams(it, out)
    elif isinstance(obj, dict):
        t = obj.get("team") if isinstance(obj.get("team"), dict) else None
        if t and (t.get("id") or t.get("team_id")) and (t.get("name") or t.get("team_name") or t.get("full_name")):
            out.append((t.get("id") or t.get("team_id"), str(t.get("name") or t.get("team_name") or t.get("full_name"))))
        for hk in ("home_team", "home", "away_team", "away"):
            ht = obj.get(hk)
            if isinstance(ht, dict) and (ht.get("id") or ht.get("team_id")) and (ht.get("name") or ht.get("team_name") or ht.get("full_name")):
                out.append((ht.get("id") or ht.get("team_id"), str(ht.get("name") or ht.get("team_name") or ht.get("full_name"))))
        if not t and (obj.get("id") or obj.get("team_id")) and (obj.get("name") or obj.get("team_name") or obj.get("full_name")) and any(
            k in obj for k in ("logo", "logo_file", "crest", "country", "code", "short_name", "rank", "position", "points", "league_id")
        ):
            out.append((obj.get("id") or obj.get("team_id"), str(obj.get("name") or obj.get("team_name") or obj.get("full_name"))))
        for v in obj.values():
            if isinstance(v, (list, dict)):
                walk_teams(v, out)


def _to_int(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v)
    try:
        return int(float(str(v).strip()))
    except Exception:
        return None


def _pick_num(dicts, keys):
    for d in dicts:
        if not isinstance(d, dict):
            continue
        for k in keys:
            if k in d and d[k] is not None:
                val = _to_int(d[k])
                if val is not None:
                    return val, True
    return 0, False


def _weather_desc(code):
    mapping = {
        0: "☀️ Sereno",
        1: "🌤️ Prevalentemente sereno",
        2: "⛅ Parzialmente nuvoloso",
        3: "☁️ Coperto",
        45: "🌫️ Nebbia",
        48: "🌫️ Nebbia con brina",
        51: "🌦️ Pioviggine leggera",
        53: "🌦️ Pioviggine moderata",
        55: "🌧️ Pioviggine intensa",
        61: "🌧️ Pioggia debole",
        63: "🌧️ Pioggia moderata",
        65: "⛈️ Pioggia forte",
        71: "🌨️ Neve debole",
        73: "🌨️ Neve moderata",
        75: "❄️ Neve forte",
        80: "🌦️ Rovesci deboli",
        81: "🌧️ Rovesci moderati",
        82: "⛈️ Rovesci forti",
        95: "⛈️ Temporale",
        96: "⛈️ Temporale con grandine",
        99: "⛈️ Temporale forte con grandine",
    }
    return mapping.get(_to_int(code), f"🌡️ Condizione {code}")


def resolve_match_city(home_team, fallback_city="Rome"):
    hn = norm(home_team)
    for k, city in TEAM_CITIES.items():
        if k in hn:
            return city
    return fallback_city


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_match_weather(home_team, date_str="", fallback_city="Rome"):
    city = resolve_match_city(home_team, fallback_city)
    try:
        g = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "it"},
            timeout=10,
        )
        g_res = (g.json() or {}).get("results") or []
        if not g_res:
            return None
        lat = g_res[0]["latitude"]
        lon = g_res[0]["longitude"]
        resolved_city = g_res[0].get("name") or city

        clean_date = str(date_str or "")[:10]
        try:
            target_d = datetime.date.fromisoformat(clean_date) if len(clean_date) == 10 else datetime.date.today()
        except Exception:
            target_d = datetime.date.today()

        today = datetime.date.today()
        daily_vars = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max"

        if target_d < (today - datetime.timedelta(days=2)):
            w = requests.get(
                "https://archive-api.open-meteo.com/v1/archive",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "start_date": target_d.isoformat(),
                    "end_date": target_d.isoformat(),
                    "daily": "weather_code,temperature_2m_max,temperature_2m_min,wind_speed_10m_max",
                    "timezone": "Europe/Rome",
                },
                timeout=10,
            )
        else:
            w = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "start_date": target_d.isoformat(),
                    "end_date": target_d.isoformat(),
                    "daily": daily_vars,
                    "timezone": "Europe/Rome",
                },
                timeout=10,
            )

        if w.status_code != 200:
            return None
        daily = (w.json() or {}).get("daily") or {}
        codes = daily.get("weather_code") or []
        tmax = daily.get("temperature_2m_max") or []
        tmin = daily.get("temperature_2m_min") or []
        precip = daily.get("precipitation_probability_max") or []
        wind = daily.get("wind_speed_10m_max") or []

        if not codes and not tmax:
            return None

        w_txt = _weather_desc(codes[0]) if codes else "N/D"
        t_txt = f"{tmin[0]}°C / {tmax[0]}°C" if (tmin and tmax) else (f"{tmax[0]}°C" if tmax else "N/D")
        p_txt = f"{precip[0]}%" if precip else "N/D"
        wi_txt = f"{wind[0]} km/h" if wind else "N/D"

        return {
            "city": resolved_city,
            "date": target_d.isoformat(),
            "condition": w_txt,
            "temp": t_txt,
            "precip": p_txt,
            "wind": wi_txt,
            "summary": f"{resolved_city} ({target_d.isoformat()}): {w_txt} · Temp {t_txt} · Pioggia {p_txt} · Vento {wi_txt}",
        }
    except Exception:
        return None


def render_weather_banner(weather_obj, match_label=""):
    if not weather_obj:
        return
    prefix = f"<strong>{match_label}</strong> · " if match_label else ""
    st.markdown(
        f"<div class='qr-weather-box'>🌤️ <strong>Meteo giornata</strong> — {prefix}"
        f"📍 <strong>{weather_obj['city']}</strong> ({weather_obj['date']}) · "
        f"{weather_obj['condition']} · 🌡️ <strong>{weather_obj['temp']}</strong> · "
        f"💧 Pioggia: <strong>{weather_obj['precip']}</strong> · 💨 Vento: <strong>{weather_obj['wind']}</strong></div>",
        unsafe_allow_html=True,
    )


def _bbs_headers():
    return {"x-api-key": BBS_KEY, "Authorization": f"Bearer {BBS_KEY}"}


def _bbs_fetch_player_extras(player_name, team_name):
    """Prova a recuperare tiri in porta, ammonizioni ed espulsioni da BigBallsData."""
    if not BBS_KEY:
        return None, None
    hdr = _bbs_headers()
    base = "https://api.bigballsdata.com/v1"
    log = []

    def same_name(a, b):
        na, nb = norm(a), norm(b)
        if not na or not nb:
            return False
        if na == nb or na in nb or nb in na:
            return True
        pa = [w for w in na.split() if len(w) > 2]
        pb = [w for w in nb.split() if len(w) > 2]
        return bool(pa and pb and set(pa) & set(pb))

    try:
        r = requests.get(f"{base}/players", headers=hdr, params={"sport": "football", "search": player_name}, timeout=10)
        if r.status_code == 200:
            items = grab_list(r.json())
            cand = None
            for it in items:
                if not isinstance(it, dict):
                    continue
                pname = it.get("name") or it.get("full_name") or it.get("player_name") or ""
                tname = it.get("team_name") or (it.get("team", {}) if isinstance(it.get("team"), dict) else {}).get("name") or ""
                if same_name(pname, player_name):
                    cand = it
                    if match_team(tname, team_name):
                        break
            if cand and (cand.get("id") or cand.get("player_id")):
                pid = cand.get("id") or cand.get("player_id")
                rs = requests.get(f"{base}/players/{pid}/stats", headers=hdr, params={"sport": "football"}, timeout=10)
                if rs.status_code == 200:
                    sp = rs.json() if isinstance(rs.json(), dict) else {}
                    s_dicts = [sp]
                    for k in ("data", "stats", "statistics", "totals", "season"):
                        if isinstance(sp.get(k), dict):
                            s_dicts.append(sp[k])
                        elif isinstance(sp.get(k), list) and sp[k] and isinstance(sp[k][0], dict):
                            s_dicts.append(sp[k][0])
                    son, h_son = _pick_num(s_dicts, ("shots_on_target", "shotsOnTarget", "on_target", "shots_on"))
                    stot, h_stot = _pick_num(s_dicts, ("shots_total", "shotsTotal", "shots"))
                    yel, h_yel = _pick_num(s_dicts, ("yellow_cards", "yellowCards", "yellow", "yellow_card"))
                    red, h_red = _pick_num(s_dicts, ("red_cards", "redCards", "red", "red_card"))
                    mins, h_mins = _pick_num(s_dicts, ("mins_played", "minutes_played", "minutes", "mins"))
                    return {
                        "shots_total": stot, "has_shots_tot": h_stot,
                        "shots_on": son, "has_shots_on": h_son,
                        "yellow": yel, "has_yel": h_yel,
                        "red": red, "has_red": h_red,
                        "mins_played": mins, "has_mins": h_mins,
                    }, f"BBS hit({pname})"
                else:
                    log.append(f"BBS /players/{pid}/stats->{rs.status_code}")
        else:
            log.append(f"BBS /players->{r.status_code}")
    except Exception as ex:
        log.append(f"BBS err->{ex}")

    return None, " | ".join(log) if log else None


def _extract_cards_from_events_and_stats(base, hdr, player_name, match_dicts):
    yel_total = 0
    red_total = 0
    has_yel = False
    has_red = False
    p_norm = norm(player_name)
    p_parts = [w for w in p_norm.split() if len(w) > 2]

    def same_player(cand):
        cn = norm(cand)
        if not cn or not p_norm:
            return False
        if cn == p_norm or cn in p_norm or p_norm in cn:
            return True
        return bool(p_parts and all(w in cn for w in p_parts))

    checked_fids = set()
    for m in match_dicts or []:
        if not isinstance(m, dict):
            continue
        fid = m.get("fixture_id") or m.get("id") or m.get("match_id")
        if not fid or fid in checked_fids:
            continue
        checked_fids.add(fid)

        try:
            rev = requests.get(f"{base}/fixtures/{fid}/events", headers=hdr, timeout=10)
            if rev.status_code == 200:
                for ev in grab_list(rev.json()):
                    if not isinstance(ev, dict):
                        continue
                    pl_name = ev.get("player_name") or ev.get("player") or ""
                    if isinstance(pl_name, dict):
                        pl_name = pl_name.get("name") or pl_name.get("full_name") or ""
                    if not same_player(pl_name):
                        continue
                    etype = norm(str(ev.get("event_type") or ev.get("type") or ev.get("detail") or ""))
                    if "yellow" in etype and "red" not in etype and "second" not in etype:
                        yel_total += 1
                        has_yel = True
                    elif "red" in etype or "second_yellow" in etype or "dismissal" in etype:
                        red_total += 1
                        has_red = True
        except Exception:
            pass

    return yel_total, red_total, has_yel, has_red


def fmt_pick(mkt, name, pt, desc, h, a):
    sn, low = str(name or ""), str(name or "").lower()
    if mkt in ("h2h", "h2h_h1"):
        s = " (1°T)" if mkt == "h2h_h1" else ""
        return f"1 - Vittoria {h}{s}" if sn == h else (f"2 - Vittoria {a}{s}" if sn == a else (f"X - Pareggio{s}" if low == "draw" else f"{sn}{s}"))
    if mkt == "double_chance":
        return f"DC {sn}"
    if mkt == "btts":
        return f"Gol/NoGol: {sn}"
    if mkt == "correct_score":
        return f"Risultato Esatto {sn}"
    if mkt in ("totals", "totals_h1", "alternate_corners", "h1_corners"):
        u = "Angoli 1°T" if mkt == "h1_corners" else ("Angoli" if mkt == "alternate_corners" else ("Gol 1°T" if mkt == "totals_h1" else "Gol"))
        side = "Over" if low == "over" else ("Under" if low == "under" else sn)
        return f"{side} {pt} {u}" if pt is not None else f"{side} {u}"
    return f"{sn} ({pt})" if pt is not None else sn


def fetch_odds(sk, mkts):
    r = requests.get(
        f"https://api.the-odds-api.com/v4/sports/{sk}/odds",
        params={"apiKey": ODDS_KEY, "regions": "eu,uk", "markets": ",".join(mkts), "oddsFormat": "decimal"},
        timeout=25,
    )
    if r.status_code == 422:
        r = requests.get(
            f"https://api.the-odds-api.com/v4/sports/{sk}/odds",
            params={"apiKey": ODDS_KEY, "regions": "eu,uk", "markets": ",".join([m for m in mkts if m in ("h2h", "totals")] or ["h2h"]), "oddsFormat": "decimal"},
            timeout=25,
        )
    if r.status_code != 200:
        return None, [], f"Errore API Quote ({r.status_code}): {r.text}"
    ev = r.json()
    return ev, sorted({bk.get("title") for e in ev for bk in e.get("bookmakers", []) if bk.get("title")}), None


def filter_ev(raw_ev, mkts, bookie, min_o, max_o):
    bn = norm(bookie) if bookie and bookie != "Tutti" else ""
    out = []
    for e in raw_ev or []:
        h, a, picks = e.get("home_team", ""), e.get("away_team", ""), {}
        for bk in e.get("bookmakers", []):
            bname = bk.get("title", "Bookmaker")
            if bn and bn not in norm(bname):
                continue
            for m in bk.get("markets", []):
                mk = m.get("key", "")
                if mkts and mk not in mkts:
                    continue
                for o in m.get("outcomes", []):
                    if o.get("price") is None:
                        continue
                    odd = float(o["price"])
                    if min_o <= odd <= max_o:
                        lbl = fmt_pick(mk, o.get("name", ""), o.get("point"), o.get("description", ""), h, a)
                        if lbl not in picks or odd > picks[lbl]["odd"]:
                            picks[lbl] = {"pick": lbl, "odd": odd, "prob": round(100.0 / odd, 1), "bookmaker": bname}
        if picks:
            out.append({
                "id": e.get("id", ""),
                "home": h,
                "away": a,
                "match": f"{h} vs {a}",
                "commence": e.get("commence_time", ""),
                "picks": sorted(picks.values(), key=lambda x: x["prob"], reverse=True),
            })
    return out


def get_events(sk):
    r = requests.get(f"https://api.the-odds-api.com/v4/sports/{sk}/events", params={"apiKey": ODDS_KEY}, timeout=20)
    return (r.json(), None) if r.status_code == 200 else (None, f"Errore partite ({r.status_code}): {r.text}")


def get_player_sot_odds(sk, eid, bookie="Tutti"):
    r = requests.get(
        f"https://api.the-odds-api.com/v4/sports/{sk}/events/{eid}/odds",
        params={"apiKey": ODDS_KEY, "regions": "eu,uk,us", "markets": "player_shots_on_target", "oddsFormat": "decimal"},
        timeout=20,
    )
    if r.status_code != 200:
        return {}
    bn = norm(bookie) if bookie and bookie != "Tutti" else ""
    mp = {}
    for bk in r.json().get("bookmakers", []):
        bname = bk.get("title", "Bookmaker")
        if bn and bn not in norm(bname):
            continue
        for m in bk.get("markets", []):
            if m.get("key") != "player_shots_on_target":
                continue
            for o in m.get("outcomes", []):
                pname, side, pt, pr = o.get("description") or o.get("name", ""), o.get("name", ""), o.get("point"), o.get("price")
                if not pname or pr is None:
                    continue
                odd, k, ov = float(pr), norm(pname), str(side).lower() == "over"
                cur = mp.get(k)
                if cur is None or (ov and not cur["ov"]) or (ov == cur["ov"] and odd > cur["odd"]):
                    mp[k] = {"line": f"{side} {pt} in porta".strip() if pt is not None else side, "odd": odd, "bookmaker": bname, "ov": ov}
    return mp


def find_odd(pname, mp):
    if not mp or not pname:
        return None
    ke = norm(pname)
    if ke in mp:
        return mp[ke]
    parts = [p for p in ke.split() if len(p) > 1]
    if not parts:
        return None
    best, bsc = None, 0
    for k, v in mp.items():
        kt = k.split()
        sc = (2 if parts[-1] in kt else 0) + sum(1 for p in parts if p in kt)
        if sc > bsc:
            bsc, best = sc, v
    return best if bsc >= 2 else None


def parse_roster_entry(rec, team_name):
    po = rec.get("player") if isinstance(rec.get("player"), dict) else rec
    name = str(po.get("full_name") or po.get("name") or rec.get("player_name") or rec.get("name") or "").strip()
    if not name:
        return None
    pos = po.get("position") or rec.get("position") or ""
    shirt = po.get("shirt_number") or po.get("jersey_number") or rec.get("shirt_number") or rec.get("jersey_number")
    return {
        "player": name,
        "role": role_it(pos),
        "shirt": _to_int(shirt),
        "team": team_name,
    }


def fetch_player_totals_stats(base, hdr, player_name, tid, shirt_num=None, hist_limit=10, team_name=""):
    params = {"name": player_name, "team_id": tid}
    if shirt_num:
        params["shirt_number"] = shirt_num
    r = requests.get(f"{base}/players/stats", headers=hdr, params=params, timeout=12)
    payload = r.json() if (r.status_code == 200 and isinstance(r.json(), dict)) else {}
    p_obj = payload.get("player") if isinstance(payload.get("player"), dict) else {}
    role = role_it(p_obj.get("position") or "")

    matches_list = payload.get("matches") if isinstance(payload.get("matches"), list) else []
    recent_matches = matches_list[:hist_limit] if matches_list else []
    tot = payload.get("totals") if isinstance(payload.get("totals"), dict) else {}

    stot = son = mins = yel = red = 0
    h_stot = h_son = h_mins = h_yel = h_red = False

    if recent_matches:
        games_used = len(recent_matches)
        for m in recent_matches:
            if not isinstance(m, dict):
                continue
            v1, ok1 = _pick_num([m], ("shots_total", "shotsTotal", "shots"))
            if ok1:
                stot += v1
                h_stot = True
            v2, ok2 = _pick_num([m], ("shots_on_target", "shotsOnTarget", "on_target", "shots_on"))
            if ok2:
                son += v2
                h_son = True
            v3, ok3 = _pick_num([m], ("mins_played", "minutes_played", "minutes", "mins"))
            if ok3:
                mins += v3
                h_mins = True
            v6, ok6 = _pick_num([m], ("yellow_cards", "yellowCards", "yellow", "yellow_card"))
            if ok6:
                yel += v6
                h_yel = True
            v7, ok7 = _pick_num([m], ("red_cards", "redCards", "red", "red_card"))
            if ok7:
                red += v7
                h_red = True
    else:
        games_used, _ = _pick_num([tot], ("appearances", "appearences", "games", "matches"))
        v1, ok1 = _pick_num([tot], ("shots_total", "shotsTotal", "shots"))
        if ok1:
            stot, h_stot = v1, True
        v2, ok2 = _pick_num([tot], ("shots_on_target", "shotsOnTarget", "on_target", "shots_on"))
        if ok2:
            son, h_son = v2, True
        v3, ok3 = _pick_num([tot], ("mins_played", "minutes_played", "minutes", "mins"))
        if ok3:
            mins, h_mins = v3, True
        v6, ok6 = _pick_num([tot], ("yellow_cards", "yellowCards", "yellow", "yellow_card"))
        if ok6:
            yel, h_yel = v6, True
        v7, ok7 = _pick_num([tot], ("red_cards", "redCards", "red", "red_card"))
        if ok7:
            red, h_red = v7, True

    if not h_son and tot:
        v2t, ok2t = _pick_num([tot], ("shots_on_target", "shotsOnTarget", "on_target", "shots_on"))
        if ok2t:
            son, h_son = v2t, True

    if not h_yel and tot:
        v6t, ok6t = _pick_num([tot], ("yellow_cards", "yellowCards", "yellow", "yellow_card"))
        if ok6t:
            yel, h_yel = v6t, True

    if not h_red and tot:
        v7t, ok7t = _pick_num([tot], ("red_cards", "redCards", "red", "red_card"))
        if ok7t:
            red, h_red = v7t, True

    if (not h_yel or not h_red) and recent_matches:
        ev_yel, ev_red, has_ev_y, has_ev_r = _extract_cards_from_events_and_stats(base, hdr, player_name, recent_matches[:5])
        if has_ev_y and not h_yel:
            yel, h_yel = ev_yel, True
        if has_ev_r and not h_red:
            red, h_red = ev_red, True

    extra_log = None
    if BBS_KEY and (not h_son or not h_yel or not h_red):
        bbs_ext, extra_log = _bbs_fetch_player_extras(player_name, team_name)
        if bbs_ext:
            if bbs_ext.get("has_shots_on") and not h_son:
                son, h_son = bbs_ext["shots_on"], True
            if bbs_ext.get("has_shots_tot") and not h_stot:
                stot, h_stot = bbs_ext["shots_total"], True
            if bbs_ext.get("has_yel") and not h_yel:
                yel, h_yel = bbs_ext["yellow"], True
            if bbs_ext.get("has_red") and not h_red:
                red, h_red = bbs_ext["red"], True
            if bbs_ext.get("has_mins") and not h_mins:
                mins, h_mins = bbs_ext["mins_played"], True

    err_msg = None if r.status_code == 200 else f"/players/stats({player_name})->{r.status_code}"
    if extra_log and not payload:
        err_msg = extra_log

    g = max(games_used, 0)
    return {
        "role": role,
        "games_used": g,
        "shots_total": stot,
        "shots_on": son,
        "mins_played": mins,
        "yellow": yel,
        "red": red,
        "has_shots_tot": h_stot,
        "has_shots_on": h_son,
        "has_mins": h_mins,
        "has_yel": h_yel,
        "has_red": h_red,
    }, err_msg


def resolve_team_id(base, hdr, team_name, league_id=None, mdate=""):
    today = datetime.date.today()
    if league_id:
        for path in (f"/standings/{league_id}", f"/leagues/{league_id}"):
            try:
                rs = requests.get(f"{base}{path}", headers=hdr, timeout=15)
                if rs.status_code == 200:
                    cands = []
                    walk_teams(rs.json(), cands)
                    for cid, cname in cands:
                        if match_team(team_name, cname):
                            return cid, cname
            except Exception:
                pass
    dates = []
    for d in (-5, -3, -1, 0, 1, 2):
        ds = (today + datetime.timedelta(days=d)).isoformat()
        if ds not in dates:
            dates.append(ds)
    if mdate and len(str(mdate)) >= 10:
        try:
            d0 = datetime.date.fromisoformat(str(mdate)[:10])
            for d in (-2, -1, 0, 1):
                ds = (d0 + datetime.timedelta(days=d)).isoformat()
                if ds not in dates:
                    dates.append(ds)
        except Exception:
            pass
    for ds in dates[:7]:
        try:
            r = requests.get(f"{base}/fixtures/date/{ds}", headers=hdr, timeout=15)
            if r.status_code == 200:
                for fx in grab_list(r.json()):
                    if not isinstance(fx, dict):
                        continue
                    cands = []
                    walk_teams(fx, cands)
                    for cid, cname in cands:
                        if match_team(team_name, cname):
                            return cid, cname
        except Exception:
            pass
    return None, team_name


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_team_logo_pil(team_id):
    if not team_id:
        return None
    try:
        r = requests.get(
            f"https://sportapi.ai/api/teams/{team_id}/logo",
            headers={"X-Api-Key": SPORTAPI_KEY.strip()},
            timeout=10,
        )
        if r.status_code == 200 and r.content:
            ctype = (r.headers.get("Content-Type") or "").lower()
            if "svg" in ctype or "html" in ctype or "json" in ctype:
                return None
            img = Image.open(io.BytesIO(r.content))
            img.load()
            return img.convert("RGBA")
    except Exception:
        return None
    return None


@st.cache_data(ttl=1800, show_spinner=False)
def get_shooters_both_shots(team_name, league_id=None, mdate="", hist_limit=10):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    log = []
    tid, res_name = resolve_team_id(base, hdr, team_name, league_id, mdate)
    if not tid:
        return [], None, False, f"Squadra {team_name} non trovata su SportAPI.", "nessun ID squadra"

    team_payload = None
    try:
        rt = requests.get(f"{base}/teams/{tid}", headers=hdr, timeout=15)
        if rt.status_code == 200 and isinstance(rt.json(), dict):
            team_payload = rt.json()
            t_obj = team_payload.get("team") if isinstance(team_payload.get("team"), dict) else team_payload
            if isinstance(t_obj, dict) and (t_obj.get("name") or t_obj.get("full_name")):
                res_name = str(t_obj.get("name") or t_obj.get("full_name"))
    except Exception as ex:
        log.append(f"/teams/{tid}->{ex}")

    roster = []
    seen_names = set()
    squad_raw = team_payload.get("squad") if isinstance(team_payload, dict) and isinstance(team_payload.get("squad"), list) else []
    if not squad_raw:
        try:
            rsq = requests.get(f"{base}/teams/{tid}/squad", headers=hdr, timeout=15)
            if rsq.status_code == 200:
                squad_raw = grab_list(rsq.json())
        except Exception as ex:
            log.append(f"/teams/{tid}/squad->{ex}")

    for item in squad_raw:
        if not isinstance(item, dict):
            continue
        pr = parse_roster_entry(item, res_name)
        if pr and norm(pr["player"]) not in seen_names:
            seen_names.add(norm(pr["player"]))
            roster.append(pr)

    if not roster:
        return [], tid, False, f"Rosa non trovata per {res_name} (ID {tid}).", " | ".join(log[:6]) or "rosa vuota"

    rows = []
    hits = 0
    for pl in roster[:16]:
        st_data, st_err = fetch_player_totals_stats(base, hdr, pl["player"], tid, pl.get("shirt"), hist_limit=hist_limit, team_name=res_name)
        if st_err:
            log.append(st_err)
        row = {
            "player": pl["player"],
            "role": st_data["role"] if (st_data and st_data.get("role") and st_data["role"] != "Ruolo N/D") else pl["role"],
            "team": pl["team"],
            "games_used": st_data["games_used"] if st_data else 0,
            "shots_total": st_data["shots_total"] if st_data else 0,
            "shots_on": st_data["shots_on"] if st_data else 0,
            "mins_played": st_data["mins_played"] if st_data else 0,
            "yellow": st_data["yellow"] if st_data else 0,
            "red": st_data["red"] if st_data else 0,
            "has_shots_tot": st_data["has_shots_tot"] if st_data else False,
            "has_shots_on": st_data["has_shots_on"] if st_data else False,
            "has_mins": st_data["has_mins"] if st_data else False,
            "has_yel": st_data["has_yel"] if st_data else False,
            "has_red": st_data["has_red"] if st_data else False,
        }
        if any((row["has_shots_tot"], row["has_shots_on"], row["has_mins"], row["has_yel"], row["has_red"])):
            hits += 1
        rows.append(row)

    bbs_tag = "BBS attivo" if BBS_KEY else "BBS non configurato"
    dbg_txt = f"Team ID: {tid} ({res_name}) | Giocatori: {len(rows)} (con stats: {hits}) | {bbs_tag}" + (f" | {' | '.join(log[:3])}" if log else "")
    return rows, tid, hits > 0, None, dbg_txt


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_standings_data(league_id):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    r = requests.get(f"https://sportapi.ai/api/standings/{league_id}", headers=hdr, timeout=15)
    if r.status_code != 200:
        return [], None, f"Classifica non disponibile ({r.status_code})."
    payload = r.json() if isinstance(r.json(), dict) else {}
    season = payload.get("season") or ""
    raw_rows = grab_list(payload)
    out = []
    for idx, it in enumerate(raw_rows):
        if not isinstance(it, dict):
            continue
        t_obj = it.get("team") if isinstance(it.get("team"), dict) else {}
        t_name = str(t_obj.get("name") or it.get("team_name") or it.get("name") or f"Squadra {idx+1}")
        pos = _to_int(it.get("position") or it.get("rank")) or (idx + 1)
        pld = _to_int(it.get("played")) or 0
        won = _to_int(it.get("won")) or 0
        drw = _to_int(it.get("draw")) or 0
        lst = _to_int(it.get("lost")) or 0
        gf = _to_int(it.get("goals_for"))
        ga = _to_int(it.get("goals_against"))
        pts = _to_int(it.get("points"))
        form_items = it.get("form") if isinstance(it.get("form"), list) else []
        form_str = "".join(str(x.get("result") or "") for x in form_items if isinstance(x, dict))
        out.append({
            "Pos": pos,
            "Squadra": t_name,
            "G": pld,
            "V": won,
            "P": drw,
            "S": lst,
            "GF": gf if gf is not None else "N/D",
            "GS": ga if ga is not None else "N/D",
            "Pt": pts if pts is not None else "N/D",
            "Forma": form_str or "N/D",
        })
    return out, season, None


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_league_hub_data(league_id, date_str):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    out = {"teams_count": 0, "recent": [], "upcoming": [], "by_date": []}

    try:
        rl = requests.get(f"{base}/leagues/{league_id}", headers=hdr, timeout=15)
        if rl.status_code == 200 and isinstance(rl.json(), dict):
            ld = rl.json()
            if isinstance(ld.get("teams"), list):
                out["teams_count"] = len(ld["teams"])
            for m in (ld.get("recent_results") or []):
                if isinstance(m, dict):
                    out["recent"].append(f"{m.get('date','')} | {m.get('home_team','')} {m.get('home_score','-')} - {m.get('away_score','-')} {m.get('away_team','')}")
            for m in (ld.get("upcoming_fixtures") or []):
                if isinstance(m, dict):
                    out["upcoming"].append(f"{m.get('date','')} | {m.get('home_team','')} vs {m.get('away_team','')}")
    except Exception:
        pass

    try:
        rd = requests.get(f"{base}/fixtures/date/{date_str}", headers=hdr, timeout=15)
        if rd.status_code == 200:
            for fx in grab_list(rd.json()):
                if isinstance(fx, dict) and str(fx.get("league_id") or "") == str(league_id):
                    st_lbl = fx.get("status") or ""
                    sc = f"{fx.get('home_score','-')} - {fx.get('away_score','-')}" if fx.get("home_score") is not None else "vs"
                    out["by_date"].append(f"{fx.get('home_team','')} {sc} {fx.get('away_team','')} [{st_lbl}]")
    except Exception:
        pass

    return out


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_h2h_data(team_a, team_b, league_id=None):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    id1, n1 = resolve_team_id(base, hdr, team_a, league_id)
    id2, n2 = resolve_team_id(base, hdr, team_b, league_id)
    if not id1 or not id2:
        return [], f"Impossibile trovare entrambi gli ID squadra ({team_a} / {team_b})."
    r = requests.get(f"{base}/fixtures/h2h/{id1}/{id2}", headers=hdr, timeout=15)
    if r.status_code != 200:
        return [], f"H2H non disponibile ({r.status_code})."
    items = []
    for fx in grab_list(r.json()):
        if isinstance(fx, dict):
            items.append(f"{fx.get('date','')} | {fx.get('home_team', n1)} {fx.get('home_score','-')} - {fx.get('away_score','-')} {fx.get('away_team', n2)} [{fx.get('status','')}]")
    return items, None


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_upcoming_league_matches(league_id):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"
    matches = []
    try:
        rl = requests.get(f"{base}/leagues/{league_id}", headers=hdr, timeout=15)
        if rl.status_code == 200 and isinstance(rl.json(), dict):
            for m in (rl.json().get("upcoming_fixtures") or []):
                if isinstance(m, dict) and m.get("home_team") and m.get("away_team"):
                    matches.append({
                        "id": m.get("id", ""),
                        "home_team": str(m.get("home_team")),
                        "away_team": str(m.get("away_team")),
                        "date": str(m.get("date") or ""),
                    })
    except Exception:
        pass

    if not matches:
        today = datetime.date.today()
        for d in range(0, 7):
            ds = (today + datetime.timedelta(days=d)).isoformat()
            try:
                rd = requests.get(f"{base}/fixtures/date/{ds}", headers=hdr, timeout=15)
                if rd.status_code == 200:
                    for fx in grab_list(rd.json()):
                        if isinstance(fx, dict) and str(fx.get("league_id") or "") == str(league_id):
                            if fx.get("home_team") and fx.get("away_team"):
                                matches.append({
                                    "id": fx.get("id", ""),
                                    "home_team": str(fx.get("home_team")),
                                    "away_team": str(fx.get("away_team")),
                                    "date": str(fx.get("date") or ds),
                                })
            except Exception:
                pass
    return matches


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_corners_home_away_totals(home_team, away_team, league_id=None, ref_date_str=None):
    hdr = {"X-Api-Key": SPORTAPI_KEY.strip()}
    base = "https://sportapi.ai/api"

    def venue_totals(tname, want_home):
        tid, res_n = resolve_team_id(base, hdr, tname, league_id, ref_date_str or "")
        if not tid:
            return 0, None, False, res_n, None
        fixture_ids = []
        try:
            rt = requests.get(f"{base}/teams/{tid}", headers=hdr, timeout=15)
            if rt.status_code == 200 and isinstance(rt.json(), dict):
                tp = rt.json()
                for bucket in ("results", "recent_results", "matches"):
                    for m in (tp.get(bucket) or []):
                        if not isinstance(m, dict):
                            continue
                        status_s = str(m.get("status") or "").upper()
                        if status_s in ("SCHEDULED", "NS", "PST", "CANC"):
                            continue
                        is_h = str(m.get("home_id") or "") == str(tid) or match_team(m.get("home_team", ""), res_n)
                        if is_h == want_home:
                            fid = m.get("id") or m.get("fixture_id")
                            if fid and fid not in fixture_ids:
                                fixture_ids.append(fid)
        except Exception:
            pass

        corner_vals = []
        for fid in fixture_ids[:15]:
            try:
                rst = requests.get(f"{base}/fixtures/{fid}/stats", headers=hdr, timeout=12)
                if rst.status_code != 200:
                    continue
                payload = rst.json() if isinstance(rst.json(), dict) else {}
                data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
                side_blk = data.get("home" if want_home else "away")
                c_val, ok = _pick_num([side_blk], ("corners", "corner_kicks", "corners_total", "total_corners"))
                if ok:
                    corner_vals.append(c_val)
            except Exception:
                pass

        games_cnt = len(corner_vals) if corner_vals else len(fixture_ids[:15])
        if corner_vals:
            return games_cnt, sum(corner_vals), True, res_n, tid
        return games_cnt, None, False, res_n, tid

    h_games, h_corners, h_has, h_name, h_id = venue_totals(home_team, True)
    a_games, a_corners, a_has, a_name, a_id = venue_totals(away_team, False)

    diff_corners = None
    if h_has and a_has and h_corners is not None and a_corners is not None:
        diff_corners = h_corners - a_corners

    return {
        "home_id": h_id,
        "away_id": a_id,
        "home_team": h_name,
        "away_team": a_name,
        "home_games": h_games,
        "home_corners": h_corners,
        "home_has": h_has,
        "away_games": a_games,
        "away_corners": a_corners,
        "away_has": a_has,
        "diff_corners": diff_corners,
    }


def ask_ai(prompt):
    return client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=900,
    ).choices[0].message.content


def build_2_3_picks_prompt(league_lbl, match_lbl, picks_txt="", corners_info="", weather_txt=""):
    return (
        "Sei un analista sportivo. Per questa partita fornisci ESATTAMENTE 2 o 3 opzioni di pronostico tra cui l'utente possa scegliere "
        "(es. una opzione sull'esito 1X2/DC, una su Over/Under Gol e una su Over/Under Calci d'Angolo).\n"
        "Per CIASCUN pronostico indica:\n"
        "- Pronostico (es. 1 Vittoria Casa, Over 1.5/2.5 Gol, Over 8.5/9.5 Angoli)\n"
        "- % di esattezza stimata (es. 68%)\n"
        "- Breve motivazione (1 riga)\n"
        "Alla fine aggiungi una riga 'Somma e consiglio finale' con una sintesi pratica.\n\n"
        f"Competizione: {league_lbl}\n"
        f"Partita: {match_lbl}\n"
        f"{weather_txt}\n"
        f"{corners_info}\n"
        f"{picks_txt}"
    )


def render_team_header(badge, team_name, team_id):
    c_logo, c_txt = st.columns([1, 6])
    logo_img = fetch_team_logo_pil(team_id)
    with c_logo:
        if logo_img is not None:
            st.image(logo_img, width=44)
        else:
            st.markdown(f"<div style='font-size:28px;text-align:center;'>{badge}</div>", unsafe_allow_html=True)
    with c_txt:
        st.markdown(f"<div class='qr-team-banner'><strong>{badge} {team_name}</strong></div>", unsafe_allow_html=True)


def render_col(title, team_id, badge, players, has_real_stats, err, dbg, match_s, league_s, tag, shot_view):
    render_team_header(badge, title, team_id)
    if err:
        st.warning(err)
    if dbg:
        with st.expander("Dettaglio risposta SportAPI"):
            st.code(dbg)
    if not players:
        st.info("Nessun giocatore disponibile.")
        return
    if not has_real_stats:
        st.caption("ℹ️ SportAPI non ha restituito statistiche in `/api/players/stats` per questa squadra al momento.")

    top = players[0]
    st.success(
        f"⭐ Top ({top['role']}): **{top['player']}** | "
        f"Gare: **{top['games_used']}** · Min: **{top['mins_played'] if top.get('has_mins') else 'N/D'}** · "
        f"Tiri tot: **{top['shots_total'] if top.get('has_shots_tot') else 'N/D'}** · "
        f"In porta: **{top['shots_on'] if top.get('has_shots_on') else 'N/D'}** · "
        f"Amm: **{top['yellow'] if top.get('has_yel') else 'N/D'}** · "
        f"Esp: **{top['red'] if top.get('has_red') else 'N/D'}**"
    )

    for i, p in enumerate(players):
        with st.container(border=True):
            qs = f" | 🎯 Quota: **{p['odd']:.2f}** ({p['line']} - {p['bookmaker']})" if p.get("odd") else ""
            st.markdown(f"**{i+1}. {p['player']}** — *{p['role']}* | **Partite giocate: {p['games_used']}**{qs}")

            tot_s = f"**{p['shots_total']}** tiri totali" if p.get("has_shots_tot") else "N/D"
            on_s = f"**{p['shots_on']}** tiri in porta" if p.get("has_shots_on") else "N/D"

            if shot_view == "both":
                col_t1, col_t2 = st.columns(2)
                with col_t1:
                    st.markdown(f"<div class='qr-subbox'>🎯 <strong>Sezione Tiri Totali</strong><br>{tot_s}</div>", unsafe_allow_html=True)
                with col_t2:
                    st.markdown(f"<div class='qr-subbox-alt'>🥅 <strong>Sezione Tiri in Porta</strong><br>{on_s}</div>", unsafe_allow_html=True)
            elif shot_view == "total":
                st.markdown(f"<div class='qr-subbox'>🎯 <strong>Sezione Tiri Totali</strong><br>{tot_s}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='qr-subbox-alt'>🥅 <strong>Sezione Tiri in Porta</strong><br>{on_s}</div>", unsafe_allow_html=True)

            mins_s = f"**{p['mins_played']}** min" if p.get("has_mins") else "N/D"
            yel_s = f"**{p['yellow']}**" if p.get("has_yel") else "N/D"
            red_s = f"**{p['red']}**" if p.get("has_red") else "N/D"

            st.caption(
                f"⏱️ Minuti giocati: {mins_s} | 🟨 Ammonizioni: {yel_s} | 🟥 Espulsioni: {red_s} | ⚽ Partite giocate: **{p['games_used']}**"
            )

            if st.button("Analizza giocatore con IA", key=f"aip_{tag}_{i}_{p['player']}"):
                with st.spinner("Analisi IA in corso..."):
                    st.markdown(ask_ai(
                        f"Analizza in 3 punti brevi in italiano questo giocatore (senza calcolare medie):\n"
                        f"{league_s} | {match_s} | {p['player']} ({p['team']}, {p['role']}) | "
                        f"Partite giocate: {p['games_used']} | Minuti giocati: {p['mins_played'] if p.get('has_mins') else 'N/D'} | "
                        f"Tiri totali: {p['shots_total'] if p.get('has_shots_tot') else 'N/D'} | "
                        f"Tiri in porta: {p['shots_on'] if p.get('has_shots_on') else 'N/D'} | "
                        f"Ammonizioni: {p['yellow'] if p.get('has_yel') else 'N/D'} | "
                        f"Espulsioni: {p['red'] if p.get('has_red') else 'N/D'} | "
                        f"Quota tiri in porta: {p.get('odd') or 'N/D'}. "
                        "Indica: 1) Volume totale su partite/minuti, 2) Tiri e cartellini totali, 3) Sintesi."
                    ))


def run():
    col_l, col_info = st.columns([2, 1])
    with col_l:
        league_name = st.selectbox("🏆 Campionato / Coppa", list(LEAGUES.keys()))
    with col_info:
        st.metric("Competizione attiva", league_name.split(" ", 1)[-1])

    sk, league_id, _, default_city = LEAGUES[league_name]

    t1, t2, t3, t4, t5 = st.tabs([
        "📊 1. Quote & 2-3 Pronostici",
        "🎯 2. Tiri, Partite, Minuti & Cartellini",
        "🏅 3. Classifica",
        "📅 4. Campionati, Risultati & H2H",
        "🚩 5. Corner Prossime Partite & Pronostici",
    ])

    with t1:
        sel_mkts = st.multiselect("Mercati da cercare", list(MARKETS.keys()), default=["h2h", "totals", "alternate_corners"], format_func=lambda x: MARKETS.get(x, x))
        c1, c2 = st.columns(2)
        with c1:
            min_o, max_o = st.slider("Fascia Quota", 1.01, 10.00, (1.10, 2.50), 0.01)
        with c2:
            bookie_c = st.text_input("Filtro Bookmaker (es. Tutti, Pinnacle, Unibet)", value="Tutti")

        if st.button("🔍 Cerca partite", type="primary", use_container_width=True):
            if not sel_mkts:
                st.warning("Seleziona almeno un mercato.")
            else:
                with st.spinner("Scansione quote in corso..."):
                    raw_ev, blist, err = fetch_odds(sk, sel_mkts)
                st.session_state.update({
                    "raw_ev": raw_ev, "blist": blist, "m_err": err,
                    "m_league": league_name, "m_mkts": sel_mkts,
                    "m_bookie": bookie_c, "m_min": min_o, "m_max": max_o,
                    "m_city": default_city,
                })

        if st.session_state.get("m_err"):
            st.error(st.session_state["m_err"])
        elif "raw_ev" in st.session_state:
            if st.session_state.get("blist"):
                st.caption("🏦 Bookmaker presenti: " + ", ".join(st.session_state["blist"][:12]))
            matches = filter_ev(
                st.session_state.get("raw_ev"),
                st.session_state.get("m_mkts") or [],
                st.session_state.get("m_bookie", "Tutti"),
                st.session_state.get("m_min", 1.10),
                st.session_state.get("m_max", 2.50),
            )
            if not matches:
                st.info("Nessuna partita trovata con questi filtri.")
            for i, ev in enumerate(matches):
                with st.container(border=True):
                    st.subheader(f"⚽ {ev['match']}")
                    st.caption(f"🕒 Orario UTC: {ev['commence']}")
                    w_obj = fetch_match_weather(ev["home"], ev.get("commence", ""), st.session_state.get("m_city", default_city))
                    render_weather_banner(w_obj)
                    lmap = {f"{p['pick']} (@ {p['odd']:.2f} - {p['prob']}%)": p for p in ev["picks"]}
                    chosen = st.multiselect("Scegli gli esiti da visualizzare", options=list(lmap.keys()), default=list(lmap.keys())[:2], key=f"sel_{i}_{ev['id']}")
                    if st.button("🎯 Genera 2-3 pronostici con % esattezza", key=f"best_{i}_{ev['id']}"):
                        with st.spinner("Elaborazione 2-3 pronostici..."):
                            lines = "\n".join(f"- {p['pick']} | Quota: {p['odd']:.2f} | Prob. implicita: {p['prob']}% | {p['bookmaker']}" for p in ev["picks"][:10])
                            w_txt = f"Meteo giornata: {w_obj['summary']}" if w_obj else ""
                            st.session_state[f"btxt_{i}_{ev['id']}"] = ask_ai(
                                build_2_3_picks_prompt(st.session_state.get("m_league", ""), ev["match"], f"Quote disponibili:\n{lines}", weather_txt=w_txt)
                            )
                    if st.session_state.get(f"btxt_{i}_{ev['id']}"):
                        st.info(st.session_state[f"btxt_{i}_{ev['id']}"])
                    for pk in [lmap[x] for x in chosen if x in lmap]:
                        st.success(f"Esito: **{pk['pick']}** | Quota: **{pk['odd']:.2f}** ({pk['bookmaker']}) | Prob. implicita: **{pk['prob']}%**")

    with t2:
        st.markdown("Scegli cosa visualizzare tra **Tiri Totali**, **Tiri in Porta** oppure **Entrambi**, più **partite giocate**, **minuti giocati**, **ammonizioni** ed **espulsioni**.")
        c1, c2, c3 = st.columns(3)
        with c1:
            shot_view = st.selectbox("Sezione Tiri da mostrare", list(SHOT_VIEW_MODES.keys()), format_func=lambda k: SHOT_VIEW_MODES[k])
        with c2:
            shot_sort = st.selectbox("Ordina classifica per", list(SHOT_SORT_MODES.keys()), format_func=lambda k: SHOT_SORT_MODES[k][0])
        with c3:
            hist_limit = st.slider("Partite storiche", 1, 20, 10)

        if st.button("📆 Carica partite della competizione", use_container_width=True):
            with st.spinner("Caricamento calendario..."):
                ev_list, ev_err = get_events(sk)
            st.session_state.update({"ev_list": ev_list or [], "ev_err": ev_err})

        if st.session_state.get("ev_err"):
            st.error(st.session_state["ev_err"])
        elif st.session_state.get("ev_list"):
            emap = {f"{e.get('home_team')} vs {e.get('away_team')} ({str(e.get('commence_time', ''))[:10]})": e for e in st.session_state["ev_list"]}
            ch = emap[st.selectbox("Seleziona la partita", list(emap.keys()))]
            if st.button("🚀 Interroga Statistiche Giocatori", type="primary", use_container_width=True):
                ht, at, eid, mdate = ch.get("home_team", ""), ch.get("away_team", ""), ch.get("id", ""), str(ch.get("commence_time", ""))[:10]
                with st.spinner("Interrogazione statistiche giocatori e meteo in corso..."):
                    hl, h_tid, rh, eh, dh = get_shooters_both_shots(ht, league_id, mdate, hist_limit=hist_limit)
                    al, a_tid, ra, ea, da = get_shooters_both_shots(at, league_id, mdate, hist_limit=hist_limit)
                    omap = get_player_sot_odds(sk, eid, "Tutti")
                    m_weather = fetch_match_weather(ht, mdate, default_city)

                st.session_state.update({
                    "p_raw_home": hl, "p_raw_away": al,
                    "p_htid": h_tid, "p_atid": a_tid,
                    "p_rh": rh, "p_ra": ra,
                    "p_ht": ht, "p_at": at,
                    "p_eh": eh, "p_ea": ea,
                    "p_dh": dh, "p_da": da,
                    "p_match": f"{ht} vs {at}",
                    "p_league": league_name,
                    "p_omap": omap,
                    "p_weather": m_weather,
                })

        if "p_raw_home" in st.session_state or "p_raw_away" in st.session_state:
            render_weather_banner(st.session_state.get("p_weather"), st.session_state.get("p_match", ""))
            omap_cur = st.session_state.get("p_omap") or {}

            def prep_shots(lst):
                out = []
                for s in (lst or []):
                    it, mo = dict(s), find_odd(s["player"], omap_cur)
                    it.update({
                        "odd": mo["odd"] if mo else None,
                        "line": mo["line"] if mo else None,
                        "bookmaker": mo["bookmaker"] if mo else None,
                    })
                    out.append(it)
                return sorted(out, key=SHOT_SORT_MODES[shot_sort][1], reverse=True)

            home_ready = prep_shots(st.session_state.get("p_raw_home"))
            away_ready = prep_shots(st.session_state.get("p_raw_away"))

            c1, c2 = st.columns(2)
            with c1:
                render_col(
                    st.session_state.get("p_ht", "Squadra Casa"),
                    st.session_state.get("p_htid"),
                    "🏠",
                    home_ready,
                    st.session_state.get("p_rh", False),
                    st.session_state.get("p_eh"),
                    st.session_state.get("p_dh"),
                    st.session_state.get("p_match", ""),
                    st.session_state.get("p_league", ""),
                    "home",
                    shot_view,
                )
            with c2:
                render_col(
                    st.session_state.get("p_at", "Squadra Trasferta"),
                    st.session_state.get("p_atid"),
                    "✈️",
                    away_ready,
                    st.session_state.get("p_ra", False),
                    st.session_state.get("p_ea"),
                    st.session_state.get("p_da"),
                    st.session_state.get("p_match", ""),
                    st.session_state.get("p_league", ""),
                    "away",
                    shot_view,
                )

    with t3:
        st.markdown("Classifica aggiornata e forma recente della competizione selezionata.")
        if st.button("🏅 Interroga Classifica Campionato", type="primary", use_container_width=True):
            with st.spinner("Caricamento classifica..."):
                st_rows, st_season, st_err = fetch_standings_data(league_id)
            st.session_state.update({"st_rows": st_rows, "st_season": st_season, "st_err": st_err, "st_league": league_name})

        if st.session_state.get("st_err"):
            st.warning(st.session_state["st_err"])
        elif st.session_state.get("st_rows"):
            s_lbl = f" ({st.session_state['st_season']})" if st.session_state.get("st_season") else ""
            st.subheader(f"Classifica {st.session_state.get('st_league', league_name)}{s_lbl}")
            st.dataframe(st.session_state["st_rows"], use_container_width=True, hide_index=True)

    with t4:
        st.markdown("Risultati recenti, partite del giorno e scontri diretti (H2H).")
        ref_date = st.date_input("Data riferimento risultati/partite", value=datetime.date.today(), key="hub_date")
        c1, c2 = st.columns(2)
        with c1:
            t_h2h_1 = st.text_input("Squadra 1 (H2H)", value="", placeholder="Es. Lazio o Inter")
        with c2:
            t_h2h_2 = st.text_input("Squadra 2 (H2H)", value="", placeholder="Es. Roma o Milan")

        if st.button("📅 Interroga Dati Campionato & Risultati", type="primary", use_container_width=True):
            with st.spinner("Caricamento dati campionato e risultati..."):
                hub_d = fetch_league_hub_data(league_id, ref_date.isoformat())
                h2h_list, h2h_err = ([], None)
                if t_h2h_1.strip() and t_h2h_2.strip():
                    h2h_list, h2h_err = fetch_h2h_data(t_h2h_1.strip(), t_h2h_2.strip(), league_id)
            st.session_state.update({"hub_d": hub_d, "h2h_list": h2h_list, "h2h_err": h2h_err})

        if "hub_d" in st.session_state:
            hd = st.session_state["hub_d"]
            st.metric("Squadre censite nella competizione", hd.get("teams_count", 0))
            col_a, col_b = st.columns(2)
            with col_a:
                if hd.get("by_date"):
                    st.markdown("**📌 Partite / Risultati nella data:**")
                    for line in hd["by_date"][:20]:
                        st.write(f"- {line}")
                if hd.get("upcoming"):
                    st.markdown("**🗓️ Prossime partite:**")
                    for line in hd["upcoming"][:10]:
                        st.write(f"- {line}")
            with col_b:
                if hd.get("recent"):
                    st.markdown("**✅ Risultati recenti:**")
                    for line in hd["recent"][:10]:
                        st.write(f"- {line}")
                if st.session_state.get("h2h_err"):
                    st.warning(st.session_state["h2h_err"])
                elif st.session_state.get("h2h_list"):
                    st.markdown("**⚔️ Scontri diretti (H2H):**")
                    for line in st.session_state["h2h_list"][:10]:
                        st.write(f"- {line}")

    with t5:
        st.markdown("Prende le squadre direttamente dalle **prossime partite** della competizione e calcola **partite giocate**, **corner totali** in casa e fuori casa, **differenza tra casa e trasferta** e **meteo della giornata**.")
        if st.button("📆 Carica prossime partite", use_container_width=True):
            with st.spinner("Caricamento prossime partite..."):
                up_matches = fetch_upcoming_league_matches(league_id)
            st.session_state["up_matches"] = up_matches

        up_list = st.session_state.get("up_matches") or []
        if up_list:
            up_map = {f"{m['home_team']} vs {m['away_team']} ({m['date']})": m for m in up_list}
            sel_up = up_map[st.selectbox("Seleziona una prossima partita", list(up_map.keys()), key="sel_up_corner")]
            if st.button("🚩 Calcola Corner Casa vs Trasferta, Meteo e 2-3 Pronostici", type="primary", use_container_width=True):
                with st.spinner("Calcolo partite, corner totali, meteo e pronostici..."):
                    ref_d = sel_up.get("date") or datetime.date.today().isoformat()
                    cres = fetch_corners_home_away_totals(
                        sel_up["home_team"],
                        sel_up["away_team"],
                        league_id,
                        ref_d,
                    )
                    w_obj = fetch_match_weather(sel_up["home_team"], ref_d, default_city)
                    h_c_txt = f"{cres['home_corners']} corner totali in {cres['home_games']} partite in casa" if cres["home_has"] else f"corner N/D ({cres['home_games']} partite in casa)"
                    a_c_txt = f"{cres['away_corners']} corner totali in {cres['away_games']} partite fuori casa" if cres["away_has"] else f"corner N/D ({cres['away_games']} partite fuori casa)"
                    diff_txt = f"{cres['diff_corners']:+d} corner (Casa - Trasferta)" if cres["diff_corners"] is not None else "Differenza N/D"
                    c_info = (
                        f"{cres['home_team']}: {h_c_txt} | "
                        f"{cres['away_team']}: {a_c_txt} | "
                        f"Differenza casa/trasferta: {diff_txt}"
                    )
                    w_txt = f"Meteo giornata: {w_obj['summary']}" if w_obj else ""
                    picks_23 = ask_ai(
                        build_2_3_picks_prompt(league_name, f"{cres['home_team']} vs {cres['away_team']}", corners_info=c_info, weather_txt=w_txt)
                    )
                st.session_state["c_match_res"] = {"cres": cres, "picks_23": picks_23, "weather": w_obj}
        else:
            st.info("Clicca su **Carica prossime partite** per scegliere una gara della competizione.")

        if "c_match_res" in st.session_state:
            pack = st.session_state["c_match_res"]
            cr = pack["cres"]
            render_weather_banner(pack.get("weather"), f"{cr['home_team']} vs {cr['away_team']}")
            col_h, col_a, col_s = st.columns(3)
            with col_h:
                render_team_header("🏠", f"{cr['home_team']} (In Casa)", cr.get("home_id"))
                h_val = f"{cr['home_corners']} corner" if cr["home_has"] else "N/D"
                st.metric("Corner Totali Casa", h_val, f"{cr['home_games']} partite giocate in casa")
            with col_a:
                render_team_header("✈️", f"{cr['away_team']} (Fuori Casa)", cr.get("away_id"))
                a_val = f"{cr['away_corners']} corner" if cr["away_has"] else "N/D"
                st.metric("Corner Totali Trasferta", a_val, f"{cr['away_games']} partite giocate fuori casa")
            with col_s:
                st.markdown("<div class='qr-team-banner'><strong>⚖️ Differenza Casa / Trasferta</strong></div>", unsafe_allow_html=True)
                d_val = f"{cr['diff_corners']:+d}" if cr["diff_corners"] is not None else "N/D"
                st.metric("Differenza Corner", d_val, "Casa meno Trasferta")

            st.markdown("### 🎯 2-3 Pronostici per la partita e % di esattezza")
            st.info(pack["picks_23"])


try:
    run()
except Exception as e:
    st.error(f"Errore runtime: {e}")

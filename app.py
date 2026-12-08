import datetime, requests, streamlit as st
from groq import Groq

st.set_page_config(page_title="QuotaRadar", page_icon="⚽", layout="centered")
st.title("⚽ QuotaRadar")
st.caption("Scanner quote, selezione esiti, esito più probabile IA e tiri in porta giocatori.")

try:
    GROQ_KEY = st.secrets["GROQ_API_KEY"]
    ODDS_KEY = st.secrets["ODDS_API_KEY"]
    SPORTAPI_KEY = st.secrets["SPORTAPI_KEY"]
except Exception as e:
    st.error(f"Errore Secrets: {e}"); st.stop()

client = Groq(api_key=GROQ_KEY)

LEAGUES = {
    "Serie A": ("soccer_italy_serie_a", [135]),
    "Premier League": ("soccer_epl", [39]),
    "LaLiga": ("soccer_spain_la_liga", [140]),
    "Bundesliga": ("soccer_germany_bundesliga", [78]),
    "Ligue 1": ("soccer_france_ligue_one", [61]),
    "Champions League": ("soccer_uefa_champs_league", [2]),
    "Europa League": ("soccer_uefa_europa_league", [3]),
    "Conference League": ("soccer_uefa_europa_conference_league", [848]),
}
MARKETS = {
    "h2h": "1X2 Finale", "totals": "Under / Over Gol", "double_chance": "Doppia Chance",
    "btts": "Gol / No Gol", "h2h_h1": "1X2 1° Tempo", "totals_h1": "Under / Over Gol 1° Tempo",
    "correct_score": "Risultato Esatto", "alternate_corners": "Under / Over Angoli",
    "h1_corners": "Angoli 1° Tempo", "player_shots_on_target": "Tiri in Porta Giocatori",
}
ROLES = {"attacker": "Attaccante", "forward": "Attaccante", "fw": "Attaccante", "midfielder": "Centrocampista", "mf": "Centrocampista", "defender": "Difensore", "df": "Difensore", "goalkeeper": "Portiere", "gk": "Portiere"}

norm = lambda s: " ".join((s or "").lower().replace("-", " ").replace(".", " ").split())
role_it = lambda r: ROLES.get(str(r or "").strip().lower(), str(r or "Ruolo N/D").strip().title())

def match_team(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb: return False
    if na == nb or na in nb or nb in na: return True
    skip = {"calcio", "club", "fc", "ac", "as", "ss", "us", "ssc"}
    return bool({w for w in na.split() if len(w) > 2 and w not in skip} & {w for w in nb.split() if len(w) > 2 and w not in skip})

def grab_list(p):
    if isinstance(p, list): return p
    if isinstance(p, dict):
        for k in ("data", "response", "fixtures", "matches", "standings", "table", "squad", "players", "items", "results"):
            if isinstance(p.get(k), list): return p[k]
    return []

def fmt_pick(mkt, name, pt, desc, h, a):
    sn, low = str(name or ""), str(name or "").lower()
    if mkt in ("h2h", "h2h_h1"):
        s = " (1°T)" if mkt == "h2h_h1" else ""
        return f"1 - Vittoria {h}{s}" if sn == h else (f"2 - Vittoria {a}{s}" if sn == a else (f"X - Pareggio{s}" if low == "draw" else f"{sn}{s}"))
    if mkt == "double_chance": return f"DC {sn}"
    if mkt == "btts": return f"Gol/NoGol: {sn}"
    if mkt == "correct_score": return f"Risultato Esatto {sn}"
    if mkt in ("totals", "totals_h1", "alternate_corners", "h1_corners"):
        u = "Angoli 1°T" if mkt == "h1_corners" else ("Angoli" if mkt == "alternate_corners" else ("Gol 1°T" if mkt == "totals_h1" else "Gol"))
        side = "Over" if low == "over" else ("Under" if low == "under" else sn)
        return f"{side} {pt} {u}" if pt is not None else f"{side} {u}"
    if mkt == "player_shots_on_target": return f"{desc or sn} - {sn} {pt} tiri in porta".strip()
    return f"{sn} ({pt})" if pt is not None else sn

def fetch_odds(sk, mkts):
    r = requests.get(f"https://api.the-odds-api.com/v4/sports/{sk}/odds", params={"apiKey": ODDS_KEY, "regions": "eu,uk", "markets": ",".join(mkts), "oddsFormat": "decimal"}, timeout=25)
    if r.status_code == 422:
        r = requests.get(f"https://api.the-odds-api.com/v4/sports/{sk}/odds", params={"apiKey": ODDS_KEY, "regions": "eu,uk", "markets": ",".join([m for m in mkts if m in ("h2h", "totals")] or ["h2h"]), "oddsFormat": "decimal"}, timeout=25)
    if r.status_code != 200: return None, [], f"Errore API Quote ({r.status_code}): {r.text}"
    ev = r.json()
    return ev, sorted({bk.get("title") for e in ev for bk in e.get("bookmakers", []) if bk.get("title")}), None

def filter_ev(raw_ev, mkts, bookie, min_o, max_o):
    bn = norm(bookie) if bookie and bookie != "Tutti" else ""
    out = []
    for e in raw_ev or []:
        h, a, picks = e.get("home_team", ""), e.get("away_team", ""), {}
        for bk in e.get("bookmakers", []):
            bname = bk.get("title", "Bookmaker")
            if bn and bn not in norm(bname): continue
            for m in bk.get("markets", []):
                mk = m.get("key", "")
                if mkts and mk not in mkts: continue
                for o in m.get("outcomes", []):
                    if o.get("price") is None: continue
                    odd = float(o["price"])
                    if min_o <= odd <= max_o:
                        lbl = fmt_pick(mk, o.get("name", ""), o.get("point"), o.get("description", ""), h, a)
                        if lbl not in picks or odd > picks[lbl]["odd"]:
                            picks[lbl] = {"pick": lbl, "odd": odd, "prob": round(100.0 / odd, 1), "bookmaker": bname}
        if picks:
            out.append({"id": e.get("id", ""), "match": f"{h} vs {a}", "commence": e.get("commence_time", ""), "picks": sorted(picks.values(), key=lambda x: x["prob"], reverse=True)})
    return out

def get_events(sk):
    r = requests.get(f"https://api.the-odds-api.com/v4/sports/{sk}/events", params={"apiKey": ODDS_KEY}, timeout=20)
    return (r.json(), None) if r.status_code == 200 else (None, f"Errore partite ({r.status_code}): {r.text}")

def get_player_odds(sk, eid, bookie="Tutti"):
    r = requests.get(f"https://api.the-odds-api.com/v4/sports/{sk}/events/{eid}/odds", params={"apiKey": ODDS_KEY, "regions": "eu,uk,us", "markets": "player_shots_on_target", "oddsFormat": "decimal"}, timeout=20)
    if r.status_code != 200: return {}, f"Quote tiri in porta non disponibili ({r.status_code})."
    bn = norm(bookie) if bookie and bookie != "Tutti" else ""
    mp = {}
    for bk in r.json().get("bookmakers", []):
        bname = bk.get("title", "Bookmaker")
        if bn and bn not in norm(bname): continue
        for m in bk.get("markets", []):
            if m.get("key") != "player_shots_on_target": continue
            for o in m.get("outcomes", []):
                pname, side, pt, pr = o.get("description") or o.get("name", ""), o.get("name", ""), o.get("point"), o.get("price")
                if not pname or pr is None: continue
                odd, k, ov = float(pr), norm(pname), str(side).lower() == "over"
                cur = mp.get(k)
                if cur is None or (ov and not cur["ov"]) or (ov == cur["ov"] and odd > cur["odd"]):
                    mp[k] = {"line": f"{side} {pt} in porta".strip() if pt is not None else side, "odd": odd, "bookmaker": bname, "ov": ov}
    return mp, None

def find_odd(pname, mp):
    if not mp or not pname: return None
    ke = norm(pname)
    if ke in mp: return mp[ke]
    parts = [p for p in ke.split() if len(p) > 1]
    if not parts: return None
    best, bsc = None, 0
    for k, v in mp.items():
        kt = k.split()
        sc = (2 if parts[-1] in kt else 0) + sum(1 for p in parts if p in kt)
        if sc > bsc: bsc, best = sc, v
    return best if bsc >= 2 else None

def parse_pl(rec, team, yr):
    po = rec.get("player") if isinstance(rec.get("player"), dict) else rec
    st_raw = rec.get("statistics") or rec.get("stats") or rec
    g, so, pos = 0, 0, po.get("position") or rec.get("position")
    if isinstance(st_raw, list):
        for s in st_raw:
            if not isinstance(s, dict): continue
            go, sho = s.get("games") if isinstance(s.get("games"), dict) else s, s.get("shots") if isinstance(s.get("shots"), dict) else s
            g += int(go.get("appearences") or go.get("appearances") or go.get("games") or go.get("matches") or 0)
            so += int(sho.get("on") or sho.get("shots_on_target") or sho.get("shotsOnTarget") or s.get("shots_on_target") or 0)
            pos = pos or go.get("position") or s.get("position")
    elif isinstance(st_raw, dict):
        g = int(st_raw.get("appearances") or st_raw.get("appearences") or st_raw.get("matches") or st_raw.get("games") or rec.get("games") or 0)
        so = int(st_raw.get("shots_on_target") or st_raw.get("shotsOnTarget") or st_raw.get("shots_on") or ((st_raw.get("shots") or {}).get("on") if isinstance(st_raw.get("shots"), dict) else 0) or rec.get("shots_on_target") or 0)
        pos = pos or st_raw.get("position")
    return {"id": po.get("id") or rec.get("id"), "player": str(po.get("name") or rec.get("player_name") or rec.get("name") or "Giocatore"), "role": role_it(pos), "team": team, "season": yr, "games": g, "shots_on": so, "avg": round(so / g, 2) if g > 0 else 0.0}

@st.cache_data(ttl=1800, show_spinner=False)
def get_shooters(team_name, sk="", mdate=""):
    hdr, base, log, tid, res_name = {"X-Api-Key": SPORTAPI_KEY.strip()}, "https://sportapi.ai/api", [], None, team_name
    today = datetime.date.today()
    dates = []
    if mdate and len(str(mdate)) >= 10:
        try:
            d0 = datetime.date.fromisoformat(str(mdate)[:10])
            dates = [(d0 + datetime.timedelta(days=d)).isoformat() for d in (-1, 0, 1, 2)]
        except Exception: pass
    for d in (-2, -1, 0, 1, 2, 3):
        ds = (today + datetime.timedelta(days=d)).isoformat()
        if ds not in dates: dates.append(ds)

    for ds in dates[:5]:
        try:
            r = requests.get(f"{base}/fixtures/date/{ds}", headers=hdr, timeout=15)
            if r.status_code in (401, 403): return [], f"Chiave SportAPI non valida ({r.status_code}).", r.text[:200]
            if r.status_code == 200:
                for fx in grab_list(r.json()):
                    if not isinstance(fx, dict): continue
                    for hk, ak in [("home_team", "home"), ("away_team", "away")]:
                        t = fx.get(hk) or fx.get(ak) or fx.get(f"{ak}_team")
                        if isinstance(t, dict) and (t.get("id") or t.get("team_id")) and (t.get("name") or t.get("team_name")):
                            if match_team(team_name, str(t.get("name") or t.get("team_name"))):
                                tid, res_name = t.get("id") or t.get("team_id"), str(t.get("name") or t.get("team_name")); break
                    if tid: break
            else: log.append(f"/fixtures/date/{ds}->{r.status_code}")
            if tid: break
        except Exception as ex: log.append(f"/fixtures/date/{ds}->{ex}")

    if not tid:
        for lid in LEAGUES.get(sk, ("", []))[1]:
            try:
                r = requests.get(f"{base}/standings/{lid}", headers=hdr, timeout=15)
                if r.status_code == 200:
                    def walk_st(lst):
                        for row in lst:
                            if not isinstance(row, dict): continue
                            for sub in ("rows", "standings"):
                                if isinstance(row.get(sub), list):
                                    hit = walk_st(row[sub])
                                    if hit: return hit
                            t = row.get("team") if isinstance(row.get("team"), dict) else row
                            cid, cname = t.get("id") or t.get("team_id"), t.get("name") or t.get("team_name")
                            if cid and cname and match_team(team_name, str(cname)): return cid, str(cname)
                        return None
                    hit = walk_st(grab_list(r.json()))
                    if hit: tid, res_name = hit; break
                else: log.append(f"/standings/{lid}->{r.status_code}")
            except Exception as ex: log.append(f"/standings/{lid}->{ex}")

    if not tid: return [], f"Squadra {team_name} non trovata su SportAPI.", " | ".join(log[:6]) or "nessun ID"

    rows = []
    for path in (f"/teams/{tid}/squad", f"/teams/{tid}"):
        try:
            r = requests.get(f"{base}{path}", headers=hdr, timeout=15)
            if r.status_code != 200: log.append(f"{path}->{r.status_code}"); continue
            lst = grab_list(r.json())
            if not lst and isinstance(r.json(), dict):
                obj = r.json().get("data") or r.json().get("response") or r.json()
                if isinstance(obj, dict) and isinstance(obj.get("squad"), list): lst = obj["squad"]
            parsed = [parse_pl(x, res_name, today.year) for x in lst if isinstance(x, dict)]
            if parsed: rows = parsed; break
        except Exception as ex: log.append(f"{path}->{ex}")

    if not rows: return [], f"Nessun giocatore in rosa trovato su SportAPI per {res_name}.", " | ".join(log[:6]) or "rosa vuota"
    rows.sort(key=lambda x: (x["avg"], x["shots_on"], x["games"]), reverse=True)
    return rows, None, ""

def ask_ai(prompt):
    return client.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": prompt}], temperature=0.3, max_tokens=900).choices[0].message.content

def render_col(title, players, err, dbg, match_s, league_s, tag):
    st.subheader(title)
    if err: st.warning(err)
    if dbg:
        with st.expander("Dettaglio risposta SportAPI"): st.code(dbg)
    if not players: st.info("Nessun giocatore disponibile per questa squadra."); return
    top = players[0]
    qt = f"Quota: **{top['odd']:.2f}** ({top['line']} - {top['bookmaker']})" if top["odd"] else "Quota: N/D"
    st.success(f"Top tiratore ({top['role']}): **{top['player']}** | Media: **{top['avg']}** tiri in porta/partita ({top['shots_on']} in {top['games']} gare) | {qt}")
    for i, p in enumerate(players):
        with st.container(border=True):
            qs = f"**Quota: {p['odd']:.2f}** ({p['line']} - {p['bookmaker']})" if p["odd"] else "Quota: N/D"
            st.write(f"**{i+1}. {p['player']}** — *{p['role']}* | Media tiri in porta: **{p['avg']}** ({p['shots_on']} in porta / {p['games']} gare) | {qs}")
            if st.button("Analizza rischio giocatore con IA", key=f"aip_{tag}_{i}_{p['player']}"):
                with st.spinner("Analisi IA in corso..."):
                    st.markdown(ask_ai(f"Analizza in 3 punti brevi in italiano questo giocatore ({p['role']}) della rosa: {league_s} | {match_s} | {p['player']} ({p['team']}) | Media tiri in porta: {p['avg']} ({p['shots_on']} in {p['games']} gare) | Quota: {p['odd'] or 'N/D'}. Indica: 1) Rischio statistico, 2) Coerenza media/quota, 3) Sintesi prudente."))

def run():
    league_name = st.selectbox("Campionato / Coppa", list(LEAGUES.keys()))
    sk = LEAGUES[league_name][0]
    t1, t2 = st.tabs(["Scanner Quote & Esito", "Tiri in Porta Giocatori"])

    with t1:
        sel_mkts = st.multiselect("Mercati da cercare", list(MARKETS.keys()), default=["h2h", "totals"], format_func=lambda x: MARKETS.get(x, x))
        c1, c2 = st.columns(2)
        with c1: min_o, max_o = st.slider("Fascia Quota", 1.01, 10.00, (1.10, 1.25), 0.01)
        with c2: bookie_c = st.text_input("Filtro Bookmaker (es. Tutti, Pinnacle, Unibet)", value="Tutti")

        if st.button("Cerca partite e esito consigliato", type="primary", use_container_width=True):
            if not sel_mkts: st.warning("Seleziona almeno un mercato.")
            else:
                with st.spinner("Scansione quote in corso..."):
                    raw_ev, blist, err = fetch_odds(sk, sel_mkts)
                st.session_state.update({"raw_ev": raw_ev, "blist": blist, "m_err": err, "m_league": league_name, "m_mkts": sel_mkts, "m_bookie": bookie_c, "m_min": min_o, "m_max": max_o})

        if st.session_state.get("m_err"): st.error(st.session_state["m_err"])
        elif "raw_ev" in st.session_state:
            if st.session_state.get("blist"): st.caption("Bookmaker presenti: " + ", ".join(st.session_state["blist"][:12]))
            matches = filter_ev(st.session_state.get("raw_ev"), st.session_state.get("m_mkts") or [], st.session_state.get("m_bookie", "Tutti"), st.session_state.get("m_min", 1.10), st.session_state.get("m_max", 1.25))
            if not matches: st.info("Nessuna partita trovata con questi filtri.")
            for i, ev in enumerate(matches):
                with st.container(border=True):
                    st.subheader(ev["match"]); st.caption(f"Orario UTC: {ev['commence']}")
                    lmap = {f"{p['pick']} (@ {p['odd']:.2f} - {p['prob']}%)": p for p in ev["picks"]}
                    chosen = st.multiselect("Scegli gli esiti da visualizzare", options=list(lmap.keys()), default=list(lmap.keys())[:1], key=f"sel_{i}_{ev['id']}")
                    if st.button("Estrai esito più probabile con IA", key=f"best_{i}_{ev['id']}"):
                        with st.spinner("Analisi IA in corso..."):
                            lines = "\n".join(f"- {p['pick']} | Quota: {p['odd']:.2f} | Prob. implicita: {p['prob']}% | {p['bookmaker']}" for p in ev["picks"])
                            st.session_state[f"btxt_{i}_{ev['id']}"] = ask_ai(f"Analizza questi esiti disponibili ed estrai UN SOLO risultato principale più probabile da valutare.\nCompetizione: {st.session_state.get('m_league','')}\nPartita: {ev['match']}\nEsiti:\n{lines}\nRispondi in italiano in 3 punti brevi: 1) Esito più probabile (uno solo), 2) Motivazione, 3) Rischio principale.")
                    if st.session_state.get(f"btxt_{i}_{ev['id']}"): st.info(st.session_state[f"btxt_{i}_{ev['id']}"])
                    for j, pk in enumerate([lmap[x] for x in chosen if x in lmap]):
                        st.success(f"Esito: **{pk['pick']}** | Quota: **{pk['odd']:.2f}** ({pk['bookmaker']}) | Prob. implicita: **{pk['prob']}%**")
                        if st.button("Analizza rischio con IA", key=f"risk_{i}_{j}_{ev['id']}"):
                            with st.spinner("Analisi IA in corso..."):
                                st.markdown(ask_ai(f"Analizza in 3 punti brevi in italiano: {st.session_state.get('m_league','')} | {ev['match']} | {pk['pick']} @ {pk['odd']:.2f}. Indica: 1) Rischio, 2) Fattori chiave, 3) Sintesi prudente."))

    with t2:
        st.write("Giocatori divisi tra squadra in casa e squadra fuori casa, con ruolo e ordinati da chi tira di più a chi tira di meno in porta.")
        bfp = st.text_input("Filtro Bookmaker Giocatori", value="Tutti", key="bfp")
        if st.button("Carica partite della competizione", use_container_width=True):
            with st.spinner("Caricamento calendario..."):
                ev_list, ev_err = get_events(sk)
            st.session_state.update({"ev_list": ev_list or [], "ev_err": ev_err})

        if st.session_state.get("ev_err"): st.error(st.session_state["ev_err"])
        elif st.session_state.get("ev_list"):
            emap = {f"{e.get('home_team')} vs {e.get('away_team')} ({str(e.get('commence_time', ''))[:10]})": e for e in st.session_state["ev_list"]}
            ch = emap[st.selectbox("Seleziona la partita", list(emap.keys()))]
            if st.button("Analizza Tiri in Porta Giocatori", type="primary", use_container_width=True):
                ht, at, eid, mdate = ch.get("home_team", ""), ch.get("away_team", ""), ch.get("id", ""), str(ch.get("commence_time", ""))[:10]
                with st.spinner("Analisi rose casa/trasferta, ruoli e quote in corso..."):
                    hl, eh, dh = get_shooters(ht, sk, mdate)
                    al, ea, da = get_shooters(at, sk, mdate)
                    omap, eodd = get_player_odds(sk, eid, bfp)
                def attach(lst):
                    out = []
                    for s in lst:
                        it, mo = dict(s), find_odd(s["player"], omap)
                        it.update({"odd": mo["odd"] if mo else None, "line": mo["line"] if mo else None, "bookmaker": mo["bookmaker"] if mo else None})
                        out.append(it)
                    return sorted(out, key=lambda x: (x["avg"], x["shots_on"], x["games"]), reverse=True)
                st.session_state.update({"p_home": attach(hl), "p_away": attach(al), "p_ht": ht, "p_at": at, "p_eh": eh, "p_ea": ea, "p_dh": dh, "p_da": da, "p_eodd": eodd, "p_match": f"{ht} vs {at}", "p_league": league_name})

        if "p_home" in st.session_state or "p_away" in st.session_state:
            if st.session_state.get("p_eodd"): st.info(st.session_state["p_eodd"])
            c1, c2 = st.columns(2)
            with c1: render_col(f"🏠 Casa: {st.session_state.get('p_ht', 'Squadra Casa')}", st.session_state.get("p_home") or [], st.session_state.get("p_eh"), st.session_state.get("p_dh"), st.session_state.get("p_match", ""), st.session_state.get("p_league", ""), "home")
            with c2: render_col(f"✈️ Trasferta: {st.session_state.get('p_at', 'Squadra Trasferta')}", st.session_state.get("p_away") or [], st.session_state.get("p_ea"), st.session_state.get("p_da"), st.session_state.get("p_match", ""), st.session_state.get("p_league", ""), "away")

try: run()
except Exception as e: st.error(f"Errore runtime: {e}")

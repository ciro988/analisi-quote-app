"""WINPULSE — interfaccia ricostruita con navigazione stabile e sezioni isolate."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import streamlit as st
import pandas as pd

from .data_sources import COMPETITIONS, SourceError, fetch_csv, standings_from_results, team_form
from .model import estimate
from .player_data import summarize_player_history, player_market_frame
from .team_data import team_match_frame, summarize_team_matches, split_team_matches
from .ticket import calculate_ticket
from .archive import evaluate_ticket
from .acca import build_auto_candidates, build_suggested_ticket
from advanced_prediction_engine import estimate_match_intelligence, estimate_first_half_intelligence
from elevenfooty_helpers import latest_release, get_player_match_history, get_player_market_rows, get_team_market_rows, DatasetError
from .match_markets import analyze_match_team_markets


st.set_page_config(page_title="WINPULSE", page_icon="⚽", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
.stApp{background:#edf3f9;color:#10243a}
.block-container{max-width:1500px;padding-top:1.2rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#071a2b}
[data-testid="stSidebar"] *{color:#f4f8fc}
.wp-hero{padding:24px 28px;border-radius:18px;background:linear-gradient(115deg,#102d50,#087080);color:white;margin-bottom:18px}
.wp-hero h1{color:white;margin:0;font-size:2rem}.wp-hero p{color:#dceaf5;margin:6px 0 0}
div[data-testid="stMetric"]{background:white;border:1px solid #dce5ee;border-radius:12px;padding:12px}
.stButton>button{border-radius:10px;font-weight:650}
</style>
""", unsafe_allow_html=True)

SECTIONS = [
    "🏆 Classifiche", "🌍 Campionati", "📊 Statistiche squadre",
    "👤 Statistiche giocatori", "🧠 Analisi giocatori", "🎯 Pronostici IA",
    "🧠 Bolla automatica", "🧾 Schedina manuale", "🗂️ Archivio",
]

sections = {
    "🏆 Classifiche": "Classifiche",
    "🌍 Campionati": "Campionati",
    "📊 Statistiche squadre": "Statistiche squadre",
    "👤 Statistiche giocatori": "Statistiche giocatori",
    "🧠 Analisi giocatori": "Analisi giocatori",
    "🎯 Pronostici IA": "Pronostici IA",
    "🧠 Bolla automatica": "Bolla automatica",
    "🧾 Schedina manuale": "Schedina manuale",
    "🗂️ Archivio": "Archivio",
}

@st.cache_data(ttl=900, show_spinner=False)
def load_competition(name: str):
    results = fetch_csv(name, "results")
    fixtures = fetch_csv(name, "fixtures")
    table = standings_from_results(results["data"])
    return results, fixtures, table

@st.cache_data(ttl=21600, show_spinner=False)
def load_players(name: str):
    release = latest_release()
    history = get_player_match_history(name, release)
    props = get_player_market_rows(name, release)
    return release, summarize_player_history(history), player_market_frame(props), history

@st.cache_data(ttl=21600, show_spinner=False)
def load_team_stats(name: str):
    release = latest_release()
    return release, get_team_market_rows(name, release)

def display_frame(frame: pd.DataFrame, *, height: int | None = None):
    """Render tabellare robusto anche con colonne miste/NULL provenienti da CSV e SQLite."""
    if frame is None or frame.empty:
        st.info("Nessun dato pubblicato disponibile per questa vista.")
        return
    safe = frame.copy()
    for col in safe.columns:
        if pd.api.types.is_datetime64_any_dtype(safe[col]):
            safe[col] = safe[col].dt.strftime("%d/%m/%Y").fillna("")
        elif safe[col].dtype == "object":
            safe[col] = safe[col].map(lambda x: "" if x is None or (isinstance(x, float) and pd.isna(x)) else str(x))
    st.dataframe(safe, use_container_width=True, hide_index=True, height=height)

def fixture_label(row):
    dt = pd.to_datetime(row.get("date"), errors="coerce", utc=True)
    date_text = dt.strftime("%d/%m/%Y") if pd.notna(dt) else "Data N/D"
    time_text = str(row.get("time") or "").strip()
    home = str(row.get("home") or "").strip()
    away = str(row.get("away") or "").strip()
    return f"{date_text} {time_text} · {home} - {away}".strip()

def model_rows(results_frame):
    rows = []
    if results_frame is None or results_frame.empty:
        return rows
    for row in results_frame.to_dict("records"):
        try:
            hg, ag = float(row.get("ft_home")), float(row.get("ft_away"))
        except (TypeError, ValueError):
            continue
        if pd.isna(hg) or pd.isna(ag):
            continue
        rows.append({
            "date": row.get("date"), "home": row.get("home"), "away": row.get("away"),
            "home_goals": hg, "away_goals": ag,
            "ht_home": row.get("ht_home"), "ht_away": row.get("ht_away"),
            "ht_result": row.get("ht_result"),
        })
    return rows

def show_market_table(markets):
    rows = [{"Mercato": name, "Probabilità modello %": value,
             "Quota equa teorica": round(100 / value, 2) if value and value > 0 else None}
            for name, value in (markets or {}).items()]
    if rows:
        display_frame(pd.DataFrame(rows).sort_values("Probabilità modello %", ascending=False))

def show_match_analysis(home, away, table, results_frame):
    standings = {str(r["Squadra"]): r for r in table.to_dict("records")} if not table.empty else {}
    analysis = estimate_match_intelligence(home, away, standings.get(home, {}), standings.get(away, {}), model_rows(results_frame))
    if not analysis.get("available"):
        st.warning(analysis.get("reason", "Dati insufficienti per il modello."))
    else:
        a, b, c = st.columns(3)
        a.metric("Gol attesi casa", analysis["lambda_home"])
        b.metric("Gol attesi trasferta", analysis["lambda_away"])
        c.metric("Campione", f'{analysis.get("sample_matches", 0)} gare · {analysis.get("reliability", "N/D")}')
        show_market_table(analysis.get("markets"))
        st.caption(analysis.get("method", ""))
        for limitation in analysis.get("limitations", []):
            st.caption("• " + limitation)
    ht = estimate_first_half_intelligence(home, away, model_rows(results_frame))
    st.markdown("#### ⏱️ Primo tempo")
    if ht.get("available"):
        a, b, c = st.columns(3)
        a.metric("Gol attesi 1°T", ht["expected_goals"])
        b.metric("Campione casa", ht["sample"]["home"])
        c.metric("Campione trasferta", ht["sample"]["away"])
        show_market_table(ht["markets"])
    else:
        st.info(ht.get("reason", "Statistiche del primo tempo non pubblicate."))

st.sidebar.markdown("# ⚽ WINPULSE")
st.sidebar.caption("FOOTBALL INTELLIGENCE · RICOSTRUZIONE STABILE")
section = st.sidebar.radio("NAVIGAZIONE", list(sections), label_visibility="collapsed", key="wp_nav_rebuilt")
competition = st.sidebar.selectbox("COMPETIZIONE", list(COMPETITIONS), key="wp_competition_rebuilt")
st.sidebar.divider()
st.sidebar.caption("Fonti pubbliche: Open Matchday e dataset 11footy.")
st.sidebar.caption("I dati mancanti restano N/D: nessun valore inventato.")
st.sidebar.caption("Le stime statistiche non garantiscono vincite.")

st.markdown('<div class="wp-hero"><h1>⚽ WINPULSE</h1><p>Football intelligence · statistiche verificabili · analisi pre-partita</p></div>', unsafe_allow_html=True)
st.markdown(f"### {section} <span style='color:#698097;font-size:.8em'>· {competition}</span>", unsafe_allow_html=True)

# Il caricamento della competizione è condiviso, ma un errore non deve mai interrompere la navigazione.
try:
    with st.spinner("Caricamento dei dati pubblici…"):
        result_pack, fixture_pack, standings = load_competition(competition)
    results = result_pack["data"]
    fixtures = fixture_pack["data"]
    st.caption(f"Risultati: {len(results)} · Calendario: {len(fixtures)} · Ultima lettura: {result_pack.get('retrieved_at_utc','N/D')[:19]} UTC")
except Exception as exc:
    results, fixtures, standings = pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    st.error("Fonte della competizione temporaneamente non disponibile.")
    st.caption(f"Dettaglio: {type(exc).__name__}: {exc}")

if section == "🏆 Classifiche":
    st.markdown("#### Classifica ufficiale ricostruita dai risultati conclusi")
    display_frame(standings)
    st.caption("Punti, vittorie, pareggi, sconfitte, gol fatti e subiti sono calcolati dai risultati pubblicati.")

elif section == "🌍 Campionati":
    st.markdown("#### Calendario e risultati")
    if fixtures.empty:
        st.info("La fonte non ha pubblicato partite per questa competizione.")
    else:
        fixture_view = fixtures.copy()
        fixture_view["Data"] = pd.to_datetime(fixture_view.get("date"), errors="coerce", utc=True).dt.strftime("%d/%m/%Y").fillna("N/D")
        cols = [c for c in ["Data", "time", "home", "away"] if c in fixture_view.columns]
        display_frame(fixture_view[cols].rename(columns={"time":"Ora","home":"Casa","away":"Trasferta"}))
        labels = [fixture_label(r) for r in fixtures.to_dict("records")]
        selected = st.selectbox("Apri la scheda della partita", labels, index=None, placeholder="Seleziona una partita…", key="wp_fixture_select")
        if selected:
            row = fixtures.iloc[labels.index(selected)]
            home, away = str(row.get("home")), str(row.get("away"))
            st.markdown(f"### {home} — {away}")
            home_row = standings[standings["Squadra"] == home] if not standings.empty else pd.DataFrame()
            away_row = standings[standings["Squadra"] == away] if not standings.empty else pd.DataFrame()
            if not home_row.empty and not away_row.empty:
                left, right = st.columns(2)
                left.metric(f"{home} · posizione", int(home_row.iloc[0]["Pos"]))
                right.metric(f"{away} · posizione", int(away_row.iloc[0]["Pos"]))
            st.markdown("#### Forma recente")
            f1, f2 = st.columns(2)
            f1.write({home: team_form(results, home)})
            f2.write({away: team_form(results, away)})
            st.markdown("#### Analisi mercati")
            show_match_analysis(home, away, standings, results)
            with st.expander("Statistiche avanzate squadra (corner, tiri, cartellini e falli)"):
                try:
                    release, team_rows = load_team_stats(competition)
                    market_result = analyze_match_team_markets(home, away, team_rows)
                    if market_result:
                        st.write(market_result)
                    else:
                        st.info("La fonte non pubblica un campione sufficiente di statistiche avanzate per questa partita.")
                except Exception as exc:
                    st.warning(f"Statistiche avanzate non disponibili: {type(exc).__name__}: {exc}")

elif section == "📊 Statistiche squadre":
    try:
        release, rows = load_team_stats(competition)
        teams = sorted({str(r.get("home_team")) for r in rows if r.get("home_team")} |
                       {str(r.get("away_team")) for r in rows if r.get("away_team")})
        if not teams:
            st.warning("Il dataset non contiene statistiche squadra per questa competizione.")
        else:
            team = st.selectbox("Seleziona squadra", teams, key="wp_team_stats_select")
            frame = team_match_frame(rows, team)
            summary = summarize_team_matches(frame)
            venue = split_team_matches(frame)
            cols = st.columns(4)
            cols[0].metric("Partite registrate", summary.get("matches", 0))
            cols[1].metric("Gol fatti medi", summary.get("goals_for") if summary.get("goals_for") is not None else "N/D")
            cols[2].metric("Gol subiti medi", summary.get("goals_against") if summary.get("goals_against") is not None else "N/D")
            cols[3].metric("Corner medi", summary.get("corners_for") if summary.get("corners_for") is not None else "N/D")
            st.markdown("#### Rendimento casa / trasferta")
            st.write(venue)
            st.markdown("#### Storico statistiche partita")
            display_frame(frame)
    except Exception as exc:
        st.error(f"Statistiche squadra non disponibili: {type(exc).__name__}: {exc}")

elif section in ("👤 Statistiche giocatori", "🧠 Analisi giocatori"):
    try:
        with st.spinner("Lettura archivio giocatori 11footy…"):
            release, players, props, history = load_players(competition)
        if players.empty:
            st.warning("La fonte non ha pubblicato presenze individuali per questa competizione/stagione.")
        else:
            teams = sorted(players["Squadra"].dropna().astype(str).unique().tolist())
            team = st.selectbox("Squadra", teams, key="wp_player_team")
            subset = players[players["Squadra"] == team].copy()
            st.markdown("#### Rosa e statistiche stagionali")
            display_frame(subset)
            if section == "🧠 Analisi giocatori":
                names = sorted(subset["Giocatore"].dropna().astype(str).unique().tolist())
                player = st.selectbox("Giocatore", names, key="wp_player_name")
                st.markdown(f"#### Mercati individuali · {player}")
                player_props = props[props["Giocatore"] == player] if not props.empty else pd.DataFrame()
                if player_props.empty:
                    st.info("Non esiste un campione sufficiente per stimare mercati individuali di questo giocatore.")
                else:
                    display_frame(player_props)
                player_history = pd.DataFrame([r for r in history if r.get("player") == player and r.get("team") == team])
                st.markdown("#### Storico presenze")
                display_frame(player_history)
    except Exception as exc:
        st.error(f"Archivio giocatori non disponibile: {type(exc).__name__}: {exc}")

elif section == "🎯 Pronostici IA":
    if standings.empty:
        st.warning("Servono risultati conclusi per generare analisi.")
    else:
        names = standings["Squadra"].astype(str).tolist()
        c1, c2 = st.columns(2)
        home = c1.selectbox("Squadra casa", names, key="wp_model_home")
        away = c2.selectbox("Squadra trasferta", [n for n in names if n != home], key="wp_model_away")
        if st.button("Analizza partita", type="primary", key="wp_run_analysis"):
            show_match_analysis(home, away, standings, results)

elif section == "🧠 Bolla automatica":
    st.write("Scansione dei campionati configurati. Sono proposti soltanto mercati con dati e campione minimo.")
    if st.button("Scansiona tutte le competizioni", type="primary", key="wp_scan_acca"):
        bundles, errors = [], []
        progress = st.progress(0)
        for index, name in enumerate(COMPETITIONS):
            try:
                rp, fp, tb = load_competition(name)
                bundles.append({"competition":name, "results":rp["data"], "fixtures":fp["data"], "table":tb})
            except Exception as exc:
                errors.append(f"{name}: {type(exc).__name__}")
            progress.progress((index + 1) / len(COMPETITIONS))
        outcome = build_auto_candidates(bundles)
        st.session_state["wp_auto_candidates"] = outcome
        st.session_state["wp_auto_errors"] = errors
    outcome = st.session_state.get("wp_auto_candidates")
    if outcome:
        st.metric("Partite esaminate", outcome.get("examined", 0))
        st.metric("Suggerimenti disponibili", len(outcome.get("candidates", [])))
        if outcome.get("candidates"):
            display_frame(pd.DataFrame(outcome["candidates"]))
            ticket = build_suggested_ticket(outcome["candidates"], max_events=3, stake=10)
            st.markdown("#### Multipla teorica")
            st.write(ticket)
            st.caption("Quote eque teoriche del modello, non quote offerte dai bookmaker. Probabilità combinata calcolata assumendo indipendenza.")
        else:
            st.info("Nessun candidato supera i criteri statistici e il campione minimo.")
        for error in st.session_state.get("wp_auto_errors", []):
            st.caption(error)

elif section == "🧾 Schedina manuale":
    st.markdown("#### Calcolatore multipla")
    if "wp_legs" not in st.session_state:
        st.session_state["wp_legs"] = [{"event":"","market":"1X2","selection":"","odds":""},{"event":"","market":"Gol","selection":"","odds":""}]
    legs = st.session_state["wp_legs"]
    with st.form("wp_ticket_form"):
        edited = []
        for i, leg in enumerate(legs):
            st.markdown(f"**Evento {i+1}**")
            a,b,c,d = st.columns(4)
            event = a.text_input("Partita", value=leg.get("event",""), key=f"wp_event_{i}")
            market = b.selectbox("Mercato", ["1X2","Doppia chance","Over/Under","Goal/No Goal","Corner","Giocatore"], key=f"wp_market_{i}")
            selection = c.text_input("Selezione", value=leg.get("selection",""), key=f"wp_selection_{i}")
            odds = d.text_input("Quota", value=str(leg.get("odds","")), key=f"wp_odds_{i}")
            edited.append({"event":event,"market":market,"selection":selection,"odds":odds})
        stake = st.number_input("Importo teorico €", min_value=0.0, value=10.0, step=1.0)
        submitted = st.form_submit_button("Calcola multipla")
    if submitted:
        try:
            calc = calculate_ticket(edited, stake)
            st.session_state["wp_last_ticket"] = calc
            st.success(f"Quota totale: {calc['total_odds']} · Ritorno lordo teorico: € {calc['gross_return']:.2f}")
            st.json(calc)
            if st.button("Salva nell'archivio", key="wp_save_ticket"):
                archive = st.session_state.get("wp_ticket_archive", [])
                archive.append({**calc,"competition":competition,"created_at":datetime.now(timezone.utc).isoformat()})
                st.session_state["wp_ticket_archive"] = archive
                st.success("Schedina salvata in questa sessione.")
        except Exception as exc:
            st.error(str(exc))
    col_a, col_b = st.columns(2)
    if col_a.button("Aggiungi evento", key="wp_add_leg") and len(legs) < 10:
        st.session_state["wp_legs"] = legs + [{"event":"","market":"1X2","selection":"","odds":""}]
        st.rerun()
    if col_b.button("Rimuovi ultimo evento", key="wp_remove_leg") and len(legs) > 2:
        st.session_state["wp_legs"] = legs[:-1]
        st.rerun()
    st.caption("La schedina è un calcolo dimostrativo. L'importo non è un invito a scommettere.")

elif section == "🗂️ Archivio":
    archive = st.session_state.get("wp_ticket_archive", [])
    if not archive:
        st.info("Nessuna schedina salvata in questa sessione. L'archivio persistente richiede esportazione o database.")
    else:
        for i, ticket in enumerate(archive, 1):
            with st.expander(f"Scheda {i} · {ticket.get('events',0)} eventi"):
                st.write(ticket)

st.divider()
st.caption("WINPULSE · Gratuito · Fonti dichiarate · Dati mancanti non inventati · Nessuna previsione garantisce una vincita.")

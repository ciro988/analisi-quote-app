from __future__ import annotations
from datetime import datetime, timezone
import streamlit as st
import pandas as pd
from .data_sources import COMPETITIONS, SourceError, fetch_csv, standings_from_results, team_form
from .model import estimate

st.set_page_config(page_title="WINPULSE · Football Intelligence",page_icon="⚽",layout="wide",initial_sidebar_state="expanded")
st.markdown("""<style>
:root{color-scheme:light} .stApp{background:#edf3f9;color:#12243a}.block-container{padding-top:1.2rem;max-width:1600px}
[data-testid="stSidebar"]{background:#071a2b;color:#f5f8fc;border-right:1px solid #24445e}
[data-testid="stSidebar"] *{color:#f5f8fc!important}
.wp-hero{background:linear-gradient(115deg,#102d50,#075c69);padding:26px 30px;border-radius:18px;color:white;margin-bottom:18px;box-shadow:0 10px 28px #102d5022}
.wp-hero h1{color:white;font-size:2rem;margin:0}.wp-hero p{color:#d8e8f4;margin:8px 0 0}
.wp-card{background:white;border:1px solid #d5e0eb;border-radius:14px;padding:16px 18px;margin:10px 0;box-shadow:0 4px 14px #102d5009}
[data-testid="stMetric"]{background:#fff;border:1px solid #d5e0eb;padding:14px;border-radius:12px}
.stButton>button{border-radius:10px;font-weight:650}.stSelectbox label,.stRadio label{font-weight:650}
small,.muted{color:#60748a}
</style>""",unsafe_allow_html=True)

@st.cache_data(ttl=900,show_spinner=False)
def load_bundle(competition:str):
    results=fetch_csv(competition,"results"); fixtures=fetch_csv(competition,"fixtures")
    return results,fixtures,standings_from_results(results["data"])

st.sidebar.markdown("# ⚽ WINPULSE")
st.sidebar.caption("FOOTBALL INTELLIGENCE · VERSIONE 2")
sections={"🏆 Classifiche":"Classifiche","🌍 Campionati":"Campionati","📊 Statistiche squadre":"Statistiche squadre","👤 Statistiche giocatori":"Statistiche giocatori","🧠 Analisi giocatori":"Analisi giocatori","🎯 Pronostici IA":"Pronostici IA","🧾 Schedina manuale":"Schedina manuale","🗂️ Archivio":"Archivio"}
section=st.sidebar.radio("NAVIGAZIONE",list(sections),label_visibility="collapsed")
competition=st.sidebar.selectbox("COMPETIZIONE",list(COMPETITIONS),index=0)
st.sidebar.divider()
st.sidebar.markdown("### Stato fonti")
st.sidebar.caption("Open Matchday · CSV pubblici senza chiave")
st.sidebar.caption("OpenFootball · fonte di calendario/risultati alternativa in integrazione")
st.sidebar.caption("Nessun dato viene sostituito con valori inventati.")
st.sidebar.divider(); st.sidebar.caption("WINPULSE è gratuito. Le stime non garantiscono vincite.")

st.markdown('<div class="wp-hero"><h1>⚽ WINPULSE</h1><p>Analisi calcistica basata su dati pubblici verificabili · Stagione 2026/27</p></div>',unsafe_allow_html=True)
c1,c2=st.columns([3,1]); c1.markdown(f"### {sections[section]} · {competition}"); c2.caption("Aggiornamento on demand · cache 15 min")
try:
    with st.spinner(f"Lettura dati pubblici: {competition}…"):
        results,fixtures,table=load_bundle(competition)
    rframe,fframe=results["data"],fixtures["data"]
    st.success(f"Fonte raggiunta · risultati: {len(rframe)} righe · calendario: {len(fframe)} righe · aggiornamento {results['retrieved_at_utc'][:19]} UTC")
except SourceError as exc:
    st.error(str(exc)); st.info("La fonte non ha pubblicato i dati richiesti o non è raggiungibile. Non mostriamo classifiche o pronostici non verificati.")
    st.stop()

if section=="🏆 Classifiche":
    st.markdown("### Classifica calcolata dai risultati conclusi")
    if table.empty: st.warning("Classifica non disponibile: la fonte non contiene risultati conclusi sufficienti.")
    else: st.dataframe(table,use_container_width=True,hide_index=True)
    st.caption("Punti, vittorie, pareggi, sconfitte, gol fatti/subiti e differenza reti sono ricalcolati dai risultati finali presenti nella fonte.")
elif section=="🌍 Campionati":
    st.markdown("### Partite in programma e risultati")
    if not fframe.empty:
        view=fframe.copy(); view["Data"]=view["date"].dt.strftime("%d/%m/%Y")
        cols=[c for c in ["Data","time","home","away"] if c in view.columns]
        st.dataframe(view[cols].rename(columns={"time":"Ora","home":"Casa","away":"Trasferta"}),use_container_width=True,hide_index=True)
    if not rframe.empty:
        done=rframe[rframe.get("played",pd.Series(False,index=rframe.index)).fillna(False)].copy()
        st.markdown("#### Ultimi risultati")
        if not done.empty:
            done["Data"]=done["date"].dt.strftime("%d/%m/%Y"); done["Risultato"]=done["ft_home"].astype(int).astype(str)+" - "+done["ft_away"].astype(int).astype(str)
            st.dataframe(done[["Data","home","Risultato","away"]].rename(columns={"home":"Casa","away":"Trasferta"}),use_container_width=True,hide_index=True)
elif section=="📊 Statistiche squadre":
    if table.empty: st.warning("Statistiche squadra non disponibili.")
    else:
        team=st.selectbox("Seleziona squadra",table["Squadra"].tolist())
        row=table[table["Squadra"]==team].iloc[0]; form=team_form(rframe,team)
        a,b,c,d=st.columns(4); a.metric("Posizione",int(row["Pos"])); b.metric("Punti",int(row["Pt"])); c.metric("Gol fatti",int(row["GF"])); d.metric("Gol subiti",int(row["GS"]))
        st.markdown(f"**Forma ultime {form['matches']} partite:** {form['form']}")
        st.dataframe(table[table["Squadra"]==team],use_container_width=True,hide_index=True)
elif section in ("👤 Statistiche giocatori","🧠 Analisi giocatori"):
    st.warning("Statistiche individuali della stagione corrente non sono ancora disponibili in una fonte aperta verificata per questa competizione.")
    st.write("Non mostriamo rose, tiri in porta, minuti, assist o presenze presunti. Questa sezione sarà attivata solo quando avremo una fonte stabile con copertura e condizioni di riutilizzo verificabili.")
elif section=="🎯 Pronostici IA":
    st.markdown("### Motore statistico WINPULSE")
    if table.empty: st.warning("Pronostici sospesi: classifica non disponibile.")
    else:
        names=table["Squadra"].tolist(); home=st.selectbox("Squadra casa",names,key="model_home"); away=st.selectbox("Squadra trasferta",[x for x in names if x!=home],key="model_away")
        if st.button("Calcola analisi",type="primary"):
            model=estimate(home,away,table)
            if not model["available"]: st.warning(model["reason"])
            else:
                st.info(model["method"])
                x,y=st.columns(2); x.metric("Gol attesi casa (stima)",model["home_lambda"]); y.metric("Gol attesi trasferta (stima)",model["away_lambda"])
                st.dataframe(pd.DataFrame([{"Mercato":k,"Probabilità modello %":v,"Quota equa teorica":round(100/v,2) if v else None} for k,v in model["markets"].items()]),use_container_width=True,hide_index=True)
                st.caption(f"Campione: {home} {model['sample']['home']} gare · {away} {model['sample']['away']} gare. Stima Poisson indicativa, non calibrata e non garanzia di esito.")
elif section=="🧾 Schedina manuale":
    st.info("La schedina multipla sarà collegata ai mercati e alle quote realmente disponibili. In questa prima base non inventiamo quote: inserimento quote e calcolo vincita saranno attivati nel modulo successivo.")
elif section=="🗂️ Archivio":
    st.info("Archivio storico in costruzione. In questa versione non vengono presentati dati storici non verificati.")

st.divider(); st.caption("WINPULSE · Gratuito per tutti · Fonti e copertura dichiarate · Nessuna previsione garantisce una vincita.")

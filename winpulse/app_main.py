from __future__ import annotations
from datetime import datetime, timezone
import json
import streamlit as st
import pandas as pd
from .data_sources import COMPETITIONS, SourceError, fetch_csv, standings_from_results, team_form
from .model import estimate
from .player_data import summarize_player_history, player_market_frame
from .ticket import calculate_ticket
from .team_data import team_match_frame, summarize_team_matches, split_team_matches
from .archive import evaluate_ticket
from .acca import build_auto_candidates, build_suggested_ticket
from advanced_prediction_engine import estimate_match_intelligence, estimate_first_half_intelligence
from elevenfooty_helpers import latest_release, get_player_match_history, get_player_market_rows, get_team_market_rows, DatasetError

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

@st.cache_data(ttl=3600,show_spinner=False)
def load_bundle(competition:str):
    results=fetch_csv(competition,"results"); fixtures=fetch_csv(competition,"fixtures")
    return results,fixtures,standings_from_results(results["data"])

@st.cache_data(ttl=21600,show_spinner=False)
def load_player_bundle(competition:str):
    release=latest_release()
    history=get_player_match_history(competition,release)
    markets=get_player_market_rows(competition,release)
    return release,summarize_player_history(history),player_market_frame(markets),history

@st.cache_data(ttl=21600,show_spinner=False)
def load_team_bundle(competition:str):
    release=latest_release()
    rows=get_team_market_rows(competition,release)
    return release,rows

@st.cache_data(ttl=900,show_spinner=False)
def load_all_competitions():
    bundles=[]
    failures=[]
    for name in COMPETITIONS:
        try:
            result=fetch_csv(name,"results")
            fixtures=fetch_csv(name,"fixtures")
            bundles.append({
                "competition":name,
                "results":result["data"],
                "fixtures":fixtures["data"],
                "table":standings_from_results(result["data"]),
            })
        except SourceError as exc:
            failures.append(f"{name}: {exc}")
    return bundles,failures

st.sidebar.markdown("# ⚽ WINPULSE")
st.sidebar.caption("FOOTBALL INTELLIGENCE · VERSIONE 2")
sections={"🏆 Classifiche":"Classifiche","🌍 Campionati":"Campionati","📊 Statistiche squadre":"Statistiche squadre","👤 Statistiche giocatori":"Statistiche giocatori","🧠 Analisi giocatori":"Analisi giocatori","🎯 Pronostici IA":"Pronostici IA","🧠 Bolla automatica":"Bolla automatica","🧾 Schedina manuale":"Schedina manuale","🗂️ Archivio":"Archivio"}
section=st.sidebar.radio("NAVIGAZIONE",list(sections),label_visibility="collapsed",key="wp_main_navigation")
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
    st.error("Impossibile caricare i dati della competizione selezionata.")
    st.warning(str(exc))
    st.info("La navigazione resta disponibile: riprova più tardi o seleziona un'altra competizione. Non mostriamo dati inventati.")
    st.stop()
except Exception as exc:
    st.error("WINPULSE ha incontrato un errore inatteso durante il caricamento dei dati.")
    st.exception(exc)
    st.info("Invia questo dettaglio tecnico per la correzione. La pagina non verrà lasciata vuota.")
    st.stop()

try:
    if section=="🏆 Classifiche":
        st.markdown("### Classifica calcolata dai risultati conclusi")
        if table.empty: st.warning("Classifica non disponibile: la fonte non contiene risultati conclusi sufficienti.")
        else: st.dataframe(table,use_container_width=True,hide_index=True)
        st.caption("Punti, vittorie, pareggi, sconfitte, gol fatti/subiti e differenza reti sono ricalcolati dai risultati finali presenti nella fonte.")
    elif section=="🌍 Campionati":
        st.markdown("### Partite in programma e risultati")
        if not fframe.empty:
            # Normalizza la data anche se la fonte restituisce stringhe o valori misti.
            view=fframe.copy()
            parsed_dates=pd.to_datetime(view.get("date"),errors="coerce",utc=True)
            view["Data"]=parsed_dates.dt.strftime("%d/%m/%Y").fillna("Data N/D")
            cols=[c for c in ["Data","time","home","away"] if c in view.columns]
            fixture_table=view[cols].rename(columns={"time":"Ora","home":"Casa","away":"Trasferta"}).copy()
            # Le tabelle delle fonti esterne possono contenere tipi misti/NA:
            # convertiamo la sola vista UI in testo per evitare errori Arrow nel browser.
            for column in fixture_table.columns:
                fixture_table[column]=fixture_table[column].astype("string").fillna("")
            st.dataframe(fixture_table,use_container_width=True,hide_index=True)

            # La selezione di una partita apre un dossier costruito solo dai dati pubblicati.
            st.markdown("### Scheda completa della partita")
            fixture_options=[]
            fixture_lookup={}
            for _,fixture in fframe.iterrows():
                home_name=str(fixture.get("home") or "").strip()
                away_name=str(fixture.get("away") or "").strip()
                if not home_name or not away_name:
                    continue
                date_value=fixture.get("date")
                date_label=date_value.strftime("%d/%m/%Y") if pd.notna(date_value) else "Data N/D"
                time_label=str(fixture.get("time") or "").strip()
                label=f"{date_label} {time_label} · {home_name} - {away_name}".strip()
                if label not in fixture_lookup:
                    fixture_options.append(label)
                    fixture_lookup[label]=fixture
            selected_fixture=st.selectbox(
                "Scegli una partita per aprire statistiche e confronto",
                fixture_options,index=None,placeholder="Seleziona una partita…",key="championship_match_detail"
            )
            if selected_fixture:
                fixture=fixture_lookup[selected_fixture]
                home_name=str(fixture.get("home") or "").strip()
                away_name=str(fixture.get("away") or "").strip()
                st.markdown(f"#### {home_name}  —  {away_name}")
                if {"ft_home","ft_away"}.issubset(fixture.index) and pd.notna(fixture.get("ft_home")) and pd.notna(fixture.get("ft_away")):
                    st.markdown(f"## {int(fixture['ft_home'])}  -  {int(fixture['ft_away'])}")
                    st.caption("Risultato finale pubblicato dalla fonte.")
                else:
                    st.info("Partita non ancora conclusa oppure risultato non pubblicato. Nessun punteggio viene stimato in questa scheda.")

                st.markdown("##### Confronto in classifica")
                home_row=table[table["Squadra"]==home_name] if not table.empty else pd.DataFrame()
                away_row=table[table["Squadra"]==away_name] if not table.empty else pd.DataFrame()
                if not home_row.empty and not away_row.empty:
                    home_stats=home_row.iloc[0]; away_stats=away_row.iloc[0]
                    metric_cols=st.columns(2)
                    for col,team_name,stats in [(metric_cols[0],home_name,home_stats),(metric_cols[1],away_name,away_stats)]:
                        with col:
                            st.markdown(f"**{team_name}**")
                            m1,m2,m3=st.columns(3)
                            m1.metric("Posizione",int(stats["Pos"]))
                            m2.metric("Punti",int(stats["Pt"]))
                            m3.metric("Partite",int(stats["PG"]))
                            m4,m5,m6=st.columns(3)
                            m4.metric("Vittorie",int(stats["V"]))
                            m5.metric("Gol fatti",int(stats["GF"]))
                            m6.metric("Gol subiti",int(stats["GS"]))
                else:
                    st.warning("Classifica non disponibile per una o entrambe le squadre.")

                st.markdown("##### Forma recente")
                form_cols=st.columns(2)
                for col,team_name in [(form_cols[0],home_name),(form_cols[1],away_name)]:
                    recent=team_form(rframe,team_name,5)
                    with col:
                        st.markdown(f"**{team_name}**")
                        st.metric("Ultime partite disponibili",recent["matches"])
                        st.markdown(f"Forma (più recente per prima): **{recent['form']}**")
                        if recent["gf"] is not None:
                            st.caption(f"Gol segnati: {recent['gf']} · Gol subiti: {recent['ga']}")

                st.markdown("##### Precedenti diretti")
                if {"home","away","ft_home","ft_away","date"}.issubset(rframe.columns):
                    h2h=rframe[
                        (((rframe["home"]==home_name)&(rframe["away"]==away_name))|
                         ((rframe["home"]==away_name)&(rframe["away"]==home_name))) &
                        rframe["ft_home"].notna() & rframe["ft_away"].notna()
                    ].copy().sort_values("date",ascending=False).head(10)
                    if h2h.empty:
                        st.info("Nessun precedente diretto concluso presente nei dati disponibili.")
                    else:
                        h2h["Data"]=h2h["date"].dt.strftime("%d/%m/%Y")
                        h2h["Risultato"]=h2h["ft_home"].astype(int).astype(str)+" - "+h2h["ft_away"].astype(int).astype(str)
                        st.dataframe(h2h[["Data","home","Risultato","away"]].rename(columns={"home":"Casa","away":"Trasferta"}),use_container_width=True,hide_index=True)
                else:
                    st.info("I dati disponibili non consentono di ricostruire i precedenti diretti.")

                st.markdown("---")
                st.markdown("### 🎯 Analisi probabilistica dei mercati")
                st.caption("Ogni percentuale è una stima statistica basata sullo storico disponibile, non una certezza. I mercati senza campione sufficiente restano non disponibili.")
                home_row_dict=home_row.iloc[0].to_dict() if not home_row.empty else {}
                away_row_dict=away_row.iloc[0].to_dict() if not away_row.empty else {}
                played_for_model=[]
                if {"home","away","ft_home","ft_away","date"}.issubset(rframe.columns):
                    for match in rframe[rframe["ft_home"].notna() & rframe["ft_away"].notna()].to_dict("records"):
                        played_for_model.append({
                            "date":str(match.get("date") or ""),
                            "home":match.get("home"),"away":match.get("away"),
                            "home_goals":match.get("ft_home"),"away_goals":match.get("ft_away"),
                            "ht_home":match.get("ht_home"),"ht_away":match.get("ht_away"),"ht_result":match.get("ht_result"),
                        })
                goal_model=estimate_match_intelligence(home_name,away_name,home_row_dict,away_row_dict,played_for_model)
                if goal_model.get("available"):
                    st.markdown("#### Esito finale e gol")
                    g1,g2,g3=st.columns(3)
                    for col,key,label in [(g1,"1","Vittoria "+home_name),(g2,"X","Pareggio"),(g3,"2","Vittoria "+away_name)]:
                        col.metric(label,f"{goal_model['markets'][key]:.1f}%")
                    dc1,dc2,dc3=st.columns(3)
                    for col,key,label in [(dc1,"1X","1X"),(dc2,"X2","X2"),(dc3,"12","12")]:
                        col.metric(label,f"{goal_model['markets'][key]:.1f}%")
                    goal_rows=[{"Mercato":k,"Probabilità stimata":f"{v:.1f}%","Quota equa teorica":f"{100/v:.2f}" if v>0 else "N/D"} for k,v in goal_model["markets"].items()]
                    st.dataframe(pd.DataFrame(goal_rows),use_container_width=True,hide_index=True)
                    st.caption(f"Gol attesi: {home_name} {goal_model['lambda_home']:.2f} · {away_name} {goal_model['lambda_away']:.2f} · Totale {goal_model['expected_goals']:.2f}. Campione casa/trasferta: {goal_model['home_profile']['recent_count']} / {goal_model['away_profile']['recent_count']} · affidabilità {goal_model['reliability']}.")
                    with st.expander("Perché il modello stima queste probabilità?"):
                        st.write(f"{home_name}: media recente in casa {goal_model['home_profile']['recent_gf'] if goal_model['home_profile']['recent_gf'] is not None else 'N/D'} gol fatti e {goal_model['home_profile']['recent_ga'] if goal_model['home_profile']['recent_ga'] is not None else 'N/D'} subiti.")
                        st.write(f"{away_name}: media recente in trasferta {goal_model['away_profile']['recent_gf'] if goal_model['away_profile']['recent_gf'] is not None else 'N/D'} gol fatti e {goal_model['away_profile']['recent_ga'] if goal_model['away_profile']['recent_ga'] is not None else 'N/D'} subiti.")
                        st.write("Il modello combina rendimento specifico casa/trasferta, medie stagionali e ultime partite ponderate con una distribuzione di Poisson.")
                else:
                    st.warning("Mercati 1X2 e gol non stimati: "+str(goal_model.get("reason") or "dati insufficienti"))

                st.markdown("#### ⏱️ Analisi primo tempo")
                st.caption("Il primo tempo viene modellato separatamente dalla partita intera e soltanto se la fonte pubblica risultati all'intervallo verificabili.")
                first_half_model=estimate_first_half_intelligence(home_name,away_name,played_for_model)
                if first_half_model.get("available"):
                    fh1,fh2,fh3=st.columns(3)
                    fh1.metric(f"{home_name} · gol attesi 1T",first_half_model["lambda_home"])
                    fh2.metric(f"{away_name} · gol attesi 1T",first_half_model["lambda_away"])
                    fh3.metric("Totale gol attesi 1T",first_half_model["expected_goals"])
                    fh_rows=[{"Mercato":k,"Probabilità stimata":f"{v:.1f}%","Quota equa teorica":f"{100/v:.2f}" if v>0 else "N/D"} for k,v in first_half_model["markets"].items()]
                    st.dataframe(pd.DataFrame(fh_rows),use_container_width=True,hide_index=True)
                    av=first_half_model["averages"]; sm=first_half_model["sample"]
                    st.caption(f"Medie HT: {home_name} casa {av['home_scored']:.2f} fatti / {av['home_conceded']:.2f} subiti; {away_name} trasferta {av['away_scored']:.2f} fatti / {av['away_conceded']:.2f} subiti. Campione: {sm['home']} / {sm['away']}.")
                    st.caption(first_half_model["method"]+" Stime indicative, non garanzie.")
                else:
                    st.info(first_half_model.get("reason","Risultati del primo tempo non pubblicati dalla fonte: mercati 1T non stimabili."))

                st.markdown("#### Corner, tiri, tiri in porta e cartellini")
                try:
                    with st.spinner("Analisi statistiche avanzate della partita…"):
                        market_release,market_rows=load_team_bundle(competition)
                    from .match_markets import analyze_match_team_markets
                    advanced_markets=analyze_match_team_markets(home_name,away_name,market_rows)
                    if not market_release.get("fresh"):
                        st.warning(f"Dataset statistiche avanzate non recente: {market_release.get('tag')} · {market_release.get('age_days')} giorni.")
                    market_groups=advanced_markets["availability"]
                    available_groups=[name for name,info in market_groups.items() if info.get("available")]
                    if available_groups:
                        selected_market_group=st.selectbox("Sezione statistica",available_groups,key="match_market_group")
                        group_info=market_groups[selected_market_group]
                        x1,x2,x3,x4=st.columns(4)
                        x1.metric(f"{home_name} · media a favore",group_info["home_for_avg"])
                        x2.metric(f"{home_name} · attesa",group_info["expected_home"])
                        x3.metric(f"{away_name} · media a favore",group_info["away_for_avg"])
                        x4.metric(f"{away_name} · attesa",group_info["expected_away"])
                        st.caption(f"Totale partita atteso: {group_info['expected_total']:.2f} · medie concesse: {home_name} {group_info['home_conceded_avg']:.2f}, {away_name} {group_info['away_conceded_avg']:.2f}.")
                        filtered=[item for item in advanced_markets["markets"] if selected_market_group in item["Mercato"]]
                        if filtered:
                            st.dataframe(pd.DataFrame([{
                                "Mercato":item["Mercato"],"Media prevista":item["Previsione"],
                                "Probabilità stimata":f"{item['Probabilità %']:.1f}%",
                                "Campione":item["Campione"],
                            } for item in filtered]),use_container_width=True,hide_index=True)
                            with st.expander("Spiegazione del calcolo"):
                                for item in filtered:
                                    st.markdown(f"**{item['Mercato']} · {item['Probabilità %']:.1f}%**")
                                    st.write(item["Motivazione"])
                        st.caption("Le medie distinguono rendimento della squadra nella propria sede e statistica concessa dall'avversaria. Le percentuali derivano da un modello di Poisson e non da quote bookmaker.")
                    else:
                        st.info("Corner, tiri e cartellini non sono disponibili con un campione verificabile sufficiente per questa partita. Non vengono inventati.")
                        for name,info in market_groups.items():
                            st.caption(f"{name}: {info.get('reason','Dati non pubblicati')}")
                except DatasetError as data_error:
                    st.warning(f"Statistiche avanzate non disponibili: {data_error}")
                except Exception as data_error:
                    st.warning(f"Non è stato possibile completare l'analisi dei mercati avanzati ({type(data_error).__name__}).")
                st.markdown("#### 👤 Mercati individuali dei giocatori")
                st.caption("Marcatori, assist, tiri, tiri in porta, ammonizioni, falli e passaggi chiave: vengono mostrati soltanto per i calciatori con almeno 5 partite e statistiche individuali pubblicate. Le percentuali sono frequenze empiriche smussate, non probabilità calibrate.")
                try:
                    with st.spinner("Lettura statistiche individuali dei calciatori…"):
                        player_release,player_summary,player_market_data,player_rows=load_player_bundle(competition)
                    match_players=player_summary[player_summary["Squadra"].isin([home_name,away_name])].copy() if not player_summary.empty else pd.DataFrame()
                    if match_players.empty:
                        st.info("La fonte non pubblica dati individuali utilizzabili per i calciatori di queste due squadre.")
                    else:
                        pteams=st.tabs([home_name,away_name])
                        for ptab,pteam in zip(pteams,[home_name,away_name]):
                            with ptab:
                                squad=match_players[match_players["Squadra"]==pteam].copy()
                                if squad.empty:
                                    st.info("Nessun giocatore presente nell'archivio per questa squadra.")
                                    continue
                                player_columns=["Giocatore","Ruolo","Numero maglia","Presenze","Titolare","Subentrato","Panchina non entrato","Minuti","Minuti medi","Gol","Gol/90","Assist","Assist/90","Tiri","Tiri in porta","Ammonizioni","Espulsioni","Falli commessi","Falli subiti","Passaggi chiave","Parate","Fuorigioco","Gol subiti","Tiri affrontati","Contrasti","Intercetti","Respinte","Tiri respinti","Passaggi tentati","Passaggi completati","Duelli vinti","Duelli aerei vinti","Cross","Dribbling riusciti","Palle perse","Palle recuperate","Rigori segnati","Rigori sbagliati","Rigori parati"]
                                visible_player_columns=[column for column in player_columns if column in squad.columns]
                                st.dataframe(squad[visible_player_columns].rename(columns={"Giocatore":"Calciatore"}),use_container_width=True,hide_index=True)
                                props=player_market_data[player_market_data["Squadra"]==pteam].copy() if not player_market_data.empty else pd.DataFrame()
                                if props.empty:
                                    st.info("Statistiche individuali insufficienti per produrre mercati giocatore.")
                                else:
                                    props=props.sort_values(["Mercato","Probabilità empirica %"],ascending=[True,False])
                                    st.dataframe(props[["Giocatore","Mercato","Linea","Media ultime partite","Probabilità empirica %","Campione","Minuti medi"]].rename(columns={"Giocatore":"Calciatore","Linea":"Soglia","Media ultime partite":"Media","Probabilità empirica %":"Frequenza stimata %","Campione":"Gare analizzate"}),use_container_width=True,hide_index=True)
                                    st.caption("Esempio: Gol Over 0.5 indica che il giocatore ha segnato almeno una rete nella partita. La frequenza deriva dalle sue ultime gare con dato disponibile; non considera automaticamente titolarità futura, avversario specifico o formazione ufficiale.")
                        if not player_release.get("fresh"):
                            st.warning(f"Archivio giocatori non recente: {player_release.get('tag')} · {player_release.get('age_days')} giorni.")
                        else:
                            st.caption(f"Archivio giocatori 11footy: {player_release.get('tag')} · stagione {player_release.get('season','pubblicata')}.")
                except DatasetError as player_error:
                    st.warning(f"Mercati giocatori non disponibili: {player_error}")
                except Exception as player_error:
                    st.warning(f"Non è stato possibile leggere i mercati individuali ({type(player_error).__name__}).")

        if not rframe.empty:
            done=rframe[rframe.get("played",pd.Series(False,index=rframe.index)).fillna(False)].copy()
            st.markdown("#### Ultimi risultati")
            if not done.empty:
                done["Data"]=done["date"].dt.strftime("%d/%m/%Y"); done["Risultato"]=done["ft_home"].astype(int).astype(str)+" - "+done["ft_away"].astype(int).astype(str)
                st.dataframe(done[["Data","home","Risultato","away"]].rename(columns={"home":"Casa","away":"Trasferta"}),use_container_width=True,hide_index=True)
    elif section=="📊 Statistiche squadre":
        if table.empty:
            st.warning("Statistiche squadra non disponibili.")
        else:
            team=st.selectbox("Seleziona squadra",table["Squadra"].tolist())
            row=table[table["Squadra"]==team].iloc[0]
            form=team_form(rframe,team)
            a,b,c,d=st.columns(4)
            a.metric("Posizione",int(row["Pos"])); b.metric("Punti",int(row["Pt"]))
            c.metric("Gol fatti",int(row["GF"])); d.metric("Gol subiti",int(row["GS"]))
            st.markdown(f"**Forma ultime {form['matches']} partite:** {form['form']}")
            st.caption(f"Gol segnati nelle gare recenti: {form['gf'] if form['gf'] is not None else 'N/D'} · Gol subiti: {form['ga'] if form['ga'] is not None else 'N/D'}")

            st.markdown("#### Rendimento casa / trasferta · risultati ufficiali")
            home_rows=rframe[(rframe["home"]==team) & rframe["ft_home"].notna() & rframe["ft_away"].notna()] if {"home","ft_home","ft_away"}.issubset(rframe.columns) else pd.DataFrame()
            away_rows=rframe[(rframe["away"]==team) & rframe["ft_home"].notna() & rframe["ft_away"].notna()] if {"away","ft_home","ft_away"}.issubset(rframe.columns) else pd.DataFrame()
            h1,h2,h3=st.columns(3)
            h1.metric("Gol fatti in casa",int(home_rows["ft_home"].sum()) if not home_rows.empty else "N/D")
            h2.metric("Gol subiti in casa",int(home_rows["ft_away"].sum()) if not home_rows.empty else "N/D")
            h3.metric("Partite in casa",len(home_rows))
            a1,a2,a3=st.columns(3)
            a1.metric("Gol fatti in trasferta",int(away_rows["ft_away"].sum()) if not away_rows.empty else "N/D")
            a2.metric("Gol subiti in trasferta",int(away_rows["ft_home"].sum()) if not away_rows.empty else "N/D")
            a3.metric("Partite in trasferta",len(away_rows))
            st.dataframe(table[table["Squadra"]==team],use_container_width=True,hide_index=True)

            st.markdown("#### Statistiche avanzate · dataset 11footy")
            try:
                with st.spinner("Lettura statistiche avanzate della squadra…"):
                    team_release,team_rows=load_team_bundle(competition)
                if not team_release.get("fresh"):
                    st.warning(f"Dataset 11footy non aggiornato: release {team_release.get('tag')} · età {team_release.get('age_days')} giorni.")
                else:
                    st.caption(f"Dataset 11footy · release {team_release.get('tag')} · aggiornato {team_release.get('published_at')}.")
                advanced=team_match_frame(team_rows,team)
                if advanced.empty:
                    st.info("Nessuna statistica avanzata pubblicata per questa squadra e stagione.")
                else:
                    overall=summarize_team_matches(advanced)
                    st.caption(f"Partite nel dataset avanzato: {overall['matches']}. I valori medi usano solo le partite in cui la singola statistica è stata pubblicata.")
                    metrics=[
                        ("Corner a partita",overall.get("corners_for")),
                        ("Corner concessi a partita",overall.get("corners_against")),
                        ("Gol a partita",overall.get("goals_for")),
                        ("Gol subiti a partita",overall.get("goals_against")),
                    ]
                    metric_cols=st.columns(4)
                    for col,(label,value) in zip(metric_cols,metrics):
                        col.metric(label,"N/D" if value is None else value)
                    st.markdown("##### Confronto casa / trasferta")
                    split=split_team_matches(advanced)
                    for venue in ("Casa","Trasferta"):
                        stats=split.get(venue,{})
                        with st.expander(f"{venue} · {stats.get('matches',0)} partite",expanded=(venue=="Casa")):
                            x1,x2,x3,x4=st.columns(4)
                            x1.metric("Corner fatti medi","N/D" if stats.get("corners_for") is None else stats["corners_for"])
                            x2.metric("Corner concessi medi","N/D" if stats.get("corners_against") is None else stats["corners_against"])
                            x3.metric("Gol fatti medi","N/D" if stats.get("goals_for") is None else stats["goals_for"])
                            x4.metric("Gol subiti medi","N/D" if stats.get("goals_against") is None else stats["goals_against"])
                            st.caption(f"Vittorie: {stats.get('wins','N/D')} · Pareggi: {stats.get('draws','N/D')} · Sconfitte: {stats.get('losses','N/D')}")
                    st.markdown("##### Ultime partite nel dataset avanzato")
                    history=advanced.copy()
                    history["Data"]=history["Data"].dt.strftime("%d/%m/%Y")
                    visible=[col for col in ["Data","Sede","Avversaria","Gol fatti","Gol subiti","Esito","Corner fatti","Corner concessi"] if col in history.columns]
                    st.dataframe(history[visible].head(10),use_container_width=True,hide_index=True)
                    st.caption("Fonte: 11footy Dataset · CC BY-NC 4.0 · uso non commerciale e attribuzione. Le statistiche corner sono mostrate solo quando pubblicate.")
            except DatasetError as exc:
                st.warning(f"Statistiche avanzate non disponibili: {exc}")
                st.caption("Restano visibili le statistiche ricavate dai risultati pubblici; non vengono inseriti valori sostitutivi.")
    elif section in ("👤 Statistiche giocatori","🧠 Analisi giocatori"):
        st.markdown("### Dati individuali verificati · stagione più recente pubblicata")
        try:
            with st.spinner("Lettura archivio giocatori e statistiche individuali…"):
                release,players,player_markets,player_history_rows=load_player_bundle(competition)
            age=float(release.get("age_days",0))
            if not release.get("fresh"):
                st.warning(f"Archivio non aggiornato: release {release.get('tag')} pubblicata {age:.1f} giorni fa. I dati sono mostrati con la loro data reale, non come aggiornati.")
            else:
                st.success(f"Archivio verificato · release {release.get('tag')} · pubblicata {age:.1f} giorni fa.")
            st.caption("Fonte: 11footy Dataset · licenza CC BY-NC 4.0 · uso non commerciale e attribuzione. La stagione mostrata è quella effettivamente presente nell'archivio.")
            if players.empty:
                st.warning("La fonte non contiene presenze individuali utilizzabili per questa competizione e stagione.")
            else:
                teams=sorted(players["Squadra"].dropna().astype(str).unique().tolist())
                selected_team=st.selectbox("Seleziona squadra",teams,key="player_team")
                team_players=players[players["Squadra"]==selected_team].copy()
                st.markdown(f"#### {selected_team} · {len(team_players)} giocatori rilevati nelle formazioni")
                st.dataframe(team_players.drop(columns=["ID fonte"],errors="ignore"),use_container_width=True,hide_index=True)
                st.caption("I totali sono aggregati dalle righe partita della fonte. Le celle prive di dato restano vuote.")

                st.markdown("#### Scheda individuale del calciatore")
                player_labels=[]
                player_lookup={}
                for _,player_row in team_players.iterrows():
                    player_label=f"{player_row['Giocatore']} · ID {player_row['ID fonte']}"
                    player_labels.append(player_label)
                    player_lookup[player_label]=player_row
                selected_player=st.selectbox(
                    "Seleziona un calciatore",
                    player_labels,index=None,placeholder="Scegli un giocatore per vedere il dettaglio…",
                    key="player_profile_selection"
                )
                if selected_player:
                    profile=player_lookup[selected_player]
                    role_value=profile.get("Ruolo")
                    shirt_value=profile.get("Numero maglia")
                    role_label=str(role_value) if pd.notna(role_value) else "Ruolo N/D"
                    shirt_label=f" · Maglia {int(shirt_value)}" if pd.notna(shirt_value) else ""
                    st.markdown(f"##### {profile['Giocatore']} · {selected_team} · {role_label}{shirt_label}")
                    metric_fields=[
                        ("Presenze","Presenze"),("Titolare","Titolare"),("Subentrato","Subentrato"),("Minuti","Minuti"),
                        ("Minuti medi","Minuti medi"),("Gol","Gol"),("Gol ogni 90'","Gol/90"),("Assist","Assist"),
                        ("Assist ogni 90'","Assist/90"),("Tiri","Tiri"),("Tiri in porta","Tiri in porta"),
                        ("Ammonizioni","Ammonizioni"),("Espulsioni","Espulsioni"),("Falli commessi","Falli commessi"),
                        ("Falli subiti","Falli subiti"),("Passaggi chiave","Passaggi chiave"),
                        ("Parate","Parate"),("Gol subiti","Gol subiti"),("Tiri affrontati","Tiri affrontati"),
                        ("Contrasti","Contrasti"),("Intercetti","Intercetti"),("Respinte","Respinte"),("Tiri respinti","Tiri respinti"),
                    ]
                    for offset in range(0,len(metric_fields),4):
                        profile_cols=st.columns(4)
                        for col,(label,field) in zip(profile_cols,metric_fields[offset:offset+4]):
                            value=profile.get(field)
                            col.metric(label,"N/D" if pd.isna(value) else (int(value) if float(value).is_integer() else value))
                    pid=str(profile["ID fonte"])
                    appearances=[row for row in player_history_rows if str(row.get("player_id"))==pid and str(row.get("team") or "")==selected_team]
                    history_frame=pd.DataFrame(appearances)
                    if history_frame.empty:
                        st.info("La fonte non ha pubblicato il dettaglio partita per questo calciatore.")
                    else:
                        if "local_date" in history_frame:
                            history_frame=history_frame.sort_values("local_date",ascending=False,na_position="last").head(10)
                        detail_columns={
                            "local_date":"Data","position_group":"Ruolo","shirt_number":"Maglia",
                            "started":"Titolare","on_bench":"In panchina","appeared":"Presenza",
                            "minutes_played":"Minuti","goals":"Gol","assists":"Assist",
                            "shots":"Tiri","shots_on_target":"Tiri in porta","yellow_cards":"Ammonizioni","red_cards":"Espulsioni",
                            "fouls_committed":"Falli commessi","fouls_suffered":"Falli subiti","key_passes":"Passaggi chiave",
                            "saves":"Parate","goals_conceded":"Gol subiti","shots_faced":"Tiri affrontati",
                            "tackles":"Contrasti","interceptions":"Intercetti","clearances":"Respinte","blocked_shots":"Tiri respinti","offsides":"Fuorigioco"
                        }
                        visible=[field for field in detail_columns if field in history_frame.columns]
                        detail=history_frame[visible].rename(columns={field:detail_columns[field] for field in visible})
                        st.markdown("**Ultime 10 righe di formazione / partita disponibili**")
                        st.dataframe(detail,use_container_width=True,hide_index=True)
                        st.caption("Dettaglio basato sulle presenze registrate nella fonte. Le statistiche non pubblicate restano vuote.")
                if section=="🧠 Analisi giocatori":
                    st.markdown("#### Mercati individuali · campione minimo 5 partite")
                    if player_markets.empty:
                        st.info("Nessuna stima individuale disponibile: la fonte non fornisce ancora almeno 5 osservazioni valide per i mercati supportati.")
                    else:
                        team_markets=player_markets[player_markets["Squadra"]==selected_team].copy()
                        if team_markets.empty:
                            st.info("Nessun mercato individuale con campione sufficiente per questa squadra.")
                        else:
                            market_names=sorted(team_markets["Mercato"].dropna().unique().tolist())
                            selected_market=st.selectbox("Mercato giocatore",market_names,key="player_market")
                            shown=team_markets[team_markets["Mercato"]==selected_market].sort_values("Probabilità empirica %",ascending=False)
                            st.dataframe(shown,use_container_width=True,hide_index=True)
                            st.caption("Probabilità empirica smussata sulle ultime partite disponibili; non è una previsione calibrata né una quota bookmaker.")
        except DatasetError as exc:
            st.error(f"Statistiche giocatori non disponibili: {exc}")
            st.info("Non vengono sostituiti con rose o statistiche inventate. Riprova quando la fonte pubblica una release accessibile.")
    elif section=="🎯 Pronostici IA":
        st.markdown("### Motore statistico WINPULSE · analisi incrociata")
        st.caption("Il motore incrocia rendimento casa/trasferta, medie stagionali e forma recente ponderata. Usa esclusivamente risultati conclusi presenti nella fonte selezionata.")
        if table.empty:
            st.warning("Pronostici sospesi: classifica non disponibile.")
        else:
            names=table["Squadra"].tolist()
            c_home,c_away=st.columns(2)
            home=c_home.selectbox("Squadra casa",names,key="model_home")
            away=c_away.selectbox("Squadra trasferta",[x for x in names if x!=home],key="model_away")
            if st.button("Analizza partita",type="primary",use_container_width=True):
                standings_lookup={str(row["Squadra"]):row.to_dict() for _,row in table.iterrows()}
                played=[]
                for row in rframe.to_dict("records"):
                    if pd.isna(row.get("ft_home")) or pd.isna(row.get("ft_away")):
                        continue
                    played.append({
                        "date":row.get("date"),
                        "home":row.get("home"),
                        "away":row.get("away"),
                        "home_goals":row.get("ft_home"),
                        "away_goals":row.get("ft_away"),
                    })
                analysis=estimate_match_intelligence(
                    home,away,standings_lookup.get(home,{}),standings_lookup.get(away,{}),played
                )
                st.session_state["wp_match_intelligence"]={
                    "home":home,"away":away,"analysis":analysis
                }
            saved=st.session_state.get("wp_match_intelligence")
            if saved and saved.get("home")==home and saved.get("away")==away:
                analysis=saved["analysis"]
                hp=analysis.get("home_profile",{})
                ap=analysis.get("away_profile",{})
                st.markdown(f"#### {home} — {away}")
                p1,p2=st.columns(2)
                with p1:
                    st.markdown(f"**{home} · rendimento in casa**")
                    st.metric("Partite casa nel campione",hp.get("recent_count",0))
                    st.metric("Media gol fatti (campione)", "N/D" if hp.get("recent_gf") is None else round(hp["recent_gf"],2))
                    st.metric("Media gol subiti (campione)", "N/D" if hp.get("recent_ga") is None else round(hp["recent_ga"],2))
                with p2:
                    st.markdown(f"**{away} · rendimento in trasferta**")
                    st.metric("Partite trasferta nel campione",ap.get("recent_count",0))
                    st.metric("Media gol fatti (campione)", "N/D" if ap.get("recent_gf") is None else round(ap["recent_gf"],2))
                    st.metric("Media gol subiti (campione)", "N/D" if ap.get("recent_ga") is None else round(ap["recent_ga"],2))
                if not analysis.get("available"):
                    st.warning(analysis.get("reason","Dati insufficienti per elaborare una stima."))
                    st.info("Le percentuali vengono mostrate soltanto quando sono disponibili almeno 5 partite concluse in casa per la squadra ospitante e 5 in trasferta per quella ospite.")
                else:
                    st.success(f"Stima elaborata · affidabilità del campione: {analysis['reliability']} · {analysis['sample_matches']} gare per ciascun profilo.")
                    g1,g2,g3=st.columns(3)
                    g1.metric("Gol attesi casa",analysis["lambda_home"])
                    g2.metric("Gol attesi trasferta",analysis["lambda_away"])
                    g3.metric("Totale gol attesi",analysis["expected_goals"])
                    st.markdown("##### Probabilità dei mercati · modello WINPULSE")
                    market_frame=pd.DataFrame([
                        {"Mercato":market,"Probabilità modello %":probability,
                         "Quota equa teorica":round(100/probability,2) if probability>0 else None}
                        for market,probability in analysis["markets"].items()
                    ])
                    st.dataframe(market_frame,use_container_width=True,hide_index=True)
                    st.markdown("##### Confronto con una quota bookmaker")
                    st.caption("Inserisci manualmente una quota reale che stai visualizzando. Non vengono interrogati bookmaker né inventate quote.")
                    market_choice=st.selectbox("Mercato da confrontare",list(analysis["markets"]),key="wp_value_market")
                    odds_text=st.text_input("Quota effettivamente offerta",placeholder="Es. 1,85",key="wp_value_odds")
                    if odds_text.strip():
                        try:
                            offered=float(odds_text.replace(",","."))
                            if offered<=1 or offered>1000:
                                raise ValueError
                            model_probability=float(analysis["markets"][market_choice])/100
                            implied=1/offered
                            expected=(model_probability*offered-1)*100
                            v1,v2,v3=st.columns(3)
                            v1.metric("Quota equa modello",round(1/model_probability,2) if model_probability>0 else "N/D")
                            v2.metric("Probabilità implicita quota",f"{implied*100:.1f}%")
                            v3.metric("Valore atteso teorico",f"{expected:+.1f}%")
                            st.caption("Il valore atteso è un confronto matematico fra probabilità del modello e quota inserita, non una garanzia. Non corregge il margine del bookmaker perché viene inserita una sola quota.")
                        except ValueError:
                            st.error("Inserisci una quota numerica valida, maggiore di 1 e non superiore a 1000.")
                    st.markdown("##### Controlli e dati non disponibili")
                    for limitation in analysis.get("limitations",[]):
                        st.write(f"• {limitation}")
                    st.warning("Infortuni, squalifiche e formazioni ufficiali non vengono inventati: se non sono presenti in una fonte verificabile, restano esclusi dal calcolo.")
                    st.caption(f"Metodo: {analysis['method']} Campione verificato: {home} {hp['recent_count']} gare in casa · {away} {ap['recent_count']} gare in trasferta.")
            else:
                st.info("Seleziona le due squadre e premi «Analizza partita» per calcolare il confronto.")
    elif section=="🧠 Bolla automatica":
        st.markdown("### Bolla statistica multi-campionato")
        st.caption("WINPULSE passa in rassegna gli eventi pubblicati per tutti i campionati e le coppe supportati. I suggerimenti sono ordinati per probabilità del modello, non per quota.")
        threshold=st.slider("Probabilità minima del suggerimento (%)",min_value=55,max_value=90,value=65,step=1)
        today_only=st.checkbox("Mostra soltanto gli eventi di oggi",value=True)
        with st.spinner("Analisi di calendari, risultati e rendimento casa/trasferta di tutte le competizioni…"):
            all_bundles,source_failures=load_all_competitions()
            scan=build_auto_candidates(all_bundles,min_probability=float(threshold))
        try:
            from zoneinfo import ZoneInfo
            local_now=datetime.now(ZoneInfo("Europe/Rome"))
        except Exception:
            local_now=datetime.now().astimezone()
        today=local_now.date().isoformat()
        candidates=scan["candidates"]
        def is_future_event(item):
            event_date=str(item.get("Data") or "")
            if not event_date:
                return False
            if event_date > today:
                return True
            if event_date < today:
                return False
            event_time=str(item.get("Ora") or "").strip()
            if not event_time or event_time.lower() in {"nan","none","n/d"}:
                return True
            try:
                kickoff=datetime.strptime(event_time[:5],"%H:%M").time()
                return kickoff >= local_now.time().replace(second=0,microsecond=0,tzinfo=None)
            except ValueError:
                return True
        candidates=[row for row in candidates if is_future_event(row)]
        if today_only:
            candidates=[row for row in candidates if row.get("Data")==today]
        a,b,c=st.columns(3)
        a.metric("Competizioni lette",len(all_bundles))
        b.metric("Partite esaminate",scan["examined"])
        c.metric("Eventi con campione idoneo",len(scan["candidates"]))
        if source_failures:
            with st.expander("Fonti non raggiungibili"):
                for message in source_failures: st.write("• "+message)
        if scan["errors"]:
            with st.expander("Competizioni senza archivio"):
                for message in scan["errors"]: st.write("• "+message)
        st.caption(f"Il modello ha escluso {scan['unavailable']} partite per campione insufficiente o statistiche mancanti. Soglia minima impostata: {threshold}%.")
        if not candidates:
            st.warning("Nessun evento soddisfa i requisiti statistici per il filtro scelto. Non verranno inventati pronostici. Prova a disattivare «soltanto oggi» o ad abbassare la soglia.")
        else:
            display=pd.DataFrame([{
                "Competizione":x["Competizione"],"Data":x["Data"],"Ora":x["Ora"],
                "Partita":x["Partita"],"Mercato suggerito":x["Mercato"],
                "Probabilità modello %":x["Probabilità modello %"],
                "Quota equa teorica":x["Quota equa teorica"],
                "Campione casa":x["Campione casa"],"Campione trasferta":x["Campione trasferta"],
                "Affidabilità":x["Affidabilità campione"],
            } for x in candidates])
            st.dataframe(display,use_container_width=True,hide_index=True)
            st.markdown("#### Perché WINPULSE suggerisce questi mercati")
            lookup={x["Evento"]+" · "+x["Competizione"]:x for x in candidates}
            for label,item in lookup.items():
                with st.expander(f"{item['Competizione']} · {item['Partita']} · {item['Mercato']} · {item['Probabilità modello %']}%"):
                    st.write(item["Spiegazione"])
                    st.caption(f"Metodo: {item['Metodo']} · Affidabilità campione: {item['Affidabilità campione']}.")
                    if item["Limiti"]:
                        st.write("Limiti:")
                        for limitation in item["Limiti"]: st.write("• "+limitation)
            st.markdown("#### Bolla pronta generata automaticamente")
            st.caption("WINPULSE sceglie in automatico gli eventi migliori fra quelli idonei, evitando di ripetere la stessa partita. Non devi selezionare eventi né inserire statistiche o quote.")
            ticket=build_suggested_ticket(candidates,max_events=3,stake=10.0)
            if len(ticket["legs"]) < 2:
                st.warning("Per costruire una multipla servono almeno due eventi distinti con dati sufficienti. WINPULSE mostra comunque tutti i suggerimenti singoli disponibili, senza forzare una bolla.")
            if ticket["legs"]:
                st.dataframe(pd.DataFrame([{
                    "Competizione":leg["Competizione"],"Partita":leg["Partita"],
                    "Mercato suggerito":leg["Mercato"],
                    "Probabilità modello %":leg["Probabilità modello %"],
                    "Quota equa teorica":leg["Quota equa"],
                    "Affidabilità":leg["Affidabilità campione"],
                } for leg in ticket["legs"]]),use_container_width=True,hide_index=True)
                if len(ticket["legs"]) >= 2:
                    x1,x2,x3=st.columns(3)
                    x1.metric("Quota equa complessiva",f"{ticket['total_odds']:.2f}")
                    x2.metric("Probabilità combinata teorica",f"{ticket['combined_probability']:.2f}%")
                    x3.metric("Ritorno teorico su 10 €",f"€ {ticket['gross_return']:.2f}")
                    st.markdown("##### Motivazione della bolla")
                    for leg in ticket["legs"]:
                        with st.expander(f"{leg['Partita']} · {leg['Mercato']} · {leg['Probabilità modello %']}%"):
                            st.write(leg["Spiegazione"])
                            st.caption(f"Campione casa: {leg['Campione casa']} · Campione trasferta: {leg['Campione trasferta']} · Affidabilità: {leg['Affidabilità campione']}")
                    st.warning("Le quote mostrate sono quote eque teoriche ricavate dal modello, NON quote offerte dai bookmaker. Il ritorno è solo matematico e non una vincita attesa certa. La probabilità combinata assume indipendenza fra gli eventi e può sovrastimare o sottostimare il rischio reale.")
            st.caption("Le formazioni non sono necessarie per l'analisi statistica. Puoi controllarle autonomamente online prima di decidere, ma l'app non ti chiederà di inserirle.")

    elif section=="🧾 Schedina manuale":
        st.markdown("### Costruisci la tua schedina multipla")
        st.caption("Seleziona almeno due partite e inserisci le quote effettivamente offerte dal bookmaker. WINPULSE non inventa né simula quote.")
        if fframe.empty:
            st.warning("Nessuna partita in programma disponibile per questa competizione.")
        else:
            fixtures_view=fframe.copy()
            fixture_labels=[]
            fixture_lookup={}
            for _,fixture in fixtures_view.iterrows():
                home=str(fixture.get("home") or "").strip(); away=str(fixture.get("away") or "").strip()
                date_value=fixture.get("date")
                date_label=date_value.strftime("%d/%m/%Y") if pd.notna(date_value) else "Data N/D"
                time_label=str(fixture.get("time") or "").strip()
                label=f"{date_label} {time_label} · {home} - {away}".strip()
                if home and away and label not in fixture_lookup:
                    fixture_labels.append(label); fixture_lookup[label]=fixture.to_dict()
            if not fixture_labels:
                st.warning("La fonte non ha fornito partite selezionabili.")
            else:
                if "wp_ticket_count" not in st.session_state:
                    st.session_state.wp_ticket_count=2
                count=int(st.session_state.wp_ticket_count)
                st.caption(f"Eventi nella schedina: {count} · massimo 10")
                market_options=["Esito finale 1X2","Doppia chance","Totale gol 1.5","Totale gol 2.5","Entrambe le squadre segnano"]
                market_selections={
                    "Esito finale 1X2":["1","X","2"],
                    "Doppia chance":["1X","X2","12"],
                    "Totale gol 1.5":["Over 1.5","Under 1.5"],
                    "Totale gol 2.5":["Over 2.5","Under 2.5"],
                    "Entrambe le squadre segnano":["Goal","No Goal"],
                }
                ticket_legs=[]
                for idx in range(count):
                    with st.container(border=True):
                        st.markdown(f"**Evento {idx+1}**")
                        event=st.selectbox("Partita",fixture_labels,index=None,placeholder="Seleziona una partita…",key=f"wp_ticket_event_{idx}")
                        market=st.selectbox("Mercato",market_options,index=None,placeholder="Seleziona un mercato…",key=f"wp_ticket_market_{idx}")
                        selection=None
                        if market:
                            selection=st.selectbox("Esito",market_selections[market],index=None,placeholder="Seleziona l'esito…",key=f"wp_ticket_selection_{idx}")
                        odds=st.text_input("Quota bookmaker",placeholder="Es. 1,85 · inserisci la quota reale",key=f"wp_ticket_odds_{idx}")
                        fixture_data=fixture_lookup.get(event,{}) if event else {}
                        fixture_date=pd.to_datetime(fixture_data.get("date"),errors="coerce",utc=True)
                        fixture_date=fixture_date.strftime("%Y-%m-%d") if pd.notna(fixture_date) else ""
                        ticket_legs.append({
                            "event":event,"market":market,"selection":selection,"odds":odds,
                            "home":str(fixture_data.get("home") or ""),
                            "away":str(fixture_data.get("away") or ""),
                            "fixture_date":fixture_date,
                        })
                left,right=st.columns(2)
                if left.button("＋ Aggiungi evento",disabled=count>=10,use_container_width=True):
                    st.session_state.wp_ticket_count=min(10,count+1); st.rerun()
                if right.button("− Rimuovi ultimo",disabled=count<=2,use_container_width=True):
                    st.session_state.wp_ticket_count=max(2,count-1); st.rerun()
                stake_text=st.text_input("Importo puntata (€)","10",key="wp_ticket_stake")
                if st.button("Calcola quota e vincita potenziale",type="primary",use_container_width=True):
                    try:
                        result=calculate_ticket(ticket_legs,stake_text)
                        st.session_state.wp_ticket_result=result
                    except ValueError as exc:
                        st.error(str(exc))
                result=st.session_state.get("wp_ticket_result")
                if result:
                    st.markdown("#### Riepilogo schedina")
                    if st.button("Salva schedina nell'archivio",type="secondary",use_container_width=True):
                        saved=dict(result)
                        saved["competition"]=competition
                        saved["created_at"]=datetime.now(timezone.utc).isoformat()
                        st.session_state.setdefault("wp_ticket_archive",[]).append(saved)
                        st.success("Schedina salvata nell'archivio della sessione. Puoi esportarla in JSON per conservarla.")
                    a,b,c=st.columns(3)
                    a.metric("Quota totale",f"{result['total_odds']:.2f}")
                    b.metric("Vincita lorda potenziale",f"€ {result['gross_return']:.2f}")
                    c.metric("Profitto netto potenziale",f"€ {result['net_profit']:.2f}")
                    st.caption(f"Puntata: € {result['stake']:.2f} · Eventi: {result['events']}. Importi teorici, subordinati alla correttezza delle quote inserite e all'esito di tutti gli eventi.")
                    st.dataframe(pd.DataFrame([{"Evento":x["event"],"Mercato":x["market"],"Esito":x["selection"],"Quota":x["odds"]} for x in result["legs"]]),use_container_width=True,hide_index=True)
                    st.warning("Una multipla perde se anche una sola selezione è errata. Gioca responsabilmente: nessun calcolo garantisce una vincita.")
    elif section=="🗂️ Archivio":
        st.markdown("### Archivio schedine e verifica degli esiti")
        st.caption("Le schedine sono conservate nella sessione corrente. Esporta il file JSON per conservarle e ricaricarle in seguito; gli esiti vengono verificati solo contro risultati finali presenti nella fonte pubblica.")
        archive=st.session_state.setdefault("wp_ticket_archive",[])
        archive_results=rframe
        if any(ticket.get("competition")=="Multi-campionato" for ticket in archive):
            bundles_for_archive,_=load_all_competitions()
            archive_frames=[]
            for bundle in bundles_for_archive:
                frame=bundle["results"].copy()
                if not frame.empty:
                    frame["competition"]=bundle["competition"]
                    archive_frames.append(frame)
            if archive_frames:
                archive_results=pd.concat(archive_frames,ignore_index=True)
        upload=st.file_uploader("Importa un archivio WINPULSE (.json)",type=["json"],key="wp_archive_upload")
        if upload is not None and st.button("Importa schedine",key="wp_archive_import"):
            try:
                imported=json.loads(upload.getvalue().decode("utf-8"))
                if not isinstance(imported,list) or any(not isinstance(item,dict) or not isinstance(item.get("legs"),list) for item in imported):
                    raise ValueError("Formato archivio non valido.")
                st.session_state.wp_ticket_archive=imported
                archive=st.session_state.wp_ticket_archive
                st.success(f"Importate {len(archive)} schedine.")
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as exc:
                st.error(f"Impossibile importare il file: {exc}")
        if archive:
            st.download_button(
                "Esporta archivio JSON",
                data=json.dumps(archive,ensure_ascii=False,indent=2).encode("utf-8"),
                file_name="winpulse_archivio_schedine.json",
                mime="application/json",
                use_container_width=True,
            )
            summary_rows=[]
            for index,ticket in enumerate(archive,1):
                evaluation=evaluate_ticket(ticket,archive_results)
                summary_rows.append({
                    "N.":index,
                    "Data salvataggio":str(ticket.get("created_at",""))[:19].replace("T"," "),
                    "Competizione":ticket.get("competition","N/D"),
                    "Eventi":ticket.get("events",len(ticket.get("legs",[]))),
                    "Quota totale":ticket.get("total_odds","N/D"),
                    "Puntata €":ticket.get("stake","N/D"),
                    "Stato":evaluation["status"],
                })
            st.dataframe(pd.DataFrame(summary_rows),use_container_width=True,hide_index=True)
            for index,ticket in enumerate(archive,1):
                evaluation=evaluate_ticket(ticket,rframe)
                with st.expander(f"Schedina {index} · {evaluation['status']}"):
                    st.caption(f"Salvata: {ticket.get('created_at','N/D')} · Competizione: {ticket.get('competition','N/D')}")
                    leg_rows=[]
                    for leg,checked in zip(ticket.get("legs",[]),evaluation["legs"]):
                        leg_rows.append({
                            "Partita":leg.get("event","N/D"),
                            "Mercato":leg.get("market","N/D"),
                            "Esito":leg.get("selection","N/D"),
                            "Quota":leg.get("odds","N/D"),
                            "Risultato fonte":checked.get("result") or "N/D",
                            "Verifica":checked["status"],
                        })
                    st.dataframe(pd.DataFrame(leg_rows),use_container_width=True,hide_index=True)
                    if evaluation["status"]=="Vinta":
                        st.success(f"Tutte le selezioni risultano vincenti secondo i risultati pubblicati. Vincita lorda teorica: € {float(ticket.get('gross_return',0)):.2f}.")
                    elif evaluation["status"]=="Persa":
                        st.error("Almeno una selezione risulta errata: schedina persa.")
                    else:
                        st.info("Esiti non ancora tutti verificabili: nessun risultato viene dedotto o inventato.")
        else:
            st.info("Nessuna schedina salvata. Crea una multipla nella sezione Schedina manuale e salvala nell'archivio.")

    st.divider(); st.caption("WINPULSE · Gratuito per tutti · Fonti e copertura dichiarate · Nessuna previsione garantisce una vincita.")

except Exception as exc:
    st.error(f"Errore durante il caricamento della sezione: {section}")
    st.exception(exc)
    st.info("La navigazione è attiva, ma questa sezione ha incontrato un errore durante il caricamento. Invia uno screenshot del dettaglio tecnico per correggerlo.")

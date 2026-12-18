// WINPULSE — menù a 5 sezioni + pagine "Numeri squadre", "Numeri campionati" e numeri a confronto nella Scheda partita.
// Caricato dopo app.js: usa state, render, setPage, esc, normTeamName definiti lì.
(function(){
"use strict";

// ---------------- Menù ----------------
// Ogni pagina: [id, nome chiaro, cosa trovi dentro]
const MENU=[
 {id:"oggi",icon:"📅",label:"Oggi",desc:"Partite, quote e risultati di oggi",pages:[
  ["home","Panoramica","Il riassunto della giornata"],
  ["dailydoubles","Quota del giorno","I 2 raddoppi più probabili di oggi"],
  ["events","Partite di oggi","Tutte le partite in calendario"],
  ["live","Risultati live","Punteggi in diretta"],
  ["radar","Partite da seguire","Le gare con i numeri più interessanti"],
  ["dailyreport","Report del giorno","Il resoconto completo della giornata"],
  ["myteams","Le mie squadre","Le squadre che segui"],
  ["alerts","Avvisi","Notifiche su partite e schedine"]]},
 {id:"partita",icon:"⚽",label:"Partita",desc:"Tutto su una singola partita",pages:[
  ["analysis","Scheda partita","Probabilità, numeri a confronto e pronostico"],
  ["lineups","Formazioni","Probabili e ufficiali"],
  ["comparator","Testa a testa","Due squadre a confronto, numero per numero"],
  ["intelligence","Tutti i mercati","Probabilità di ogni mercato della partita"]]},
 {id:"stats",icon:"📊",label:"Numeri",desc:"Statistiche di squadre, giocatori e campionati",pages:[
  ["statteams","Numeri squadre","Gol, xG, tiri, corner, cartellini, Over e GG"],
  ["statleagues","Numeri campionati","Medie e percentuali di ogni campionato"],
  ["standings","Classifiche","Classifiche aggiornate"],
  ["players","Giocatori","Statistiche di ogni giocatore"],
  ["playerintel","Top giocatori","Marcatori, tiratori, assist, ammoniti"],
  ["teams","Scheda squadra","Una squadra in dettaglio"],
  ["trends","Tendenze","Squadre in striscia su Over, GG, corner"],
  ["streaks","Serie in corso","Vittorie, imbattibilità e serie aperte"],
  ["teamdna","Stile di gioco","Come gioca ogni squadra"]]},
 {id:"schedina",icon:"🎟",label:"Schedina",desc:"Crea e controlla le tue giocate",pages:[
  ["smartslip","Generatore schedina","La combinazione più probabile per la vincita che vuoi"],
  ["builder","La mia schedina","Componi la tua schedina"],
  ["odds","Quote","Le quote dei bookmaker"],
  ["valuescanner","Quote di valore","Dove la quota paga più del dovuto"],
  ["oddsdrops","Quote in calo","Le quote che stanno scendendo"],
  ["playerprops","Quote giocatori","Marcatore, tiri, cartellini"]]},
 {id:"giocate",icon:"🏅",label:"Le mie giocate",desc:"Come stai andando",pages:[
  ["mystats","Le mie statistiche","Vinte, perse e rendimento"],
  ["bankroll","Il mio saldo","Entrate e uscite"],
  ["ticketarchive","Archivio schedine","Tutte le schedine giocate"],
  ["saved","Analisi salvate","Le partite che hai salvato"],
  ["modelaccuracy","Quanto ci prende","Affidabilità dei pronostici WINPULSE"],
  ["predictions","Registro previsioni","Ogni previsione con l'esito"]]},
 {id:"altro",icon:"⚙",label:"Altro",desc:"Strumenti avanzati e impostazioni",pages:[
  ["chat","Chiedi a Mister","L'assistente di WINPULSE"],
  ["counter","Il parere contrario","I motivi per cui il pronostico potrebbe saltare"],
  ["oddsoutliers","Quote strane","Quote molto diverse dalla media"],
  ["oddshistory","Storico quote","Come si sono mosse le quote"],
  ["calculator","Calcolatrice probabilità","Da quota a probabilità reale"],
  ["reliability","Mercati affidabili","Su quali mercati il modello sbaglia meno"],
  ["validation","Verifica storica","Il modello provato sul passato"],
  ["publicarchive","Risultati verificati","Lo storico pubblico delle previsioni"],
  ["matcharchive","Archivio partite","Partite giocate con le statistiche"],
  ["playerarchive","Partite giocatori","Le partite di ogni giocatore"],
  ["leagues","Campionati (vecchia vista)","Elenco competizioni"],
  ["performance","Rendimento squadre (vecchia vista)","Andamento per squadra"],
  ["studio","Studio video","Video per i social"],
  ["guide","Guida","Come si usa WINPULSE"],
  ["datacontrol","Controllo dati","Freschezza delle fonti"]]}];

// Il resto del sito (barra in basso, schede, ricerca) legge NAV_SECTIONS: lo allineo al nuovo menù.
try{NAV_SECTIONS.length=0;MENU.forEach(s=>NAV_SECTIONS.push({id:s.id,icon:s.icon,label:s.label,pages:s.pages.map(p=>[p[0],p[1]])}))}catch{}
const INFO={};MENU.forEach(s=>s.pages.forEach(p=>INFO[p[0]]={label:p[1],desc:p[2],sec:s}));
window.WP_PAGE_INFO=INFO;

function buildSidebar(){
 const nav=document.getElementById("navigation");if(!nav)return;
 nav.innerHTML=MENU.map(s=>'<details class="nav-group nav-hub" data-section="'+s.id+'"><summary><span class="nav-group-icon">'+s.icon+'</span><span class="nav-hub-text"><b>'+esc(s.label)+'</b><small>'+esc(s.desc)+'</small></span><span class="nav-count">'+s.pages.length+'</span></summary><div class="nav-submenu">'+
  s.pages.map(p=>'<button class="nav-item" data-page="'+p[0]+'"><span class="nav-text">'+esc(p[1])+'</span><small class="nav-desc">'+esc(p[2])+'</small></button>').join("")+
  (s.id==="altro"?'<a class="nav-item" href="/legal/"><span class="nav-text">Note legali e gioco responsabile</span></a>':"")+
  '</div></details>').join("");
 const bottom=document.querySelector(".bottom-nav");
 if(bottom)bottom.innerHTML=MENU.filter(s=>s.id!=="altro").map(s=>'<button type="button" data-page="'+s.pages[0][0]+'" data-section="'+s.id+'"><span aria-hidden="true">'+s.icon+'</span>'+esc(s.id==="giocate"?"Giocate":s.label)+'</button>').join("");
}
buildSidebar();

// Schede in cima alla pagina: tutte visibili (vanno a capo), con la spiegazione della pagina aperta.
window.updateSectionTabs=function(){
 const box=document.getElementById("sectionTabs");if(!box)return;
 const info=INFO[state.page];const sec=info&&info.sec;
 if(!sec){box.hidden=true;box.innerHTML="";return}
 box.hidden=false;
 box.innerHTML='<div class="section-tabs-title">'+sec.icon+' '+esc(sec.label)+'</div><div class="section-tabs-row wrap">'+
  sec.pages.map(p=>'<button type="button" class="'+(p[0]===state.page?"on":"")+'" data-page="'+p[0]+'">'+esc(p[1])+'</button>').join("")+
  '</div><div class="section-tabs-desc"><b>'+esc(info.label)+'</b> · '+esc(info.desc)+'</div>';
};
try{updateSectionTabs=window.updateSectionTabs}catch{}

// Titolo in alto
const oldSetPage=window.setPage;
if(typeof oldSetPage==="function"){
 window.setPage=function(p){oldSetPage(p);const i=INFO[state.page];const crumb=document.getElementById("crumb");if(i&&crumb)crumb.textContent=i.label.toUpperCase()};
 try{setPage=window.setPage}catch{}
}

// ---------------- Dati ----------------
let hubLoading=false;
function loadHub(){
 if(state.statsHub||hubLoading)return;hubLoading=true;
 fetch("./data/pitchapi/stats-hub.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>{state.statsHub=d||{leagues:[],teams:[]};hubLoading=false;if(["statteams","statleagues","analysis"].includes(state.page))render()}).catch(()=>{state.statsHub={leagues:[],teams:[],error:true};hubLoading=false;render()});
}
const ui=state.statsUi||(state.statsUi={league:"",view:"all",sort:"pts",q:"",open:"",lsort:"goals"});
const n=(v,d=1)=>v==null||Number.isNaN(v)?"–":Number(v).toFixed(d).replace(".",",");
const p=v=>v==null?"–":v+"%";
const bar=(v,max,cls="")=>'<span class="sh-bar '+cls+'"><i style="width:'+Math.max(2,Math.min(100,100*(v||0)/(max||1)))+'%"></i></span>';
const formHtml=f=>'<span class="sh-form">'+String(f||"").split("").map(c=>'<i class="f'+c+'">'+c+'</i>').join("")+'</span>';
const loading='<div class="empty">Carico le statistiche…</div>';

// ---------------- Numeri squadre ----------------
const VIEWS=[["all","Totale"],["home","In casa"],["away","In trasferta"],["last5","Ultime 5"]];
const SORTS=[["pts","Punti"],["gf","Gol fatti"],["gs","Gol subiti",1],["xg","xG creati"],["xg_a","xG concessi",1],["sh","Tiri"],["sot","Tiri in porta"],["co","Corner a favore"],["co_tot","Corner totali partita"],["yc","Gialli"],["fo","Falli"],["poss","Possesso"],["o25","Over 2,5"],["gg","Goal/Goal"],["cs","Porta inviolata"]];

function teamCard(t,s){
 const open=ui.open===t.id+"|"+t.comp;
 const head='<button type="button" class="sh-team-head" data-sh-open="'+esc(t.id+"|"+t.comp)+'">'+(t.img?'<img src="'+esc(t.img)+'" alt="" width="28" height="28" loading="lazy">':'')+'<span class="sh-team-name"><b>'+esc(t.name)+'</b><small>'+esc(t.comp)+' · '+s.n+' partite · '+s.w+'V '+s.d+'N '+s.l+'P</small></span>'+formHtml(s.form)+'<span class="sh-chev">'+(open?"▴":"▾")+'</span></button>';
 const kpi=[["Gol fatti",n(s.gf,2)],["Gol subiti",n(s.gs,2)],["Over 2,5",p(s.o25)],["Goal/Goal",p(s.gg)],["Corner partita",n(s.co_tot)],["Gialli",n(s.yc)],["xG creati",n(s.xg,2)],["Tiri",n(s.sh)]];
 let html='<div class="sh-card">'+head+'<div class="sh-kpis">'+kpi.map(k=>'<div><small>'+k[0]+'</small><b>'+k[1]+'</b></div>').join("")+'</div>';
 if(open){
  const rows=[["Gol",s.gf,s.gs,2],["xG",s.xg,s.xg_a,2],["Tiri",s.sh,s.sh_a,1],["Tiri in porta",s.sot,s.sot_a,1],["Grandi occasioni",s.bc,s.bc_a,1],["Corner",s.co,s.co_a,1],["Falli",s.fo,s.fo_a,1],["Fuorigioco",s.off,s.off_a,1],["Parate",s.sv,s.sv_a,1],["Gialli",s.yc,s.yc_a,2]];
  html+='<div class="sh-detail"><div class="sh-vs-head"><span>Fatti</span><span></span><span>Subiti</span></div>'+rows.map(r=>{const m=Math.max(r[1]||0,r[2]||0)||1;return '<div class="sh-vs"><span class="l">'+n(r[1],r[3])+bar(r[1],m)+'</span><span class="c">'+r[0]+'</span><span class="r">'+bar(r[2],m,"opp")+n(r[2],r[3])+'</span></div>'}).join("")+'</div>';
  html+='<div class="sh-pcts">'+[["Over 1,5",s.o15],["Over 2,5",s.o25],["Over 3,5",s.o35],["Goal/Goal",s.gg],["Porta inviolata",s.cs],["Non segna",s.fts],["Corner Over 9,5",s.co_o95],["Possesso",s.poss],["Precisione passaggi",s.pacc]].map(x=>'<div><small>'+x[0]+'</small>'+bar(x[1],100)+'<b>'+p(x[1])+'</b></div>').join("")+'</div>';
  html+='<div class="sh-split">'+["home","away"].map(v=>{const q=t[v];if(!q)return"";return '<div><b>'+(v==="home"?"🏠 In casa":"✈️ In trasferta")+'</b><small>'+q.n+' partite · '+q.w+'V '+q.d+'N '+q.l+'P</small><small>Gol '+n(q.gf,2)+' – '+n(q.gs,2)+' · Over 2,5 '+p(q.o25)+' · GG '+p(q.gg)+'</small><small>Corner '+n(q.co_tot)+' · Gialli '+n(q.yc)+'</small></div>'}).join("")+'</div>';
  html+='<div class="sh-recent"><b>Ultime partite</b>'+(t.recent||[]).map(r=>{const res=r[3]>r[4]?"V":r[3]===r[4]?"N":"P";return '<div><span class="sh-form"><i class="f'+res+'">'+res+'</i></span><span>'+esc(String(r[0]).slice(8,10)+"/"+String(r[0]).slice(5,7))+'</span><span>'+(r[1]==="h"?"vs":"@")+' '+esc(r[2])+'</span><b>'+r[3]+'-'+r[4]+'</b></div>'}).join("")+'</div>';
  html+='<div class="sh-note">Medie a partita. Tiri, corner, falli e xG su '+(s.nst||0)+' partite con statistiche complete; cartellini su '+(s.nc||0)+'.</div>';
 }
 return html+'</div>';
}

function renderStatTeams(c){
 const hub=state.statsHub;if(!hub){loadHub();c.innerHTML=loading;return}
 const leagues=[...new Set(hub.teams.map(t=>t.comp))].sort((a,b)=>a.localeCompare(b,"it"));
 if(!ui.league){const pref=["Serie A","Premier League","La Liga"].find(x=>leagues.includes(x));ui.league=pref||leagues[0]||""}
 const sortDef=SORTS.find(x=>x[0]===ui.sort)||SORTS[0];
 const q=ui.q.trim().toLowerCase();
 let list=hub.teams.filter(t=>(q?t.name.toLowerCase().includes(q):t.comp===ui.league)&&t[ui.view]);
 list.sort((a,b)=>{const va=a[ui.view][sortDef[0]],vb=b[ui.view][sortDef[0]];const x=va==null?-1e9:va,y=vb==null?-1e9:vb;return sortDef[2]?x-y:y-x});
 c.innerHTML='<div class="section-head"><div><h2>Numeri squadre</h2><p>Medie a partita dall\'archivio di '+hub.matches+' partite. Tocca una squadra per vedere tutto.</p></div></div>'+
  '<div class="sh-filters"><label>Campionato<select data-sh="league">'+leagues.map(l=>'<option'+(l===ui.league?" selected":"")+'>'+esc(l)+'</option>').join("")+'</select></label>'+
  '<label>Ordina per<select data-sh="sort">'+SORTS.map(s=>'<option value="'+s[0]+'"'+(s[0]===ui.sort?" selected":"")+'>'+s[1]+(s[2]?" (meno)":"")+'</option>').join("")+'</select></label>'+
  '<label class="sh-search">Cerca squadra<input type="search" data-sh="q" value="'+esc(ui.q)+'" placeholder="es. Napoli"></label></div>'+
  '<div class="sh-views">'+VIEWS.map(v=>'<button type="button" data-sh-view="'+v[0]+'" class="'+(v[0]===ui.view?"on":"")+'">'+v[1]+'</button>').join("")+'</div>'+
  (list.length?list.map((t,i)=>'<div class="sh-rank">'+(i+1)+'</div>'+teamCard(t,t[ui.view])).join(""):'<div class="empty">Nessuna squadra trovata.</div>');
}

// ---------------- Numeri campionati ----------------
const LSORTS=[["goals","Gol a partita"],["o25","Over 2,5"],["gg","Goal/Goal"],["co","Corner"],["yc","Gialli"],["home","Vittorie in casa"],["draw","Pareggi"],["nil","0-0"]];
function renderStatLeagues(c){
 const hub=state.statsHub;if(!hub){loadHub();c.innerHTML=loading;return}
 const key=ui.lsort;const list=[...hub.leagues].sort((a,b)=>(b[key]??-1)-(a[key]??-1));
 const max=k=>Math.max(...hub.leagues.map(l=>l[k]||0));
 c.innerHTML='<div class="section-head"><div><h2>Numeri campionati</h2><p>Medie e percentuali calcolate sulle partite giocate in archivio.</p></div></div>'+
  '<div class="sh-filters"><label>Ordina per<select data-sh="lsort">'+LSORTS.map(s=>'<option value="'+s[0]+'"'+(s[0]===key?" selected":"")+'>'+s[1]+'</option>').join("")+'</select></label></div>'+
  list.map((l,i)=>'<div class="sh-card sh-league"><div class="sh-team-head static"><span class="sh-rankin">'+(i+1)+'</span><span class="sh-team-name"><b>'+esc(l.comp)+'</b><small>'+l.n+' partite · ultima '+esc(String(l.latest||"").split("-").reverse().join("/"))+'</small></span><button type="button" class="sh-link" data-sh-league="'+esc(l.comp)+'">Squadre ›</button></div>'+
   '<div class="sh-kpis">'+[["Gol a partita",n(l.goals,2)],["Over 2,5",p(l.o25)],["Goal/Goal",p(l.gg)],["Corner",n(l.co)],["Gialli",n(l.yc)],["xG",n(l.xg,2)],["Tiri",n(l.sh)],["0-0",p(l.nil)]].map(k=>'<div><small>'+k[0]+'</small><b>'+k[1]+'</b></div>').join("")+'</div>'+
   '<div class="sh-1x2"><span style="flex:'+(l.home||1)+'">1 · '+p(l.home)+'</span><span style="flex:'+(l.draw||1)+'">X · '+p(l.draw)+'</span><span style="flex:'+(l.away||1)+'">2 · '+p(l.away)+'</span></div>'+
   '<div class="sh-pcts">'+[["Over 1,5",l.o15],["Over 3,5",l.o35],["Corner Over 9,5",l.co_o95],["Gialli Over 4,5",l.yc_o45],["Almeno un rosso",l.rc]].map(x=>'<div><small>'+x[0]+'</small>'+bar(x[1],100)+'<b>'+p(x[1])+'</b></div>').join("")+'</div>'+
   '<div class="sh-scores"><small>Risultati più frequenti</small>'+(l.scores||[]).map(s=>'<span>'+esc(s[0])+' <b>'+p(s[1])+'</b></span>').join("")+'</div>'+
   '<div class="sh-note">Gol medi: casa '+n(l.gh,2)+' · trasferta '+n(l.ga,2)+' · falli '+n(l.fo)+' · tiri in porta '+n(l.sot)+'</div></div>').join("");
}

// ---------------- Scheda partita: numeri a confronto ----------------
function findTeam(name,preferComp){
 const hub=state.statsHub;if(!hub||!name)return null;const k=normTeamName(name);
 const same=t=>{const x=normTeamName(t.name);return x===k||(x.length>4&&k.length>4&&(x.includes(k)||k.includes(x)))};
 const all=hub.teams.filter(same);if(!all.length)return null;
 return all.find(t=>t.comp===preferComp)||all.sort((a,b)=>b.all.n-a.all.n)[0];
}
function matchPanel(){
 const m=state.selected;if(!m)return"";
 if(!state.statsHub){loadHub();return""}
 const h=findTeam(m.home,m.competition||m.league),a=findTeam(m.away,m.competition||m.league);
 if(!h||!a)return"";
 const hs=h.home||h.all,as=a.away||a.all;
 const rows=[["Gol fatti","gf",2],["Gol subiti","gs",2],["xG creati","xg",2],["xG concessi","xg_a",2],["Tiri","sh",1],["Tiri in porta","sot",1],["Corner a favore","co",1],["Corner totali partita","co_tot",1],["Falli","fo",1],["Gialli","yc",2],["Possesso %","poss",0],["Over 2,5 %","o25",0],["Goal/Goal %","gg",0],["Porta inviolata %","cs",0],["Non segna %","fts",0]];
 return '<div class="card sh-match"><div class="section-head"><div><h2>Numeri a confronto</h2><p>'+esc(h.name)+' in casa ('+hs.n+' partite) contro '+esc(a.name)+' in trasferta ('+as.n+' partite). Medie a partita.</p></div></div>'+
  '<div class="sh-vs-head"><span>'+esc(h.name)+' '+formHtml(h.all.form)+'</span><span></span><span>'+formHtml(a.all.form)+' '+esc(a.name)+'</span></div>'+
  rows.map(r=>{const x=hs[r[1]],y=as[r[1]];const m2=Math.max(x||0,y||0)||1;return '<div class="sh-vs"><span class="l">'+n(x,r[2])+bar(x,m2)+'</span><span class="c">'+r[0]+'</span><span class="r">'+bar(y,m2,"opp")+n(y,r[2])+'</span></div>'}).join("")+
  '<div class="sh-note">Dati PitchAPI. Per vedere tutte le partite delle due squadre apri <button type="button" class="sh-link" data-page="statteams">Numeri squadre</button>.</div></div>';
}

// ---------------- Collegamento al sito ----------------
const baseRender=window.render;
window.render=function(){
 if(state.page==="statteams"||state.page==="statleagues"){
  const c=document.getElementById("content");if(!c)return;
  try{updateSectionTabs()}catch{}
  document.body.dataset.view=state.page;
  if(state.page==="statteams")renderStatTeams(c);else renderStatLeagues(c);
  return;
 }
 baseRender();
 if(state.page==="analysis"){
  const c=document.getElementById("content");const html=matchPanel();
  if(c&&html&&!c.querySelector(".sh-match")){const first=c.firstElementChild;if(first)first.insertAdjacentHTML("afterend",html);else c.insertAdjacentHTML("afterbegin",html)}
 }
};
try{render=window.render}catch{}

document.addEventListener("change",e=>{const k=e.target.dataset&&e.target.dataset.sh;if(!k||k==="q")return;ui[k]=e.target.value;if(k==="league")ui.q="";ui.open="";render()});
let qTimer;document.addEventListener("input",e=>{if(e.target.dataset&&e.target.dataset.sh==="q"){ui.q=e.target.value;clearTimeout(qTimer);qTimer=setTimeout(()=>{const pos=e.target.selectionStart;render();const i=document.querySelector('[data-sh="q"]');if(i){i.focus();try{i.setSelectionRange(pos,pos)}catch{}}},250)}});
document.addEventListener("click",e=>{
 const o=e.target.closest("[data-sh-open]");if(o){ui.open=ui.open===o.dataset.shOpen?"":o.dataset.shOpen;render();return}
 const v=e.target.closest("[data-sh-view]");if(v){ui.view=v.dataset.shView;render();return}
 const l=e.target.closest("[data-sh-league]");if(l){ui.league=l.dataset.shLeague;ui.q="";setPage("statteams");scrollTo(0,0)}
});

// Apertura diretta (#statteams) e pagina già attiva
const id=(location.hash||"").slice(1);if(id==="statteams"||id==="statleagues")setTimeout(()=>setPage(id),0);
if(state.page==="analysis")setTimeout(loadHub,3000);
document.addEventListener("click",e=>{if(e.target.closest('[data-page="analysis"]'))loadHub()},true);
})();

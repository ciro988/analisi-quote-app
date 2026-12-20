// Funzioni riservate al proprietario (Mister, notifiche, sincronizzazione): il codice resta solo su questo telefono.
(()=>{try{
 const OK="winpulse-owner",orig=window.fetch.bind(window);let asked=false;
 const own=u=>{try{const x=new URL(typeof u==="string"?u:u.url,location.href);return x.origin===location.origin&&/^\/api\/(mister|push|slips)/.test(x.pathname)}catch{return false}};
 const withKey=(init,code)=>{const h=new Headers(init&&init.headers||{});h.set("x-winpulse-owner",code);return {...(init||{}),headers:h}};
 window.fetch=async(input,init)=>{
  if(!own(input)||!init||!init.method||/^get$/i.test(init.method))return orig(input,init);
  let code="";try{code=localStorage.getItem(OK)||""}catch{}
  let res=await orig(input,code?withKey(init,code):init);
  if(res.status===403&&!asked){const d=await res.clone().json().catch(()=>({}));if(d.owner){asked=true;const v=(prompt("Questa funzione è riservata al proprietario di WINPULSE.\nInserisci il codice proprietario (WP-…):")||"").trim().toUpperCase();if(v){try{localStorage.setItem(OK,v)}catch{}asked=false;res=await orig(input,withKey(init,v));if(res.status===403){try{localStorage.removeItem(OK)}catch{}alert("Codice non valido.")}}}}
  return res;
 };
}catch{}})();

// Nomi degli operatori: nascosti per impostazione (al loro posto "Operatore A, B…"), visibili solo se il proprietario li attiva su questo telefono.
function showBooks(){try{return localStorage.getItem("winpulse-show-books")==="1"}catch{return false}}
function bk(n){const s=String(n||"");if(showBooks()||!s||/^(book|bookmaker|bookmaker n\/d)$/i.test(s))return s;let h=0;for(const ch of s.toLowerCase().replace(/_it$/,""))h=(h*31+ch.charCodeAt(0))>>>0;return "Operatore "+String.fromCharCode(65+h%26)+(Math.floor(h/26)%9+1)}
function booksToggle(){return '<button type="button" class="linkish" data-books-toggle style="font-size:12px">'+(showBooks()?"Nascondi i nomi degli operatori":"Mostra i nomi degli operatori (solo su questo telefono)")+'</button>'}
document.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest("[data-books-toggle]");if(!b)return;try{localStorage.setItem("winpulse-show-books",showBooks()?"0":"1")}catch{}render()});
window.addEventListener("error",event=>{const message="Errore JavaScript WINPULSE: "+(event.message||"errore sconosciuto")+(event.filename?" · "+event.filename.split("/").pop():"")+(event.lineno?":"+event.lineno:"");const notice=document.querySelector("#notice");if(notice){notice.textContent=message;notice.className="notice warn"}console.error(message,event.error||event)});
window.addEventListener("unhandledrejection",event=>{const message="Errore caricamento WINPULSE: "+(event.reason?.message||String(event.reason||"errore sconosciuto"));const notice=document.querySelector("#notice");if(notice){notice.textContent=message;notice.className="notice warn"}console.error(message,event.reason)});
const ROOT="https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data";
const COMPS={"Serie A":"ITA_1_serie-a","Serie B":"ITA_2_serie-b","Premier League":"ENG_1_premier-league","Championship":"ENG_2_championship","Bundesliga":"GER_1_bundesliga","2. Bundesliga":"GER_2_2-bundesliga","La Liga":"ESP_1_la-liga","Segunda División":"ESP_2_segunda-division","Ligue 1":"FRA_1_ligue-1","Ligue 2":"FRA_2_ligue-2","Eredivisie":"NED_1_eredivisie","Primeira Liga":"POR_1_primeira-liga","Belgian Pro League":"BEL_1_pro-league","Süper Lig":"TUR_1_super-lig","Brasileirão Série A":"BRA_1_serie-a","Liga Profesional Argentina":"ARG_1_liga-profesional","MLS":"USA_1_mls","Scottish Premiership":"SCO_1_premiership","Austrian Bundesliga":"AUT_1_bundesliga","Swiss Super League":"SUI_1_super-league","Greek Super League":"GRE_1_super-league","Saudi Pro League":"SAU_1_pro-league","J1 League":"JPN_1_j1-league","Champions League":"UEFA_1_champions-league","Europa League":"UEFA_1_europa-league","Conference League":"UEFA_1_conference-league"};
Object.assign(COMPS,{
"Argentina · Primera Nacional":"ARG_2_primera-nacional","Australia · A-League":"AUS_1_a-league","Belgium · Challenger Pro League":"BEL_2_challenger-pro-league","Bolivia · División Profesional":"BOL_1_division-profesional","Brazil · Série B":"BRA_2_serie-b","Bulgaria · Efbet Liga":"BUL_1_efbet-liga","Chile · Primera División":"CHI_1_primera-division","China · Super League":"CHN_1_super-league","Colombia · Primera A":"COL_1_primera-a","Croatia · HNL":"CRO_1_hnl","Cyprus · First Division":"CYP_1_first-division","Czechia · Chance Liga":"CZE_1_chance-liga","Denmark · Superliga":"DEN_1_superliga","Egypt · Premier League":"EGY_1_premier-league","England · League One":"ENG_3_league-one","England · League Two":"ENG_4_league-two","England · National League":"ENG_5_national-league","England · National League North":"ENG_6_national-league-north","England · National League South":"ENG_6_national-league-south","England · Northern Premier League":"ENG_7_northern-premier-league","Finland · Veikkausliiga":"FIN_1_veikkausliiga","Germany · 3. Liga":"GER_3_3-liga","Greece · Super League 2":"GRE_2_super-league-2","Hong Kong · Premier League":"HKG_1_premier-league","Hungary · NB I":"HUN_1_nb-i","Indonesia · Liga 1":"IDN_1_liga-1","India · Super League":"IND_1_super-league","Ireland · Premier Division":"IRE_1_premier-division","Ireland · First Division":"IRE_2_first-division","Ireland · National League":"IRE_3_national-league","Iceland · Besta deild":"ISL_1_besta-deild-karla","Israel · Premier League":"ISR_1_premier-league","Kazakhstan · Premier League":"KAZ_1_premier-league","South Korea · K League 1":"KOR_1_k-league-1","Morocco · Botola Pro":"MAR_1_botola-pro","Mexico · Liga MX":"MEX_1_liga-mx","Mexico · Liga de Expansión":"MEX_2_liga-expansion","North Macedonia · First League":"MKD_1_1-mfl","Netherlands · Eerste Divisie":"NED_2_eerste-divisie","Norway · Eliteserien":"NOR_1_eliteserien","Poland · Ekstraklasa":"POL_1_ekstraklasa","Poland · I Liga":"POL_2_division-1","Poland · II Liga":"POL_3_division-2","Portugal · Liga Portugal 2":"POR_2_liga-portugal-2","Romania · Liga I":"ROU_1_liga-1","South Africa · Premiership":"RSA_1_premiership","Russia · Premier League":"RUS_1_premier-liga","Scotland · Championship":"SCO_2_championship","Scotland · League One":"SCO_3_league-one","Scotland · League Two":"SCO_4_league-two","Slovakia · Nike Liga":"SVK_1_nike-liga","Slovenia · Prva Liga":"SVN_1_prva-liga","Sweden · Allsvenskan":"SWE_1_allsvenskan","Thailand · Thai League 1":"THA_1_thai-league-1","Turkey · 1. Lig":"TUR_2_1-lig","Ukraine · Premier League":"UKR_1_premier-league","USA · USL Championship":"USA_2_usl-championship","USA · USL League Two":"USA_3_usl-league-two","Wales · Cymru Premier":"WAL_1_cymru-premier","Wales · Cymru North":"WAL_2_cymru-north","Wales · Cymru South":"WAL_3_cymru-south"
});
const COUNTRY_NAMES={ARG:"Argentina",AUS:"Australia",AUT:"Austria",BEL:"Belgio",BOL:"Bolivia",BRA:"Brasile",BUL:"Bulgaria",CHI:"Cile",CHN:"Cina",COL:"Colombia",CRO:"Croazia",CYP:"Cipro",CZE:"Repubblica Ceca",DEN:"Danimarca",EGY:"Egitto",ENG:"Inghilterra",ESP:"Spagna",FIN:"Finlandia",FRA:"Francia",GER:"Germania",GRE:"Grecia",HKG:"Hong Kong",HUN:"Ungheria",IDN:"Indonesia",IND:"India",IRE:"Irlanda",ISL:"Islanda",ISR:"Israele",ITA:"Italia",JPN:"Giappone",KAZ:"Kazakistan",KOR:"Corea del Sud",MAR:"Marocco",MEX:"Messico",MKD:"Macedonia del Nord",NED:"Paesi Bassi",NOR:"Norvegia",POL:"Polonia",POR:"Portogallo",ROU:"Romania",RSA:"Sudafrica",RUS:"Russia",SAU:"Arabia Saudita",SCO:"Scozia",SUI:"Svizzera",SVK:"Slovacchia",SVN:"Slovenia",SWE:"Svezia",THA:"Thailandia",TUR:"Turchia",UKR:"Ucraina",USA:"Stati Uniti",WAL:"Galles",UEFA:"Coppe europee"};
const COUNTRY_FLAGS={ARG:"🇦🇷",AUS:"🇦🇺",AUT:"🇦🇹",BEL:"🇧🇪",BOL:"🇧🇴",BRA:"🇧🇷",BUL:"🇧🇬",CHI:"🇨🇱",CHN:"🇨🇳",COL:"🇨🇴",CRO:"🇭🇷",CYP:"🇨🇾",CZE:"🇨🇿",DEN:"🇩🇰",EGY:"🇪🇬",ENG:"🏴",ESP:"🇪🇸",FIN:"🇫🇮",FRA:"🇫🇷",GER:"🇩🇪",GRE:"🇬🇷",HKG:"🇭🇰",HUN:"🇭🇺",IDN:"🇮🇩",IND:"🇮🇳",IRE:"🇮🇪",ISL:"🇮🇸",ISR:"🇮🇱",ITA:"🇮🇹",JPN:"🇯🇵",KAZ:"🇰🇿",KOR:"🇰🇷",MAR:"🇲🇦",MEX:"🇲🇽",MKD:"🇲🇰",NED:"🇳🇱",NOR:"🇳🇴",POL:"🇵🇱",POR:"🇵🇹",ROU:"🇷🇴",RSA:"🇿🇦",RUS:"🇷🇺",SAU:"🇸🇦",SCO:"🏴",SUI:"🇨🇭",SVK:"🇸🇰",SVN:"🇸🇮",SWE:"🇸🇪",THA:"🇹🇭",TUR:"🇹🇷",UKR:"🇺🇦",USA:"🇺🇸",WAL:"🏴",UEFA:"🏆"};
function competitionCountry(slug){return String(slug||"").split("_")[0]||"UEFA"}
function countryCompetitions(){const groups={};for(const [name,slug] of Object.entries(COMPS)){const code=competitionCountry(slug);(groups[code]??=[]).push({name,slug})}const priority=["ITA","ENG","ESP","GER","FRA","POR","NED","BEL","SCO","TUR","GRE","UEFA"];return Object.entries(groups).map(([code,items])=>({code,name:COUNTRY_NAMES[code]||code,flag:COUNTRY_FLAGS[code]||"🌍",items:items.sort((a,b)=>a.name.localeCompare(b.name,"it"))})).sort((a,b)=>{const ai=priority.indexOf(a.code),bi=priority.indexOf(b.code);if(ai!==-1||bi!==-1)return (ai===-1?999:ai)-(bi===-1?999:bi);return a.name.localeCompare(b.name,"it")})}

const $=s=>document.querySelector(s);
const state={competition:"Serie A",selectedCountry:null,page:location.hash.startsWith("#wp-slip=")?"auto":"home",cache:{},fixtures:[],results:[],table:[],selected:null,updated:null,ticket:(()=>{try{const saved=JSON.parse(localStorage.getItem("winpulse-ticket")||"[]");return Array.isArray(saved)?saved:[]}catch{return []}})(),playerFeeds:{},playerLoading:false,playerPage:0,playerPhotoCache:{},dataStatus:null,dataStatusLoading:false,matchArchiveIndex:null,matchArchive:null,selectedArchiveMatch:null,matchArchiveLoading:false,pitchIndex:null,pitchIndexLoading:false,pitchMatch:null,pitchSelectedId:null,pitchError:null,pitchSort:{key:"Giocatore",dir:1},sourceStatus:null,marketOdds:null,marketOddsFetchedAt:0,oddsLoading:false,oddsError:null,oddsMode:"real",oddsMarket:"all",oddsPeriod:"",oddsLeague:"",trendCompetition:"active",matchCenterDays:7,matchCenterLeague:"all",playerPropsIndex:null,playerPropsIndexLoading:false,playerPropsCompetition:"Serie A",playerPropsMarket:"all",playerPropsLoading:false,playerPropsRenderedHTML:"",matchCenterRows:null,matchCenterLoading:false,matchCenterError:null,matchCenterSearch:"",matchCenterVisible:[],smartAlertMatches:[],smartAlertLoading:false,smartAlertLastChecked:null,alertTimerStarted:false,trendVenueMode:"context",streakMarket:"unbeaten",streakVenue:"all",streakMin:2,compareA:"",compareB:"",compareLimit:10,compareVenue:"all",trendHistory:10,trendMinSample:7,trendThreshold:70,trendMarket:"all",trendHorizon:7,trendSearch:"",trendIndex:null,trendCache:{},trendCandidates:[],trendRequestToken:0,trendLoading:false,trendError:null,intelMarket:"Over 2.5",intelMinSample:5,intelSearch:"",intelRows:[],intelPlayerIndex:null,intelPlayerLoading:false,intelPlayerError:null};

function renderLeagueBrowser(c){
 const groups=countryCompetitions(),selected=groups.find(g=>g.code===state.selectedCountry);
 if(selected){
  c.innerHTML='<div class="section-head"><div><h2>'+selected.flag+' '+selected.name+'</h2><p>Seleziona una serie o un campionato disponibile.</p></div><button class="secondary" id="countriesBack">← Tutte le nazioni</button></div>'+(selected.code==="ITA"?'<div class="notice warn">Nel feed attuale sono disponibili Serie A e Serie B. Serie C e Serie D non sono ancora pubblicate da questa fonte: non mostriamo classifiche senza dati verificabili.</div>':"")+'<div class="grid country-leagues">'+selected.items.map((x,i)=>'<button class="card league-card" data-comp="'+esc(x.name)+'"><div class="metric-label">COMPETIZIONE '+String(i+1).padStart(2,"0")+'</div><div class="metric-value" style="font-size:18px">'+esc(x.name)+'</div><div class="metric-foot">Classifica · risultati · statistiche squadre</div></button>').join("")+'</div>';
  return;
 }
 c.innerHTML='<div class="section-head"><div><h2>Campionati per nazione</h2><p>Scegli una nazione per visualizzare le serie e le competizioni disponibili.</p></div></div><div class="grid country-grid">'+groups.map(g=>'<button class="card country-card" data-country="'+g.code+'"><span class="country-flag">'+g.flag+'</span><div class="metric-value" style="font-size:17px">'+g.name+'</div><div class="metric-foot">'+g.items.length+' '+(g.items.length===1?"competizione":"competizioni")+' disponibili</div></button>').join("")+'</div>';
}
function renderTeamStatistics(c){
 const avgField=(games,key)=>{const vals=games.map(x=>num(x[key])).filter(v=>v!==null);return vals.length?(vals.reduce((a,b)=>a+b,0)/vals.length).toFixed(2)+" ("+vals.length+")":"N/D"};
 const homeRows=[],awayRows=[];
 state.table.forEach(r=>{
  const homeGames=state.results.filter(x=>x.home===r.team&&played(x)&&dateKey(x.date)<=romeToday()).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
  const awayGames=state.results.filter(x=>x.away===r.team&&played(x)&&dateKey(x.date)<=romeToday()).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
  const name=teamBadge(r.team)+'<span class="team-name-cell">'+esc(r.team)+'</span>';
  homeRows.push([name,homeGames.length,avgField(homeGames,"ft_home"),avgField(homeGames,"ft_away"),avgField(homeGames,"ht_home"),avgField(homeGames,"ht_away"),avgField(homeGames,"home_shots"),avgField(homeGames,"home_target"),avgField(homeGames,"home_corners"),avgField(homeGames,"home_fouls"),avgField(homeGames,"home_yellow"),avgField(homeGames,"home_red")]);
  awayRows.push([name,awayGames.length,avgField(awayGames,"ft_away"),avgField(awayGames,"ft_home"),avgField(awayGames,"ht_away"),avgField(awayGames,"ht_home"),avgField(awayGames,"away_shots"),avgField(awayGames,"away_target"),avgField(awayGames,"away_corners"),avgField(awayGames,"away_fouls"),avgField(awayGames,"away_yellow"),avgField(awayGames,"away_red")]);
 });
 const common=["SQUADRA","GF","GS","GF 1T","GS 1T","TIRI","TIRI PORTA","CORNER","FALLI","GIALLI","ROSSI"];
 const homeHeaders=["SQUADRA","PG CASA",...common.slice(1)],awayHeaders=["SQUADRA","PG TRASFERTA",...common.slice(1)];
 c.innerHTML='<div class="section-head"><div><h2>Statistiche squadre · '+esc(state.competition)+'</h2><p>Medie dell’intera stagione fino ad oggi, per tutte le squadre del campionato. Nessun filtro sulle ultime 5: una tabella usa esclusivamente le gare in casa, l’altra esclusivamente le trasferte. Tra parentesi il numero di osservazioni valide per ciascuna statistica.</p></div><span class="tag">STAGIONE COMPLETA</span></div><div class="panel"><div class="team-stats-block"><h3>🏠 Rendimento in casa · tutte le gare casalinghe</h3><p class="small-note">Gol fatti/subiti, primo tempo e statistiche di gara calcolati sulle partite concluse in casa fino ad oggi.</p>'+table(homeHeaders,homeRows)+'</div><div class="team-stats-block"><h3>✈️ Rendimento in trasferta · tutte le trasferte</h3><p class="small-note">Gol fatti/subiti, primo tempo e statistiche di gara calcolati sulle partite concluse in trasferta fino ad oggi.</p>'+table(awayHeaders,awayRows)+'</div><p class="small-note">Su telefono, scorri orizzontalmente ciascuna tabella. N/D significa dato non disponibile, mai zero. Per consultare un altro campionato selezionalo dal menu in alto: vengono mostrate tutte le sue squadre.</p></div><p class="small-note">Fonte: archivio stagionale completo WINPULSE. Ogni media include tutte le partite concluse disponibili fino alla data odierna; non viene applicato un limite alle ultime 5 partite.</p>';
}


const TREND_MARKETS=[
 {id:"o05",label:"Over 0,5 gol",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h+a>=1}},
 {id:"o15",label:"Over 1,5 gol",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h+a>=2}},
 {id:"o25",label:"Over 2,5 gol",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h+a>=3}},
 {id:"o35",label:"Over 3,5 gol",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h+a>=4}},
 {id:"goal",label:"Goal",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h>0&&a>0}},
 {id:"nogoal",label:"No Goal",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h===0||a===0}},
 {id:"ht05",label:"Over 0,5 gol 1° tempo",test:r=>{const h=num(r.ht_home),a=num(r.ht_away);return h===null||a===null?null:h+a>=1}},
 {id:"corner85",label:"Over 8,5 corner",test:r=>{const h=num(r.home_corners),a=num(r.away_corners);return h===null||a===null?null:h+a>=9}},
 {id:"yellow35",label:"Over 3,5 cartellini gialli",test:r=>{const h=num(r.home_yellow),a=num(r.away_yellow);return h===null||a===null?null:h+a>=4}},
 {id:"shots215",label:"Over 21,5 tiri",test:r=>{const h=num(r.home_shots),a=num(r.away_shots);return h===null||a===null?null:h+a>=22}},
 {id:"target75",label:"Over 7,5 tiri in porta",test:r=>{const h=num(r.home_target),a=num(r.away_target);return h===null||a===null?null:h+a>=8}}
];
async function trendIndex(){
 if(state.trendIndex)return state.trendIndex;
 const response=await fetch("./data/teams/index.json",{cache:"no-cache"});
 if(!response.ok)throw Error("Indice delle competizioni non disponibile.");
 state.trendIndex=await response.json();return state.trendIndex;
}
async function trendFetchCsv(slug,kind){
 let response=await fetch("./data/teams/"+slug+"/"+kind+"_2627.csv",{cache:"no-cache"});
 if(!response.ok)response=await fetch(ROOT+"/"+slug+"/"+kind+"_2627.csv",{cache:"no-cache"});
 if(!response.ok)return [];
 return csvAsync(await response.text());
}
async function trendLoadCompetition(name){
 if(state.trendCache[name])return state.trendCache[name];
 const slug=COMPS[name];if(!slug)return null;
 const [results,fixtures]=await Promise.all([trendFetchCsv(slug,"results"),trendFetchCsv(slug,"fixtures")]);
 const playedRows=results.filter(r=>played(r)&&dateKey(r.date)<=romeToday()).sort((a,b)=>dateKey(b.date).localeCompare(dateKey(a.date)));
 const upcoming=fixtures.filter(r=>r.home&&r.away&&dateKey(r.date)>=romeToday()&&isFutureFixture(r)).map(r=>({...r,_competition:name,_played:false})).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
 const entry={name,results:playedRows,fixtures:upcoming};
 state.trendCache[name]=entry;return entry;
}
async function trendLoadMany(names,onProgress=null){
 const output=[],failed=[];let cursor=0,done=0;
 const workers=Array.from({length:Math.min(4,names.length)},async()=>{
  while(cursor<names.length){
   const name=names[cursor++];
   try{const item=await trendLoadCompetition(name);if(item&&item.results.length&&item.fixtures.length)output.push(item);else failed.push({name,error:"Archivio risultati o calendario vuoto"})}
   catch(error){failed.push({name,error:error.message||String(error)});console.warn("Trend Finder · "+name,error)}
   finally{done++;if(onProgress)onProgress(done,names.length,output.length,failed.length)}
  }
 });
 await Promise.all(workers);state.trendLoadErrors=failed;return output;
}
function trendStats(matches,team,isHome,market,limit,venueMode="context"){
 const ordered=matches.filter(played).slice().sort((a,b)=>dateKey(b.date).localeCompare(dateKey(a.date)));
 const rows=(venueMode==="all"?ordered.filter(r=>r.home===team||r.away===team):ordered.filter(r=>isHome?r.home===team:r.away===team)).slice(0,limit);
 const values=rows.map(r=>market.test(r)).filter(v=>v!==null);
 return {hits:values.filter(Boolean).length,sample:values.length,pct:values.length?values.filter(Boolean).length/values.length*100:null};
}
function trendWilsonLowerBound(hits,sample,z=1.96){
 const n=Number(sample),k=Number(hits);
 if(!Number.isFinite(n)||!Number.isFinite(k)||n<=0||k<0||k>n)return null;
 const p=k/n,z2=z*z,den=1+z2/n,center=p+z2/(2*n),margin=z*Math.sqrt((p*(1-p)+z2/(4*n))/n);
 return Math.max(0,(center-margin)/den)*100;
}
function trendSampleLabel(sample){
 if(sample>=15)return "Campione relativamente ampio";
 if(sample>=10)return "Campione intermedio";
 return "Campione limitato";
}
function renderTrendLeagueOptions(container){
 if(!container)return;
 const q=(state.trendLeagueSearch||"").trim().toLocaleLowerCase("it");
 const choices=[{value:"active",label:"Campionato attivo · "+state.competition},{value:"all",label:"Tutti i campionati disponibili ("+(state.trendEligibleCompetitions||Object.keys(COMPS)).length+")"},...(state.trendEligibleCompetitions||Object.keys(COMPS)).slice().sort((x,y)=>x.localeCompare(y,"it")).map(name=>({value:name,label:name}))];
 const filtered=choices.filter(x=>!q||x.label.toLocaleLowerCase("it").includes(q));
 container.innerHTML=filtered.map(x=>'<button type="button" class="trend-league-option '+(x.value===state.trendCompetition?"is-selected":"")+'" data-trend-competition="'+esc(x.value)+'"><span>'+esc(x.label)+'</span>'+(x.value===state.trendCompetition?'<b>✓</b>':'')+'</button>').join("")||'<div class="trend-league-empty">Nessun campionato trovato.</div>';
}
async function renderTrendFinder(c){
 const token=++state.trendRequestToken;
 const selected=state.trendCompetition==="active"?state.competition:state.trendCompetition;
 const heading='<div class="section-head"><div><h2>'+(state.page==="fixturescout"?"WINPULSE FIXTURE SCOUT":"WINPULSE TREND FINDER")+'</h2><p>Scanner delle ricorrenze storiche sulle prossime partite. Frequenze descrittive, non previsioni.</p></div><button class="secondary" id="trendRefresh">↻ Aggiorna</button></div>';
 const index=await trendIndex().catch(error=>{state.trendError=error.message;return null});
 if(token!==state.trendRequestToken||!["trends","fixturescout"].includes(state.page))return;
 const eligible=Object.entries(index?.competitions||{}).filter(([name,m])=>COMPS[name]&&m.available&&m.files?.results&&m.files?.fixtures).map(([name])=>name).sort((a,b)=>a.localeCompare(b,"it"));state.trendEligibleCompetitions=eligible;
 const leagueChoices=[{value:"active",label:"Campionato attivo · "+state.competition},{value:"all",label:"Tutti i campionati disponibili ("+eligible.length+")"},...eligible.map(name=>({value:name,label:name}))];
 const leagueSelected=leagueChoices.find(x=>x.value===state.trendCompetition)||leagueChoices[1];
 const leagueQuery=(state.trendLeagueSearch||"").trim().toLocaleLowerCase("it");
 const leagueOptions=leagueChoices.filter(x=>!leagueQuery||x.label.toLocaleLowerCase("it").includes(leagueQuery)).map(x=>'<button type="button" class="trend-league-option '+(x.value===state.trendCompetition?"is-selected":"")+'" data-trend-competition="'+esc(x.value)+'"><span>'+esc(x.label)+'</span>'+(x.value===state.trendCompetition?'<b>✓</b>':'')+'</button>').join("")||'<div class="trend-league-empty">Nessun campionato trovato.</div>';
 const leaguePicker='<div class="trend-league-picker" id="trendLeaguePicker"><div class="trend-league-current"><div><small>COMPETIZIONE SELEZIONATA</small><strong>'+esc(leagueSelected.label)+'</strong></div><button type="button" id="trendLeagueToggle" aria-expanded="false">Cambia⌄</button></div><div class="trend-league-menu" id="trendLeagueMenu" hidden><input id="trendLeagueSearch" type="search" value="'+esc(state.trendLeagueSearch||"")+'" placeholder="Cerca tra '+eligible.length+' campionati…"><div class="trend-league-options">'+leagueOptions+'</div></div></div>';
 const controls='<div class="panel trend-controls"><div class="trend-filter-grid">'+leaguePicker+'<label>CONTESTO<select id="trendVenueMode"><option value="context" '+(state.trendVenueMode==="context"?"selected":"")+'>Casa / trasferta</option><option value="all" '+(state.trendVenueMode==="all"?"selected":"")+'>Ultime gare, ogni sede</option></select></label><label>ULTIME PARTITE<select id="trendHistory"><option value="5" '+(state.trendHistory===5?"selected":"")+'>5</option><option value="10" '+(state.trendHistory===10?"selected":"")+'>10</option><option value="15" '+(state.trendHistory===15?"selected":"")+'>15</option></select></label><label>CAMPIONE MINIMO<select id="trendMinSample"><option value="5" '+(state.trendMinSample===5?"selected":"")+'>5</option><option value="7" '+(state.trendMinSample===7?"selected":"")+'>7</option><option value="10" '+(state.trendMinSample===10?"selected":"")+'>10</option></select></label><label>FREQUENZA MINIMA<select id="trendThreshold"><option value="60" '+(state.trendThreshold===60?"selected":"")+'>60%</option><option value="70" '+(state.trendThreshold===70?"selected":"")+'>70%</option><option value="80" '+(state.trendThreshold===80?"selected":"")+'>80%</option><option value="90" '+(state.trendThreshold===90?"selected":"")+'>90%</option></select></label><label>MERCATO<select id="trendMarket"><option value="all" '+(state.trendMarket==="all"?"selected":"")+'>Tutti i mercati</option>'+TREND_MARKETS.map(m=>'<option value="'+m.id+'" '+(state.trendMarket===m.id?"selected":"")+'>'+esc(m.label)+'</option>').join("")+'</select></label><label>ORIZZONTE<select id="trendHorizon"><option value="7" '+(state.trendHorizon===7?"selected":"")+'>Prossimi 7 giorni</option></select></label></div><label class="trend-search"><span>⌕</span><input id="trendSearch" type="search" value="'+esc(state.trendSearch)+'" placeholder="Cerca squadra o campionato…"></label><p class="small-note">Il confronto usa le ultime partite concluse in casa per la squadra ospitante e in trasferta per quella ospite. Le osservazioni senza il dato richiesto vengono escluse dal campione.</p></div>';
 c.innerHTML=heading+controls+'<div class="empty trend-loading">Caricamento delle competizioni e analisi delle frequenze storiche…</div>';
 const names=state.trendCompetition==="all"?eligible:(selected&&eligible.includes(selected)?[selected]:[]);
 if(!names.length){c.querySelector(".trend-loading").textContent="Nessun archivio completo disponibile per la competizione selezionata. Prova “Tutti i campionati” oppure aggiorna l’indice.";return}
 const datasets=await trendLoadMany(names,(done,total,loaded,failed)=>{const progress=c.querySelector(".trend-loading");if(progress)progress.textContent="Caricamento archivi: "+done+"/"+total+" campionati · "+loaded+" pronti · "+failed+" senza dati o non raggiungibili…"});
 if(token!==state.trendRequestToken||!["trends","fixturescout"].includes(state.page))return;
 if(!datasets.length){const loading=c.querySelector(".trend-loading");if(loading)loading.textContent="Nessun archivio è stato caricato. Controlla la connessione o prova un singolo campionato e premi Aggiorna.";return}
 const horizonEnd=new Date(romeToday()+"T00:00:00Z");horizonEnd.setUTCDate(horizonEnd.getUTCDate()+Number(state.trendHorizon));
 const future=datasets.flatMap(d=>d.fixtures.filter(f=>dateKey(f.date)<=horizonEnd.toISOString().slice(0,10)).map(f=>({...f,_results:d.results})));
 const candidates=[],trendBase={};
 let trendTick=Date.now();
 for(const fixture of future){
  if(Date.now()-trendTick>40){await new Promise(r=>setTimeout(r,0));trendTick=Date.now()}
  const homeRows=fixture._results.filter(r=>r.home===fixture.home);
  const awayRows=fixture._results.filter(r=>r.away===fixture.away);
  for(const market of TREND_MARKETS.filter(m=>state.trendMarket==="all"||m.id===state.trendMarket)){
   const h=trendStats(fixture._results,fixture.home,true,market,state.trendHistory,state.trendVenueMode);
   const a=trendStats(fixture._results,fixture.away,false,market,state.trendHistory,state.trendVenueMode);
   if(h.sample<state.trendMinSample||a.sample<state.trendMinSample||h.pct===null||a.pct===null)continue;
   h.lowerPct=trendWilsonLowerBound(h.hits,h.sample);a.lowerPct=trendWilsonLowerBound(a.hits,a.sample);
   const baseKey=fixture._competition+"|"+market.id;
   if(!(baseKey in trendBase)){const v=fixture._results.map(r=>market.test(r)).filter(x=>x!==null);trendBase[baseKey]=v.length>=20?v.filter(Boolean).length/v.length:null}
   const base=trendBase[baseKey];
   // Stima che unisce le due squadre e la media del campionato (pesata come 8 partite): i campioni piccoli contano meno.
   const est=base===null?(h.lowerPct+a.lowerPct)/2:100*(h.hits+a.hits+8*base)/(h.sample+a.sample+8);
   const lift=base===null?0:est-100*base;
   if(base!==null&&(base>=0.9||lift<4))continue;
   if(h.pct>=state.trendThreshold&&a.pct>=state.trendThreshold){const cleanFixture={...fixture};delete cleanFixture._results;candidates.push({fixture:cleanFixture,market,h,a,score:est,base:base===null?null:100*base,lift,sampleQuality:trendSampleLabel(Math.min(h.sample,a.sample))})}
  }
 }
 candidates.sort((a,b)=>b.score-a.score||dateKey(a.fixture.date).localeCompare(dateKey(b.fixture.date)));
 state.trendCandidates=candidates;
 const q=state.trendSearch.trim().toLocaleLowerCase("it");
 const filtered=candidates.filter(x=>[x.fixture.home,x.fixture.away,x.fixture._competition].join(" ").toLocaleLowerCase("it").includes(q));
 const totalMatches=future.length,covered=datasets.length;
 const freshness=index?.generatedAt?new Date(index.generatedAt).toLocaleString("it-IT"):"N/D";
 const stale=index?.fresh===false||index?.ageDays>2;
 const warning=(stale?'<div class="notice warn">Attenzione: l’indice della fonte segnala dati non recenti. Controlla la data di aggiornamento prima di usare i risultati.</div>':"")+(state.trendLoadErrors?.length?'<div class="notice warn">Alcuni archivi non sono stati caricati ('+state.trendLoadErrors.length+'). I risultati mostrati riguardano solo le competizioni caricate correttamente.</div>':"");
 const stats='<div class="grid trend-summary"><div class="card"><div class="metric-label">COMPETIZIONI LETTE</div><div class="metric-value">'+covered+'/'+names.length+'</div><div class="metric-foot">Archivi caricati</div></div><div class="card"><div class="metric-label">PARTITE FUTURE</div><div class="metric-value">'+totalMatches+'</div><div class="metric-foot">Entro '+state.trendHorizon+' giorni</div></div><div class="card"><div class="metric-label">TREND TROVATI</div><div class="metric-value">'+filtered.length+'</div><div class="metric-foot">Entrambe le squadre sopra soglia</div></div><div class="card"><div class="metric-label">AGGIORNAMENTO ARCHIVIO</div><div class="metric-value trend-date">'+esc(freshness)+'</div><div class="metric-foot">Indice dati Open Matchday</div></div></div>';
 const homeLabel=state.trendVenueMode==="all"?"CASA · ULTIME GARE, OGNI SEDE":"CASA · ULTIME PARTITE IN CASA";const awayLabel=state.trendVenueMode==="all"?"TRASFERTA · ULTIME GARE, OGNI SEDE":"TRASFERTA · ULTIME PARTITE FUORI";const modeMethod=state.trendVenueMode==="all"?"indipendentemente dalla sede":"nella stessa sede della prossima gara";const cards=filtered.slice(0,80).map(x=>{
  const i=candidates.indexOf(x),f=x.fixture;
  return '<article class="trend-result"><div class="trend-result-top"><span>'+esc(fmtDate(f.date))+' · '+esc(f._competition)+'</span><b>'+x.score.toFixed(0)+'% stima'+(x.base!=null?' · media campionato '+x.base.toFixed(0)+'%':'')+'</b></div><div class="trend-match">'+teamBadge(f.home)+'<strong>'+esc(f.home)+'</strong><span>–</span>'+teamBadge(f.away)+'<strong>'+esc(f.away)+'</strong></div><div class="trend-market">'+esc(x.market.label)+'</div><div class="trend-team-stats"><div><small>'+homeLabel+'</small><b>'+x.h.hits+'/'+x.h.sample+' · '+x.h.pct.toFixed(0)+'% osservati</b><small>Limite prudenziale 95%: '+x.h.lowerPct.toFixed(0)+'%</small></div><div><small>'+awayLabel+'</small><b>'+x.a.hits+'/'+x.a.sample+' · '+x.a.pct.toFixed(0)+'% osservati</b><small>Limite prudenziale 95%: '+x.a.lowerPct.toFixed(0)+'%</small></div></div><p class="small-note">'+x.sampleQuality+' · il limite prudenziale non è una probabilità di vincita.</p><button type="button" class="secondary trend-open" data-trend-open="'+i+'">Apri analisi partita →</button></article>';
 }).join("");
 const noResults='<div class="empty">Nessun trend soddisfa tutti i criteri. Puoi abbassare la frequenza minima, ridurre il campione minimo o ampliare l’orizzonte.</div>';
 c.innerHTML=heading+controls+warning+stats+'<div class="section-head trend-list-head"><div><h2>Trend individuati</h2><p>Visualizzati '+Math.min(filtered.length,80)+' di '+filtered.length+' risultati · frequenze storiche '+(state.trendVenueMode==="all"?"su tutte le sedi":"casa/trasferta")+'</p></div></div><div class="trend-results-grid">'+(cards||noResults)+'</div><p class="small-note">Metodo: ogni squadra viene valutata '+modeMethod+' rispetto alla prossima gara. Il campione indicato esclude le osservazioni senza il dato del mercato. Le frequenze osservate descrivono lo storico e non sono probabilità previste. Il limite prudenziale è il limite inferiore dell’intervallo di Wilson al 95%, usato per evidenziare l’incertezza del campione; non è una probabilità di vincita. I risultati sono ordinati usando la media dei due limiti prudenziali, non la sola frequenza grezza. Fonte: Open Matchday. Aggiornamento archivio: '+esc(freshness)+'.</p>';
}

function persistTicket(){try{localStorage.setItem("winpulse-ticket",JSON.stringify(state.ticket))}catch{}}
function readSavedSlips(){return readWpStore("winpulse-saved-slips")}
function saveCurrentTicket(){if(!state.ticket.length)return false;const rows=readSavedSlips(),picks=state.ticket.map(x=>({...x}));rows.unshift({id:"slip-"+Date.now(),createdAt:new Date().toISOString(),status:"pending",selections:picks});return writeWpStore("winpulse-saved-slips",rows.slice(0,200))}
function renderTicketArchive(c){const rows=readSavedSlips();c.innerHTML='<div class="section-head"><div><h2>Archivio schedine salvate</h2><p>Quote e selezioni conservate al momento del salvataggio.</p></div></div>'+(rows.length?rows.map((x,i)=>'<article class="panel"><div class="section-head"><div><h3>Schedina '+(rows.length-i)+'</h3><p>'+new Date(x.createdAt).toLocaleString("it-IT")+' · '+x.selections.length+' selezioni</p></div><strong class="'+(x.status==="won"?"status-won-text":x.status==="lost"?"status-lost-text":"")+'">'+(x.status==="won"?"VINTA":x.status==="lost"?"PERSA":"IN ATTESA")+'</strong></div><div class="fixture-list">'+x.selections.map(p=>'<div class="fixture"><div><b>'+esc(p.home)+' – '+esc(p.away)+'</b><small>'+esc(p.market)+' · quota '+(Number(p.odd)>1?Number(p.odd).toFixed(2):"N/D")+'</small></div></div>').join("")+'</div><div class="actions"><button class="secondary" data-slip-status="won" data-slip-id="'+esc(x.id)+'">Segna vinta</button><button class="secondary" data-slip-status="lost" data-slip-id="'+esc(x.id)+'">Segna persa</button><button class="secondary" data-slip-status="pending" data-slip-id="'+esc(x.id)+'">In attesa</button></div></article>').join(""):'<div class="empty">Nessuna schedina salvata. Componi una schedina e premi “Salva nello storico”.</div>')+'<p class="small-note">Archivio locale al dispositivo/browser: non ancora sincronizzato tra telefoni.</p>'}
function livePick(obj,paths,fallback=""){
 for(const path of paths){let v=obj;for(const key of path.split("."))v=v?.[key];if(v!==undefined&&v!==null&&v!=="")return v}
 return fallback;
}
function liveStatus(m){
 const raw=String(livePick(m,["status_text","status","state","status_short","fixture.status.long","fixture.status.short"],"")).toLowerCase();
 if(m.is_live===true||/live|in.?play|1h|2h|half|progress|extra.?time|penalt/.test(raw))return "live";
 if(/finish|full.?time|ft\b|ended|complete|after.?penalt/.test(raw))return "finished";
 return "scheduled";
}
function liveTeam(m,side){
 return livePick(m,[side,side+"_team",side+"_name",side+".name",side+".team.name",side+"_team.name",side+"_team.name"],"Squadra N/D");
}
function liveScore(m,side){
 const direct=livePick(m,[side+"_score","score_"+side,side+".score",side+"_goals","score."+side,side+"_team.score"],null);
 if(direct!==null)return direct;
 const score=livePick(m,["score","scores","result"],null);
 if(Array.isArray(score))return score[side==="home"?0:1]??"–";
 if(score&&typeof score==="object")return livePick(score,[side,side+"_score",side+".total",side+"_team"],"–");
 return "–";
}
function liveCompetition(m){return livePick(m,["competition","league","tournament","competition.name","league.name","tournament.name","category.name"],"Competizione N/D")}
function liveTeamBadge(m,side,name){const url=livePick(m,[side+"_logo",side+".logo",side+"_team.logo"],"");return String(url).startsWith("https://")?'<span class="team-badge has-logo"><img loading="lazy" decoding="async" src="'+esc(url)+'" alt=""></span>':teamBadge(name)}
function liveMinute(m){return livePick(m,["live_minute","minute","elapsed","time.elapsed","time.minute","period","status_text"],"")}
function liveDate(m){return livePick(m,["date","time","start_at","start_time","kickoff","datetime","fixture.date","scheduled_at"],"")}
function liveDetails(m){
 const parts=[];
 const events=livePick(m,["events","incidents","timeline"],[]);
 if(Array.isArray(events)&&events.length)parts.push('<div class="live-detail-group"><b>Eventi</b>'+events.slice(0,12).map(e=>'<div class="live-detail-line"><span>'+esc(livePick(e,["time.elapsed","minute","time","elapsed"],""))+'</span><span>'+esc(livePick(e,["type","detail","name","event"],"Evento"))+'</span><strong>'+esc(livePick(e,["player.name","player","participant.name","team.name"],""))+'</strong></div>').join("")+'</div>');
 const stats=livePick(m,["statistics","stats","match_statistics"],null);
 if(Array.isArray(stats)&&stats.length)parts.push('<div class="live-detail-group"><b>Statistiche disponibili</b>'+stats.slice(0,20).map(s=>'<div class="live-detail-line"><span>'+esc(livePick(s,["name","type","label"],"Statistica"))+'</span><strong>'+esc(livePick(s,["home","home_value","value.home","values.0"],"N/D"))+'</strong><strong>'+esc(livePick(s,["away","away_value","value.away","values.1"],"N/D"))+'</strong></div>').join("")+'</div>');
 else if(stats&&typeof stats==="object")parts.push('<div class="live-detail-group"><b>Statistiche disponibili</b>'+Object.entries(stats).slice(0,20).map(([k,v])=>'<div class="live-detail-line"><span>'+esc(k.replace(/_/g," "))+'</span><strong>'+esc(typeof v==="object"?JSON.stringify(v):v)+'</strong></div>').join("")+'</div>');
 const lineups=livePick(m,["lineups","formations"],null);
 if(lineups)parts.push('<div class="live-detail-group"><b>Formazioni</b><pre>'+esc(JSON.stringify(lineups,null,2).slice(0,1800))+'</pre></div>');
 return parts.join("")||'<p class="small-note">Dettagli, eventi e statistiche non forniti dal servizio per questa partita.</p>';
}
function renderLiveScores(c){
 if(state.liveTimer)clearInterval(state.liveTimer);
 const filter=state.liveFilter||"live",league=state.liveLeague||"all",search=state.liveSearch||"";
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / LIVE MATCH CENTER</div><h2>Risultati in diretta</h2><p>Partite in corso, programma e risultati conclusi. Aggiornamento automatico ogni 60 secondi.</p></div><button class="secondary" id="liveReload">↻ Aggiorna</button></div><div class="live-statusline"><span class="live-pulse"></span><b>Connessione al fornitore</b><span id="liveLastUpdate">Caricamento…</span></div><div class="empty">Recupero eventi…</div>';
 const load=async()=>{
  const reload=$("#liveReload");if(reload){reload.disabled=true;reload.textContent="Aggiornamento…"}
  try{
   const response=await fetch("./api/live-scores",{cache:"no-store"});
   const data=await response.json().catch(()=>({}));
   if(!response.ok)throw Error(data.error||"Feed live non disponibile");
   state.liveMatches=Array.isArray(data.matches)?data.matches:[];
   state.liveFetchedAt=data.fetchedAt||new Date().toISOString();
   state.liveError=null;
  }catch(error){state.liveError=error.message}
  if(state.page==="live")draw();
 };
 const draw=()=>{
  const rows=state.liveMatches||[];
  const comps=[...new Set(rows.map(liveCompetition))].sort((a,b)=>a.localeCompare(b,"it"));
  const normalized=rows.map((m,i)=>({m,i,status:liveStatus(m),home:liveTeam(m,"home"),away:liveTeam(m,"away"),competition:liveCompetition(m)}));
  const liveCount=normalized.filter(x=>x.status==="live").length;
  const filtered=normalized.filter(x=>(filter==="all"||x.status===filter)&&(league==="all"||x.competition===league)&&[x.home,x.away,x.competition,liveDate(x.m)].join(" ").toLocaleLowerCase("it").includes(search.toLocaleLowerCase("it")));
  const liveRank={live:0,scheduled:1,finished:2};filtered.sort((a,b)=>(liveRank[a.status]??9)-(liveRank[b.status]??9)||String(liveDate(a.m)).localeCompare(String(liveDate(b.m))));
  const cards=filtered.map(({m,status,home,away,competition},i)=>{
   const hs=liveScore(m,"home"),as=liveScore(m,"away"),minute=liveMinute(m);
   const date=liveDate(m),dateLabel=date?new Date(date).toLocaleString("it-IT",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit"}):"Orario N/D";
   const stateLabel=status==="live"?(minute||"IN CORSO"):status==="finished"?"TERMINATA":(livePick(m,["status_text","status","state"],"PROGRAMMATA"));
   const score=status==="scheduled"?"–":String(hs)+" – "+String(as);
   return '<article class="panel live-match-card"><div class="live-match-top"><span class="live-competition">'+esc(competition)+'</span><span class="live-state '+(status==="live"?"is-live":status==="finished"?"is-finished":"is-scheduled")+'">'+(status==="live"?'<i></i>':'')+esc(stateLabel)+'</span></div><div class="live-match-main"><div class="live-team">'+liveTeamBadge(m,"home",home)+'<b>'+esc(home)+'</b></div><div class="live-match-score"><strong>'+esc(score)+'</strong><small>'+esc(dateLabel)+'</small></div><div class="live-team away">'+liveTeamBadge(m,"away",away)+'<b>'+esc(away)+'</b></div></div><details class="live-match-details"><summary>Dettagli disponibili <span>＋</span></summary>'+liveDetails(m)+(String(livePick(m,["url"],"")).startsWith("/")?'<p><a href="https://sportscore.com'+esc(livePick(m,["url"],""))+'" target="_blank" rel="noopener noreferrer">Apri scheda completa su SportScore ↗</a></p>':"")+'</details></article>';
  }).join("");
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / LIVE MATCH CENTER</div><h2>Risultati in diretta</h2><p>Partite live, calendario e risultati finali del fornitore esterno.</p></div><button class="secondary" id="liveReload">↻ Aggiorna</button></div><div class="live-statusline"><span class="live-pulse"></span><b>'+liveCount+' partite in corso</b><span>Ultimo aggiornamento: '+(state.liveFetchedAt?new Date(state.liveFetchedAt).toLocaleTimeString("it-IT"):"N/D")+'</span><span class="live-auto-label">AUTO · 60 SEC</span></div><div class="live-toolbar"><div class="live-tabs">'+[["live","In diretta"],["scheduled","Programmate"],["finished","Terminate"],["all","Tutte"]].map(([v,l])=>'<button class="'+(filter===v?"active":"")+'" data-live-filter="'+v+'">'+l+'</button>').join("")+'</div><label>Campionato<select id="liveLeague"><option value="all">Tutti i campionati</option>'+comps.map(x=>'<option value="'+esc(x)+'" '+(league===x?"selected":"")+'>'+esc(x)+'</option>').join("")+'</select></label><label class="live-search">Cerca squadra<input id="liveSearch" type="search" value="'+esc(search)+'" placeholder="Nome squadra…"></label></div>'+(state.liveError?'<div class="notice warn">Aggiornamento non riuscito: '+esc(state.liveError)+'. Mostro gli ultimi dati ricevuti, se disponibili.</div>':"")+(cards?'<div class="live-match-list">'+cards+'</div>':'<div class="empty">'+(filter==="live"?"Nessuna partita in diretta restituita in questo momento.":"Nessun evento trovato con i filtri selezionati.")+'</div>')+'<p class="small-note">Fonte: <a href="https://sportscore.com/" target="_blank" rel="noopener noreferrer">SportScore</a>. I dettagli vengono mostrati soltanto quando forniti dalla fonte. La copertura e i tempi di aggiornamento possono variare.</p>';
  c.querySelectorAll("[data-live-filter]").forEach(b=>b.addEventListener("click",()=>{state.liveFilter=b.dataset.liveFilter;renderLiveScores(c)}));
  const select=$("#liveLeague");if(select)select.addEventListener("change",()=>{state.liveLeague=select.value;renderLiveScores(c)});
  const input=$("#liveSearch");if(input)input.addEventListener("input",()=>{state.liveSearch=input.value;const pos=input.selectionStart;draw();const next=$("#liveSearch");next?.focus();next?.setSelectionRange(pos,pos)});
  $("#liveReload")?.addEventListener("click",load);
 };
 load().then(()=>{if(state.page==="live"&&!state.liveTimer)state.liveTimer=setInterval(()=>{if(state.page==="live")load();else{clearInterval(state.liveTimer);state.liveTimer=null}},60000)});
 if(state.liveMatches)draw();
}
async function csvAsync(text,chunkSize=16384){
 const output=[];let row=[],value="",quoted=false,headers=null,lastYield=0;
 const pushRow=()=>{
  row.push(value.replace(/\r$/,""));value="";
  if(!headers){headers=row;row=[];return}
  if(row.some(cell=>cell!=="")){
   const item={};for(let j=0;j<headers.length;j++)item[headers[j]]=(row[j]??"").trim();
   output.push(item);
  }
  row=[];
 };
 for(let i=0;i<text.length;i++){
  const c=text[i];
  if(quoted){
   if(c==='"'&&text[i+1]==='"'){value+='"';i++}
   else if(c==='"')quoted=false;
   else value+=c;
  }else if(c==='"')quoted=true;
  else if(c===","){row.push(value);value=""}
  else if(c==="\n")pushRow();
  else value+=c;
  if(i-lastYield>=chunkSize){lastYield=i;await new Promise(resolve=>setTimeout(resolve,0))}
 }
 if(value||row.length)pushRow();
 return output;
}
function csv(text){const rows=[];let row=[],v="",q=false;for(let i=0;i<text.length;i++){const c=text[i];if(q){if(c==='"'&&text[i+1]==='"'){v+='"';i++}else if(c==='"')q=false;else v+=c}else if(c==='"')q=true;else if(c===","){row.push(v);v=""}else if(c==="\n"){row.push(v.replace(/\r$/,""));if(row.some(x=>x!==""))rows.push(row);row=[];v=""}else v+=c}if(v||row.length){row.push(v);rows.push(row)}const heads=rows.shift()||[];return rows.map(r=>Object.fromEntries(heads.map((h,i)=>[h,(r[i]??"").trim()])));}
function num(x){if(x===null||x===undefined||String(x).trim()==="")return null;const n=Number(x);return Number.isFinite(n)?n:null}
function fmtDate(x){if(!x)return "Data N/D";const d=new Date(x);return isNaN(d)?"Data N/D":d.toLocaleDateString("it-IT",{day:"2-digit",month:"short",year:"numeric",timeZone:"UTC"})}
function played(r){return num(r.ft_home)!==null&&num(r.ft_away)!==null}
function fetchTimeout(url,opts={},ms=15000){const c=new AbortController(),t=setTimeout(()=>c.abort(),ms);return fetch(url,{...opts,signal:c.signal}).finally(()=>clearTimeout(t))}
async function load(kind,comp=state.competition){
 const key=comp+":"+kind;if(state.cache[key])return state.cache[key];
 const slug=COMPS[comp],localUrl="./data/teams/"+slug+"/"+kind+"_2627.csv";
 let res=await fetchTimeout(localUrl,{cache:"no-cache"}).catch(()=>({ok:false,status:0}));
 if(!res.ok)res=await fetchTimeout(`${ROOT}/${slug}/${kind}_2627.csv`,{cache:"no-cache"},20000).catch(()=>fetchTimeout(`${ROOT}/${slug}/${kind}_2627.csv`,{cache:"no-cache"},25000));
 if(res.status===404)return [];
 if(!res.ok)throw Error("Fonte non disponibile (HTTP "+res.status+")");
 const data=csv(await res.text());state.cache[key]=data;return data
}
async function sourceLastUpdated(){
 try{
  const response=await fetch("./data/teams/index.json",{cache:"no-cache"});
  if(!response.ok)throw Error("indice archivio non disponibile");
  const index=await response.json(),meta=index?.competitions?.[state.competition];
  const date=index?.sourceUpdatedAt?new Date(index.sourceUpdatedAt):null;
  const archiveDate=index?.generatedAt?new Date(index.generatedAt):null;
  return {date:date&&!Number.isNaN(date.getTime())?date:null,archiveDate:archiveDate&&!Number.isNaN(archiveDate.getTime())?archiveDate:null,fresh:!!index.fresh,ageDays:index.ageDays,available:!!meta?.available,stale:!!meta?.stale,latestMatchDate:meta?.latestMatchDate||null}
 }catch{return {date:null,fresh:false,ageDays:null,available:false,stale:true}}
}
async function loadCompetition(){
 const comp=state.competition,ticket=(state.compTicket=(state.compTicket||0)+1);
 setNotice("Carico "+comp+"…");
 try{
  const [r,f,source]=await Promise.all([load("results",comp),load("fixtures",comp),sourceLastUpdated()]);
  // Se nel frattempo è stato scelto un altro campionato, questi dati non servono più.
  if(ticket!==state.compTicket||comp!==state.competition)return;
  state.results=r.filter(x=>played(x)&&dateKey(x.date)<=romeToday());state.fixtures=f;state.table=makeTable(state.results);state.updated=source.archiveDate||source.date;state.sourceStatus=source;
  const archiveLabel=source.archiveDate?source.archiveDate.toLocaleString("it-IT"):"non verificato";
  const sourceLabel=source.date?source.date.toLocaleString("it-IT"):"non verificato";
  $("#updated").textContent="Archivio sincronizzato "+archiveLabel+" · fonte dati "+sourceLabel+" · "+(source.stale||!source.fresh?"da verificare":"dati fonte recenti");
  populateMatches();
  const freshness=source.stale||!source.fresh?" ATTENZIONE: dati della fonte non recenti o non verificati.":"";
  setNotice(`Archivio WINPULSE: ${state.results.length} risultati conclusi e ${f.length} righe di calendario. Ultima sincronizzazione archivio: ${archiveLabel}. Ultima pubblicazione Open Matchday: ${sourceLabel}.`+freshness,source.stale||!source.fresh);
  render()
 }catch(e){if(ticket!==state.compTicket)return;state.results=[];state.fixtures=[];state.table=[];state.updated=null;$("#updated").textContent="Dati non aggiornati";setNotice("Non riesco a leggere "+comp+(e.name==="AbortError"?" (connessione lenta)":": "+e.message)+". Riprova con Aggiorna o scegli un altro campionato.",true);render()}
}
function setNotice(t,w=false){const n=$("#notice");n.textContent=t;n.className="notice"+(w?" warn":"")}
function makeTable(rows){const t={};for(const r of rows){const h=r.home,a=r.away,hg=num(r.ft_home),ag=num(r.ft_away);if(!h||!a||hg===null||ag===null)continue;for(const team of [h,a])t[team]??={team,PG:0,V:0,N:0,P:0,GF:0,GS:0,Pt:0};const x=t[h],y=t[a];x.PG++;y.PG++;x.GF+=hg;x.GS+=ag;y.GF+=ag;y.GS+=hg;if(hg>ag){x.V++;y.P++;x.Pt+=3}else if(hg<ag){y.V++;x.P++;y.Pt+=3}else{x.N++;y.N++;x.Pt++;y.Pt++}}return Object.values(t).map(x=>({...x,DR:x.GF-x.GS})).sort((a,b)=>b.Pt-a.Pt||b.DR-a.DR||b.GF-a.GF||a.team.localeCompare(b.team))}
function dateKey(value){const raw=String(value??"").trim();if(/^\d{4}-\d{2}-\d{2}/.test(raw))return raw.slice(0,10);const it=raw.match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/);if(it)return it[3]+"-"+it[2].padStart(2,"0")+"-"+it[1].padStart(2,"0");const d=new Date(raw);return Number.isNaN(d.getTime())?raw.slice(0,10):d.toISOString().slice(0,10)}
const ROME_CLOCK_FMT=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"});
function romeClock(){const parts=ROME_CLOCK_FMT.formatToParts(new Date());return Object.fromEntries(parts.filter(p=>p.type!=="literal").map(p=>[p.type,p.value]))}
function romeToday(){const n=romeClock();return n.year+"-"+n.month+"-"+n.day}
function autoDateChoices(){
 const base=new Date(romeToday()+"T00:00:00Z");
 return Array.from({length:7},(_,i)=>{
  const d=new Date(base);d.setUTCDate(d.getUTCDate()+i);
  const key=d.toISOString().slice(0,10);
  const label=new Intl.DateTimeFormat("it-IT",{timeZone:"UTC",weekday:"short",day:"2-digit",month:"short"}).format(d);
  return {key,label,i};
 });
}
function fixtureKickoffPassed(r){const now=romeClock(),day=dateKey(r.date),today=romeToday();if(day<today)return true;if(day>today)return false;const raw=String(r.time||r.kickoff||r.start_time||r.startTime||"").trim();const match=raw.match(/(?:^|T|\s)([01]?\d|2[0-3])[:.]([0-5]\d)/);if(!match)return true;const kickoff=Number(match[1])*60+Number(match[2]),current=Number(now.hour)*60+Number(now.minute);return current>=kickoff}
// Finestra operativa unica: oggi + i prossimi 6 giorni (7 giorni di calendario).
// Nessun modulo di analisi deve proporre incontri oltre questa finestra.
function isWithinFixtureWindow(r){
 const day=dateKey(r.date),today=romeToday();
 if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||day<today)return false;
 const limit=new Date(today+"T00:00:00Z");
 if(Number.isNaN(limit.getTime()))return false;
 limit.setUTCDate(limit.getUTCDate()+6);
 const last=limit.toISOString().slice(0,10);
 return day<=last;
}
// Minuti mancanti al calcio d'inizio di una partita di oggi (ora di Roma); null se l'orario non è noto.
function minutesToKickoff(r){if(dateKey(r.date)!==romeToday())return null;const raw=String(r.time||r.kickoff||r.start_time||r.startTime||"").trim();const m=raw.match(/(?:^|T|\s)([01]?\d|2[0-3])[:.]([0-5]\d)/);if(!m)return null;const now=romeClock();return Number(m[1])*60+Number(m[2])-(Number(now.hour)*60+Number(now.minute))}
function isFutureFixture(r){return !played(r)&&isWithinFixtureWindow(r)&&!fixtureKickoffPassed(r)}
function populateMatches(){const playedKeys=new Set(state.results.map(r=>[dateKey(r.date),String(r.home||"").trim().toLocaleLowerCase(),String(r.away||"").trim().toLocaleLowerCase()].join("|")));const clock=romeClock(),today=clock.year+"-"+clock.month+"-"+clock.day;const rows=state.fixtures.filter(r=>{const k=[dateKey(r.date),String(r.home||"").trim().toLocaleLowerCase(),String(r.away||"").trim().toLocaleLowerCase()].join("|");return dateKey(r.date)>=today&&!playedKeys.has(k)&&isFutureFixture(r)}).map(r=>({...r,_played:false})).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));const s=$("#matchSelect");s.innerHTML='<option value="">Seleziona una partita</option>'+rows.map((r,i)=>`<option value="${i}">${fmtDate(r.date)} · ${esc(r.home)} – ${esc(r.away)}</option>`).join("");s.dataset.rows=JSON.stringify(rows);state.allMatches=rows}
function matchOptions(){return (state.allMatches||[]).filter(isFutureFixture)}
function poisson(l,k){return Math.exp(-l)*Math.pow(l,k)/fact(k)}function fact(n){let a=1;for(let i=2;i<=n;i++)a*=i;return a}
function addComplementMarkets(markets,marketSamples,pairs){const existing=new Set(markets.map(x=>x[0]));for(const [over,under] of pairs){const found=markets.find(x=>x[0]===over);if(found&&!existing.has(under)){markets.push([under,Math.max(0,Math.min(100,100-found[1]))]);marketSamples[under]=marketSamples[over];existing.add(under)}}return markets}
// Attach PitchAPI team xG to Open Matchday rows (same date, teams matched by name/alias).
function attachTeamXg(rows,xgRows,comp){
 const list=comp?(xgRows||[]).filter(x=>x.competition===(PITCH_COMP_ALIAS[comp]||comp)):(xgRows||[]);
 if(!list.length)return 0;
 const squads=[...new Set(list.flatMap(x=>[x.home,x.away]))],byKey=new Map(list.map(x=>[x.date+"|"+x.home+"|"+x.away,x])),cache=new Map();
 const team=n=>{if(!cache.has(n))cache.set(n,pitchFindTeam(n,squads));return cache.get(n)};
 let n=0;
 for(const r of rows){if(r._xgChecked)continue;r._xgChecked=true;const h=team(r.home),a=team(r.away);if(!h||!a)continue;const d=String(r.date||"").slice(0,10);
  let x=byKey.get(d+"|"+h+"|"+a);
  if(!x){const prev=new Date(new Date(d).getTime()-86400000).toISOString().slice(0,10),next=new Date(new Date(d).getTime()+86400000).toISOString().slice(0,10);x=byKey.get(prev+"|"+h+"|"+a)||byKey.get(next+"|"+h+"|"+a)}
  if(x){r.xg_home=String(x.xg[0]);r.xg_away=String(x.xg[1]);n++}}
 return n;
}
// Pull over-confident probabilities toward 50% (temperature fitted weekly by scripts/tune_model.mjs),
// then re-normalise three-way markets so they still sum to 100%.
function calibrateProb(p,T=MODEL_PARAMS.temperature||1){if(T===1)return p;const q=Math.min(.999,Math.max(.001,p/100));return 100/(1+Math.exp(-T*Math.log(q/(1-q))))}
function calibrateMarketList(rows,get,set,skip,T=MODEL_PARAMS.temperature||1){
 if(T===1)return rows;
 const by=new Map();for(const r of rows){if(skip&&skip(r))continue;set(r,calibrateProb(get(r),T));by.set(r.name??r[0],r)}
 const val=n=>by.has(n)?get(by.get(n)):null;
 const triples=[["1","X","2"],["1T 1","1T X","1T 2"],["2T 1","2T X","2T 2"],["Più gol nel 1° tempo","Più gol nel 2° tempo","Stessi gol nei due tempi"]];
 for(const h of ["-2","-1","+1","+2"])triples.push(["Handicap casa "+h+" · 1","Handicap casa "+h+" · X","Handicap casa "+h+" · 2"]);
 for(const t of triples){const v=t.map(val);if(v.some(x=>x===null))continue;const sum=v.reduce((a,b)=>a+b,0);if(sum>0)t.forEach((n,i)=>set(by.get(n),100*v[i]/sum))}
 for(const pre of ["","1T ","2T "]){const one=val(pre+"1"),x=val(pre+"X"),two=val(pre+"2");if(one===null||x===null||two===null)continue;
  for(const [n,v] of [[pre+"1X",one+x],[pre+"X2",x+two],[pre+"12",one+two]])if(by.has(n))set(by.get(n),v)}
 return rows;
}
// ===== Modello + mercato: le quote medie dei bookmaker entrano nei gol attesi =====
// Find the expected goals (home, away) whose Poisson score matrix best reproduces the
// bookmakers' de-margined 1X2 and Over 2.5, then blend them with the model's own values.
function marketImplied(row){
 const h=num(row.home_odds),d=num(row.draw_odds),a=num(row.away_odds),o=num(row.over25),b=num(row.btts_yes);
 if(!(h>1&&d>1&&a>1))return null;
 const m=1/h+1/d+1/a;if(!(m>1&&m<1.25))return null;
 const m2=Math.pow(m,.66);
 return {p1:1/h/m,px:1/d/m,p2:1/a/m,over25:o>1?Math.min(.97,1/o/m2):null,btts:b>1?Math.min(.97,1/b/m2):null,books:num(row.n_books)||null};
}
function fitLambdas(target){
 const N=10,fact=[1,1,2,6,24,120,720,5040,40320,362880];
 const pois=(l,k)=>Math.exp(-l)*Math.pow(l,k)/fact[k];
 const err=(lh,la)=>{let p1=0,px=0,p2=0,ov=0,gg=0;const ph=[],pa=[];for(let k=0;k<N;k++){ph[k]=pois(lh,k);pa[k]=pois(la,k)}
  for(let i=0;i<N;i++)for(let j=0;j<N;j++){const p=ph[i]*pa[j];if(i>j)p1+=p;else if(i===j)px+=p;else p2+=p;if(i+j>2)ov+=p;if(i&&j)gg+=p}
  let e=(p1-target.p1)**2+(px-target.px)**2+(p2-target.p2)**2;if(target.over25!=null)e+=(ov-target.over25)**2;if(target.btts!=null)e+=.5*(gg-target.btts)**2;return e};
 let best=[1.3,1.1],be=Infinity;
 for(let lh=.2;lh<=3.6;lh+=.1)for(let la=.2;la<=3.2;la+=.1){const e=err(lh,la);if(e<be){be=e;best=[lh,la]}}
 const [h0,a0]=best;
 for(let lh=Math.max(.1,h0-.1);lh<=h0+.1;lh+=.01)for(let la=Math.max(.1,a0-.1);la<=a0+.1;la+=.01){const e=err(lh,la);if(e<be){be=e;best=[lh,la]}}
 return {lh:best[0],la:best[1],error:be};
}
function blendWithMarket(model,implied,weight=MODEL_PARAMS.marketWeight){
 if(!model?.ok||!implied||!(weight>0))return model;
 const fit=fitLambdas(implied);if(!(fit.error<.01))return model;
 const w=Math.max(0,Math.min(1,weight)),lh=(1-w)*model.lh+w*fit.lh,la=(1-w)*model.la+w*fit.la;
 const out={...model,lh,la,market:{...implied,lh:fit.lh,la:fit.la,weight:w},modelLh:model.lh,modelLa:model.la};
 if(model.lh1!=null)out.lh1=model.lh1*lh/model.lh;if(model.la1!=null)out.la1=model.la1*la/model.la;
 return out;
}
const MODEL_PARAMS={xgWeight:0.6,halfLifeDays:120,goalScale:1,drawBoost:0,temperature:1,marketWeight:0.6};
function estimate(home,away,history=state.results){
 if(state.teamXg&&history.length&&!history[history.length-1]._xgChecked)attachTeamXg(history,state.teamXg);
 const hm=history.filter(r=>r.home===home&&played(r)),am=history.filter(r=>r.away===away&&played(r));
 if(hm.length<1||am.length<1)return{ok:false,reason:"Storico insufficiente: serve almeno una gara conclusa in casa e una in trasferta per ciascuna squadra."};
 const avg=(rows,key)=>{const vals=rows.map(r=>num(r[key])).filter(v=>v!==null);return vals.length?vals.reduce((x,y)=>x+y,0)/vals.length:null};
 const leagueH=avg(history,"ft_home"),leagueA=avg(history,"ft_away");
 if(!leagueH||!leagueA)return{ok:false,reason:"Medie del campionato non disponibili."};
 // Each match counts with a weight that halves every MODEL_PARAMS.halfLifeDays (recent form matters more),
 // and goals are blended with expected goals (xG) when PitchAPI data is attached to the row.
 const day=r=>String(r.date||"").slice(0,10),refDay=history.reduce((m,r)=>{const d=day(r);return d>m?d:m},"");
 const ageW=r=>{const hl=MODEL_PARAMS.halfLifeDays;if(!hl||!refDay)return 1;const days=(new Date(refDay)-new Date(day(r)))/86400000;return Number.isFinite(days)?Math.pow(.5,Math.max(0,days)/hl):1};
 const xgKey={ft_home:"xg_home",ft_away:"xg_away"};
 const val=(r,key)=>{const g=num(r[key]);if(g===null)return null;const x=num(r[xgKey[key]]);return x===null?g:MODEL_PARAMS.xgWeight*x+(1-MODEL_PARAMS.xgWeight)*g};
 const shrink=(rows,key,prior)=>{let sw=0,sv=0;for(const r of rows){const v=val(r,key);if(v===null)continue;const w=ageW(r);sw+=w;sv+=w*v}return sw>0?(sv+3*prior)/(sw+3):null};
 const h={scored:shrink(hm,"ft_home",leagueH),conceded:shrink(hm,"ft_away",leagueA)},a={scored:shrink(am,"ft_away",leagueA),conceded:shrink(am,"ft_home",leagueH)};
 if([h.scored,h.conceded,a.scored,a.conceded].some(v=>v===null))return{ok:false,reason:"Dati gol insufficienti per una delle due squadre."};
 const lh=Math.max(.15,Math.min(4.5,leagueH*(h.scored/leagueH)*(a.conceded/leagueH)*(MODEL_PARAMS.goalScale||1)));
 const la=Math.max(.15,Math.min(4.5,leagueA*(a.scored/leagueA)*(h.conceded/leagueA)*(MODEL_PARAMS.goalScale||1)));
 let lh1=null,la1=null;
 let p1=0,px=0,p2=0,o05=0,o15=0,o25=0,o35=0,gg=0,mass=0;
 const db=MODEL_PARAMS.drawBoost||0;
 for(let i=0;i<12;i++)for(let j=0;j<12;j++){const p=poisson(lh,i)*poisson(la,j)*(i===j?1+db:1);mass+=p;if(i>j)p1+=p;else if(i===j)px+=p;else p2+=p;if(i+j>=1)o05+=p;if(i+j>=2)o15+=p;if(i+j>=3)o25+=p;if(i+j>=4)o35+=p;if(i>0&&j>0)gg+=p}
 const markets=[["1",p1],["X",px],["2",p2],["1X",p1+px],["X2",px+p2],["12",p1+p2],["Over 0.5",o05],["Over 1.5",o15],["Over 2.5",o25],["Over 3.5",o35],["Goal",gg],["No Goal",mass-gg]].map(([name,value])=>[name,100*value/mass]);const marketSamples={};for(const [name] of markets)marketSamples[name]=Math.min(hm.length,am.length);addComplementMarkets(markets,marketSamples,[["Over 0.5","Under 0.5"],["Over 1.5","Under 1.5"],["Over 2.5","Under 2.5"],["Over 3.5","Under 3.5"]]);
 const htHome=hm.map(r=>num(r.ht_home)).filter(v=>v!==null),htAway=am.map(r=>num(r.ht_away)).filter(v=>v!==null);
 if(htHome.length>=1&&htAway.length>=1){
  const htPriorH=avg(history,"ht_home")??lh*.44,htPriorA=avg(history,"ht_away")??la*.44;
  lh1=Math.min(lh*.95,(htHome.reduce((x,y)=>x+y,0)+3*htPriorH)/(htHome.length+3));la1=Math.min(la*.95,(htAway.reduce((x,y)=>x+y,0)+3*htPriorA)/(htAway.length+3));
  let h1=0,hx=0,h2=0,hgg=0,hO05=0,hO15=0,hO25=0,hmass=0;
  for(let i=0;i<10;i++)for(let j=0;j<10;j++){
   const p=poisson(lh1,i)*poisson(la1,j);hmass+=p;
   if(i>j)h1+=p;else if(i===j)hx+=p;else h2+=p;
   if(i>0&&j>0)hgg+=p;if(i+j>=1)hO05+=p;if(i+j>=2)hO15+=p;if(i+j>=3)hO25+=p;
  }
  const norm=100/hmass,firstHalf=[
   ["1T 1",h1*norm],["1T X",hx*norm],["1T 2",h2*norm],
   ["1T 1X",(h1+hx)*norm],["1T X2",(hx+h2)*norm],["1T 12",(h1+h2)*norm],
   ["1T Over 0.5",hO05*norm],["1T Under 0.5",(hmass-hO05)*norm],["1T Over 1.5",hO15*norm],["1T Under 1.5",(hmass-hO15)*norm],["1T Over 2.5",hO25*norm],["1T Under 2.5",(hmass-hO25)*norm],
   ["1T Goal",hgg*norm],["1T No Goal",(hmass-hgg)*norm]
  ];
  markets.push(...firstHalf);for(const [name] of firstHalf)marketSamples[name]=Math.min(htHome.length,htAway.length);
 }
 const metricDefs=[
  {label:"Over 7.5 corner",keys:["home_corners","away_corners"],threshold:8},
  {label:"Over 8.5 corner",keys:["home_corners","away_corners"],threshold:9},
  {label:"Over 9.5 corner",keys:["home_corners","away_corners"],threshold:10},
  {label:"Over 10.5 corner",keys:["home_corners","away_corners"],threshold:11},
  {label:"Over 19.5 tiri",keys:["home_shots","away_shots"],threshold:20},
  {label:"Over 21.5 tiri",keys:["home_shots","away_shots"],threshold:22},
  {label:"Over 23.5 tiri",keys:["home_shots","away_shots"],threshold:24},
  {label:"Over 6.5 tiri in porta",keys:["home_target","away_target"],threshold:7},
  {label:"Over 7.5 tiri in porta",keys:["home_target","away_target"],threshold:8},
  {label:"Over 8.5 tiri in porta",keys:["home_target","away_target"],threshold:9},
  {label:"Over 19.5 falli",keys:["home_fouls","away_fouls"],threshold:20},
  {label:"Over 21.5 falli",keys:["home_fouls","away_fouls"],threshold:22},
  {label:"Over 23.5 falli",keys:["home_fouls","away_fouls"],threshold:24},
  {label:"Over 2.5 ammonizioni",keys:["home_yellow","away_yellow"],threshold:3},
  {label:"Over 3.5 ammonizioni",keys:["home_yellow","away_yellow"],threshold:4},
  {label:"Over 4.5 ammonizioni",keys:["home_yellow","away_yellow"],threshold:5}
 ];
 for(const def of metricDefs){
  const totals=[...hm,...am].map(r=>{const x=num(r[def.keys[0]]),y=num(r[def.keys[1]]);return x===null||y===null?null:x+y}).filter(v=>v!==null);
  if(totals.length>=5){const hits=totals.filter(v=>v>=def.threshold).length;markets.push([def.label,100*(hits+2)/(totals.length+4)]);marketSamples[def.label]=totals.length;addComplementMarkets(markets,marketSamples,[[def.label,def.label.replace(/^Over /,"Under ")]])}
 }

 const poissonTotal=(limit)=>{let p=0;for(let i=0;i<12;i++)for(let j=0;j<12;j++)if(i+j<=limit)p+=poisson(lh,i)*poisson(la,j);return 100*p/mass};
 const poissonTeam=(lambda,limit)=>{let p=0;for(let i=0;i<=limit;i++)p+=poisson(lambda,i);return 100*p};
 const extra=[["Over 0.5",100-poissonTotal(0)],["Under 0.5",poissonTotal(0)],["Under 1.5",poissonTotal(1)],["Under 2.5",poissonTotal(2)],["Under 3.5",poissonTotal(3)],["Over 0.5 gol casa",100-poissonTeam(lh,0)],["Under 0.5 gol casa",poissonTeam(lh,0)],["Over 1.5 gol casa",100-poissonTeam(lh,1)],["Under 1.5 gol casa",poissonTeam(lh,1)],["Over 2.5 gol casa",100-poissonTeam(lh,2)],["Under 2.5 gol casa",poissonTeam(lh,2)],["Over 0.5 gol ospite",100-poissonTeam(la,0)],["Under 0.5 gol ospite",poissonTeam(la,0)],["Over 1.5 gol ospite",100-poissonTeam(la,1)],["Under 1.5 gol ospite",poissonTeam(la,1)],["Over 2.5 gol ospite",100-poissonTeam(la,2)],["Under 2.5 gol ospite",poissonTeam(la,2)]];
 let multi13=0,multi24=0;for(let i=0;i<12;i++)for(let j=0;j<12;j++){const p=poisson(lh,i)*poisson(la,j),g=i+j;if(g>=1&&g<=3)multi13+=p;if(g>=2&&g<=4)multi24+=p}
 extra.push(["Multigol 1-3",100*multi13/mass],["Multigol 2-4",100*multi24/mass],["Handicap europeo casa -1",100*p1/mass],["Handicap europeo ospite +1",100*(p2+px)/mass]);
 for(let i=0;i<=4;i++)for(let j=0;j<=4;j++)extra.push(["Risultato esatto "+i+"-"+j,100*poisson(lh,i)*poisson(la,j)/mass]);
 for(const item of extra){if(!markets.some(x=>x[0]===item[0])){markets.push(item);marketSamples[item[0]]=Math.min(hm.length,am.length)}}
 const htSample=lh1!=null?Math.min(htHome.length,htAway.length):null;
 calibrateMarketList(markets,r=>r[1],(r,v)=>{r[1]=v},r=>/corner|tiri|falli|ammonizioni|Risultato esatto/i.test(r[0]));
 return{ok:true,lh,la,lh1,la1,htSample,sample:[hm.length,am.length],quality:Math.min(hm.length,am.length)>=3?"adeguato":"ridotto",marketSamples,markets};
}
// Full market sheet: every goal market comes from the same exact-score matrix, so all
// probabilities are mutually consistent (e.g. Over 1.5 can never exceed Over 0.5).
function marketSheet(model){
 if(!model?.ok)return null;
 const N=11,pmf=(l,k)=>poisson(l,k);
 const grid=(lh,la,db=0)=>{const g=[];let mass=0;for(let i=0;i<N;i++){g[i]=[];for(let j=0;j<N;j++){const p=pmf(lh,i)*pmf(la,j)*(i===j?1+db:1);g[i][j]=p;mass+=p}}for(let i=0;i<N;i++)for(let j=0;j<N;j++)g[i][j]/=mass;return g};
 const live=model.live;
 const G=live?(()=>{const g=[];for(let i=0;i<N;i++){g[i]=[];for(let j=0;j<N;j++)g[i][j]=i>=live.h&&j>=live.a?pmf(live.lh,i-live.h)*pmf(live.la,j-live.a):0}let m=0;for(const r of g)for(const v of r)m+=v;for(const r of g)for(let j=0;j<N;j++)r[j]/=m;return g})():grid(model.lh,model.la,MODEL_PARAMS.drawBoost||0);
 const P=test=>{let p=0;for(let i=0;i<N;i++)for(let j=0;j<N;j++)if(test(i,j))p+=G[i][j];return 100*p};
 const sample=Math.min(...model.sample),out=[];
 const add=(group,name,prob,n=sample)=>out.push({group,name,prob:Math.max(0,Math.min(100,prob)),sample:n});
 // Esito finale
 add("Esito finale","1",P((i,j)=>i>j));add("Esito finale","X",P((i,j)=>i===j));add("Esito finale","2",P((i,j)=>i<j));
 add("Doppia chance","1X",P((i,j)=>i>=j));add("Doppia chance","X2",P((i,j)=>i<=j));add("Doppia chance","12",P((i,j)=>i!==j));
 // Under/Over
 for(const l of [0.5,1.5,2.5,3.5,4.5,5.5]){add("Under/Over","Over "+l,P((i,j)=>i+j>l));add("Under/Over","Under "+l,P((i,j)=>i+j<l))}
 // Goal/No Goal
 const gg=(i,j)=>i>0&&j>0;
 add("Goal/No Goal","Goal",P(gg));add("Goal/No Goal","No Goal",P((i,j)=>!gg(i,j)));
 add("Goal/No Goal","Goal + Over 2.5",P((i,j)=>gg(i,j)&&i+j>2.5));add("Goal/No Goal","No Goal + Under 2.5",P((i,j)=>!gg(i,j)&&i+j<2.5));
 add("Goal/No Goal","Goal + Under 3.5",P((i,j)=>gg(i,j)&&i+j<3.5));add("Goal/No Goal","No Goal + Over 1.5",P((i,j)=>!gg(i,j)&&i+j>1.5));
 // Multigol
 for(const [a,b] of [[0,1],[0,2],[1,2],[1,3],[1,4],[1,5],[1,6],[2,3],[2,4],[2,5],[2,6],[3,4],[3,5],[3,6],[4,6]])add("Multigol","Multigol "+a+"-"+b,P((i,j)=>i+j>=a&&i+j<=b));
 // Gol squadre
 for(const [side,label] of [[0,"casa"],[1,"ospite"]]){
  const g=(i,j)=>side?j:i;
  for(const l of [0.5,1.5,2.5])add("Gol squadre","Over "+l+" gol "+label,P((i,j)=>g(i,j)>l)),add("Gol squadre","Under "+l+" gol "+label,P((i,j)=>g(i,j)<l));
  for(const [a,b] of [[1,2],[1,3],[2,3]])add("Gol squadre","Multigol "+label+" "+a+"-"+b,P((i,j)=>g(i,j)>=a&&g(i,j)<=b));
 }
 add("Gol squadre","Casa vince a zero",P((i,j)=>i>j&&j===0));add("Gol squadre","Ospite vince a zero",P((i,j)=>j>i&&i===0));
 // Combo
 const res={"1":(i,j)=>i>j,"X":(i,j)=>i===j,"2":(i,j)=>i<j,"1X":(i,j)=>i>=j,"X2":(i,j)=>i<=j,"12":(i,j)=>i!==j};
 const tot={"Over 1.5":(i,j)=>i+j>1.5,"Over 2.5":(i,j)=>i+j>2.5,"Under 2.5":(i,j)=>i+j<2.5,"Under 3.5":(i,j)=>i+j<3.5,"Under 4.5":(i,j)=>i+j<4.5,"Goal":gg,"No Goal":(i,j)=>!gg(i,j)};
 for(const r of Object.keys(res))for(const t of Object.keys(tot)){if(r==="X"&&(t==="Over 1.5"||t==="Under 4.5"))continue;add("Combo",r+" + "+t,P((i,j)=>res[r](i,j)&&tot[t](i,j)))}
 // Handicap europeo (riferito alla squadra di casa)
 for(const h of [-2,-1,1,2]){const lab=(h>0?"+":"")+h;add("Handicap","Handicap casa "+lab+" · 1",P((i,j)=>i+h>j));add("Handicap","Handicap casa "+lab+" · X",P((i,j)=>i+h===j));add("Handicap","Handicap casa "+lab+" · 2",P((i,j)=>i+h<j))}
 // Pari/Dispari
 add("Pari/Dispari","Pari",P((i,j)=>(i+j)%2===0));add("Pari/Dispari","Dispari",P((i,j)=>(i+j)%2===1));
 // Risultato esatto: i 12 più probabili
 const scores=[];for(let i=0;i<=8;i++)for(let j=0;j<=8;j++)if(G[i][j]>0)scores.push(["Risultato esatto "+i+"-"+j,100*G[i][j]]);
 scores.sort((a,b)=>b[1]-a[1]).slice(0,12).forEach(([n,p])=>add("Risultato esatto",n,p));
 // Primo tempo / secondo tempo (tempi indipendenti)
 if(!live&&model.lh1!=null&&model.la1!=null){
  const n1=model.htSample??sample,lh2=Math.max(.05,model.lh-model.lh1),la2=Math.max(.05,model.la-model.la1);
  const H1=grid(model.lh1,model.la1),H2=grid(lh2,la2);
  const PH=(M,test)=>{let p=0;for(let i=0;i<N;i++)for(let j=0;j<N;j++)if(test(i,j))p+=M[i][j];return 100*p};
  for(const [M,tag] of [[H1,"1T"],[H2,"2T"]]){
   const grp=tag==="1T"?"1° tempo":"2° tempo";
   add(grp,tag+" 1",PH(M,(i,j)=>i>j),n1);add(grp,tag+" X",PH(M,(i,j)=>i===j),n1);add(grp,tag+" 2",PH(M,(i,j)=>i<j),n1);
   add(grp,tag+" 1X",PH(M,(i,j)=>i>=j),n1);add(grp,tag+" X2",PH(M,(i,j)=>i<=j),n1);add(grp,tag+" 12",PH(M,(i,j)=>i!==j),n1);
   for(const l of [0.5,1.5,2.5])add(grp,tag+" Over "+l,PH(M,(i,j)=>i+j>l),n1),add(grp,tag+" Under "+l,PH(M,(i,j)=>i+j<l),n1);
   add(grp,tag+" Goal",PH(M,gg),n1);add(grp,tag+" No Goal",PH(M,(i,j)=>!gg(i,j)),n1);
  }
  // Tempo con più gol: confronto tra i totali dei due tempi
  const t1=[],t2=[];for(let k=0;k<2*N;k++){t1[k]=0;t2[k]=0}
  for(let i=0;i<N;i++)for(let j=0;j<N;j++){t1[i+j]+=H1[i][j];t2[i+j]+=H2[i][j]}
  let first=0,second=0,equal=0;for(let a=0;a<2*N;a++)for(let b=0;b<2*N;b++){const p=t1[a]*t2[b];if(a>b)first+=p;else if(a<b)second+=p;else equal+=p}
  add("Tempo con più gol","Più gol nel 1° tempo",100*first,n1);add("Tempo con più gol","Più gol nel 2° tempo",100*second,n1);add("Tempo con più gol","Stessi gol nei due tempi",100*equal,n1);
  add("Tempo con più gol","Gol in entrambi i tempi",100*(1-t1[0])*(1-t2[0]),n1);
 }
 // Statistiche (frequenze storiche già calcolate dal modello: corner, tiri, falli, cartellini)
 if(!live)for(const [name,prob] of model.markets){if(/corner|tiri|falli|ammonizioni/i.test(name))add("Corner, tiri e cartellini",name,prob,model.marketSamples?.[name]??sample)}
 // Bookmaker prices are already roughly calibrated: shrink only the model share of the estimate.
 const T0=MODEL_PARAMS.temperature||1,Teff=model.live?1:model.market?1-(1-T0)*(1-model.market.weight):T0;
 calibrateMarketList(out,r=>r.prob,(r,v)=>{r.prob=v},r=>r.group==="Risultato esatto"||r.group==="Corner, tiri e cartellini",Teff);
 return out;
}
// ===== Mercati affidabili: il modello rifatto sulle partite passate (solo dati precedenti a ogni partita) =====
const REL_MARKETS=["1","X","2","1X","X2","12","Over 1.5","Over 2.5","Under 2.5","Under 3.5","Goal","No Goal","1T Over 0.5","1T Under 1.5"];
function relOutcome(k,h,a,h1,a1){const t=h+a;switch(k){case "1":return h>a;case "X":return h===a;case "2":return h<a;case "1X":return h>=a;case "X2":return h<=a;case "12":return h!==a;case "Over 1.5":return t>1;case "Over 2.5":return t>2;case "Under 2.5":return t<3;case "Under 3.5":return t<4;case "Goal":return h>0&&a>0;case "No Goal":return !(h>0&&a>0);case "1T Over 0.5":return h1==null?null:h1+a1>0;case "1T Under 1.5":return h1==null?null:h1+a1<2}return null}
function marketReliability(history,last=150,zone=60){
 const ordered=history.filter(played).slice().sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
 const stats=Object.fromEntries(REL_MARKETS.map(k=>[k,{n:0,p:0,w:0,zn:0,zp:0,zw:0}]));let used=0;
 for(let i=Math.max(0,ordered.length-last);i<ordered.length;i++){
  const m=ordered[i],d=dateKey(m.date),prior=ordered.slice(0,i).filter(r=>dateKey(r.date)<d);if(prior.length<40)continue;
  const model=estimate(m.home,m.away,prior);if(!model.ok||Math.min(...(model.sample||[0]))<4)continue;used++;
  const h=num(m.ft_home),a=num(m.ft_away),h1=num(m.ht_home),a1=num(m.ht_away);
  for(const k of REL_MARKETS){const pv=model.markets.find(x=>x[0]===k)?.[1];if(!Number.isFinite(pv))continue;const y=relOutcome(k,h,a,h1,a1);if(y==null)continue;const s=stats[k];s.n++;s.p+=pv/100;s.w+=y?1:0;if(pv>=zone){s.zn++;s.zp+=pv/100;s.zw+=y?1:0}}
 }
 const out={};for(const [k,s] of Object.entries(stats)){const gap=s.zn?s.zw/s.zn-s.zp/s.zn:null,pa=s.zn?s.zp/s.zn:0,se=s.zn?Math.sqrt(pa*(1-pa)/s.zn):1;
  // "Da evitare" solo se lo scarto è troppo grande per essere sfortuna (sotto di oltre 1,64 errori standard e almeno 6 punti).
  out[k]={...s,gap,verdict:s.zn<20?"pochi":gap<=-Math.max(.06,1.64*se)?"debole":gap>=-.03?"buono":"medio"}}
 return {matches:used,zone,markets:out};
}
function modelBacktest(history){
 const ordered=history.filter(played).slice().sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
 let n=0,correct=0,brier1=0,brierO25=0,brierO15=0,brierU35=0,brierGoal=0,logLoss1=0,rps1=0,nHT=0,brierHT=0,baseBrier=0,baseLogLoss=0;
 const bins=Array.from({length:10},(_,i)=>({from:i/10,to:(i+1)/10,n:0,predicted:0,observed:0}));
 for(const match of ordered){
  const prior=ordered.filter(r=>dateKey(r.date)<dateKey(match.date));
  const model=estimate(match.home,match.away,prior);if(!model.ok)continue;
  const get=k=>(model.markets.find(x=>x[0]===k)?.[1]??0)/100;
  const actual=num(match.ft_home)>num(match.ft_away)?0:num(match.ft_home)===num(match.ft_away)?1:2;
  const probs=[get("1"),get("X"),get("2")];
  brier1+=probs.reduce((sum,p,i)=>sum+Math.pow(p-(i===actual?1:0),2),0);
  logLoss1-=Math.log(Math.max(0.000001,Math.min(0.999999,probs[actual])));
  const priorOutcomes=prior.filter(played).map(r=>num(r.ft_home)>num(r.ft_away)?0:num(r.ft_home)===num(r.ft_away)?1:2);
  const baseCounts=[1,1,1];priorOutcomes.forEach(x=>baseCounts[x]++);
  const baseTotal=baseCounts.reduce((a,b)=>a+b,0),base=baseCounts.map(x=>x/baseTotal);
  baseBrier+=base.reduce((sum,p,i)=>sum+Math.pow(p-(i===actual?1:0),2),0);
  baseLogLoss-=Math.log(Math.max(0.000001,Math.min(0.999999,base[actual])));
  probs.forEach((p,i)=>{const bin=bins[Math.min(9,Math.floor(p*10))];bin.n++;bin.predicted+=p;bin.observed+=i===actual?1:0});
  const cumulative=[probs[0],probs[0]+probs[1]],observed=[actual===0?1:0,actual<=1?1:0];
  rps1+=cumulative.reduce((sum,p,i)=>sum+Math.pow(p-observed[i],2),0)/2;
  const totalGoals=Number(match.ft_home)+Number(match.ft_away);
  brierO25+=Math.pow(get("Over 2.5")-(totalGoals>=3?1:0),2);
  brierO15+=Math.pow(get("Over 1.5")-(totalGoals>=2?1:0),2);
  brierU35+=Math.pow(get("Under 3.5")-(totalGoals<=3?1:0),2);
  brierGoal+=Math.pow(get("Goal")-(Number(match.ft_home)>0&&Number(match.ft_away)>0?1:0),2);
  if(probs.indexOf(Math.max(...probs))===actual)correct++;n++;
  const htHome=num(match.ht_home),htAway=num(match.ht_away);
  if(htHome!==null&&htAway!==null&&model.markets.some(x=>x[0]==="1T 1")){
   const htGet=k=>(model.markets.find(x=>x[0]===k)?.[1]??0)/100;
   const htActual=htHome>htAway?0:htHome===htAway?1:2,htProbs=[htGet("1T 1"),htGet("1T X"),htGet("1T 2")];
   brierHT+=htProbs.reduce((sum,p,i)=>sum+Math.pow(p-(i===htActual?1:0),2),0);nHT++;
  }
 }
 const calibration=bins.filter(x=>x.n).map(x=>({...x,meanProbability:x.predicted/x.n,observedRate:x.observed/x.n}));
 const calibrationError=calibration.length?calibration.reduce((sum,x)=>sum+x.n*Math.abs(x.meanProbability-x.observedRate),0)/calibration.reduce((sum,x)=>sum+x.n,0):null;
 const brier=n?brier1/n:null,baseline=n?baseBrier/n:null;
 return{n,accuracy:n?100*correct/n:null,brier1:brier,brierO25:n?brierO25/n:null,brierO15:n?brierO15/n:null,brierU35:n?brierU35/n:null,brierGoal:n?brierGoal/n:null,logLoss1:n?logLoss1/n:null,rps1:n?rps1/n:null,nHT,brierHT:nHT?brierHT/nHT:null,baselineBrier:baseline,baselineLogLoss:n?baseLogLoss/n:null,brierSkill:brier!==null&&baseline>0?1-brier/baseline:null,calibrationError,bins:calibration};
}
function renderBacktestPanel(history){
 const result=modelBacktest(history),score=v=>v===null||!Number.isFinite(v)?"N/D":v.toFixed(3);
 const accuracy=result.accuracy===null?"N/D":result.accuracy.toFixed(1)+"%";
 const card=(label,value,note)=>'<div class="backtest-metric"><small>'+label+'</small><b>'+value+'</b><span>'+note+'</span></div>';
 const bins=result.bins||[];
 const calibrationRows=bins.map(x=>[Math.round(x.from*100)+"–"+Math.round(x.to*100)+"%",x.n,(100*x.meanProbability).toFixed(1)+"%",(100*x.observedRate).toFixed(1)+"%",(100*Math.abs(x.meanProbability-x.observedRate)).toFixed(1)+" pp"]);
 const skill=result.brierSkill===null?"N/D":(result.brierSkill>=0?"+":"")+(100*result.brierSkill).toFixed(1)+"%";
 const verdict=result.brierSkill===null?"Confronto non disponibile":result.brierSkill>0.02?"Meglio del riferimento storico":result.brierSkill< -0.02?"Peggio del riferimento storico":"Prestazione simile al riferimento";
 return '<section class="panel backtest-panel"><div class="section-head"><div><h2>Verifica storica e calibrazione</h2><p>Backtest cronologico: ogni partita viene valutata usando soltanto risultati di date precedenti.</p></div><span class="tag">CONTROLLO MODELLO</span></div><div class="backtest-grid">'+card("ACCURATEZZA 1X2",accuracy,"Esito più probabile corretto · "+result.n+" partite")+card("BRIER SCORE 1X2",score(result.brier1),"Più basso è meglio")+card("LOG LOSS 1X2",score(result.logLoss1),"Penalizza le probabilità troppo sicure ma errate")+card("RANKED PROBABILITY SCORE",score(result.rps1),"Distanza probabilistica tra 1, X e 2")+card("BRIER MODELLO DI BASE",score(result.baselineBrier),"Frequenze 1X2 del solo storico precedente")+card("VANTAGGIO SUL RIFERIMENTO",skill,verdict)+card("ERRORE DI CALIBRAZIONE",score(result.calibrationError),"Scarto medio tra probabilità e frequenze osservate")+card("BRIER OVER 2.5",score(result.brierO25),"Mercato gol · "+result.n+" partite")+card("BRIER 1° TEMPO",score(result.brierHT),"Solo "+result.nHT+" partite con dati HT")+'</div><div class="section-head"><div><h3>Calibrazione delle probabilità 1X2</h3><p>Una previsione del 60% dovrebbe verificarsi circa 6 volte su 10 su un campione ampio.</p></div></div>'+(calibrationRows.length?table(["FASCIA PREVISTA","OSSERVAZIONI","MEDIA PREVISTA","FREQUENZA REALE","SCARTO"],calibrationRows):'<div class="empty">Campione non sufficiente per valutare la calibrazione.</div>')+'<p class="small-note">'+(result.n<100?"Campione limitato: calibrazione e confronto sono ancora instabili. ":"")+'Il modello di base usa le frequenze 1X2 delle sole partite precedenti, con smoothing. Il vantaggio Brier è descrittivo: positivo indica un Brier inferiore al riferimento, non dimostra redditività. Il backtest esclude le partite dello stesso giorno dal campione di addestramento.</p></section>';
}
function loadDataStatus(){return state.sourceStatus||null}
function dataFreshnessPanel(){
 const s=state.sourceStatus||{},age=Number(s.ageDays),fresh=s.fresh===true&&!s.stale;
 const sourceDate=s.date?s.date.toLocaleDateString("it-IT"):"N/D",archiveDate=s.archiveDate?s.archiveDate.toLocaleDateString("it-IT"):"N/D";
 return '<section class="panel data-quality-panel"><div class="section-head"><div><div class="auto-kicker">WINPULSE / DATA QUALITY</div><h2>Qualità e aggiornamento dei dati</h2><p>Fonte, sincronizzazione e copertura del campionato attivo.</p></div><span class="tag '+(fresh?"tag-good":"tag-warn")+'">'+(fresh?"DATI RECENTI":"DA VERIFICARE")+'</span></div><div class="grid"><div class="card"><div class="metric-label">FONTE RISULTATI</div><div class="metric-value" style="font-size:16px">Open Matchday</div><div class="metric-foot">Pubblicazione: '+sourceDate+'</div></div><div class="card"><div class="metric-label">ARCHIVIO LOCALE</div><div class="metric-value" style="font-size:16px">'+archiveDate+'</div><div class="metric-foot">Ultima sincronizzazione</div></div><div class="card"><div class="metric-label">ETÀ FONTE</div><div class="metric-value">'+(Number.isFinite(age)?age+" giorni":"N/D")+'</div><div class="metric-foot">'+(fresh?"Aggiornamento verificato":"Aggiornamento non verificato")+'</div></div><div class="card"><div class="metric-label">ULTIMA PARTITA ARCHIVIATA</div><div class="metric-value" style="font-size:16px">'+(s.latestMatchDate?fmtDate(s.latestMatchDate):"N/D")+'</div><div class="metric-foot">'+(s.available?"Archivio disponibile":"Copertura non verificata")+'</div></div></div><p class="small-note">La sincronizzazione locale non garantisce che il fornitore abbia pubblicato dati nuovi. Le statistiche giocatori restano su 11footy finché non sarà verificata una fonte alternativa completa.</p></section>';
}

async function renderDataControl(c){
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / DATA CONTROL</div><h2>Controllo qualità delle fonti</h2><p>Verifica indipendente degli indici pubblicati: aggiornamento, copertura e coerenza dichiarata.</p></div><button class="secondary" id="dataControlReload">↻ Ricontrolla</button></div><div class="empty">Lettura degli archivi e confronto delle fonti…</div>';
 const read=async path=>{const r=await fetch(path,{cache:"no-cache"});if(!r.ok)throw Error("HTTP "+r.status+" · "+path);return r.json()};
 const [teams,players,pitch,matchIndex,quality]=await Promise.all([read("./data/teams/index.json").catch(error=>({error:error.message})),read("./data/players/index.json").catch(error=>({error:error.message})),read("./data/players/pitchapi-index.json").catch(error=>({error:error.message})),read("./data/pitchapi/index.json").catch(error=>({error:error.message})),read("./data/quality/report.json").catch(error=>({error:error.message}))]);
 const age=x=>Number.isFinite(Number(x?.ageDays))?Number(x.ageDays):null;
 const status=(x,max=7)=>x?.error?"NON DISPONIBILE":x?.fresh===true&&age(x)!==null&&age(x)<=max?"AGGIORNATO":"DA VERIFICARE";
 const badge=x=>'<span class="tag '+(x==="AGGIORNATO"||x==="LETTURA OK"?"tag-good":"tag-warn")+'">'+x+'</span>';
 const teamComps=Object.entries(teams.competitions||{}),teamOk=teamComps.filter(([,v])=>v.available&&!v.stale).length;
 const playerComps=Object.entries(players.competitions||{}),pitchComps=Object.entries(pitch.competitions||{});
 const playerCount=playerComps.reduce((n,[,v])=>n+Number(v.playerCount||0),0),pitchPlayers=pitchComps.reduce((n,[,v])=>n+Number(v.playerCount||0),0),pitchStats=pitchComps.reduce((n,[,v])=>n+Number(v.matchesWithStats||0),0),pitchFresh=pitchComps.filter(([,v])=>!v.stale&&v.ready).length;
 const summary=[["Open Matchday · squadre",status(teams),teams.sourceUpdatedAt?fmtDate(teams.sourceUpdatedAt):"N/D",teamOk+"/"+teamComps.length+" competizioni aggiornate"],["11footy · giocatori",status(players,8),players.publishedAt?fmtDate(players.publishedAt):"N/D",playerCount.toLocaleString("it-IT")+" giocatori · "+playerComps.length+" competizioni"],["PitchAPI · giocatori",status(pitch,7),pitch.publishedAt?fmtDate(pitch.publishedAt):"N/D",pitchPlayers.toLocaleString("it-IT")+" giocatori · "+pitchStats+" gare con dati · "+pitchFresh+"/"+pitchComps.length+" pronte"],["PitchAPI · archivio partite",matchIndex.error?"NON DISPONIBILE":"LETTURA OK",matchIndex.generatedAt?fmtDate(matchIndex.generatedAt):"N/D",Number(matchIndex.catalogueCount||0)+" campionati · "+Number(matchIndex.matchFiles||0)+" file partita"],["Data Quality Engine",quality.error?"IN ATTESA":Number(quality.summary?.errors||0)?"ERRORI":"CONTROLLO OK",quality.generatedAt?fmtDate(quality.generatedAt):"N/D",Number(quality.summary?.issues||0)+" anomalie · "+Number(quality.summary?.warnings||0)+" avvisi"]];
 const teamRows=teamComps.map(([name,v])=>[esc(name),v.available&&!v.stale?"OK":"ATTENZIONE",Number(v.sourceRows?.results||0),Number(v.sourceRows?.fixtures||0),v.latestMatchDate?fmtDate(v.latestMatchDate):"N/D",esc(v.warning||"")]);
 const playerRows=await Promise.all(playerComps.map(async([name,v])=>{
  const files=Array.isArray(v.files)&&v.files.length?v.files:[v.file].filter(Boolean);
  // Non si scaricano più gli archivi completi (decine di MB) solo per leggere una data: si usa l'indice.
  const latest=v.latestMatchDate||v.latest||null;void files;
  const days=latest?Math.max(0,Math.floor((Date.now()-new Date(latest+"T00:00:00Z").getTime())/86400000)):null;
  const freshness=days===null?"DATA NON RILEVATA":days<=8?"RECENTE":"DATI VECCHI";
  return [esc(name),v.stale?"RELEASE VECCHIA":v.available?"OK":"VUOTO",Number(v.playerCount||0),Number(v.matchesWithStats||0),latest?fmtDate(latest):"N/D",days===null?"N/D":days+" gg · "+freshness];
 }));
 const pitchRows=pitchComps.map(([name,v])=>[esc(name),v.ready&&!v.stale?"PRONTA":"NON PRONTA",Number(v.playerCount||0),Number(v.matchesWithStats||0),Number(v.finishedMatches||0),(100*Number(v.coverage||0)).toFixed(1)+"%",v.latestMatchDate?fmtDate(v.latestMatchDate):"N/D"]);
 const pitchDates=pitchComps.map(([,v])=>v.latestMatchDate).filter(Boolean).sort();
 const pitchLatest=pitchDates.length?pitchDates[pitchDates.length-1]:null;
 const pitchCalculatedAge=pitchLatest?Math.max(0,Math.floor((Date.now()-new Date(pitchLatest+"T00:00:00Z").getTime())/86400000)):null;
 const inconsistent=Number.isFinite(age(pitch))&&pitchCalculatedAge!==null&&Math.abs(pitchCalculatedAge-age(pitch))>3;
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / DATA CONTROL</div><h2>Controllo qualità delle fonti</h2><p>Controllo degli indici dati senza modificare o cancellare gli archivi.</p></div><button class="secondary" id="dataControlReload">↻ Ricontrolla</button></div>'+
 '<div class="grid">'+summary.map(x=>'<div class="card"><div class="metric-label">'+esc(x[0])+'</div><div class="metric-value" style="font-size:15px">'+badge(x[1])+'</div><div class="metric-foot">'+esc(x[2])+' · '+esc(x[3])+'</div></div>').join("")+'</div>'+
 '<div class="panel"><h3>Data Quality Engine · controlli automatici</h3><p class="small-note">Ultimo controllo: '+(quality.generatedAt?fmtDate(quality.generatedAt):"non ancora eseguito")+' · '+Number(quality.summary?.errors||0)+' errori · '+Number(quality.summary?.warnings||0)+' avvisi. I campionati brasiliani sono esclusi da questo audit.</p>'+(quality.issues?.length?table(["LIVELLO","FONTE","CAMPIONATO","RILIEVO"],quality.issues.slice(0,80).map(x=>[esc(x.level.toUpperCase()),esc(x.source),esc(x.competition),esc(x.message)])):'<div class="empty">Nessuna anomalia rilevata nell’ultimo controllo, oppure report non ancora generato.</div>')+'</div>'+
 (inconsistent?'<div class="notice warn">Anomalia metadati PitchAPI: ageDays dichiarato ('+age(pitch)+' giorni) non coincide con l’età calcolata dall’ultima partita con statistiche ('+pitchCalculatedAge+' giorni, ultima gara '+fmtDate(pitchLatest)+').</div>':"")+
 '<div class="panel"><h3>Copertura campionati · statistiche squadre</h3>'+table(["CAMPIONATO","STATO","RISULTATI","CALENDARIO","ULTIMA GARA","NOTE"],teamRows)+'</div>'+
 '<div class="panel"><h3>Archivio giocatori · 11footy</h3>'+table(["CAMPIONATO","STATO RELEASE","GIOCATORI","GARE CON STATISTICHE","ULTIMA PRESENZA","FRESCHEZZA DATI"],playerRows)+'</div>'+
 '<div class="panel"><h3>Archivio giocatori · PitchAPI</h3>'+table(["CAMPIONATO","STATO","GIOCATORI","GARE CON DATI","GARE CONCLUSE","COPERTURA","ULTIMA GARA"],pitchRows)+'</div>'+
 '<p class="small-note">La copertura PitchAPI è pronta solo se raggiunge la soglia definita nell’indice e i dati risultano recenti. Per 11footy la freschezza è calcolata sull’ultima presenza effettiva dei giocatori in ciascun archivio; per PitchAPI ageDays è confrontato con l’ultima partita che contiene statistiche, non con la data di pubblicazione dell’indice. Il controllo non simula dati mancanti e non sostituisce una verifica diretta del fornitore. Nessun archivio è stato modificato.</p>';
}
function renderAdvancedStandings(c){
 const rows=(state.results||[]).filter(played),stats=new Map();
 const ensure=name=>{if(!stats.has(name))stats.set(name,{team:name,pg:0,gf:0,ga:0,homePg:0,homePts:0,homeGf:0,homeGa:0,awayPg:0,awayPts:0,awayGf:0,awayGa:0,htFor:0,htAgainst:0,htN:0,shFor:0,shAgainst:0,shN:0});return stats.get(name)};
 for(const r of rows){
  const h=String(r.home||"").trim(),a=String(r.away||"").trim(),hg=num(r.ft_home),ag=num(r.ft_away);
  if(!h||!a||hg===null||ag===null)continue;
  const hs=ensure(h),as=ensure(a);hs.pg++;as.pg++;hs.homePg++;as.awayPg++;
  hs.gf+=hg;hs.ga+=ag;as.gf+=ag;as.ga+=hg;hs.homeGf+=hg;hs.homeGa+=ag;as.awayGf+=ag;as.awayGa+=hg;
  const hp=hg>ag?3:hg===ag?1:0,ap=ag>hg?3:hg===ag?1:0;hs.homePts+=hp;as.awayPts+=ap;
  const hth=num(r.ht_home),hta=num(r.ht_away);
  if(hth!==null&&hta!==null){hs.htN++;as.htN++;hs.htFor+=hth;hs.htAgainst+=hta;as.htFor+=hta;as.htAgainst+=hth;
   const h2=hg-hth,a2=ag-hta;if(h2>=0&&a2>=0){hs.shN++;as.shN++;hs.shFor+=h2;hs.shAgainst+=a2;as.shFor+=a2;as.shAgainst+=h2}}
 }
 const all=[...stats.values()].map(x=>({...x,gd:x.gf-x.ga,homeGD:x.homeGf-x.homeGa,awayGD:x.awayGf-x.awayGa}));
 const sort=(key,desc=true)=>[...all].sort((a,b)=>(desc?b[key]-a[key]:a[key]-b[key])||a.team.localeCompare(b.team,"it"));
 const avg=(n,d)=>d?(n/d).toFixed(2):"N/D";
 const board=(title,note,key,format)=>{const list=sort(key).slice(0,10);return '<section class="panel advanced-table"><div class="section-head"><div><h3>'+title+'</h3><p>'+note+'</p></div></div>'+table(["#","SQUADRA","VALORE"],list.map((x,i)=>[i+1,teamBadge(x.team)+'<span class="team-name-cell">'+esc(x.team)+'</span>',format(x)]))+'</section>'};
 if(!all.length){c.innerHTML='<div class="section-head"><div><h2>Classifiche statistiche avanzate · '+esc(state.competition)+'</h2><p>Elaborate dai risultati disponibili.</p></div></div><div class="empty">Non ci sono ancora risultati sufficienti per elaborare le classifiche.</div>';return}
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / ADVANCED STATS</div><h2>Classifiche statistiche avanzate</h2><p>'+esc(state.competition)+' · '+rows.length+' risultati caricati · dati calcolati dai risultati effettivi.</p></div></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">SQUADRE ANALIZZATE</div><div class="metric-value">'+all.length+'</div><div class="metric-foot">Con almeno una partita conclusa</div></div><div class="card"><div class="metric-label">RISULTATI DISPONIBILI</div><div class="metric-value">'+rows.length+'</div><div class="metric-foot">Nel campionato selezionato</div></div></div>'+
 '<div class="advanced-standings-grid">'+
 board("Miglior attacco","Gol segnati totali","gf",x=>x.gf)+
 board("Miglior difesa","Gol subiti totali · meno è meglio","ga",x=>x.ga)+
 board("Rendimento in casa","Punti conquistati nelle gare casalinghe","homePts",x=>x.homePts+" pt · "+x.homePg+" gare")+
 board("Rendimento in trasferta","Punti conquistati nelle gare esterne","awayPts",x=>x.awayPts+" pt · "+x.awayPg+" gare")+
 board("Gol nel primo tempo","Gol segnati prima dell'intervallo","htFor",x=>x.htN?x.htFor+" · media "+avg(x.htFor,x.htN):"N/D")+
 board("Gol nel secondo tempo","Gol segnati dopo l'intervallo","shFor",x=>x.shN?x.shFor+" · media "+avg(x.shFor,x.shN):"N/D")+
 '</div><p class="small-note">Le classifiche per tempo usano soltanto partite con risultato HT disponibile. Il rendimento casa/trasferta e calcolato sul campione presente nei dati del campionato selezionato; non sono aggiunti dati stimati.</p>';
}

function readWpStore(key){try{const x=JSON.parse(localStorage.getItem(key)||"[]");return Array.isArray(x)?x:[]}catch{return []}}
function writeWpStore(key,rows){try{localStorage.setItem(key,JSON.stringify(rows));return true}catch{return false}}
function renderMatchRadar(c){
 const rows=matchOptions().filter(isFutureFixture),out=[];
 for(const r of rows){const m=estimate(r.home,r.away,state.results);if(!m.ok)continue;
  const keys=["1","X","2","Over 2.5","Goal"],signals=keys.map(k=>({market:k,prob:m.markets.find(x=>x[0]===k)?.[1],sample:m.marketSamples?.[k]??Math.min(m.sample[0],m.sample[1])})).filter(x=>Number.isFinite(x.prob));
  if(!signals.length)continue;const top=signals.slice().sort((a,b)=>b.prob-a.prob)[0];out.push({fixture:r,model:m,signals,top});
 }
 out.sort((a,b)=>Math.min(b.model.sample[0],b.model.sample[1])-Math.min(a.model.sample[0],a.model.sample[1])||b.top.prob-a.top.prob);state.radarRows=out;
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MATCH RADAR</div><h2>Radar delle partite</h2><p>'+esc(state.competition)+' · '+rows.length+' eventi futuri · segnali calcolati sui risultati conclusi disponibili.</p></div><span class="tag">DATI STATISTICI</span></div><div class="grid"><div class="card"><div class="metric-label">PARTITE IN RADAR</div><div class="metric-value">'+rows.length+'</div><div class="metric-foot">Calendario futuro pubblicato</div></div><div class="card"><div class="metric-label">ANALIZZABILI</div><div class="metric-value">'+out.length+'</div><div class="metric-foot">Campione sufficiente per il modello</div></div></div>'+
 (out.length?'<div class="fixture-list">'+out.slice(0,40).map((x,i)=>'<article class="panel radar-card"><div class="section-head"><div><h3>'+esc(x.fixture.home)+' – '+esc(x.fixture.away)+'</h3><p>'+fmtDate(x.fixture.date)+' · campione casa '+x.model.sample[0]+' / trasferta '+x.model.sample[1]+'</p></div><span class="tag '+(Math.min(...x.model.sample)>=5?'tag-good':'tag-warn')+'">'+(Math.min(...x.model.sample)>=5?'CAMPIONE ≥ 5':'CAMPIONE RIDOTTO')+'</span></div><div class="radar-signals">'+x.signals.map(s=>'<div class="radar-signal"><b>'+esc(s.market)+'</b><strong>'+s.prob.toFixed(1)+'%</strong><small>n='+s.sample+'</small><button class="secondary" data-radar-save="'+i+'" data-radar-market="'+esc(s.market)+'" data-radar-prob="'+s.prob.toFixed(2)+'">Registra</button></div>').join('')+'</div><div class="actions"><button class="secondary" data-radar-open="'+i+'">Apri analisi completa</button></div></article>').join('')+'</div>':'<div class="empty">Nessuna partita futura dispone al momento di un campione sufficiente. Non vengono creati segnali artificiali.</div>')+'<p class="small-note">Il radar ordina per disponibilità del campione e mostra probabilità indicative del modello. Non è una classifica di scommesse né una garanzia. Le partite prive di dati sufficienti sono escluse.</p>';
}
function renderHistoricalValidation(c){
 const r=modelBacktest(state.results||[]),score=v=>v===null||!Number.isFinite(v)?"N/D":v.toFixed(3);
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MODEL CHECK</div><h2>Verifica storica dei trend e del modello</h2><p>Ogni partita è valutata soltanto con risultati precedenti alla sua data.</p></div><span class="tag">BACKTEST CRONOLOGICO</span></div>'+renderBacktestPanel(state.results||[])+'<div class="grid"><div class="card"><div class="metric-label">PARTITE VALUTATE</div><div class="metric-value">'+r.n+'</div><div class="metric-foot">Con storico precedente sufficiente</div></div><div class="card"><div class="metric-label">ACCURATEZZA 1X2</div><div class="metric-value">'+(r.accuracy===null?'N/D':r.accuracy.toFixed(1)+'%')+'</div><div class="metric-foot">Esito più probabile corretto</div></div><div class="card"><div class="metric-label">BRIER 1X2</div><div class="metric-value">'+score(r.brier1)+'</div><div class="metric-foot">Più basso indica probabilità meglio calibrate</div></div><div class="card"><div class="metric-label">BRIER OVER 2.5</div><div class="metric-value">'+score(r.brierO25)+'</div><div class="metric-foot">Errore quadratico medio</div></div></div><div class="panel"><h3>Come leggere il controllo</h3><p>Il test usa una sequenza temporale: nessuna partita viene stimata usando risultati futuri. L’accuratezza misura soltanto la percentuale di esiti 1X2 indovinati dalla probabilità più alta; il Brier Score misura anche la qualità delle probabilità.</p><p class="small-note">'+(r.n<30?'Campione inferiore a 30 partite: risultato preliminare e instabile. ':'Il campione resta specifico al campionato e alla stagione disponibili. ')+'Non è un rendimento economico e non include quote, margine bookmaker, commissioni o gestione del rischio.</p></div>';
}
function renderCounterAnalysis(c){
 const rows=matchOptions().filter(isFutureFixture),items=rows.map(r=>{const m=estimate(r.home,r.away,state.results);if(!m.ok)return null;const home=state.results.filter(x=>played(x)&&x.home===r.home).slice(-5),away=state.results.filter(x=>played(x)&&x.away===r.away).slice(-5);const avg=(a,k)=>{const v=a.map(x=>num(x[k])).filter(x=>x!==null);return v.length?v.reduce((s,x)=>s+x,0)/v.length:null};return{fixture:r,m,home,away,hgf:avg(home,'ft_home'),hga:avg(home,'ft_away'),agf:avg(away,'ft_away'),aga:avg(away,'ft_home')}}).filter(Boolean);
 state.counterRows=items;c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / COUNTER ANALYSIS</div><h2>Controanalisi automatica</h2><p>Per ogni gara evidenzia dati favorevoli e possibili elementi contrari.</p></div></div>'+
 (items.length?'<div class="fixture-list">'+items.slice(0,30).map((x,i)=>'<article class="panel"><div class="section-head"><div><h3>'+esc(x.fixture.home)+' – '+esc(x.fixture.away)+'</h3><p>'+fmtDate(x.fixture.date)+' · campione '+x.m.sample[0]+'/'+x.m.sample[1]+'</p></div><button class="secondary" data-counter-open="'+i+'">Apri partita</button></div><div class="counter-grid"><div><b>Elementi a favore · casa</b><p>'+x.home.length+' gare casalinghe recenti; media gol segnati '+(x.hgf===null?'N/D':x.hgf.toFixed(2))+' e subiti '+(x.hga===null?'N/D':x.hga.toFixed(2))+'.</p></div><div><b>Elementi contrari · ospite</b><p>'+x.away.length+' trasferte recenti; media gol segnati '+(x.agf===null?'N/D':x.agf.toFixed(2))+' e subiti '+(x.aga===null?'N/D':x.aga.toFixed(2))+'.</p></div><div><b>Controllo campione</b><p>'+((Math.min(x.m.sample[0],x.m.sample[1])<5)?'Campione ridotto: le medie possono essere volatili.':'Campione di almeno 5 gare per entrambe le sedi.')+'</p></div><div><b>Controllo modello</b><p>Gol attesi stimati: '+x.m.lh.toFixed(2)+' – '+x.m.la.toFixed(2)+'. Il modello non include assenze, formazioni o notizie esterne.</p></div></div></article>').join('')+'</div>':'<div class="empty">Non ci sono partite future analizzabili con lo storico attuale.</div>')+'<p class="small-note">Le medie recenti sono descrittive e non provano causalità. Gli elementi contrari non vengono nascosti.</p>';
}
function readSavedAnalyses(){return readWpStore('winpulse-saved-analyses')}
function saveCurrentAnalysis(){const r=state.selected;if(!r)return false;const m=estimate(r.home,r.away,state.results),rows=readSavedAnalyses(),key=[state.competition,dateKey(r.date),r.home,r.away].join('|');if(rows.some(x=>x.key===key))return false;rows.unshift({id:Date.now(),key,competition:state.competition,date:r.date,home:r.home,away:r.away,savedAt:new Date().toISOString(),sample:m.ok?m.sample:null,lh:m.ok?m.lh:null,la:m.ok?m.la:null});return writeWpStore('winpulse-saved-analyses',rows.slice(0,100))}
function renderSavedAnalyses(c){const rows=readSavedAnalyses();c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MY WORKSPACE</div><h2>Le mie analisi</h2><p>Partite e fotografie statistiche salvate su questo dispositivo.</p></div></div>'+(rows.length?'<div class="fixture-list">'+rows.map((x,i)=>'<article class="panel"><div class="section-head"><div><h3>'+esc(x.home)+' – '+esc(x.away)+'</h3><p>'+esc(x.competition)+' · '+fmtDate(x.date)+' · salvata '+new Date(x.savedAt).toLocaleString('it-IT')+'</p></div><button class="secondary" data-saved-remove="'+i+'">Rimuovi</button></div><p class="small-note">Campione casa/trasferta: '+(x.sample?x.sample.join(' / '):'N/D')+' · gol attesi al salvataggio: '+(x.lh===null?'N/D':Number(x.lh).toFixed(2))+' – '+(x.la===null?'N/D':Number(x.la).toFixed(2))+'</p></article>').join('')+'</div>':'<div class="empty">Non hai ancora salvato analisi. Apri una partita e usa “Salva analisi”.</div>')+'<p class="small-note">Le analisi sono conservate nel browser e non vengono sincronizzate tra dispositivi. I valori mostrati sono la fotografia al momento del salvataggio.</p>'}
function snapshotOdds(){const q=state.marketOdds,rows=q?.odds||[];if(!rows.length)return false;const snapshot={id:Date.now(),capturedAt:new Date().toISOString(),feedAt:q.fetchedAt||null,rows:rows.slice(0,250).map(r=>({event:r.event||((r.home_team||'')+' – '+(r.away_team||'')),home:r.home_team||'',away:r.away_team||'',competition:r.competition||r.league||'',market:r.market||r.market_name||'',line:r.line??null,commence_time:r.commence_time||r.start_time||'',bookmakers:(r.bookmakers||[]).map(b=>({name:b.name||b.title||b.key||'Bookmaker',updated:b.last_update||null,outcomes:b.outcomes||{}}))}))};const history=readWpStore('winpulse-odds-snapshots');history.unshift(snapshot);return writeWpStore('winpulse-odds-snapshots',history.slice(0,20))}
async function renderOddsHistory(c){
 const local=readWpStore('winpulse-odds-snapshots');
 let shared=[],sharedError='';
 try{const response=await fetch('./data/odds-history/snapshots.json',{cache:'no-cache'});if(response.ok){const data=await response.json();if(Array.isArray(data))shared=data;else throw Error('Formato archivio condiviso non valido')}else if(response.status!==404)throw Error('Archivio condiviso HTTP '+response.status)}catch(error){sharedError=error.message||'Archivio condiviso non raggiungibile'}
 const seen=new Set(),rows=[];
 for(const item of [...shared,...local]){const key=String(item.capturedAt||item.id||'');if(!key||seen.has(key))continue;seen.add(key);rows.push(item)}
 rows.sort((a,b)=>String(b.capturedAt||'').localeCompare(String(a.capturedAt||'')));
 const latest=rows[0],previous=rows[1];
 const movement=previous&&latest?compareOddsSnapshots(previous,latest):null;
 const movementPanel=movement?'<article class="panel"><div class="section-head"><div><h3>Movimenti rispetto alla rilevazione precedente</h3><p>'+new Date(movement.previousAt).toLocaleString('it-IT')+' → '+new Date(movement.currentAt).toLocaleString('it-IT')+'</p></div></div><div class="grid"><div class="card"><div class="metric-label">QUOTE CONFRONTATE</div><div class="metric-value">'+movement.matchedQuotes+'</div></div><div class="card"><div class="metric-label">QUOTE SALITE</div><div class="metric-value" style="color:var(--success,#16834a)">'+movement.up+'</div></div><div class="card"><div class="metric-label">QUOTE SCESE</div><div class="metric-value" style="color:var(--danger,#c33)">'+movement.down+'</div></div><div class="card"><div class="metric-label">INVARIATE</div><div class="metric-value">'+movement.unchanged+'</div></div></div><p class="small-note">Eventi abbinati: '+movement.matchedEvents+'. Confronto dello stesso evento, mercato, bookmaker ed esito. Una quota salita non significa automaticamente maggiore probabilità o valore.</p>'+(movement.movements.length?'<div class="fixture-list">'+movement.movements.slice(0,40).map(x=>'<div class="fixture"><div><b>'+esc(x.event)+' · '+esc(x.market)+' · '+esc(x.outcome)+'</b><small>'+esc(bk(x.bookmaker))+' · '+esc(x.competition)+'</small><small>'+x.previous.toFixed(2)+' → '+x.current.toFixed(2)+' <strong style="color:'+(x.direction==='up'?'var(--success,#16834a)':'var(--danger,#c33)')+'">'+(x.change>0?'+':'')+x.change.toFixed(2)+'%</strong></small></div></div>').join('')+'</div>':'<div class="empty">Nessuna variazione di quota rilevata tra questi due snapshot.</div>')+'</article>':'<article class="panel"><h3>Movimenti delle quote</h3><p>Servono almeno due rilevazioni per confrontare i prezzi. Il confronto partirà dal prossimo snapshot automatico.</p></article>';
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / ODDS TRACKER</div><h2>Storico delle variazioni quote</h2><p>Rilevazioni automatiche ogni 6 ore, archiviate in modo condiviso, più eventuali snapshot manuali locali.</p></div><button class="primary" id="captureOddsSnapshot" '+(!state.marketOdds?.odds?.length?'disabled':'')+'>Registra quote attuali</button></div>'+
 (sharedError?'<div class="notice warn">Archivio automatico non raggiungibile: '+esc(sharedError)+'. Sono mostrate le rilevazioni locali disponibili.</div>':'<div class="notice">Archivio condiviso aggiornato · '+shared.length+' rilevazioni automatiche disponibili · conservazione degli ultimi 30 snapshot.</div>')+
 '<div class="grid"><div class="card"><div class="metric-label">RILEVAZIONI TOTALI</div><div class="metric-value">'+rows.length+'</div></div><div class="card"><div class="metric-label">AUTOMATICHE CONDIVISE</div><div class="metric-value">'+shared.length+'</div></div><div class="card"><div class="metric-label">ULTIMO SNAPSHOT</div><div class="metric-value" style="font-size:16px">'+(latest?new Date(latest.capturedAt).toLocaleString('it-IT'):'N/D')+'</div></div></div>'+
 movementPanel+(rows.length?rows.map((s,i)=>'<article class="panel"><div class="section-head"><div><h3>Rilevazione '+(rows.length-i)+'</h3><p>'+new Date(s.capturedAt).toLocaleString('it-IT')+' · '+s.rows.length+' eventi salvati · feed '+esc(s.feedAt||'data N/D')+' · '+(shared.includes(s)?'automatica condivisa':'manuale locale')+'</p></div></div><div class="fixture-list">'+s.rows.slice(0,12).map(r=>'<div class="fixture"><div><b>'+esc(r.event)+'</b><small>'+esc(r.competition)+' · '+esc(r.market)+' · '+esc(r.commence_time||'Orario N/D')+'</small><small>'+r.bookmakers.map(b=>esc(bk(b.name))+' '+Object.entries(b.outcomes||{}).map(([k,v])=>esc(k)+' '+esc(v)).join(' / ')).join(' · ')+'</small></div></div>').join('')+'</div></article>').join(''):'<div class="empty">Nessuna rilevazione ancora disponibile. La prima acquisizione automatica è prevista al prossimo avvio del programma ogni 6 ore; puoi anche registrare manualmente le quote correnti.</div>')+
 '<p class="small-note">Le acquisizioni automatiche sono eseguite da GitHub Actions ogni 6 ore usando il feed reale configurato su Cloudflare. Sono conservate le ultime 30 rilevazioni, con al massimo 250 righe per snapshot. Lo storico inizia dalla prima acquisizione automatica: non ricostruisce quote precedenti. I dati possono essere parziali se il fornitore restituisce una sola pagina.</p>';
}

function readPredictionLog(){return readWpStore('winpulse-prediction-register')}
function savePrediction(item){const rows=readPredictionLog(),id=[item.competition,dateKey(item.date),item.home,item.away,item.market].join('|');if(rows.some(x=>x.id===id))return false;rows.unshift({...item,id,savedAt:new Date().toISOString(),status:'pending',actual:null});return writeWpStore('winpulse-prediction-register',rows.slice(0,300))}
function predictionOutcome(market,match){
 const hg=num(match.ft_home),ag=num(match.ft_away);if(hg===null||ag===null)return null;
 const total=hg+ag,htH=num(match.ht_home),htA=num(match.ht_away),m=String(market||"");
 if(m==="1")return hg>ag;if(m==="X")return hg===ag;if(m==="2")return ag>hg;
 if(m==="1X")return hg>=ag;if(m==="X2")return ag>=hg;if(m==="12")return hg!==ag;
 if(m==="Goal")return hg>0&&ag>0;if(m==="No Goal")return hg===0||ag===0;
 let x=m.match(/^(Over|Under) (\d+(?:\.\d+)?)$/);if(x){const line=Number(x[2]);return x[1]==="Over"?total>line:total<line}
 x=m.match(/^Multigol (\d+)-(\d+)$/);if(x)return total>=Number(x[1])&&total<=Number(x[2]);
 x=m.match(/^Risultato esatto (\d+)-(\d+)$/);if(x)return hg===Number(x[1])&&ag===Number(x[2]);
 if(m.startsWith("1T ")){if(htH===null||htA===null)return null;const t=htH+htA,k=m.slice(3);if(k==="1")return htH>htA;if(k==="X")return htH===htA;if(k==="2")return htA>htH;if(k==="1X")return htH>=htA;if(k==="X2")return htA>=htH;if(k==="12")return htH!==htA;x=k.match(/^(Over|Under) (\d+(?:\.\d+)?)$/);if(x){const line=Number(x[2]);return x[1]==="Over"?t>line:t<line}if(k==="Goal")return htH>0&&htA>0;if(k==="No Goal")return htH===0||htA===0}
 return null;
}
async function settlePredictionLog(){
 const rows=readPredictionLog(),pending=rows.filter(p=>p.status==='pending'),competitions=[...new Set(pending.map(p=>p.competition).filter(name=>COMPS[name]))];
 const resultsByCompetition={};
 await Promise.all(competitions.map(async competition=>{
  const key=competition+':results';
  try{
   let results=state.cache[key];
   if(!Array.isArray(results)){
    const slug=COMPS[competition],local='./data/teams/'+slug+'/results_2627.csv';
    let response=await fetch(local,{cache:'no-cache'});
    if(!response.ok)response=await fetch(ROOT+'/'+slug+'/results_2627.csv',{cache:'no-cache'});
    if(!response.ok)throw Error('Risultati non disponibili');
    results=csv(await response.text());state.cache[key]=results;
   }
   resultsByCompetition[competition]=results.filter(r=>played(r)&&dateKey(r.date)<=romeToday());
  }catch(error){console.warn('Registro previsioni · '+competition,error);resultsByCompetition[competition]=null}
 }));
 const missing=pending.filter(p=>{
  const results=resultsByCompetition[p.competition];
  return !Array.isArray(results)||!results.some(r=>dateKey(r.date)===dateKey(p.date)&&r.home===p.home&&r.away===p.away);
 }).filter(p=>dateKey(p.date)<=romeToday());
 const secondaryResults=[];
 for(let i=0;i<missing.length;i+=50){
  try{
   const response=await fetch('/api/match-results',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({matches:missing.slice(i,i+50).map(p=>({date:dateKey(p.date),home:p.home,away:p.away,competition:p.competition}))})});
   if(!response.ok)continue;
   const data=await response.json();
   if(Array.isArray(data.results))secondaryResults.push(...data.results);
  }catch(error){console.warn('Registro previsioni · fonte risultati alternativa',error)}
 }
 let changed=false;
 for(const p of pending){
  const results=resultsByCompetition[p.competition];
  let match=Array.isArray(results)?results.find(r=>dateKey(r.date)===dateKey(p.date)&&r.home===p.home&&r.away===p.away):null;
  if(!match)match=secondaryResults.find(r=>dateKey(r.date)===dateKey(p.date)&&r.home===p.home&&r.away===p.away);
  if(!match)continue;
  const won=predictionOutcome(p.market,match);if(won===null)continue;
  p.status=won?'won':'lost';p.actual=num(match.ft_home)+'-'+num(match.ft_away);p.resultSource=match.source||'Open Matchday';p.resultSourceUrl=match.sourceUrl||'https://github.com/oladeeayo/open-matchday';p.settledAt=new Date().toISOString();changed=true;
 }
 if(changed)writeWpStore('winpulse-prediction-register',rows);
 return rows;
}
async function renderPredictionRegister(c){c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PREDICTION AUDIT</div><h2>Registro delle previsioni</h2><p>Controllo dei risultati per tutti i campionati salvati…</p></div></div><div class="empty">Verifica in corso, senza modificare le previsioni manuali.</div>';const rows=await settlePredictionLog();if(state.page!=="predictions"||c!==$("#content"))return;const done=rows.filter(x=>x.status!=='pending'),won=done.filter(x=>x.status==='won').length,unresolvedPast=rows.filter(x=>x.status==='pending'&&dateKey(x.date)<romeToday()).length;c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PREDICTION AUDIT</div><h2>Registro delle previsioni</h2><p>Ogni segnale viene conservato, anche quando non si verifica, e verificato sui risultati pubblicati.</p></div></div><div class="grid"><div class="card"><div class="metric-label">SEGNALI REGISTRATI</div><div class="metric-value">'+rows.length+'</div></div><div class="card"><div class="metric-label">VERIFICATI</div><div class="metric-value">'+done.length+'</div></div><div class="card"><div class="metric-label">VERIFICATI POSITIVI</div><div class="metric-value">'+won+'</div></div><div class="card"><div class="metric-label">FREQUENZA OSSERVATA</div><div class="metric-value">'+(done.length?(100*won/done.length).toFixed(1)+'%':'N/D')+'</div></div></div>'+(unresolvedPast?'<div class="notice warn"><strong>'+unresolvedPast+' segnali con data passata non verificati.</strong> Le fonti disponibili non hanno restituito un risultato confermato: restano in attesa, senza assegnare un esito inventato.</div>':'')+(rows.length?'<div class="fixture-list">'+rows.map((x,i)=>'<article class="panel"><div class="section-head"><div><h3>'+esc(x.home)+' – '+esc(x.away)+'</h3><p>'+esc(x.competition)+' · '+fmtDate(x.date)+' · '+esc(x.market)+' · stima '+Number(x.prob).toFixed(1)+'%</p></div><span class="tag '+(x.status==='won'?'tag-good':x.status==='lost'?'tag-warn':'')+'">'+(x.status==='won'?'VERIFICATO':x.status==='lost'?'NON VERIFICATO':dateKey(x.date)<romeToday()?'FONTE NON DISPONIBILE':'IN ATTESA')+'</span></div><p class="small-note">Campione: '+esc(x.sample??'N/D')+' · salvato '+new Date(x.savedAt).toLocaleString('it-IT')+' · '+(x.actual?'Risultato '+esc(x.actual):dateKey(x.date)<romeToday()?'Risultato non reperibile nelle fonti verificate':'Esito non ancora disponibile')+(x.resultSource?' · fonte '+esc(x.resultSource):'')+'</p><div class="actions"><button class="secondary" data-pred-set="won" data-pred-index="'+i+'">Segna vinta</button><button class="secondary" data-pred-set="lost" data-pred-index="'+i+'">Segna persa</button><button class="secondary" data-pred-remove="'+i+'">Rimuovi</button></div></article>').join('')+'</div>':'<div class="empty">Nessun segnale registrato. Dal Radar puoi salvare 1, X, 2, Over 2.5 e Goal.</div>')+'<p class="small-note">La frequenza osservata non è una probabilità futura né un rendimento. La verifica automatica copre i mercati supportati con risultato finale o primo tempo disponibile; mercati statistici privi di un risultato verificabile restano in attesa. Archivio locale al dispositivo.</p>'}


function reportFixtures(){
 const all=state.matchCenterRows||state.fixtures||[];
 const today=romeToday(),end=new Date(today+"T12:00:00");end.setDate(end.getDate()+6);
 const endKey=end.toISOString().slice(0,10);
 return all.filter(x=>dateKey(x.date)>=today&&dateKey(x.date)<=endKey&&!played(x)&&isFutureFixture(x));
}
async function loadDailyCompetitionHistories(competitions){
 state.cache=state.cache||{};
 const entries=await Promise.all(competitions.map(async competition=>{
  const key=competition+":results";
  try{
   let rows=state.cache[key];
   if(!Array.isArray(rows)){
    const slug=COMPS[competition];if(!slug)throw Error("Competizione non mappata");
    const response=await fetch(`${ROOT}/${slug}/results_2627.csv`,{cache:"no-cache"});
    if(!response.ok)throw Error("Archivio non pubblicato");
    rows=csv(await response.text());state.cache[key]=rows;
   }
   return [competition,rows.filter(x=>played(x)&&dateKey(x.date)<=romeToday())];
  }catch(error){return [competition,null]}
 }));
 return Object.fromEntries(entries);
}
function renderDailyReport(c){
 if(!state.matchCenterRows&&!state.matchCenterLoading){
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / DAILY INTELLIGENCE</div><h2>Daily Report</h2><p>Panoramica multi-campionato dei prossimi 7 giorni.</p></div></div><div class="empty">Caricamento calendario reale…</div>';
  state.matchCenterLoading=true;
  getAllUpcomingForAuto(Object.keys(COMPS),()=>{},7).then(rows=>{state.matchCenterRows=rows;state.matchCenterError=null}).catch(e=>{state.matchCenterError=e.message}).finally(()=>{state.matchCenterLoading=false;if(state.page==="dailyreport")render()});
  return;
 }
 if(state.matchCenterError){c.innerHTML='<div class="notice warn">Calendario non disponibile: '+esc(state.matchCenterError)+'</div><button class="secondary" id="matchCenterReload">Riprova</button>';return}
 const rows=reportFixtures();
 const competitions=[...new Set(rows.map(f=>f._competition).filter(Boolean))];
 if(!state.matchCenterHistoryByComp&&!state.matchCenterHistoryLoading){
  state.matchCenterHistoryLoading=true;
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / DAILY INTELLIGENCE</div><h2>Daily Report</h2><p>Caricamento degli archivi storici per ciascuna competizione…</p></div></div><div class="empty">Calendario caricato: '+rows.length+' partite. Sto verificando gli archivi senza mescolare campionati diversi.</div>';
  loadDailyCompetitionHistories(competitions).then(data=>{state.matchCenterHistoryByComp=data}).finally(()=>{state.matchCenterHistoryLoading=false;if(state.page==="dailyreport")render()});
  return;
 }
 if(state.matchCenterHistoryLoading){c.innerHTML='<div class="empty">Caricamento degli archivi storici per competizione…</div>';return}
 // Le stime di tutte le partite si calcolano una volta sola, a blocchi, senza bloccare il telefono.
 const readyKey=rows.length+"|"+(rows[0]?.home||"")+"|"+(rows[rows.length-1]?.away||"");
 if(state.dailyReadyKey!==readyKey){
  if(!state.dailyReadyBuilding){state.dailyReadyBuilding=true;(async()=>{const out=[];for(let i=0;i<rows.length;i++){const f=rows[i],history=state.matchCenterHistoryByComp?.[f._competition];let m;try{m=Array.isArray(history)?estimate(f.home,f.away,history):{ok:false,reason:"Archivio storico della competizione non disponibile."}}catch(e){m={ok:false,reason:e.message}}out.push({f,m,historyAvailable:Array.isArray(history)});if(i%12===11){state.dailyReadyProgress=i+1;await new Promise(r=>setTimeout(r,0))}}
   state.dailyReady=out;state.dailyReadyKey=readyKey;state.dailyReadyBuilding=false;if(state.page==="dailyreport")render()})()}
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / DAILY INTELLIGENCE</div><h2>Daily Report</h2></div></div><div class="empty">Calcolo le stime di '+rows.length+' partite…</div>';return;
 }
 const ready=state.dailyReady,readyByFixture=new Map(ready.map(x=>[x.f,x]));
 const solid=ready.filter(x=>x.m.ok&&Math.min(...x.m.sample)>=8),limited=ready.filter(x=>x.m.ok&&Math.min(...x.m.sample)<8),missing=ready.filter(x=>!x.m.ok),archiveMissing=ready.filter(x=>!x.historyAvailable),sampleMissing=ready.filter(x=>x.historyAvailable&&!x.m.ok);
 const byDay=new Map();for(const x of rows){const k=dateKey(x.date);if(!byDay.has(k))byDay.set(k,[]);byDay.get(k).push(x)}
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / DAILY INTELLIGENCE</div><h2>Daily Report</h2><p>Calendario multi-campionato · da oggi ai prossimi 6 giorni · solo incontri futuri pubblicati.</p></div><button class="secondary" id="matchCenterReload">↻ Aggiorna</button></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">PARTITE IN FINESTRA</div><div class="metric-value">'+rows.length+'</div></div><div class="card"><div class="metric-label">CAMPIONE DISCRETO</div><div class="metric-value">'+solid.length+'</div></div><div class="card"><div class="metric-label">CAMPIONE LIMITATO</div><div class="metric-value">'+limited.length+'</div></div><div class="card"><div class="metric-label">NON VALUTABILI</div><div class="metric-value">'+missing.length+'</div></div><div class="card"><div class="metric-label">ARCHIVIO N/D</div><div class="metric-value">'+archiveMissing.length+'</div></div><div class="card"><div class="metric-label">CAMPIONE INSUFFICIENTE</div><div class="metric-value">'+sampleMissing.length+'</div></div></div>'+
 [...byDay.entries()].map(([day,fixtures])=>'<section class="panel"><div class="section-head"><div><h3>'+esc(fmtDate(day))+'</h3><p>'+fixtures.length+' incontri pubblicati</p></div></div><div class="fixture-list">'+fixtures.map(f=>{const x=readyByFixture.get(f),quality=!x||!x.historyAvailable?'ARCHIVIO N/D':!x.m.ok?'CAMPIONE INSUFFICIENTE':Math.min(...x.m.sample)>=8?'CAMPIONE DISCRETO':'CAMPIONE LIMITATO';return '<article class="fixture"><div><b>'+esc(f.home)+' – '+esc(f.away)+'</b><small>'+esc(f._competition||'Competizione N/D')+' · '+esc(f.time||'Orario N/D')+'</small><small>'+quality+(x?.m.ok?' · '+x.m.sample[0]+' casa / '+x.m.sample[1]+' trasferta':'')+'</small></div><button class="secondary" data-daily-open="'+rows.indexOf(f)+'">Apri analisi</button></article>'}).join('')+'</div></section>').join('')+
 (rows.length?'':'<div class="empty">Nessun incontro futuro pubblicato nella finestra dei prossimi 7 giorni.</div>')+
 '<p class="small-note">Ogni partita viene confrontata esclusivamente con lo storico della propria competizione. "Dati N/D" indica archivio non disponibile o campione insufficiente; non vengono mescolati risultati di campionati diversi. Tutte le partite pubblicate nei prossimi 7 giorni sono incluse, senza taglio fisso a 250.</p>';
}
function calculateOddsOutliers(rows,minBooks=4,threshold=10){
 const groups=new Map();
 for(const row of Array.isArray(rows)?rows:[]){
  if(row.player||String(row.scope||"").toLowerCase()==="player")continue;
  const eventKey=row.event_id||[row.home_team||row.event||"",row.away_team||"",row.commence_time||row.start_time||""].join("|");
  const marketKey=row.market_key||row.market||row.market_name||"";
  const base=[eventKey,marketKey,row.line??"",row.period||row.time_period||""].join("|");
  for(const book of Array.isArray(row.bookmakers)?row.bookmakers:[]){
   if(book.is_exchange===true)continue;
   const bookmaker=String(book.name||book.title||book.key||"Bookmaker");
   for(const [key,value] of Object.entries(book.outcomes||{})){
    const outcome=typeof value==="object"&&value!==null?String(value.name||value.label||key):String(key);
    const price=Number(typeof value==="object"&&value!==null?(value.price??value.odds):value);
    if(!Number.isFinite(price)||price<=1)continue;
    const id=base+"|"+outcome;
    if(!groups.has(id))groups.set(id,{event:row.event||[row.home_team,row.away_team].filter(Boolean).join(" – ")||"Evento N/D",competition:row.competition||row.league||"Competizione N/D",market:row.market_name||row.market||row.market_key||"Mercato N/D",line:row.line??null,commence:row.commence_time||row.start_time||"",outcome,prices:new Map()});
    groups.get(id).prices.set(bookmaker,{bookmaker,price,updated:book.last_update||row.last_update||null});
   }
  }
 }
 const comparisons=[],outliers=[];
 const median=values=>{const x=values.slice().sort((a,b)=>a-b),m=Math.floor(x.length/2);return x.length%2?x[m]:(x[m-1]+x[m])/2};
 for(const group of groups.values()){
  const prices=[...group.prices.values()];
  if(prices.length<minBooks)continue;
  const mid=median(prices.map(x=>x.price));
  if(!Number.isFinite(mid)||mid<=1)continue;
  comparisons.push({event:group.event,market:group.market,line:group.line,outcome:group.outcome,median:mid,books:prices.length});
  for(const item of prices){
   const deviation=(item.price/mid-1)*100;
   if(Math.abs(deviation)>=threshold)outliers.push({...group,...item,median:mid,deviation,books:prices.length});
  }
 }
 outliers.sort((a,b)=>Math.abs(b.deviation)-Math.abs(a.deviation));
 return {comparisons:comparisons.length,outliers};
}
function compareOddsSnapshots(previous,current,thresholdPct=0.1){
 const normalize=value=>String(value??"").trim().toLowerCase().replace(/\s+/g," ");
 const eventKey=row=>[row.home||"",row.away||"",row.event||"",row.competition||"",row.market||"",row.line??"",row.commence_time||""].map(normalize).join("|");
 const price=value=>{const n=Number(typeof value==="object"&&value!==null?(value.price??value.odds):value);return Number.isFinite(n)&&n>1?n:null};
 const previousRows=new Map((previous?.rows||[]).map(row=>[eventKey(row),row]));
 const movements=[];let matchedEvents=0,matchedQuotes=0,up=0,down=0,unchanged=0;
 for(const row of current?.rows||[]){
  const old=previousRows.get(eventKey(row));if(!old)continue;matchedEvents++;
  const oldBooks=new Map((old.bookmakers||[]).map(book=>[normalize(book.name),book]));
  for(const book of row.bookmakers||[]){
   const oldBook=oldBooks.get(normalize(book.name));if(!oldBook)continue;
   for(const [outcome,value] of Object.entries(book.outcomes||{})){
    const oldOutcome=Object.entries(oldBook.outcomes||{}).find(([key])=>normalize(key)===normalize(outcome));
    const before=price(oldOutcome?.[1]),after=price(value);if(before===null||after===null)continue;
    matchedQuotes++;const change=(after/before-1)*100;
    const direction=Math.abs(change)<thresholdPct?"stable":change>0?"up":"down";
    if(direction==="up")up++;else if(direction==="down")down++;else unchanged++;
    if(direction!=="stable")movements.push({event:row.event||[row.home,row.away].filter(Boolean).join(" – "),competition:row.competition||"",market:row.market||"",line:row.line??null,commence:row.commence_time||"",bookmaker:book.name||"Bookmaker",outcome,previous:before,current:after,change,direction});
   }
  }
 }
 movements.sort((a,b)=>Math.abs(b.change)-Math.abs(a.change));
 return {previousAt:previous?.capturedAt||null,currentAt:current?.capturedAt||null,matchedEvents,matchedQuotes,up,down,unchanged,movements};
}
function renderOddsOutliers(c){
 const feed=state.marketOdds,rows=feed?.odds||[];
 if(!feed){
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MARKET QUALITY</div><h2>Odds Outliers</h2><p>Individua prezzi che si discostano in modo rilevante dalla mediana degli altri bookmaker sullo stesso evento e mercato.</p></div></div><div class="panel"><div class="empty">'+(state.oddsLoading?'Caricamento feed quote reali…':esc(state.oddsError||'Feed quote non ancora caricato.'))+'</div><button class="primary" id="refreshOdds" '+(state.oddsLoading?'disabled':'')+'>Carica / aggiorna quote</button></div>';
  if(!state.oddsLoading&&!state.oddsError)loadOdds();
  return;
 }
 const result=calculateOddsOutliers(rows,4,10),out=result.outliers;
 const cards=out.slice(0,60).map(x=>'<article class="fixture" style="display:block"><div class="section-head"><div><b>'+esc(x.event)+'</b><small>'+esc(x.competition)+' · '+esc(x.market)+(x.line!==null?' · Linea '+esc(x.line):'')+' · '+esc(x.outcome)+'</small></div><span class="tag '+(x.deviation>0?'tag-good':'tag-warn')+'">'+(x.deviation>0?'+':'')+x.deviation.toFixed(1)+'%</span></div><div class="actions"><b>'+esc(bk(x.bookmaker))+'</b><span class="tag">Quota '+x.price.toFixed(2)+'</span><span class="tag">Mediana '+x.median.toFixed(2)+'</span></div><small>Confronto su '+x.books+' bookmaker · aggiornamento '+esc(x.updated||'non dichiarato')+'</small></article>').join('');
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MARKET QUALITY</div><h2>Odds Outliers</h2><p>Prezzi anomali rispetto alla mediana dei bookmaker sullo stesso evento, mercato, linea ed esito.</p></div><button class="secondary" id="refreshOdds">↻ Aggiorna feed</button></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">CONFRONTI VALIDI</div><div class="metric-value">'+result.comparisons+'</div><div class="metric-foot">Almeno 4 bookmaker distinti</div></div><div class="card"><div class="metric-label">SCOSTAMENTI RILEVATI</div><div class="metric-value">'+out.length+'</div><div class="metric-foot">Differenza assoluta ≥ 10%</div></div><div class="card"><div class="metric-label">RIGHE FEED</div><div class="metric-value">'+rows.length+'</div><div class="metric-foot">Feed '+esc(feed.provider||'provider N/D')+'</div></div></div>'+
 (cards?'<div class="fixture-list">'+cards+'</div>':'<div class="empty">Nessuno scostamento oltre la soglia. Non significa che tutti i prezzi siano convenienti.</div>')+
 '<p class="small-note">La mediana è un riferimento descrittivo, non una probabilità equa né una stima del valore atteso. Sono confrontati solo esiti dello stesso evento, mercato, linea e periodo, con almeno 4 bookmaker distinti. Uno scostamento non è una raccomandazione di scommessa: verifica sempre orario, disponibilità e aggiornamento della quota.</p>';
}
async function renderOddsMovement(c){
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / ODDS INTELLIGENCE</div><h2>Odds Movement Tracker</h2><p>Caricamento dello storico condiviso e confronto delle rilevazioni reali…</p></div></div><div class="empty">Lettura archivio quote automatico.</div>';
 let shared=[],archiveWarning='';
 try{
  const response=await fetch('./data/odds-history/snapshots.json',{cache:'no-cache'});
  if(!response.ok)throw new Error('HTTP '+response.status);
  const data=await response.json();
  if(!Array.isArray(data))throw new Error('Formato archivio non valido');
  shared=data;
 }catch(error){archiveWarning='Archivio condiviso non raggiungibile ('+error.message+'): mostro le sole rilevazioni locali.'}
 if(state.page!=='oddsmovement')return;
 const combined=[...shared,...readWpStore('winpulse-odds-snapshots')];
 const unique=new Map();
 for(const snap of combined){if(snap&&snap.capturedAt)unique.set(snap.capturedAt,snap)}
 const snapshots=[...unique.values()].sort((a,b)=>new Date(b.capturedAt)-new Date(a.capturedAt)).slice(0,30);
 const latest=snapshots[0],previous=snapshots[1];
 const latestIsPartial=Boolean(latest&&(latest.truncated||Number(latest.returned||0)>(latest.rows||[]).length));
 const audit=latest&&previous?compareOddsSnapshots(previous,latest,0.1):null;
 const movements=audit?.movements||[];
 const rows=movements.slice(0,100).map(x=>[
  esc(x.event),esc(x.market)+(x.line!==null?' · '+esc(x.line):'')+' · '+esc(x.outcome),
  esc(bk(x.bookmaker)),x.previous.toFixed(2),x.current.toFixed(2),
  '<span style="color:'+(x.direction==='up'?'#16a34a':'#dc2626')+'">'+(x.change>0?'+':'')+x.change.toFixed(2)+'%</span>'
 ]);
 const latestLabel=latest?new Date(latest.capturedAt).toLocaleString('it-IT'):'N/D';
 const previousLabel=previous?new Date(previous.capturedAt).toLocaleString('it-IT'):'N/D';
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / ODDS INTELLIGENCE</div><h2>Odds Movement Tracker</h2><p>Confronto tra le ultime due rilevazioni automatiche condivise, con fallback alle rilevazioni manuali locali.</p></div><button class="secondary" id="captureOddsSnapshot" '+(!state.marketOdds?.odds?.length?'disabled':'')+'>Registra snapshot locale</button></div>'+
 (archiveWarning?'<div class="notice">'+esc(archiveWarning)+'</div>':'')+
 '<div class="grid"><div class="card"><div class="metric-label">SNAPSHOT CONDIVISI</div><div class="metric-value">'+shared.length+'</div><div class="metric-foot">Archivio pubblico automatico</div></div><div class="card"><div class="metric-label">ULTIMA RILEVAZIONE</div><div class="metric-value" style="font-size:15px">'+latestLabel+'</div><div class="metric-foot">Precedente: '+previousLabel+'</div></div><div class="card"><div class="metric-label">QUOTE CONFRONTATE</div><div class="metric-value">'+(audit?.matchedQuotes||0)+'</div><div class="metric-foot">Stesso evento, mercato, bookmaker ed esito</div></div><div class="card"><div class="metric-label">QUOTE SALITE / SCESE</div><div class="metric-value">'+(audit?(audit.up+' / '+audit.down):'N/D')+'</div><div class="metric-foot">Invariate: '+(audit?.unchanged??'N/D')+'</div></div></div>'+
 (!previous?'<div class="empty">Servono almeno due snapshot condivisi per mostrare i movimenti. Al momento è disponibile una sola rilevazione automatica: la prossima acquisizione completerà il confronto.</div>':movements.length?'<div class="panel">'+table(['EVENTO','MERCATO / ESITO','BOOKMAKER','PRECEDENTE','ATTUALE','VARIAZIONE'],rows)+'</div>':'<div class="empty">Nessuna variazione oltre 0,1% tra le ultime due rilevazioni. Sono state confrontate '+audit.matchedQuotes+' quote corrispondenti.</div>')+
 '<p class="small-note">Ultimo snapshot: '+(latest?.feedAt ? 'feed aggiornato '+esc(new Date(latest.feedAt).toLocaleString('it-IT')) : 'orario feed non dichiarato')+'. '+(latestIsPartial?'Attenzione: rilevazione parziale, '+(latest?.returned||'più')+' elementi nel feed, '+(latest?.rows?.length||0)+' righe conservate.':'')+' Non vengono ricostruite quote non registrate. Un movimento non è una raccomandazione di scommessa.</p>';
}
function uniquePredictionSamples(records){
 const rows=Array.isArray(records)?records:[];
 const unique=new Map(),unkeyed=[];
 rows.forEach((row,index)=>{
  const date=String(row.date||"").slice(0,10),home=String(row.home||"").trim(),away=String(row.away||"").trim(),market=String(row.market||"").trim();
  if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||!home||!away||!market){unkeyed.push(row);return}
  const key=[String(row.competition||""),date,home.toLocaleLowerCase("it"),away.toLocaleLowerCase("it"),market.toLocaleLowerCase("it")].join("|");
  const previous=unique.get(key);
  if(!previous){unique.set(key,{row,index});return}
  const currentTime=Date.parse(row.savedAt||""),previousTime=Date.parse(previous.row.savedAt||"");
  if(Number.isFinite(currentTime)&&(!Number.isFinite(previousTime)||currentTime<previousTime))unique.set(key,{row,index});
 });
 return [...unique.values()].sort((a,b)=>a.index-b.index).map(x=>x.row).concat(unkeyed);
}
function calculateModelAccuracy(records){
 const unique=uniquePredictionSamples(records);
 const done=unique.filter(x=>x.status==="won"||x.status==="lost");
 const calibrated=done.filter(x=>x.prob!==null&&x.prob!==undefined&&x.prob!==""&&Number.isFinite(Number(x.prob))&&Number(x.prob)>=0&&Number(x.prob)<=100);
 const wins=done.filter(x=>x.status==="won").length;
 const brier=calibrated.length?calibrated.reduce((sum,x)=>sum+Math.pow(Number(x.prob)/100-(x.status==="won"?1:0),2),0)/calibrated.length:null;
 const logLoss=calibrated.length?calibrated.reduce((sum,x)=>{const p=Math.max(0.000001,Math.min(0.999999,Number(x.prob)/100)),y=x.status==="won"?1:0;return sum-(y*Math.log(p)+(1-y)*Math.log(1-p))},0)/calibrated.length:null;
 const bins=Array.from({length:10},(_,i)=>({label:(i*10)+"–"+(i===9?100:(i+1)*10)+"%",n:0,p:0,w:0}));
 for(const x of calibrated){const p=Number(x.prob)/100,index=Math.min(9,Math.floor(p*10)),b=bins[index];b.n++;b.p+=p;b.w+=x.status==="won"?1:0}
 const populated=bins.filter(x=>x.n);
 const ece=calibrated.length?populated.reduce((sum,x)=>sum+x.n/calibrated.length*Math.abs(x.p/x.n-x.w/x.n),0):null;
 const byMarket=new Map(),byModel=new Map();
 for(const x of calibrated){
  const market=String(x.market||"Mercato N/D"),model=String(x.model||"Modello N/D");
  const m=byMarket.get(market)||{n:0,w:0,brier:0};m.n++;if(x.status==="won")m.w++;m.brier+=Math.pow(Number(x.prob)/100-(x.status==="won"?1:0),2);byMarket.set(market,m);
  const v=byModel.get(model)||{n:0,brier:0};v.n++;v.brier+=Math.pow(Number(x.prob)/100-(x.status==="won"?1:0),2);byModel.set(model,v);
 }
 const roiRows=done.filter(x=>x.odd!==null&&x.odd!==undefined&&x.odd!==""&&Number.isFinite(Number(x.odd))&&Number(x.odd)>1);
 const profit=roiRows.reduce((sum,x)=>sum+(x.status==="won"?Number(x.odd)-1:-1),0);
 return {done,wins,calibrated,brier,logLoss,ece,bins:populated,byMarket,byModel,roiN:roiRows.length,profit,roi:roiRows.length?profit/roiRows.length*100:null,duplicatesRemoved:Math.max(0,records.length-unique.length)};
}
function calculateChronologicalMarketAudit(records){
 const valid=uniquePredictionSamples(records).filter(x=>(x.status==="won"||x.status==="lost")&&/^\d{4}-\d{2}-\d{2}/.test(String(x.date||""))).map(x=>({...x,_day:String(x.date).slice(0,10)}));
 const groups=new Map();
 for(const row of valid){const key=String(row.market||"Mercato N/D");if(!groups.has(key))groups.set(key,[]);groups.get(key).push(row)}
 const metric=(rows,field)=>{const use=rows.filter(x=>x[field]!==null&&x[field]!==undefined&&x[field]!==""&&Number.isFinite(Number(x[field]))&&Number(x[field])>=0&&Number(x[field])<=100);return{n:use.length,brier:use.length?use.reduce((s,x)=>s+Math.pow(Number(x[field])/100-(x.status==="won"?1:0),2),0)/use.length:null}};
 const skill=(candidate,baseline)=>candidate.brier===null||baseline.brier===null||baseline.brier===0?null:(baseline.brier-candidate.brier)/baseline.brier*100;
 return [...groups.entries()].map(([market,rows])=>{
  rows.sort((a,b)=>a._day.localeCompare(b._day)||String(a.savedAt||"").localeCompare(String(b.savedAt||"")));
  const days=[...new Set(rows.map(x=>x._day))].sort(),split=Math.max(1,Math.floor(days.length*.6)),testDays=new Set(days.slice(split)),test=rows.filter(x=>testDays.has(x._day));
  const train=rows.filter(x=>!testDays.has(x._day));
  const model=metric(test,"modelProb"),marketMetric=metric(test,"marketProb"),combined=metric(test,"prob");
  const eligible=rows.length>=30&&train.length>=10&&test.length>=10&&model.n>=10&&marketMetric.n>=10&&combined.n>=10;
  return{name:market,total:rows.length,train:train.length,test:test.length,testStart:days[split]||null,testEnd:days.at(-1)||null,eligible,model,market:marketMetric,combined,modelVsMarket:skill(model,marketMetric),combinedVsMarket:skill(combined,marketMetric)};
 }).sort((a,b)=>b.total-a.total);
}
function renderModelTuning(){
 const d=state.modelTuning;if(!d)return "";
 const rows=(d.reliability||[]).map(b=>{const diff=b.observed-b.predicted;return '<tr><td>'+esc(b.range)+'</td><td>'+b.n+'</td><td>'+b.predicted.toFixed(1)+'%</td><td>'+b.observed.toFixed(1)+'%</td><td class="'+(Math.abs(diff)<=4?"sheet-good":Math.abs(diff)<=8?"sheet-warn":"sheet-low")+'">'+(diff>=0?"+":"")+diff.toFixed(1)+'</td></tr>'}).join("");
 return '<section class="panel"><div class="section-head"><div><div class="auto-kicker">WINPULSE / AUTOCORREZIONE</div><h3>Quando diciamo X%, esce davvero X%?</h3><p class="small-note">Ultima ricalibrazione '+new Date(d.generatedAt).toLocaleString("it-IT")+' su '+d.sample.matches+' partite di '+d.sample.leagues+' campionati. Verifica sulle '+d.sample.holdout+' partite più recenti (dal '+fmtDate(d.sample.holdoutFrom)+'), mai usate per regolare il modello.</p></div></div>'+
 '<div class="table-wrap"><table class="ref-table"><thead><tr><th>Probabilità stimata</th><th>Casi</th><th>Media stimata</th><th>Uscita reale</th><th>Scarto</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+
 '<p class="small-note">Correzione di fiducia: '+(d.calibration?.adopted?'attiva (fattore '+d.params.temperature+'): il modello tendeva a essere troppo sicuro, le percentuali vengono avvicinate al 50% quanto basta.':'non necessaria in questo momento.')+' Parametri: peso xG '+d.params.xgWeight+', emivita forma '+d.params.halfLifeDays+' giorni.</p></section>';
}
async function renderModelAccuracy(c){
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MODEL AUDIT</div><h2>Model Accuracy Lab</h2><p>Caricamento delle previsioni archiviate e verifica delle metriche…</p></div></div><div class="empty">Lettura archivio condiviso e registro locale.</div>';
 let shared=[],sourceNotice="";
 try{
  const response=await fetch("./api/predictions",{cache:"no-store"});
  const data=await response.json();
  if(!response.ok||!Array.isArray(data.predictions))throw Error(data.error||"Archivio condiviso non disponibile");
  shared=data.predictions.flatMap(ticket=>(ticket.picks||[]).map(p=>({...p,status:p.result||"pending",savedAt:ticket.savedAt,source:"Archivio condiviso"})));
 }catch(error){sourceNotice="Archivio condiviso non raggiungibile: "+error.message+". Sono mostrate solo le registrazioni locali."}
 const key=x=>[x.competition||"",String(x.date||"").slice(0,10),x.home||"",x.away||"",x.market||"",x.prob??"",x.odd??"",x.model||""].join("|").toLocaleLowerCase("it");
 const seen=new Set(),records=[];
 for(const x of [...shared,...readPredictionLog().map(p=>({...p,source:"Registro locale"}))]){
  const id=key(x);if(seen.has(id))continue;seen.add(id);records.push(x);
 }
 if(state.page!=="modelaccuracy")return;
 const result=calculateModelAccuracy(records),done=result.done,calibrated=result.calibrated;
 const score=v=>v===null||!Number.isFinite(v)?"N/D":v.toFixed(3);
 const calibration=result.bins.map(x=>[x.label,x.n,(100*x.p/x.n).toFixed(1)+"%",(100*x.w/x.n).toFixed(1)+"%",(100*(x.w/x.n-x.p/x.n)).toFixed(1)+" pp"]);
 const markets=[...result.byMarket.entries()].sort((a,b)=>b[1].n-a[1].n).map(([k,v])=>[esc(k),v.n,v.w,(100*v.w/v.n).toFixed(1)+"%",(v.brier/v.n).toFixed(3)]);
 const chronological=calculateChronologicalMarketAudit(records);
 const chronoRows=chronological.map(x=>[esc(x.name),x.total,x.train,x.test,x.testStart&&x.testEnd?x.testStart+" → "+x.testEnd:"N/D",x.eligible?score(x.model.brier):"Campione insufficiente",x.eligible?score(x.market.brier):"N/D",x.eligible?score(x.combined.brier):"N/D",x.eligible?(x.modelVsMarket>=0?"+":"")+x.modelVsMarket.toFixed(1)+"%":"N/D",x.eligible?(x.combinedVsMarket>=0?"+":"")+x.combinedVsMarket.toFixed(1)+"%":"N/D"]);
 const models=[...result.byModel.entries()].sort((a,b)=>b[1].n-a[1].n).map(([k,v])=>[esc(k),v.n,(v.brier/v.n).toFixed(3)]);
 const sampleLabel=calibrated.length>=100?"Campione ampio":calibrated.length>=30?"Campione iniziale":"Campione insufficiente";
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MODEL AUDIT</div><h2>Model Accuracy Lab</h2><p>Metriche calcolate sulle selezioni archiviate con probabilità registrata e risultato verificato.</p></div><span class="tag">'+sampleLabel.toUpperCase()+'</span></div>'+renderModelTuning()+
 (sourceNotice?'<div class="notice warn">'+esc(sourceNotice)+'</div>':'<div class="notice">Archivio condiviso sincronizzato · '+shared.length+' selezioni lette. Duplicati esclusi: '+result.duplicatesRemoved+'. Ogni partita e mercato conta una sola volta nelle metriche.</div>')+
 '<div class="grid"><div class="card"><div class="metric-label">SELEZIONI VERIFICATE</div><div class="metric-value">'+done.length+'</div><div class="metric-foot">'+result.wins+' positive · '+(done.length-result.wins)+' negative</div></div><div class="card"><div class="metric-label">PROBABILITÀ VALUTABILI</div><div class="metric-value">'+calibrated.length+'</div><div class="metric-foot">Campione per Brier e Log Loss</div></div><div class="card"><div class="metric-label">BRIER SCORE</div><div class="metric-value">'+score(result.brier)+'</div><div class="metric-foot">Più basso è meglio</div></div><div class="card"><div class="metric-label">LOG LOSS</div><div class="metric-value">'+score(result.logLoss)+'</div><div class="metric-foot">Penalizza le stime troppo sicure</div></div><div class="card"><div class="metric-label">ERRORE CALIBRAZIONE</div><div class="metric-value">'+(result.ece===null?"N/D":(100*result.ece).toFixed(1)+"%")+'</div><div class="metric-foot">Errore assoluto pesato per fascia</div></div><div class="card"><div class="metric-label">ROI TEORICO UNITARIO</div><div class="metric-value">'+(result.roi===null?"N/D":(result.roi>=0?"+":"")+result.roi.toFixed(1)+"%")+'</div><div class="metric-foot">'+result.roiN+' esiti con quota registrata · 1 unità per selezione</div></div></div>'+
 '<div class="panel"><h3>Calibrazione per fascia</h3><p class="small-note">Probabilità media dichiarata contro frequenza realmente osservata. Le fasce con meno di 10 casi sono evidenziate come campioni ridotti.</p>'+(calibration.length?table(["FASCIA","N","PROB. MEDIA","ESITI POSITIVI","SCARTO"],calibration.map((r)=>[r[0],r[1]<10?'<b>'+r[1]+' · ridotto</b>':r[1],...r.slice(2)])):'<div class="empty">Nessuna selezione con probabilità e risultato verificato.</div>')+'</div>'+
 '<div class="panel"><h3>Prestazioni per mercato</h3>'+(markets.length?table(["MERCATO","N","POSITIVE","FREQUENZA","BRIER"],markets):'<div class="empty">Campione non ancora disponibile.</div>')+'</div>'+
 '<div class="panel"><h3>Verifica cronologica fuori campione per mercato</h3><p class="small-note">Le previsioni sono ordinate per data e deduplicate per competizione, partita e mercato: se la stessa selezione è stata salvata più volte, conta solo la prima registrazione. Il 60% iniziale forma lo storico e il 40% finale è il test fuori campione. Lo skill score indica di quanto il Brier del modello/combinato migliora (+) o peggiora (−) rispetto al mercato: valori positivi sono migliori. Servono almeno 30 partite uniche, 10 nello storico e 10 nel test, con almeno 10 probabilità valide per ciascun confronto. Le schedine salvate prima dell’introduzione dei campi separati non contengono modelProb e marketProb: non sono ricostruibili retroattivamente e saranno escluse dal confronto. Non è una ricalibrazione automatica.</p>'+(chronoRows.length?table(["MERCATO","N UNICHE","N STORICO","N TEST","PERIODO TEST","BRIER MODELLO","BRIER MERCATO","BRIER COMBINATO","SKILL MODELLO","SKILL COMBINATO"],chronoRows):'<div class="empty">Date e campioni non ancora sufficienti per il test cronologico.</div>')+'</div>'+
 '<div class="panel"><h3>Prestazioni per modello dichiarato</h3>'+(models.length?table(["MODELLO","N","BRIER"],models):'<div class="empty">Versione modello non disponibile nelle selezioni verificate.</div>')+'</div>'+
 renderBacktestPanel(state.results)+
 '<p class="small-note">Il ROI è una simulazione a stake unitario per selezione, al prezzo registrato, senza commissioni, limiti o variazioni di quota; non rappresenta rendimento ottenibile. Brier, Log Loss e calibrazione descrivono lo storico e non garantiscono risultati futuri. Sotto 30 previsioni il campione è insufficiente per conclusioni robuste; le fasce con meno di 10 casi non sono interpretabili.</p>';
}
function renderPerformanceTracker(c){
 const allRows=(state.results||[]).filter(played).slice().sort((a,b)=>dateKey(b.date).localeCompare(dateKey(a.date)));
 const range=state.performanceRange||"all",rows=range==="all"?allRows:allRows.slice(0,Number(range));
 const stats={n:rows.length,gf:0,ga:0,o15:0,o25:0,goal:0,htN:0,htGoals:0,secondN:0,secondGoals:0};
 const teams=new Map();const get=name=>{if(!teams.has(name))teams.set(name,{name,n:0,gf:0,ga:0,o25:0,goal:0,htN:0,htg:0,stN:0,stg:0});return teams.get(name)};
 for(const r of rows){const h=num(r.ft_home),a=num(r.ft_away);stats.gf+=h;stats.ga+=a;if(h+a>=2)stats.o15++;if(h+a>=3)stats.o25++;if(h>0&&a>0)stats.goal++;
  const H=get(r.home),A=get(r.away);for(const [t,sc,con] of [[H,h,a],[A,a,h]]){t.n++;t.gf+=sc;t.ga+=con;if(h+a>=3)t.o25++;if(h>0&&a>0)t.goal++}
  const hh=num(r.ht_home),ha=num(r.ht_away);if(hh!==null&&ha!==null&&h>=hh&&a>=ha){stats.htN++;stats.htGoals+=hh+ha;stats.secondN++;stats.secondGoals+=(h-hh)+(a-ha);for(const t of [H,A]){t.htN++;t.htg+=hh+ha;t.stN++;t.stg+=(h-hh)+(a-ha)}}
 }
 const top=[...teams.values()].sort((a,b)=>b.gf/Math.max(1,b.n)-a.gf/Math.max(1,a.n)).slice(0,15);
 const rangeLabel=range==="all"?"tutta la stagione":"ultime "+range+" partite";
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PERFORMANCE LAB</div><h2>Performance Tracker</h2><p>Prestazioni osservate sui risultati conclusi del campionato selezionato. Nessun xG viene simulato se la fonte non lo fornisce.</p></div></div>'+
 '<div class="panel perf-range"><b>FINESTRA DI ANALISI</b><div class="actions"><button class="secondary" data-perf-range="5">Ultime 5</button><button class="secondary" data-perf-range="10">Ultime 10</button><button class="secondary" data-perf-range="20">Ultime 20</button><button class="secondary" data-perf-range="all">Stagione</button></div><p class="small-note">Campione attivo: '+esc(rangeLabel)+' · '+rows.length+' partite disponibili.</p></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">PARTITE ANALIZZATE</div><div class="metric-value">'+stats.n+'</div></div><div class="card"><div class="metric-label">OVER 2.5</div><div class="metric-value">'+(stats.n?(100*stats.o25/stats.n).toFixed(1)+'%':'N/D')+'</div></div><div class="card"><div class="metric-label">GOAL</div><div class="metric-value">'+(stats.n?(100*stats.goal/stats.n).toFixed(1)+'%':'N/D')+'</div></div><div class="card"><div class="metric-label">GOL MEDI / PARTITA</div><div class="metric-value">'+(stats.n?((stats.gf+stats.ga)/stats.n).toFixed(2):'N/D')+'</div></div></div>'+
 '<div class="panel"><h3>Produzione e concessione · squadre</h3>'+table(['SQUADRA','PG','GOL FATTI / PG','GOL SUBITI / PG','OVER 2.5','GOAL'],top.map(t=>[esc(t.name),t.n,(t.gf/t.n).toFixed(2),(t.ga/t.n).toFixed(2),(100*t.o25/t.n).toFixed(1)+'%',(100*t.goal/t.n).toFixed(1)+'%']))+'</div>'+
 '<div class="panel"><h3>Ripartizione temporale</h3><div class="grid"><div class="card"><div class="metric-label">CAMPIONI CON HT VALIDO</div><div class="metric-value">'+stats.htN+'</div></div><div class="card"><div class="metric-label">GOL MEDI 1° TEMPO</div><div class="metric-value">'+(stats.htN?(stats.htGoals/stats.htN).toFixed(2):'N/D')+'</div></div><div class="card"><div class="metric-label">GOL MEDI 2° TEMPO</div><div class="metric-value">'+(stats.secondN?(stats.secondGoals/stats.secondN).toFixed(2):'N/D')+'</div></div></div></div>'+
 '<p class="small-note">Il confronto prestazione/risultato è limitato ai dati effettivamente presenti: gol FT e, se disponibili, HT. xG, tiri e occasioni non sono inferiti dai punteggi. Dati relativi al campionato selezionato.</p>';
}
function renderTeamDNA(c){
 const teams=[...new Set((state.results||[]).filter(played).flatMap(r=>[r.home,r.away]))].sort((a,b)=>a.localeCompare(b,'it'));
 const chosen=teams.includes(state.teamDNASelection)?state.teamDNASelection:teams[0];state.teamDNASelection=chosen;
 if(!chosen){c.innerHTML='<div class="empty">Nessuna squadra con risultati conclusi disponibili nel campionato selezionato.</div>';return}
 const leagueStats=new Map();
 const ensureTeam=name=>{if(!leagueStats.has(name))leagueStats.set(name,{name,n:0,pts:0,gf:0,ga:0,form:[]});return leagueStats.get(name)};
 for(const r of (state.results||[]).filter(played).slice().sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)))){
  const hg=num(r.ft_home),ag=num(r.ft_away);if(hg===null||ag===null)continue;
  const H=ensureTeam(r.home),A=ensureTeam(r.away);H.n++;A.n++;H.gf+=hg;H.ga+=ag;A.gf+=ag;A.ga+=hg;
  const hp=hg>ag?3:hg===ag?1:0,ap=ag>hg?3:ag===hg?1:0;H.pts+=hp;A.pts+=ap;H.form.push(hp);A.form.push(ap);
 }
 const rated=[...leagueStats.values()].map(t=>{const ppg=t.n?t.pts/t.n:0,gd=t.n?(t.gf-t.ga)/t.n:0,last=t.form.slice(-5),form=last.reduce((a,b)=>a+b,0);const score=ppg/3*40+Math.max(0,Math.min(1,(gd+2)/4))*30+form/15*30;return{...t,ppg,gd,form,score}}).sort((a,b)=>b.score-a.score);
 const rating=rated.find(x=>x.name===chosen),ratingRank=rated.findIndex(x=>x.name===chosen)+1;
 const games=(state.results||[]).filter(played).slice().sort((a,b)=>dateKey(b.date).localeCompare(dateKey(a.date)));
 const rows=games.filter(r=>r.home===chosen||r.away===chosen),last=rows.slice(0,10);
 const s={n:rows.length,w:0,d:0,l:0,gf:0,ga:0,homeN:0,homeGF:0,homeGA:0,awayN:0,awayGF:0,awayGA:0,htN:0,htFirst:0,second:0,scored:0,conceded:0};
 for(const r of rows){const home=r.home===chosen,forG=num(home?r.ft_home:r.ft_away),against=num(home?r.ft_away:r.ft_home);s.gf+=forG;s.ga+=against;if(forG>against)s.w++;else if(forG===against)s.d++;else s.l++;if(forG>0)s.scored++;if(against>0)s.conceded++;if(home){s.homeN++;s.homeGF+=forG;s.homeGA+=against}else{s.awayN++;s.awayGF+=forG;s.awayGA+=against}const ht=num(home?r.ht_home:r.ht_away),op=num(home?r.ht_away:r.ht_home);if(ht!==null&&op!==null&&forG>=ht&&against>=op){s.htN++;s.htFirst+=ht+op;s.second+=(forG-ht)+(against-op)}}
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / TEAM DNA</div><h2>Identità statistica squadra</h2><p>Profilo descrittivo basato sulle partite concluse disponibili.</p></div></div><div class="panel"><label for="teamDNASelect">SQUADRA</label><select id="teamDNASelect">'+teams.map(t=>'<option value="'+esc(t)+'" '+(t===chosen?'selected':'')+'>'+esc(t)+'</option>').join('')+'</select></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">TEAM STRENGTH INDEX</div><div class="metric-value">'+(rating?rating.score.toFixed(1)+'/100':'N/D')+'</div><div class="metric-foot">'+(rating?'Posizione '+ratingRank+' / '+rated.length+' · indice descrittivo':'Campione insufficiente')+'</div></div><div class="card"><div class="metric-label">PARTITE</div><div class="metric-value">'+s.n+'</div></div><div class="card"><div class="metric-label">V / N / P</div><div class="metric-value">'+s.w+' / '+s.d+' / '+s.l+'</div></div><div class="card"><div class="metric-label">GOL FATTI / PARTITA</div><div class="metric-value">'+(s.n?(s.gf/s.n).toFixed(2):'N/D')+'</div></div><div class="card"><div class="metric-label">GOL SUBITI / PARTITA</div><div class="metric-value">'+(s.n?(s.ga/s.n).toFixed(2):'N/D')+'</div></div></div>'+
 '<div class="panel"><h3>Classifica Team Strength · campionato attivo</h3><p class="small-note">Indice descrittivo 0–100: punti per partita (40%), differenza reti per partita (30%) e punti nelle ultime 5 gare (30%). Non è una probabilità di vittoria.</p>'+table(["POS.","SQUADRA","INDICE","PT/PARTITA","DIFF. RETI/PARTITA","ULTIME 5"],rated.slice(0,10).map((t,i)=>[i+1,esc(t.name),t.score.toFixed(1),t.ppg.toFixed(2),t.gd.toFixed(2),t.form]))+'</div><div class="panel"><h3>Profilo casa / trasferta</h3>'+table(['CONTESTO','PG','GF / PG','GS / PG'],[['Casa',s.homeN,s.homeN?(s.homeGF/s.homeN).toFixed(2):'N/D',s.homeN?(s.homeGA/s.homeN).toFixed(2):'N/D'],['Trasferta',s.awayN,s.awayN?(s.awayGF/s.awayN).toFixed(2):'N/D',s.awayN?(s.awayGA/s.awayN).toFixed(2):'N/D']])+'</div>'+
 '<div class="panel"><h3>Comportamento temporale</h3>'+table(['INDICATORE','VALORE'],[['Segna almeno un gol',(s.n?100*s.scored/s.n:0).toFixed(1)+'%'],['Subisce almeno un gol',(s.n?100*s.conceded/s.n:0).toFixed(1)+'%'],['Campioni con HT valido',s.htN],['Gol medi 1° tempo',s.htN?(s.htFirst/s.htN).toFixed(2):'N/D'],['Gol medi 2° tempo',s.htN?(s.second/s.htN).toFixed(2):'N/D']])+'</div>'+
 '<div class="panel"><h3>Ultime 10 partite disponibili</h3>'+table(['DATA','AVVERSARIO','RISULTATO','ESITO'],last.map(r=>{const home=r.home===chosen,forG=num(home?r.ft_home:r.ft_away),against=num(home?r.ft_away:r.ft_home);return [fmtDate(r.date),esc(home?r.away:r.home),forG+'–'+against,forG>against?'V':forG===against?'N':'P']}))+'</div>'+
 '<p class="small-note">Team DNA descrive il campione archiviato del campionato attivo. Non deduce tattiche, intensità, xG o qualità delle occasioni dai soli risultati. Il profilo cambia con la selezione del campionato.</p>';
}

const NAV_SECTIONS=[
 {id:"oggi",icon:"📅",label:"Oggi",pages:[["home","Panoramica"],["myteams","Le mie squadre"],["chat","Chiedi a Mister"],["dailydoubles","Quota del giorno"],["radar","Radar partite"],["events","Calendario"],["live","Live"],["dailyreport","Report del giorno"],["alerts","Avvisi"]]},
 {id:"partita",icon:"🧠",label:"Partita",pages:[["analysis","Scheda partita"],["lineups","Probabili formazioni"],["counter","Controanalisi"],["comparator","Confronto squadre"],["intelligence","Scanner mercati"]]},
 {id:"schedina",icon:"🎟",label:"Schedina",pages:[["smartslip","Generatore schedina"],["builder","La mia schedina"],["odds","Quote"],["valuescanner","Modello vs mercato"],["oddsoutliers","Quote anomale"],["oddshistory","Storico quote"],["oddsdrops","Quote in calo"],["calculator","Probabilità vera"],["playerprops","Quote giocatori"]]},
 {id:"stats",icon:"📊",label:"Statistiche",pages:[["leagues","Campionati"],["standings","Classifiche"],["teams","Squadre"],["performance","Rendimento squadre"],["teamdna","Identità squadra"],["players","Giocatori"],["playerintel","Classifiche giocatori"],["playerarchive","Partite giocatori"],["trends","Trend"],["streaks","Serie"],["matcharchive","Archivio partite"]]},
 {id:"giocate",icon:"🏅",label:"Le mie giocate",pages:[["mystats","Le mie statistiche"],["bankroll","Il mio saldo"],["ticketarchive","Archivio schedine"],["saved","Analisi salvate"],["modelaccuracy","Affidabilità modello"],["reliability","Mercati affidabili"],["predictions","Registro previsioni"],["validation","Verifica storica"],["publicarchive","Risultati verificati"]]},
 {id:"altro",icon:"⚙",label:"Altro",pages:[["studio","Studio video"],["guide","Guida"],["datacontrol","Controllo dati"]]}];
function sectionOf(page){return NAV_SECTIONS.find(s=>s.pages.some(x=>x[0]===page))||null}
function updateSectionTabs(){const box=document.getElementById("sectionTabs");if(!box)return;const sec=sectionOf(state.page);if(!sec||sec.pages.length<2){box.hidden=true;box.innerHTML="";return}box.hidden=false;box.innerHTML='<span class="section-tabs-title">'+sec.icon+' '+esc(sec.label)+'</span><div class="section-tabs-row">'+sec.pages.map(([id,l])=>'<button type="button" class="'+(id===state.page?"on":"")+'" data-page="'+id+'">'+esc(l)+'</button>').join("")+'</div>';const on=box.querySelector(".on");if(on&&on.scrollIntoView)try{on.scrollIntoView({block:"nearest",inline:"center"})}catch{}}
const TODAY_GROUPS=["Esito finale","Doppia chance","Under/Over","Goal/No Goal","Multigol","Gol squadre"];
async function loadTodayPicks(){
 if(state.todayPicksLoading)return;state.todayPicksLoading=true;
 try{
  const today=romeToday();
  const fixtures=(await getAllUpcomingForAuto(SMART_TOP_COMPS.filter(x=>COMPS[x]))).filter(r=>dateKey(r.date)===today&&isFutureFixture(r));
  const byComp={};for(const f of fixtures)(byComp[f._competition]||(byComp[f._competition]=[])).push(f);
  const best=[];
  for(const [comp,list] of Object.entries(byComp)){
   const hist=(await loadResultsFor(comp)).filter(played);
   const mf=loadMarketFixtures(comp);for(let i=0;i<40&&mf?.loading;i++)await new Promise(r=>setTimeout(r,100));
   // Per ogni mercato si calcola la probabilità media sulle partite di oggi: si sceglie la giocata che stacca di più quella media
   // (non la più alta in assoluto, che darebbe sempre mercati quasi scontati con la stessa percentuale).
   const allC=list.map(f=>smartCandidates(f,hist,{minProb:0,realOnly:false,market:true,all:true}).filter(x=>TODAY_GROUPS.includes(x.group)&&(!x.real||x.odd>=1.2)));
   const avg={};for(const cs of allC)for(const x of cs){(avg[x.market]??=[]).push(x.prob)}
   for(const k in avg)avg[k]=avg[k].reduce((a,b)=>a+b,0)/avg[k].length;
   for(const cs of allC){const c=cs.filter(x=>avg[x.market]<78&&x.prob>=58).map(x=>({...x,lift:x.prob-avg[x.market]})).sort((a,b)=>(b.lift+b.prob*0.1)-(a.lift+a.prob*0.1))[0];if(c){try{c.why=explainPick(c.fixture,c.model,c.market,c.history,c.prob)}catch{c.why=[]}delete c.model;delete c.history;best.push(c)}}
   await new Promise(r=>setTimeout(r,0));
  }
  state.todayPicks={at:Date.now(),day:today,total:fixtures.length,picks:best.sort((a,b)=>b.prob-a.prob).slice(0,5)};
 }catch(e){state.todayPicks={at:Date.now(),error:e.message,picks:[]}}
 state.todayPicksLoading=false;if(state.page==="home")render();
}
function dailyQuotaPanel(){
 const q=state.ddToday;
 if((!q||Date.now()-q.at>10*60000)&&!state.ddLoading){state.ddLoading=true;fetch("./api/daily-doubles",{cache:"no-store"}).then(r=>r.json()).then(d=>{const day=romeToday();state.ddToday={at:Date.now(),rows:(d.dailyDoubles||[]).filter(x=>x.day===day)}}).catch(()=>{state.ddToday={at:Date.now(),rows:[],error:true}}).finally(()=>{state.ddLoading=false;if(state.page==="home")render()})}
 const rows=q?.rows||[];
 const slot=r=>r.slot==="afternoon"?"Raddoppio 2":"Raddoppio 1";
 const st=r=>r.status==="won"?'<span class="tag tag-good">VINTA</span>':r.status==="lost"?'<span class="tag tag-warn">PERSA</span>':'<span class="tag">IN CORSO</span>';
 const body=!q?'<div class="empty">Carico la quota del giorno…</div>':rows.length?rows.map(r=>'<div class="dq-row"><div class="dq-head"><b>'+slot(r)+' · quota '+Number(r.total_odds).toFixed(2)+'</b>'+st(r)+'</div>'+(r.selections||[]).map(p=>'<div class="dq-pick"><span>'+esc(p.home)+' – '+esc(p.away)+'<small>'+esc(p.competition||"")+(p.time?' · '+esc(p.time):'')+'</small></span><b>'+esc(p.market)+' @'+Number(p.odd).toFixed(2)+'</b></div>').join("")+'</div>').join(""):'<div class="empty">La quota del giorno esce alle 8 (partite fino alle 18) e alle 14 (partite serali). Se non è ancora uscita, arriva a breve.</div>';
 return '<section class="panel dq-panel"><div class="section-head"><div><div class="auto-kicker">🎯 QUOTA DEL GIORNO</div><h2>Il raddoppio di oggi</h2><p>2–4 eventi (anche gol casa/ospite) a quota tra 2 e 3, scelti in automatico e controllati da soli.</p></div><button class="secondary" data-page="dailydoubles">Archivio ›</button></div>'+body+'</section>'+
 '<button class="primary gen-cta" data-page="smartslip">⚡ Generatore schedina<small>Scegli quanto giochi, quanto vuoi vincere e quanti eventi (1–30)</small></button>';
}
function todayPicksPanel(){
 const t=state.todayPicks;
 if((!t||Date.now()-t.at>30*60000||t.day!==romeToday())&&!state.todayPicksLoading)setTimeout(loadTodayPicks,0);
 const head='<div class="section-head"><div><div class="auto-kicker">OGGI</div><h2>Le giocate più probabili di oggi</h2><p>Per ogni partita di oggi dei campionati principali, la giocata che si distingue di più rispetto alla media delle partite di oggi (esclusi i mercati quasi scontati).</p></div></div>';
 const quick='<div class="today-quick"><button class="secondary" data-page="dailydoubles">🎯 Quota del giorno</button><button class="secondary" data-page="live">🔴 Live</button><button class="secondary" data-page="events">📅 Calendario</button><button class="secondary" data-page="lineups">👕 Formazioni</button><button class="secondary" data-page="smartslip">⚡ Crea schedina</button></div>';
 if(!t||(state.todayPicksLoading&&!t.picks?.length))return '<section class="panel today-panel">'+head+quick+'<div class="empty">Calcolo le giocate di oggi…</div></section>';
 if(t.error)return '<section class="panel today-panel">'+head+quick+'<div class="empty">'+esc(t.error)+'</div></section>';
 if(!t.picks.length)return '<section class="panel today-panel">'+head+quick+'<div class="empty">Oggi non ci sono partite dei campionati principali ancora da giocare. Guarda il Calendario per i prossimi giorni.</div></section>';
 return '<section class="panel today-panel">'+head+quick+'<ol class="today-list">'+t.picks.map((p,i)=>'<li><span class="intel-rank">'+(i+1)+'</span><div class="intel-who"><b>'+esc(p.fixture.home)+' – '+esc(p.fixture.away)+'</b><small>'+esc(p.fixture._competition||"")+(p.fixture.time?' · '+esc(p.fixture.time):'')+'</small><small class="today-why">'+esc((p.why||[])[0]||"")+'</small></div><div class="intel-val"><b>'+p.prob.toFixed(0)+'%</b><small>'+esc(p.market)+'</small><small>quota '+p.odd.toFixed(2)+(p.real?' · migliore su '+esc(bk(p.bookmaker||"book"))+(p.nBook>1?' ('+p.nBook+' book)':''):' stimata')+'</small></div></li>').join('')+'</ol><p class="small-note">Su '+t.total+' partite di oggi. Nessuna stima è una garanzia.</p></section>';
}
const PAGE_ALIAS={fixturescout:"trends",auto:"smartslip",oddsmovement:"oddshistory",archive:"ticketarchive",matchcenter:"events"};
function pageAlias(p){if(p==="auto"&&location.hash.startsWith("#wp-slip="))return p;return PAGE_ALIAS[p]||p}
function setPage(p){p=pageAlias(p);try{if(!location.hash.startsWith("#wp-slip=")){const h=(p==="home"||p==="auto")?"":"#"+p;if(location.hash!==h)history.replaceState(history.state,"",location.pathname+location.search+h)}}catch{}if(p!=="live"&&state.liveTimer){clearInterval(state.liveTimer);state.liveTimer=null}state.page=p;document.body.dataset.view=p;{const sec=sectionOf(p);document.querySelectorAll(".bottom-nav [data-page]").forEach(b=>b.classList.toggle("on",!!sec&&b.dataset.section===sec.id))}document.querySelectorAll(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.page===p));document.querySelectorAll("#navigation .nav-group").forEach(g=>{const active=!!g.querySelector('.nav-item[data-page="'+p+'"]');g.open=active});$("#crumb").textContent=({home:"PANORAMICA",leagues:"CAMPIONATI",standings:"CLASSIFICHE",teams:"STATISTICHE SQUADRE",trends:"TREND FINDER",fixturescout:"FIXTURE SCOUT",playerprops:"PLAYER PROPS FINDER",matchcenter:"MATCH CENTER",alerts:"AVVISI INTELLIGENTI",streaks:"SERIE & ANOMALIE",comparator:"CONFRONTO SQUADRE",players:"STATISTICHE GIOCATORI",matcharchive:"ARCHIVIO PARTITE",analysis:"ANALISI PARTITA",builder:"SCHEDINA",archive:"ARCHIVIO",publicarchive:"RISULTATI VERIFICATI",events:"TUTTI GLI EVENTI",auto:"GENERATORE STATISTICO",guide:"GUIDA GIOCATORE",dailydoubles:"I RADDOPPI DI GIORNATA",odds:"QUOTE SPORTIVE",valuescanner:"MODELLO VS MERCATO",radar:"RADAR PARTITE",validation:"VERIFICA STORICA",counter:"CONTROANALISI",saved:"LE MIE ANALISI",oddshistory:"STORICO QUOTE",oddsoutliers:"ODDS OUTLIERS",dailyreport:"DAILY REPORT",oddsmovement:"ODDS MOVEMENT",modelaccuracy:"MODEL ACCURACY LAB",performance:"PERFORMANCE TRACKER",datacontrol:"DATA CONTROL",intelligence:"INTELLIGENCE HUB",playerintel:"PLAYER INTELLIGENCE",teamdna:"TEAM DNA",predictions:"REGISTRO PREVISIONI",calculator:"PROBABILITÀ VERA",bankroll:"IL MIO SALDO",oddsdrops:"QUOTE IN CALO",reliability:"MERCATI AFFIDABILI",studio:"STUDIO VIDEO",chat:"CHIEDI A MISTER",myteams:"LE MIE SQUADRE"})[p]||"WINPULSE";$("#sidebar").classList.remove("open");render();if(p==="home"&&!state.dataStatus&&!state.dataStatusLoading)loadDataStatus();if(["odds","valuescanner","oddsoutliers"].includes(p)&&(!state.marketOdds||Date.now()-state.marketOddsFetchedAt>21000000)&&!state.oddsLoading)loadOdds();if(p==="valuescanner"&&(!state.marketOdds||Date.now()-state.marketOddsFetchedAt>21000000)&&!state.oddsLoading)loadOdds()}
function table(headers,rows){return `<div class="table-wrap"><table><thead><tr>${headers.map(h=>`<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${c??"N/D"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`}
function fixtureCard(r,i){return `<div class="fixture fixture-branded" data-fixture="${i}"><div class="fixture-teams"><div class="fixture-side">${teamBadge(r.home)}<strong>${esc(r.home)}</strong></div><span class="fixture-vs">VS</span><div class="fixture-side">${teamBadge(r.away)}<strong>${esc(r.away)}</strong></div><small>${fmtDate(r.date)} · ${r.time||"Orario N/D"}</small></div><div class="score">${r._played?num(r.ft_home)+" – "+num(r.ft_away):"›"}</div></div>`}
function esc(v){return String(v??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]))}
const TEAM_LEAGUES={"Serie A":"Italian Serie A","Serie B":"Italian Serie B","Premier League":"English Premier League","Championship":"English Championship","Bundesliga":"German Bundesliga","2. Bundesliga":"German 2. Bundesliga","La Liga":"Spanish La Liga","Segunda División":"Spanish Segunda Division","Ligue 1":"French Ligue 1","Ligue 2":"French Ligue 2","Eredivisie":"Dutch Eredivisie","Primeira Liga":"Portuguese Primeira Liga","Belgian Pro League":"Belgian Pro League","Süper Lig":"Turkish Super Lig","Brasileirão Série A":"Brazilian Serie A","Liga Profesional Argentina":"Argentine Primera Division","MLS":"American Major League Soccer","Scottish Premiership":"Scottish Premiership","Austrian Bundesliga":"Austrian Bundesliga","Swiss Super League":"Swiss Super League","Greek Super League":"Greek Super League","Saudi Pro League":"Saudi Professional League","J1 League":"Japanese J1 League","Champions League":"UEFA Champions League","Europa League":"UEFA Europa League","Conference League":"UEFA Europa Conference League"};
function teamLogoKey(v){return String(v||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/\b(fc|afc|cf|sc|ac|as|ssc)\b/g,"").replace(/[^a-z0-9]/g,"")}
function teamBadge(name){
 const url=state.teamLogos?.[teamLogoKey(name)];
 return '<span class="team-badge'+(url?' has-logo':'')+'" aria-label="'+esc(name)+'">'+(url?'<img loading="lazy" decoding="async" src="'+esc(url)+'" alt="">':'<span aria-hidden="true">⚽</span>')+'</span>';
}
function loadTeamLogos(){
 const comp=state.competition,league=TEAM_LEAGUES[comp];
 if(!league||state.teamLogoLoading?.[comp]||state.teamLogoDone?.[comp])return;
 try{if(Number(localStorage.getItem("winpulse-logos-blocked-until")||0)>Date.now()){(state.teamLogoDone=state.teamLogoDone||{})[comp]=true;const saved=JSON.parse(localStorage.getItem("winpulse-team-logos:"+comp)||"null");if(saved?.logos)Object.assign(state.teamLogos=state.teamLogos||{},saved.logos);return}}catch{}
 state.teamLogoLoading=state.teamLogoLoading||{};state.teamLogoDone=state.teamLogoDone||{};state.teamLogos=state.teamLogos||{};
 const names=[...new Set((state.results||[]).concat(state.fixtures||[]).flatMap(r=>[r.home,r.away]).filter(Boolean))];
 const keys=names.map(teamLogoKey);
 try{
  const saved=JSON.parse(localStorage.getItem("winpulse-team-logos:"+comp)||"null");
  if(saved?.logos)Object.assign(state.teamLogos,saved.logos);
  if(saved?.checkedTeams&&Date.now()-Number(saved.at||0)<7*86400000&&keys.every(k=>saved.checkedTeams.includes(k))){
   state.teamLogoDone[comp]=true;return;
  }
 }catch{}
 state.teamLogoLoading[comp]=true;
 const logos={...(state.teamLogos||{})};let sourceResponded=false;
 const readTeams=url=>fetch(url,{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("bad response");sourceResponded=true;return r.json()});
 const addMatches=data=>(data?.teams||[]).forEach(team=>{
  const key=teamLogoKey(team.strTeam),url=team.strBadge||team.strTeamBadge;
  if(key&&url&&String(url).startsWith("https://"))logos[key]=url;
 });
 const searchOne=async name=>{
  try{
   const data=await readTeams("https://www.thesportsdb.com/api/v1/json/123/searchteams.php?t="+encodeURIComponent(name));
   const exact=(data.teams||[]).find(t=>teamLogoKey(t.strTeam)===teamLogoKey(name)&&(t.strBadge||t.strTeamBadge));
   if(exact){const url=exact.strBadge||exact.strTeamBadge;if(String(url).startsWith("https://"))logos[teamLogoKey(name)]=url}
  }catch{}
 };
 readTeams("https://www.thesportsdb.com/api/v1/json/123/search_all_teams.php?l="+encodeURIComponent(league))
 .then(async data=>{
  addMatches(data);
  const missing=names.filter(name=>!logos[teamLogoKey(name)]);
  let cursor=0;
  const workers=Array.from({length:Math.min(3,missing.length)},async()=>{
   while(cursor<missing.length){const name=missing[cursor++];await searchOne(name)}
  });
  await Promise.all(workers);
 })
 .catch(()=>{
  // Il servizio dei loghi ha rifiutato (limite o blocco del browser): niente altre richieste per 6 ore, restano le iniziali.
  try{localStorage.setItem("winpulse-logos-blocked-until",String(Date.now()+6*3600000))}catch{}
 })
 .finally(()=>{
  Object.assign(state.teamLogos,logos);
  state.teamLogoDone[comp]=true;
  try{
   const record={at:Date.now(),logos,checkedTeams:sourceResponded?keys:[]};
   localStorage.setItem("winpulse-team-logos:"+comp,JSON.stringify(record));
  }catch{}
  if(state.page==="home"||state.page==="analysis"||state.page==="leagues"||state.page==="standings"||state.page==="teams"||state.page==="matchcenter")render();
  state.teamLogoLoading[comp]=false;
 });
}
function metricValue(p,label,scope="stagione"){const m=p&&p[scope]&&p[scope][label];return m&&Number.isFinite(Number(m.media))?Number(m.media).toFixed(2):"N/D"}
function photoKey(s){return String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim()}
function loadOnePlayerPhoto(img){
 const name=img.dataset.playerPhoto;if(!name||img.dataset.photoState)return;
 const key=photoKey(name);img.dataset.photoState="loading";
 if(state.playerPhotoCache[key]){img.src=state.playerPhotoCache[key];img.hidden=false;const holder=img.closest(".player-avatar");if(holder)holder.classList.add("has-photo");return}
 fetch("https://en.wikipedia.org/api/rest_v1/page/summary/"+encodeURIComponent(name),{headers:{Accept:"application/json"}})
 .then(r=>{if(!r.ok)throw Error("foto non trovata");return r.json()})
 .then(data=>{
  const exact=photoKey(data.title)===key;
  const src=data.thumbnail&&data.thumbnail.source;
  if(!exact||data.type==="disambiguation"||!src||!src.startsWith("https://"))throw Error("nessuna foto verificata");
  state.playerPhotoCache[key]=src;img.src=src;img.hidden=false;img.dataset.photoState="loaded";
  const holder=img.closest(".player-avatar");if(holder)holder.classList.add("has-photo");
 })
 .catch(()=>{img.dataset.photoState="missing"});
}
function observePlayerPhotos(){
 const imgs=[...document.querySelectorAll("img[data-player-photo]:not([data-observed])")];
 if(!imgs.length)return;
 if(!("IntersectionObserver" in window)){imgs.slice(0,30).forEach(loadOnePlayerPhoto);return}
 const observer=new IntersectionObserver(entries=>{
  entries.forEach(entry=>{if(entry.isIntersecting){loadOnePlayerPhoto(entry.target);observer.unobserve(entry.target)}})
 },{rootMargin:"180px"});
 imgs.forEach(img=>{img.dataset.observed="1";observer.observe(img)});
}
function cardsBadge(p){
 const c=p?.cartellini,d=p?.disciplina;if(!c&&!d)return "";
 const parts=[];if(c)parts.push('🟨 '+(c.gialli||0)+(c.rossi?' · 🟥 '+c.rossi:''));
 if(d?.stato==="diffidato")parts.push('<b class="disc-warn" title="'+esc(d.nota||"")+'">DIFFIDATO</b>');
 if(d?.stato==="squalificato")parts.push('<b class="disc-out" title="'+esc(d.nota||"")+'">SQUALIFICATO (stima)</b>');
 return '<span class="cards-badge">'+parts.join(" · ")+'</span>';
}
function ruoloItaliano(value){
 const raw=String(value||"").trim();if(!raw||raw==="N/D")return "Non disponibile";
 const k=raw.toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").replace(/[_-]+/g," ").replace(/\\s+/g," ").trim();
 const exact={"gk":"Portiere","goalkeeper":"Portiere","goalkeeper (gk)":"Portiere","cb":"Difensore centrale","centre back":"Difensore centrale","center back":"Difensore centrale","dc":"Difensore centrale","lb":"Terzino sinistro","left back":"Terzino sinistro","rb":"Terzino destro","right back":"Terzino destro","lwb":"Esterno sinistro","rwb":"Esterno destro","dm":"Mediano","cdm":"Mediano","defensive midfielder":"Mediano","cm":"Centrocampista centrale","central midfielder":"Centrocampista centrale","am":"Trequartista","cam":"Trequartista","attacking midfielder":"Trequartista","lm":"Esterno sinistro","rm":"Esterno destro","lw":"Ala sinistra","rw":"Ala destra","left winger":"Ala sinistra","right winger":"Ala destra","st":"Punta centrale","cf":"Punta centrale","striker":"Punta centrale","second striker":"Seconda punta","ss":"Seconda punta","goalkeepers":"Portiere","keeper":"Portiere","gk":"Portiere","portiere":"Portiere","defender":"Difensore","defenders":"Difensore","defence":"Difensore","defense":"Difensore","defence player":"Difensore","defense player":"Difensore","def":"Difensore","difensore":"Difensore","midfielder":"Centrocampista","midfielders":"Centrocampista","midfield":"Centrocampista","mid":"Centrocampista","centrocampista":"Centrocampista","attacker":"Attaccante","attackers":"Attaccante","forward":"Attaccante","forwards":"Attaccante","striker":"Attaccante","strikers":"Attaccante","att":"Attaccante","attaccante":"Attaccante"};
 if(exact[k])return exact[k];
 if(/goalkeeper|keeper|portier/.test(k))return "Portiere";
 if(/centre back|center back|centre back|centreback|centerback|full back|fullback|wing back|wingback|defender|difensor|defence|defense/.test(k))return "Difensore";
 if(/midfield|centrocamp|playmaker|pivot/.test(k))return "Centrocampista";
 if(/forward|striker|attacker|attacc|winger/.test(k))return "Attaccante";
 return raw;
}
// Statistiche giocatori: campionato per campionato si usa PitchAPI (aggiornato ogni giorno) quando è completo,
// altrimenti l'archivio 11footy; i campionati che ha solo PitchAPI si mostrano comunque.
async function loadPlayerIndex(){
 if(state.playerIndexPromise&&Date.now()-state.playerIndexAt<10*60000)return state.playerIndexPromise;
 state.playerIndexAt=Date.now();
 state.playerIndexPromise=(async()=>{
  const read=u=>fetch(u,{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null);
  const [pitch,footy]=await Promise.all([read("./data/players/pitchapi-index.json"),read("./data/players/index.json")]);
  if(!pitch&&!footy)throw Error("Indice giocatori non disponibile");
  const out={...(footy||{}),competitions:{...(footy?.competitions||{})}};
  let usedPitch=0;
  for(const [comp,e] of Object.entries(pitch?.competitions||{})){
   if(!e?.available)continue;
   const old=out.competitions[comp];
   if(e.ready||!old||!old.available){out.competitions[comp]={...e,source:"PitchAPI",partial:!e.ready,fallbackFiles:old?.available?(Array.isArray(old.files)&&old.files.length?old.files:[old.file]).filter(Boolean):[]};usedPitch++}
  }
  if(usedPitch&&pitch){out.source=footy?"PitchAPI + 11footy":"PitchAPI";out.pitchPublishedAt=pitch.publishedAt;out.pitchFresh=pitch.fresh}
  // L'avviso "archivio vecchio" vale solo per i campionati rimasti su 11footy.
  out.fresh=true;
  for(const [comp,e] of Object.entries(out.competitions))if(e.source!=="PitchAPI"&&(footy?.fresh===false||e.stale))e.stale=true;
  return out;
 })();
 state.playerIndexPromise.catch(()=>{state.playerIndexPromise=null});
 return state.playerIndexPromise;
}
async function fetchPlayerCompetition(entry){
 const files=Array.isArray(entry.files)&&entry.files.length?entry.files:[entry.file];
 const get=file=>fetch("./data/players/"+encodeURIComponent(file),{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("Feed giocatori non disponibile: "+file);return r.json()});
 // Ruolo e foto dall'archivio precedente: si scarica solo il file leggero dei ruoli (pochi KB), non l'archivio completo.
 const getRoles=f=>fetch("./data/players/lite/roles-"+encodeURIComponent(f),{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>d?{players:d.players.map(x=>({nome:x[0],squadra:x[1],ruolo:x[2],foto:x[3]}))}:null).catch(()=>null);
 const [parts,old]=await Promise.all([Promise.all(files.map(get)),Promise.all((entry.fallbackFiles||[]).map(getRoles))]);
 const first=parts[0]||{},players=parts.flatMap(part=>part.players||[]);
 const oldPlayers=old.filter(Boolean).flatMap(x=>x.players||[]);
 if(oldPlayers.length){
  const norm=x=>String(x||"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9 ]/g," ").replace(/\s+/g," ").trim();
  const byName=new Map();for(const p of oldPlayers){const k=norm(p.nome);if(!byName.has(k))byName.set(k,[]);byName.get(k).push(p)}
  const bySurname=new Map();for(const p of oldPlayers){const k=norm(p.nome).split(" ").pop()+"|"+norm(p.squadra).split(" ")[0];if(!bySurname.has(k))bySurname.set(k,p)}
  for(const p of players){
   if(p.ruolo&&p.ruolo!=="Non disponibile"&&p.foto)continue;
   const list=byName.get(norm(p.nome))||[],hit=list.find(x=>norm(x.squadra).split(" ")[0]===norm(p.squadra).split(" ")[0])||list[0]||bySurname.get(norm(p.nome).split(" ").pop()+"|"+norm(p.squadra).split(" ")[0]);
   if(hit){if((!p.ruolo||p.ruolo==="Non disponibile")&&hit.ruolo)p.ruolo=hit.ruolo;if(!p.foto&&hit.foto)p.foto=hit.foto}
  }
 }
 return{...first,players};
}
function renderPlayerIntelligence(c){
 const index=state.playerIntelIndex;
 if(!index){
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PLAYER INTELLIGENCE</div><h2>Player Intelligence</h2><p>Classifiche individuali per forma recente e rendimento stagionale.</p></div></div><div class="empty">Caricamento indice giocatori…</div>';
  if(!state.playerIntelLoading){state.playerIntelLoading=true;loadPlayerIndex().then(x=>{state.playerIntelIndex=x}).catch(e=>{state.playerIntelError=e.message}).finally(()=>{state.playerIntelLoading=false;if(state.page==="playerintel")render()})}
  return;
 }
 const entry=index.competitions?.[state.competition];
 if(!entry||!entry.available){c.innerHTML='<div class="section-head"><div><h2>Player Intelligence · '+esc(state.competition)+'</h2></div></div><div class="empty">Archivio individuale non disponibile per questa competizione.</div>';return}
 state.playerIntelCache=state.playerIntelCache||{};const data=state.playerIntelCache[state.competition];
 if(!data){c.innerHTML='<div class="section-head"><div><h2>Player Intelligence · '+esc(state.competition)+'</h2></div></div><div class="empty">Caricamento profili giocatori…</div>';if(!state.playerIntelLoading){state.playerIntelLoading=true;fetchPlayerCompetition(entry).then(x=>{state.playerIntelCache[state.competition]=x}).catch(e=>{state.playerIntelError=e.message}).finally(()=>{state.playerIntelLoading=false;if(state.page==="playerintel")render()})}return}
 const metrics=["Gol","Assist","Tiri","Tiri in porta","Passaggi chiave","Contrasti","Intercetti","Ammonizioni","Falli commessi","Dribbling riusciti"];
 const metric=metrics.includes(state.playerIntelMetric)?state.playerIntelMetric:"Gol";state.playerIntelMetric=metric;const unit=metric==="Falli commessi"?"falli":metric.toLowerCase();
 const rows=(data.players||[]).filter(p=>p.stagione?.[metric]&&p.ultime10?.[metric]).map(p=>({p,season:p.stagione[metric],recent:p.ultime10[metric]})).filter(x=>Number(x.recent.campione)>=3).sort((a,b)=>Number(b.recent.media)-Number(a.recent.media)||Number(b.recent.campione)-Number(a.recent.campione)).slice(0,30);
 const latestPlayerDate=entry.latestMatchDate||data.latestMatchDate||null;
 const playerAge=latestPlayerDate?Math.max(0,Math.floor((Date.now()-new Date(latestPlayerDate+"T00:00:00Z").getTime())/86400000)):null;
 const stale=index.fresh!==true||entry.stale===true||data.stale===true||playerAge===null||playerAge>7;
 const freshnessLabel=playerAge===null?"ULTIMA PARTITA N/D":playerAge>7?"STATISTICHE NON RECENTI":"ULTIME PARTITE AGGIORNATE";
 const sourceName=index.source||"Fonte non dichiarata";
 const coverage=Number.isFinite(Number(entry.coverage))?Math.round(Number(entry.coverage)*100)+"%":(entry.matchesWithStats!==undefined?entry.matchesWithStats+" partite con statistiche":"N/D");
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PLAYER INTELLIGENCE</div><h2>Player Intelligence</h2><p>'+esc(state.competition)+' · confronto forma recente e rendimento stagionale.</p></div><span class="tag '+(stale?'tag-warn':'tag-good')+'">'+(stale?'ARCHIVIO STORICO':'DATI RECENTI')+'</span></div>'+(stale?'<div class="notice warn">Attenzione: '+esc(freshnessLabel)+' · fonte: '+esc(sourceName)+' · ultima partita con statistiche: '+esc(latestPlayerDate||"N/D")+' ('+(playerAge===null?"età N/D":playerAge+" giorni")+') · copertura: '+esc(coverage)+' · release: '+esc(index.release||"N/D")+'. Valori storici: non confermano convocazioni o titolarità attuali.</div>':'<div class="notice">Fonte: '+esc(sourceName)+' · ultima partita con statistiche: '+esc(latestPlayerDate)+' · copertura: '+esc(coverage)+' · '+esc(freshnessLabel)+'.</div>')+'<div class="panel"><b>INDICATORE</b><div class="actions player-intel-metrics">'+metrics.map(m=>'<button class="'+(m===metric?'primary':'secondary')+'" data-intel-metric="'+esc(m)+'">'+esc(m)+'</button>').join('')+'</div><p class="small-note">Il numero grande è la <b>media a partita</b>: per esempio 3.50 '+esc(unit)+' vuol dire 3,5 '+esc(unit)+' in ogni partita giocata. Contano le ultime 10 partite del giocatore; esclusi quelli con meno di 3 partite.</p></div><div class="panel"><h3 class="intel-title">Classifica · '+esc(metric)+' a partita</h3>'+(rows.length?'<ol class="intel-list">'+rows.map((x,i)=>'<li><span class="intel-rank">'+(i+1)+'</span><div class="intel-who"><b>'+esc(x.p.nome)+'</b><small>'+esc(x.p.squadra)+' · ultima partita '+esc(x.p.ultimaPresenza||"N/D")+'</small></div><div class="intel-val"><b>'+Number(x.recent.media).toFixed(2)+'</b><small>'+esc(unit)+' a partita</small><small>su '+x.recent.campione+' partite · stagione '+Number(x.season.media).toFixed(2)+' su '+x.season.campione+'</small></div></li>').join('')+'</ol>':'<div class="empty">Nessun giocatore con almeno 3 partite per questo indicatore.</div>')+'</div><p class="small-note">Fonte: '+esc(index.source||"11footy")+' · '+esc(index.attribution||"Dati: 11footy")+'. Non vengono completati valori mancanti né stimati minuti, titolarità o quote.</p>';
}
function renderPlayers(c){
 if(!state.playerFeed){
  if(state.playerFeedError){c.innerHTML='<div class="section-head"><div><h2>Statistiche giocatori</h2></div></div><div class="empty">Archivio giocatori non disponibile. Premi Aggiorna per riprovare.</div>';return}
  c.innerHTML='<div class="section-head"><div><h2>Statistiche giocatori</h2><p>Medie stagionali e rendimento recente, basati sulle presenze pubblicate.</p></div></div><div class="empty">Caricamento indice giocatori…</div>';
  if(!state.playerLoading){state.playerLoading=true;loadPlayerIndex().then(data=>{state.playerFeed=data;state.playerFeedError=null}).catch(err=>{state.playerFeedError=err.message}).finally(()=>{state.playerLoading=false;if(state.page==="players")render()})}
  return;
 }
 if(state.playerFeedError){c.innerHTML='<div class="section-head"><div><h2>Statistiche giocatori</h2></div></div><div class="empty">Archivio giocatori non disponibile. Riprova con Aggiorna.</div>';return}
 const entry=state.playerFeed.competitions&&state.playerFeed.competitions[state.competition];
 if(!entry){c.innerHTML='<div class="section-head"><div><h2>Statistiche giocatori · '+esc(state.competition)+'</h2></div></div><div class="empty">Per questa competizione sono disponibili calendario, risultati e statistiche delle squadre. Le statistiche individuali dei giocatori non sono previste.</div>';return}
 if(state.playerDataError){c.innerHTML='<div class="empty">Dati giocatori non disponibili. Premi Aggiorna per riprovare.</div>';return}
 if(!state.playerData||state.playerData.competition!==state.competition){
  c.innerHTML='<div class="section-head"><div><h2>Statistiche giocatori · '+esc(state.competition)+'</h2></div></div><div class="empty">Caricamento '+esc(entry.playerCount||0)+' schede giocatore…</div>';
  if(!state.playerLoading){state.playerLoading=true;fetchPlayerCompetition(entry).then(data=>{state.playerData={competition:state.competition,...data};state.playerDataError=null}).catch(err=>{state.playerDataError=err.message}).finally(()=>{state.playerLoading=false;if(state.page==="players")render()})}
  return;
 }
 if(state.playerDataError){c.innerHTML='<div class="empty">Dati giocatori non disponibili per questa competizione. Riprova con Aggiorna.</div>';return}
 const comp=state.playerData,all=comp.players||[];
 const teams=[...new Set(all.map(p=>p.squadra).filter(Boolean))].sort((a,b)=>a.localeCompare(b));
 const roles=[...new Set(all.map(p=>ruoloItaliano(p.ruolo)).filter(Boolean))].sort((a,b)=>a.localeCompare(b));
 const q=(document.querySelector("#playerSearch")?.value||"").trim().toLocaleLowerCase("it");
 const team=document.querySelector("#playerTeam")?.value||"";
 const role=document.querySelector("#playerRole")?.value||"";
 const sort=document.querySelector("#playerSort")?.value||"Gol";
 const players=all.filter(p=>(!q||p.nome.toLocaleLowerCase("it").includes(q)||p.squadra.toLocaleLowerCase("it").includes(q))&&(!team||p.squadra===team)&&(!role||ruoloItaliano(p.ruolo)===role)).sort((a,b)=>{
  const av=a.stagione?.[sort]?.media, bv=b.stagione?.[sort]?.media;
  return a.squadra.localeCompare(b.squadra,"it")||(Number(bv??-1)-Number(av??-1))||(b.stagione?.[sort]?.campione??0)-(a.stagione?.[sort]?.campione??0)||b.presenze-a.presenze;
 });
 const pageSize=40,pageCount=Math.max(1,Math.ceil(players.length/pageSize));
 state.playerPage=Math.max(0,Math.min(state.playerPage||0,pageCount-1));
 const pagePlayers=players.slice(state.playerPage*pageSize,(state.playerPage+1)*pageSize);
 const metricNames=[...new Set(players.flatMap(p=>Object.keys(p.stagione||{})))].sort((a,b)=>a.localeCompare(b,"it"));
 const featured=["Gol","Assist","Tiri","Tiri in porta","Ammonizioni","Espulsioni","Falli commessi","Falli subiti","Passaggi chiave","Contrasti","Intercetti","Respinte","Tiri respinti","Passaggi tentati","Passaggi completati","Duelli vinti","Duelli aerei vinti","Cross","Dribbling riusciti","Palle perse","Palle recuperate","Parate","Fuorigioco","Gol subiti","Tiri affrontati","Tentativi","Tentativi in porta","Tentativi respinti","Tentativi fuori","Pali e traverse","Tiri in area","Tiri da fuori","Colpi di testa","Rigori calciati","Rigori segnati","Rigori sbagliati","Rigori parati","Rigori procurati","Rigori causati","Calci d'angolo concessi","Grandi occasioni"];
 let lastPlayerTeam="";const cards=pagePlayers.map(p=>{
  const initials=p.nome.split(/\s+/).slice(0,2).map(x=>x[0]||"").join("").toUpperCase();
  const metrics=featured.filter(k=>p.stagione?.[k]).map(k=>{
   const m=p.stagione[k];return '<div class="player-stat"><span>'+esc(k)+'</span><b>'+Number(m.media).toFixed(2)+'</b><small>media/presenza · '+esc(m.totale)+' totali</small></div>'
  }).join("");
  const allMetrics=metricNames.filter(k=>p.stagione?.[k]).map(k=>{
   const season=p.stagione[k],home=p.casa?.[k],away=p.trasferta?.[k],last5=p.ultime5?.[k],last10=p.ultime10?.[k];
   const avg=x=>x?Number(x.media).toFixed(2)+" ("+x.campione+")":"N/D";
   return '<div class="player-detail-row"><span>'+esc(k)+'</span><b>'+Number(season.media).toFixed(2)+' media stagionale</b><small>Casa: '+avg(home)+' · Trasferta: '+avg(away)+'<br>Ultime 5: '+avg(last5)+' · Ultime 10: '+avg(last10)+'<br>Per 90 min: '+(season.per90==null?'N/D':Number(season.per90).toFixed(2))+'<br>Totale: '+esc(season.totale)+' · Campione: '+esc(season.campione)+'</small></div>'
  }).join("");
  const teamHeading=p.squadra!==lastPlayerTeam?'<div class="player-team-heading">'+esc(p.squadra)+'</div>':'';lastPlayerTeam=p.squadra;
  return teamHeading+'<article class="player-card"><div class="player-head"><div class="player-avatar"><span>'+esc(initials)+'</span><img hidden alt="Foto di '+esc(p.nome)+'" data-player-photo="'+esc(p.nome)+'"></div><div class="player-identity"><b>'+esc(p.nome)+'</b><span>'+esc(p.squadra)+' · '+esc(ruoloItaliano(p.ruolo))+'</span><small>'+esc(p.presenze)+' presenze · '+(p.minutiMedia==null?"N/D":esc(p.minutiMedia)+" min medi")+' · ultima: '+esc(p.ultimaPresenza||"N/D")+'</small>'+cardsBadge(p)+(p.disciplina?.nota?'<small>'+esc(p.disciplina.nota)+' (stima)</small>':'')+'</div></div><div class="player-metrics">'+metrics+'</div><details class="player-details"><summary>Tutte le statistiche · medie stagione / ultime 5 / ultime 10</summary><div class="player-detail-grid">'+allMetrics+'</div></details></article>'
 }).join("");
 const stale=entry.source==="PitchAPI"?'<div class="notice">Fonte: PitchAPI, aggiornata ogni giorno · ultima partita con statistiche '+esc(entry.latestMatchDate?fmtDate(entry.latestMatchDate):"N/D")+(entry.partial?' · copertura '+Math.round(100*(entry.coverage||0))+'% delle partite':'')+'.</div>':(state.playerFeed.fresh===false||entry.stale||comp.stale)?'<div class="notice warn">Attenzione: archivio non aggiornato o copia precedente mantenuta dopo un refresh non riuscito. Release: '+esc(state.playerFeed.release||"N/D")+' · pubblicazione '+esc(state.playerFeed.publishedAt||"data non indicata")+' · età '+(Number.isFinite(Number(state.playerFeed.ageDays))?Number(state.playerFeed.ageDays).toFixed(1)+" giorni":"N/D")+'. Le medie sono storiche e non vanno considerate aggiornate al giorno di oggi.</div>':'';
 const metricCount=metricNames.length;
 const withRecent=all.filter(p=>Object.values(p.ultime5||{}).some(v=>v&&Number(v.campione)>0)).length;
 const withMinutes=all.filter(p=>Number(p.minuti)>0).length;
 const coverage='<div class="grid player-coverage"><div class="card"><div class="metric-label">PROFILI DISPONIBILI</div><div class="metric-value">'+all.length+'</div><div class="metric-foot">Schede in archivio per questa competizione</div></div><div class="card"><div class="metric-label">TIPI DI STATISTICA</div><div class="metric-value">'+metricCount+'</div><div class="metric-foot">Voci con almeno un dato pubblicato</div></div><div class="card"><div class="metric-label">CON MINUTAGGIO</div><div class="metric-value">'+withMinutes+'</div><div class="metric-foot">Profili con minuti giocati registrati</div></div><div class="card"><div class="metric-label">FORMA ULTIME 5</div><div class="metric-value">'+withRecent+'</div><div class="metric-foot">Profili con almeno una statistica recente</div></div></div>';
 c.innerHTML='<div class="section-head"><div><h2>Statistiche giocatori · '+esc(state.competition)+'</h2><p>Medie per presenza, totali stagionali e rendimento ultime 5 e 10 presenze. Ordinamento per media.</p></div><span class="tag">'+all.length+' GIOCATORI</span></div>'+stale+coverage+'<div class="player-controls"><input id="playerSearch" type="search" placeholder="Cerca giocatore o squadra" value="'+esc(q)+'"><select id="playerTeam"><option value="">Tutte le squadre</option>'+teams.map(t=>'<option value="'+esc(t)+'" '+(team===t?"selected":"")+'>'+esc(t)+'</option>').join("")+'</select><select id="playerRole"><option value="">Tutti i ruoli</option>'+roles.map(t=>'<option value="'+esc(t)+'" '+(role===t?"selected":"")+'>'+esc(t)+'</option>').join("")+'</select><select id="playerSort">'+featured.map(k=>'<option value="'+esc(k)+'" '+(sort===k?"selected":"")+'>'+esc(k)+' · media</option>').join("")+'</select></div>'+(!comp.available?'<div class="empty">'+esc(comp.reason||"Statistiche non pubblicate.")+'</div>':cards?'<div class="player-two-columns">'+cards+'</div>':'<div class="empty">Nessun giocatore trovato con questi filtri.</div>')+'<div class="actions player-pagination"><button class="secondary" id="playerPrev" '+(state.playerPage===0?'disabled':'')+'>← Precedenti</button><span class="small-note">Pagina '+(state.playerPage+1)+' di '+pageCount+' · '+players.length+' giocatori filtrati · 40 per pagina</span><button class="secondary" id="playerNext" '+(state.playerPage>=pageCount-1?'disabled':'')+'>Successivi →</button></div><p class="small-note">Le medie sono calcolate per presenza con dato disponibile; Casa e Trasferta usano solo le gare giocate in quella sede. Fonte: '+esc(state.playerFeed.source||"11footy")+' · release '+esc(state.playerFeed.release||"N/D")+'. Le foto vengono mostrate solo se Wikipedia restituisce una pagina con titolo corrispondente esattamente al nome del giocatore; altrimenti restano le iniziali. Attribuzione dati: '+esc(state.playerFeed.attribution||state.playerFeed.source||"11footy")+'.</p>';
 observePlayerPhotos();
}

function loadFixturePlayerData(competition){
 state.fixturePlayerCache=state.fixturePlayerCache||{};
 if(state.fixturePlayerCache[competition])return state.fixturePlayerCache[competition];
 state.fixturePlayerCache[competition]=(async()=>{
  const index=await fetch("./data/players/index.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("Indice giocatori non disponibile");return r.json()});
  const entry=index.competitions?.[competition];if(!entry||!entry.available)throw Error("Statistiche giocatori non pubblicate per questa competizione");
  const data=await fetchPlayerCompetition(entry);
  return{index,data};
 })();
 return state.fixturePlayerCache[competition];
}
function renderFixturePlayerStats(match){
 const competition=state.competition,home=match.home,away=match.away;
 let sortState={};
 const roleRank=value=>{
  const role=String(value||"").toLowerCase();
  if(/portier|goalkeeper|keeper|gk/.test(role))return 0;
  if(/difensor|defender|terzino|centrale|back/.test(role))return 1;
  if(/centrocamp|midfield|mediano|trequartista/.test(role))return 2;
  if(/attacc|forward|striker|punta|ala|winger/.test(role))return 3;
  return 2;
 };
 const metric=(p,key)=>{const x=p.stagione?.[key];return x&&Number.isFinite(Number(x.media))?Number(x.media):null};
 const sortPlayers=(list,team)=>{
  const cfg=sortState[team]||{key:"role",dir:1};
  return [...list].sort((a,b)=>{
   let result=0;
   if(cfg.key==="role"){
    result=roleRank(ruoloItaliano(a.ruolo))-roleRank(ruoloItaliano(b.ruolo));
    if(!result)result=ruoloItaliano(a.ruolo).localeCompare(ruoloItaliano(b.ruolo),"it");
   }else if(cfg.key==="name")result=String(a.nome||"").localeCompare(String(b.nome||""),"it");
   else if(cfg.key==="pres")result=(Number(a.presenze)||0)-(Number(b.presenze)||0);
   else result=(metric(a,cfg.key)??-Infinity)-(metric(b,cfg.key)??-Infinity);
   return result*cfg.dir||String(a.nome||"").localeCompare(String(b.nome||""),"it");
  });
 };
 const renderTeam=(team,players)=>{
  const cfg=sortState[team]||{key:"role",dir:1};
  const columns=[["name","GIOCATORE"],["role","RUOLO"],["pres","PRES."],["Gol","GOL/PRES."],["Tiri","TIRI/PRES."],["Tiri in porta","IN PORTA/PRES."],["Ammonizioni","GIALLO/PRES."]];
  const head=columns.map(([key,label])=>{
   const active=cfg.key===key,arrow=active?(cfg.dir===1?" ↑":" ↓"):" ↕";
   return '<th><button type="button" class="fixture-player-sort'+(active?' active':'')+'" data-player-team="'+esc(team)+'" data-player-sort="'+esc(key)+'" aria-label="Ordina '+esc(label)+'">'+label+arrow+'</button></th>';
  }).join("");
  const rows=sortPlayers(players.filter(p=>p.squadra===team),team).map(p=>'<tr><td>'+esc(p.nome)+'</td><td>'+esc(ruoloItaliano(p.ruolo))+'</td><td>'+esc(p.presenze??"N/D")+'</td><td>'+fmtPlayerStat(metric(p,"Gol"))+'</td><td>'+fmtPlayerStat(metric(p,"Tiri"))+'</td><td>'+fmtPlayerStat(metric(p,"Tiri in porta"))+'</td><td>'+fmtPlayerStat(metric(p,"Ammonizioni"))+'</td></tr>').join("");
  return '<section class="fixture-player-team"><h4><span class="fixture-player-team-name">'+teamBadge(team)+esc(team)+'</span><span>'+players.filter(p=>p.squadra===team).length+' giocatori</span></h4><div class="fixture-player-table-wrap"><table class="fixture-player-sort-table"><thead><tr>'+head+'</tr></thead><tbody>'+(rows||'<tr><td colspan="7">Nessun giocatore disponibile.</td></tr>')+'</tbody></table></div></section>';
 };
 const renderBox=(box,players,index)=>{
  const stale=index.fresh===false?'<div class="notice warn">Feed storico: release '+esc(index.release||"N/D")+'. Queste medie non certificano convocazione o titolarità.</div>':'';
  box.innerHTML='<h3>Statistiche giocatori delle due squadre</h3><p class="small-note">Le squadre sono separate. Ordine iniziale: portiere → difensori → centrocampisti → attaccanti. Tocca una colonna per ordinare; tocca RUOLO per invertire l’ordine dei ruoli.</p>'+stale+'<div class="fixture-player-columns">'+renderTeam(home,players)+renderTeam(away,players)+'</div><p class="small-note">Fonte: '+esc(index.source||"11footy")+'.</p>';
 };
 loadFixturePlayerData(competition).then(({index,data})=>{
  const box=document.querySelector("#fixturePlayerStats");if(!box||state.page!=="analysis"||state.selected?.home!==home||state.selected?.away!==away)return;
  const players=(data.players||[]).filter(p=>p.squadra===home||p.squadra===away);
  if(!box.dataset.sortBound){
   box.dataset.sortBound="1";
   box.addEventListener("click",event=>{
    const button=event.target.closest("[data-player-sort]");if(!button)return;
    const team=button.dataset.playerTeam,key=button.dataset.playerSort,current=sortState[team]||{key:"role",dir:1};
    sortState[team]={key,dir:current.key===key?-current.dir:(key==="role"?-1:1)};
    renderBox(box,players,index);
   });
  }
  renderBox(box,players,index);
 }).catch(error=>{const box=document.querySelector("#fixturePlayerStats");if(box)box.innerHTML='<h3>Statistiche giocatori</h3><div class="empty">'+esc(error.message)+'</div>'});
 return '<div class="panel" id="fixturePlayerStats"><h3>Statistiche giocatori delle due squadre</h3><div class="empty">Caricamento statistiche individuali…</div></div>';
}
function fmtPlayerStat(value){return value==null?"N/D":value.toFixed(2)}

function statSummary(rows,key){const vals=rows.map(r=>num(r[key])).filter(v=>v!==null);const recent=vals.slice(-5);return{avg:vals.length?vals.reduce((a,b)=>a+b,0)/vals.length:null,n:vals.length,recent:recent.length?recent.reduce((a,b)=>a+b,0)/recent.length:null}}
function rangeRate(rows,key,min,max){const vals=rows.map(r=>num(r[key])).filter(v=>v!==null);return vals.length?100*vals.filter(v=>v>=min&&v<=max).length/vals.length:null}
function normTeamName(value){return String(value||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/\b(fc|afc|cf|sc|ac)\b/g,"").replace(/[^a-z0-9]/g,"")}
function normLeagueName(value){return String(value||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/&/g,"and").replace(/[^a-z0-9]/g,"")}
const ROME_DAY_FMT=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"});
function quoteRomeDate(row){const raw=row.commence_time||row.start_time||row.startTime||row.date;if(!raw)return "";const d=new Date(raw);if(Number.isNaN(d.getTime()))return dateKey(raw);const parts=ROME_DAY_FMT.formatToParts(d);const p=Object.fromEntries(parts.filter(x=>x.type!=="literal").map(x=>[x.type,x.value]));return p.year+"-"+p.month+"-"+p.day}
function quoteLeagueMatches(row,match){const expected=normLeagueName(match._competition||match.competition||match.league),actual=normLeagueName(row.league||row.competition||row.tournament);if(!expected||!actual)return false;if(expected===actual)return true;const aliases={seriea:["italianseriea","serieaitaly"],saudiproleague:["saudiprofessionalleague","saudiarabianproleague"],laliga:["spanishlaliga","primeraespana"],premierleague:["englishpremierleague"]};return (aliases[expected]||[]).includes(actual)||(aliases[actual]||[]).includes(expected)||(expected.length>8&&actual.length>8&&(expected.endsWith(actual)||actual.endsWith(expected)))}
// Quote di riserva (The Odds API, una volta al giorno): usate solo se il feed principale non quota la partita.
function loadOddsBackup(){
 if(state.oddsBackup||state.oddsBackupLoading)return;state.oddsBackupLoading=true;
 Promise.all(["./data/odds-backup.json","./data/odds-backup-oddspapi.json","./data/odds-backup-bzzoiro.json"].map(u=>fetch(u,{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null))).then(list=>{state.oddsBackup={odds:list.flatMap(d=>d&&Array.isArray(d.odds)?d.odds:[])}}).finally(()=>{state.oddsBackupLoading=false});
}
function quoteRowsForMatch(match){
 const main=quoteRowsFrom(state.marketOdds?.odds||[],match);
 if(main.length)return main;
 loadOddsBackup();
 return quoteRowsFrom(state.oddsBackup?.odds||[],match);
}
// Velocità: nomi squadra e giorno di ogni riga quote vengono calcolati UNA volta per elenco (non a ogni partita e mercato),
// e il risultato per partita viene memorizzato. Prima si rifaceva tutto per ogni mercato di ogni partita: secondi di blocco sul telefono.
const QUOTE_INDEX=new WeakMap();
function quoteIndexFor(rows){
 let idx=QUOTE_INDEX.get(rows);if(idx)return idx;
 const dayNumber=value=>{const key=dateKey(value);if(!/^\d{4}-\d{2}-\d{2}$/.test(key))return NaN;return Date.parse(key+"T00:00:00Z")/86400000};
 const list=[];
 for(const row of rows){
  if(!(row.bookmakers||[]).length)continue;
  let h=normTeamName(row.home_team||row.home),a=normTeamName(row.away_team||row.away);
  if((!h||!a)&&row.event){
   const parts=String(row.event).split(/\s+(?:[-–—]|vs\.?)\s+/i);
   if(parts.length>=2){h=normTeamName(parts[0]);a=normTeamName(parts.slice(1).join(" - "))}
  }
  if(!h||!a)continue;
  list.push({row,h,a,day:dayNumber(quoteRomeDate(row))});
 }
 idx={list,cache:new Map(),dayNumber};QUOTE_INDEX.set(rows,idx);return idx;
}
function quoteRowsFrom(rows,match){
 const idx=quoteIndexFor(rows);
 const home=normTeamName(match.home),away=normTeamName(match.away),matchDay=dateKey(match.date);
 const key=home+"|"+away+"|"+matchDay;
 const hit=idx.cache.get(key);if(hit)return hit;
 const targetDay=idx.dayNumber(matchDay);
 const same=(x,y)=>!!x&&!!y&&(x===y||(x.length>4&&y.length>4&&(x.includes(y)||y.includes(x))));
  // Il nome del campionato nel feed quote può differire dal calendario:
  // l'abbinamento si basa su entrambe le squadre e sulla data (tolleranza di un giorno per i fusi), non sul testo della lega.
 const out=!Number.isFinite(targetDay)?[]:idx.list.filter(x=>same(x.h,home)&&same(x.a,away)&&Number.isFinite(x.day)&&Math.abs(x.day-targetDay)<=1).map(x=>x.row);
 idx.cache.set(key,out);return out;
}
function bestPriceForMarket(match,label){
 const rows=quoteRowsForMatch(match),firstHalf=String(label).startsWith("1T ");
 const name=String(label).replace(/^1T /,"");
 let market="1x2",line=null,keys=[],teamScope=null,tm;
 if((tm=name.match(/^(Over|Under) ([\d.]+) gol (casa|ospite)$/))){market="team_total";line=Number(tm[2]);keys=[tm[1].toUpperCase()];teamScope=tm[3]==="casa"?"hometeam":"awayteam"}
 else if((tm=name.match(/^Multigol (\d+)-(\d+)$/))){market="multigol";keys=[tm[1]+"_"+tm[2]]}
 else if(["1","X","2"].includes(name))keys=[({"1":"HOME","X":"DRAW","2":"AWAY"})[name]];
 else if(["1X","X2","12"].includes(name)){market="dc";keys=[name,({"1X":"HOME_DRAW","X2":"DRAW_AWAY","12":"HOME_AWAY"})[name]]}
 else if(name==="Goal"||name==="No Goal"){market="btts";keys=[name==="Goal"?"YES":"NO"]}
 else if(/^(Over|Under) \d+(?:\.\d+)?$/.test(name)){market="ou";line=Number(name.replace(/^(?:Over|Under) /,""));keys=[name.startsWith("Under")?"UNDER":"OVER",name.toUpperCase()]}
 else {
  const statMarket=[
   [/^(Over|Under) ([\d.]+) corner$/i,"corners_ou"],
   [/^(Over|Under) ([\d.]+) tiri in porta$/i,"shots_on_target_ou"],
   [/^(Over|Under) ([\d.]+) tiri$/i,"shots_ou"],
   [/^(Over|Under) ([\d.]+) falli$/i,"fouls_ou"],
   [/^(Over|Under) ([\d.]+) ammonizioni$/i,"cards_ou"]
  ].find(([pattern])=>pattern.test(name));
  if(!statMarket)return null;
  const statMatch=name.match(statMarket[0]);line=Number(statMatch[2]);market=statMarket[1];keys=[statMatch[1].toUpperCase(),statMatch[1].toUpperCase()+" "+statMatch[2]];
 }
 const normMarket=value=>String(value||"").toLowerCase().replace(/[^a-z0-9]/g,"");
 const marketAliases={
  "1x2":["1x2","h2h","moneyline","matchresult","matchwinner","fulltimeresult"],
  "dc":["dc","doublechance","double_chance"],
  "team_total":["teamtotal","teamtotals"],
  "multigol":["multigol"],
  "btts":["btts","bothteamstoscore","bothteamstoscoreyesno"],
  "ou":["ou","totals","totalgoals","overunder","goalsou"],
  "corners_ou":["cornersou","cornerstotals","totalcorners","corners","corner","totalcorner"],
  "shots_ou":["shotsou","totalshots","shots","shotstotals"],
  "shots_on_target_ou":["shotsontargetou","shotsontargettotals","shotsontarget","sot"],
  "fouls_ou":["foulsou","totalfouls","fouls","foulstotals"],
  "cards_ou":["cardsou","yellowcardsou","totalcards","cards","yellowcards","cardstotals"]
 };
 const aliases=marketAliases[market]||[market];
 const periodAliases=firstHalf?["1sthalf","firsthalf","1h","half1"]:["fulltime","match","90minutes","ft",""];
 const outcomeAliases={
  HOME:["HOME","home","1","HOME_TEAM"],DRAW:["DRAW","draw","X"],AWAY:["AWAY","away","2","AWAY_TEAM"],
  "1X":["1X","HOME_DRAW","HOME_OR_DRAW"],X2:["X2","DRAW_AWAY","DRAW_OR_AWAY"],"12":["12","HOME_AWAY","NO_DRAW"],
  YES:["YES","yes","OVER_YES"],NO:["NO","no","UNDER_NO"],OVER:["OVER","over","O"],UNDER:["UNDER","under","U"]
 };
 const prices=[],marketProbabilities=[];
 const readPrice=(outcomes,key)=>{
  for(const candidate of (outcomeAliases[key]||[key])){
   const direct=outcomes[candidate]??outcomes[String(candidate).toLowerCase()];const found=direct??Object.entries(outcomes).find(([outcome])=>normMarket(outcome)===normMarket(candidate))?.[1];
   if(found!=null&&Number.isFinite(Number(found))&&Number(found)>1)return Number(found);
  }
  return null;
 };
 for(const row of rows){
  const rowMarkets=[row.market,row.market_key,row.market_name,row.key].map(normMarket).filter(Boolean);
  if(!rowMarkets.some(value=>aliases.includes(value)))continue;
  const period=normMarket(row.period||row.time_period||"full_time");
  if(!periodAliases.includes(period))continue;
  if(line!==null&&!(Number.isFinite(Number(row.line))&&Math.abs(Number(row.line)-line)<0.011))continue;
  if(teamScope){if(normMarket(row.scope)!==teamScope)continue}
  else if(row.scope&& !["match","game","event"].includes(normMarket(row.scope)))continue;
  for(const book of (row.bookmakers||[])){
   if(book.is_exchange===true)continue;
   const outcomes=book.outcomes||book.prices||{};
   let value=null;
   for(const key of keys){value=readPrice(outcomes,key);if(value!==null)break}
   if(value===null)continue;
   prices.push({odd:value,bookmaker:book.name||book.title||book.key||"Bookmaker",updated:book.last_update||book.updated_at||row.last_update||null});
   if(market==="ou"||market==="btts"){
    const selectedKey=keys[0],oppositeKey=({OVER:"UNDER",UNDER:"OVER",YES:"NO",NO:"YES"})[selectedKey];
    const opposite=oppositeKey?readPrice(outcomes,oppositeKey):null;
    if(opposite!==null)marketProbabilities.push((100/value)/(1/value+1/opposite));
   }else if(market==="1x2"){
    const home=readPrice(outcomes,"HOME"),draw=readPrice(outcomes,"DRAW"),away=readPrice(outcomes,"AWAY");
    if(home!==null&&draw!==null&&away!==null){
     const selectedKey=keys[0],selectedPrice=({HOME:home,DRAW:draw,AWAY:away})[selectedKey];
     const inverseSum=1/home+1/draw+1/away;
     marketProbabilities.push(100*(1/selectedPrice)/inverseSum);
    }
   }
  }
 }
 if(!prices.length)return null;
 const best=prices.reduce((a,b)=>b.odd>a.odd?b:a);
 const average=prices.reduce((sum,p)=>sum+p.odd,0)/prices.length;
 const marketProbability=marketProbabilities.length?marketProbabilities.reduce((sum,p)=>sum+p,0)/marketProbabilities.length:null;
 return {prices,odd:best.odd,averageOdd:average,minOdd:Math.min(...prices.map(p=>p.odd)),maxOdd:best.odd,bookmakerCount:prices.length,bookmaker:best.bookmaker,updated:best.updated||prices.map(p=>p.updated).filter(Boolean).sort().at(-1)||null,implied:100/best.odd,marketProbability,marketProbabilitySources:marketProbabilities.length};
}
// ===== Dove giocare la schedina: bookmaker italiano con la quota totale più alta =====
const IT_BOOKS=/^(snai|sisal|pokerstars|betpassion|betitaly|elabet|winbet|fastbet|zonagioco|vincitu|codere|betsson|netwin|starcasino|eurobet|williamhill|bgame|totosi|sunbet|perlaplay|bwin|giocodigitale|admiralbet|starvegas|sportium|stanleybet|domusbet|daznbet|gioca7|staryes|netbet|casinosanremo|sportbet|888sport_it|leovegas|betflag|goldbet|lottomatica|planetwin365|eplay24|betwin360|bet365|better|unibet_it|betfair)$/i;
const bookLabel=b=>{const k=String(b||"").replace(/_it$/i,"");return showBooks()?k.charAt(0).toUpperCase()+k.slice(1):bk(k)};
function bookPlan(items){
 const rows=items.map(x=>{const r=x.player?null:bestPriceForMarket({home:x.home,away:x.away,date:x.date||"",_competition:x.competition},x.market);const byBook={};for(const p of r?.prices||[]){const k=String(p.bookmaker).toLowerCase();if(!IT_BOOKS.test(k))continue;if(!(byBook[k]>=p.odd))byBook[k]=p.odd}return {x,byBook}});
 const covered=rows.filter(r=>Object.keys(r.byBook).length);
 const books=[...new Set(covered.flatMap(r=>Object.keys(r.byBook)))];
 const full=books.map(b=>({b,odd:rows.reduce((a,r)=>a*(r.byBook[b]||NaN),1)})).filter(z=>Number.isFinite(z.odd)).sort((a,b)=>b.odd-a.odd);
 return {rows,covered:covered.length,full};
}
function renderBookPlan(items){
 const head='<section class="panel" id="bookPlan"><div class="section-head"><div><div class="auto-kicker">WINPULSE / CONFRONTO QUOTE</div><h3>Confronto quote della tua schedina</h3><p>Una multipla si compone presso un solo operatore: qui vedi quale pubblica la quota totale più alta per queste selezioni.</p></div></div>';
 const real=items.filter(x=>x.home&&x.away&&x.market&&!x.player);
 if(!real.length)return head+'<p class="small-note">Aggiungi delle partite alla schedina per confrontare i bookmaker.</p></section>';
 if(!state.marketOdds)return head+(state.oddsLoading?'<p class="small-note">Carico le quote dei bookmaker…</p>':'<div class="actions"><button class="secondary" id="bookPlanLoad">Confronta i bookmaker</button></div>')+'</section>';
 const plan=bookPlan(real);
 if(!plan.covered)return head+'<p class="small-note">Per queste partite il feed non ha ancora quote dei bookmaker italiani.</p></section>';
 const sisal=plan.full.find(z=>z.b==="sisal"),best=plan.full[0];
 const top=plan.full.slice(0,6).map((z,i)=>'<tr'+(i===0?' class="calc-on"':'')+'><td>'+esc(bookLabel(z.b))+'</td><td>'+z.odd.toFixed(2)+'</td><td>'+(sisal&&z.b!=="sisal"?((z.odd/sisal.odd-1)*100>=0?"+":"")+((z.odd/sisal.odd-1)*100).toFixed(1)+'%':'—')+'</td></tr>').join("");
 const msg=!best?'<div class="notice">Nessun bookmaker italiano ha quotato <b>tutte</b> le '+real.length+' partite: puoi confrontare evento per evento qui sotto.</div>':'<div class="notice">Quota totale più alta: <b>'+esc(bookLabel(best.b))+'</b> ('+best.odd.toFixed(2)+')'+(sisal&&best.b!=="sisal"?', '+((best.odd/sisal.odd-1)*100).toFixed(1)+'% sopra '+esc(bookLabel("sisal"))+' ('+sisal.odd.toFixed(2)+').':best.b==="sisal"?': coincide con '+esc(bookLabel("sisal"))+'.':'.')+'</div>';
 const per=plan.rows.map(r=>{const e=Object.entries(r.byBook).sort((a,b)=>b[1]-a[1]);return '<div class="fixture"><div><b>'+esc(r.x.home)+' – '+esc(r.x.away)+'</b><small>'+esc(r.x.market)+'</small></div><div style="text-align:right">'+(e.length?'<b>'+e[0][1].toFixed(2)+'</b><small>'+esc(bookLabel(e[0][0]))+(r.byBook.sisal?' · '+esc(bookLabel("sisal"))+' '+r.byBook.sisal.toFixed(2):'')+'</small>':'<small>quota non trovata</small>')+'</div></div>'}).join("");
 return head+msg+(plan.full.length?'<div class="table-wrap"><table class="ref-table"><thead><tr><th>Bookmaker</th><th>Quota totale</th><th>vs '+esc(bookLabel("sisal"))+'</th></tr></thead><tbody>'+top+'</tbody></table></div>':'')+'<h4 style="margin:14px 0 6px">Evento per evento</h4><div class="fixture-list">'+per+'</div><p class="small-note">Solo operatori con concessione ADM. Confronto informativo, nessun accordo con gli operatori. Le quote cambiano di continuo e i bonus non sono inclusi. 18+</p>'+booksToggle()+'</section>';
}
function renderMatchOdds(match){
 if(!state.marketOdds)return '<div class="panel"><h3>Quote sportive per questa partita</h3><p class="small-note">Carica le quote dalla sezione Quote sportive disponibili: appariranno qui quando il feed copre questa partita.</p><button class="secondary" id="refreshOdds" type="button">Aggiorna quote sportive</button></div>';
 const rows=quoteRowsForMatch(match);
 if(!rows.length)return '<div class="panel"><h3>Quote sportive per questa partita</h3><p class="small-note">Nessuna quota trovata per questo incontro nel feed caricato. Nessuna quota viene simulata.</p><button class="secondary" id="refreshOdds" type="button">Aggiorna quote bookmaker</button></div>';
 return '<div class="panel"><div class="section-head"><div><h3>Quote sportive · '+esc(match.home)+' – '+esc(match.away)+'</h3><p>Quote dei bookmaker disponibili; WINPULSE confronta le offerte e seleziona il prezzo migliore per ciascun mercato.</p></div><button class="secondary" id="refreshOdds" type="button">Aggiorna</button></div><div class="fixture-list">'+rows.map(row=>'<article class="fixture" style="display:block"><b>'+esc(row.market||"Mercato")+'</b><small>'+(row.line!=null?"Linea "+esc(row.line)+" · ":"")+(row.period?esc(row.period)+" · ":"")+'</small>'+row.bookmakers.map(book=>'<div class="actions" style="margin-top:7px;flex-wrap:wrap"><b>'+esc(bk(book.name||book.title||book.key))+'</b>'+Object.entries(book.outcomes||{}).map(([k,v])=>'<span class="tag">'+esc(k)+' '+(Number.isFinite(Number(v))?Number(v).toFixed(2):esc(v))+'</span>').join("")+'<small>'+esc(book.last_update||row.last_update||"Aggiornamento N/D")+'</small></div>').join("")+'</article>').join("")+'</div></div>';
}
function renderMarketAnalysis(r){
 const homeRows=state.results.filter(x=>x.home===r.home).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
 const awayRows=state.results.filter(x=>x.away===r.away).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
 const specs={fulltime:{label:"Gol partita · 90 minuti",home:"ft_home",away:"ft_away"},firsthalf:{label:"Primo tempo · gol",home:"ht_home",away:"ht_away"},multigol_home:{label:"Multigol squadra casa",home:"ft_home",away:"ft_away"},multigol_away:{label:"Multigol squadra ospite",home:"ft_home",away:"ft_away"},corners:{label:"Calci d'angolo",home:"home_corners",away:"away_corners"},shots:{label:"Tiri totali",home:"home_shots",away:"away_shots"},shots_on_target:{label:"Tiri in porta",home:"home_target",away:"away_target"},fouls:{label:"Falli",home:"home_fouls",away:"away_fouls"},yellow:{label:"Ammonizioni",home:"home_yellow",away:"away_yellow"},red:{label:"Espulsioni",home:"home_red",away:"away_red"}};
 const s=specs[state.analysisMarket||"fulltime"]||specs.fulltime,hs=statSummary(homeRows,s.home),as=statSummary(awayRows,s.away);
 const fmt=v=>v===null?"N/D":v.toFixed(2);
 const box=(name,x)=>'<div class="card"><div class="metric-label">'+name+'</div><div class="metric-value">'+fmt(x.avg)+'</div><div class="metric-foot">Media per gara</div><div class="metric-foot">Ultime 5: '+fmt(x.recent)+'</div></div>';
 let extra="";
 if(["fulltime","firsthalf","multigol_home","multigol_away"].includes(state.analysisMarket||"fulltime")){
  const lines=[["0 gol",0,0],["1 gol",1,1],["Multigol 1–2",1,2],["Multigol 1–3",1,3],["Multigol 2–4",2,4],["2–3 gol",2,3],["4+ gol",4,99]];
  extra='<div class="panel"><h3>Distribuzione dei gol segnati</h3><div class="table-wrap"><table><thead><tr><th>SQUADRA</th>'+lines.map(x=>'<th>'+x[0]+'</th>').join("")+'</tr></thead><tbody><tr><td>'+esc(r.home)+' · in casa</td>'+lines.map(x=>'<td>'+(rangeRate(homeRows,s.home,x[1],x[2])===null?"N/D":rangeRate(homeRows,s.home,x[1],x[2]).toFixed(1)+"%")+'</td>').join("")+'</tr><tr><td>'+esc(r.away)+' · in trasferta</td>'+lines.map(x=>'<td>'+(rangeRate(awayRows,s.away,x[1],x[2])===null?"N/D":rangeRate(awayRows,s.away,x[1],x[2]).toFixed(1)+"%")+'</td>').join("")+'</tr></tbody></table></div><p class="small-note">Percentuali calcolate solo sulle gare con il dato effettivamente pubblicato.</p></div>';
 }
 const averageCard=(name,summary)=>'<div class="card"><div class="metric-label">'+name+'</div><div class="metric-value">'+fmt(summary.avg)+'</div><div class="metric-foot">Media per gara</div><div class="metric-foot">Ultime 5: '+fmt(summary.recent)+'</div></div>';
 const eventRows='<div class="panel"><h3>Statistiche di corner e tiri</h3><p class="small-note">Statistiche storiche: squadra casa nelle gare casalinghe e squadra ospite nelle trasferte. Mostriamo solo i valori presenti nella fonte.</p><div class="grid">'+
  averageCard(esc(r.home)+' · Corner in casa',statSummary(homeRows,"home_corners"))+
  averageCard(esc(r.away)+' · Corner in trasferta',statSummary(awayRows,"away_corners"))+
  averageCard(esc(r.home)+' · Tiri totali in casa',statSummary(homeRows,"home_shots"))+
  averageCard(esc(r.away)+' · Tiri totali in trasferta',statSummary(awayRows,"away_shots"))+
  averageCard(esc(r.home)+' · Tiri in porta in casa',statSummary(homeRows,"home_target"))+
  averageCard(esc(r.away)+' · Tiri in porta in trasferta',statSummary(awayRows,"away_target"))+
  '</div></div>';
 return '<div class="section-head"><div><h2>'+s.label+'</h2><p>Medie storiche della squadra di casa nelle gare casalinghe e della squadra ospite in trasferta.</p></div></div><div class="grid">'+box(esc(r.home)+' · CASA',hs)+box(esc(r.away)+' · TRASFERTA',as)+'</div>'+eventRows+extra;
}


function upcomingAll(){const today=new Date().toISOString().slice(0,10),out=[];for(const r of state.fixtures){if(dateKey(r.date)>=today)out.push({...r,_competition:state.competition,_played:false})}return out.sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)))}
function renderEvents(c){
 if(!state.eventsAll&&!state.eventsAllLoading){
  c.innerHTML='<div class="section-head"><div><h2>Tutti gli eventi · prossimi 7 giorni</h2><p>Ricerca simultanea su campionati e coppe europee.</p></div></div><div class="empty">Caricamento calendario di tutte le competizioni…</div>';
  state.eventsAllLoading=true;getAllUpcomingForAuto().then(rows=>{state.eventsAll=rows;state.eventsAllError=null}).catch(err=>{state.eventsAllError=err.message}).finally(()=>{state.eventsAllLoading=false;if(state.page==="events")render()});return;
 }
 if(state.eventsAllError){c.innerHTML='<div class="empty">Calendari non disponibili: '+esc(state.eventsAllError)+'</div>';return}
 if(!state.eventsAll){c.innerHTML='<div class="empty">Caricamento calendario…</div>';return}
 const allRows=state.eventsAll.filter(r=>{const d=(new Date(dateKey(r.date)+"T00:00:00Z")-new Date(romeToday()))/86400000;return d>=0&&d<=7&&isFutureFixture(r)});
 const days=[...new Set(allRows.map(r=>dateKey(r.date)))].sort(),today=romeToday();
 const picked=(state.eventsDays||[]).filter(d=>days.includes(d));
 const comps=[...new Set(allRows.map(r=>r._competition).filter(Boolean))].sort((x,y)=>x.localeCompare(y,"it")),comp=comps.includes(state.eventsComp)?state.eventsComp:"all";
 const rows=allRows.filter(r=>(!picked.length||picked.includes(dateKey(r.date)))&&(comp==="all"||r._competition===comp));
 const dayLabel=d=>{const diff=Math.round((new Date(d+"T00:00:00Z")-new Date(today+"T00:00:00Z"))/86400000);const base=new Date(d+"T12:00:00Z").toLocaleDateString("it-IT",{weekday:"short",day:"2-digit",month:"short",timeZone:"UTC"});return diff===0?"Oggi · "+base:diff===1?"Domani · "+base:base};
 const counts=Object.fromEntries(days.map(d=>[d,allRows.filter(r=>dateKey(r.date)===d&&(comp==="all"||r._competition===comp)).length]));
 const filters='<div class="panel event-filters"><label class="event-search">CERCA SQUADRA<input id="eventsSearch" type="search" placeholder="Nome squadra…" autocomplete="off"></label><div class="event-filter-head"><b>Giorni</b><small>Tocca uno o più giorni. Nessuna selezione = tutti.</small></div><div class="sheet-chips event-days"><button class="'+(picked.length?"":"on")+'" data-event-day="all">Tutti ('+allRows.filter(r=>comp==="all"||r._competition===comp).length+')</button>'+days.map(d=>'<button class="'+(picked.includes(d)?"on":"")+'" data-event-day="'+d+'">'+esc(dayLabel(d))+' ('+counts[d]+')</button>').join("")+'</div><label class="event-comp">CAMPIONATO<select id="eventsComp"><option value="all">Tutti i campionati</option>'+comps.map(x=>'<option value="'+esc(x)+'" '+(x===comp?"selected":"")+'>'+esc(x)+'</option>').join("")+'</select></label></div>';
 c.innerHTML='<div class="section-head"><div><h2>Partite in programma</h2><p>Calendari aggregati dei prossimi 7 giorni, filtrabili per giorno e campionato.</p></div><span class="tag">'+rows.length+' EVENTI</span></div>'+filters+'<div class="fixture-list">'+(rows.map((r,i)=>'<label class="fixture event-choice"><span><input type="checkbox" data-event="'+i+'"> <b>'+esc(r.home)+' – '+esc(r.away)+'</b><small>'+esc(r._competition)+' · '+fmtDate(r.date)+' · '+(r.time||"Orario N/D")+'</small></span><span class="tag">Analisi dati</span></label>').join("")||'<div class="empty">Nessun evento pubblicato nei prossimi sette giorni.</div>')+'</div><div class="actions" style="margin-top:14px"><button class="primary" id="evaluateEvents">Valuta eventi selezionati</button><button class="secondary" id="selectAllEvents">Seleziona tutti</button></div><div id="eventEvaluation" class="panel" style="margin-top:14px">Seleziona gli eventi e avvia l’analisi.</div>';
 state.visibleEvents=rows;
 c.querySelectorAll("[data-event-day]").forEach(btn=>btn.addEventListener("click",()=>{const d=btn.dataset.eventDay;if(d==="all")state.eventsDays=[];else{const set=new Set(state.eventsDays||[]);set.has(d)?set.delete(d):set.add(d);state.eventsDays=[...set]}render()}));
 c.querySelector("#eventsComp")?.addEventListener("change",e=>{state.eventsComp=e.target.value;render()});c.querySelector("#eventsSearch")?.addEventListener("input",e=>{const q=e.target.value.trim().toLocaleLowerCase("it");c.querySelectorAll(".event-choice").forEach(l=>{l.hidden=!!q&&!l.textContent.toLocaleLowerCase("it").includes(q)})});
}
async function evaluateSelectedEvents(){
 const picked=[...document.querySelectorAll("[data-event]:checked")].map(x=>state.visibleEvents[Number(x.dataset.event)]).filter(Boolean),out=$("#eventEvaluation");
 if(!picked.length){out.textContent="Seleziona almeno un evento.";return}
 out.textContent="Analisi in corso…";const saved=state.results,resultsByComp={},failures={};
 try{
  const competitions=[...new Set(picked.map(r=>r._competition))];let cursor=0;
  await Promise.all(Array.from({length:Math.min(4,competitions.length)},async()=>{while(cursor<competitions.length){const competition=competitions[cursor++],key=competition+":results";try{if(state.cache[key])resultsByComp[competition]=state.cache[key];else{const response=await fetch(`${ROOT}/${COMPS[competition]}/results_2627.csv`,{cache:"no-cache"});if(!response.ok)throw Error("HTTP "+response.status);resultsByComp[competition]=csv(await response.text());state.cache[key]=resultsByComp[competition]}}catch(error){failures[competition]=error.message||String(error)}}}));
  const groups=[
   ["1X2 e doppia chance",m=>["1","X","2","1X","X2","12"].includes(m)],
   ["Gol",m=>/^(Over|Under) [\d.]+$/.test(m)||m==="Goal"||m==="No Goal"],
   ["Primo tempo",m=>m.startsWith("1T ")],
   ["Corner",m=>m.toLowerCase().includes("corner")],
   ["Tiri",m=>m.toLowerCase().includes("tiri")],
   ["Disciplina",m=>m.toLowerCase().includes("falli")||m.toLowerCase().includes("ammonizioni")],
   ["Altri mercati",m=>m.startsWith("Multigol")||m.startsWith("Handicap europeo")||m.startsWith("Risultato esatto")||((m.startsWith("Over ")||m.startsWith("Under "))&&(m.endsWith("gol casa")||m.endsWith("gol ospite")))]
  ];
  const sections=[];
  for(const r of picked){
   if(failures[r._competition]){sections.push('<div class="fixture"><div><b>'+esc(r.home)+' – '+esc(r.away)+'</b><small>'+esc(r._competition)+' · '+fmtDate(r.date)+'</small></div><span class="notice warn">Archivio non disponibile: '+esc(failures[r._competition])+'</span></div>');continue}
   state.results=(resultsByComp[r._competition]||[]).filter(played);const model=estimate(r.home,r.away);
   if(!model.ok){sections.push('<div class="panel"><b>'+esc(r.home)+' – '+esc(r.away)+'</b><p class="small-note">'+esc(r._competition)+' · '+esc(model.reason||"Dati insufficienti")+'</p></div>');continue}
   const marketRows=groups.map(([label,test])=>{const values=model.markets.filter(x=>test(x[0]));if(!values.length)return "";return '<section class="event-market-group"><h4>'+label+'</h4><div class="market-grid">'+values.map(([name,prob])=>'<div class="market"><b>'+esc(name)+'</b><strong>'+prob.toFixed(1)+'%</strong><small>Campione '+(model.marketSamples?.[name]??Math.min(...model.sample))+' · stima modello</small></div>').join("")+'</div></section>'}).join("");
   sections.push('<div class="panel"><div class="section-head"><div><h3>'+esc(r.home)+' – '+esc(r.away)+'</h3><p>'+esc(r._competition)+' · '+fmtDate(r.date)+'</p></div><span class="tag">ANALISI MODELLO</span></div>'+marketRows+'<p class="small-note">Probabilità statistiche indicative, non quote bookmaker e non probabilità calibrate. Sono mostrati tutti i mercati per cui esistono dati; un campione piccolo resta fragile.</p></div>');
  }
  out.innerHTML=sections.join("");
 }catch(error){out.textContent="Analisi non completata: "+error.message}
 finally{state.results=saved}
}
function readAutoHistory(){try{const data=JSON.parse(localStorage.getItem("winpulse-auto-history")||"[]");return Array.isArray(data)?data:[]}catch{return []}}
async function saveAutoHistory(){
 const picks=state.autoCandidates||[];if(!picks.length)return;
 const item={id:state.autoSavedId||(crypto.randomUUID?crypto.randomUUID():String(Date.now())+"-"+Math.random().toString(36).slice(2)),savedAt:new Date().toISOString(),stake:Number($("#autoStake")?.value||0),target:Number($("#autoTarget")?.value||0),competitions:[...new Set(picks.map(x=>x.r._competition))],status:"pending",totalOdds:picks.reduce((v,x)=>v*Number(x.odd||1),1),picks:picks.map(x=>({home:x.r.home,away:x.r.away,date:x.r.date,competition:x.r._competition,market:x.market,prob:Number(x.prob),modelProb:Number(x.modelProb??x.prob),marketProb:Number.isFinite(x.marketProb)?Number(x.marketProb):null,sample:x.sample,odd:Number(x.odd||0),bookmaker:x.bookmaker||"",quoteUpdated:x.quoteUpdated||null,model:["1","X","2","1X","X2","12","Over 1.5","Over 2.5","Over 3.5","Goal","No Goal","1T 1","1T X","1T 2","1T 1X","1T X2","1T 12","1T Over 0.5","1T Over 1.5","1T Over 2.5","1T Goal","1T No Goal"].includes(x.market)?"Poisson":"frequenza storica smussata"}))};
 const box=$("#autoHistoryNotice");if(box)box.textContent="Salvataggio nell’archivio pubblico…";
 try{const response=await fetch("./api/predictions",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(item)});const result=await response.json();if(!response.ok)throw Error(result.error||"Salvataggio non riuscito");const history=readAutoHistory();history.unshift(item);localStorage.setItem("winpulse-auto-history",JSON.stringify(history.slice(0,50)));state.autoSavedId=item.id;if(box)box.textContent="Bolla registrata nell’archivio condiviso alle "+new Date(item.savedAt).toLocaleTimeString("it-IT",{hour:"2-digit",minute:"2-digit"})+"."; }catch(error){const history=readAutoHistory();history.unshift(item);localStorage.setItem("winpulse-auto-history",JSON.stringify(history.slice(0,50)));state.autoSavedId=item.id;if(box)box.textContent="Pubblicazione non riuscita: la bolla resta salvata solo su questo dispositivo ("+error.message+").";}
}
function renderSavedAutoHistory(c){
 const history=readAutoHistory();
 c.innerHTML='<div class="section-head"><div><h2>Archivio analisi</h2><p>Storico salvato esclusivamente su questo dispositivo e browser. Non è sincronizzato con altri telefoni.</p></div>'+(history.length?'<button class="secondary" id="clearAutoHistory">Cancella storico</button>':'')+'</div>'+
 (history.length?history.map(item=>'<div class="panel" style="margin-bottom:12px"><div class="section-head"><div><h3>'+fmtDate(item.savedAt)+'</h3><p>'+esc((item.competitions||[]).join(" · "))+' · '+(item.picks||[]).length+' eventi · Puntata €'+Number(item.stake||0).toFixed(2)+' · Ritorno obiettivo €'+Number(item.target||0).toFixed(2)+'</p></div></div><div class="fixture-list">'+(item.picks||[]).map(x=>'<div class="fixture"><div><b>'+esc(x.home)+' – '+esc(x.away)+'</b><small>'+esc(x.competition)+' · '+fmtDate(x.date)+' · '+esc(x.market)+' · campione '+esc(x.sample)+'</small></div><strong>'+Number(x.prob).toFixed(1)+'%</strong></div>').join("")+'</div></div>').join(""):'<div class="empty">Nessuna analisi salvata. Usa “Salva nello storico” dopo aver generato una proposta.</div>')+
 '<p class="small-note">I dati restano nella memoria locale del browser. Cancellando i dati del sito o cambiando dispositivo, lo storico potrebbe andare perso.</p>';
}


function readSharedSlip(){
 try{
  const match=location.hash.match(/^#wp-slip=([A-Za-z0-9_-]+)$/);if(!match)return null;
  const token=match[1].replace(/-/g,"+").replace(/_/g,"/");const padded=token+"=".repeat((4-token.length%4)%4);const raw=decodeURIComponent(escape(atob(padded)));
  const data=JSON.parse(raw);
  if(data.v!==1||!Array.isArray(data.picks)||!data.picks.length||data.picks.length>30)return null;
  return data;
 }catch{return null}
}
function shareAutoSlip(){
 const picks=state.autoCandidates||[];
 if(!picks.length){alert("Genera prima una schedina.");return}
 const payload={v:1,at:new Date().toISOString(),stake:Number($("#autoStake")?.value||0),total:picks.reduce((v,x)=>v*Number(x.odd||1),1),picks:picks.map(x=>({h:x.r.home,a:x.r.away,c:x.r._competition,d:x.r.date,m:x.market,o:Number(x.odd||0),p:Number(x.prob||0),b:x.bookmaker||""}))};
 const bytes=unescape(encodeURIComponent(JSON.stringify(payload)));
 const token=btoa(bytes).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
 const url=location.origin+location.pathname+"#wp-slip="+token;
 if(url.length>12000){alert("La schedina è troppo lunga per creare un link condivisibile. Riduci il numero di eventi.");return}
 const done=()=>{const notice=$("#autoHistoryNotice");if(notice)notice.textContent="Link della schedina copiato: puoi inviarlo all’esterno.";};
 if(navigator.clipboard?.writeText){navigator.clipboard.writeText(url).then(done).catch(()=>prompt("Copia il link della schedina:",url));}
 else prompt("Copia il link della schedina:",url);
}
function renderSharedSlip(data){
 const rows=data.picks.map((p,i)=>'<div class="fixture"><div><b>'+esc(p.h)+' – '+esc(p.a)+'</b><small>'+esc(p.c)+' · '+fmtDate(p.d)+' · '+esc(p.m)+'</small><small>'+esc(p.b||"Bookmaker non indicato")+'</small></div><div><b>'+Number(p.o).toFixed(2)+'</b><small>'+Number(p.p).toFixed(1)+'% stimata</small></div></div>').join("");
 return '<div class="panel" style="margin-bottom:16px;border:2px solid var(--accent)"><div class="section-head"><div><h2>Schedina condivisa WINPULSE</h2><p>Link ricevuto · '+new Date(data.at).toLocaleString("it-IT")+'</p></div><span class="tag">CONDIVISA</span></div><div class="fixture-list">'+rows+'</div><div class="grid"><div class="card"><div class="metric-label">QUOTA TOTALE INDICATIVA</div><div class="metric-value">'+Number(data.total).toFixed(2)+'</div></div><div class="card"><div class="metric-label">PUNTATA SIMULATA</div><div class="metric-value">€'+Number(data.stake||0).toFixed(2)+'</div></div></div><p class="small-note">Le quote possono cambiare e le probabilità sono stime. Questa è una copia informativa della schedina al momento della condivisione, non un collegamento di piazzamento presso un bookmaker.</p></div>';
}
function renderAuto(c){
 const comps=Object.keys(COMPS),history=readAutoHistory(),quotes=state.marketOdds?.odds?.length||0;
 const dateChoices=autoDateChoices(),dateOptions=dateChoices.map(({key,label,i})=>'<label class="auto-date-option"><input type="checkbox" data-auto-date="'+key+'" checked><span><b>'+esc(i===0?"Oggi":i===1?"Domani":label)+'</b><small>'+esc(key.split("-").reverse().join("/"))+'</small></span></label>').join("");
 const options=comps.map(name=>'<label class="auto-comp-option"><input type="checkbox" data-auto-comp="'+esc(name)+'" checked> '+esc(name)+'</label>').join("");
 const feed=state.marketOdds?(quotes+" prezzi · "+(state.marketOdds.bookmakerCount||0)+" bookmaker"):"Non ancora caricato";
 c.innerHTML='<div class="auto-studio">'+
 '<div class="auto-studio-head"><div><div class="auto-kicker">WINPULSE / NUOVO MOTORE DI ANALISI</div><h2>Generatore intelligente</h2><p>Calendari, statistiche e quote vengono elaborati in processi separati. Un campionato non può fermare gli altri.</p></div><div class="auto-studio-mark">WP<span>AI</span></div></div>'+
 '<div class="auto-status-grid"><div class="auto-status-card"><small>COMPETIZIONI</small><b>'+comps.length+'</b><span>Incluse nella ricerca iniziale</span></div><div class="auto-status-card"><small>FEED QUOTE</small><b id="autoFeedStatus">'+(state.marketOdds?"Connesso":"Da aggiornare")+'</b><span id="autoFeedDetail">'+esc(feed)+'</span></div><div class="auto-status-card"><small>STORICO LOCALE</small><b>'+history.length+'</b><span>Analisi salvate su questo dispositivo</span></div></div>'+
 '<div class="auto-step-title"><span>01</span><div><b>Imposta la ricerca</b><small>La ricerca parte da tutte le competizioni. Puoi restringerla quando vuoi.</small></div></div>'+
 '<div class="panel auto-config-panel"><div class="auto-config-grid">'+
 '<label>Mercati<select id="autoCategory"><option value="all">Tutti i mercati supportati</option><option value="goals">Gol e Over/Under</option><option value="result">1X2 e doppia chance</option><option value="firsthalf">Primo tempo</option><option value="corners">Calci d’angolo</option><option value="shots">Tiri e tiri in porta</option><option value="cards">Ammonizioni</option><option value="discipline">Falli</option><option value="players">Mercati giocatori</option></select></label>'+
 '<label>Numero eventi<select id="autoMax">'+Array.from({length:30},(_,i)=>'<option value="'+(i+1)+'" '+(i===9?'selected':'')+'>'+(i+1)+'</option>').join("")+'</select></label>'+
 '<label>Finestra calendario<span class="small-note">Massimo 7 giorni</span></label>'+
 '<label>Importo simulato (€)<input id="autoStake" type="number" min="0.01" step=".01" value="10"></label>'+
 '<label>Ritorno lordo obiettivo (€)<input id="autoTarget" type="number" min="0.01" max="50000" step=".01" value="40"></label>'+
 '<label>Profilo<select id="autoRisk"><option value="balanced">Bilanciato · almeno 52% stimato</option><option value="conservative">Selettivo · almeno 65% stimato</option><option value="exploratory">Esplorativo · almeno 40% stimato</option></select></label>'+
 '<label>Ordina per<select id="autoStrategy"><option value="prob">Probabilità stimata</option><option value="coverage">Qualità e copertura dati</option><option value="value">Discrepanza teorica quota/modello</option></select></label></div>'+
 '<div class="auto-date-panel"><div class="auto-date-head"><div><b>Giorni da analizzare</b><small>Seleziona una o più date entro i prossimi 7 giorni.</small></div><div class="auto-date-actions"><button class="secondary" id="autoDateAll" type="button">Tutte</button><button class="secondary" id="autoDateToday" type="button">Oggi</button><button class="secondary" id="autoDateTomorrow" type="button">Domani</button></div></div><div class="auto-date-grid">'+dateOptions+'</div></div><div class="auto-competition-toolbar"><span id="autoCompCount">'+comps.length+'/'+comps.length+' selezionate</span><button class="secondary" id="autoSelectAll" type="button">Tutte</button><button class="secondary" id="autoSelectSerieA" type="button">Solo Serie A</button><button class="secondary" id="autoSelectNone" type="button">Nessuna</button></div>'+
 '<details class="auto-competition-details"><summary>Campionati e coppe <span>'+comps.length+' disponibili</span></summary><div class="auto-competition-grid">'+options+'</div></details>'+
 '<details class="auto-advanced"><summary>Impostazioni avanzate e quote</summary><div class="auto-config-grid auto-advanced-grid"><div class="small-note">Chiave ODSS e credenziali restano nei segreti Cloudflare: il browser non le riceve.</div><label>Filtro mercati giocatore<select id="autoPlayerMarket"><option value="all">Tutti i mercati giocatore</option><option value="goals">Marcatori</option><option value="shots">Tiri</option><option value="shots_on_target">Tiri in porta</option><option value="assists">Assist</option><option value="cards">Ammonizioni</option><option value="fouls">Falli</option></select></label></div><div class="actions"><button class="secondary" id="refreshOdds" type="button">↻ Aggiorna quote ora</button><small class="small-note">Confronto automatico dei bookmaker restituiti dal fornitore.</small></div></details>'+
 '<div class="auto-disclaimer"><b>Regole di affidabilità</b><p>Le probabilità sono stime statistiche, non garanzie. I mercati vengono proposti solo quando esistono statistiche e quote reali compatibili. Se un dato manca, viene escluso o indicato come N/D: non viene inventato.</p></div>'+
 '<button class="primary auto-run-button" id="runAuto" type="button">Avvia nuova analisi <span>→</span></button></div>'+
 '<div id="autoResults" class="auto-results"><div class="auto-empty"><span>✦</span><b>Motore pronto</b><p>Il caricamento dei calendari avverrà in un processo separato, senza bloccare la navigazione del sito.</p></div></div></div>';
 const dateInputs=[...c.querySelectorAll("[data-auto-date]")];
 const selectDates=mode=>{
  const first=dateInputs[0]?.dataset.autoDate,second=dateInputs[1]?.dataset.autoDate;
  dateInputs.forEach(input=>{input.checked=mode==="all"||(mode==="today"&&input.dataset.autoDate===first)||(mode==="tomorrow"&&input.dataset.autoDate===second)});
 };
 c.querySelector("#autoDateAll")?.addEventListener("click",()=>selectDates("all"));
 c.querySelector("#autoDateToday")?.addEventListener("click",()=>selectDates("today"));
 c.querySelector("#autoDateTomorrow")?.addEventListener("click",()=>selectDates("tomorrow"));
 const shared=readSharedSlip();if(shared)c.querySelector("#autoResults")?.insertAdjacentHTML("beforebegin",renderSharedSlip(shared));
}
function renderProbabilityEngine(match,poissonModel,history=state.results){
 if(!poissonModel?.ok)return '<div class="panel"><h3>WINPULSE Probability Engine</h3><div class="empty">Dati insufficienti per confrontare i modelli.</div></div>';
 const valid=history.filter(played),homeRows=valid.filter(x=>x.home===match.home),awayRows=valid.filter(x=>x.away===match.away);
 const league=valid.length?valid.map(x=>({w:num(x.ft_home)>num(x.ft_away),d:num(x.ft_home)===num(x.ft_away),l:num(x.ft_home)<num(x.ft_away),o:num(x.ft_home)+num(x.ft_away)>=3,g:num(x.ft_home)>0&&num(x.ft_away)>0})): [];
 if(!homeRows.length||!awayRows.length||!league.length)return '<div class="panel"><h3>WINPULSE Probability Engine</h3><div class="empty">Campione empirico insufficiente.</div></div>';
 const prior={w:league.filter(x=>x.w).length/league.length,d:league.filter(x=>x.d).length/league.length,l:league.filter(x=>x.l).length/league.length,o:league.filter(x=>x.o).length/league.length,g:league.filter(x=>x.g).length/league.length};
 const rate=(rows,test,key)=>{const vals=rows.filter(x=>num(x.ft_home)!==null&&num(x.ft_away)!==null);return (vals.filter(test).length+4*prior[key])/(vals.length+4)};
 const h=[rate(homeRows,x=>num(x.ft_home)>num(x.ft_away),"w"),rate(homeRows,x=>num(x.ft_home)===num(x.ft_away),"d"),rate(homeRows,x=>num(x.ft_home)<num(x.ft_away),"l")];
 const a=[rate(awayRows,x=>num(x.ft_away)<num(x.ft_home),"l"),rate(awayRows,x=>num(x.ft_away)===num(x.ft_home),"d"),rate(awayRows,x=>num(x.ft_away)>num(x.ft_home),"w")];
 const empirical=[0,1,2].map(i=>50*(h[i]+a[i]));
 const poissonValues=["1","X","2"].map(k=>(poissonModel.markets.find(x=>x[0]===k)?.[1]??0));
 const blended=empirical.map((v,i)=>(v+poissonValues[i])/2),sum=blended.reduce((x,y)=>x+y,0)||1;
 const empOver=(rate(homeRows,x=>num(x.ft_home)+num(x.ft_away)>=3,"o")+rate(awayRows,x=>num(x.ft_home)+num(x.ft_away)>=3,"o"))*50;
 const empGoal=(rate(homeRows,x=>num(x.ft_home)>0&&num(x.ft_away)>0,"g")+rate(awayRows,x=>num(x.ft_home)>0&&num(x.ft_away)>0,"g"))*50;
 const pois=k=>poissonModel.markets.find(x=>x[0]===k)?.[1]??null;
 const rows=[["1",poissonValues[0],empirical[0],blended[0]*100/sum],["X",poissonValues[1],empirical[1],blended[1]*100/sum],["2",poissonValues[2],empirical[2],blended[2]*100/sum],["Over 2.5",pois("Over 2.5"),empOver,(pois("Over 2.5")+empOver)/2],["Goal",pois("Goal"),empGoal,(pois("Goal")+empGoal)/2]];
 return '<section class="panel"><div class="section-head"><div><div class="auto-kicker">WINPULSE / PROBABILITY ENGINE</div><h3>Confronto dei modelli</h3><p>Poisson contro frequenze empiriche casa/trasferta con prior del campionato.</p></div><span class="tag">SPERIMENTALE</span></div>'+table(["MERCATO","POISSON","EMPIRICO","COMBINATO"],rows.map(x=>[esc(x[0]),x[1]===null?"N/D":x[1].toFixed(1)+"%",x[2].toFixed(1)+"%",x[3].toFixed(1)+"%"]))+'<p class="small-note">Campione: '+homeRows.length+' gare della squadra di casa e '+awayRows.length+' trasferte della squadra ospite. Il modello empirico usa uno smoothing con prior del campionato; il combinato pesa 50% Poisson e 50% empirico. È una comparazione sperimentale, non ancora calibrata né validata con backtest dedicato: non sostituisce le probabilità del modello principale e non alimenta il Value Bet Scanner.</p></section>';
}
function renderValueScanner(c){
 const fixtures=matchOptions().filter(isFutureFixture),markets=["1","X","2","Over 1.5","Over 2.5","Over 3.5","Goal","No Goal"],candidates=[],unmatched=[];
 if(!state.marketOdds){
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MARKET INTELLIGENCE</div><h2>Modello vs mercato</h2><p>Confronto tra probabilità Poisson e quote reali del feed ODSS.</p></div></div><div class="panel"><div class="empty">'+(state.oddsLoading?'Caricamento delle quote reali…':state.oddsError?esc(state.oddsError):'Carica il feed bookmaker per avviare la scansione.')+'</div><button class="primary" id="refreshOdds" '+(state.oddsLoading?'disabled':'')+'>Riprova / aggiorna quote</button></div>';
  if(!state.oddsLoading&&!state.oddsError)loadOdds();
  return;
 }
 for(const fixture of fixtures){
  const model=estimate(fixture.home,fixture.away,state.results);
  if(!model.ok)continue;
  for(const market of markets){
   const probability=model.markets.find(x=>x[0]===market)?.[1];
   if(!Number.isFinite(probability))continue;
   const quote=bestPriceForMarket(fixture,market);
   if(!quote||!Number.isFinite(quote.marketProbability))continue;
   const edge=probability-quote.marketProbability,ev=(probability/100)*quote.odd-1;
   candidates.push({fixture,market,probability,quote,edge,ev,sample:model.marketSamples?.[market]??Math.min(...model.sample)});
  }
 }
 candidates.sort((a,b)=>b.ev-a.ev);
 state.valueScannerRows=candidates;
 const positive=candidates.filter(x=>x.ev>0),limited=positive.filter(x=>x.sample<8).length;
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MARKET INTELLIGENCE</div><h2>Modello vs mercato</h2><p>Solo mercati con probabilità del modello e prezzi reali confrontabili nel feed.</p></div><button class="secondary" id="refreshOdds">↻ Aggiorna quote</button></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">PARTITE FUTURE</div><div class="metric-value">'+fixtures.length+'</div></div><div class="card"><div class="metric-label">CONFRONTI DISPONIBILI</div><div class="metric-value">'+candidates.length+'</div></div><div class="card"><div class="metric-label">EV TEORICO POSITIVO</div><div class="metric-value">'+positive.length+'</div></div><div class="card"><div class="metric-label">CAMPIONI RIDOTTI</div><div class="metric-value">'+limited+'</div></div></div>'+
 (positive.length?'<div class="fixture-list">'+positive.slice(0,60).map(x=>'<article class="panel"><div class="section-head"><div><h3>'+esc(x.fixture.home)+' – '+esc(x.fixture.away)+'</h3><p>'+esc(x.fixture._competition||state.competition)+' · '+fmtDate(x.fixture.date)+' · '+esc(x.market)+'</p></div><span class="tag '+(x.sample>=8?'tag-good':'tag-warn')+'">'+(x.sample>=8?'CAMPIONE ≥ 8':'CAMPIONE RIDOTTO')+'</span></div><div class="grid"><div class="card"><div class="metric-label">PROBABILITÀ WINPULSE</div><div class="metric-value">'+x.probability.toFixed(1)+'%</div></div><div class="card"><div class="metric-label">PROBABILITÀ MERCATO</div><div class="metric-value">'+x.quote.marketProbability.toFixed(1)+'%</div></div><div class="card"><div class="metric-label">MIGLIOR QUOTA</div><div class="metric-value">'+x.quote.odd.toFixed(2)+'</div><div class="metric-foot">'+esc(bk(x.quote.bookmaker))+'</div></div><div class="card"><div class="metric-label">EV TEORICO</div><div class="metric-value">'+(x.ev*100>=0?'+':'')+(x.ev*100).toFixed(1)+'%</div><div class="metric-foot">Edge '+(x.edge>=0?'+':'')+x.edge.toFixed(1)+' punti</div></div></div><div class="actions"><button class="secondary" data-value-save="'+candidates.indexOf(x)+'">Registra previsione</button><button class="secondary" data-value-open="'+esc([x.fixture.home,x.fixture.away,x.fixture.date].join('|'))+'">Apri analisi</button></div><p class="small-note">Campione modello: '+x.sample+' · quota aggiornata '+esc(x.quote.updated||'data N/D')+'. EV teorico prima di limiti, variazioni prezzo e costi.</p></article>').join('')+'</div>':'<div class="empty">Nessun confronto con EV teorico positivo e mercato completo nel feed attuale. Non vengono inventate quote o probabilità di mercato.</div>')+
 '<div class="panel"><h3>Metodo e limiti</h3><p class="small-note">La probabilità WINPULSE proviene dal modello Poisson attuale. La probabilità di mercato è normalizzata sul margine bookmaker quando sono disponibili tutti gli esiti dello stesso mercato. L’EV usa la migliore quota disponibile e non è una garanzia né una previsione di profitto. I risultati con campione inferiore a 8 sono esplorativi. Non vengono considerati correlazioni, limiti del bookmaker o variazioni successive della quota.</p></div>';
}
function renderOdds(c){
 const q=state.marketOdds,rows=q?.odds||[];
 const visible=rows.filter(r=>state.oddsMarket==="all"||(state.oddsMarket==="player"?(!!r.player||String(r.scope||"").toLowerCase()==="player"):r.market===state.oddsMarket));
 const oddsLimit=state.oddsLimit||40,shown=visible.slice(0,oddsLimit);
 const content=visible.length?'<div class="fixture-list">'+shown.map(r=>'<article class="fixture" style="display:block"><b>'+esc(r.player?('Giocatore: '+r.player):(r.event||((r.home_team||"")+" – "+(r.away_team||""))))+'</b><small>'+esc(r.competition||r.league||"Competizione")+' · '+esc(r.market||r.market_name||"Mercato")+(r.line!=null?' · Linea '+esc(r.line):'')+' · '+esc(r.commence_time||r.start_time||"Orario N/D")+'</small>'+((r.bookmakers||[]).map(book=>'<div class="actions" style="margin-top:8px;flex-wrap:wrap"><b>'+esc(bk(book.name||book.title||book.key))+'</b>'+Object.entries(book.outcomes||{}).map(([k,v])=>'<span class="tag">'+esc(k)+' '+(Number.isFinite(Number(v))?Number(v).toFixed(2):esc(v))+'</span>').join('')+'<small>'+esc(book.last_update||r.last_update||"Aggiornamento N/D")+'</small></div>').join(''))+'</article>').join('')+'</div>'+(visible.length>shown.length?'<div style="margin:14px 0;text-align:center"><button class="secondary" data-odds-more="1">Mostra altre ('+(visible.length-shown.length)+' rimanenti)</button></div>':''):'<div class="empty">Nessuna quota disponibile per i filtri selezionati. Le quote non vengono simulate.</div>';
 c.innerHTML='<div class="section-head"><div><h2>Quote sportive</h2>'+booksToggle()+'<p>Confronto automatico tra tutti i bookmaker coperti dal feed: viene selezionata la migliore quota reale disponibile, senza preferenze di marchio.</p></div><span class="tag">ODSS API</span></div><div class="panel"><div class="small-note">Aggiornamento automatico attivo: quote precaricate dal server ogni 6 ore. Non servono token o interventi manuali.</div><div class="actions" style="margin-top:10px"><button class="primary" id="refreshOdds" '+(state.oddsLoading?'disabled':'')+'>Aggiorna quote reali</button><select id="oddsMarket"><option value="all">Tutti i mercati</option><option value="1x2">1X2</option><option value="ou">Over / Under</option><option value="btts">Goal / No Goal</option><option value="player">Mercati giocatori</option></select></div><p class="small-note">Fonte: ODSS API · '+(q?rows.length+' righe · '+(q.bookmakerCount||0)+' bookmaker · '+(q.pagesFetched||1)+' pagine · aggiornato '+esc(q.fetchedAt||"N/D"):'nessun feed caricato')+'. Quota residua: '+esc(q?.quotaRemaining??"N/D")+'</p>'+(q?.errors?.length?'<div class="notice warn">'+esc(q.errors.join(" · "))+'</div>':'')+(q?.truncated?'<div class="notice warn">Il fornitore ha restituito una pagina parziale: alcuni mercati potrebbero non essere inclusi.</div>':'')+(q?'<p class="small-note">Player props: '+Number(q.playerOddsCount||0)+' righe. Le quote sono disponibili solo dove il bookmaker le pubblica.</p>':'')+(state.oddsError?'<div class="notice warn">'+esc(state.oddsError)+'</div>':'')+content+'<p class="small-note">Le quote possono cambiare o essere sospese. Le quote mostrate provengono dal feed reale; se un prezzo manca, non viene inventato.</p></div>';
 const market=c.querySelector("#oddsMarket");if(market){market.value=state.oddsMarket||"all";market.addEventListener("change",()=>{state.oddsMarket=market.value;state.oddsLimit=40;render()})}
}
async function loadOdds(){
 state.oddsLoading=true;state.oddsError=null;render();
 try{const data=await fetchOddsPages("match",8);state.marketOdds=data;state.marketOddsContent="match";state.marketOddsFetchedAt=Date.now()}
 catch(error){state.marketOdds=null;state.marketOddsFetchedAt=Date.now()-21000000+300000;state.oddsError=error.message||"Errore di collegamento."}
 finally{state.oddsLoading=false;loadOddsBackup();if(["odds","analysis","auto","valuescanner","oddsoutliers","builder"].includes(state.page))render()}
}
function renderGuide(c){c.innerHTML='<div class="section-head"><div><h2>Guida del giocatore</h2><p>Come leggere correttamente dati, percentuali e proposte WINPULSE.</p></div></div><div class="panel"><h3>1. Probabilità e quote non sono la stessa cosa</h3><p>La probabilità è una stima statistica dell’esito; la quota è il prezzo offerto dal bookmaker. WINPULSE non deve mai inventare quote.</p><h3>2. Medie casa e trasferta</h3><p>Le medie casalinghe si confrontano con le prestazioni in casa; quelle in trasferta con le prestazioni fuori casa. Il campione e la data della fonte vanno sempre mostrati.</p><h3>3. Primo tempo</h3><p>Si usano esclusivamente i risultati e le statistiche del primo tempo. Se la fonte non pubblica il dato, appare N/D.</p><h3>4. Multiple e correlazioni</h3><p>Le probabilità dei singoli eventi non si moltiplicano automaticamente quando gli eventi sono correlati, soprattutto se appartengono alla stessa partita. Senza un modello di correlazione validato, la probabilità complessiva è indicata come non disponibile.</p><h3>5. Primo tempo</h3><p>Quando il campione è sufficiente, il modello stima 1X2 primo tempo, doppia chance, Over/Under e Goal/No Goal usando i risultati HT, separati dal risultato finale.</p><h3>6. Corner, tiri, falli e cartellini</h3><p>Questi mercati usano frequenze storiche smussate sui dati evento disponibili, non il modello Poisson dei gol. Il campione è indicato accanto alla stima; se i dati sono insufficienti il mercato non viene proposto.</p><h3>7. Aggiornamento delle fonti</h3><p>La data di pubblicazione degli archivi 11footy è mostrata nella panoramica. Un aggiornamento automatico controlla le nuove release, ma non può rendere recente un archivio se il fornitore non pubblica dati nuovi.</p><h3>8. Valutazione delle proposte</h3><p>Una percentuale elevata non garantisce una vincita. Controlla campione, aggiornamento, mercato e qualità della fonte. Non esiste una combinazione sicura.</p></div>'}
function dataCoverage(sample,sources,fresh=true){
 const n=Math.max(0,Number(sample)||0),b=Math.max(0,Number(sources)||0);
 const raw=Math.min(60,n*6)+Math.min(40,b*8);
 const score=Math.max(0,Math.min(100,raw-(fresh?0:25)));
 const level=score>=75?"Alta":score>=45?"Media":"Bassa";
 return {score,level,sample:n,sources:b,fresh:!!fresh};
}
function playerMetricForProp(row){
 const label=(String(row.market||"")+" "+String(row.label||"")+" "+String(row.description||"")).toLowerCase();
 if(/shots?[_ -]?on[_ -]?target|tiri? in porta/.test(label))return "Tiri in porta";
 if(/shots?|tiri totali|player_shots/.test(label))return "Tiri";
 if(/goal|scorer|to score|marcatore|segnare/.test(label))return "Gol";
 if(/assist/.test(label))return "Assist";
 if(/card|booking|yellow|ammon/.test(label))return "Ammonizioni";
 if(/foul|falli/.test(label))return "Falli commessi";
 return null;
}
// Probabilità di una giocata giocatore dalle sue statistiche: metà forma recente (ultime 10), metà stagione
// (media ogni 90 minuti × minuti che gioca di solito, distribuzione di Poisson). Ammonizioni dai cartellini stagionali.
// Probabilità di una giocata giocatore dalle sue statistiche stagionali. PitchAPI registra tiri, gol ecc. solo nelle
// partite in cui il valore non è zero: per questo la media si calcola sul TOTALE diviso TUTTI i minuti giocati,
// poi si riporta ai minuti che gioca di solito e si usa la distribuzione di Poisson. Ammonizioni dai cartellini.
function playerPropProb(player,metric,side,line){
 const pois=(l,k)=>{let t=Math.exp(-l),c=0;for(let i=0;i<=k;i++){c+=t;t*=l/(i+1)}return c};
 const ln=Number.isFinite(Number(line))?Number(line):0.5;
 const apps=Number(player.presenze)||0,mins=Number(player.minuti)||0,usual=Math.min(90,Number(player.minutiMedia)||0);
 if(apps<5||mins<300||usual<30)return null;
 let lambda=null;
 if(metric==="Ammonizioni"){const c=player.cartellini;if(!c)return null;lambda=((c.gialli||0)+(c.rossi||0))/apps}
 else{const st=player.stagione?.[metric];lambda=(Number(st?.totale)||0)/mins*usual}
 // prudenza: con poche presenze la stima si avvicina a quella di un giocatore medio dello stesso dato
 const over=side==="over"||side==="yes";
 const p=100*(over?1-pois(lambda,Math.floor(ln)):pois(lambda,Math.ceil(ln)-1));
 return {prob:Math.max(1,Math.min(97,p)),sample:apps,lambda};
}
async function runPlayerMarketAnalysis(selectedCompetitions,box){
 box.innerHTML='<div class="empty">Incrocio statistiche individuali, calendario futuro e quote giocatore…</div>';
 const index=await loadPlayerIndex();
 const backupPlayers=await fetch("./data/odds-backup-oddspapi-player.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>d?.odds||[]).catch(()=>[]);
 const odds=[...(state.marketOdds?.content==="player"?state.marketOdds.odds||[]:[]),...backupPlayers];
 const selectedPlayerMarket=$("#playerPropsMarket")?.value||$("#autoPlayerMarket")?.value||"all";
 const playerOdds=odds.filter(row=>(row.player||String(row.scope||"").toLowerCase()==="player")&&(selectedPlayerMarket==="all"||playerMetricForProp(row)===({"goals":"Gol","shots":"Tiri","shots_on_target":"Tiri in porta","assists":"Assist","cards":"Ammonizioni","fouls":"Falli commessi"})[selectedPlayerMarket]||(selectedPlayerMarket==="shots"&&playerMetricForProp(row)==="Tiri in porta")));
 if(!playerOdds.length){
  box.innerHTML='<div class="notice warn">Il feed quote ha restituito solo mercati partita o nessun mercato giocatore. Controlla che la chiave odss-api consenta content=player e che gli bookmaker stiano quotando i player props per le competizioni selezionate.</div><p class="small-note">Le statistiche Champions League sono presenti nell’archivio; senza una quota giocatore reale non viene creata una selezione fittizia.</p>';
  state.playerPropsRenderedHTML=box.innerHTML;
  return;
 }
 const upcoming=(await getAllUpcomingForAuto(selectedCompetitions)).filter(r=>selectedCompetitions.includes(r._competition)&&isFutureFixture(r));
 const feeds={};
 for(const competition of selectedCompetitions){
  const meta=index.competitions?.[competition];if(!meta?.available||!meta.file)continue;
  const feed=await fetch('./data/players/'+encodeURIComponent(meta.file),{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('Archivio '+competition+' non disponibile');return r.json()});
  feeds[competition]=feed;
 }
 const candidates=[];
 for(const row of playerOdds){
  const fixture=upcoming.find(f=>normTeamName(f.home)===normTeamName(row.home_team)&&normTeamName(f.away)===normTeamName(row.away_team));
  if(!fixture)continue;
  const feed=feeds[fixture._competition];if(!feed)continue;
  const metric=playerMetricForProp(row);if(!metric)continue;
  const namedPlayers=(feed.players||[]).filter(p=>normTeamName(p.nome)===normTeamName(row.player));
  const player=namedPlayers.find(p=>[row.home_team,row.away_team].some(team=>normTeamName(p.squadra)===normTeamName(team)))||(namedPlayers.length===1?namedPlayers[0]:null);
  if(!player)continue;
  const stat=player.ultime10?.[metric]||player.ultime5?.[metric]||{media:null};
  if((player.presenze||0)<3)continue;
  const marketText=String(row.market||'').replace(/^other:/i,'').replace(/[_-]+/g,' ');
  const line=Number(row.line);
  const props=(Array.isArray(row.bookmakers)?row.bookmakers:Object.values(row.bookmakers||{})).flatMap(book=>{
   if(book.is_exchange===true)return [];
   return Object.entries(book.outcomes||{}).flatMap(([outcome,rawOdd])=>{
    const odd=Number(rawOdd),key=String(outcome).toUpperCase();
    if(!(odd>1.01)||!Number.isFinite(odd))return [];
    let side=null,rule='',ln=line;
    if((key==='OVER'||key.startsWith('OVER '))&&Number.isFinite(line)){side='over';rule='Over '+line}
    else if((key==='UNDER'||key.startsWith('UNDER '))&&Number.isFinite(line)){side='under';rule='Under '+line}
    else if((key==='YES'||key==='NO')&&(metric==='Gol'||metric==='Assist')){side=key==='YES'?'yes':'no';ln=0.5;rule=metric==='Gol'?(key==='YES'?'Segna':'Non segna'):(key==='YES'?'Fa assist':'Nessun assist')}
    else return [];
    const est=playerPropProb(player,metric,side,ln);if(!est)return [];
    const hitRate=est.prob,sample=est.sample;
    return [{fixture,player,metric,market:marketText,selection:rule,prob:hitRate,odd,bookmaker:book.name||book.title||book.key||'Bookmaker',updated:book.last_update||null,sample,average:stat.media,playerName:row.player,rawMarket:row.market}];
   });
  });
  if(props.length){
   const grouped=new Map();
   for(const prop of props){const key=prop.selection;if(!grouped.has(key))grouped.set(key,[]);grouped.get(key).push(prop)}
   for(const [selection,items] of grouped){
    const average=items.reduce((sum,p)=>sum+p.odd,0)/items.length;
    const updated=items.map(p=>p.updated).filter(Boolean).sort().at(-1)||null;
    const feedFresh=index.fresh!==false&&(!Number.isFinite(Number(index.ageDays))||Number(index.ageDays)<=8);const coverage=dataCoverage(items[0].sample||0,items.length,feedFresh);
    candidates.push({...items[0],selection,odd:average,averageOdd:average,minOdd:Math.min(...items.map(p=>p.odd)),maxOdd:Math.max(...items.map(p=>p.odd)),bookmakerCount:items.length,coverage,bookmaker:"Media mercato ("+items.length+" fonti)",updated});
   }
  }
 }
 const dedup=new Map();
 for(const p of candidates){const key=[p.fixture._competition,p.fixture.home,p.fixture.away,p.playerName,p.rawMarket,p.selection].join('|');const old=dedup.get(key);if(!old||p.bookmakerCount>old.bookmakerCount)dedup.set(key,p)}
 state.playerAutoCandidates=[...dedup.values()].sort((a,b)=>b.prob-a.prob||b.odd-a.odd).slice(0,40);
 const stale=index.fresh===false||Number(index.ageDays)>8;
 const warning=stale?'<div class="notice warn">Statistiche storiche: release '+esc(index.release||'N/D')+' · pubblicata '+esc(index.publishedAt||'N/D')+' · '+(Number.isFinite(Number(index.ageDays))?Number(index.ageDays).toFixed(1)+' giorni':'età N/D')+'. Le frequenze recenti non sono probabilità calibrate.</div>':'';
 const html=state.playerAutoCandidates.map((p,i)=>'<div class="fixture auto-pick"><div class="auto-pick-main"><b>'+esc(p.playerName)+' · '+esc(p.fixture.home)+' – '+esc(p.fixture.away)+'</b><small>'+esc(p.fixture._competition)+' · '+esc(p.metric)+' · media ultime presenze '+(Number(p.average)||0).toFixed(2)+'</small><strong class="auto-market">'+esc(p.market)+' · '+esc(p.selection)+'</strong><small>Frequenza smussata ultime '+p.sample+' presenze · '+p.prob.toFixed(1)+'% · non calibrata</small><small>Copertura dati: '+p.coverage.level+' · '+p.coverage.score+'/100'+(p.coverage.fresh?'':' · archivio datato')+'</small></div><div class="auto-pick-prob"><b class="auto-odd">'+p.odd.toFixed(2)+'</b><small>Migliore quota · '+esc(bk(p.bookmaker||'Bookmaker N/D'))+' · '+Number(p.bookmakerCount||0)+' offerte</small><small>Intervallo '+(Number(p.minOdd)||p.odd).toFixed(2)+'–'+(Number(p.maxOdd)||p.odd).toFixed(2)+'</small><small>Agg. '+esc(p.updated||'N/D')+'</small></div><button class="secondary player-prop-add" data-player-add="'+i+'">Aggiungi</button></div>').join('');
 const totalPlayerQuotes=playerOdds.length;
 box.innerHTML='<div class="section-head"><div><h2>Proposte IA · mercati giocatori</h2><p>'+state.playerAutoCandidates.length+' proposte con statistiche abbinate a quote medie di mercato · '+totalPlayerQuotes+' righe player props nel feed.</p></div></div>'+warning+(html?'<div class="fixture-list">'+html+'</div>':'<div class="empty">Nessuna proposta abbinabile: servono nome giocatore e squadra corrispondenti, una statistica recente con almeno 3 osservazioni e un prezzo disponibile nel feed quote. Non vengono creati prezzi o giocatori ipotetici.</div>')+'<p class="small-note">La copertura dati considera numero di presenze osservate, fonti quota e aggiornamento dell’archivio (penalizzato se più vecchio di 8 giorni). Non è una probabilità di vincita né una valutazione della qualità del pronostico. Le frequenze recenti non sono probabilità predittive validate; verifica convocazione, titolarità e prezzo.</p>';
 state.playerPropsRenderedHTML=box.innerHTML;
}
const upcomingMemo=new Map();
function getAllUpcomingForAuto(competitions=Object.keys(COMPS),onProgress=()=>{},horizon=7){
 const key=competitions.slice().sort().join("|")+"#"+horizon,hit=upcomingMemo.get(key);
 if(hit&&Date.now()-hit.at<10*60000)return hit.p;
 // Se un elenco più ampio è già pronto o in corso, si filtra quello invece di riscaricare.
 for(const [k,v] of upcomingMemo){if(Date.now()-v.at<10*60000&&k.endsWith("#"+horizon)){const names=new Set(k.split("#")[0].split("|"));if(competitions.every(c=>names.has(c)))return v.p.then(rows=>rows.filter(r=>competitions.includes(r._competition)))}}
 const p=getAllUpcomingFresh(competitions,onProgress,horizon);
 upcomingMemo.set(key,{at:Date.now(),p});p.catch(()=>upcomingMemo.delete(key));
 return p;
}
async function getAllUpcomingFresh(competitions,onProgress,horizon){
 const selected=competitions.map(name=>({name,slug:COMPS[name]})).filter(x=>x.slug);
 if(!selected.length)return [];
 if(typeof Worker==="undefined")throw Error("Questo browser non supporta il motore isolato WINPULSE. Apri il sito con Chrome aggiornato.");
 const worker=new Worker("./generator-worker.js?v=cfb652a9");
 return await new Promise((resolve,reject)=>{
  let settled=false;
  const finish=(error,value)=>{
   if(settled)return;settled=true;clearTimeout(watchdog);worker.terminate();
   if(error)reject(error);else resolve(value);
  };
  const watchdog=setTimeout(()=>finish(Error("Il motore calendari non ha risposto entro 8 minuti. Nessun'altra sezione del sito è stata bloccata.")),8*60*1000);
  worker.onmessage=event=>{
   const msg=event.data||{};
   if(msg.type==="progress"){
    try{onProgress(msg.done,msg.total,{phase:"worker",current:msg.current,status:msg.status,fixtures:msg.fixtures,attempt:msg.attempt})}catch(error){console.warn(error)}
    return;
   }
   if(msg.type==="done"){
    state.autoCalendarReport=msg.report||{};
    state.autoCalendarFailures=msg.failed||[];
    state.autoCalendarEmpty=msg.empty||[];
    try{onProgress(msg.completed,msg.total,{finished:true,phase:"finished",failed:msg.failed||[],empty:msg.empty||[],report:msg.report||{}})}catch(error){console.warn(error)}
    const rows=(msg.fixtures||[]).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
    finish(null,rows);
   }
   if(msg.type==="error")finish(Error(msg.message||"Errore del motore calendari."));
  };
  worker.onerror=event=>finish(Error("Errore nel motore isolato: "+(event.message||"worker non disponibile")));
  worker.postMessage({type:"start",competitions:selected,horizon});
 });
}
async function fetchOddsPages(content="match",maxPages=40,league="",targetEvents=30){
 const all=[],seen=new Set(),books=new Set();let after="",last=null,pages=0;
 while(pages<maxPages){
  const query=new URLSearchParams({content});if(league)query.set("league",league);if(after)query.set("after",after);
  const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),25000);let response;
  try{response=await fetch("./api/odds?"+query.toString(),{credentials:"same-origin",cache:"no-store",signal:controller.signal})}
  catch(error){if(error.name==="AbortError")throw Error("Il feed quote non risponde entro 25 secondi. Riprova tra poco.");throw error}
  finally{clearTimeout(timeout)}
  const page=await response.json().catch(()=>({}));if(!response.ok)throw Error(page.error||"Feed quote non disponibile (HTTP "+response.status+").");
  if(page.mock)throw Error("Il fornitore ha restituito dati dimostrativi, non quote reali.");
  if(!Array.isArray(page.odds))throw Error("Formato del feed quote non valido.");
  // Il server raggruppa i bookmaker con quote identiche (campo "b"): qui si ricompone l'elenco completo.
  for(const row of page.odds)if(Array.isArray(row.b)&&!row.bookmakers){row.bookmakers=row.b.flatMap(([keys,outcomes])=>keys.map(k=>{const i=k.indexOf("=");return i>0?{key:k.slice(0,i),name:k.slice(i+1),outcomes}:{key:k,name:k,outcomes}}));delete row.b}
  for(const row of page.odds){const key=[row.event_id||row.event,row.market,row.line??"",row.period||"",row.scope||"",row.player||""].join("|");if(!seen.has(key)){seen.add(key);all.push(row)}for(const b of row.bookmakers||[])if(b.key)books.add(b.key)}
  pages++;last=page;after=page.next_after||"";const eventCount=new Set(all.map(row=>row.event_id||row.event).filter(Boolean)).size;const coverageTarget=Math.max(150,(Number(targetEvents)||30)*10);if(!after||eventCount>=coverageTarget)break;
 }
 if(!last||!all.length)throw Error("Il feed non contiene quote reali disponibili per il periodo richiesto.");
 return {...last,odds:all,returned:all.length,recordsFetched:all.length,pagesFetched:pages,bookmakerCount:books.size,bookmakers:[...books],truncated:!!after,clientPagination:true};
}
function mergeOddsResponses(responses){
 const rows=new Map(),books=new Set();let pagesFetched=0,truncated=false;
 for(const response of responses.filter(Boolean)){pagesFetched+=Number(response.pagesFetched||0);truncated=truncated||!!response.truncated;for(const row of response.odds||[]){const key=[row.event_id||row.event,row.market||row.market_key,row.line??"",row.period||row.time_period||"",row.scope||"",row.player||""].join("|");if(!rows.has(key))rows.set(key,{...row,bookmakers:[...(row.bookmakers||[])]});else{const target=rows.get(key),known=new Set(target.bookmakers.map(b=>b.key||b.name||b.title));for(const book of row.bookmakers||[]){const bookKey=book.key||book.name||book.title;if(!known.has(bookKey)){target.bookmakers.push(book);known.add(bookKey)}}}for(const book of row.bookmakers||[])if(book.key)books.add(book.key)}}
 const odds=[...rows.values()];return {...(responses.find(Boolean)||{}),odds,returned:odds.length,recordsFetched:odds.length,pagesFetched,bookmakerCount:books.size,bookmakers:[...books],truncated};
}
function generatorOddsCoverageTarget(requestedEvents,selectedCount){
 // The feed is global and cursor-ordered, not ordered by the user's selected leagues.
 // Always scan at least 3,000 distinct fixtures so a single selected league is not
 // starved by unrelated competitions appearing earlier in the feed.
 const requested=Math.max(1,Math.min(30,Number(requestedEvents)||10));
 const selected=Math.max(1,Math.min(10,Number(selectedCount)||1));
 return Math.max(300,Math.min(3000,requested*selected));
}
async function refreshOddsForGenerator(selectedCompetitions,force=false,content="match"){
 const names=[...new Set((selectedCompetitions||[]).filter(name=>COMPS[name]))],selectionKey=names.length===Object.keys(COMPS).length?"__all__":names.slice().sort().join("|");
 if(!names.length)throw Error("Seleziona almeno una competizione.");
 if(!force&&state.marketOdds&&state.marketOddsContent===content&&state.marketOddsFetchedFor===selectionKey&&Date.now()-state.marketOddsFetchedAt<21000000)return state.marketOdds;
 // Il filtro league del provider non corrisponde in modo affidabile ai nomi
 // visualizzati da WINPULSE. Scarichiamo il feed globale e abbiniamo le quote
 // alle partite selezionate usando squadre e data in quoteRowsForMatch().
 // La selezione delle competizioni resta applicata al calendario in runAuto().
 const requestedEvents=Number($("#autoMax")?.value||30);
 const targetEvents=generatorOddsCoverageTarget(requestedEvents,names.length);
 const data=await fetchOddsPages(content,40,"",targetEvents);
 data.selectedCompetitions=names;data.selectionAppliedClientSide=true;
 state.marketOdds=data;state.marketOddsContent=content;state.marketOddsFetchedFor=selectionKey;state.marketOddsFetchedAt=Date.now();return data;
}
async function runAuto(){
 const category=$("#autoCategory").value,max=Number($("#autoMax").value),horizon=7,selectedDates=new Set([...document.querySelectorAll("[data-auto-date]:checked")].map(x=>x.dataset.autoDate)),stake=Number($("#autoStake").value),target=Number($("#autoTarget").value),box=$("#autoResults"),risk=$("#autoRisk")?.value||"balanced",strategy=$("#autoStrategy")?.value||"prob",minProb=risk==="conservative"?65:risk==="exploratory"?40:52;
 const selectedCompetitions=[...document.querySelectorAll("[data-auto-comp]:checked")].map(x=>x.dataset.autoComp);
 if(!selectedDates.size){box.innerHTML='<div class="empty">Seleziona almeno un giorno da analizzare.</div>';return}
 if(!selectedCompetitions.length){box.innerHTML='<div class="empty">Seleziona almeno un campionato o una coppa da analizzare.</div>';return}
 const button=$("#runAuto"),savedResults=state.results;button.disabled=true;button.textContent="Analisi partite e confronto quote…";
 if(category==="players"){try{box.innerHTML='<div class="empty">Caricamento quote e statistiche giocatori delle competizioni selezionate…</div>';await refreshOddsForGenerator(selectedCompetitions,false,"player");await runPlayerMarketAnalysis(selectedCompetitions,box)}catch(error){box.innerHTML='<div class="notice warn">Proposte giocatori non disponibili: '+esc(error.message)+'.</div>'}finally{button.disabled=false;button.textContent="Analizza e genera proposta"}return}
 try{
  box.innerHTML='<div class="empty">1/3 · Collegamento automatico al feed quote…</div>';
  let quoteRefreshMessage="";
  let feedError="";
  try{const feed=await refreshOddsForGenerator(selectedCompetitions);quoteRefreshMessage="Fonte: aggregatore multi-bookmaker · migliore quota disponibile selezionata automaticamente.";const feedStatus=$("#autoFeedStatus"),feedDetail=$("#autoFeedDetail");if(feedStatus)feedStatus.textContent="Connesso";if(feedDetail)feedDetail.textContent=feed.odds.length+" prezzi · "+(feed.bookmakerCount||0)+" bookmaker"+(feed.truncated?" · feed parziale":"");}
  catch(error){feedError=error.message||"Feed quote non disponibile";state.marketOdds={odds:[],bookmakerCount:0};state.marketOddsContent="match";quoteRefreshMessage="Feed quote non disponibile: "+feedError+". I calendari verranno comunque letti e le competizioni senza prezzi reali saranno saltate.";}
  box.innerHTML='<div class="empty">2/3 · Lettura calendario delle competizioni selezionate…</div>';
  const autoBacktests=[],today=new Date(romeToday()+"T00:00:00Z"),calendarRows=(await getAllUpcomingForAuto(selectedCompetitions,(done,total,meta={})=>{const label=meta.finished?"Calendari completati: "+done+"/"+total+(meta.failed?.length?" · da riprovare/esclusi: "+meta.failed.length:"")+(meta.empty?.length?" · senza calendario: "+meta.empty.length:""): "Lettura isolata: "+done+"/"+total+" · "+(meta.current||"campionato in corso")+(meta.status==="failed"?" · verrà saltato":meta.status==="empty"?" · nessuna partita futura":"");box.innerHTML='<div class="empty">2/3 · '+label+'…</div>'},horizon)).filter(x=>{const d=new Date(dateKey(x.date)+"T00:00:00Z");const delta=(d-today)/86400000;return selectedCompetitions.includes(x._competition)&&delta>=0&&delta<=6&&selectedDates.has(dateKey(x.date))&&isFutureFixture(x)}),rows=calendarRows.filter(r=>quoteRowsForMatch(r).length>0),eligibleCompetitions=[...new Set(rows.map(r=>r._competition))],quoteExcluded=selectedCompetitions.filter(name=>!eligibleCompetitions.includes(name)),optionsByMatch=[],fallbackOptionsByMatch=[],crazyByMatch=[];
  if(!rows.length){
   state.results=savedResults;
   const failures=state.autoCalendarFailures||[],empty=state.autoCalendarEmpty||[];
   box.innerHTML='<div class="section-head"><div><h2>Analisi completata · nessuna quota abbinata</h2><p>'+calendarRows.length+' partite future lette · '+selectedCompetitions.length+' competizioni controllate.</p></div></div>'+
    (feedError?'<div class="notice warn">Feed quote non disponibile: '+esc(feedError)+'.</div>':'')+
    '<div class="notice">Nessuna partita ha una quota reale abbinata nel periodo selezionato. Le competizioni sono state saltate senza interrompere la lettura.</div>'+
    (quoteExcluded.length?'<p class="small-note">Senza quote abbinate: '+esc(quoteExcluded.join(" · "))+'.</p>':'')+
    (empty.length?'<p class="small-note">Senza calendario pubblicato: '+esc(empty.join(" · "))+'.</p>':'')+
    (failures.length?'<div class="notice warn">Calendario non raggiungibile dopo i tentativi: '+esc(failures.join(" · "))+'.</div>':'')+
    '<p class="small-note">Nessuna quota o partita è stata inventata. Riprova quando il feed bookmaker pubblica prezzi utilizzabili.</p>';
   return;
  }
  for(let competitionIndex=0;competitionIndex<eligibleCompetitions.length;competitionIndex++){
   const competition=eligibleCompetitions[competitionIndex];
   box.innerHTML='<div class="empty">3/3 · Calcolo modelli: '+(competitionIndex+1)+'/'+eligibleCompetitions.length+' · '+esc(competition)+'…</div>';
   const slug=COMPS[competition];
   const results=await (async()=>{const key=competition+":results";if(state.cache[key])return state.cache[key];const controller=new AbortController();let timer;try{const response=await Promise.race([fetch(`${ROOT}/${slug}/results_2627.csv`,{cache:"no-cache",signal:controller.signal}),new Promise((_,reject)=>{timer=setTimeout(()=>{controller.abort();reject(Error("timeout risultati"))},9000)})]);if(!response.ok)return [];const data=csv(await response.text());state.cache[key]=data;return data}finally{clearTimeout(timer)}})().catch(()=>[]);
   state.results=results.filter(played);
   autoBacktests.push({competition,result:modelBacktest(state.results)});
   for(const r of rows.filter(x=>x._competition===competition)){
    const model=estimate(r.home,r.away);if(!model.ok)continue;
    const allowed=category==="result"?["1","X","2","1X","X2","12"]:category==="goals"?model.markets.filter(x=>/^(?:Over|Under|Goal|No Goal|Multigol|Handicap europeo|Risultato esatto)/.test(x[0])).map(x=>x[0]):category==="firsthalf"?model.markets.filter(x=>x[0].startsWith("1T ")).map(x=>x[0]):category==="corners"?model.markets.filter(x=>x[0].includes("corner")).map(x=>x[0]):category==="shots"?model.markets.filter(x=>x[0].includes("tiri")).map(x=>x[0]):category==="cards"?model.markets.filter(x=>x[0].includes("ammonizioni")).map(x=>x[0]):category==="discipline"?model.markets.filter(x=>x[0].includes("falli")).map(x=>x[0]):null;
    const markets=model.markets.filter(([market])=>!allowed||allowed.includes(market)).sort((a,b)=>b[1]-a[1]);
    const pricedOptions=markets.map(([market,modelProb])=>{
     const price=bestPriceForMarket(r,market);if(!price)return null;
     const sample=model.marketSamples?.[market]??Math.min(...model.sample);
     // Due squadre con almeno 6 gare comparabili; senza un confronto over/under
     // servono almeno 8 gare. I campioni piccoli non generano percentuali pubbliche.
     if(sample<6)return null;
     if(price.marketProbability===null&&sample<8)return null;
     const disagreement=price.marketProbability===null?null:Math.abs(modelProb-price.marketProbability);
     // Se modello e mercato divergono molto, il dato è sospetto: non trasformarlo in un pronostico.
     if(disagreement!==null&&disagreement>20)return null;
     const prob=price.marketProbability===null?modelProb:(modelProb*.4+price.marketProbability*.6);
     const coverage=dataCoverage(sample,price.bookmakerCount),edge=(prob/100)*price.odd-1;
     return {r,market,prob,modelProb,marketProb:price.marketProbability,disagreement,sample,coverage,odd:price.odd,edge,bookmaker:price.bookmaker,bookmakerCount:price.bookmakerCount,minOdd:price.minOdd,maxOdd:price.maxOdd,quoteUpdated:price.updated};
    }).filter(Boolean);
    const rankOptions=list=>list.sort((a,b)=>strategy==="coverage"?(b.coverage.score-a.coverage.score||b.prob-a.prob):strategy==="value"?(b.edge-a.edge||b.prob-a.prob):(b.prob-a.prob)).slice(0,8);
    const eventOptions=rankOptions(pricedOptions.filter(x=>x.prob>=minProb));
    const fallbackOptions=rankOptions([...pricedOptions]);
    const crazyOptions=pricedOptions.filter(x=>x.odd>=2.5&&x.odd<=8&&x.prob>=18&&x.prob<=42&&x.sample>=10&&x.coverage.score>=60&&x.marketProb!==null&&x.disagreement!==null&&x.disagreement<=10&&x.edge>=0.02).sort((a,b)=>b.edge-a.edge||b.coverage.score-a.coverage.score||b.prob-a.prob).slice(0,2);
    if(eventOptions.length)optionsByMatch.push(eventOptions);if(fallbackOptions.length)fallbackOptionsByMatch.push(fallbackOptions);
    if(crazyOptions.length)crazyByMatch.push(...crazyOptions);
   }
  }
  state.results=savedResults;
  if(!optionsByMatch.length&&!fallbackOptionsByMatch.length){
   const failures=state.autoCalendarFailures||[],empty=state.autoCalendarEmpty||[];
   box.innerHTML='<div class="section-head"><div><h2>Calendari letti · nessuna proposta verificabile</h2><p>'+calendarRows.length+' partite future lette · '+eligibleCompetitions.length+' competizioni con almeno una quota abbinata.</p></div></div>'+
    '<div class="notice">Le quote sono state trovate, ma nessun mercato ha superato i controlli statistici e di disponibilità. WINPULSE passa oltre senza inventare selezioni.</div>'+
    (quoteExcluded.length?'<p class="small-note">Senza quote abbinate: '+esc(quoteExcluded.join(" · "))+'.</p>':'')+
    (empty.length?'<p class="small-note">Senza calendario pubblicato: '+esc(empty.join(" · "))+'.</p>':'')+
    (failures.length?'<div class="notice warn">Calendario non raggiungibile dopo i tentativi: '+esc(failures.join(" · "))+'.</div>':'');
   return;
  }
  const needed=stake>0&&target>0?target/stake:null;
  if(!needed||needed<=1)throw Error("Inserisci una puntata e un ritorno lordo superiore alla puntata.");
  if(target>50000)throw Error("Il ritorno massimo simulabile è 50.000 €. Riduci la vincita desiderata.");
  // Non abbassare mai la soglia del profilo scelto per riempire la schedina.
  const relaxedProfile=false;
  // Dynamic selection: at most one market per match, fixed event count, target total odds.
  const effectiveMax=Math.min(max,optionsByMatch.length);
  if(!effectiveMax)throw Error('Nessuna partita della competizione selezionata ha quote reali abbinate.');
  let states=[{count:0,logOdds:0,score:1,picks:[]}];
  for(const eventOptions of optionsByMatch){
   const next=states.slice();
   for(const stateItem of states){
    if(stateItem.count>=effectiveMax)continue;
    for(const option of eventOptions){
     const logOdds=stateItem.logOdds+Math.log(option.odd);
     if(logOdds>Math.log(needed)+Math.log(2.5))continue;
     const rank=strategy==="coverage"?(option.coverage.score/100):strategy==="value"?Math.max(.01,Math.min(1.5,1+option.edge)):(option.prob/100);
     next.push({count:stateItem.count+1,logOdds,score:stateItem.score*rank,picks:[...stateItem.picks,option]});
    }
   }
   const best=new Map();
   for(const item of next){
    const key=item.count+":"+Math.round(item.logOdds*100);
    const old=best.get(key);
    if(!old||item.score>old.score)best.set(key,item);
   }
   states=[...best.values()].sort((a,b)=>{
    const da=Math.abs(a.logOdds-Math.log(needed)),db=Math.abs(b.logOdds-Math.log(needed));
    return da-db||b.score-a.score;
   }).slice(0,12000);
  }
  const exact=states.filter(x=>x.count===effectiveMax);
  if(!exact.length)throw Error("Le quote reali trovate non permettono di raggiungere l’obiettivo con "+effectiveMax+" eventi. Modifica il numero di eventi o la quota obiettivo.");
  exact.sort((a,b)=>{
   const da=Math.abs(a.logOdds-Math.log(needed)),db=Math.abs(b.logOdds-Math.log(needed));
   const withinA=da<=Math.log(1.10),withinB=db<=Math.log(1.10);
   // Dentro il margine ±10% vince la combinazione più probabile, non quella con la quota più precisa.
   if(withinA&&withinB)return b.score-a.score;
   return (withinB?1:0)-(withinA?1:0)||da-db||b.score-a.score;
  });
  const selected=exact[0].picks.filter(x=>isFutureFixture(x.r));if(selected.length!==effectiveMax)throw Error("Una o più partite hanno raggiunto l'orario d'inizio durante l'analisi. Rigenera la proposta.");const combinedOdds=selected.reduce((v,x)=>v*x.odd,1),grossReturn=stake*combinedOdds;
  // Il ritorno richiesto è un vincolo, non un semplice ordinamento: mai mostrare
  // come "schedina completa" una combinazione lontana dall'obiettivo.
  const targetDeviation=Math.abs(Math.log(combinedOdds/needed));
  const calendarWarning=(quoteExcluded.length?'<div class="notice">Escluse perché senza partite con quote abbinate: '+esc(quoteExcluded.join(' · '))+'.</div>':'')+(state.autoCalendarFailures?.length?'<div class="notice warn">Calendario non raggiungibile: '+esc(state.autoCalendarFailures.join(" · "))+'. Le altre competizioni sono state analizzate.</div>':'')+(state.autoCalendarEmpty?.length?'<div class="notice">Nessun calendario pubblicato nei prossimi giorni per: '+esc(state.autoCalendarEmpty.join(" · "))+'.</div>':'');
  if(!Number.isFinite(combinedOdds)||combinedOdds<=1||targetDeviation>Math.log(1.10)){
   state.autoCandidates=[];state.autoCrazyCandidates=[];state.autoSavedId=null;
   const gapPct=((combinedOdds/needed)-1)*100;
   const gapText=(gapPct<0?"sotto":"sopra")+" l'obiettivo del "+Math.abs(gapPct).toFixed(1)+"%";
   box.innerHTML=calendarWarning+
    '<div class="section-head"><div><h2>Obiettivo non raggiunto · schedina non generata</h2><p>WINPULSE non presenta una combinazione incompleta come se rispettasse la richiesta.</p></div></div>'+
    '<div class="panel"><div class="grid"><div class="card"><div class="metric-label">QUOTA OBIETTIVO</div><div class="metric-value">'+needed.toFixed(2)+'</div><div class="metric-foot">Ritorno richiesto €'+target.toFixed(2)+' su €'+stake.toFixed(2)+'</div></div><div class="card"><div class="metric-label">MIGLIORE COMBINAZIONE INDIVIDUATA</div><div class="metric-value">'+combinedOdds.toFixed(2)+'</div><div class="metric-foot">Ritorno indicativo €'+grossReturn.toFixed(2)+'</div></div></div>'+
    '<div class="notice warn">La combinazione individuata è '+gapText+'. Sono disponibili '+optionsByMatch.length+' eventi con quote abbinate; ne erano richiesti '+max+'. La combinazione selezionata resta fuori dal margine del 10%, quindi non viene salvata né proposta come schedina completa.</div>'+
    '<p class="small-note">WINPULSE ha utilizzato solo quote reali abbinate. Per rispettare l’obiettivo servono altri eventi con quote e dati statistici verificabili, oppure un orizzonte/numero massimo di eventi più ampio.</p></div>';
   return;
  }
  state.autoCandidates=selected;state.autoCrazyCandidates=[...new Map(crazyByMatch.filter(x=>isFutureFixture(x.r)).sort((a,b)=>b.edge-a.edge||b.coverage.score-a.coverage.score).map(x=>[dateKey(x.r.date)+"|"+x.r.home+"|"+x.r.away,x])).values()].slice(0,5);state.autoSavedId=null;
  box.innerHTML=calendarWarning+(relaxedProfile?'<div class="notice warn">Per raggiungere il numero di eventi richiesto, WINPULSE ha ampliato la selezione oltre la soglia del profilo '+minProb+'%: le probabilità indicate restano stime e le selezioni aggiuntive hanno priorità inferiore.</div>':'')+(effectiveMax<max?'<div class="notice">Richiesti '+max+' eventi: con le quote reali disponibili nella selezione attuale ne propongo '+effectiveMax+'. Nessuna partita o quota viene inventata.</div>':'')+'<div class="section-head"><div><h2>Schedina automatica completa</h2><p>'+selected.length+' eventi distinti · '+eligibleCompetitions.length+' competizioni con quote · prossimi '+horizon+' giorni</p></div></div><div class="panel"><div class="grid"><div class="card"><div class="metric-label">QUOTA TOTALE INDICATIVA</div><div class="metric-value">'+combinedOdds.toFixed(2)+'</div><div class="metric-foot">Obiettivo '+needed.toFixed(2)+'</div></div><div class="card"><div class="metric-label">RITORNO LORDO STIMATO</div><div class="metric-value">€'+grossReturn.toFixed(2)+'</div><div class="metric-foot">Su puntata €'+stake.toFixed(2)+'</div></div><div class="card"><div class="metric-label">PROBABILITÀ DI VINCITA</div><div class="metric-value">'+(()=>{const p=selected.reduce((v,x)=>v*Math.max(0,Math.min(1,Number(x.prob)/100)),1)*100;return p>=10?p.toFixed(1)+'%':p>=0.1?p.toFixed(2)+'%':'< 0,1%'})()+'</div><div class="metric-foot">Prodotto delle stime di ogni evento</div></div></div><p>'+quoteRefreshMessage+' La combinazione cerca di avvicinarsi alla quota obiettivo senza inserire prezzi manualmente. Le probabilità sono stime non calibrate: il backtest cronologico per competizione è riportato sotto e non costituisce prova di redditività.</p><button class="primary" id="createFullAutoTicket" type="button">Crea schedina completa con tutti gli eventi</button><button class="secondary" id="saveAutoHistory" type="button">Salva nello storico</button><button class="secondary" id="downloadAutoPdf" type="button">Scarica PDF</button><button class="secondary" id="shareAutoSlip" type="button">Copia link condivisibile</button><span id="autoHistoryNotice" class="small-note" style="margin-left:10px"></span><div class="fixture-list">'+selected.map((x,i)=>'<div class="fixture auto-pick"><div class="auto-pick-main"><b>'+esc(x.r.home)+' – '+esc(x.r.away)+'</b><small>'+esc(x.r._competition)+' · '+fmtDate(x.r.date)+'</small><strong class="auto-market">'+esc(x.market)+'</strong><small>Campione: '+x.sample+' gare comparabili</small><small>Copertura dati: '+x.coverage.level+' · '+x.coverage.score+'/100</small>'+(Number.isFinite(x.modelProb)&&Number.isFinite(x.marketProb)?'<small>Modello '+x.modelProb.toFixed(1)+'% · mercato senza margine '+x.marketProb.toFixed(1)+'%</small>':'<small>Stima statistica · campione minimo verificato</small>')+'</div><div class="auto-pick-prob"><strong>'+x.prob.toFixed(1)+'%</strong><small>Stima combinata modello/mercato · non calibrata</small><b class="auto-odd">'+x.odd.toFixed(2)+'</b><small>Migliore quota · '+esc(bk(x.bookmaker||'Bookmaker N/D'))+' · '+Number(x.bookmakerCount||0)+' offerte</small><small>Intervallo '+(Number(x.minOdd)||x.odd).toFixed(2)+'–'+(Number(x.maxOdd)||x.odd).toFixed(2)+'</small><small>Agg. '+esc(x.quoteUpdated||"N/D")+'</small></div><button class="secondary auto-add" data-index="'+i+'">Aggiungi</button></div>').join("")+'</div><p class="small-note">La quota totale è il prodotto delle quote medie indicative dei singoli eventi. Le percentuali sono stime del modello, non garanzie; la moltiplicazione delle probabilità non è una stima calibrata della probabilità di vincita. Verifica sempre le quote e la disponibilità presso il bookmaker prima di qualsiasi decisione.</p></div>'+(state.autoCrazyCandidates.length?'<div class="section-head" style="margin-top:22px"><div><h2>⚡ Opportunità ad alta quota · alta varianza</h2><p>Solo candidati esplorativi: quota 2.50–8.00, modello e mercato distanti al massimo 10 punti, almeno 10 gare e copertura dati almeno 60/100. Non sono pronostici sicuri né consigli di puntata.</p></div><span class="tag">'+state.autoCrazyCandidates.length+' OPPORTUNITÀ</span></div><div class="panel"><div class="fixture-list">'+state.autoCrazyCandidates.map((x,i)=>'<div class="fixture auto-pick"><div class="auto-pick-main"><b>'+esc(x.r.home)+' – '+esc(x.r.away)+'</b><small>'+esc(x.r._competition)+' · '+fmtDate(x.r.date)+'</small><strong class="auto-market">'+esc(x.market)+'</strong><small>Campione: '+x.sample+' gare · Copertura: '+x.coverage.level+' ('+x.coverage.score+'/100)</small><small>Modello: '+x.modelProb.toFixed(1)+'% · mercato senza margine: '+x.marketProb.toFixed(1)+'%</small><small>Scarto modello/mercato: '+x.disagreement.toFixed(1)+' punti · valore non dimostrato</small></div><div class="auto-pick-prob"><strong>'+x.prob.toFixed(1)+'%</strong><small>Stima esplorativa · non calibrata</small><b class="auto-odd">'+x.odd.toFixed(2)+'</b><small>'+esc(bk(x.bookmaker||"Bookmaker N/D"))+' · '+x.bookmakerCount+' offerte</small><small>Agg. '+esc(x.quoteUpdated||"N/D")+'</small></div><button class="secondary auto-crazy-add" data-crazy-index="'+i+'">Aggiungi</button></div>').join('')+'</div><p class="small-note">Questi candidati hanno alta varianza e non sono probabilità validate. Il confronto modello/mercato è un filtro esplorativo, non dimostra un vantaggio reale né una redditività. Non sono consigli di puntata e non vengono inseriti automaticamente nella schedina principale.</p></div>':'<div class="panel"><h3>Quote pazze ma fattibili</h3><p class="small-note">Nessuna selezione ha superato tutti i filtri di quota, probabilità, campione e copertura. WINPULSE preferisce non forzare una proposta.</p></div>');
  const backtestPanel='<div class="panel"><div class="section-head"><div><h3>Controllo statistico del modello</h3><p>Backtest cronologico separato per campionato: ogni gara usa solo risultati precedenti. Brier più basso è meglio.</p></div></div><div class="fixture-list">'+autoBacktests.map(({competition,result})=>'<div class="fixture" style="display:block"><b>'+esc(competition)+'</b><small>'+result.n+' partite · Brier 1X2 '+(result.brier1===null?'N/D':result.brier1.toFixed(3))+' · riferimento '+(result.baselineBrier===null?'N/D':result.baselineBrier.toFixed(3))+' · skill '+(result.brierSkill===null?'N/D':(result.brierSkill*100).toFixed(1)+'%')+' · errore calibrazione '+(result.calibrationError===null?'N/D':(result.calibrationError*100).toFixed(1)+' pp')+'</small></div>').join('')+'</div><p class="small-note">Queste metriche misurano la qualità delle previsioni storiche, non il profitto. Con meno di 100 partite il risultato è instabile. Finché il modello non supera un campione adeguato e una calibrazione fuori campione, tutte le percentuali restano indicative e non calibrate.</p></div>';
  box.insertAdjacentHTML("beforeend",backtestPanel);
  await saveAutoHistory();
  box.insertAdjacentHTML("beforeend",'<div class="actions" style="justify-content:center;margin-top:18px"><button class="primary" id="runAutoAgain" type="button">↻ Genera un altro pronostico</button></div>');
 }catch(error){const failed=state.autoCalendarFailures?.length?'<div class="notice warn">Competizioni non raggiungibili dopo 2 tentativi: '+esc(state.autoCalendarFailures.join(" · "))+'.</div>':'';const empty=state.autoCalendarEmpty?.length?'<div class="notice">Feed senza calendario nei prossimi giorni: '+esc(state.autoCalendarEmpty.join(" · "))+'.</div>':'';box.innerHTML='<div class="empty">Generazione non completata: '+esc(error.message)+'.</div>'+failed+empty}
 finally{state.results=savedResults;button.disabled=false;button.textContent="Analizza e genera proposta"}
}

function downloadAutoPdf(){
 const picks=state.autoCandidates||[];
 if(!picks.length){alert("Non ci sono selezioni da esportare.");return}
 const stake=Number($("#autoStake")?.value||0),total=picks.reduce((v,x)=>v*Number(x.odd||1),1);
 const escHtml=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 const rows=picks.map((x,i)=>'<tr><td>'+(i+1)+'</td><td><b>'+escHtml(x.r.home)+' – '+escHtml(x.r.away)+'</b><br>'+escHtml(x.r._competition)+' · '+escHtml(fmtDate(x.r.date))+'</td><td>'+escHtml(x.market)+'</td><td>'+Number(x.odd).toFixed(2)+'</td><td>'+Number(x.prob).toFixed(1)+'%</td><td>'+escHtml(x.bookmaker||"N/D")+'</td></tr>').join("");
 const html='<!doctype html><html lang="it"><head><meta charset="utf-8"><title>WINPULSE - Riepilogo schedina</title><style>body{font:14px Arial,sans-serif;color:#142b36;margin:32px}h1{margin-bottom:4px}p{color:#536873}table{width:100%;border-collapse:collapse;margin-top:24px}th,td{border:1px solid #d8e1e5;padding:10px;text-align:left}th{background:#edf4f5}.tot{margin-top:22px;padding:14px;background:#edf7f6;border-radius:8px}.note{font-size:11px;color:#667;margin-top:28px}@media print{body{margin:12mm}}</style></head><body><h1>WINPULSE</h1><h2>Riepilogo schedina automatica</h2><p>Generata il '+escHtml(new Date().toLocaleString("it-IT"))+' · Orizzonte analisi: prossimi 7 giorni</p><table><thead><tr><th>#</th><th>Partita</th><th>Mercato</th><th>Quota</th><th>Probabilità stimata</th><th>Bookmaker</th></tr></thead><tbody>'+rows+'</tbody></table><div class="tot"><b>Quota totale indicativa: '+total.toFixed(2)+'</b><br>Puntata simulata: €'+stake.toFixed(2)+'<br>Ritorno lordo stimato: €'+(stake*total).toFixed(2)+'</div><p class="note">Documento riepilogativo. Quote e disponibilità possono cambiare. Le probabilità sono stime statistiche e non garantiscono il risultato.</p><script>window.onload=()=>window.print();</script></body></html>';
 const win=window.open("","_blank");
 if(!win){alert("Il browser ha bloccato la finestra PDF. Consenti i popup per WINPULSE e riprova.");return}
 win.document.open();win.document.write(html);win.document.close();
}

function renderPitchApiArchive(c){
 const teamName=v=>typeof v==="string"?v:(v&&typeof v==="object"?String(v.name||v.short_name||v.id||""):"");
 const heading='<div class="section-head"><div><h2>Statistiche partita · giocatori</h2><p>Seleziona una partita con statistiche disponibili per aprire direttamente tutti i dati individuali.</p></div><button class="secondary" id="pitchReload">Aggiorna</button></div>';
 if(!state.pitchIndex){
  c.innerHTML=heading+(state.pitchError?'<div class="empty"><strong>Archivio non disponibile.</strong><p>'+esc(state.pitchError)+'</p><button class="secondary" id="pitchReload">Riprova</button></div>':'<div class="empty">Caricamento partite con statistiche…</div>');
  if(!state.pitchIndexLoading&&!state.pitchError){state.pitchIndexLoading=true;fetch("./data/pitchapi/index.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("Indice non trovato (HTTP "+r.status+")");return r.json()}).then(x=>{state.pitchIndex=x;state.pitchError=null}).catch(e=>{state.pitchError=e.message}).finally(()=>{state.pitchIndexLoading=false;if(state.page==="playerarchive")render()})}
  return;
 }
 const all=Array.isArray(state.pitchIndex.matches)?state.pitchIndex.matches:[];
 const items=all.filter(x=>x.available&&Number(x.playerCount)>0).sort((a,b)=>String(b.date||"").localeCompare(String(a.date||"")));
 const selected=items.find(x=>String(x.id)===String(state.pitchSelectedId));
 const selector='<div class="panel pitch-match-picker"><div class="pitch-picker-top"><div><label for="pitchSearch">CERCA UNA PARTITA</label><p class="pitch-picker-help">Cerca per squadra, campionato o data. Sono incluse tutte le '+items.length+' partite con statistiche individuali.</p></div><span class="pitch-picker-count" id="pitchMatchCount">'+items.length+' partite</span></div><div class="pitch-search-box"><span aria-hidden="true">⌕</span><input id="pitchSearch" type="search" autocomplete="off" placeholder="Es. Inter, Galway, Serie A, 06 mar 2026…"></div>'+(selected?'<div class="pitch-selected-match"><small>PARTITA SELEZIONATA</small><b>'+esc(teamName(selected.home)||"Casa")+' – '+esc(teamName(selected.away)||"Trasferta")+'</b><span>'+esc(fmtDate(selected.date))+' · '+esc(selected.competition||"Campionato non indicato")+' · '+Number(selected.playerCount)+' giocatori</span></div>':'')+'<div class="pitch-match-options" id="pitchMatchOptions" role="list" aria-label="Partite disponibili"></div><p class="small-note pitch-picker-foot">Le partite sono ordinate dalla più recente. Cerca per restringere l’elenco, oppure carica altri risultati.</p></div>';
 const wirePitchPicker=()=>{
  const search=$("#pitchSearch"),list=$("#pitchMatchOptions"),count=$("#pitchMatchCount");
  if(!search||!list||!count)return;
  let limit=40;
  const paint=()=>{
   const q=search.value.trim().toLocaleLowerCase("it");
   const filtered=items.filter(x=>[teamName(x.home),teamName(x.away),x.competition||"",x.date||"",fmtDate(x.date)].join(" ").toLocaleLowerCase("it").includes(q));
   const shown=filtered.slice(0,limit);
   count.textContent=q?(filtered.length+" risultati"):(items.length+" partite");
   list.innerHTML=shown.map(x=>'<button type="button" class="pitch-match-option '+(String(x.id)===String(state.pitchSelectedId)?"is-selected":"")+'" data-pitch-option="'+esc(x.id)+'"><span class="pitch-match-date">'+esc(fmtDate(x.date))+'</span><span class="pitch-match-teams"><b>'+esc(teamName(x.home)||"Casa")+'</b><i>–</i><b>'+esc(teamName(x.away)||"Trasferta")+'</b></span><span class="pitch-match-meta"><span>'+esc(x.competition||"Campionato non indicato")+'</span><strong>'+Number(x.playerCount)+' gioc.</strong></span><span class="pitch-match-arrow" aria-hidden="true">›</span></button>').join("")+(filtered.length>shown.length?'<button type="button" class="pitch-load-more" data-pitch-more>Mostra altri '+Math.min(40,filtered.length-shown.length)+' · '+shown.length+' di '+filtered.length+'</button>':"")+(filtered.length?"":'<div class="pitch-no-results">Nessuna partita trovata. Prova con un nome squadra, un campionato o una data diversa.</div>');
  };
  search.addEventListener("input",()=>{limit=40;paint()});
  list.addEventListener("click",e=>{
   const more=e.target.closest("[data-pitch-more]");
   if(more){limit+=40;paint();return}
   const option=e.target.closest("[data-pitch-option]");
   if(!option)return;
   state.pitchSelectedId=option.dataset.pitchOption;state.pitchMatch=null;state.pitchError=null;state.pitchSort={key:"Giocatore",dir:1};render();
  });
  paint();
 };
 if(!selected){
  state.pitchMatch=null;
  c.innerHTML=heading+selector+'<div class="empty">Seleziona una partita dall’elenco: le statistiche delle due squadre e dei singoli giocatori compariranno direttamente in questa pagina.</div><p class="small-note">'+items.length+' partite con statistiche disponibili · Archivio aggiornato '+esc(state.pitchIndex.generatedAt||"N/D")+'</p>';
  wirePitchPicker();
  return;
 }
 if(state.pitchError){c.innerHTML=heading+selector+'<div class="notice warn">Impossibile caricare le statistiche: '+esc(state.pitchError)+'. <button class="secondary" id="pitchReload">Riprova</button></div>';wirePitchPicker();return}
 if(!state.pitchMatch||String(state.pitchMatch.matchId)!==String(selected.id)){
  c.innerHTML=heading+selector+'<div class="empty">Caricamento di tutte le statistiche di '+esc(teamName(selected.home))+' – '+esc(teamName(selected.away))+'…</div>';
  wirePitchPicker();
  if(!state.pitchLoadingMatch){state.pitchLoadingMatch=true;fetch("./data/pitchapi/matches/"+encodeURIComponent(selected.file),{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("File statistiche non disponibile (HTTP "+r.status+")");return r.json()}).then(x=>{state.pitchMatch=x;state.pitchError=null}).catch(e=>{state.pitchError=e.message}).finally(()=>{state.pitchLoadingMatch=false;if(state.page==="playerarchive")render()})}
  return;
 }
 const data=state.pitchMatch, rows=Array.isArray(data.playerStats)?data.playerStats:[];
 const teamMap={};
 const home=data.match?.home_team||selected.home,away=data.match?.away_team||selected.away;
 if(home?.id)teamMap[home.id]=teamName(home);
 if(away?.id)teamMap[away.id]=teamName(away);
 const normalized=rows.map((r,i)=>{
  const values={"Giocatore":teamName(r.player)||r.player?.name||"N/D","Squadra":teamMap[r.team_id]||"N/D"};
  for(const group of (Array.isArray(r.stats)?r.stats:[])){
   const category=group.title||group.key||"Statistiche";
   for(const [label,item] of Object.entries(group.stats||{})){
    const stat=item?.stat||{},v=stat.value;
    let shown=v;
    if(stat.total!==undefined&&v!==undefined)shown=String(v)+"/"+String(stat.total);
    if(shown===undefined||shown===null)shown="N/D";
    values[category+" · "+label]=shown;
   }
  }
  return values;
 });
 const columns=["Giocatore","Squadra",...new Set(normalized.flatMap(x=>Object.keys(x).filter(k=>k!=="Giocatore"&&k!=="Squadra")))];
 const sort=state.pitchSort||{key:"Giocatore",dir:1};
 const sorted=[...normalized].sort((a,b)=>String(a[sort.key]??"").localeCompare(String(b[sort.key]??""),"it")*sort.dir);
 const score=data.match&&data.match.score_home!==undefined?Number(data.match.score_home)+" – "+Number(data.match.score_away):"Risultato N/D";
 const error=state.pitchError?'<div class="notice warn">'+esc(state.pitchError)+'</div>':"";
 c.innerHTML=heading+selector+error+'<div class="grid"><div class="card"><div class="metric-label">PARTITA</div><div class="metric-value" style="font-size:17px">'+esc(score)+'</div><div class="metric-foot">'+esc(fmtDate(selected.date))+' · '+esc(selected.competition||"")+'</div></div><div class="card"><div class="metric-label">GIOCATORI CON DATI</div><div class="metric-value">'+rows.length+'</div></div><div class="card"><div class="metric-label">STATISTICHE RILEVATE</div><div class="metric-value">'+Math.max(0,columns.length-2)+'</div></div></div>'+(rows.length?'<div class="panel"><h3>Tutte le statistiche individuali · '+esc(teamName(home))+' e '+esc(teamName(away))+'</h3><div class="table-wrap"><table><thead><tr>'+columns.map(k=>'<th><button class="fixture-player-sort" data-pitch-sort="'+esc(k)+'">'+esc(k)+(sort.key===k?(sort.dir===1?" ↑":" ↓"):"")+'</button></th>').join("")+'</tr></thead><tbody>'+sorted.map(x=>'<tr>'+columns.map(k=>'<td>'+esc(x[k]===undefined||x[k]===null||x[k]===""?"N/D":String(x[k]))+'</td>').join("")+'</tr>').join("")+'</tbody></table></div></div>':'<div class="empty">La fonte non ha restituito statistiche individuali per questa partita.</div>')+'<p class="small-note">Fonte: PitchAPI. Sono visualizzati i valori effettivamente archiviati; i campi non forniti dalla fonte non vengono inventati.</p>';wirePitchPicker();
}
function renderMatchArchive(c){
 if(!state.matchArchiveIndex){
  c.innerHTML='<div class="section-head"><div><h2>Archivio storico partite</h2><p>Partite concluse della stagione corrente, con statistiche squadra, giocatori, eventi e tiri quando pubblicati.</p></div></div><div class="empty">Caricamento indice archivio…</div>';
  if(!state.matchArchiveLoading){state.matchArchiveLoading=true;fetch("./data/matches/index.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("Indice non disponibile");return r.json()}).then(x=>{state.matchArchiveIndex=x;state.matchArchiveError=null}).catch(e=>{state.matchArchiveError=e.message}).finally(()=>{state.matchArchiveLoading=false;if(state.page==="matcharchive")render()})}
  return;
 }
 if(state.matchArchiveError){c.innerHTML='<div class="empty">Archivio storico non disponibile: '+esc(state.matchArchiveError)+'</div>';return}
 const slug={"Serie A":"serie-a","Premier League":"premier-league","Bundesliga":"bundesliga","La Liga":"la-liga","Ligue 1":"ligue-1","Champions League":"champions-league","Europa League":"europa-league","Conference League":"conference-league"}[state.competition];
 const entry=state.matchArchiveIndex.competitions?.[slug];
 if(!entry||!entry.available){c.innerHTML='<div class="empty">Archivio non disponibile per '+esc(state.competition)+'. '+esc(entry?.reason||"")+'</div>';return}
 const archiveWarning=state.matchArchiveIndex.fresh===false||Number(state.matchArchiveIndex.ageDays)>8||entry.stale
  ?'<div class="notice warn"><strong>Archivio 11footy non aggiornato.</strong> Release '+esc(state.matchArchiveIndex.release||"N/D")+' · pubblicata '+(state.matchArchiveIndex.publishedAt?new Date(state.matchArchiveIndex.publishedAt).toLocaleDateString("it-IT"):"N/D")+'. I dati storici restano consultabili, ma non rappresentano aggiornamenti recenti. Per le statistiche individuali più recenti usa la sezione “Statistiche partita · giocatori” basata su PitchAPI.</div>'
  :'';
 if(!state.matchArchive||state.matchArchive.competition!==slug){
  c.innerHTML='<div class="section-head"><div><h2>Archivio · '+esc(state.competition)+'</h2><p>Caricamento '+esc(entry.matchCount||0)+' partite concluse…</p></div></div><div class="empty">Lettura statistiche dettagliate…</div>';
  if(!state.matchArchiveLoading){state.matchArchiveLoading=true;fetch("./data/matches/"+encodeURIComponent(entry.file),{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("Archivio competizione non disponibile");return r.json()}).then(x=>{state.matchArchive={competition:slug,...x};state.matchArchiveError=null}).catch(e=>{state.matchArchiveError=e.message}).finally(()=>{state.matchArchiveLoading=false;if(state.page==="matcharchive")render()})}
  return;
 }
 const matches=state.matchArchive.matches||[];
 const selected=state.selectedArchiveMatch;
 if(selected){
  const m=selected,stats=m.teamStats||[],players=m.playerStats||[],lineups=m.lineups||[],events=m.events||[],shots=m.shots||[];const coverage=[["STATISTICHE SQUADRA",stats.length],["GIOCATORI CON DATI",players.length],["FORMAZIONI",lineups.length],["EVENTI",events.length],["TIRI REGISTRATI",shots.length]];
  const teamRows=stats.map(s=>[esc(s.team||"N/D"),esc(s.layer||"N/D"),...["shots","shots_on_target","shots_blocked","corners","fouls","offsides","yellow_cards","red_cards","possession_percent","passes","accurate_passes","tackles","interceptions","clearances","saves"].map(k=>s[k]??"N/D")]);
  const playerRows=players.map(p=>[esc(p.player||"N/D"),esc(p.team||"N/D"),p.minutes_played??"N/D",p.goals??"N/D",p.assists??"N/D",p.shots??"N/D",p.shots_on_target??"N/D",p.key_passes??"N/D",p.fouls_committed??"N/D",p.yellow_cards??"N/D",p.red_cards??"N/D",p.saves??"N/D"]);
  const lineupRows=lineups.map(p=>[esc(p.team||"N/D"),esc(p.player||"N/D"),p.shirt_number??"N/D",esc(ruoloItaliano(p.position_code)),p.started?"Titolare":(p.on_bench?"Panchina":"N/D"),p.minutes_played??"N/D",p.minute_on??"N/D",p.minute_off??"N/D"]);
  const eventRows=events.map(e=>[e.minute==null?"N/D":String(e.minute)+(e.added_minute? "+"+e.added_minute:"")+"' ",esc(e.team||"N/D"),esc(e.kind||"N/D"),esc(e.player||""),esc(e.related_player||""),esc(e.detail||"")]);
  const shotRows=shots.map(s=>[s.minute==null?"N/D":String(s.minute)+"'",esc(s.team||"N/D"),esc(s.player||"N/D"),esc(s.result||"N/D"),s.xg==null?"N/D":Number(s.xg).toFixed(3),s.distance_m==null?"N/D":Number(s.distance_m).toFixed(1)+" m",esc(s.situation||"N/D"),esc(s.body_part||"N/D")]);
  c.innerHTML=archiveWarning+'<div class="section-head"><div><h2>'+esc(m.home)+' '+(m.score?.[0]??"–")+' – '+(m.score?.[1]??"–")+' '+esc(m.away)+'</h2><p>'+fmtDate(m.date)+' · '+esc(m.competition)+' · '+esc(m.stage||"")+'</p></div><button class="secondary" id="archiveBack">← Torna all’elenco</button></div><div class="grid"><div class="card"><div class="metric-label">RISULTATO 1° TEMPO</div><div class="metric-value">'+(m.halfTime?.[0]??"N/D")+' – '+(m.halfTime?.[1]??"N/D")+'</div></div><div class="card"><div class="metric-label">STADIO</div><div class="metric-value" style="font-size:17px">'+esc(m.venue||"N/D")+'</div><div class="metric-foot">'+esc(m.city||"")+'</div></div><div class="card"><div class="metric-label">SPETTATORI</div><div class="metric-value">'+(m.attendance??"N/D")+'</div></div><div class="card"><div class="metric-label">ARBITRO</div><div class="metric-value" style="font-size:17px">'+esc(m.referee||"N/D")+'</div></div></div><div class="grid">${coverage.map(x=>`<div class="card"><div class="metric-label">${x[0]}</div><div class="metric-value">${x[1]}</div></div>`).join("")}</div><div class="panel"><h3>Statistiche squadre</h3>'+table(["SQUADRA","LIVELLO","TIRI","IN PORTA","RESPINTI","CORNER","FALLI","FUORIGIOCO","GIALLO","ROSSO","POSSESSO %","PASSAGGI","PRECISI","CONTRASTI","INTERCETTI","RINVII","PARATE"],teamRows)+'</div><div class="panel"><h3>Statistiche individuali giocatori</h3>'+table(["GIOCATORE","SQUADRA","MIN","GOL","ASSIST","TIRI","IN PORTA","PASSAGGI CHIAVE","FALLI","GIALLO","ROSSO","PARATE"],playerRows)+'</div><div class="panel"><h3>Formazioni e minuti</h3>'+table(["SQUADRA","GIOCATORE","N°","RUOLO","IMPIEGO","MINUTI","ENTRATA","USCITA"],lineupRows)+'</div><div class="panel"><h3>Eventi della partita</h3>'+table(["MINUTO","SQUADRA","EVENTO","GIOCATORE","COINVOLTO","DETTAGLIO"],eventRows)+'</div><div class="panel"><h3>Dettaglio tiri e xG</h3>'+table(["MINUTO","SQUADRA","GIOCATORE","ESITO","xG","DISTANZA","SITUAZIONE","PARTE CORPO"],shotRows)+'</div><p class="small-note">N/D indica un dato non fornito dalla fonte. Le statistiche dei tiri possono provenire da tracciamento o cronaca; la disponibilità varia per competizione. Fonte: 11footy · release '+esc(state.matchArchive.release||state.matchArchiveIndex.release||"N/D")+' · licenza CC BY-NC 4.0, uso non commerciale.</p>';
  return;
 }
 const q=(document.querySelector("#archiveSearch")?.value||"").toLocaleLowerCase("it");
 const list=matches.filter(m=>!q||[m.home,m.away,m.stage].some(x=>String(x||"").toLocaleLowerCase("it").includes(q)));
 c.innerHTML=archiveWarning+'<div class="section-head"><div><h2>Archivio partite · '+esc(state.competition)+'</h2><p>'+matches.length+' partite concluse · stagione '+esc(state.matchArchive.season||"2026/27")+'</p></div><span class="tag">11FOOTY</span></div><div class="player-controls"><input id="archiveSearch" type="search" placeholder="Cerca squadra o fase" value="'+esc(q)+'"></div><div class="fixture-list">'+(list.map((m,i)=>'<div class="fixture"><div><b>'+esc(m.home)+' '+(m.score?.[0]??"–")+' – '+(m.score?.[1]??"–")+' '+esc(m.away)+'</b><small>'+fmtDate(m.date)+' · '+esc(m.stage||m.competition||"")+' · '+(m.playerStats?.length||0)+' schede giocatore · '+(m.shots?.length||0)+' tiri registrati</small></div><button class="secondary" data-archive-match="'+esc(m.id)+'">Apri statistiche</button></div>').join("")||'<div class="empty">Nessuna partita corrisponde alla ricerca.</div>')+'</div><p class="small-note">Fonte: 11footy · release '+esc(state.matchArchive.release||state.matchArchiveIndex.release||"N/D")+' · '+esc(state.matchArchiveIndex.license||"licenza non indicata")+'. Archivio della competizione selezionata: i dettagli variano partita per partita. Dati non presenti nella fonte = N/D.</p>';
}



function renderMatchIntelligence(match,model){
 const teams=[match.home,match.away],all=state.results.filter(played);
 const recent=teams.map(team=>all.filter(r=>r.home===team||r.away===team).sort((a,b)=>dateKey(b.date).localeCompare(dateKey(a.date))).slice(0,10));
 const venue=teams.map((team,i)=>all.filter(r=>(i===0?r.home===team:r.away===team)).sort((a,b)=>dateKey(b.date).localeCompare(dateKey(a.date))).slice(0,10));
 const avg=(rows,fn)=>{const v=rows.map(fn).filter(x=>x!==null&&Number.isFinite(x));return v.length?v.reduce((s,x)=>s+x,0)/v.length:null};
 const stat=(rows,team)=>{const own=avg(rows,r=>num(r[r.home===team?"ft_home":"ft_away"])),against=avg(rows,r=>num(r[r.home===team?"ft_away":"ft_home"]));return{own,against}};
 const fmt=v=>v===null?"N/D":v.toFixed(2);
 const formFor=(team,rows)=>rows.slice(0,5).map(r=>{const h=num(r.ft_home),a=num(r.ft_away);if(h===null||a===null)return "·";const own=r.home===team?h:a,opp=r.home===team?a:h;return own>opp?"V":own===opp?"N":"P"}).join(" ");
 const homeStats=stat(venue[0],teams[0]),awayStats=stat(venue[1],teams[1]);
 const ranked=model.ok?model.markets.filter(x=>["1","X","2","1X","X2","12","Over 1.5","Over 2.5","Over 3.5","Goal","No Goal","1T 1","1T X","1T 2"].includes(x[0])).sort((a,b)=>b[1]-a[1]).slice(0,3):[];
 const latest=teams.map((t,i)=>recent[i][0]?.date||null),sample=model.ok?Math.min(model.sample[0],model.sample[1]):0;
 const quality=!model.ok?"Dati insufficienti":sample>=8?"Campione discreto":sample>=4?"Campione limitato":"Campione molto ridotto";
 const cards=ranked.map(([name,p])=>'<div class="mi-prob"><span>'+esc(name)+'</span><b>'+p.toFixed(1)+'%</b><i><em style="width:'+Math.max(0,Math.min(100,p))+'%"></em></i></div>').join("");
 const explanation=model.ok?'Il modello combina rendimento offensivo casalingo e rendimento difensivo ospite, con rendimento offensivo ospite e difesa casalinga. Le ultime dieci gare nel rispettivo contesto pesano maggiormente; un prior del campionato limita gli estremi.':'Non è possibile produrre una stima: '+esc(model.reason||"storico insufficiente")+'.';
 return '<section class="panel match-intelligence"><div class="section-head"><div><div class="auto-kicker">WINPULSE / MATCH INTELLIGENCE</div><h2>Quadro predittivo della partita</h2><p>Indicatori contestuali, forma recente e lettura del modello statistico.</p></div><span class="tag">'+(model.ok?esc(quality.toUpperCase()):"DATI INSUFFICIENTI")+'</span></div>'+
 '<div class="mi-summary"><div><small>GOL ATTESI · CASA</small><b>'+(model.ok?model.lh.toFixed(2):"N/D")+'</b><span>'+esc(teams[0])+'</span></div><div><small>GOL ATTESI · OSPITE</small><b>'+(model.ok?model.la.toFixed(2):"N/D")+'</b><span>'+esc(teams[1])+'</span></div><div><small>CAMPIONE MODELLO</small><b>'+(model.ok?model.sample[0]+" / "+model.sample[1]:"N/D")+'</b><span>gare casa / trasferta</span></div></div>'+
 '<div class="mi-columns"><div><h3>Forma ultime 5</h3><p>'+teams.map((t,i)=>'<span>'+esc(t)+': <strong>'+formFor(t,recent[i])+'</strong></span>').join("</p><p>")+'</p><h3>Rendimento nel contesto casa/trasferta</h3><div class="mi-venue-row"><b>'+esc(teams[0])+'</b><span>Casa · GF '+fmt(homeStats.own)+' / GS '+fmt(homeStats.against)+'</span></div><div class="mi-venue-row"><b>'+esc(teams[1])+'</b><span>Trasferta · GF '+fmt(awayStats.own)+' / GS '+fmt(awayStats.against)+'</span></div></div><div><h3>Esiti con stima più alta</h3>'+(cards||'<p class="small-note">Nessuna probabilità disponibile con i dati attuali.</p>')+'</div></div>'+
 '<div class="mi-explanation"><b>Come è stata costruita la stima</b><p>'+explanation+'</p><p>Ultimo risultato registrato: '+teams.map((t,i)=>esc(t)+": "+(latest[i]?fmtDate(latest[i]):"nessuna gara")).join(" · ")+'. Le date indicano l’ultima partita trovata nell’archivio, non un aggiornamento live.</p></div><p class="small-note">Le percentuali sono stime statistiche non validate come garanzia di esito. Il livello del campione descrive soltanto la quantità di partite usate; non è una misura certificata di accuratezza.</p></section>';
}

function renderSecondHalfIntelligence(match){
 const derived=(state.results||[]).filter(r=>{
  if(!played(r))return false;
  const fh=num(r.ft_home),fa=num(r.ft_away),hh=num(r.ht_home),ha=num(r.ht_away);
  return fh!==null&&fa!==null&&hh!==null&&ha!==null&&fh>=hh&&fa>=ha;
 }).map(r=>({...r,ft_home:num(r.ft_home)-num(r.ht_home),ft_away:num(r.ft_away)-num(r.ht_away),ht_home:0,ht_away:0}));
 const model=estimate(match.home,match.away,derived);
 const sample=model.ok?model.sample:[0,0];
 const markets=model.ok?model.markets.filter(([name])=>["1","X","2","1X","X2","12","Over 0.5","Over 1.5","Over 2.5","Over 3.5","Goal","No Goal"].includes(name)).sort((a,b)=>b[1]-a[1]):[];
 return '<section class="panel match-intelligence"><div class="section-head"><div><div class="auto-kicker">WINPULSE / SECOND-HALF LAB</div><h2>Analisi secondo tempo · 46°–90°</h2><p>Modello separato, costruito sottraendo i gol del primo tempo dal risultato finale. Sono incluse solo gare con entrambi i punteggi HT e FT validi.</p></div><span class="tag">'+(model.ok?(Math.min(...sample)>=8?"CAMPIONE DISCRETO":Math.min(...sample)>=4?"CAMPIONE LIMITATO":"CAMPIONE RIDOTTO"):"DATI INSUFFICIENTI")+'</span></div>'+
 (model.ok?'<div class="mi-summary"><div><small>GOL ATTESI · CASA 2T</small><b>'+model.lh.toFixed(2)+'</b><span>'+esc(match.home)+'</span></div><div><small>GOL ATTESI · OSPITE 2T</small><b>'+model.la.toFixed(2)+'</b><span>'+esc(match.away)+'</span></div><div><small>CAMPIONE HT+FT</small><b>'+sample[0]+' / '+sample[1]+'</b><span>gare casa / trasferta</span></div></div><div class="market-grid">'+markets.map(([name,p])=>'<div class="market"><b>'+esc(name==='1'?'Vittoria casa 2T':name==='X'?'Pareggio 2T':name==='2'?'Vittoria ospite 2T':name==='1X'?'1X 2T':name==='X2'?'X2 2T':name==='12'?'12 2T':name+' · 2T')+'</b><strong>'+p.toFixed(1)+'%</strong><small>Stima Poisson · campione '+(model.marketSamples?.[name]??sample.join("/"))+'</small></div>').join("")+'</div>':'<div class="empty">'+esc(model.reason||"Non ci sono abbastanza risultati con punteggio del primo tempo e finale coerenti.")+'</div>')+
 '<p class="small-note">Questo modello non riutilizza i gol del primo tempo: stima esclusivamente le reti segnate dal 46° al 90° nelle partite storiche con entrambi i punteggi disponibili. Non include recupero, espulsioni, formazioni o andamento live. Le percentuali sono indicative e dipendono dal campione.</p></section>';
}

function renderMatchComparison(match){
 const teams=[match.home,match.away];
 const fields=[
  {group:"ATTACCO",label:"Gol segnati",keys:["ft_home","ft_away"],kind:"for"},
  {group:"ATTACCO",label:"Tiri",keys:["home_shots","away_shots"],kind:"for"},
  {group:"ATTACCO",label:"Tiri in porta",keys:["home_target","away_target"],kind:"for"},
  {group:"ATTACCO",label:"Gol 1° tempo fatti",keys:["ht_home","ht_away"],kind:"for"},
  {group:"DIFESA",label:"Gol subiti",keys:["ft_away","ft_home"],kind:"against"},
  {group:"DIFESA",label:"Gol 1° tempo subiti",keys:["ht_away","ht_home"],kind:"against"},
  {group:"DIFESA",label:"Partite senza subire gol",keys:["ft_away","ft_home"],kind:"clean"},
  {group:"PALLE INATTIVE",label:"Corner",keys:["home_corners","away_corners"],kind:"for"},
  {group:"DISCIPLINA",label:"Falli",keys:["home_fouls","away_fouls"],kind:"for"},
  {group:"DISCIPLINA",label:"Ammonizioni",keys:["home_yellow","away_yellow"],kind:"for"},
  {group:"DISCIPLINA",label:"Espulsioni",keys:["home_red","away_red"],kind:"for"}
 ];
 const samples=[state.results.filter(x=>x.home===teams[0]&&played(x)),state.results.filter(x=>x.away===teams[1]&&played(x))];
 const value=(row,team,def)=>{
  const home=row.home===team,own=home?0:1,opp=home?1:0;
  if(def.kind==="for")return num(row[def.keys[own]]);
  if(def.kind==="against")return num(row[def.keys[opp]]);
  if(def.kind==="clean"){const n=num(row[def.keys[own]]);return n===null?null:(n===0?1:0)}
  return null;
 };
 const metric=(rows,team,def)=>{
  const vals=rows.map(x=>value(x,team,def)).filter(x=>x!==null);
  if(!vals.length)return "N/D";
  const avg=vals.reduce((s,x)=>s+x,0)/vals.length;
  return def.kind==="clean"?(100*avg).toFixed(0)+"%":avg.toFixed(2);
 };
 const coverage=(rows,team,def)=>rows.filter(x=>value(x,team,def)!==null).length;
 const form=rows=>rows.map(x=>{const h=num(x.ft_home),a=num(x.ft_away);if(h===null||a===null)return "·";const own=x.home===rows.team?0:1;return "·"}).join("");
 const formFor=(team,rows)=>{let v=0,n=0,p=0;rows.forEach(x=>{const h=num(x.ft_home),a=num(x.ft_away),own=x.home===team?h:a,opp=x.home===team?a:h;if(own===null||opp===null)return;if(own>opp)v++;else if(own===opp)n++;else p++});return "V "+v+" · N "+n+" · P "+p};
 const groups=["ATTACCO","DIFESA","PALLE INATTIVE","DISCIPLINA"];
 const rows=groups.map(group=>'<div class="match-compare-group"><h4>'+group+'</h4>'+fields.filter(f=>f.group===group).map(f=>'<div class="match-compare-row"><span>'+f.label+'</span><b>'+metric(samples[0],teams[0],f)+'</b><b>'+metric(samples[1],teams[1],f)+'</b><small>'+coverage(samples[0],teams[0],f)+'/'+samples[0].length+' · '+coverage(samples[1],teams[1],f)+'/'+samples[1].length+' dati</small></div>').join("")+'</div>').join("");
 const complete=samples.map((rows,i)=>({name:teams[i],rows:rows.length,available:fields.reduce((n,f)=>n+coverage(rows,teams[i],f),0),total:fields.length*rows.length}));
 const pct=x=>x.total?Math.round(x.available/x.total*100):0;
 return '<section class="panel match-comparison"><div class="section-head"><div><h2>Confronto statistico delle squadre</h2><p>Tutte le partite concluse del campionato: squadra di casa sulle gare casalinghe e squadra ospite sulle trasferte. Medie descrittive, non previsioni.</p></div><span class="tag">STAGIONE COMPLETA</span></div><div class="match-compare-head"><span>INDICATORE</span><b>'+esc(teams[0])+'</b><b>'+esc(teams[1])+'</b><small>COPERTURA</small></div>'+rows+'<div class="match-coverage"><div><b>Copertura dati</b><p>'+complete.map(x=>esc(x.name)+': '+pct(x)+'% ('+x.rows+' partite)').join(" · ")+'</p></div><div class="coverage-bars">'+complete.map(x=>'<div><span>'+esc(x.name)+'</span><i><em style="width:'+pct(x)+'%"></em></i><b>'+pct(x)+'%</b></div>').join("")+'</div></div><div class="match-form"><b>Bilancio stagionale casa/trasferta</b><p>'+teams.map((t,i)=>'<span>'+esc(t)+': <strong>'+formFor(t,samples[i])+'</strong> · '+samples[i].length+' gare</span>').join(" · ")+'</p></div><p class="small-note">La copertura indica quante osservazioni hanno un dato disponibile rispetto al massimo atteso. N/D significa dato assente; non viene sostituito con zero. Fonte: risultati e statistiche presenti nell’archivio della competizione.</p></section>';
}


function renderStreakScanner(c){
 const markets=[
  {id:"unbeaten",label:"Imbattuta",test:(r,t)=>{const h=num(r.ft_home),a=num(r.ft_away);if(h===null||a===null)return null;return r.home===t?h>=a:a>=h}},
  {id:"win",label:"Vittoria",test:(r,t)=>{const h=num(r.ft_home),a=num(r.ft_away);if(h===null||a===null)return null;return r.home===t?h>a:a>h}},
  {id:"scored",label:"Segna almeno un gol",test:(r,t)=>{const v=num(r.home===t?r.ft_home:r.ft_away);return v===null?null:v>0}},
  {id:"clean",label:"Porta inviolata",test:(r,t)=>{const v=num(r.home===t?r.ft_away:r.ft_home);return v===null?null:v===0}},
  {id:"over15",label:"Over 1,5 partita",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h+a>=2}},
  {id:"over25",label:"Over 2,5 partita",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h+a>=3}},
  {id:"btts",label:"Goal",test:r=>{const h=num(r.ft_home),a=num(r.ft_away);return h===null||a===null?null:h>0&&a>0}},
  {id:"ht05",label:"Over 0,5 primo tempo",test:r=>{const h=num(r.ht_home),a=num(r.ht_away);return h===null||a===null?null:h+a>=1}},
  {id:"corners",label:"Over 8,5 corner",test:r=>{const h=num(r.home_corners),a=num(r.away_corners);return h===null||a===null?null:h+a>=9}},
  {id:"yellow",label:"Over 3,5 gialli",test:r=>{const h=num(r.home_yellow),a=num(r.away_yellow);return h===null||a===null?null:h+a>=4}}
 ];
 const market=markets.find(x=>x.id===state.streakMarket)||markets[0],limit=10;
 const rows=state.table.map(team=>{
  const games=state.results.filter(r=>played(r)&&(r.home===team.team||r.away===team.team)&&(state.streakVenue==="all"||(state.streakVenue==="home"&&r.home===team.team)||(state.streakVenue==="away"&&r.away===team.team))).slice().sort((a,b)=>dateKey(b.date).localeCompare(dateKey(a.date)));
  const valid=games.map(r=>({r,hit:market.test(r,team.team)})).filter(x=>x.hit!==null);
  let streak=0;for(const x of valid){if(!x.hit)break;streak++}
  const recent=valid.slice(0,limit),hits=recent.filter(x=>x.hit).length;
  return {team:team.team,streak,sample:recent.length,pct:recent.length?hits/recent.length*100:null,last:valid.slice(0,5).map(x=>x.hit?"●":"○").join(" ")};
 }).filter(x=>x.sample>=state.streakMin).sort((a,b)=>b.streak-a.streak||(b.pct??-1)-(a.pct??-1)||b.sample-a.sample);
 const options=markets.map(x=>'<option value="'+x.id+'" '+(state.streakMarket===x.id?"selected":"")+'>'+x.label+'</option>').join("");
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / STREAK LAB</div><h2>Serie & anomalie</h2><p>Scanner delle sequenze in corso e delle frequenze recenti, ispirato agli streak tracker dei portali di analisi.</p></div><span class="tag">DATI STAGIONALI</span></div><div class="panel streak-controls"><label>INDICATORE<select id="streakMarket">'+options+'</select></label><label>SEDE<select id="streakVenue"><option value="all" '+(state.streakVenue==="all"?"selected":"")+' >Casa + trasferta</option><option value="home" '+(state.streakVenue==="home"?"selected":"")+' >Solo casa</option><option value="away" '+(state.streakVenue==="away"?"selected":"")+' >Solo trasferta</option></select></label><label>CAMPIONE MINIMO<select id="streakMin"><option value="2" '+(state.streakMin===2?"selected":"")+' >2 partite</option><option value="3" '+(state.streakMin===3?"selected":"")+' >3 partite</option><option value="5" '+(state.streakMin===5?"selected":"")+' >5 partite</option></select></label></div><div class="grid streak-summary"><div class="card"><div class="metric-label">SQUADRE ANALIZZATE</div><div class="metric-value">'+rows.length+'</div><div class="metric-foot">Con campione minimo valido</div></div><div class="card"><div class="metric-label">SERIE PIÙ LUNGA</div><div class="metric-value">'+(rows[0]?.streak??0)+'</div><div class="metric-foot">'+(rows[0]?esc(rows[0].team):"Nessuna serie")+'</div></div><div class="card"><div class="metric-label">INDICATORE</div><div class="metric-value" style="font-size:17px">'+esc(market.label)+'</div><div class="metric-foot">Ultime '+limit+' gare valide</div></div></div><div class="panel"><div class="section-head"><div><h3>Classifica delle serie attuali</h3><p>La serie si interrompe al primo risultato contrario. La percentuale si riferisce alle ultime 10 osservazioni disponibili.</p></div></div>'+(rows.length?'<div class="table-wrap"><table><thead><tr><th>#</th><th>SQUADRA</th><th>SERIE</th><th>FREQUENZA 10</th><th>ULTIME 5</th><th>CAMPIONE</th></tr></thead><tbody>'+rows.map((x,i)=>'<tr><td><b class="rank">'+(i+1)+'</b></td><td>'+teamBadge(x.team)+'<span class="team-name-cell">'+esc(x.team)+'</span></td><td><b class="streak-count">'+x.streak+'</b></td><td>'+(x.pct===null?"N/D":x.pct.toFixed(0)+"%")+'</td><td><span class="streak-sequence">'+(x.last||"N/D")+'</span></td><td>'+x.sample+'</td></tr>').join("")+'</tbody></table></div>':'<div class="empty">Nessuna squadra dispone del campione minimo per questo indicatore.</div>')+'</div><p class="small-note">● evento verificato · ○ evento non verificato. Sono utilizzati esclusivamente risultati conclusi e statistiche presenti nell’archivio della competizione selezionata. Le serie descrivono il passato e non sono previsioni.</p>';
}

function renderTeamComparator(c){
 const teams=state.table.map(r=>r.team).sort((a,b)=>a.localeCompare(b,"it"));
 if(!teams.length){c.innerHTML='<div class="empty">Nessuna squadra disponibile.</div>';return}
 if(!state.compareA||!teams.includes(state.compareA))state.compareA=teams[0];
 if(!state.compareB||!teams.includes(state.compareB))state.compareB=teams.find(t=>t!==state.compareA)||teams[0];
 const a=state.compareA,b=state.compareB;
 const sample=team=>state.results.filter(r=>played(r)&&(state.compareVenue==="home"?r.home===team:state.compareVenue==="away"?r.away===team:r.home===team||r.away===team)).slice().sort((x,y)=>dateKey(y.date).localeCompare(dateKey(x.date))).slice(0,state.compareLimit==="all"?999:Number(state.compareLimit));
 const ra=sample(a),rb=sample(b);
 const metrics=(team,rows)=>{const get=fn=>{const v=rows.map(fn).filter(Number.isFinite);return v.length?(v.reduce((x,y)=>x+y,0)/v.length).toFixed(2)+" ("+v.length+")":"N/D"};let w=0,d=0,l=0;rows.forEach(r=>{const x=num(r.home===team?r.ft_home:r.ft_away),y=num(r.home===team?r.ft_away:r.ft_home);if(x===null||y===null)return;if(x>y)w++;else if(x===y)d++;else l++});return [get(r=>num(r.home===team?r.ft_home:r.ft_away)),get(r=>num(r.home===team?r.ft_away:r.ft_home)),get(r=>num(r.home===team?r.home_shots:r.away_shots)),get(r=>num(r.home===team?r.home_target:r.away_target)),get(r=>num(r.home===team?r.home_corners:r.away_corners)),get(r=>num(r.home===team?r.home_yellow:r.away_yellow)),w+"-"+d+"-"+l,rows.map(r=>{const x=num(r.home===team?r.ft_home:r.ft_away),y=num(r.home===team?r.ft_away:r.ft_home);return x===null||y===null?"·":x>y?"V":x===y?"N":"P"}).join(" ")]};
 const ma=metrics(a,ra),mb=metrics(b,rb);
 const h2h=state.results.filter(r=>played(r)&&((r.home===a&&r.away===b)||(r.home===b&&r.away===a))).slice().sort((x,y)=>dateKey(y.date).localeCompare(dateKey(x.date)));
 const select=(id,value)=>'<select id="'+id+'">'+teams.map(t=>'<option value="'+esc(t)+'" '+(t===value?"selected":"")+'>'+esc(t)+'</option>').join("")+'</select>';
 const rows=["Gol fatti medi","Gol subiti medi","Tiri medi","Tiri in porta medi","Corner medi","Ammonizioni medie","Bilancio V-N-P","Forma recente"].map((label,i)=>[label,ma[i],mb[i]]);
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / TEAM LAB</div><h2>Confronto squadre</h2><p>Forma, attacco, difesa, statistiche di gara e precedenti diretti.</p></div><span class="tag">DATI REALI</span></div><div class="panel comparator-controls"><label>SQUADRA A'+select("compareA",a)+'</label><label>SQUADRA B'+select("compareB",b)+'</label><label>CAMPIONE<select id="compareLimit"><option value="5" '+(state.compareLimit===5?"selected":"")+'>5</option><option value="10" '+(state.compareLimit===10?"selected":"")+'>10</option><option value="15" '+(state.compareLimit===15?"selected":"")+'>15</option><option value="all" '+(state.compareLimit==="all"?"selected":"")+'>Tutte</option></select></label><label>SEDE<select id="compareVenue"><option value="all" '+(state.compareVenue==="all"?"selected":"")+'>Casa + trasferta</option><option value="home" '+(state.compareVenue==="home"?"selected":"")+'>Solo casa</option><option value="away" '+(state.compareVenue==="away"?"selected":"")+'>Solo trasferta</option></select></label></div><div class="comparator-hero"><div>'+teamBadge(a)+'<b>'+esc(a)+'</b><small>'+ra.length+' gare</small></div><span>VS</span><div>'+teamBadge(b)+'<b>'+esc(b)+'</b><small>'+rb.length+' gare</small></div></div><div class="panel"><h3>Confronto statistico</h3>'+table(["INDICATORE",esc(a),esc(b)],rows)+'</div><div class="panel"><div class="section-head"><div><h3>Precedenti diretti · H2H</h3><p>'+h2h.length+' incontri trovati nell’archivio della competizione.</p></div></div>'+(h2h.length?'<div class="fixture-list">'+h2h.slice(0,12).map(r=>'<article class="fixture"><div><b>'+esc(r.home)+' – '+esc(r.away)+'</b><small>'+fmtDate(r.date)+'</small></div><strong>'+num(r.ft_home)+' – '+num(r.ft_away)+'</strong></article>').join("")+'</div>':'<div class="empty">Nessun precedente disponibile.</div>')+'</div><p class="small-note">Le medie sono descrittive. I dati non disponibili restano N/D e non vengono sostituiti con zero.</p>';
}


function renderFixtureScout(c){
 return renderTrendFinder(c);
}
function renderPlayerProps(c){
 if(!state.playerPropsIndex&&!state.playerPropsIndexLoading&&!state.playerPropsIndexError){
  c.innerHTML='<div class="section-head"><div><h2>PLAYER PROPS FINDER</h2><p>Statistiche individuali abbinate a mercati e quote reali, quando il fornitore li pubblica.</p></div></div><div class="empty">Caricamento indice giocatori…</div>';
  state.playerPropsIndexLoading=true;
  loadPlayerIndex().then(x=>{state.playerPropsIndex=x}).catch(e=>{state.playerPropsIndexError=e.message}).finally(()=>{state.playerPropsIndexLoading=false;if(state.page==="playerprops")render()});
  return;
 }
 const index=state.playerPropsIndex;
 if(!index){c.innerHTML='<div class="empty">Archivio giocatori non disponibile: '+esc(state.playerPropsIndexError||"errore di caricamento")+'</div><button class="secondary" id="playerPropsIndexReload">Riprova</button>';return}
 const available=Object.entries(index.competitions||{}).filter(([,v])=>v.available).map(([k])=>k).sort((x,y)=>x.localeCompare(y,"it"));
 const selected=state.playerPropsCompetition||"all";
 const compOptions='<option value="all" '+(selected==="all"?"selected":"")+'>Tutte le competizioni con archivio giocatori</option>'+available.map(n=>'<option value="'+esc(n)+'" '+(selected===n?"selected":"")+'>'+esc(n)+'</option>').join("");
 const markets=[["all","Tutti i mercati"],["goals","Gol / marcatore"],["shots","Tiri"],["shots_on_target","Tiri in porta"],["assists","Assist"],["cards","Ammonizioni"],["fouls","Falli commessi"]];
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PLAYER LAB</div><h2>Player Props Finder</h2><p>Incrocia le statistiche recenti dei giocatori con i mercati player props restituiti dal feed quote.</p></div><span class="tag">DATI REALI</span></div>'+
 '<div class="grid player-props-summary"><div class="card"><div class="metric-label">GIOCATORI ARCHIVIATI</div><div class="metric-value">'+available.reduce((n,k)=>n+Number(index.competitions[k].playerCount||0),0).toLocaleString("it-IT")+'</div><div class="metric-foot">Solo competizioni coperte</div></div><div class="card"><div class="metric-label">RELEASE '+esc(index.source||"11footy").toUpperCase()+'</div><div class="metric-value" style="font-size:15px">'+esc(index.release||"N/D")+'</div><div class="metric-foot">'+esc(index.publishedAt||"Data non indicata")+'</div></div><div class="card"><div class="metric-label">AGGIORNAMENTO</div><div class="metric-value">'+(index.fresh===false?"DATI DATATI":"VERIFICARE")+'</div><div class="metric-foot">Età archivio: '+(Number.isFinite(Number(index.ageDays))?Number(index.ageDays).toFixed(1)+" giorni":"N/D")+'</div></div></div>'+
 (index.fresh===false||Number(index.ageDays)>8?'<div class="notice warn">Attenzione: l’archivio giocatori non è aggiornato di recente. Le statistiche individuali sono storiche e non confermano convocazione o titolarità.</div>':'')+
 '<div class="panel player-props-controls"><label>COMPETIZIONE<select id="playerPropsCompetition">'+compOptions+'</select></label><label>MERCATO GIOCATORE<select id="playerPropsMarket">'+markets.map(([v,l])=>'<option value="'+v+'" '+(state.playerPropsMarket===v?"selected":"")+'>'+l+'</option>').join("")+'</select></label><button class="primary" id="loadPlayerProps" '+(state.playerPropsLoading?"disabled":"")+'>'+(state.playerPropsLoading?"Caricamento quote giocatori…":"Cerca player props reali")+'</button><p class="small-note">WINPULSE non crea quote. Se ODSS non pubblica mercati giocatore per una partita, non verrà mostrato alcun prezzo né proposta.</p></div>'+
 '<div id="playerPropsResults">'+(state.playerPropsRenderedHTML||'<div class="empty">Scegli una competizione e premi “Cerca player props reali”.</div>')+'</div>'+
 '<p class="small-note">Fonte statistiche giocatori: '+esc(index.source||"11footy")+'. Le frequenze sono descrittive, non probabilità calibrate.</p>';
}
function renderMatchCenter(c){
 if(!state.matchCenterRows&&!state.matchCenterLoading){
  c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MATCH HUB</div><h2>Match Center</h2><p>Tutte le partite in programma nei prossimi 7 giorni, con accesso alla scheda di analisi completa.</p></div></div><div class="empty">Caricamento calendario aggregato…</div>';
  state.matchCenterLoading=true;
  getAllUpcomingForAuto(Object.keys(COMPS),()=>{},7).then(rows=>{state.matchCenterRows=rows;state.matchCenterError=null}).catch(e=>{state.matchCenterError=e.message}).finally(()=>{state.matchCenterLoading=false;if(state.page==="matchcenter")render()});
  return;
 }
 if(state.matchCenterError){c.innerHTML='<div class="section-head"><div><h2>Match Center</h2></div></div><div class="notice warn">Calendario non disponibile: '+esc(state.matchCenterError)+'</div><button class="secondary" id="matchCenterReload">Riprova</button>';return}
 const all=state.matchCenterRows||[],q=(state.matchCenterSearch||"").trim().toLocaleLowerCase("it");
 const today=romeToday(),days=Math.min(7,Number(state.matchCenterDays)||7),endDate=new Date(today+"T12:00:00");endDate.setDate(endDate.getDate()+days-1);const endKey=endDate.toISOString().slice(0,10);
 const competitions=[...new Set(all.map(x=>x._competition).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"it"));
 const rows=all.filter(x=>dateKey(x.date)>=today&&dateKey(x.date)<=endKey&&(state.matchCenterLeague==="all"||x._competition===state.matchCenterLeague)&&[x.home,x.away,x._competition,x.date].join(" ").toLocaleLowerCase("it").includes(q));
 const visibleRows=rows.slice(0,160);state.matchCenterVisible=visibleRows;
 const byDay=new Map();for(const x of visibleRows){const key=dateKey(x.date);if(!byDay.has(key))byDay.set(key,[]);byDay.get(key).push(x)}
 const list=[...byDay.entries()].map(([day,items])=>'<section class="match-center-day"><div class="match-center-day-title">'+esc(fmtDate(day))+'<span>'+items.length+' partite</span></div><div class="fixture-list">'+items.slice(0,50).map(x=>{const i=state.matchCenterVisible.indexOf(x);return '<article class="fixture match-center-fixture"><div class="match-center-league">'+esc(x._competition)+'</div><div class="fixture-teams"><div class="fixture-side">'+teamBadge(x.home)+'<strong>'+esc(x.home)+'</strong></div><span class="fixture-vs">VS</span><div class="fixture-side">'+teamBadge(x.away)+'<strong>'+esc(x.away)+'</strong></div><small>'+esc(x.time||"Orario N/D")+'</small></div><button class="secondary" data-match-center="'+i+'">Apri analisi →</button></article>'}).join("")+'</div></section>').join("");
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MATCH HUB</div><h2>Match Center</h2><p>Calendario multi-competizione · '+(days===1?"oggi":"prossimi "+days+" giorni")+' · filtra e apri la scheda analitica.</p></div><button class="secondary" id="matchCenterReload">↻ Aggiorna</button></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">PARTITE NEL PERIODO</div><div class="metric-value">'+rows.length+'</div><div class="metric-foot">Dopo i filtri selezionati</div></div><div class="card"><div class="metric-label">COMPETIZIONI DISPONIBILI</div><div class="metric-value">'+competitions.length+'</div><div class="metric-foot">Calendario aggregato</div></div></div>'+
 '<div class="panel match-center-filters"><label>PERIODO<select id="matchCenterDays"><option value="1" '+(days===1?"selected":"")+'>Oggi</option><option value="7" '+(days===7?"selected":"")+'>7 giorni</option></select></label><label>CAMPIONATO<select id="matchCenterLeague"><option value="all">Tutti i campionati</option>'+competitions.map(x=>'<option value="'+esc(x)+'" '+(state.matchCenterLeague===x?"selected":"")+'>'+esc(x)+'</option>').join("")+'</select></label></div>'+
 '<label class="match-center-search"><span>⌕</span><input id="matchCenterSearch" type="search" value="'+esc(state.matchCenterSearch)+'" placeholder="Cerca squadra o campionato…"></label>'+
 (list||'<div class="empty">Nessuna partita corrisponde ai filtri nel periodo selezionato.</div>')+
 '<p class="small-note">Le partite sono quelle pubblicate nel calendario aggregato. Orari e disponibilità possono variare in base alla fonte.</p>';
}
function readSmartAlertRules(){try{const x=JSON.parse(localStorage.getItem("winpulse-smart-alert-rules")||"[]");return Array.isArray(x)?x:[]}catch{return []}}
function readSmartAlertHistory(){try{const x=JSON.parse(localStorage.getItem("winpulse-smart-alert-history")||"[]");return Array.isArray(x)?x:[]}catch{return []}}
function renderSmartAlerts(c){
 const rules=readSmartAlertRules(),history=readSmartAlertHistory();
 const compOptions='<option value="all">Tutti i campionati</option><option value="active">Campionato attivo · '+esc(state.competition)+'</option>'+Object.keys(COMPS).sort((a,b)=>a.localeCompare(b,"it")).map(n=>'<option value="'+esc(n)+'">'+esc(n)+'</option>').join("");
 const marketOptions='<option value="all">Tutti i mercati</option>'+TREND_MARKETS.map(m=>'<option value="'+m.id+'">'+esc(m.label)+'</option>').join("");
 const matches=state.smartAlertMatches||[];
 c.innerHTML=renderPushCard()+'<div class="section-head"><div><div class="auto-kicker">WINPULSE / ALERT ENGINE</div><h2>Avvisi intelligenti</h2><p>Imposta le condizioni statistiche da monitorare sulle partite future.</p></div><span class="tag">'+rules.length+' REGOLE</span></div>'+
 '<div class="notice warn">Le regole personalizzate qui sotto vengono controllate mentre WINPULSE è aperto e sono salvate solo su questo dispositivo. Gli avvisi sulla quota del giorno arrivano invece anche a sito chiuso, con le notifiche qui sopra.</div>'+
 '<div class="panel smart-alert-form"><h3>Crea una regola</h3><div class="smart-alert-grid"><label>COMPETIZIONE<select id="alertCompetition">'+compOptions+'</select></label><label>MERCATO<select id="alertMarket">'+marketOptions+'</select></label><label>FREQUENZA MINIMA<select id="alertThreshold"><option value="60">60%</option><option value="70" selected>70%</option><option value="80">80%</option><option value="90">90%</option></select></label><label>CAMPIONE MINIMO<select id="alertSample"><option value="3">3 partite</option><option value="4" selected>4 partite</option><option value="5">5 partite</option><option value="7">7 partite</option></select></label><label>ULTIME PARTITE<select id="alertHistory"><option value="5">5</option><option value="10" selected>10</option><option value="15">15</option></select></label><label>CONTESTO<select id="alertVenue"><option value="context">Casa / trasferta</option><option value="all">Indipendentemente dalla sede</option></select></label><label>ORIZZONTE<select id="alertHorizon"><option value="7">7 giorni</option></select></label></div><div class="actions"><button class="primary" id="addSmartAlert">+ Salva regola</button><button class="secondary" id="enableSmartNotifications">Attiva notifiche</button><button class="secondary" id="checkSmartAlerts">Controlla adesso</button></div><p class="small-note" id="smartAlertPermission">Permesso notifiche: '+(typeof Notification==="undefined"?"non supportato":Notification.permission)+'</p></div>'+
 '<div class="panel"><div class="section-head"><div><h3>Le tue regole</h3><p>Le regole vengono conservate sul browser e non inviate a un server.</p></div></div>'+(rules.length?'<div class="smart-alert-list">'+rules.map((x,i)=>'<article class="smart-alert-row"><div><b>'+esc(x.marketLabel)+' · '+Number(x.threshold)+'%</b><small>'+esc(x.competitionLabel)+' · '+Number(x.history)+' gare · campione '+Number(x.minSample)+' · '+esc(x.venueLabel)+' · '+Number(x.horizon)+' giorni</small></div><button class="secondary" data-remove-alert="'+i+'">Rimuovi</button></article>').join("")+'</div>':'<div class="empty">Nessuna regola configurata. Creane una per iniziare.</div>')+'</div>'+
 '<div class="panel"><div class="section-head"><div><h3>Partite che soddisfano le regole</h3><p>Ultimo controllo: '+(state.smartAlertLastChecked?new Date(state.smartAlertLastChecked).toLocaleString("it-IT"):"non ancora eseguito")+'</p></div></div>'+(matches.length?'<div class="fixture-list">'+matches.slice(0,40).map(x=>'<article class="fixture"><div><b>'+esc(x.fixture.home)+' – '+esc(x.fixture.away)+'</b><small>'+esc(x.fixture._competition)+' · '+fmtDate(x.fixture.date)+' · '+esc(x.market.label)+'</small></div><span class="tag">'+x.home.pct.toFixed(0)+'% / '+x.away.pct.toFixed(0)+'%</span></article>').join("")+'</div>':'<div class="empty">Nessuna corrispondenza mostrata. Premi “Controlla adesso”.</div>')+'</div>'+
 '<div class="panel"><h3>Ultimi avvisi registrati</h3>'+(history.length?'<div class="smart-alert-list">'+history.slice(0,20).map(x=>'<article class="smart-alert-row"><div><b>'+esc(x.home)+' – '+esc(x.away)+'</b><small>'+esc(x.competition)+' · '+esc(x.market)+' · '+esc(x.date)+' · '+new Date(x.createdAt).toLocaleString("it-IT")+'</small></div><span class="tag">'+Number(x.score).toFixed(0)+'%</span></article>').join("")+'</div>':'<div class="empty">Nessun avviso ancora registrato.</div>')+'</div>';
}
async function checkSmartAlerts(quiet=false){
 const rules=readSmartAlertRules();if(!rules.length){state.smartAlertMatches=[];state.smartAlertLastChecked=Date.now();if(!quiet&&state.page==="alerts")render();return}
 if(state.smartAlertLoading)return;
 state.smartAlertLoading=true;
 try{
  const index=await trendIndex();
  const eligible=Object.entries(index.competitions||{}).filter(([n,m])=>COMPS[n]&&m.available&&m.files?.results&&m.files?.fixtures).map(([n])=>n);
  const names=[...new Set(rules.flatMap(rule=>rule.competition==="all"?eligible:rule.competition==="active"?[state.competition]:[rule.competition]).filter(n=>eligible.includes(n)))];
  const datasets=await trendLoadMany(names);
  const found=[];
  for(const rule of rules){
   const comps=datasets.filter(d=>rule.competition==="all"||d.name===(rule.competition==="active"?state.competition:rule.competition));
   const end=new Date(romeToday()+"T00:00:00Z");end.setUTCDate(end.getUTCDate()+Number(rule.horizon||7));const endKey=end.toISOString().slice(0,10);
   const markets=TREND_MARKETS.filter(m=>rule.market==="all"||m.id===rule.market);
   for(const d of comps)for(const fixture of d.fixtures.filter(f=>dateKey(f.date)<=endKey&&isFutureFixture(f)))for(const market of markets){
    const home=trendStats(d.results,fixture.home,true,market,Number(rule.history||10),rule.venue||"context");
    const away=trendStats(d.results,fixture.away,false,market,Number(rule.history||10),rule.venue||"context");
    if(home.sample<Number(rule.minSample||4)||away.sample<Number(rule.minSample||4)||home.pct===null||away.pct===null)continue;
    if(home.pct>=Number(rule.threshold||70)&&away.pct>=Number(rule.threshold||70))found.push({fixture,market,home,away,score:(home.pct+away.pct)/2,ruleId:rule.id});
   }
  }
  found.sort((a,b)=>b.score-a.score);state.smartAlertMatches=found.slice(0,100);
  const seen=new Set((()=>{try{return JSON.parse(localStorage.getItem("winpulse-smart-alert-seen")||"[]")}catch{return []}})());
  const history=readSmartAlertHistory();const fresh=[];
  for(const item of found){
   const key=[item.fixture._competition,item.fixture.date,item.fixture.home,item.fixture.away,item.market.id].join("|");
   if(seen.has(key))continue;seen.add(key);
   const record={key,home:item.fixture.home,away:item.fixture.away,competition:item.fixture._competition,market:item.market.label,date:item.fixture.date,score:item.score,createdAt:new Date().toISOString()};
   history.unshift(record);fresh.push(record);
  }
  localStorage.setItem("winpulse-smart-alert-seen",JSON.stringify([...seen].slice(-500)));
  localStorage.setItem("winpulse-smart-alert-history",JSON.stringify(history.slice(0,100)));
  if(fresh.length&&typeof Notification!=="undefined"&&Notification.permission==="granted"){
   for(const x of fresh.slice(0,5)){const title="WINPULSE · "+x.market;const body=x.home+" – "+x.away+" · "+x.competition+" · frequenza media "+x.score.toFixed(0)+"%";try{if("serviceWorker"in navigator){navigator.serviceWorker.ready.then(reg=>reg.showNotification(title,{body,tag:x.key,icon:"./icon.svg"})).catch(()=>new Notification(title,{body}))}else new Notification(title,{body})}catch{}}
  }
  state.smartAlertLastChecked=Date.now();
 }catch(error){state.smartAlertError=error.message||"Controllo non riuscito"}
 finally{state.smartAlertLoading=false;if(!quiet&&state.page==="alerts")render()}
}
async function loadPlayerPropsFinder(){
 const box=$("#playerPropsResults"),button=$("#loadPlayerProps");if(!box||state.playerPropsLoading)return;
 const selected=state.playerPropsCompetition==="all"?Object.keys(state.playerPropsIndex?.competitions||{}).filter(n=>state.playerPropsIndex.competitions[n].available):[state.playerPropsCompetition];
 if(!selected.length){box.innerHTML='<div class="empty">Nessuna competizione con archivio giocatori disponibile.</div>';return}
 state.playerPropsLoading=true;state.playerPropsRenderedHTML="";if(button){button.disabled=true;button.textContent="Caricamento feed player props…"}
 box.innerHTML='<div class="empty">Caricamento quote giocatori e incrocio con le statistiche storiche…</div>';
 try{
  const league=selected.length===1?selected[0]:"";
  const data=await fetchOddsPages("player",8,league,60);
  state.marketOdds=data;state.marketOddsContent="player";state.marketOddsFetchedFor=league;state.marketOddsFetchedAt=Date.now();
  await runPlayerMarketAnalysis(selected,box);
 }catch(error){box.innerHTML='<div class="notice warn">Player props non disponibili: '+esc(error.message||"errore feed")+'. Nessun prezzo viene simulato.</div>';state.playerPropsRenderedHTML=box.innerHTML}
 finally{state.playerPropsLoading=false;if(button){button.disabled=false;button.textContent="Cerca player props reali"}}
}


function renderIntelligenceHub(c){
 const fixtures=matchOptions().filter(isFutureFixture),history=state.results||[];
 const markets=[["1","Vittoria casa"],["X","Pareggio"],["2","Vittoria ospite"],["Over 1.5","Over 1.5 gol"],["Over 2.5","Over 2.5 gol"],["Over 3.5","Over 3.5 gol"],["Goal","Entrambe segnano"],["Over 7.5 corner","Over 7.5 corner"],["Over 19.5 tiri","Over 19.5 tiri"],["Over 6.5 tiri in porta","Over 6.5 tiri in porta"],["Over 19.5 falli","Over 19.5 falli"],["Over 2.5 ammonizioni","Over 2.5 ammonizioni"]];
 const selected=state.intelMarket||"Over 2.5",minSample=Number(state.intelMinSample||5),query=(state.intelSearch||"").trim().toLocaleLowerCase("it");
 const rows=fixtures.filter(f=>[f.home,f.away,f._competition].join(" ").toLocaleLowerCase("it").includes(query)).map(f=>{
  const model=estimate(f.home,f.away,history);if(!model.ok)return null;
  const found=model.markets.find(x=>x[0]===selected);if(!found)return null;
  const sample=Number(model.marketSamples?.[selected]??Math.min(...model.sample));
  const homeSample=Number(model.sample?.[0]||0),awaySample=Number(model.sample?.[1]||0);
  const level=sample>=15?"Campione più ampio":sample>=8?"Campione intermedio":"Campione ridotto";
  return{fixture:f,model,prob:found[1],sample,homeSample,awaySample,level};
 }).filter(x=>x&&x.sample>=minSample).sort((a,b)=>b.prob-a.prob);
 state.intelRows=rows;
 const backtest=modelBacktest(history),source=state.sourceStatus||{};
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / UNIFIED INTELLIGENCE</div><h2>WINPULSE Intelligence Hub</h2><p>Un unico punto di accesso a qualità dati, analisi pre-partita, mercati statistici e verifica del modello.</p></div><span class="tag">ORIZZONTE MASSIMO 7 GIORNI</span></div>'+
 '<div class="grid intel-summary"><div class="card"><div class="metric-label">PARTITE NEI PROSSIMI 7 GIORNI</div><div class="metric-value">'+fixtures.length+'</div><div class="metric-foot">Calendario pubblicato · '+esc(state.competition)+'</div></div><div class="card"><div class="metric-label">PARTITE ANALIZZABILI</div><div class="metric-value">'+rows.length+'</div><div class="metric-foot">Con storico e mercato disponibili · filtro minimo '+minSample+'</div></div><div class="card"><div class="metric-label">STORICO MODELLO</div><div class="metric-value">'+backtest.n+'</div><div class="metric-foot">Backtest cronologico · Brier '+(backtest.brier1===null?"N/D":backtest.brier1.toFixed(3))+'</div></div><div class="card"><div class="metric-label">QUALITÀ FONTE SQUADRE</div><div class="metric-value">'+(source.stale||!source.fresh?"DA VERIFICARE":"RECENTE")+'</div><div class="metric-foot">Ultima partita fonte: '+esc(source.latestMatchDate||"N/D")+'</div></div></div>'+
 '<div class="panel"><div class="section-head"><div><h3>Scanner combinato</h3><p>Filtra gli incontri futuri per mercato, squadra e numerosità del campione. Le percentuali sono stime, non livelli di sicurezza.</p></div><span class="tag">DATI DEL CAMPIONATO ATTIVO</span></div><div class="intel-controls"><label>RICERCA SQUADRA<input id="intelSearch" type="search" value="'+esc(state.intelSearch||"")+'" placeholder="Nome squadra…"></label><label>MERCATO<select id="intelMarket">'+markets.map(([v,l])=>'<option value="'+esc(v)+'" '+(v===selected?"selected":"")+'>'+esc(l)+'</option>').join("")+'</select></label><label>CAMPIONE MINIMO<select id="intelMinSample">'+[3,5,8,10,15].map(v=>'<option value="'+v+'" '+(v===minSample?"selected":"")+'>'+v+' partite</option>').join("")+'</select></label></div>'+
 (rows.length?'<div class="table-wrap"><table><thead><tr><th>PARTITA</th><th>DATA</th><th>PROBABILITÀ MODELLO</th><th>CAMPIONE MERCATO</th><th>CASA / TRASFERTA</th><th>QUALITÀ CAMPIONE</th><th></th></tr></thead><tbody>'+rows.slice(0,60).map((x,i)=>'<tr><td><b>'+esc(x.fixture.home)+' – '+esc(x.fixture.away)+'</b></td><td>'+fmtDate(x.fixture.date)+'</td><td><b>'+x.prob.toFixed(1)+'%</b></td><td>'+x.sample+'</td><td>'+x.homeSample+' / '+x.awaySample+'</td><td>'+esc(x.level)+'</td><td><button class="secondary" data-intel-open="'+i+'">Analizza</button> <button class="secondary" data-intel-save="'+i+'">Registra</button></td></tr>').join("")+'</tbody></table></div>':'<div class="empty">Nessun incontro soddisfa i filtri con i dati disponibili. Riduci il campione minimo o cambia mercato. Non vengono creati valori mancanti. Una percentuale elevata con poche osservazioni resta un segnale fragile: controlla sempre il campione casa/trasferta e il backtest.</div>')+'</div>'+
 '<div class="grid"><div class="panel"><h3>Prediction Core</h3><p>Il modello Poisson esistente stima le probabilità gol usando i risultati conclusi in casa e in trasferta. Le metriche vengono mostrate solo se il campione è disponibile.</p><div class="intel-statline"><span>Accuratezza 1X2</span><b>'+(backtest.accuracy===null?"N/D":backtest.accuracy.toFixed(1)+"%")+'</b></div><div class="intel-statline"><span>Brier 1X2</span><b>'+(backtest.brier1===null?"N/D":backtest.brier1.toFixed(3))+'</b></div><div class="intel-statline"><span>Log loss</span><b>'+(backtest.logLoss1===null?"N/D":backtest.logLoss1.toFixed(3))+'</b></div><div class="intel-statline"><span>Brier modello di base</span><b>'+(backtest.baselineBrier===null?"N/D":backtest.baselineBrier.toFixed(3))+'</b></div><div class="intel-statline"><span>Vantaggio Brier sul riferimento</span><b>'+(backtest.brierSkill===null?"N/D":(backtest.brierSkill*100).toFixed(1)+"%")+'</b></div><div class="intel-statline"><span>Errore calibrazione</span><b>'+(backtest.calibrationError===null?"N/D":backtest.calibrationError.toFixed(3))+'</b></div><p class="small-note">La qualità del modello va valutata su un campione ampio e cronologico. Un Brier peggiore del riferimento indica che il modello va rivisto; questi numeri non rappresentano rendimento economico.</p><button class="secondary" data-intel-go="validation">Apri backtest completo</button></div><div class="panel"><h3>Player Intelligence</h3><p>Archivio giocatori e copertura per competizione. I dati individuali non vengono estesi a campionati privi di feed.</p><div id="intelPlayerStatus" class="empty">Controllo archivio giocatori…</div><button class="secondary" data-intel-go="playerintel">Apri statistiche giocatori</button></div></div>'+
 '<div class="panel"><h3>Controlli contestuali non ancora coperti</h3>'+table(["MODULO","STATO","REGOLA WINPULSE"],[["xG / xGA","N/D","Mostrare soltanto quando il fornitore pubblica valori verificabili."],["Formazioni e titolari","N/D","Non dedurre titolari da presenze storiche."],["Infortuni e squalifiche","N/D","Nessuna assenza senza fonte aggiornata."],["Arbitri e statistiche disciplinari","N/D","Nessuna media arbitro senza identificativo e storico."],["Fatigue / giorni di riposo","PARZIALE","Calcolabile solo se calendario storico e date sono completi."]])+'</div>'+
 '<div class="panel"><h3>Data Quality Center</h3><p>Controlli rapidi sulla competizione attiva. Per il quadro di tutte le fonti e dei singoli campionati usa Data Control.</p><div class="intel-statline"><span>Risultati caricati</span><b>'+history.length+'</b></div><div class="intel-statline"><span>Partite con statistiche tiri</span><b>'+history.filter(x=>num(x.home_shots)!==null&&num(x.away_shots)!==null).length+'</b></div><div class="intel-statline"><span>Partite con corner</span><b>'+history.filter(x=>num(x.home_corners)!==null&&num(x.away_corners)!==null).length+'</b></div><div class="intel-statline"><span>Partite con cartellini</span><b>'+history.filter(x=>num(x.home_yellow)!==null&&num(x.away_yellow)!==null).length+'</b></div><button class="secondary" data-intel-go="datacontrol">Apri Data Control</button></div>'+
 '<p class="small-note">WINPULSE Intelligence non assegna una sicurezza artificiale: campione, copertura e freschezza restano separati. xG, formazioni, arbitri e assenze sono N/D quando non esiste una fonte verificata. Le partite future sono limitate ai prossimi 7 giorni.</p>';
 const playerBox=$("#intelPlayerStatus");
 if(playerBox){
  if(state.intelPlayerIndex){const idx=state.intelPlayerIndex,comps=Object.entries(idx.competitions||{}),available=comps.filter(([,v])=>v.available);playerBox.textContent=(idx.source||"Archivio giocatori")+" · "+available.length+"/"+comps.length+" competizioni coperte · "+(idx.fresh===false?"archivio non recente":"freschezza da verificare");}
  else if(!state.intelPlayerLoading){state.intelPlayerLoading=true;loadPlayerIndex().then(idx=>{state.intelPlayerIndex=idx}).catch(err=>{state.intelPlayerError=err.message}).finally(()=>{state.intelPlayerLoading=false;if(state.page==="intelligence")renderIntelligenceHub($("#content"))})}
 }
}
function sheetReliability(n){return n>=8?["solido","sheet-good"]:n>=4?["ridotto","sheet-warn"]:["esplorativo","sheet-low"]}
function renderMarketSheet(match,model){
 const rows=marketSheet(model);
 if(!rows)return '<div class="panel sheet"><h3>Tutte le probabilità</h3><div class="empty">'+esc(model?.reason||"Dati insufficienti per calcolare le probabilità.")+'</div></div>';
 for(const r of rows){let q=null;try{q=bestPriceForMarket(match,r.name)}catch{}r.odd=q?.odd||null;r.bookmaker=q?.bookmaker||"";r.nBook=q?.bookmakerCount||0;r.avgOdd=q?.averageOdd||null;r.fair=r.prob>0?100/r.prob:null}
 const groups=[...new Set(rows.map(r=>r.group))],group=state.sheetGroup&&groups.includes(state.sheetGroup)?state.sheetGroup:"all",min=Number(state.sheetMin??0),hideObvious=state.sheetHideObvious!==false;
 const top=rows.filter(r=>r.prob<=95&&r.group!=="Risultato esatto").sort((a,b)=>b.prob-a.prob).slice(0,5);
 let list=rows.filter(r=>(group==="all"||r.group===group)&&r.prob>=min&&(!hideObvious||r.prob<=95||group!=="all"));
 if(state.sheetSort!=="group")list=list.slice().sort((a,b)=>b.prob-a.prob);
 const fmtOdd=v=>v?Number(v).toFixed(2):"–";
 const row=r=>{const [lab,cls]=sheetReliability(r.sample),inTicket=state.ticket.some(t=>t.home===match.home&&t.away===match.away&&t.market===r.name);
  return '<div class="sheet-row"><div class="sheet-name"><b>'+esc(r.name)+'</b><small>'+esc(r.group)+' · <span class="'+cls+'">campione '+lab+' ('+r.sample+')</span></small></div>'+
  '<div class="sheet-bar"><span style="width:'+r.prob.toFixed(1)+'%"></span><em>'+r.prob.toFixed(1)+'%</em></div>'+
  '<div class="sheet-odds"><span title="Quota equa = 100 / probabilità">equa '+fmtOdd(r.fair)+'</span><span class="'+(r.odd?(r.odd>r.fair?"sheet-good":""):"muted")+'" title="'+esc(bk(r.bookmaker))+'">'+(r.odd?'migliore '+fmtOdd(r.odd):'book –')+'</span>'+(r.odd?'<small class="best-book">'+esc(bk(r.bookmaker||"book"))+(r.nBook>1?' · su '+r.nBook:'')+(r.fair&&r.odd>r.fair?' · sopra la stima +'+((r.odd/r.fair-1)*100).toFixed(0)+'%':'')+'</small>':'')+'</div>'+
  '<button class="sheet-add" aria-label="Aggiungi alla schedina" data-market="'+esc(r.name)+'" data-prob="'+r.prob.toFixed(1)+'" data-odd="'+(r.odd||"")+'" data-book="'+esc(bk(r.bookmaker))+'" '+(inTicket?'disabled':'')+'>'+(inTicket?'✓':'+')+'</button></div>'};
 return '<section class="panel sheet" id="marketSheet"><div class="section-head"><div><div class="auto-kicker">WINPULSE / PROBABILITÀ</div><h3>Tutte le probabilità della partita</h3><p class="small-note">'+rows.length+' mercati calcolati dalla stessa matrice dei risultati esatti (gol attesi '+model.lh.toFixed(2)+' – '+model.la.toFixed(2)+'). Corner, tiri e cartellini usano le frequenze storiche.</p>'+(model.market?'<div class="market-mix"><span>🧠 Modello <b>'+model.modelLh.toFixed(2)+' – '+model.modelLa.toFixed(2)+'</b></span><span>📈 Mercato <b>'+model.market.lh.toFixed(2)+' – '+model.market.la.toFixed(2)+'</b>'+(model.market.books?' · '+model.market.books+' bookmaker':'')+'</span><span>⚖️ Usato <b>'+model.lh.toFixed(2)+' – '+model.la.toFixed(2)+'</b> ('+Math.round(model.market.weight*100)+'% mercato)</span></div><p class="small-note">Le quote dei bookmaker contengono informazioni che le statistiche non vedono (infortuni, notizie, soldi giocati): per questo le probabilità uniscono modello e mercato. Mercato 1X2: '+(100*model.market.p1).toFixed(0)+'% · '+(100*model.market.px).toFixed(0)+'% · '+(100*model.market.p2).toFixed(0)+'%.</p>':'<p class="small-note">Quote di mercato non disponibili per questa partita: probabilità dal solo modello statistico.</p>')+'</div></div>'+
 (top[0]?(()=>{let why=[];try{why=explainPick(match,model,top[0].name,state.results,top[0].prob)}catch{}return why.length?'<details class="why why-top"><summary>Perché '+esc(top[0].name)+' è la più probabile?</summary><ul>'+why.map(x=>'<li>'+esc(x)+'</li>').join("")+'</ul></details>':''})():'')+'<div class="sheet-top">'+top.map((r,i)=>'<div class="sheet-pick"><span>#'+(i+1)+' PIÙ PROBABILE</span><b>'+esc(r.name)+'</b><strong>'+r.prob.toFixed(0)+'%</strong><small>'+(r.odd?'quota '+fmtOdd(r.odd):'quota equa '+fmtOdd(r.fair))+'</small></div>').join("")+'</div>'+
 '<div class="sheet-controls"><div class="sheet-chips"><button class="'+(group==="all"?"on":"")+'" data-sheet-group="all">Tutti</button>'+groups.map(g=>'<button class="'+(g===group?"on":"")+'" data-sheet-group="'+esc(g)+'">'+esc(g)+'</button>').join("")+'</div>'+
 '<div class="sheet-filters"><label>PROBABILITÀ MINIMA<select id="sheetMin">'+[0,40,50,60,70,80].map(v=>'<option value="'+v+'" '+(v===min?"selected":"")+'>'+(v?v+"%":"Tutte")+'</option>').join("")+'</select></label>'+
 '<label>ORDINE<select id="sheetSort"><option value="prob" '+(state.sheetSort!=="group"?"selected":"")+'>Più probabili</option><option value="group" '+(state.sheetSort==="group"?"selected":"")+'>Per gruppo</option></select></label>'+
 '<label class="sheet-check"><input type="checkbox" id="sheetHide" '+(hideObvious?"checked":"")+'> Nascondi giocate oltre 95%</label></div></div>'+
 '<div class="sheet-list">'+(list.length?(state.sheetShowAll||group!=="all"?list:list.slice(0,25)).map(row).join(""):'<div class="empty">Nessun mercato con questi filtri.</div>')+'</div>'+(group==="all"&&!state.sheetShowAll&&list.length>25?'<button class="secondary sheet-more" data-sheet-more="1">Mostra tutti i '+list.length+' mercati</button>':'')+
 '<p class="small-note">"Equa" è la quota che corrisponde alla probabilità stimata: se la quota del bookmaker è più alta viene evidenziata in verde. Il campione indica quante partite reggono la stima; sotto 4 la percentuale è solo indicativa. Nessuna stima è una garanzia.</p></section>';
}
function bindMarketSheet(){
 const box=document.getElementById("marketSheet");if(!box||box.dataset.bound)return;box.dataset.bound="1";
 box.addEventListener("click",e=>{
  const chip=e.target.closest("[data-sheet-group]");if(chip){state.sheetGroup=chip.dataset.sheetGroup;render();return}
  if(e.target.closest("[data-sheet-more]")){state.sheetShowAll=true;render();return}
  const add=e.target.closest(".sheet-add");
  if(add&&state.selected){const m=state.selected;if(!state.ticket.some(t=>t.home===m.home&&t.away===m.away&&t.market===add.dataset.market)){state.ticket.push({home:m.home,away:m.away,date:m.date||"",competition:m._competition||state.competition,market:add.dataset.market,prob:Number(add.dataset.prob),odd:add.dataset.odd||"",bookmaker:add.dataset.book||""});persistTicket()}add.textContent="✓";add.disabled=true}
 });
 box.addEventListener("change",e=>{
  if(e.target.id==="sheetMin")state.sheetMin=Number(e.target.value);
  else if(e.target.id==="sheetSort")state.sheetSort=e.target.value;
  else if(e.target.id==="sheetHide")state.sheetHideObvious=e.target.checked;
  else return;
  render();
 });
}
// ===== Probabilità giocatori (dati PitchAPI, partita per partita) =====
const PITCH_COMP_ALIAS={"Primeira Liga":"Liga Portugal","Portugal · Liga Portugal":"Liga Portugal"};
function pitchTeamKey(v){return String(v||"").normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase().replace(/\b(fc|cf|ac|as|ss|sc|afc|ssc|calcio|club|de|cd|ud|rc|sv|vfl|vfb|tsg|1\.)\b/g,"").replace(/[^a-z0-9]/g,"")}
const PITCH_TEAM_ALIAS={"bayernmunich":"Bayern München","fccologne":"1. FC Köln","cologne":"1. FC Köln","staderennais":"Rennes","deportivo":"Deportivo A Coruña","deportivolacoruna":"Deportivo A Coruña","olympiquelyonnais":"Lyon","olympiquemarseille":"Marseille","unionsaintgilloise":"Union St.Gilloise","sportinglisbon":"Sporting CP","spartaprague":"Sparta Prague","psg":"Paris Saint-Germain"};
// Exact name first, then a known alias, then a unique partial match (avoids Paris FC ↔ PSG mix-ups).
function pitchFindTeam(team,squads){
 const k=pitchTeamKey(team),exact=squads.find(s=>pitchTeamKey(s)===k);if(exact)return exact;
 const alias=PITCH_TEAM_ALIAS[k];if(alias&&squads.includes(alias))return alias;
 const partial=squads.filter(s=>pitchSameTeam(s,team));return partial.length===1?partial[0]:null;
}
function pitchSameTeam(a,b){const x=pitchTeamKey(a),y=pitchTeamKey(b);return !!x&&!!y&&(x===y||(Math.min(x.length,y.length)>=4&&(x.includes(y)||y.includes(x))))}
function loadPitchPlayers(comp){
 state.pitchPlayers=state.pitchPlayers||{};
 const key=PITCH_COMP_ALIAS[comp]||comp;
 if(state.pitchPlayers[key])return state.pitchPlayers[key];
 state.pitchPlayers[key]={loading:true};
 (async()=>{
  try{
   const idx=await fetch("./data/players/pitchapi-index.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("indice giocatori non disponibile");return r.json()});
   const entry=idx.competitions?.[key];
   if(!entry?.file)throw Error("nessun archivio giocatori per "+key);
   const data=await fetch("./data/players/"+encodeURIComponent(entry.file),{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("archivio giocatori non disponibile");return r.json()});
   state.pitchPlayers[key]={data,latest:entry.latestMatchDate||data.latestMatchDate||null};
  }catch(e){state.pitchPlayers[key]={error:e.message}}
  if(state.page==="analysis"||state.page==="lineups")render();
 })();
 return state.pitchPlayers[key];
}
function poissonAtLeast(lambda,k){if(!(lambda>0))return 0;let cdf=0,term=Math.exp(-lambda);for(let i=0;i<k;i++){cdf+=term;term*=lambda/(i+1)}return Math.max(0,Math.min(1,1-cdf))}
// Team scoring context: expected goals in this match vs the team's season average.
function teamGoalFactor(team,lambda,home){
 const rows=state.results.filter(r=>played(r)&&(r.home===team||r.away===team));
 if(rows.length<3||!(lambda>0))return 1;
 const avg=rows.reduce((s,r)=>s+num(r.home===team?r.ft_home:r.ft_away),0)/rows.length;
 return avg>0?Math.max(.6,Math.min(1.6,lambda/avg)):1;
}
const PLAYER_MARKETS=[
 {id:"goal",label:"Segna",metric:"Gol",k:1,ctx:true},
 {id:"ga",label:"Gol o assist",metric:null,k:1,ctx:true},
 {id:"shot1",label:"Tiri 1+",metric:"Tiri",k:1,ctx:true},
 {id:"shot2",label:"Tiri 2+",metric:"Tiri",k:2,ctx:true},
 {id:"sot1",label:"In porta 1+",metric:"Tiri in porta",k:1,ctx:true},
 {id:"foul1",label:"Falli 1+",metric:"Falli commessi",k:1,ctx:false},
 {id:"foul2",label:"Falli 2+",metric:"Falli commessi",k:2,ctx:false},
 {id:"assist",label:"Assist",metric:"Assist",k:1,ctx:true}
];
function playerPriors(players){
 const out={};
 for(const name of ["Gol","Assist","Tiri","Tiri in porta","Falli commessi"]){let tot=0,min=0;for(const p of players){const m=p.stagione?.[name];if(m&&Number.isFinite(Number(m.totale))&&p.minuti>0){tot+=Number(m.totale);min+=Number(p.minuti)}}out[name]=min>0?tot/min*90:null}
 return out;
}
function playerMarketProb(p,mk,factor,priors={}){
 const minutes=Math.max(10,Math.min(95,Number(p.minutiMedia)||0)),scale=minutes/90;
 const rate=name=>{const m=p.stagione?.[name];if(!m||!Number.isFinite(Number(m.per90)))return null;
  // few matches → pull the rate toward the competition average (4 pseudo-matches)
  const n=Number(m.campione)||0,prior=priors[name];return prior==null?Number(m.per90):(Number(m.per90)*n+prior*4)/(n+4)};
 if(mk.id==="ga"){const g=rate("Gol"),a=rate("Assist");if(g===null&&a===null)return null;return poissonAtLeast(((g||0)+(a||0))*scale*factor,1)}
 const r=rate(mk.metric);if(r===null)return null;
 return poissonAtLeast(r*scale*(mk.ctx?factor:1),mk.k);
}
function playerRecentHits(p,mk){
 if(mk.id==="ga"){const g=p.stagione?.Gol?.ultimiValori||[],a=p.stagione?.Assist?.ultimiValori||[];const n=Math.min(g.length,a.length);if(!n)return null;let h=0;for(let i=0;i<n;i++)if((g[i]||0)+(a[i]||0)>=1)h++;return [h,n]}
 const v=p.stagione?.[mk.metric]?.ultimiValori;if(!v?.length)return null;return [v.filter(x=>x>=mk.k).length,v.length];
}
function renderMatchPlayerProps(match,model){
 const comp=match._competition||state.competition,feed=loadPitchPlayers(comp);
 const head='<section class="panel sheet" id="playerSheet"><div class="section-head"><div><div class="auto-kicker">WINPULSE / GIOCATORI</div><h3>Probabilità dei giocatori</h3>';
 if(!feed||feed.loading)return head+'<p class="small-note">Caricamento statistiche giocatori…</p></div></div></section>';
 if(feed.error)return head+'<p class="small-note">Statistiche giocatori non disponibili per questa competizione: '+esc(feed.error)+'. Sono coperti i 5 maggiori campionati, Eredivisie, Portogallo e le coppe europee.</p></div></div></section>';
 const all=feed.data.players||[],latest=feed.latest?new Date(feed.latest):null;
 const recent=p=>!latest||!p.ultimaPresenza||(latest-new Date(p.ultimaPresenza))/86400000<=35;
 const sides=[[match.home,model?.ok?teamGoalFactor(match.home,model.lh):1],[match.away,model?.ok?teamGoalFactor(match.away,model.la):1]];
 const priors=feed.priors||(feed.priors=playerPriors(all));
 const mkId=PLAYER_MARKETS.some(m=>m.id===state.playerMarket)?state.playerMarket:"goal",mk=PLAYER_MARKETS.find(m=>m.id===mkId);
 const up=upcomingFor(match);
 const blocks=sides.map(([team,factor],si)=>{
  const lu=lineupStatus(up,si?"away":"home");
  const squadName=pitchFindTeam(team,feed.squads||(feed.squads=[...new Set(all.map(p=>p.squadra))]));
  const squad=squadName?all.filter(p=>p.squadra===squadName&&p.presenze>=3&&(p.minutiMedia||0)>=25&&recent(p)):[];
  const pool=lu?squad.filter(p=>lu.starters.has(p.id)||lu.subs.has(p.id)):squad;
  const rows=pool.map(p=>{const bench=lu&&!lu.starters.has(p.id),pp=bench?{...p,minutiMedia:Math.min(25,p.minutiMedia||25)}:p;return {p,bench,role:lu?(bench?"panchina":"titolare"):null,prob:playerMarketProb(pp,mk,factor,priors),hits:playerRecentHits(p,mk)}}).filter(x=>x.prob!==null).sort((a,b)=>b.prob-a.prob).slice(0,10);
  return {team,factor,rows,found:squad.length};
 });
 if(blocks.every(b=>!b.found))return head+'<p class="small-note">Nessun giocatore trovato per '+esc(match.home)+' e '+esc(match.away)+' nell\'archivio '+esc(comp)+' (nomi squadra diversi o squadra non coperta).</p></div></div></section>';
 const label=mk.label;
 const playerRow=(x,team)=>{const pct=100*x.prob,mkName=x.p.nome+" · "+label,inTicket=state.ticket.some(t=>t.home===match.home&&t.away===match.away&&t.market===mkName),[lab,cls]=sheetReliability(x.p.presenze);
  return '<div class="sheet-row"><div class="sheet-name"><b>'+esc(x.p.nome)+'</b><small>'+(x.role?'<span class="'+(x.bench?'sheet-warn':'sheet-good')+'">'+x.role+'</span> · ':'')+Math.round(x.p.minutiMedia||0)+'′ medi · '+x.p.presenze+' presenze · <span class="'+cls+'">'+lab+'</span>'+(x.hits?' · ultime '+x.hits[1]+': '+x.hits[0]+'/'+x.hits[1]:'')+'</small></div>'+
  '<div class="sheet-bar"><span style="width:'+pct.toFixed(1)+'%"></span><em>'+pct.toFixed(1)+'%</em></div>'+
  '<div class="sheet-odds"><span>equa '+(x.prob>0?(1/x.prob).toFixed(2):"–")+'</span></div>'+
  '<button class="sheet-add player-add" aria-label="Aggiungi alla schedina" data-market="'+esc(mkName)+'" data-prob="'+pct.toFixed(1)+'" '+(inTicket?'disabled':'')+'>'+(inTicket?'✓':'+')+'</button></div>'};
 return head+'<p class="small-note">Statistiche partita per partita da PitchAPI (aggiornate al '+(feed.latest?fmtDate(feed.latest):"N/D")+'), adattate ai minuti medi e ai gol attesi della squadra in questa partita. I titolari non sono ancora noti: un giocatore in panchina rende la stima non valida.</p></div></div>'+
 '<div class="sheet-chips">'+PLAYER_MARKETS.map(m=>'<button class="'+(m.id===mkId?"on":"")+'" data-player-market="'+m.id+'">'+esc(m.label)+'</button>').join("")+'</div>'+
 blocks.map(b=>'<h4 class="player-team">'+teamBadge(b.team)+' '+esc(b.team)+(b.factor!==1?' <small>contesto gol ×'+b.factor.toFixed(2)+'</small>':'')+'</h4><div class="sheet-list">'+(b.rows.length?b.rows.map(x=>playerRow(x,b.team)).join(""):'<div class="empty">Dati giocatori non disponibili per questa squadra.</div>')+'</div>').join("")+
 '<p class="small-note">Cartellini: la fonte gratuita non fornisce le ammonizioni dei singoli giocatori, per ora vedi i falli commessi.</p></section>';
}
function bindPlayerSheet(){
 const box=document.getElementById("playerSheet");if(!box||box.dataset.bound)return;box.dataset.bound="1";
 box.addEventListener("click",e=>{
  const chip=e.target.closest("[data-player-market]");if(chip){state.playerMarket=chip.dataset.playerMarket;render();return}
  const add=e.target.closest(".player-add");
  if(add&&state.selected){const m=state.selected;if(!state.ticket.some(t=>t.home===m.home&&t.away===m.away&&t.market===add.dataset.market)){state.ticket.push({home:m.home,away:m.away,date:m.date||"",competition:m._competition||state.competition,market:add.dataset.market,prob:Number(add.dataset.prob),odd:"",bookmaker:""});persistTicket()}add.textContent="✓";add.disabled=true}
 });
}
// ===== Arbitro: profilo cartellini/falli e mercati ammonizioni corretti =====
function compArchiveSlug(comp){const s=COMPS[comp];return s?String(s).replace(/^[A-Z]{3,4}_\d+_/,""):null}
function loadRefereeArchive(comp){
 state.refArchive=state.refArchive||{};
 const slug=compArchiveSlug(comp);if(!slug)return {error:"competizione non coperta"};
 if(state.refArchive[slug])return state.refArchive[slug];
 state.refArchive[slug]={loading:true};
 fetch("./data/matches/"+encodeURIComponent(slug)+".json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("archivio arbitri non disponibile");return r.json()}).then(d=>{
  const refs=new Map();let lgY=0,lgF=0,lgN=0,last="";
  for(const m of d.matches||[]){
   if(m.status!=="played"||!Array.isArray(m.teamStats)||m.teamStats.length<2)continue;
   const y=m.teamStats.map(t=>num(t.yellow_cards)),f=m.teamStats.map(t=>num(t.fouls)),rc=m.teamStats.map(t=>num(t.red_cards));
   if(y.some(v=>v===null))continue;
   const Y=y[0]+y[1],F=f.every(v=>v!==null)?f[0]+f[1]:null,RC=rc.every(v=>v!==null)?rc[0]+rc[1]:0;
   lgY+=Y;lgN++;if(F!==null)lgF+=F;
   if(String(m.date||"")>last)last=String(m.date).slice(0,10);
   const name=String(m.referee||"").trim();if(!name)continue;
   const r=refs.get(name)||{name,n:0,y:0,f:0,fn:0,red:0};r.n++;r.y+=Y;if(F!==null){r.f+=F;r.fn++}r.red+=RC;refs.set(name,r);
  }
  state.refArchive[slug]={raw:(d.matches||[]).map(m=>({date:m.date,home:m.home,away:m.away,status:m.status,score:m.score})),refs:[...refs.values()].sort((a,b)=>b.n-a.n||a.name.localeCompare(b.name)),leagueY:lgN?lgY/lgN:null,leagueF:lgN?lgF/lgN:null,leagueN:lgN,last};
 }).catch(e=>{state.refArchive[slug]={error:e.message}}).finally(()=>{if(state.page==="analysis")render()});
 return state.refArchive[slug];
}
// Expected total yellow cards from the two teams' recent matches (both teams' cards in each game).
function teamsExpectedYellows(home,away,history=state.results){
 const tot=r=>{const a=num(r.home_yellow),b=num(r.away_yellow);return a===null||b===null?null:a+b};
 const side=t=>{const v=history.filter(r=>played(r)&&(r.home===t||r.away===t)).map(tot).filter(x=>x!==null);return v.length?{avg:v.reduce((s,x)=>s+x,0)/v.length,n:v.length}:null};
 const h=side(home),a=side(away);if(!h||!a)return null;return {lambda:(h.avg+a.avg)/2,n:Math.min(h.n,a.n)};
}
function renderRefereePanel(match){
 const comp=match._competition||state.competition,arch=loadRefereeArchive(comp);
 const head='<section class="panel sheet" id="refPanel"><div class="section-head"><div><div class="auto-kicker">WINPULSE / ARBITRO</div><h3>Arbitro e cartellini</h3>';
 if(arch.loading)return head+'<p class="small-note">Caricamento archivio arbitri…</p></div></div></section>';
 if(arch.error||!arch.refs?.length)return head+'<p class="small-note">Statistiche arbitri non disponibili per '+esc(comp)+'.</p></div></div></section>';
 const key=match.home+"|"+match.away,designated=upcomingFor(match)?.referee||"",chosen=(state.refChoice||{})[key]??designated,ref=arch.refs.find(r=>r.name===chosen);
 const teams=teamsExpectedYellows(match.home,match.away);
 const K=5,lgY=arch.leagueY||4,refY=ref?(ref.y+K*lgY)/(ref.n+K):null,factor=ref?refY/lgY:1;
 const lam0=teams?teams.lambda:lgY,lam=lam0*factor;
 const lines=[2.5,3.5,4.5,5.5,6.5];
 const rows=lines.map(l=>{const p0=100*poissonAtLeast(lam0,Math.ceil(l)),p1=100*poissonAtLeast(lam,Math.ceil(l));return '<tr><td>Over '+l+' ammonizioni</td><td>'+p0.toFixed(0)+'%</td><td><b>'+(ref?p1.toFixed(0)+'%':'–')+'</b></td><td>'+(ref?(100-p1).toFixed(0)+'%':(100-p0).toFixed(0)+'%')+'</td></tr>'}).join("");
 const opts='<option value="">— Scegli l\'arbitro designato —</option>'+(designated&&!arch.refs.some(r=>r.name===designated)?'<option value="'+esc(designated)+'" '+(chosen===designated?'selected':'')+'>'+esc(designated)+' · designato (nessuno storico)</option>':'')+arch.refs.filter(r=>r.n>=2).map(r=>'<option value="'+esc(r.name)+'" '+(r.name===chosen?'selected':'')+'>'+esc(r.name)+' · '+r.n+' gare · '+(r.y/r.n).toFixed(1)+' gialli</option>').join("");
 const card=ref?'<div class="grid ref-grid"><div class="card"><div class="metric-label">GIALLI A PARTITA</div><div class="metric-value">'+(ref.y/ref.n).toFixed(2)+'</div><div class="metric-foot">media campionato '+lgY.toFixed(2)+'</div></div><div class="card"><div class="metric-label">FALLI A PARTITA</div><div class="metric-value">'+(ref.fn?(ref.f/ref.fn).toFixed(1):"N/D")+'</div><div class="metric-foot">media campionato '+(arch.leagueF?arch.leagueF.toFixed(1):"N/D")+'</div></div><div class="card"><div class="metric-label">ROSSI</div><div class="metric-value">'+ref.red+'</div><div class="metric-foot">in '+ref.n+' gare</div></div><div class="card"><div class="metric-label">EFFETTO ARBITRO</div><div class="metric-value">'+(factor>=1?"+":"")+((factor-1)*100).toFixed(0)+'%</div><div class="metric-foot">sui cartellini attesi</div></div></div>':'';
 return head+'<p class="small-note">Le designazioni arbitrali escono di solito 1–2 giorni prima della partita: scegli l\'arbitro e le probabilità dei cartellini si aggiornano. Profili calcolati su '+arch.leagueN+' partite (dati fino al '+fmtDate(arch.last)+').</p></div></div>'+
 '<label class="event-comp">ARBITRO<select id="refSelect">'+opts+'</select></label>'+card+
 '<div class="table-wrap"><table class="ref-table"><thead><tr><th>Mercato</th><th>Solo squadre</th><th>Con arbitro</th><th>Under</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+
 '<p class="small-note">Cartellini attesi: '+lam0.toFixed(2)+(teams?' (dalle ultime '+teams.n+' gare delle due squadre)':' (media campionato)')+(ref?' → '+lam.toFixed(2)+' con '+esc(ref.name):'')+'. L\'effetto arbitro è ridotto verso la media quando ha diretto poche partite.</p></section>';
}
function bindRefereePanel(){
 const box=document.getElementById("refPanel");if(!box||box.dataset.bound)return;box.dataset.bound="1";
 box.addEventListener("change",e=>{if(e.target.id!=="refSelect"||!state.selected)return;state.refChoice=state.refChoice||{};state.refChoice[state.selected.home+"|"+state.selected.away]=e.target.value;render()});
}
// ===== Testa a testa =====
function renderHeadToHead(match){
 const seen=new Set(),games=[];
 for(const r of state.results||[]){if(!played(r))continue;const same=(r.home===match.home&&r.away===match.away)||(r.home===match.away&&r.away===match.home);if(!same)continue;const k=dateKey(r.date)+r.home+r.away;if(seen.has(k))continue;seen.add(k);games.push({date:r.date,home:r.home,away:r.away,h:num(r.ft_home),a:num(r.ft_away)})}
 const arch=state.refArchive?.[compArchiveSlug(match._competition||state.competition)];
 if(arch?.raw)for(const m of arch.raw){const same=(m.home===match.home&&m.away===match.away)||(m.home===match.away&&m.away===match.home);if(!same||m.status!=="played"||!m.score)continue;const k=String(m.date).slice(0,10)+m.home+m.away;if(seen.has(k))continue;seen.add(k);games.push({date:m.date,home:m.home,away:m.away,h:m.score[0],a:m.score[1]})}
 games.sort((x,y)=>String(y.date).localeCompare(String(x.date)));
 if(!games.length)return '<section class="panel"><h3>Testa a testa</h3><p class="small-note">Nessun precedente tra '+esc(match.home)+' e '+esc(match.away)+' negli archivi disponibili (stagione in corso).</p></section>';
 let w=0,d=0,l=0,g=0,gg=0,o25=0;for(const x of games){const hm=x.home===match.home?x.h:x.a,aw=x.home===match.home?x.a:x.h;if(hm>aw)w++;else if(hm===aw)d++;else l++;g+=x.h+x.a;if(x.h>0&&x.a>0)gg++;if(x.h+x.a>2)o25++}
 return '<section class="panel"><div class="section-head"><div><div class="auto-kicker">WINPULSE / PRECEDENTI</div><h3>Testa a testa</h3></div></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">'+esc(match.home)+'</div><div class="metric-value">'+w+'</div><div class="metric-foot">vittorie</div></div><div class="card"><div class="metric-label">PAREGGI</div><div class="metric-value">'+d+'</div></div><div class="card"><div class="metric-label">'+esc(match.away)+'</div><div class="metric-value">'+l+'</div><div class="metric-foot">vittorie</div></div><div class="card"><div class="metric-label">GOL MEDI</div><div class="metric-value">'+(g/games.length).toFixed(1)+'</div><div class="metric-foot">Goal '+gg+'/'+games.length+' · Over 2.5 '+o25+'/'+games.length+'</div></div></div>'+
 '<div class="fixture-list">'+games.slice(0,8).map(x=>'<div class="fixture" style="display:flex"><span><b>'+esc(x.home)+' '+x.h+' – '+x.a+' '+esc(x.away)+'</b><small>'+fmtDate(x.date)+'</small></span></div>').join("")+'</div>'+
 '<p class="small-note">Con pochi precedenti il testa a testa è solo un\'indicazione: il modello non lo usa direttamente perché squadre e allenatori cambiano.</p></section>';
}
// ===== Schedina intelligente (punto 7) + Le mie statistiche (punto 8) =====
// Mercati selezionabili nel Generatore: nome esatto oppure famiglia di mercati.
const SMART_MARKET_FILTERS=[
 ["1T Over 0.5","1T Over 0.5"],["1T Over 1.5","1T Over 1.5"],["1T Goal","1T Goal"],["1T","Tutto il 1° tempo",c=>c.group==="1° tempo"],
 ["2T Over 0.5","2T Over 0.5"],["2T Over 1.5","2T Over 1.5"],["2T","Tutto il 2° tempo",c=>c.group==="2° tempo"],
 ["Over 1.5","Over 1.5"],["Over 2.5","Over 2.5"],["Over 3.5","Over 3.5"],["OVER","Tutti gli Over finali",c=>/^Over \d\.5$/.test(c.market)],
 ["Under 2.5","Under 2.5"],["Under 3.5","Under 3.5"],["UNDER","Tutti gli Under finali",c=>/^Under \d\.5$/.test(c.market)],
 ["Goal","Goal"],["No Goal","No Goal"],
 ["1","1"],["X","X"],["2","2"],["1X","1X"],["X2","X2"],["12","12"],
 ["MULTI","Multigol",c=>c.group==="Multigol"],["SQUADRE","Gol di una squadra",c=>c.group==="Gol squadre"],["COMBO","Combo (esito + gol)",c=>c.group==="Combo"]
];
window.SMART_MARKET_FILTERS_KEYS=SMART_MARKET_FILTERS.map(x=>x[0]);
function smartMarketOk(c,sel){if(!sel?.length)return true;return SMART_MARKET_FILTERS.some(([k,,fn])=>sel.includes(k)&&(fn?fn(c):c.market===k))}
const SMART_TOP_COMPS=["Serie A","Premier League","La Liga","Bundesliga","Ligue 1","Champions League","Europa League","Conference League","Eredivisie","Primeira Liga","Serie B","Championship"];
async function loadResultsFor(comp){
 const key=comp+":results";if(state.cache[key])return state.cache[key];
 const slug=COMPS[comp];if(!slug)return [];
 const res=await fetch(`${ROOT}/${slug}/results_2627.csv`,{cache:"no-cache"});if(!res.ok)return [];
 const rows=csv(await res.text());state.cache[key]=rows;return rows;
}
// Market name -> did it win with final score (h,a) and half-time (h1,a1)? null when it cannot be judged.
function settleMarket(name,h,a,h1=null,a1=null){
 name=String(name).trim();
 if(name.includes(" + "))return name.split(" + ").map(p=>settleMarket(p,h,a,h1,a1)).reduce((x,y)=>x===null||y===null?null:x&&y,true);
 let m;
 if((m=name.match(/^(1T|2T) (.+)$/))){if(h1===null||a1===null)return null;return m[1]==="1T"?settleMarket(m[2],h1,a1):settleMarket(m[2],h-h1,a-a1)}
 const t=h+a;
 const simple={"1":h>a,"X":h===a,"2":h<a,"1X":h>=a,"X2":h<=a,"12":h!==a,"Goal":h>0&&a>0,"No Goal":!(h>0&&a>0),"Pari":t%2===0,"Dispari":t%2===1,"Casa vince a zero":h>a&&a===0,"Ospite vince a zero":a>h&&h===0};
 if(name in simple)return simple[name];
 if((m=name.match(/^(Over|Under) ([\d.]+)$/)))return m[1]==="Over"?t>+m[2]:t<+m[2];
 if((m=name.match(/^(Over|Under) ([\d.]+) gol (casa|ospite)$/))){const g=m[3]==="casa"?h:a;return m[1]==="Over"?g>+m[2]:g<+m[2]}
 if((m=name.match(/^Multigol (casa|ospite) (\d+)-(\d+)$/))){const g=m[1]==="casa"?h:a;return g>=+m[2]&&g<=+m[3]}
 if((m=name.match(/^Multigol (\d+)-(\d+)$/)))return t>=+m[1]&&t<=+m[2];
 if((m=name.match(/^Risultato esatto (\d+)-(\d+)$/)))return h===+m[1]&&a===+m[2];
 if((m=name.match(/^Handicap casa ([+-]\d+) · (1|X|2)$/))){const d=h+Number(m[1])-a;return m[2]==="1"?d>0:m[2]==="X"?d===0:d<0}
 if(name==="Più gol nel 1° tempo"||name==="Più gol nel 2° tempo"||name==="Stessi gol nei due tempi"||name==="Gol in entrambi i tempi"){if(h1===null)return null;const f=h1+a1,s=t-f;return name==="Più gol nel 1° tempo"?f>s:name==="Più gol nel 2° tempo"?s>f:name==="Stessi gol nei due tempi"?f===s:f>0&&s>0}
 return null;
}
// Generatore: la probabilità viene al 100% dalle statistiche delle squadre (gol e xG casa/trasferta, forma recente pesata,
// medie del campionato, corner/tiri/cartellini). Le quote non entrano nel calcolo: servono solo a mostrare il prezzo.
// Per le partite in arrivo (opts.adjust) i gol attesi si correggono con formazioni probabili/ufficiali (titolari assenti) e stanchezza.
function smartCandidates(fixture,history,opts){
 const base=estimate(fixture.home,fixture.away,history);if(!base.ok)return [];
 let model=base;if(opts.adjust){try{model=absenceAdjust(fixture,base)||base}catch{model=base}}
 const rows=marketSheet(model)||[];
 const out=[];
 for(const r of rows){
  if(["Risultato esatto","Corner, tiri e cartellini"].includes(r.group))continue;
  if(r.prob<opts.minProb||r.prob>97||!(r.prob>0))continue;
  let q=null;try{q=bestPriceForMarket(fixture,r.name)}catch{}
  const real=q?.odd>1?q.odd:null;
  if(opts.realOnly&&!real)continue;
  const odd=real||Math.max(1.01,+(100/r.prob*0.93).toFixed(2));
  if(odd<1.03)continue;
  out.push({fixture,market:r.name,group:r.group,prob:r.prob,odd,real:!!real,bookmaker:q?.bookmaker||"",nBook:q?.bookmakerCount||0,avgOdd:q?.averageOdd||null,sample:r.sample,model,history});
 }
 return out.sort((x,y)=>y.prob-x.prob).slice(0,opts.all?999:14);
}
// Pick at most one market per match maximising the joint probability while the total odd stays within ±10% of the target.
// Pareto: per ogni partita tengo solo le giocate "efficienti" (a parità di quota la più probabile), su tutta la gamma di quote.
function slipFront(cands){
 const xs=cands.filter(c=>c.odd>=1.03&&c.prob>0).sort((a,b)=>a.odd-b.odd||b.prob-a.prob),out=[];let bestProb=-1;
 for(let i=xs.length-1;i>=0;i--){if(xs[i].prob>bestProb){out.push(xs[i]);bestProb=xs[i].prob}}
 out.reverse();if(out.length<=10)return out;
 const keep=[];for(let i=0;i<10;i++)keep.push(out[Math.round(i*(out.length-1)/9)]);return [...new Set(keep)];
}
// Sceglie al massimo una giocata per partita: massima probabilità complessiva con quota totale entro ±10% dell'obiettivo
// (non deve fare per forza la quota esatta: dentro il margine vince sempre la combinazione più probabile).
// "events" numerico = numero esatto se possibile, altrimenti il più vicino (mai di più). Se l'obiettivo non è raggiungibile
// restituisce comunque la combinazione con la quota più vicina, segnalata con approx.
function optimiseSlip(byMatch,targetOdd,events){
 const STEP=0.01,LO=Math.log(0.90),HI=Math.log(1.10),TOL=Math.max(-LO,HI),T=Math.log(targetOdd),B=Math.ceil((T+TOL)/STEP)+1;
 const auto=events==="auto",maxK=auto?30:Math.max(1,Number(events)||1);
 const matches=byMatch.map(slipFront).filter(x=>x.length).sort((a,b)=>Math.max(...b.map(c=>c.prob))-Math.max(...a.map(c=>c.prob))).slice(0,140);
 const W=B+1,S=(maxK+1)*W;
 let lp=new Float64Array(S).fill(-Infinity);lp[0]=0;
 const choice=[];
 for(const cands of matches){
  const nx=lp.slice(),ch=new Uint8Array(S),bins=cands.map(c=>Math.round(Math.log(c.odd)/STEP)),lps=cands.map(c=>Math.log(c.prob/100));
  for(let k=maxK-1;k>=0;k--)for(let b=0;b<=B;b++){const v=lp[k*W+b];if(v===-Infinity)continue;
   for(let ci=0;ci<cands.length;ci++){const nb=b+bins[ci];if(nb>B)continue;const t=(k+1)*W+nb,val=v+lps[ci];if(val>nx[t]){nx[t]=val;ch[t]=ci+1}}}
  choice.push(ch);lp=nx;
 }
 const pick=(k,b)=>{const picks=[];for(let m=matches.length-1;m>=0&&k>0;m--){const ci=choice[m][k*W+b];if(!ci)continue;const c=matches[m][ci-1];picks.push(c);k--;b-=Math.round(Math.log(c.odd)/STEP)}return picks.reverse()};
 let best=null,near=null;
 const ks=auto?Array.from({length:maxK},(_,i)=>i+1):[maxK,...Array.from({length:maxK-1},(_,i)=>maxK-1-i)];
 for(const k of ks){
  for(let b=1;b<=B;b++){const v=lp[k*W+b];if(v===-Infinity)continue;
   const gap=Math.abs(b*STEP-T);
   if(gap<=TOL+STEP*k/2){const picks=pick(k,b),odd=picks.reduce((x,c)=>x*c.odd,1);const d=Math.log(odd)-T;if(d>=LO&&d<=HI&&(!best||v>best.lp))best={lp:v,picks,odd}}
   if(!near||gap<near.gap-1e-9||(Math.abs(gap-near.gap)<1e-9&&v>near.lp))near={gap,lp:v,k,b};
  }
  if(!auto&&best)break; // numero richiesto (o il più vicino possibile) trovato
 }
 if(best)return {...best,k:best.picks.length};
 if(!near)return null;
 const picks=pick(near.k,near.b),odd=picks.reduce((x,c)=>x*c.odd,1);
 return {lp:picks.reduce((x,c)=>x+Math.log(c.prob/100),0),picks,odd,approx:true,k:picks.length};
}
// Verifica sul passato: per ogni giorno delle ultime settimane rifà la schedina con gli stessi filtri,
// usando SOLO le partite giocate prima di quel giorno, e la confronta con i risultati veri.
async function backtestSmartSlip(o,weeks=4,onProgress=()=>{}){
 const comps=o.scope==="pick"?(o.comps||[]).filter(x=>COMPS[x]):o.scope==="top"?SMART_TOP_COMPS.filter(x=>COMPS[x]):Object.keys(COMPS);
 if(!comps.length)throw Error("Scegli almeno un campionato.");
 const today=romeToday(),from=new Date(new Date(today+"T12:00:00Z").getTime()-weeks*7*86400000).toISOString().slice(0,10);
 const target=o.win/o.stake,byDay={},pickRows=[];
 for(let ci=0;ci<comps.length;ci++){
  const comp=comps[ci];onProgress("Ricalcolo "+comp+" ("+(ci+1)+"/"+comps.length+")…");
  const hist=(await loadResultsFor(comp)).filter(played).slice().sort((a,b)=>String(dateKey(a.date)).localeCompare(String(dateKey(b.date))));
  const days=[...new Set(hist.map(r=>dateKey(r.date)).filter(d=>d>=from&&d<today))];
  for(const d of days){
   const train=hist.filter(r=>dateKey(r.date)<d);if(train.length<30)continue;
   for(const r of hist.filter(x=>dateKey(x.date)===d)){
    const f={...r,_competition:comp},res=[num(r.ft_home),num(r.ft_away),num(r.ht_home),num(r.ht_away)];
    let cands=[];try{cands=smartCandidates(f,train,{minProb:o.minProb,realOnly:false,market:false,all:true}).filter(x=>smartMarketOk(x,o.markets))}catch{}
    if(!cands.length)continue;
    for(const c of cands){c._won=settleMarket(c.market,...res);c.real=false;delete c.model;delete c.history}
    const ok=cands.filter(c=>c._won!==null);if(!ok.length)continue;
    (byDay[d]||(byDay[d]=[])).push(ok);
   }
   await new Promise(r=>setTimeout(r,0));
  }
 }
 const slips=[];
 for(const d of Object.keys(byDay).sort()){
  const best=optimiseSlip(byDay[d],target,o.events);if(!best||best.approx)continue;
  const won=best.picks.every(p=>p._won);slips.push({day:d,odd:best.odd,prob:100*Math.exp(best.lp),won,picks:best.picks.map(p=>({home:p.fixture.home,away:p.fixture.away,comp:p.fixture._competition,market:p.market,prob:p.prob,odd:p.odd,won:p._won}))});
  for(const p of best.picks)pickRows.push(p);
 }
 const n=slips.length,w=slips.filter(x=>x.won).length,staked=n*o.stake,ret=slips.filter(x=>x.won).reduce((a,x)=>a+o.stake*x.odd,0);
 const byMk={};for(const p of pickRows){const g=byMk[p.market]||(byMk[p.market]={n:0,w:0,ps:0});g.n++;g.ps+=p.prob;if(p._won)g.w++}
 return {weeks,days:Object.keys(byDay).length,slips,won:w,lost:n-w,staked,returned:ret,picks:pickRows.length,picksWon:pickRows.filter(p=>p._won).length,avgProb:pickRows.length?pickRows.reduce((a,p)=>a+p.prob,0)/pickRows.length:0,expected:slips.reduce((a,x)=>a+x.prob/100,0),byMarket:byMk};
}
function renderBacktest(bt,o){
 if(!bt)return "";if(bt.error)return '<div class="notice warn">'+esc(bt.error)+'</div>';
 if(!bt.slips.length)return '<div class="notice">Nelle ultime '+bt.weeks+' settimane nessun giorno permetteva una schedina con questi filtri.</div>';
 const pct=(a,b)=>b?(100*a/b).toFixed(0)+"%":"—",profit=bt.returned-bt.staked;
 return '<section class="panel"><div class="section-head"><div><div class="auto-kicker">VERIFICA SUL PASSATO</div><h3>Ultime '+bt.weeks+' settimane · '+bt.slips.length+' schedine (una al giorno)</h3><p>Ogni schedina è ricalcolata usando solo le partite giocate prima di quel giorno, poi confrontata con i risultati veri.</p></div></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">SCHEDINE VINTE</div><div class="metric-value">'+bt.won+' / '+bt.slips.length+'</div><div class="metric-foot">il modello se ne aspettava circa '+bt.expected.toFixed(1)+'</div></div>'+
 '<div class="card"><div class="metric-label">EVENTI INDOVINATI</div><div class="metric-value">'+pct(bt.picksWon,bt.picks)+'</div><div class="metric-foot">'+bt.picksWon+' su '+bt.picks+' · previsto '+bt.avgProb.toFixed(0)+'%</div></div>'+
 '<div class="card"><div class="metric-label">BILANCIO (quote stimate)</div><div class="metric-value '+(profit>=0?"sheet-good":"sheet-low")+'">'+(profit>=0?"+":"")+"€"+profit.toFixed(2)+'</div><div class="metric-foot">giocati €'+bt.staked.toFixed(2)+' · tornati €'+bt.returned.toFixed(2)+'</div></div></div>'+
 '<div class="table-wrap"><table class="ref-table"><thead><tr><th>Giocata</th><th>Eventi</th><th>Indovinati</th><th>Previsto</th><th>Reale</th></tr></thead><tbody>'+Object.entries(bt.byMarket).sort((a,b)=>b[1].n-a[1].n).map(([k,g])=>'<tr><td>'+esc(k)+'</td><td>'+g.n+'</td><td>'+g.w+'</td><td>'+(g.ps/g.n).toFixed(0)+'%</td><td class="'+(100*g.w/g.n>=g.ps/g.n-5?"sheet-good":"sheet-low")+'">'+pct(g.w,g.n)+'</td></tr>').join("")+'</tbody></table></div>'+
 '<details style="margin-top:10px"><summary>Le schedine giorno per giorno</summary><div class="fixture-list">'+bt.slips.slice().reverse().map(x=>'<div class="fixture" style="display:block"><b>'+fmtDate(x.day)+' · quota '+x.odd.toFixed(2)+' · <span class="'+(x.won?"sheet-good":"sheet-low")+'">'+(x.won?"VINTA":"PERSA")+'</span></b><br><small>'+x.picks.map(p=>(p.won?"✅ ":"❌ ")+esc(p.home)+" – "+esc(p.away)+": "+esc(p.market)).join("<br>")+'</small></div>').join("")+'</div></details>'+
 '<p class="small-note">Le quote del passato non sono disponibili: il bilancio usa le quote stimate dalla probabilità (meno il 7% di margine), quindi è indicativo. Quello che conta di più è il confronto tra "Previsto" e "Reale".</p></section>';
}
function readSmartSlips(){try{const v=JSON.parse(localStorage.getItem("winpulse-smart-slips")||"[]");return Array.isArray(v)?v:[]}catch{return []}}
function writeSmartSlips(v){try{localStorage.setItem("winpulse-smart-slips",JSON.stringify(v.slice(-300)))}catch{}}
function renderSmartSlip(c){
 const crumb=document.getElementById("crumb");if(crumb)crumb.textContent="GENERATORE SCHEDINA";
 const o=state.smartOpts||(state.smartOpts={stake:10,win:30,events:"auto",minProb:55,realOnly:false,scope:"top",days:[]});
 o.comps||=[];o.markets||=[];
 const today=romeToday(),days=Array.from({length:7},(_,i)=>{const d=new Date(new Date(today+"T12:00:00Z").getTime()+i*86400000).toISOString().slice(0,10);return d});
 const dayLabel=(d,i)=>i===0?"Oggi":i===1?"Domani":new Date(d+"T12:00:00Z").toLocaleDateString("it-IT",{weekday:"short",day:"2-digit",month:"short",timeZone:"UTC"});
 const res=state.smartResult;
 const slipHtml=!res?'':res.error?'<div class="notice warn">'+esc(res.error)+'</div>':
  (res.notes||[]).map(n=>'<div class="notice">'+esc(n)+'</div>').join("")+'<section class="panel slip"><div class="section-head"><div><div class="auto-kicker">LA TUA SCHEDINA</div><h3>'+res.picks.length+' eventi · quota '+res.odd.toFixed(2)+'</h3></div><span class="tag">'+(res.allReal?'QUOTE REALI':'QUOTE STIMATE DOVE MANCANO')+'</span></div>'+
  '<div class="grid"><div class="card"><div class="metric-label">PROBABILITÀ DI VINCITA</div><div class="metric-value">'+(res.prob>=10?res.prob.toFixed(1):res.prob>=.1?res.prob.toFixed(2):"<0,1")+'%</div><div class="metric-foot">prodotto delle stime calibrate</div></div><div class="card"><div class="metric-label">GIOCATA</div><div class="metric-value">€'+o.stake.toFixed(2)+'</div></div><div class="card"><div class="metric-label">VINCITA POTENZIALE</div><div class="metric-value">€'+Math.min(50000,o.stake*res.odd).toFixed(2)+'</div><div class="metric-foot">obiettivo €'+o.win.toFixed(2)+'</div></div></div>'+
  '<div class="sheet-list">'+res.picks.map(p=>'<div class="sheet-row"><div class="sheet-name"><b>'+esc(p.fixture.home)+' – '+esc(p.fixture.away)+'</b><small>'+esc(p.fixture._competition||"")+' · '+fmtDate(p.fixture.date)+(p.fixture.time?' · '+esc(p.fixture.time):'')+'</small></div><div class="sheet-bar"><span style="width:'+p.prob.toFixed(1)+'%"></span><em>'+esc(p.market)+' · '+p.prob.toFixed(0)+'%</em></div><div class="sheet-odds"><span>'+p.odd.toFixed(2)+'</span><span class="'+(p.real?"":"muted")+'">'+(p.real?'migliore: '+esc(bk(p.bookmaker||"book"))+(p.nBook>1?' (su '+p.nBook+')':''):"stimata")+'</span></div><span></span>'+(p.why?.length?'<details class="why" open><summary>Statistiche</summary><ul>'+p.why.map(x=>'<li>'+esc(x)+'</li>').join("")+'</ul></details>':'')+'</div>').join("")+'</div>'+
  '<div class="actions" style="margin-top:14px;display:flex;gap:10px;flex-wrap:wrap"><button class="primary" id="smartSave">💾 Salva schedina</button><button class="secondary" id="smartCopy">📋 Copia bolletta</button><button class="secondary" id="smartToTicket">🎟 Copia in La mia schedina</button><button class="secondary" id="smartRun2">↻ Rigenera</button></div>'+
  '<p class="small-note">Ogni partita compare una sola volta, così non ci sono eventi collegati tra loro. Le probabilità vengono al 100% dalle statistiche delle squadre: le quote non le influenzano. Quando ci sono le formazioni (di solito 1–2 giorni prima) il calcolo tiene conto dei titolari assenti e della stanchezza. Le quote "stimate" sono la quota equa meno un margine tipico del 7%: verificale sul tuo bookmaker. Nessuna stima è una garanzia.</p></section>';
 const allComps=Object.keys(COMPS),topC=SMART_TOP_COMPS.filter(x=>COMPS[x]),otherC=allComps.filter(x=>!topC.includes(x)).sort((a,b)=>a.localeCompare(b,"it"));
 const compChip=x=>'<button class="'+(o.comps.includes(x)?"on":"")+'" data-sm-comp="'+esc(x)+'">'+esc(x)+'</button>';
 const compsBlock=o.scope!=="pick"?'':'<div class="event-filter-head" style="margin-top:12px"><b>Campionati scelti ('+o.comps.length+')</b><small><button class="linkish" data-sm-comps="top">tutti i principali</button> · <button class="linkish" data-sm-comps="none">nessuno</button></small></div><div class="sheet-chips">'+topC.map(compChip).join("")+'</div><details style="margin-top:8px"'+(o.comps.some(x=>otherC.includes(x))?" open":"")+'><summary>Altri campionati ('+otherC.length+')</summary><div class="sheet-chips" style="margin-top:8px">'+otherC.map(compChip).join("")+'</div></details>';
 const marketsBlock='<div class="event-filter-head" style="margin-top:12px"><b>Giocate da usare</b><small>Nessuna selezione = tutte · '+(o.markets.length?o.markets.length+' scelte · <button class="linkish" data-sm-mk-clear="1">azzera</button>':'es. solo Over, solo 1° tempo')+'</small></div><div class="sheet-chips">'+SMART_MARKET_FILTERS.map(([k,l])=>'<button class="'+(o.markets.includes(k)?"on":"")+'" data-sm-mk="'+esc(k)+'">'+esc(l)+'</button>').join("")+'</div>';
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / OTTIMIZZATORE</div><h2>Generatore schedina</h2><p>Scegli un importo simulato e un obiettivo: WINPULSE cerca la combinazione con la probabilità di vincita più alta con una vincita entro ±10% del tuo obiettivo (non per forza la cifra esatta). Le probabilità partono dalle statistiche delle squadre (gol e xG in casa e in trasferta, forma recente, medie del campionato, corner, tiri e cartellini), al 100% e senza guardare le quote: anche le partite senza quote vengono valutate.</p></div></div>'+
 '<section class="panel smart-form"><div class="smart-grid">'+
 '<label>IMPORTO (€)<input id="smStake" type="number" min="1" step="1" value="'+o.stake+'"></label>'+
 '<label>VINCITA DESIDERATA (€, max 50.000)<input id="smWin" type="number" min="1.1" max="50000" step="1" value="'+o.win+'"></label>'+
 '<label>NUMERO EVENTI<select id="smEvents"><option value="auto" '+(o.events==="auto"?"selected":"")+'>Automatico (il più probabile)</option>'+Array.from({length:30},(_,i)=>'<option value="'+(i+1)+'" '+(String(o.events)===String(i+1)?"selected":"")+'>'+(i+1)+'</option>').join("")+'</select></label>'+
 '<label>SICUREZZA MINIMA PER EVENTO<select id="smMin">'+[[0,"Libera · nessuna soglia"],[30,"30% · tutto (anche rischioso)"],[40,"40% · ampia"],[45,"45% · più scelta"],[55,"55% · bilanciata"],[65,"65% · prudente"],[75,"75% · molto prudente"]].map(([v,l])=>'<option value="'+v+'" '+(o.minProb===v?"selected":"")+'>'+l+'</option>').join("")+'</select></label>'+
 '<label>CAMPIONATI<select id="smScope"><option value="top" '+(o.scope==="top"?"selected":"")+'>Principali + coppe europee</option><option value="all" '+(o.scope==="all"?"selected":"")+'>Tutti i '+Object.keys(COMPS).length+' disponibili</option><option value="pick" '+(o.scope==="pick"?"selected":"")+'>Scelgo io i campionati</option></select></label>'+
 '<label class="sheet-check"><input type="checkbox" id="smReal" '+(o.realOnly?"checked":"")+'> Solo eventi con quota reale del bookmaker</label>'+
 '</div>'+compsBlock+marketsBlock+'<div class="event-filter-head" style="margin-top:12px"><b>Giorni</b><small>Nessuna selezione = prossimi 3 giorni</small></div><div class="sheet-chips">'+days.map((d,i)=>'<button class="'+(o.days.includes(d)?"on":"")+'" data-sm-day="'+d+'">'+dayLabel(d,i)+'</button>').join("")+'</div>'+
 (o.days.includes(today)?'<div class="event-filter-head" style="margin-top:12px"><b>Partite di oggi</b><small>'+(o.soon?'solo quelle che iniziano entro 3 ore':'tutte quelle non ancora iniziate')+'</small></div><div class="sheet-chips"><button class="'+(o.soon?"":"on")+'" data-sm-soon="0">📅 Tutta la giornata</button><button class="'+(o.soon?"on":"")+'" data-sm-soon="1">⏱ Si gioca a breve · prossime 3 ore</button></div>':'')+
 '<div style="margin-top:14px;display:flex;gap:10px;flex-wrap:wrap;align-items:center"><button class="primary" id="smartRun" '+(state.smartLoading?"disabled":"")+'>'+(state.smartLoading?esc(state.smartLoading):"⚡ Crea la schedina più probabile")+'</button><button class="secondary" id="smartBacktest" '+(state.smartBtLoading?"disabled":"")+'>'+(state.smartBtLoading?esc(state.smartBtLoading):"🧪 Come sarebbe andata nel passato?")+'</button><select id="smBtWeeks" aria-label="Settimane">'+[2,4,8].map(v=>'<option value="'+v+'" '+((o.btWeeks||4)===v?"selected":"")+'>ultime '+v+' settimane</option>').join("")+'</select></div></section>'+renderBacktest(state.smartBacktest,o)+slipHtml;
 const read=()=>{o.stake=Math.max(1,Number($("#smStake").value)||10);o.win=Math.min(50000,Math.max(o.stake*1.05,Number($("#smWin").value)||30));o.events=$("#smEvents").value;o.minProb=Number($("#smMin").value);o.scope=$("#smScope").value;o.realOnly=$("#smReal").checked};
 c.querySelectorAll("[data-sm-comp]").forEach(b=>b.addEventListener("click",()=>{read();const x=b.dataset.smComp;o.comps=o.comps.includes(x)?o.comps.filter(y=>y!==x):[...o.comps,x];render()}));
 c.querySelectorAll("[data-sm-comps]").forEach(b=>b.addEventListener("click",()=>{read();o.comps=b.dataset.smComps==="top"?[...new Set([...o.comps,...topC])]:[];render()}));
 c.querySelectorAll("[data-sm-mk]").forEach(b=>b.addEventListener("click",()=>{read();const x=b.dataset.smMk;o.markets=o.markets.includes(x)?o.markets.filter(y=>y!==x):[...o.markets,x];render()}));
 c.querySelectorAll("[data-sm-mk-clear]").forEach(b=>b.addEventListener("click",()=>{read();o.markets=[];render()}));
 $("#smScope")?.addEventListener("change",()=>{read();if(o.scope==="pick"&&!o.comps.length)o.comps=[...topC];render()});
 c.querySelectorAll("[data-sm-soon]").forEach(b=>b.addEventListener("click",()=>{read();o.soon=b.dataset.smSoon==="1";render()}));
 c.querySelectorAll("[data-sm-day]").forEach(b=>b.addEventListener("click",()=>{read();const d=b.dataset.smDay;o.days=o.days.includes(d)?o.days.filter(x=>x!==d):[...o.days,d];render()}));
 const run=()=>{read();runSmartSlip()};
 $("#smartRun")?.addEventListener("click",run);
 $("#smartBacktest")?.addEventListener("click",async()=>{read();o.btWeeks=Number($("#smBtWeeks")?.value)||4;state.smartBacktest=null;state.smartBtLoading="Preparo la verifica…";render();
  try{state.smartBacktest=await backtestSmartSlip(o,o.btWeeks,m=>{state.smartBtLoading=m;const b=$("#smartBacktest");if(b)b.textContent=m})}catch(e){state.smartBacktest={error:e.message}}
  state.smartBtLoading=null;if(state.page==="smartslip")render()});$("#smartRun2")?.addEventListener("click",run);
 $("#smartSave")?.addEventListener("click",()=>{const r=state.smartResult;if(!r?.picks)return;const all=readSmartSlips();all.push({id:"s"+Date.now(),savedAt:new Date().toISOString(),stake:o.stake,odd:r.odd,prob:r.prob,picks:r.picks.map(p=>({home:p.fixture.home,away:p.fixture.away,date:dateKey(p.fixture.date),competition:p.fixture._competition||"",market:p.market,group:p.group,prob:p.prob,odd:p.odd,real:p.real}))});writeSmartSlips(all);$("#smartSave").textContent="Salvata ✓";$("#smartSave").disabled=true;if(!syncCode()){try{localStorage.setItem("winpulse-sync-code",newSyncCode())}catch{}}syncSlips().catch(()=>{})});
 $("#smartCopy")?.addEventListener("click",async()=>{const r=state.smartResult;if(!r?.picks)return;
  const txt="WINPULSE · bolletta ("+r.picks.length+" eventi)\n"+r.picks.map((p,i)=>(i+1)+") "+p.fixture.home+" – "+p.fixture.away+" · "+(p.fixture._competition||"")+" · "+fmtDate(p.fixture.date)+(p.fixture.time?" "+p.fixture.time:"")+"\n   "+p.market+" @ "+p.odd.toFixed(2)+(p.real?"":" (stimata)")+" · "+p.prob.toFixed(0)+"%").join("\n")+"\nQuota totale "+r.odd.toFixed(2)+" · Importo €"+o.stake.toFixed(2)+" · Vincita €"+Math.min(50000,o.stake*r.odd).toFixed(2);
  let ok=false;try{await navigator.clipboard.writeText(txt);ok=true}catch{try{const t=document.createElement("textarea");t.value=txt;document.body.appendChild(t);t.select();ok=document.execCommand("copy");t.remove()}catch{}}
  if(!ok&&navigator.share){try{await navigator.share({title:"Bolletta WINPULSE",text:txt});ok=true}catch{}}
  const b=$("#smartCopy");if(b)b.textContent=ok?"Copiata ✓":"Copia non riuscita"});
 $("#smartToTicket")?.addEventListener("click",()=>{const r=state.smartResult;if(!r?.picks)return;for(const p of r.picks)if(!state.ticket.some(t=>t.home===p.fixture.home&&t.away===p.fixture.away&&t.market===p.market))state.ticket.push({home:p.fixture.home,away:p.fixture.away,date:p.fixture.date,competition:p.fixture._competition||"",market:p.market,prob:p.prob,odd:p.odd,bookmaker:p.bookmaker});persistTicket();setPage("builder")});
}
async function runSmartSlip(){
 const o=state.smartOpts;state.smartResult=null;state.smartLoading="Leggo i calendari…";render();loadBzPredictions();
 try{
  const comps=o.scope==="pick"?(o.comps||[]).filter(x=>COMPS[x]):o.scope==="top"?SMART_TOP_COMPS.filter(x=>COMPS[x]):Object.keys(COMPS);
  if(!comps.length)throw Error("Scegli almeno un campionato.");
  const today=romeToday(),days=o.days.length?o.days:[0,1,2].map(i=>new Date(new Date(today+"T12:00:00Z").getTime()+i*86400000).toISOString().slice(0,10));
  const soon=!!o.soon&&days.includes(today);
  // "Si gioca a breve": delle partite di oggi tiene solo quelle che iniziano entro 3 ore (gli altri giorni scelti restano interi).
  const fixtures=(await getAllUpcomingForAuto(comps)).filter(r=>days.includes(dateKey(r.date))&&isFutureFixture(r)&&(!soon||dateKey(r.date)!==today||(m=>m!==null&&m<=180)(minutesToKickoff(r))));
  if(!fixtures.length)throw Error(soon?"Nessuna partita inizia nelle prossime 3 ore: scegli \"Tutta la giornata\" o aggiungi Domani.":"Nessuna partita nei giorni scelti.");
  if(o.realOnly&&!state.marketOdds){state.smartLoading="Carico le quote…";render();try{await loadOdds()}catch{}}
  state.smartLoading="Calcolo "+fixtures.length+" partite…";render();
  const byComp={};for(const f of fixtures)(byComp[f._competition]||(byComp[f._competition]=[])).push(f);
  const byMatch=[],maxProbs=[];
  // Quante partite resterebbero con una sicurezza più bassa: serve per suggerire cosa cambiare.
  const advice=()=>{const lv=[75,65,55,45,40,30].filter(v=>v<o.minProb).map(v=>[v,maxProbs.filter(p=>p>=v).length]).filter(([,n])=>n>byMatch.length);
   const dayTxt=(soon?" Stai usando solo le partite delle prossime 3 ore: scegli \"Tutta la giornata\" per averne di più.":"")+(o.days.length===1&&o.days[0]===today?" Aggiungi anche Domani per avere più partite.":"");
   return "Partite che rispettano i filtri: "+byMatch.length+" su "+fixtures.length+" non ancora iniziate."+(lv.length?" Con sicurezza minima "+lv.slice(0,3).map(([v,n])=>v+"% sarebbero "+n).join(", ")+".":"")+(o.markets?.length?" Oppure aggiungi altre giocate.":"")+dayTxt};
  for(const [comp,list] of Object.entries(byComp)){
   const hist=(await loadResultsFor(comp)).filter(played);
   const mf=loadMarketFixtures(comp);for(let i=0;i<40&&mf?.loading;i++)await new Promise(r=>setTimeout(r,100));o.market=true;o.adjust=true;
   // Formazioni e statistiche giocatori: servono per capire se mancano titolari importanti.
   try{loadPitchPlayers(comp);const k=PITCH_COMP_ALIAS[comp]||comp;for(let i=0;i<50&&state.pitchPlayers?.[k]?.loading;i++)await new Promise(r=>setTimeout(r,100))}catch{}
   for(let i=0;i<30&&!state.upcoming;i++)await new Promise(r=>setTimeout(r,100));
   for(const f of list){const allC=smartCandidates(f,hist,{...o,minProb:0,all:true}).filter(x=>smartMarketOk(x,o.markets));if(allC.length)maxProbs.push(Math.max(...allC.map(x=>x.prob)));const cands=allC.filter(x=>x.prob>=o.minProb);if(cands.length)byMatch.push(cands)}
   await new Promise(r=>setTimeout(r,0));
  }
  if(!byMatch.length)throw Error((o.realOnly?"Nessuna partita ha quote reali abbinate: togli la spunta \"Solo quota reale\".":o.markets?.length?(o.minProb?"Nessuna partita ha le giocate scelte sopra la sicurezza minima del "+o.minProb+"%: abbassala (per il 1° tempo prova 40% o 30%) o aggiungi altre giocate.":"Nessuna partita ha statistiche sufficienti per le giocate scelte: aggiungi altre giocate."):o.minProb?"Nessun evento supera la sicurezza minima scelta.":"Nessuna partita ha statistiche sufficienti nei giorni e campionati scelti.")+" "+advice());
  const target=o.win/o.stake;
  const best=optimiseSlip(byMatch,target,o.events);
  if(!best)throw Error("Con questi filtri non trovo eventi utilizzabili. Prova più giorni o più campionati.");
  const want=o.events==="auto"?null:Number(o.events);
  const notes=[];
  if(best.approx||(want&&best.picks.length<want))notes.push(advice());
  if(best.approx)notes.push("La quota "+target.toFixed(2)+" non è raggiungibile con questi filtri: questa è la combinazione più vicina (quota "+best.odd.toFixed(2)+"). Per arrivarci servono più giorni, più campionati o una sicurezza minima più bassa.");
  if(want&&best.picks.length<want)notes.push(best.approx||byMatch.length<want?"Hai chiesto "+want+" eventi ma con questi filtri le partite adatte sono "+byMatch.length+".":"Hai chiesto "+want+" eventi: ne bastano "+best.picks.length+" per arrivare alla quota (con più eventi la probabilità di vincita scenderebbe).");
  for(const p of best.picks){try{p.why=explainPick(p.fixture,p.model,p.market,p.history,p.prob)}catch{p.why=[]}
   // Perché proprio questa giocata: confronto con l'alternativa più sicura sulla stessa partita e avviso se va contro il favorito.
   try{
    const cs=byMatch.find(list=>list.includes(p))||[];
    // Probabilità 1-X-2 dal modello completo (non solo dalle giocate sopra la sicurezza minima).
    const mp=n=>{const x=(p.model?.markets||[]).find(y=>y[0]===n);return x?{prob:Number(x[1])}:cs.find(y=>y.market===n)||null};
    const fav=[["1",mp("1")],["X",mp("X")],["2",mp("2")]].filter(x=>x[1]&&Number.isFinite(x[1].prob)).sort((a,b)=>b[1].prob-a[1].prob)[0];
    const covers={"1":["1"],"X":["X"],"2":["2"],"1X":["1","X"],"X2":["X","2"],"12":["1","2"]}[p.market];
    const safer=cs.filter(x=>x!==p&&x.group===p.group&&x.prob>p.prob+5).sort((a,b)=>b.prob-a.prob)[0];
    const extra=[];
    if(covers&&fav&&!covers.includes(fav[0])&&fav[1].prob>=34)extra.push("⚠️ Va contro il favorito: per il modello il segno più probabile è "+(fav[0]==="1"?p.fixture.home:fav[0]==="2"?p.fixture.away:"il pareggio")+" ("+fav[1].prob.toFixed(0)+"%). È una giocata di valore, non la più sicura.");
    try{const bz=bzPredictionFor(p.fixture),bp=bz&&({"1":bz.p1,"X":bz.px,"2":bz.p2,"Over 1.5":bz.o15,"Over 2.5":bz.o25,"Over 3.5":bz.o35,"Goal":bz.btts,"Under 2.5":bz.o25!=null?100-bz.o25:null,"No Goal":bz.btts!=null?100-bz.btts:null,"1X":bz.p1!=null?bz.p1+bz.px:null,"X2":bz.p2!=null?bz.p2+bz.px:null,"12":bz.p1!=null?bz.p1+bz.p2:null})[p.market];
     if(Number.isFinite(Number(bp))){const d=Math.abs(p.prob-bp);extra.push("🔎 Seconda opinione (Bzzoiro): "+Number(bp).toFixed(0)+"% · "+(d<=6?"d'accordo con WINPULSE":d<=12?"stima vicina":"stima diversa, più prudenza"))}}catch{}
    if(safer)extra.push("Perché "+p.market+": "+p.prob.toFixed(0)+"% a quota "+p.odd.toFixed(2)+". L'alternativa più sicura è "+safer.market+" ("+safer.prob.toFixed(0)+"%) ma a quota "+safer.odd.toFixed(2)+": con quella la quota totale scendeva oltre il 10% sotto l'obiettivo ("+target.toFixed(2)+"). Se preferisci la sicurezza, alza la sicurezza minima o abbassa la vincita.");
    p.why=[...extra,...(p.why||[])];
   }catch{}
   try{
    const ab=p.model?.absences,fa=p.model?.fatigue,notes=[];
    for(const x of [ab?.home,ab?.away])if(x&&x.out?.length&&x.cut>0)notes.push("🩹 "+x.team+": mancano titolari importanti ("+x.out.slice(0,3).join(", ")+") → gol attesi −"+Math.round(100*x.cut)+"% ("+(x.confirmed?"formazione ufficiale":"formazione probabile")+")");
    for(const x of [fa?.home,fa?.away])if(x&&x.f<1)notes.push("😮‍💨 "+x.team+": "+x.rest+" giorni di riposo, "+x.n14+" partite in 14 giorni → gol attesi −"+Math.round(100*(1-x.f))+"%");
    if(!ab)notes.push("Formazioni non ancora disponibili: controlla gli assenti prima di giocare.");
    p.why=[...notes,...(p.why||[])];
   }catch{}
   delete p.model;delete p.history}
  state.smartResult={picks:best.picks,odd:best.odd,prob:100*Math.exp(best.lp),allReal:best.picks.every(p=>p.real),notes};
 }catch(e){state.smartResult={error:e.message}}
 state.smartLoading=null;if(state.page==="smartslip")render();
}

// ---- Avvisi live sulle mie giocate (funziona mentre il sito è aperto, anche in un'altra scheda) ----
function liveAlertCfg(){try{return Object.assign({on:false,threshold:85},JSON.parse(localStorage.getItem("winpulse-live-alerts")||"{}"))}catch{return{on:false,threshold:85}}}
function saveLiveAlertCfg(c){try{localStorage.setItem("winpulse-live-alerts",JSON.stringify(c))}catch{}}
function followedPicks(){
 const today=romeToday(),out=[],seen=new Set();
 const add=p=>{const d=dateKey(p.date||"");if(d!==today||!p.home||!p.away||!p.market)return;const k=p.home+"|"+p.away+"|"+p.market;if(seen.has(k))return;seen.add(k);out.push({home:p.home,away:p.away,market:p.market,competition:p.competition||"",key:k})};
 for(const sl of readSmartSlips())for(const p of sl.picks||[])add(p);
 for(const p of state.ticket||[])add(p);
 return out;
}
function sameLiveTeam(a,b){const x=normTeamName(a),y=normTeamName(b);if(!x||!y)return false;return x===y||(x.length>=4&&y.length>=4&&(x.includes(y)||y.includes(x)))}
function liveMinuteNumber(m){const raw=String(liveMinute(m)||"");if(/ht|half|interv/i.test(raw))return 45;const n=parseInt(raw,10);return Number.isFinite(n)?Math.min(90,Math.max(1,n)):null}
async function liveAlertTick(){
 const cfg=liveAlertCfg();if(!cfg.on)return;
 const picks=followedPicks();state.liveAlertStatus=[];if(!picks.length)return;
 let feed=[];try{const r=await fetch("./api/live-scores",{cache:"no-store"});const d=await r.json();feed=Array.isArray(d.matches)?d.matches:[]}catch{return}
 let sent={};try{sent=JSON.parse(localStorage.getItem("winpulse-live-alert-sent")||"{}")}catch{}
 for(const p of picks){
  const m=feed.find(x=>sameLiveTeam(liveTeam(x,"home"),p.home)&&sameLiveTeam(liveTeam(x,"away"),p.away));if(!m)continue;
  const st=liveStatus(m);if(st==="scheduled")continue;
  const h=Number(liveScore(m,"home")),a=Number(liveScore(m,"away"));if(!Number.isFinite(h)||!Number.isFinite(a))continue;
  let prob=null,minute=st==="finished"?90:liveMinuteNumber(m);
  // Primo tempo: risultato al 45' (dalla fonte se c'è, altrimenti l'ultimo punteggio visto entro il 45').
  const rawMin=String(liveMinute(m)||""),isHT=/ht|half.?time|interv/i.test(rawMin),firstHalf=st==="live"&&!isHT&&minute!=null&&minute<=45&&!/2h|2nd|second/i.test(String(livePick(m,["status","status_text","period"],"")));
  let halves={};try{halves=JSON.parse(localStorage.getItem("winpulse-live-ht")||"{}")}catch{}
  const hk=p.home+"|"+p.away,feedH1=num(livePick(m,["ht_home","home_ht","halftime_home","score.halftime.home","periods.first.home","home_score_ht"],null)),feedA1=num(livePick(m,["ht_away","away_ht","halftime_away","score.halftime.away","periods.first.away","away_score_ht"],null));
  if(firstHalf||isHT){halves[hk]={h,a,t:Date.now(),final:isHT};try{localStorage.setItem("winpulse-live-ht",JSON.stringify(Object.fromEntries(Object.entries(halves).filter(([,v])=>Date.now()-v.t<86400000))))}catch{}}
  const h1=feedH1!=null&&feedA1!=null?feedH1:(!firstHalf&&halves[hk]?halves[hk].h:null),a1=feedH1!=null&&feedA1!=null?feedA1:(!firstHalf&&halves[hk]?halves[hk].a:null);
  const isHalfMarket=/^1T /.test(p.market);
  if(isHalfMarket&&firstHalf){
   // Durante il 1° tempo: Over e Goal si possono già vincere; dal 30' avviso se manca ancora qualcosa.
   const won=/Over|Goal/.test(p.market)&&settleMarket(p.market,h,a,h,a)===true;
   if(won)prob=100;
   else if(minute>=30&&/Over|Goal/.test(p.market)){const tag30=p.key+"|30";if(!sent[tag30]){sent[tag30]=Date.now();const need=(p.market.match(/Over (\d+)\.5/)?Number(p.market.match(/Over (\d+)\.5/)[1])+1-(h+a):null);await showLocalNotification("⚠️ "+p.market+": siamo al "+minute+"'",p.home+" – "+p.away+" "+h+"-"+a+(need>0?" · servono ancora "+need+" gol entro l'intervallo":""),tag30)}}
  }
  if(isHalfMarket&&!firstHalf&&h1!=null){const w=settleMarket(p.market,h,a,h1,a1);if(w!==null)prob=w?100:0}
  else if(st==="finished"){const w=settleMarket(p.market,h,a,h1,a1);prob=w===null?null:w?100:0}
  else if(prob==null&&minute!=null){try{const hist=(await loadResultsFor(p.competition)).filter(played);const base=estimate(p.home,p.away,hist);const lm=liveModel(base,minute,h,a);const row=(marketSheet(lm)||[]).find(r=>r.name===p.market);if(row)prob=row.prob}catch{}}
  if(prob==null)continue;
  state.liveAlertStatus.push({...p,prob,minute,h,a,status:st});
  const level=prob>=99.5?"won":prob<=0.5?"lost":prob>=cfg.threshold?"high":null;
  const tag=p.key+"|"+level;if(!level||sent[tag])continue;sent[tag]=Date.now();
  const where=(st==="finished"?"finale":minute+"'")+", "+h+"-"+a;
  const title=level==="won"?"✅ "+p.market+" vinta":level==="lost"?"❌ "+p.market+" persa":"📈 "+p.market+" ora al "+prob.toFixed(0)+"%";
  await showLocalNotification(title,p.home+" – "+p.away+" ("+where+")",p.key);
 }
 try{localStorage.setItem("winpulse-live-alert-sent",JSON.stringify(Object.fromEntries(Object.entries(sent).filter(([,t])=>Date.now()-t<3*86400000))))}catch{}
 if(state.page==="mystats")render();
}
async function showLocalNotification(title,body,tag){
 try{if(!("Notification" in window)||Notification.permission!=="granted")return;const reg=await navigator.serviceWorker?.getRegistration?.();if(reg?.showNotification)await reg.showNotification(title,{body,tag,icon:"./icon.svg",data:{url:"/#mystats"}});else new Notification(title,{body,tag})}catch{}
}
function startLiveAlerts(){if(state.liveAlertTimer)clearInterval(state.liveAlertTimer);state.liveAlertTimer=null;if(!liveAlertCfg().on)return;liveAlertTick();state.liveAlertTimer=setInterval(liveAlertTick,60000)}
function renderLiveAlertCard(){
 const cfg=liveAlertCfg(),perm=typeof Notification==="undefined"?"unsupported":Notification.permission,picks=followedPicks(),st=state.liveAlertStatus||[];
 const opts=[70,75,80,85,90,95].map(v=>'<option value="'+v+'" '+(cfg.threshold===v?"selected":"")+'>'+v+'%</option>').join("");
 return '<section class="panel live-alert-card"><div class="section-head"><div><div class="auto-kicker">AVVISI LIVE</div><h3>Notifiche sulle mie giocate di oggi</h3><p>Durante le partite ti avviso quando una giocata salvata supera la soglia, quando è vinta e quando è persa. Funziona mentre il sito è aperto sul telefono (anche in un\'altra scheda).</p></div></div>'+
 '<div class="live-alert-row"><label class="live-alert-toggle"><input type="checkbox" id="liveAlertOn" '+(cfg.on?"checked":"")+'> Attiva avvisi</label><label>SOGLIA <select id="liveAlertThreshold">'+opts+'</select></label></div>'+
 (perm==="granted"?'':perm==="unsupported"?'<div class="notice warn">Questo browser non supporta le notifiche.</div>':'<div class="notice warn">Le notifiche non sono ancora permesse. Attiva gli avvisi e tocca "Consenti" quando il telefono lo chiede.</div>')+
 '<p class="small-note">Giocate seguite oggi: '+picks.length+' (schedine salvate + La mia schedina).</p>'+
 (st.length?'<div class="sheet-list">'+st.map(x=>'<div class="sheet-row"><div class="sheet-name"><b>'+esc(x.home)+' – '+esc(x.away)+'</b><small>'+(x.status==="finished"?"Finale":x.minute+"'")+' · '+x.h+'-'+x.a+'</small></div><div class="sheet-bar"><span style="width:'+x.prob.toFixed(0)+'%"></span><em>'+esc(x.market)+' · '+x.prob.toFixed(0)+'%</em></div></div>').join("")+'</div>':'')+'</section>';
}
document.addEventListener("click",e=>{const more=e.target.closest?.("[data-odds-more]");if(more&&state.page==="odds"){state.oddsLimit=(state.oddsLimit||40)+40;render()}});
document.addEventListener("change",e=>{
 if(e.target.id==="liveAlertOn"){const c=liveAlertCfg();c.on=e.target.checked;saveLiveAlertCfg(c);if(c.on&&typeof Notification!=="undefined"&&Notification.permission==="default")Notification.requestPermission().then(()=>{if(state.page==="mystats")render()});startLiveAlerts()}
 if(e.target.id==="liveAlertThreshold"){const c=liveAlertCfg();c.threshold=Number(e.target.value)||85;saveLiveAlertCfg(c)}
});
setTimeout(startLiveAlerts,4000);
async function renderMyStats(c){
 const crumb=document.getElementById("crumb");if(crumb)crumb.textContent="LE MIE STATISTICHE";
 if(!syncCode()&&readSmartSlips().length){try{localStorage.setItem("winpulse-sync-code",newSyncCode())}catch{}}if(syncCode()&&!state.syncPulled){state.syncPulled=true;syncSlips().then(()=>{if(state.page==="mystats")render()}).catch(e=>{state.syncError=e.message})}
 const slips=readSmartSlips();
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PERSONALE</div><h2>Le mie statistiche</h2><p>Rendimento reale delle schedine che hai salvato con la Schedina intelligente.</p></div></div>'+renderSyncCard()+renderLiveAlertCard()+(slips.length?'<div class="empty">Verifico i risultati…</div>':'<div class="empty">Non hai ancora salvato schedine. Creane una in "Schedina intelligente" e premi Salva: qui vedrai vinte, perse e quali mercati ti rendono di più.</div>');
 if(!slips.length)return;
 const comps=[...new Set(slips.flatMap(s=>s.picks.map(p=>p.competition)).filter(Boolean))],results={};
 await Promise.all(comps.map(async comp=>{try{results[comp]=(await loadResultsFor(comp)).filter(played)}catch{results[comp]=[]}}));
 const find=p=>(results[p.competition]||[]).find(r=>dateKey(r.date)===p.date&&r.home===p.home&&r.away===p.away);
 let won=0,lost=0,pending=0,staked=0,returned=0;const byGroup={},byComp={},byMarket={},picksAll=[];
 for(const s of slips){
  let st="won";
  for(const p of s.picks){const r=find(p);let ok=null;if(r)ok=settleMarket(p.market,num(r.ft_home),num(r.ft_away),num(r.ht_home),num(r.ht_away));p._res=ok;
   if(ok===null)st=st==="lost"?"lost":"pending";else if(!ok)st="lost";
   if(ok!==null){picksAll.push(p);for(const [map,k] of [[byGroup,p.group||"Altro"],[byComp,p.competition||"N/D"],[byMarket,p.market]]){const g=map[k]||(map[k]={n:0,w:0,ps:0});g.n++;g.ps+=p.prob;if(ok)g.w++}}}
  s._st=st;if(st==="won"){won++;staked+=s.stake;returned+=s.stake*s.odd}else if(st==="lost"){lost++;staked+=s.stake}else pending++;
 }
 const pw=picksAll.filter(p=>p._res).length,avgP=picksAll.length?picksAll.reduce((a,p)=>a+p.prob,0)/picksAll.length:0;
 const table=(map,title)=>'<section class="panel"><h3>'+title+'</h3><div class="table-wrap"><table class="ref-table"><thead><tr><th></th><th>Eventi</th><th>Indovinati</th><th>Previsto</th><th>Reale</th></tr></thead><tbody>'+Object.entries(map).sort((a,b)=>b[1].n-a[1].n).map(([k,g])=>'<tr><td>'+esc(k)+'</td><td>'+g.n+'</td><td>'+g.w+'</td><td>'+(g.ps/g.n).toFixed(0)+'%</td><td class="'+(100*g.w/g.n>=g.ps/g.n?"sheet-good":"sheet-low")+'">'+(100*g.w/g.n).toFixed(0)+'%</td></tr>').join("")+'</tbody></table></div></section>';
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PERSONALE</div><h2>Le mie statistiche</h2><p>Rendimento reale delle schedine salvate. Le giocate sono simulate: nessun denaro reale.</p></div></div>'+renderSyncCard()+
 '<div class="grid"><div class="card"><div class="metric-label">SCHEDINE</div><div class="metric-value">'+slips.length+'</div><div class="metric-foot">'+pending+' in attesa</div></div><div class="card"><div class="metric-label">VINTE / PERSE</div><div class="metric-value">'+won+' / '+lost+'</div><div class="metric-foot">'+(won+lost?(100*won/(won+lost)).toFixed(0)+'% vinte':'—')+'</div></div><div class="card"><div class="metric-label">EVENTI INDOVINATI</div><div class="metric-value">'+(picksAll.length?(100*pw/picksAll.length).toFixed(0)+'%':'—')+'</div><div class="metric-foot">previsto in media '+avgP.toFixed(0)+'% · '+picksAll.length+' eventi chiusi</div></div><div class="card"><div class="metric-label">BILANCIO SIMULATO</div><div class="metric-value">'+(returned-staked>=0?'+':'')+'€'+(returned-staked).toFixed(2)+'</div><div class="metric-foot">giocati €'+staked.toFixed(2)+' · ROI '+(staked?((returned-staked)/staked*100).toFixed(1)+'%':'—')+'</div></div></div>'+
 (picksAll.length?table(byMarket,"Per giocata (es. 1T Over 0.5, Over 2.5)")+table(byGroup,"Per tipo di mercato")+table(byComp,"Per campionato"):'')+
 '<section class="panel"><h3>Storico</h3><div class="fixture-list">'+slips.slice().reverse().map(s=>'<div class="fixture" style="display:block"><b>'+new Date(s.savedAt).toLocaleDateString("it-IT")+' · quota '+s.odd.toFixed(2)+' · '+s.picks.length+' eventi · <span class="'+(s._st==="won"?"sheet-good":s._st==="lost"?"sheet-low":"sheet-warn")+'">'+(s._st==="won"?"VINTA":s._st==="lost"?"PERSA":"IN ATTESA")+'</span></b><small>'+s.picks.map(p=>(p._res===true?"✅ ":p._res===false?"❌ ":"⏳ ")+esc(p.home+" – "+p.away+" · "+p.market)).join("<br>")+'</small></div>').join("")+'</div></section>';
}
// ===== Formazioni, assenti e live (punti 6 e 10) =====
function upcomingFor(match){
 const list=state.upcoming||[];if(!list.length)return null;
 const d=dateKey(match.date),near=list.filter(x=>Math.abs((new Date(x.date)-new Date(d))/86400000)<=1);
 if(!near.length)return null;
 const squads=[...new Set(near.flatMap(x=>[x.home,x.away]))],h=pitchFindTeam(match.home,squads),a=pitchFindTeam(match.away,squads);
 return h&&a?near.find(x=>x.home===h&&x.away===a)||null:null;
}
function lineupStatus(up,teamSide){const lu=up?.lineups?.[teamSide];if(!lu)return null;return {starters:new Set(lu.starters.map(p=>p.id)),subs:new Set(lu.subs.map(p=>p.id)),confirmed:lu.confirmed}}
function renderLineups(match){
 const up=upcomingFor(match);
 const head='<section class="panel" id="lineupPanel"><div class="section-head"><div><div class="auto-kicker">WINPULSE / FORMAZIONI</div><h3>Formazioni e assenti</h3>';
 if(!up?.lineups)return head+'<p class="small-note">'+(state.upcoming?'Formazioni non ancora disponibili per questa partita (escono di solito 1–2 giorni prima; quelle ufficiali circa un\'ora prima del fischio d\'inizio).':'Caricamento formazioni…')+' Coperti: 5 maggiori campionati, Eredivisie, Portogallo e coppe europee.</p></div></div></section>';
 const feed=state.pitchPlayers?.[PITCH_COMP_ALIAS[match._competition||state.competition]||(match._competition||state.competition)]?.data;
 const side=(key,team)=>{
  const lu=up.lineups[key];if(!lu)return '<div class="lineup-col"><h4>'+esc(team)+'</h4><p class="small-note">Non disponibile</p></div>';
  const ids=new Set([...lu.starters,...lu.subs].map(p=>p.id));
  const squadName=feed?pitchFindTeam(team,[...new Set(feed.players.map(p=>p.squadra))]):null;
  const regulars=squadName?feed.players.filter(p=>p.squadra===squadName&&p.presenze>=5&&(p.minutiMedia||0)>=55):[];
  const missing=regulars.filter(p=>!ids.has(p.id)).sort((a,b)=>b.minuti-a.minuti).slice(0,6);
  return '<div class="lineup-col"><div class="lineup-head"><h4>'+teamBadge(team)+' '+esc(team)+'</h4><span class="tag '+(lu.confirmed?'tag-good':'tag-warn')+'">'+(lu.confirmed?'UFFICIALE':'PROBABILE')+'</span></div>'+
  '<div class="lineup-formation">'+esc(lu.formation||"")+(lu.coach?' · '+esc(lu.coach):'')+'</div>'+
  '<ol class="lineup-list">'+lu.starters.map(p=>'<li><span>'+esc(p.number||"")+'</span>'+esc(p.name)+(p.captain?' <small>(C)</small>':'')+'</li>').join("")+'</ol>'+
  (missing.length?'<div class="lineup-missing"><b>Probabili assenti</b><small>Titolari abituali non presenti in distinta: '+missing.map(p=>esc(p.nome)+' ('+Math.round(p.minutiMedia)+'′ medi)').join(", ")+'</small></div>':'')+'</div>';
 };
 return head+'<p class="small-note">'+(up.lineups.home?.confirmed&&up.lineups.away?.confirmed?'Formazioni ufficiali.':'Formazioni probabili: possono cambiare fino al fischio d\'inizio.')+' Le probabilità dei giocatori tengono conto di chi parte titolare o dalla panchina. Infortuni e squalifiche non sono pubblicati dalla fonte gratuita: gli "assenti" sono titolari abituali che non compaiono in distinta.</p>'+(()=>{const imp=absenceImpact(match);if(!imp)return "";const t=s=>s&&s.cut>=.01?'<li><b>'+esc(s.team)+'</b>: gol attesi −'+Math.round(100*s.cut)+'% (fuori o in panchina il '+Math.round(100*s.share)+'% della produzione offensiva)</li>':"";const rows=t(imp.home)+t(imp.away);return rows?'<div class="notice"><b>Impatto assenze sul pronostico</b><ul style="margin:6px 0 0 18px">'+rows+'</ul><small>Già applicato alle probabilità della scheda partita.</small></div>':'<div class="notice">Nessuna assenza pesante: le probabilità non vengono corrette.</div>'})()+'</div></div>'+
 '<div class="lineup-grid">'+side("home",match.home)+side("away",match.away)+'</div></section>';
}
// ===== Pagina "Probabili formazioni": formazioni probabili/ufficiali PitchAPI, aggiornate in automatico =====
function lineupsRomeTime(iso){const d=new Date(iso);return isNaN(d)?"":d.toLocaleString("it-IT",{weekday:"short",day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit",timeZone:"Europe/Rome"})}
function lineupsAgo(iso){const t=Date.parse(iso||"");if(!t)return "N/D";const m=Math.round((Date.now()-t)/60000);return m<1?"adesso":m<60?m+" min fa":m<1440?Math.round(m/60)+" ore fa":new Date(t).toLocaleString("it-IT",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit",timeZone:"Europe/Rome"})}
async function loadUpcomingFresh(){
 if(state.lineupsLoading)return;state.lineupsLoading=true;
 try{const d=await fetch("./data/pitchapi/upcoming.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null);if(d){state.upcoming=d.matches||[];state.upcomingMeta={generatedAt:d.generatedAt,lineupsCheckedAt:d.lineupsCheckedAt}}}
 catch{}finally{state.lineupsLoading=false;state.lineupsLoadedAt=Date.now();if(state.page==="lineups")render()}
}
// Campo: il codice posizione PitchAPI indica la linea (decine) e il punto da sinistra a destra (unità).
function lineupPitch(lu,stats){
 const rows={};for(const p of lu.starters||[]){const r=Math.floor((Number(p.pos)||0)/10);(rows[r]||(rows[r]=[])).push(p)}
 const keys=Object.keys(rows).map(Number).sort((a,b)=>b-a);
 if(!keys.length)return "";
 return '<div class="lu-pitch">'+keys.map(k=>'<div class="lu-row">'+rows[k].sort((a,b)=>(a.pos%10)-(b.pos%10)).map(p=>{const s=stats(p);return '<div class="lu-player"><span class="lu-shirt">'+esc(p.number||"")+'</span><b>'+esc(String(p.name||"").split(" ").slice(-1)[0])+(p.captain?' (C)':'')+'</b>'+(s?'<small>'+s+'</small>':'')+'</div>'}).join("")+'</div>').join("")+'</div>';
}
// Giocatori in versione leggera (pochi KB): nomi, minuti, gol, assist, cartellini. Evita di scaricare 8 MB per campionato.
function loadLitePlayers(comp){
 state.litePlayers=state.litePlayers||{};const key=PITCH_COMP_ALIAS[comp]||comp;
 if(state.litePlayers[key])return state.litePlayers[key];
 state.litePlayers[key]={loading:true};
 (async()=>{try{
  const idx=state.playerIndexLite||(state.playerIndexLite=await fetch("./data/players/pitchapi-index.json",{cache:"no-cache"}).then(r=>r.json()));
  const file=idx.competitions?.[key]?.file;if(!file)throw Error("nessun archivio");
  const d=await fetch("./data/players/lite/"+encodeURIComponent(file),{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json()});
  const f=d.fields;state.litePlayers[key]={players:d.players.map(row=>Object.fromEntries(f.map((k,i)=>[k,row[i]])))};
 }catch(e){state.litePlayers[key]={error:e.message,players:[]}}
 if(state.page==="lineups")render()})();
 return state.litePlayers[key];
}
function lineupsSide(m,key){
 const team=m[key],lu=m.lineups?.[key];
 if(!lu||!lu.starters?.length)return '<div class="lineup-col"><h4>'+teamBadge(team)+' '+esc(team)+'</h4><p class="small-note">Formazione non ancora disponibile.</p></div>';
 const lite=state.litePlayers?.[PITCH_COMP_ALIAS[m.competition]||m.competition],all=lite?.players||[];
 if(lite&&!lite.squads)lite.squads=[...new Set(all.map(p=>p.squadra))];
 const squad=all.length?pitchFindTeam(team,lite.squads):null;
 const roster=squad?all.filter(p=>p.squadra===squad):[],byId=new Map(roster.map(p=>[p.id,p]));
 const tot=(p,k)=>Number(k==="Gol"?p?.gol:k==="Assist"?p?.assist:0)||0;
 const stats=p=>{const x=byId.get(p.id);if(!x)return "";const g=tot(x,"Gol"),a=tot(x,"Assist"),d=x.stato;return (d==="diffidato"?"🟨 diffidato · ":d==="squalificato"?"🟥 squalif.? · ":"")+([g?g+" gol":"",a?a+" ass":""].filter(Boolean).join(" · ")||x.presenze+" pres.")};
 const ids=new Set([...(lu.starters||[]),...(lu.subs||[])].map(p=>p.id)),bench=new Set((lu.subs||[]).map(p=>p.id));
 const regulars=roster.filter(p=>p.presenze>=5&&(p.minutiMedia||0)>=55);
 const out=regulars.filter(p=>!ids.has(p.id)).sort((a,b)=>b.minuti-a.minuti).slice(0,6);
 const onBench=regulars.filter(p=>bench.has(p.id)).sort((a,b)=>b.minuti-a.minuti).slice(0,6);
 return '<div class="lineup-col"><div class="lineup-head"><h4>'+teamBadge(team)+' '+esc(team)+'</h4><span class="tag '+(lu.confirmed?'tag-good':'tag-warn')+'">'+(lu.confirmed?'UFFICIALE':'PROBABILE')+'</span></div>'+
 '<div class="lineup-formation">'+esc(lu.formation||"")+(lu.coach?' · All. '+esc(lu.coach):'')+'</div>'+lineupPitch(lu,stats)+
 (out.length?'<div class="lineup-missing"><b>Probabili assenti</b><small>Titolari abituali non in distinta: '+out.map(p=>esc(p.nome)+' ('+(p.stato==="squalificato"?'probabile squalifica · ':'')+Math.round(p.minutiMedia)+'′ medi'+(tot(p,"Gol")?', '+tot(p,"Gol")+' gol':'')+')').join(", ")+'</small></div>':'')+
 (onBench.length?'<div class="lineup-bench-regulars"><b>Titolari abituali in panchina</b><small>'+onBench.map(p=>esc(p.nome)).join(", ")+'</small></div>':'')+
 (lu.subs?.length?'<details class="lu-subs"><summary>Panchina ('+lu.subs.length+')</summary><ol class="lineup-list">'+lu.subs.map(p=>'<li><span>'+esc(p.number||"")+'</span>'+esc(p.name)+(stats(p)?' <small>'+stats(p)+'</small>':'')+'</li>').join("")+'</ol></details>':'')+'</div>';
}
function renderLineupsPage(c){
 const crumb=document.getElementById("crumb");if(crumb)crumb.textContent="PROBABILI FORMAZIONI";
 if(!state.upcoming||!state.lineupsLoadedAt||Date.now()-state.lineupsLoadedAt>15*60000)loadUpcomingFresh();
 const all=(state.upcoming||[]).filter(m=>Date.parse(m.time_utc)>Date.now()-150*60000);
 const order=["Serie A","Champions League","Europa League","Conference League","Premier League","La Liga","Bundesliga","Ligue 1","Serie B"];
 const comps=[...new Set(all.map(m=>m.competition))].sort((a,b)=>{const x=order.indexOf(a),y=order.indexOf(b);return (x<0?99:x)-(y<0?99:y)||a.localeCompare(b,"it")});
 if(!state.lineupsComp||!comps.includes(state.lineupsComp))state.lineupsComp=comps[0]||"";
 const comp=state.lineupsComp,list=all.filter(m=>m.competition===comp).sort((a,b)=>String(a.time_utc).localeCompare(String(b.time_utc)));
 if(comp)loadLitePlayers(comp);
 const meta=state.upcomingMeta||{},confirmed=list.filter(m=>m.lineups?.home?.confirmed&&m.lineups?.away?.confirmed).length;
 const head='<div class="section-head"><div><div class="auto-kicker">WINPULSE / FORMAZIONI</div><h2>Probabili formazioni</h2><p>Formazioni probabili e ufficiali delle partite dei prossimi giorni, con gli assenti rispetto ai titolari abituali. Aggiornamento automatico: elenco partite ogni 3 ore, formazioni delle gare vicine ogni 30 minuti.</p></div><button class="secondary" id="lineupsReload">'+(state.lineupsLoading?'Aggiorno…':'↻ Aggiorna')+'</button></div>';
 const chips='<div class="sheet-chips">'+comps.map(x=>'<button class="'+(x===comp?"on":"")+'" data-lu-comp="'+esc(x)+'">'+esc(x)+'</button>').join("")+'</div>';
 const info='<p class="small-note">Partite: '+list.length+' · con formazioni ufficiali: '+confirmed+' · elenco aggiornato '+lineupsAgo(meta.generatedAt)+(meta.lineupsCheckedAt?' · formazioni ricontrollate '+lineupsAgo(meta.lineupsCheckedAt):'')+'</p>';
 let lastDay="";
 const cards=list.map(m=>{const day=new Date(m.time_utc).toLocaleDateString("it-IT",{weekday:"long",day:"numeric",month:"long",timeZone:"Europe/Rome"});const sep=day!==lastDay?'<h3 class="lu-day">'+esc(day)+'</h3>':'';lastDay=day;
  const both=m.lineups?.home?.confirmed&&m.lineups?.away?.confirmed;
  return sep+'<article class="panel lu-match"><div class="section-head"><div><h3>'+teamBadge(m.home)+' '+esc(m.home)+' – '+esc(m.away)+' '+teamBadge(m.away)+'</h3><p>'+esc(lineupsRomeTime(m.time_utc))+(m.stadium?' · '+esc(m.stadium):'')+' · Arbitro: '+esc(m.referee||"da designare")+'</p></div><span class="tag '+(both?'tag-good':'tag-warn')+'">'+(both?'UFFICIALI':'PROBABILI')+'</span></div>'+
  '<div class="lineup-grid">'+lineupsSide(m,"home")+lineupsSide(m,"away")+'</div><div class="actions" style="margin-top:10px"><button class="secondary" data-lu-open="'+esc(m.id)+'">Apri analisi partita →</button><small class="muted"> Formazione controllata '+lineupsAgo(m.lineupsCheckedAt||meta.generatedAt)+'</small></div></article>'}).join("");
 c.innerHTML=head+chips+info+(state.lineupsOpenError?'<div class="notice warn">'+esc(state.lineupsOpenError)+'</div>':'')+(cards||'<div class="empty">'+(state.upcoming?'Nessuna partita con formazioni nei prossimi giorni per questa competizione.':'Caricamento formazioni…')+'</div>')+
 '<p class="small-note">Fonte: PitchAPI. Le probabili possono cambiare fino al fischio d’inizio; le ufficiali escono circa un’ora prima. Gli infortuni non sono pubblicati dalla fonte: gli "assenti" sono titolari abituali (almeno 5 presenze e 55 minuti di media) che non compaiono in distinta. Diffidati e squalificati sono stimati dai cartellini e dalle soglie di ogni competizione. Gol e assist sono della stagione in corso.</p>';
 c.querySelectorAll("[data-lu-comp]").forEach(b=>b.addEventListener("click",()=>{state.lineupsComp=b.dataset.luComp;state.lineupsOpenError=null;render()}));
 $("#lineupsReload")?.addEventListener("click",()=>{state.lineupsLoadedAt=0;loadUpcomingFresh();render()});
 c.querySelectorAll("[data-lu-open]").forEach(b=>b.addEventListener("click",async()=>{
  const m=list.find(x=>String(x.id)===b.dataset.luOpen);if(!m)return;b.textContent="Cerco la partita…";
  try{const rows=await getAllUpcomingForAuto([m.competition]);const day=String(m.date).slice(0,10);
   const near=rows.filter(r=>Math.abs((Date.parse(dateKey(r.date))-Date.parse(day))/864e5)<=1),names=[...new Set(near.flatMap(r=>[r.home,r.away]))];
   const h=pitchFindTeam(m.home,names),a=pitchFindTeam(m.away,names),f=near.find(r=>r.home===h&&r.away===a);
   if(f){state.lineupsOpenError=null;state.selected={...f};setPage("analysis")}else{state.lineupsOpenError="Analisi non disponibile per "+m.home+" – "+m.away+": la partita non è nel calendario statistico.";render()}
  }catch(e){state.lineupsOpenError="Analisi non disponibile: "+e.message;render()}}));
}
// ===== Impatto assenti: titolari abituali fuori distinta riducono i gol attesi della squadra =====
function absenceImpact(match){
 const up=upcomingFor(match);if(!up?.lineups)return null;
 const comp=match._competition||state.competition,key=PITCH_COMP_ALIAS[comp]||comp;
 const entry=state.pitchPlayers?.[key]||loadPitchPlayers(comp),feed=entry?.data;if(!feed?.players)return null;
 const squads=[...new Set(feed.players.map(p=>p.squadra))];
 const tot=(p,k)=>Number(p.stagione?.[k]?.totale)||0;
 const contrib=p=>tot(p,"xG")+tot(p,"xA")||(tot(p,"Gol")+tot(p,"Assist"))*.8;
 const side=(key,team)=>{
  const lu=up.lineups[key];if(!lu||!lu.starters?.length)return null;
  const squad=pitchFindTeam(team,squads);if(!squad)return null;
  const roster=feed.players.filter(p=>p.squadra===squad),total=roster.reduce((s,p)=>s+contrib(p),0);if(!(total>0))return null;
  const ids=new Set([...lu.starters,...(lu.subs||[])].map(p=>p.id)),bench=new Set((lu.subs||[]).map(p=>p.id));
  const regulars=roster.filter(p=>p.presenze>=5&&(p.minutiMedia||0)>=55);
  const out=regulars.filter(p=>!ids.has(p.id)),onBench=regulars.filter(p=>bench.has(p.id));
  const share=(out.reduce((s,p)=>s+contrib(p),0)+.5*onBench.reduce((s,p)=>s+contrib(p),0))/total;
  // i sostituti recuperano circa metà della produzione persa; tetto al 20%
  const cut=Math.min(.2,.5*share);
  return {team,share,cut,confirmed:!!lu.confirmed,out:out.sort((a,b)=>contrib(b)-contrib(a)).slice(0,6).map(p=>p.nome)};
 };
 const h=side("home",match.home),a=side("away",match.away);
 return h||a?{home:h,away:a}:null;
}
// ===== Stanchezza e calendario: pochi giorni di riposo o tante partite ravvicinate =====
const restCache=new Map();
function teamDates(team){
 const k=team+"|"+(state.teamXg?.length||0)+"|"+(state.upcoming?.length||0);if(restCache.has(k))return restCache.get(k);
 const rows=[...(state.teamXg||[]),...(state.upcoming||[])];
 if(!state._teamNames||state._teamNames.n!==rows.length)state._teamNames={n:rows.length,list:[...new Set(rows.flatMap(m=>[m.home,m.away]))]};
 // Nome preciso (niente "Real Sociedad B" o "Inter Miami" al posto della squadra giusta).
 const name=pitchFindTeam(team,state._teamNames.list),ds=new Set();
 if(name)for(const m of rows)if(m.home===name||m.away===name)ds.add(String(m.date).slice(0,10));
 const out=[...ds].sort();restCache.set(k,out);return out;
}
function fatigueImpact(match){
 if(!state.teamXg?.length)return null;const d=dateKey(match.date);if(!d)return null;const t=Date.parse(d+"T12:00:00Z");
 const side=team=>{const ds=teamDates(team).filter(x=>x<d);if(!ds.length)return null;const last=ds[ds.length-1],rest=Math.round((t-Date.parse(last+"T12:00:00Z"))/864e5);const n14=ds.filter(x=>t-Date.parse(x+"T12:00:00Z")<=14*864e5).length;
  let f=rest<=2?.94:rest===3?.97:1;if(n14>=4)f*=.97;return {team,rest,n14,last,f}};
 const h=side(match.home),a=side(match.away);return h||a?{home:h,away:a}:null;
}
function absenceAdjust(match,model){
 if(!model?.ok)return model;let imp=null,fat=null;try{imp=absenceImpact(match)}catch{}try{fat=fatigueImpact(match)}catch{}
 const fh=(1-(imp?.home?.cut||0))*(fat?.home?.f||1),fa=(1-(imp?.away?.cut||0))*(fat?.away?.f||1);
 if(fh===1&&fa===1)return imp||fat?{...model,absences:imp,fatigue:fat}:model;
 const out={...model,lh:model.lh*fh,la:model.la*fa,absences:imp,fatigue:fat};
 if(model.lh1!=null)out.lh1=model.lh1*fh;if(model.la1!=null)out.la1=model.la1*fa;return out;
}
// ===== Seconda opinione: le probabilità del modello Bzzoiro accanto a quelle WINPULSE =====
function loadBzPredictions(){
 if(state.bzPred||state.bzPredLoading)return;state.bzPredLoading=true;
 fetch("./data/predictions-bzzoiro.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>{state.bzPred=d?.predictions||[]}).catch(()=>{state.bzPred=[]}).finally(()=>{state.bzPredLoading=false;if(state.page==="analysis")render()});
}
function bzPredictionFor(match){
 loadBzPredictions();const list=state.bzPred||[];if(!list.length)return null;
 const same=(x,y)=>!!x&&!!y&&(x===y||(x.length>4&&y.length>4&&(x.includes(y)||y.includes(x))));
 const h=normTeamName(match.home),a=normTeamName(match.away),d=Date.parse(dateKey(match.date)+"T12:00:00Z");
 return list.find(p=>same(normTeamName(p.home),h)&&same(normTeamName(p.away),a)&&Math.abs(Date.parse(p.time)-d)<=1.6*864e5)||null;
}
function renderSecondOpinion(match,model){
 const b=bzPredictionFor(match);if(!b||!model?.ok)return "";
 const our=n=>{const x=(model.markets||[]).find(y=>y[0]===n);return x?Number(x[1]):null};
 const rows=[["1 · "+match.home,our("1"),b.p1],["X · pareggio",our("X"),b.px],["2 · "+match.away,our("2"),b.p2],["Over 1.5",our("Over 1.5"),b.o15],["Over 2.5",our("Over 2.5"),b.o25],["Over 3.5",our("Over 3.5"),b.o35],["Goal",our("Goal"),b.btts]].filter(r=>Number.isFinite(r[1])&&Number.isFinite(Number(r[2])));
 if(!rows.length)return "";
 const cell=v=>v.toFixed(0)+"%";
 const agree=r=>{const d=Math.abs(r[1]-Number(r[2]));return d<=6?'<span class="sheet-good">d’accordo</span>':d<=12?'<span>vicini</span>':'<span class="sheet-low">diversi</span>'};
 return '<section class="panel"><div class="section-head"><div><div class="auto-kicker">SECONDA OPINIONE</div><h3>WINPULSE e Bzzoiro a confronto</h3><p>Due modelli statistici diversi. Quando dicono la stessa cosa la stima è più solida; quando sono lontani conviene più prudenza.</p></div></div>'+
 '<div class="table-wrap"><table class="ref-table"><thead><tr><th>Esito</th><th>WINPULSE</th><th>Bzzoiro</th><th></th></tr></thead><tbody>'+rows.map(r=>'<tr><td>'+esc(r[0])+'</td><td><b>'+cell(r[1])+'</b></td><td>'+cell(Number(r[2]))+'</td><td>'+agree(r)+'</td></tr>').join("")+'</tbody></table></div>'+
 '<p class="small-note">Bzzoiro: gol attesi '+(Number.isFinite(Number(b.xgH))?Number(b.xgH).toFixed(2)+' – '+Number(b.xgA).toFixed(2):'N/D')+(b.score?' · risultato più probabile '+esc(b.score):'')+(Number.isFinite(Number(b.conf))?' · affidabilità del loro modello '+Math.round(100*b.conf)+'%':'')+'. Fonte: Bzzoiro Sports Data.</p></section>';
}
function renderFatigueNote(match){
 const f=fatigueImpact(match);if(!f)return "";
 const row=s=>s?'<li><b>'+esc(s.team)+'</b>: '+s.rest+' giorni di riposo, '+s.n14+' partite negli ultimi 14 giorni'+(s.f<1?' → gol attesi −'+Math.round(100*(1-s.f))+'%':'')+'</li>':"";
 const tired=[f.home,f.away].some(s=>s&&s.f<1);
 return '<section class="panel" id="fatiguePanel"><div class="auto-kicker">WINPULSE / CALENDARIO</div><h3>Riposo e stanchezza</h3><ul style="margin:6px 0 0 18px">'+row(f.home)+row(f.away)+'</ul><p class="small-note">'+(tired?'Già applicato alle probabilità della scheda. ':'Nessuna correzione: entrambe le squadre hanno riposato abbastanza. ')+'Conta tutte le competizioni, coppe comprese.</p></section>';
}
function renderLivePanel(match,model){
 const up=upcomingFor(match);if(!up?.time_utc)return "";
 const k=new Date(up.time_utc).getTime(),now=Date.now();
 if(now<k-20*60000||now>k+150*60000)return "";
 const live=state.liveMatch?.[up.id];
 if(!live&&!state.liveLoading?.[up.id])pollLive(up.id);
 const head='<section class="panel live-panel" id="livePanel"><div class="section-head"><div><div class="auto-kicker"><span class="live-pulse"></span> LIVE</div><h3>Partita in diretta</h3></div><span class="tag">AGGIORNAMENTO 30 SEC</span></div>';
 if(!live)return head+'<p class="small-note">Collegamento ai dati live…</p></section>';
 if(live.error)return head+'<p class="small-note">'+esc(live.error)+'</p></section>';
 const d=live.data||{},events=Array.isArray(d.events)?d.events:[],stats=Array.isArray(d.stats)?d.stats:[];
 const statRows=stats.flatMap(g=>Array.isArray(g?.stats)?g.stats:[g]).filter(s=>s&&(s.home!==undefined||s.away!==undefined)).slice(0,10);
 const clk=parseInt(d.clock,10),sh=Number(d.score_home),sa=Number(d.score_away);
 const lp=d.live&&Number.isFinite(clk)&&Number.isFinite(sh)&&Number.isFinite(sa)&&model?.ok?marketSheet(liveModel(model,clk,sh,sa)):null;
 const liveProbs=lp?'<div class="sheet-chips" style="margin:4px 0 12px">'+["1","X","2","Over "+(sh+sa+.5),"Goal"].map(n=>lp.find(r=>r.name===n)).filter(Boolean).map(r=>'<button type="button" class="on" style="cursor:default">'+esc(r.name)+' '+r.prob.toFixed(0)+'%</button>').join("")+'</div>':"";
 return head+liveProbs+'<div class="live-score"><b>'+esc(match.home)+'</b><strong>'+(d.score_home??"–")+' – '+(d.score_away??"–")+'</strong><b>'+esc(match.away)+'</b><small>'+(d.live?esc(String(d.clock??""))+'′':esc(d.status||""))+'</small></div>'+
 (statRows.length?'<div class="table-wrap"><table class="ref-table"><tbody>'+statRows.map(s=>'<tr><td>'+esc(s.home??"")+'</td><td style="text-align:center!important">'+esc(s.title||s.name||s.key||"")+'</td><td>'+esc(s.away??"")+'</td></tr>').join("")+'</tbody></table></div>':'')+
 (events.length?'<div class="fixture-list">'+events.slice(-12).reverse().map(e=>'<div class="fixture" style="display:block"><b>'+esc((e.minute??"")+"′ "+(e.event_type||"").replace(/_/g," "))+'</b><small>'+esc(e.player?.name||"")+'</small></div>').join("")+'</div>':'<p class="small-note">Nessun evento ancora.</p>')+'</section>';
}
function pollLive(id){
 state.liveLoading=state.liveLoading||{};state.liveMatch=state.liveMatch||{};
 state.liveLoading[id]=true;
 fetch("./api/pitch?kind=live&match="+encodeURIComponent(id),{cache:"no-store"}).then(async r=>{const j=await r.json().catch(()=>({}));if(!r.ok)throw Error(j.error||"Dati live non disponibili");return j}).then(j=>{state.liveMatch[id]={data:j.data||j}}).catch(e=>{state.liveMatch[id]={error:e.message}}).finally(()=>{
  state.liveLoading[id]=false;if(state.page==="analysis")render();
  if(state.page==="analysis"&&!state.liveMatch[id]?.error)setTimeout(()=>{if(state.page==="analysis")pollLive(id)},30000);
 });
}
// ===== Notifiche sul telefono anche a sito chiuso (punto 9) =====
function b64uToBytes(s){const pad="=".repeat((4-s.length%4)%4),b=atob((s+pad).replace(/-/g,"+").replace(/_/g,"/"));return Uint8Array.from(b,c=>c.charCodeAt(0))}
async function pushStatus(){
 if(!("serviceWorker" in navigator)||!("PushManager" in window)||typeof Notification==="undefined")return "unsupported";
 try{const reg=await navigator.serviceWorker.ready;const sub=await reg.pushManager.getSubscription();return sub?"on":(Notification.permission==="denied"?"denied":"off")}catch{return "off"}
}
async function enablePush(){
 const perm=await Notification.requestPermission();if(perm!=="granted")throw Error("Permesso notifiche negato dal browser.");
 const key=await fetch("./api/push?key=1",{cache:"no-store"}).then(r=>r.json());if(!key.publicKey)throw Error(key.error||"Servizio notifiche non disponibile.");
 const reg=await navigator.serviceWorker.ready;
 const sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64uToBytes(key.publicKey)});
 const r=await fetch("./api/push",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({subscription:sub.toJSON()})});if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||"Iscrizione non salvata.");
}
async function disablePush(){const reg=await navigator.serviceWorker.ready;const sub=await reg.pushManager.getSubscription();if(sub){await fetch("./api/push",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({subscription:sub.toJSON(),unsubscribe:true})}).catch(()=>{});await sub.unsubscribe()}}
function renderPushCard(){
 const st=state.pushState||"…";
 if(!state.pushChecked){state.pushChecked=true;pushStatus().then(v=>{state.pushState=v;if(["alerts","home"].includes(state.page))render()})}
 const label={on:"Attive su questo dispositivo ✓",off:"Non attive",denied:"Bloccate dalle impostazioni del browser",unsupported:"Non supportate da questo browser"}[st]||"Verifica…";
 return '<section class="panel push-card"><div class="section-head"><div><div class="auto-kicker">🔔 NOTIFICHE</div><h3>Avvisi sul telefono, anche a sito chiuso</h3><p class="small-note">Ti avvisiamo quando esce la quota del giorno e quando si chiude, vinta o persa. Su iPhone: aggiungi prima WINPULSE alla schermata Home (Condividi → Aggiungi a Home) e aprilo da lì.</p></div><span class="tag '+(st==="on"?"tag-good":"")+'">'+label+'</span></div>'+
 (st==="unsupported"||st==="denied"?'':'<button class="'+(st==="on"?"secondary":"primary")+'" id="pushToggle">'+(st==="on"?"Disattiva notifiche":"🔔 Attiva notifiche")+'</button>')+(state.pushError?'<div class="notice warn" style="margin-top:10px">'+esc(state.pushError)+'</div>':'')+'</section>';
}
document.addEventListener("click",e=>{if(e.target.id!=="pushToggle")return;e.preventDefault();state.pushError=null;const on=state.pushState==="on";e.target.disabled=true;(on?disablePush():enablePush()).then(()=>{state.pushState=on?"off":"on"}).catch(err=>{state.pushError=err.message}).finally(()=>render())});
// Bookmaker consensus odds (Open Matchday odds_fixtures, median of many books) per competition.
function loadMarketFixtures(comp){
 state.marketFx=state.marketFx||{};const slug=COMPS[comp];if(!slug)return null;
 if(state.marketFx[comp])return state.marketFx[comp];
 // Si aggiorna lo stesso oggetto (non uno nuovo): chi aspetta con "mf.loading" vede subito la fine del caricamento
 // invece di attendere sempre il tempo massimo (4-5 secondi per campionato).
 const entry={loading:true};state.marketFx[comp]=entry;
 const done=rows=>{entry.rows=rows;delete entry.loading};
 fetch(`${ROOT}/${slug}/odds_fixtures_2627.csv`,{cache:"no-cache"}).then(r=>r.ok?r.text():"").then(t=>done(t?csv(t):[])).catch(()=>done([])).finally(()=>{if(["analysis","smartslip"].includes(state.page))render()});
 return state.marketFx[comp];
}
function marketRowFor(match,comp){
 const fx=loadMarketFixtures(comp);if(!fx?.rows)return null;
 const k=x=>String(x||"").normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase().replace(/[^a-z0-9]/g,"");
 const d=dateKey(match.date);
 return fx.rows.find(r=>dateKey(r.date)===d&&k(r.home)===k(match.home)&&k(r.away)===k(match.away))||null;
}
function modelWithMarket(match,model,comp=match._competition||state.competition,weight=MODEL_PARAMS.marketWeight){
 const row=marketRowFor(match,comp);const imp=row?marketImplied(row):null;
 return imp?blendWithMarket(model,imp,weight):model;
}
// ===== Probabilità live (punto 2): dal minuto e dal risultato attuale =====
// Share of a match's goals still to come after minute m (goals are ~45% first half, ~55% second).
function goalsShareLeft(m){m=Math.max(0,Math.min(95,m));if(m<45)return .45*(45-m)/45+.55;return Math.max(.01,.55*(90-m)/45+(m>=90?.02:.03))}
function liveModel(model,minute,h,a,redH=0,redA=0){
 if(!model?.ok)return null;const f=goalsShareLeft(minute);
 const lh=model.lh*f*Math.pow(.72,redH)*Math.pow(1.18,redA),la=model.la*f*Math.pow(.72,redA)*Math.pow(1.18,redH);
 return {...model,live:{h,a,lh:Math.max(.001,lh),la:Math.max(.001,la),minute}};
}
function renderLiveSimulator(match,model){
 if(!model?.ok)return "";
 const k=match.home+"|"+match.away,st=(state.liveSim||{})[k]||{minute:60,h:0,a:0,rh:0,ra:0};
 const lm=liveModel(model,st.minute,st.h,st.a,st.rh,st.ra),rows=marketSheet(lm)||[];
 const pick=["1","X","2","1X","X2","Over 0.5","Over 1.5","Over 2.5","Over 3.5","Under 2.5","Goal","No Goal"].map(n=>rows.find(r=>r.name===n)).filter(Boolean);
 const nextGoal=1-Math.exp(-(lm.live.lh+lm.live.la)),pNext=lm.live.lh+lm.live.la>0?lm.live.lh/(lm.live.lh+lm.live.la):.5;
 return '<details class="panel live-sim" id="liveSim" '+(state.liveSimOpen?'open':'')+'><summary><span class="auto-kicker">⏱ SIMULATORE LIVE</span><b>Come cambiano le probabilità durante la partita</b></summary>'+
 '<p class="small-note">Inserisci minuto e risultato (anche mentre la guardi in TV): le probabilità si ricalcolano con i gol attesi che restano da giocare. Le espulsioni abbassano la squadra in 10.</p>'+
 '<div class="sim-grid"><label>MINUTO <b id="simMinOut">'+st.minute+'′</b><input type="range" id="simMin" min="0" max="93" value="'+st.minute+'"></label>'+
 '<label>'+esc(match.home)+'<input type="number" id="simH" min="0" max="9" value="'+st.h+'"></label><label>'+esc(match.away)+'<input type="number" id="simA" min="0" max="9" value="'+st.a+'"></label>'+
 '<label>ROSSI CASA<input type="number" id="simRH" min="0" max="3" value="'+st.rh+'"></label><label>ROSSI OSPITE<input type="number" id="simRA" min="0" max="3" value="'+st.ra+'"></label></div>'+
 '<div class="grid"><div class="card"><div class="metric-label">ALTRO GOL ENTRO LA FINE</div><div class="metric-value">'+(100*nextGoal).toFixed(0)+'%</div><div class="metric-foot">se arriva: '+esc(match.home)+' '+(100*pNext).toFixed(0)+'% · '+esc(match.away)+' '+(100*(1-pNext)).toFixed(0)+'%</div></div><div class="card"><div class="metric-label">GOL ATTESI DA QUI</div><div class="metric-value">'+(lm.live.lh+lm.live.la).toFixed(2)+'</div><div class="metric-foot">'+lm.live.lh.toFixed(2)+' – '+lm.live.la.toFixed(2)+'</div></div></div>'+
 '<div class="sheet-list">'+pick.map(r=>'<div class="sheet-row"><div class="sheet-name"><b>'+esc(r.name)+'</b><small>'+(100/Math.max(.1,r.prob)).toFixed(2)+' quota equa</small></div><div class="sheet-bar"><span style="width:'+r.prob.toFixed(1)+'%"></span><em>'+r.prob.toFixed(1)+'%</em></div><span></span><span></span></div>').join("")+'</div></details>';
}
function bindLiveSimulator(){
 const box=document.getElementById("liveSim");if(!box||box.dataset.bound)return;box.dataset.bound="1";
 box.addEventListener("toggle",()=>{state.liveSimOpen=box.open});
 const upd=e=>{if(!state.selected)return;const k=state.selected.home+"|"+state.selected.away;state.liveSim=state.liveSim||{};
  const v=id=>Math.max(0,Number(document.getElementById(id).value)||0);
  state.liveSim[k]={minute:Math.min(93,v("simMin")),h:Math.min(9,v("simH")),a:Math.min(9,v("simA")),rh:Math.min(3,v("simRH")),ra:Math.min(3,v("simRA"))};
  if(e.type==="input"&&e.target.id==="simMin"){document.getElementById("simMinOut").textContent=state.liveSim[k].minute+"′";return}
  const y=window.scrollY;render();window.scrollTo(0,y)};
 box.addEventListener("change",upd);box.addEventListener("input",upd);
}
// ===== "Perché questa giocata" (punto 3): motivi in parole semplici, dai dati =====
function teamRecent(team,history,n=6){
 const rows=history.filter(r=>played(r)&&(r.home===team||r.away===team)).sort((a,b)=>String(b.date).localeCompare(String(a.date))).slice(0,n);
 const g=rows.map(r=>{const home=r.home===team,f=num(home?r.ft_home:r.ft_away),a=num(home?r.ft_away:r.ft_home),xf=num(home?r.xg_home:r.xg_away),xa=num(home?r.xg_away:r.xg_home);return {f,a,xf,xa,t:f+a}});
 if(!g.length)return null;
 const avg=k=>{const v=g.map(x=>x[k]).filter(x=>x!==null&&Number.isFinite(x));return v.length?v.reduce((s,x)=>s+x,0)/v.length:null};
 const ht=rows.map(r=>{const a=num(r.ht_home),b=num(r.ht_away);return a===null||b===null?null:a+b}).filter(x=>x!==null);
 return {n1:ht.length,h1o05:ht.filter(x=>x>0.5).length,h1o15:ht.filter(x=>x>1.5).length,n:g.length,gf:avg("f"),ga:avg("a"),xgf:avg("xf"),xga:avg("xa"),o25:g.filter(x=>x.t>2.5).length,o15:g.filter(x=>x.t>1.5).length,btts:g.filter(x=>x.f>0&&x.a>0).length,w:g.filter(x=>x.f>x.a).length,d:g.filter(x=>x.f===x.a).length,l:g.filter(x=>x.f<x.a).length,cs:g.filter(x=>x.a===0).length,fts:g.filter(x=>x.f===0).length};
}
// Track record of the model on this market at a similar probability, measured on matches
// never used for tuning (scripts/tune_model.mjs -> model-params.json marketReliability).
function marketTrack(name,prob){
 const rel=state.modelTuning?.marketReliability?.[name];if(!rel||!(prob>=50))return null;
 const lo=prob>=90?90:Math.floor(prob/10)*10,key=lo===90?"90-100":lo+"-"+(lo+10);
 let c=rel[key],label=lo+"–"+(lo===90?100:lo+10)+"%";
 if(!c||c[0]<25){const all=Object.values(rel).reduce((x,y)=>[x[0]+y[0],x[1]+y[1]],[0,0]);if(all[0]<25)return null;c=all;label="sopra il 50%"}
 return{n:c[0],pct:100*c[1]/c[0],label};
}
function marketTrackText(name,prob){const t=marketTrack(name,prob);return t?"Storico del modello: con stime "+t.label+", \""+name+"\" è uscito "+t.pct.toFixed(0)+"% delle volte su "+t.n+" partite di verifica.":null}
function explainPick(match,model,name,history=state.results,prob=null){
 const H=teamRecent(match.home,history),A=teamRecent(match.away,history),out=[],tot=model.lh+model.la;
 {const tt=prob!=null?marketTrackText(name,prob):null;if(tt)out.push(tt)}
 const f1=v=>v==null?"N/D":v.toFixed(1);
 const goalsy=/Over|Under|Goal|Multigol|gol casa|gol ospite|Pari|Dispari/.test(name);
 const resulty=/^(1|X|2|1X|X2|12)( \+|$)|Handicap|vince a zero/.test(name);
 if(goalsy){
  const half=name.match(/^(1T|2T) /);
  if(half&&H&&A&&H.n1&&A.n1)out.push("Ultime partite, gol nel 1° tempo: "+match.home+" almeno 1 gol in "+H.h1o05+"/"+H.n1+", 2 o più in "+H.h1o15+"/"+H.n1+"; "+match.away+" "+A.h1o05+"/"+A.n1+" e "+A.h1o15+"/"+A.n1+".");
  if(half&&model.lh1!=null){const h1=half[1]==="1T"?model.lh1:model.lh-model.lh1,a1=half[1]==="1T"?model.la1:model.la-model.la1;out.push("Gol attesi nel "+(half[1]==="1T"?"1°":"2°")+" tempo: "+(h1+a1).toFixed(2)+" ("+match.home+" "+h1.toFixed(2)+", "+match.away+" "+a1.toFixed(2)+").")}
  out.push("Gol attesi in totale: "+tot.toFixed(2)+" ("+match.home+" "+model.lh.toFixed(2)+", "+match.away+" "+model.la.toFixed(2)+")"+(model.market?", già uniti alle quote dei bookmaker.":"."));
  if(H&&A){
   const isUnder=/Under|No Goal/.test(name);
   if(!isUnder&&/Over|Goal/.test(name))out.push("Ultime "+H.n+" di "+match.home+": Over 2.5 "+H.o25+" volte, entrambe a segno "+H.btts+". Ultime "+A.n+" di "+match.away+": Over 2.5 "+A.o25+", entrambe a segno "+A.btts+".");
   if(isUnder)out.push("Ultime partite: "+match.home+" Under 2.5 "+(H.n-H.o25)+"/"+H.n+", "+match.away+" "+(A.n-A.o25)+"/"+A.n+"; porta inviolata "+H.cs+" e "+A.cs+" volte.");
   if(H.xgf!=null&&A.xgf!=null)out.push("xG recenti: "+match.home+" crea "+f1(H.xgf)+" e concede "+f1(H.xga)+" a partita, "+match.away+" crea "+f1(A.xgf)+" e concede "+f1(A.xga)+".");
  }
 }
 if(resulty&&H&&A){
  out.push("Forma ultime "+H.n+": "+match.home+" "+H.w+"V "+H.d+"N "+H.l+"P (gol "+f1(H.gf)+"–"+f1(H.ga)+"), "+match.away+" "+A.w+"V "+A.d+"N "+A.l+"P (gol "+f1(A.gf)+"–"+f1(A.ga)+").");
  if(model.market)out.push("I bookmaker danno "+(100*model.market.p1).toFixed(0)+"% · "+(100*model.market.px).toFixed(0)+"% · "+(100*model.market.p2).toFixed(0)+"% per 1-X-2: il pronostico tiene conto anche di questo.");
  if(H.xgf!=null&&A.xgf!=null)out.push("Differenza xG recente: "+match.home+" "+(H.xgf-H.xga>=0?"+":"")+(H.xgf-H.xga).toFixed(2)+", "+match.away+" "+(A.xgf-A.xga>=0?"+":"")+(A.xgf-A.xga).toFixed(2)+" a partita.");
 }
 const up=typeof upcomingFor==="function"?upcomingFor(match):null;
 if(up?.lineups){const lu=up.lineups;out.push("Formazioni "+(lu.home?.confirmed&&lu.away?.confirmed?"ufficiali":"probabili")+": "+(lu.home?.formation||"?")+" contro "+(lu.away?.formation||"?")+".")}
 if(up?.referee&&/ammonizioni|cartellini/i.test(name))out.push("Arbitro designato: "+up.referee+".");
 const n=Math.min(...(model.sample||[0]));if(n<5)out.push("Attenzione: poche partite disponibili ("+n+"), stima meno solida.");
 return out.slice(0,4);
}
// ===== Schedine su tutti i dispositivi (punto 5): codice personale, nessun account =====
function syncCode(){try{return localStorage.getItem("winpulse-sync-code")||""}catch{return ""}}
function newSyncCode(){const a="ABCDEFGHJKLMNPQRSTUVWXYZ23456789",r=crypto.getRandomValues(new Uint8Array(12));let s="";for(let i=0;i<12;i++){s+=a[r[i]%a.length];if(i===3||i===7)s+="-"}return "WP-"+s}
async function syncSlips(){
 const code=syncCode();if(!code)return null;
 const res=await fetch("./api/slips",{method:"PUT",headers:{"content-type":"application/json"},body:JSON.stringify({code,slips:readSmartSlips()})});
 const j=await res.json().catch(()=>({}));if(!res.ok)throw Error(j.error||"Sincronizzazione non riuscita");
 writeSmartSlips(j.slips||[]);state.syncAt=new Date();return j.slips;
}
function renderSyncCard(){
 const code=syncCode();
 return '<section class="panel sync-card"><div class="section-head"><div><div class="auto-kicker">🔄 SINCRONIZZAZIONE</div><h3>Le tue schedine su tutti i dispositivi</h3><p class="small-note">'+(code?'Questo dispositivo è collegato. Inserisci lo stesso codice sugli altri dispositivi per vedere le stesse schedine. Tienilo per te: chi ha il codice vede le tue schedine.':'Crea un codice personale e inseriscilo sugli altri dispositivi: le schedine salvate si uniscono automaticamente. Non serve nessun account.')+'</p></div>'+(state.syncAt?'<span class="tag tag-good">AGGIORNATO '+state.syncAt.toLocaleTimeString("it-IT",{hour:"2-digit",minute:"2-digit"})+'</span>':'')+'</div>'+
 (code?'<div class="sync-code">'+esc(code)+'</div><div class="actions" style="display:flex;gap:10px;flex-wrap:wrap"><button class="secondary" id="syncNow">↻ Sincronizza ora</button><button class="secondary" id="syncCopy">Copia codice</button><button class="secondary" id="syncOff">Scollega</button></div>':
 '<div class="actions" style="display:flex;gap:10px;flex-wrap:wrap;align-items:end"><button class="primary" id="syncCreate">Crea il mio codice</button><label style="display:flex;flex-direction:column;gap:6px;font:700 10.5px Inter,sans-serif;letter-spacing:.08em">HO GIÀ UN CODICE<input id="syncInput" placeholder="WP-XXXX-XXXX-XXXX" style="padding:10px 12px;font:700 15px Sora,sans-serif;text-transform:uppercase;min-width:220px"></label><button class="secondary" id="syncJoin">Collega</button></div>')+
 (state.syncError?'<div class="notice warn" style="margin-top:10px">'+esc(state.syncError)+'</div>':'')+'</section>';
}
document.addEventListener("click",e=>{
 const id=e.target.id;if(!["syncCreate","syncJoin","syncNow","syncCopy","syncOff"].includes(id))return;e.preventDefault();state.syncError=null;
 const done=()=>{if(state.page==="mystats")render()};
 if(id==="syncCopy"){navigator.clipboard?.writeText(syncCode());e.target.textContent="Copiato ✓";return}
 if(id==="syncOff"){try{localStorage.removeItem("winpulse-sync-code")}catch{}state.syncAt=null;return done()}
 if(id==="syncCreate"){try{localStorage.setItem("winpulse-sync-code",newSyncCode())}catch{}}
 if(id==="syncJoin"){const v=String(document.getElementById("syncInput")?.value||"").trim().toUpperCase();if(!/^WP-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(v)){state.syncError="Il codice deve avere il formato WP-XXXX-XXXX-XXXX.";return done()}try{localStorage.setItem("winpulse-sync-code",v)}catch{}}
 e.target.disabled=true;syncSlips().catch(err=>{state.syncError=err.message}).finally(done);
});
// ---- Le mie squadre: squadre seguite salvate solo su questo dispositivo (nessun account, nessun dato inviato) ----
const FAV_KEY="winpulse-fav-teams";
function readFavTeams(){try{const x=JSON.parse(localStorage.getItem(FAV_KEY)||"[]");return Array.isArray(x)?x.filter(f=>f&&typeof f.team==="string"&&COMPS[f.competition]).slice(0,30):[]}catch{return []}}
function writeFavTeams(list){try{localStorage.setItem(FAV_KEY,JSON.stringify(list.slice(0,30)))}catch{}state.favSummary=null}
function isFavTeam(team,comp){return readFavTeams().some(f=>f.team===team&&f.competition===comp)}
function toggleFavTeam(team,comp){const list=readFavTeams(),i=list.findIndex(f=>f.team===team&&f.competition===comp);if(i>=0)list.splice(i,1);else list.push({team,competition:comp,since:new Date().toISOString().slice(0,10)});writeFavTeams(list);return i<0}
function favTeamSummary(team,comp,results,fixtures){
 const games=results.filter(r=>played(r)&&dateKey(r.date)<=romeToday()&&(r.home===team||r.away===team)).sort((a,b)=>dateKey(a.date).localeCompare(dateKey(b.date)));
 const rows=games.map(r=>{const home=r.home===team,gf=num(home?r.ft_home:r.ft_away),ga=num(home?r.ft_away:r.ft_home);return {r,home,gf,ga,opp:home?r.away:r.home,res:gf>ga?"V":gf<ga?"P":"N"}});
 const n=rows.length,pct=f=>n?Math.round(100*rows.filter(f).length/n):null,avg=k=>n?(rows.reduce((s,x)=>s+x[k],0)/n):null;
 const table=makeTable(results.filter(r=>played(r)&&dateKey(r.date)<=romeToday())),pos=table.findIndex(x=>x.team===team);
 const today=romeToday(),limit=new Date(today+"T00:00:00Z");limit.setUTCDate(limit.getUTCDate()+30);const last=limit.toISOString().slice(0,10);
 const playedKeys=new Set(games.map(r=>dateKey(r.date)+"|"+r.home+"|"+r.away));
 const next=fixtures.filter(r=>(r.home===team||r.away===team)&&!played(r)&&dateKey(r.date)>=today&&dateKey(r.date)<=last&&!fixtureKickoffPassed(r)&&!playedKeys.has(dateKey(r.date)+"|"+r.home+"|"+r.away)).sort((a,b)=>(dateKey(a.date)+(a.time||"")).localeCompare(dateKey(b.date)+(b.time||"")))[0]||null;
 const homeRows=rows.filter(x=>x.home),awayRows=rows.filter(x=>!x.home),rec=l=>l.filter(x=>x.res==="V").length+"V "+l.filter(x=>x.res==="N").length+"N "+l.filter(x=>x.res==="P").length+"P";
 let streak="";if(n){const s=rows[n-1].res;let k=0;for(let i=n-1;i>=0&&rows[i].res===s;i--)k++;streak=k+" "+({V:k>1?"vittorie":"vittoria",N:k>1?"pareggi":"pareggio",P:k>1?"sconfitte":"sconfitta"})[s]+" di fila"}
 return {team,comp,n,last5:rows.slice(-5),pos:pos>=0?pos+1:null,teams:table.length,pts:pos>=0?table[pos].Pt:null,gf:avg("gf"),ga:avg("ga"),over25:pct(x=>x.gf+x.ga>2),btts:pct(x=>x.gf>0&&x.ga>0),clean:pct(x=>x.ga===0),fail:pct(x=>x.gf===0),homeRec:rec(homeRows),awayRec:rec(awayRows),streak,next};
}
async function loadFavSummaries(){
 const favs=readFavTeams(),comps=[...new Set(favs.map(f=>f.competition))],data={};
 await Promise.all(comps.map(async comp=>{try{const [r,f]=await Promise.all([load("results",comp),load("fixtures",comp)]);data[comp]={r,f}}catch(e){data[comp]={error:e.message||"non disponibile"}}}));
 return favs.map(f=>data[f.competition]?.error?{team:f.team,comp:f.competition,error:data[f.competition].error}:favTeamSummary(f.team,f.competition,data[f.competition].r,data[f.competition].f));
}
function ensureFavSummaries(page){
 if(state.favSummary||state.favSummaryLoading)return;
 state.favSummaryLoading=true;loadFavSummaries().then(x=>{state.favSummary=x}).catch(()=>{state.favSummary=[]}).finally(()=>{state.favSummaryLoading=false;if(state.page===page)render()});
}
function favNextLabel(x){if(!x.next)return "Nessuna partita nei prossimi 30 giorni";const n=x.next,home=n.home===x.team,diff=Math.round((new Date(dateKey(n.date)+"T00:00:00Z")-new Date(romeToday()+"T00:00:00Z"))/86400000);return (diff===0?"Oggi":diff===1?"Domani":fmtDate(n.date))+" · "+(n.time||"orario N/D")+" · "+(home?"in casa con ":"in trasferta a ")+n[home?"away":"home"]}
function favFormDots(x){return '<span class="fav-form">'+x.last5.map(g=>'<span class="fav-dot fav-'+g.res+'" title="'+esc((g.home?"vs ":"@ ")+g.opp+" "+g.gf+"-"+g.ga+" · "+fmtDate(g.r.date))+'">'+g.res+'</span>').join("")+'</span>'}
function favHomePanel(){
 const favs=readFavTeams();if(!favs.length)return "";
 ensureFavSummaries("home");
 const list=state.favSummary;
 const body=!list?'<div class="empty">Carico le tue squadre…</div>':list.map((x,i)=>x.error?'<div class="fav-mini"><b>'+esc(x.team)+'</b><small>Dati non disponibili</small></div>':'<div class="fav-mini">'+teamBadge(x.team)+'<div><b>'+esc(x.team)+'</b><small>'+esc(favNextLabel(x))+'</small></div>'+favFormDots(x)+(x.next?'<button class="secondary" data-fav-open="'+i+'">Analisi</button>':'')+'</div>').join("");
 return '<div class="section-head"><div><h2>⭐ Le mie squadre</h2><p>Prossima partita e forma delle squadre che segui</p></div><button class="secondary" data-page="myteams">Gestisci</button></div><div class="panel fav-home">'+body+'</div>';
}
function renderMyTeams(c){
 const favs=readFavTeams(),comp=COMPS[state.favPickComp]?state.favPickComp:state.competition;
 if(favs.length)ensureFavSummaries("myteams");
 const list=state.favSummary||[];
 const cards=!favs.length?'<div class="empty">Non segui ancora nessuna squadra. Scegli un campionato qui sotto e tocca ☆ per aggiungerla: la ritroverai qui e in Panoramica con prossima partita, forma e statistiche.</div>':(!state.favSummary?'<div class="empty">Carico statistiche e calendario delle tue squadre…</div>':'<div class="fav-grid">'+list.map((x,i)=>x.error?'<article class="card fav-card"><h3>'+esc(x.team)+'</h3><p class="small-note">'+esc(x.comp)+' · dati non disponibili ('+esc(x.error)+')</p><button class="secondary" data-fav-remove="'+i+'">Smetti di seguire</button></article>':
 '<article class="card fav-card"><div class="fav-card-head">'+teamBadge(x.team)+'<div><h3>'+esc(x.team)+'</h3><small>'+esc(x.comp)+(x.pos?' · '+x.pos+'° su '+x.teams+' · '+x.pts+' pt':'')+'</small></div></div>'+
 '<div class="fav-next"><span class="metric-label">PROSSIMA PARTITA</span><b>'+esc(favNextLabel(x))+'</b></div>'+
 '<div class="fav-row"><span class="metric-label">ULTIME 5</span>'+(x.last5.length?favFormDots(x):'<small>N/D</small>')+'</div>'+(x.streak?'<p class="small-note">'+esc(x.streak)+'</p>':'')+
 (x.n?'<div class="fav-stats"><div><small>Gol fatti</small><b>'+x.gf.toFixed(2)+'</b></div><div><small>Gol subiti</small><b>'+x.ga.toFixed(2)+'</b></div><div><small>Over 2.5</small><b>'+x.over25+'%</b></div><div><small>Gol/Gol</small><b>'+x.btts+'%</b></div><div><small>Porta inviolata</small><b>'+x.clean+'%</b></div><div><small>Senza segnare</small><b>'+x.fail+'%</b></div></div><p class="small-note">Casa '+x.homeRec+' · Trasferta '+x.awayRec+' · '+x.n+' partite giocate</p>':'<p class="small-note">Nessuna partita conclusa in archivio per questa stagione.</p>')+
 '<div class="actions">'+(x.next?'<button class="primary" data-fav-open="'+i+'">Apri analisi partita</button>':'')+'<button class="secondary" data-fav-remove="'+i+'">Smetti di seguire</button></div></article>').join("")+'</div>');
 const key=comp+":results",teams=state.cache[key]?[...new Set(state.cache[key].flatMap(r=>[r.home,r.away]).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"it")):null;
 if(!teams&&!state.favPickLoading){state.favPickLoading=true;load("results",comp).catch(()=>[]).finally(()=>{state.favPickLoading=false;if(state.page==="myteams")render()})}
 const picker='<div class="panel"><div class="section-head"><div><h2>Aggiungi squadre</h2><p>Le squadre seguite restano salvate solo su questo dispositivo.</p></div></div><div class="fav-picker-bar"><label>CAMPIONATO<select id="favPickComp">'+Object.keys(COMPS).map(x=>'<option value="'+esc(x)+'" '+(x===comp?"selected":"")+'>'+esc(x)+'</option>').join("")+'</select></label><label>CERCA<input id="favPickSearch" type="search" placeholder="Nome squadra…" autocomplete="off"></label></div><div class="sheet-chips fav-pick">'+(teams?teams.map(t=>'<button class="'+(isFavTeam(t,comp)?"on":"")+'" data-fav-toggle="'+esc(t)+'">'+(isFavTeam(t,comp)?"★ ":"☆ ")+esc(t)+'</button>').join("")||'<span class="small-note">Nessuna squadra trovata per questo campionato.</span>':'<span class="small-note">Carico le squadre…</span>')+'</div></div>';
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PREFERITE</div><h2>Le mie squadre</h2><p>Prossima partita, forma e numeri chiave delle squadre che segui, da tutti i campionati.</p></div><span class="tag">'+favs.length+' SEGUITE</span></div>'+cards+picker;
 c.querySelector("#favPickComp")?.addEventListener("change",e=>{state.favPickComp=e.target.value;render()});
 c.querySelector("#favPickSearch")?.addEventListener("input",e=>{const q=e.target.value.trim().toLocaleLowerCase("it");c.querySelectorAll("[data-fav-toggle]").forEach(b=>{b.hidden=!!q&&!b.textContent.toLocaleLowerCase("it").includes(q)})});
 c.querySelectorAll("[data-fav-toggle]").forEach(b=>b.addEventListener("click",()=>{toggleFavTeam(b.dataset.favToggle,comp);render()}));
 c.querySelectorAll("[data-fav-remove]").forEach(b=>b.addEventListener("click",()=>{const x=list[Number(b.dataset.favRemove)];if(x){toggleFavTeam(x.team,x.comp);render()}}));
}
function openFavMatch(i){
 const x=(state.favSummary||[])[Number(i)];if(!x?.next)return;
 const f={...x.next,_competition:x.comp,_played:false};state.selected=f;
 if(x.comp!==state.competition){state.competition=x.comp;const sel=$("#competition");if(sel)sel.value=x.comp;const cur=$("#competitionCurrent");if(cur)cur.textContent=x.comp;loadCompetition().then(()=>setPage("analysis"))}else setPage("analysis");
}
document.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest("[data-fav-open]");if(b){openFavMatch(b.dataset.favOpen);return}const f=e.target.closest&&e.target.closest("[data-fav-follow]");if(f){const t=f.dataset.favFollow,on=toggleFavTeam(t,state.competition);f.textContent=(on?"★ Segui già ":"☆ Segui ")+t}});
// Tiene il menu "Partita selezionata" allineato alla partita aperta (anche quando arriva da altre pagine).
function syncMatchSelect(){try{const sel=$("#matchSelect"),r=state.selected;if(!sel)return;const i=r?(state.allMatches||[]).findIndex(x=>dateKey(x.date)===dateKey(r.date)&&x.home===r.home&&x.away===r.away):-1;const v=i>=0?String(i):"";if(sel.value!==v)sel.value=v}catch{}}
function render(){const c=$("#content");if(!c)return;try{updateSectionTabs()}catch{}syncMatchSelect();if(pageAlias(state.page)!==state.page){state.page=pageAlias(state.page);document.body.dataset.view=state.page}loadTeamLogos();const matches=matchOptions();if(state.page==="home"){const upcoming=matches.filter(x=>!x._played).slice(0,8);const freshness=dataFreshnessPanel();c.innerHTML=todayPicksPanel()+dailyQuotaPanel()+favHomePanel()+`<div class="split"><div><div class="section-head"><div><h2>Prossime partite</h2><p>Seleziona un evento per aprire l'analisi</p></div></div><div class="fixture-list">${upcoming.length?upcoming.map(r=>fixtureCard(r,matches.indexOf(r))).join(""):'<div class="empty">Nessuna partita futura pubblicata per questa competizione.</div>'}</div></div><div><div class="section-head"><div><h2>Prime posizioni</h2><p>Classifica ricalcolata dai risultati reali</p></div></div><div class="panel">${table(["#","SQUADRA","PG","PT"],state.table.slice(0,7).map((r,i)=>[`<b class="rank">${i+1}</b>`,teamBadge(r.team)+'<span class="team-name-cell">'+esc(r.team)+'</span>',r.PG,r.Pt]))}</div></div></div><details class="panel home-more"><summary>Dati del campionato e aggiornamento delle fonti</summary><div class="section-head"><div><h2>Quadro generale</h2><p>Situazione della competizione selezionata</p></div><span class="tag">STAGIONE 2026/27</span></div><div class="grid"><div class="card"><div class="metric-label">SQUADRE IN CLASSIFICA</div><div class="metric-value">${state.table.length||"N/D"}</div><div class="metric-foot">Calcolate dai risultati conclusi</div></div><div class="card"><div class="metric-label">PARTITE CONCLUSE</div><div class="metric-value">${state.results.length}</div><div class="metric-foot">Risultati presenti nella fonte</div></div><div class="card"><div class="metric-label">CALENDARIO PUBBLICATO</div><div class="metric-value">${state.fixtures.length}</div><div class="metric-foot">Righe calendario disponibili</div></div><div class="card"><div class="metric-label">FONTI COLLEGATE</div><div class="metric-value">3</div><div class="metric-foot">Open Matchday · 11footy · PitchAPI</div></div></div>${freshness}</details>`}
else if(state.page==="leagues"){renderLeagueBrowser(c)}
else if(state.page==="myteams"){renderMyTeams(c)}
else if(state.page==="standings"){renderAdvancedStandings(c)}
 else if(state.page==="radar"){renderMatchRadar(c)}
 else if(state.page==="validation"){renderHistoricalValidation(c)}
 else if(state.page==="counter"){renderCounterAnalysis(c)}
 else if(state.page==="saved"){renderSavedAnalyses(c)}
 else if(state.page==="oddshistory"){renderOddsHistory(c)}
 else if(state.page==="dailyreport"){renderDailyReport(c)}
 else if(state.page==="oddsmovement"){renderOddsMovement(c)}
 else if(state.page==="oddsoutliers"){renderOddsOutliers(c)}
 else if(state.page==="datacontrol"){renderDataControl(c)}
 else if(state.page==="intelligence"){renderIntelligenceHub(c)}
 else if(state.page==="playerintel"){renderPlayerIntelligence(c)}
 else if(state.page==="modelaccuracy"){renderModelAccuracy(c)}
 else if(state.page==="performance"){renderPerformanceTracker(c)}
 else if(state.page==="teamdna"){renderTeamDNA(c)}
 else if(state.page==="predictions"){renderPredictionRegister(c)}
else if(state.page==="teams"){renderTeamStatistics(c)}
else if(state.page==="comparator"){renderTeamComparator(c)}
else if(state.page==="fixturescout"){renderFixtureScout(c)}
else if(state.page==="playerprops"){renderPlayerProps(c)}
else if(state.page==="matchcenter"){renderMatchCenter(c)}
else if(state.page==="alerts"){renderSmartAlerts(c)}
else if(state.page==="streaks"){renderStreakScanner(c)}
 else if(state.page==="trends"){renderTrendFinder(c)}
else if(state.page==="players"){renderPlayers(c)}
else if(state.page==="matcharchive"){renderMatchArchive(c)}
else if(state.page==="playerarchive"){renderPitchApiArchive(c)}
else if(state.page==="events"){renderEvents(c)}
else if(state.page==="valuescanner"){renderValueScanner(c)}
else if(state.page==="odds"){renderOdds(c)}
else if(state.page==="auto"){renderAuto(c)}
 else if(state.page==="dailydoubles"){renderDailyDoubles(c)}
else if(state.page==="guide"){renderGuide(c)}
else if(state.page==="analysis"){const r=state.selected;if(!r){const up=matches.filter(x=>!x._played).slice(0,12);c.innerHTML='<div class="section-head"><div><h2>Scegli una partita</h2><p>'+esc(state.competition)+' · tocca una partita per aprire probabilità, mercati, giocatori e arbitro. Per cambiare campionato usa il selettore in alto.</p></div></div><div class="fixture-list">'+(up.length?up.map(x=>fixtureCard(x,matches.indexOf(x))).join(""):'<div class="empty">Nessuna partita futura per questo campionato.</div>')+'</div>';return}const m=estimate(r.home,r.away),mb=modelWithMarket(r,absenceAdjust(r,m));const market=state.analysisMarket||"fulltime";const sampleNotice=m.ok&&m.quality==="ridotto"?'<div class="notice warn">Campione ridotto: '+m.sample[0]+' gare casalinghe e '+m.sample[1]+' trasferte per squadra. Le percentuali sono esplorative e meno affidabili; alcune statistiche restano N/D se la fonte non le pubblica.</div>':"";c.innerHTML='<div class="actions analysis-actions"><button class="secondary" id="saveCurrentAnalysis">☆ Salva analisi</button>'+[r.home,r.away].map(t=>'<button class="secondary" data-fav-follow="'+esc(t)+'">'+(isFavTeam(t,state.competition)?'★ Segui già ':'☆ Segui ')+esc(t)+'</button>').join("")+'</div><div class="match-hero"><div class="match-hero-team">'+teamBadge(r.home)+'<b>'+esc(r.home)+'</b></div><div class="match-hero-center"><span>VS</span><small>'+fmtDate(r.date)+' · '+state.competition+'</small><small>'+(r._played?"PARTITA CONCLUSA":"ANALISI PRE-PARTITA")+'</small></div><div class="match-hero-team">'+teamBadge(r.away)+'<b>'+esc(r.away)+'</b></div></div>'+renderLivePanel(r,mb)+renderMarketSheet(r,mb)+renderLiveSimulator(r,mb)+renderLineups(r)+renderFatigueNote(r)+renderSecondOpinion(r,mb)+renderMatchPlayerProps(r,mb)+renderRefereePanel(r)+renderHeadToHead(r)+renderProbabilityEngine(r,m)+renderMatchIntelligence(r,m)+renderSecondHalfIntelligence(r)+renderMatchComparison(r)+renderBacktestPanel(state.results)+'<div class="grid"><div class="card"><div class="metric-label">CAMPIONE CASA</div><div class="metric-value">'+(m.ok?m.sample[0]:"N/D")+'</div><div class="metric-foot">Gare concluse in casa</div></div><div class="card"><div class="metric-label">CAMPIONE TRASFERTA</div><div class="metric-value">'+(m.ok?m.sample[1]:"N/D")+'</div><div class="metric-foot">Gare concluse in trasferta</div></div><div class="card"><div class="metric-label">GOL ATTESI CASA</div><div class="metric-value">'+(m.ok?m.lh.toFixed(2):"N/D")+'</div><div class="metric-foot">Stima modello Poisson</div></div><div class="card"><div class="metric-label">GOL ATTESI OSPITE</div><div class="metric-value">'+(m.ok?m.la.toFixed(2):"N/D")+'</div><div class="metric-foot">Stima modello Poisson</div></div></div>'+sampleNotice+'<div class="section-head"><div><h2>Seleziona il mercato da analizzare</h2><p>Le medie si aggiornano in base al mercato scelto.</p></div></div><div class="panel"><select id="analysisMarket" class="market-select"><option value="fulltime" '+(market==="fulltime"?"selected":"")+'>Gol partita · 90 minuti</option><option value="firsthalf" '+(market==="firsthalf"?"selected":"")+'>Primo tempo · gol</option><option value="multigol_home" '+(market==="multigol_home"?"selected":"")+'>Multigol squadra casa</option><option value="multigol_away" '+(market==="multigol_away"?"selected":"")+'>Multigol squadra ospite</option><option value="corners" '+(market==="corners"?"selected":"")+'>Calci d\'angolo</option><option value="shots" '+(market==="shots"?"selected":"")+'>Tiri totali</option><option value="shots_on_target" '+(market==="shots_on_target"?"selected":"")+'>Tiri in porta</option><option value="fouls" '+(market==="fouls"?"selected":"")+'>Falli</option><option value="yellow" '+(market==="yellow"?"selected":"")+'>Ammonizioni</option><option value="red" '+(market==="red"?"selected":"")+'>Espulsioni</option></select></div>'+renderMarketAnalysis(r)+renderMatchOdds(r)+'<div class="section-head"><div><h2>Mercati statistici disponibili</h2><p>Probabilità indicative: Poisson per i mercati gol, frequenze storiche smussate per corner, tiri, falli e cartellini.</p></div></div>'+(m.ok?'<div class="market-grid">'+m.markets.map(([k,v])=>'<div class="market"><b>'+k+'</b><strong>'+v.toFixed(1)+'%</strong><small>Campione: '+(m.marketSamples?.[k]??(m.sample[0]+"/"+m.sample[1]))+' · '+((/^(?:1|X|2|1X|X2|12|Over |Under |Goal$|No Goal$|1T |Over .* gol (?:casa|ospite)|Under .* gol (?:casa|ospite)|Multigol |Handicap europeo |Risultato esatto )/.test(k))?"Poisson":"frequenza storica")+'</small><small>Quota media indicativa: '+(bestPriceForMarket(r,k)?bestPriceForMarket(r,k).odd.toFixed(2)+" · implicita "+bestPriceForMarket(r,k).implied.toFixed(1)+"%":"N/D")+'</small><button class="secondary add-market" data-market="'+k+'" data-prob="'+v+'" data-odd="'+(bestPriceForMarket(r,k)?.odd||"")+'" style="margin-top:9px;padding:7px 9px;font-size:10px">Aggiungi schedina</button></div>').join("")+'</div>':'<div class="empty">'+m.reason+'</div>')+renderFixturePlayerStats(r)+'<div class="panel" style="margin-top:15px"><h3>Metodo e limiti</h3><p class="small-note">Le medie di primo tempo, corner, tiri, tiri in porta, falli e cartellini sono calcolate dai risultati pubblicati e solo sui campioni disponibili. N/D significa che la fonte non ha fornito il dato. Il modello Poisson resta separato dalle medie descrittive e non incorpora infortuni, formazioni, quote o notizie in tempo reale.</p></div>'}
else if(state.page==="builder"){const allQuoted=state.ticket.length>0&&state.ticket.every(x=>Number(x.odd)>1);const totalOdd=allQuoted?state.ticket.reduce((v,x)=>v*Number(x.odd),1):null;c.innerHTML=`<div class="section-head"><div><h2>Schedina completa</h2><p>Tutti gli eventi aggiunti restano nella schedina anche quando ne selezioni altri. Puoi rimuoverli singolarmente.</p></div></div><div class="panel"><div id="ticketRows">${state.ticket.length?state.ticket.map((x,i)=>`<div class="fixture"><div><b>${esc(x.home)} – ${esc(x.away)}</b><small>${esc(x.market)} · modello ${Number(x.prob||0).toFixed(1)}%${x.bookmaker?" · quota da "+esc(bk(x.bookmaker)):""}</small></div><label>Quota <input data-odd="${i}" type="number" min="1.01" step=".01" value="${x.odd||""}" placeholder="N/D" style="width:85px;padding:7px;border:1px solid var(--line);border-radius:6px"></label><button class="secondary remove-ticket" data-remove="${i}">Rimuovi</button></div>`).join(""):'<div class="empty">Nessun evento selezionato. Genera una schedina automatica completa oppure aggiungi mercati dall’analisi partita.</div>'}</div><div class="section-head"><div><h3>Riepilogo</h3><p id="ticketSummary">${allQuoted?"Quota totale indicativa: "+totalOdd.toFixed(2):"Quote reali mancanti per "+state.ticket.filter(x=>!(Number(x.odd)>1)).length+" eventi. Quando disponibili, verranno compilate automaticamente."}</p></div></div><div class="actions"><button class="primary" id="calcTicket">Calcola schedina</button><button class="secondary" id="saveTicketArchive">Salva nello storico</button></div></div><p class="small-note">Le quote sono compilate automaticamente solo quando ODSS restituisce il prezzo esatto per quel mercato e bookmaker; in caso contrario compare N/D e non viene inventato alcun prezzo.</p>`}
else if(state.page==="archive"){renderSavedAutoHistory(c)}
else if(state.page==="ticketarchive"){renderTicketArchive(c);const extra=document.createElement("div");renderSavedAutoHistory(extra);if(readAutoHistory().length){c.insertAdjacentHTML("beforeend",extra.innerHTML)}}
else if(state.page==="live"){renderLiveScores(c)}
else if(state.page==="publicarchive"){renderPublicPredictions(c)}
else if(state.page==="smartslip"){renderSmartSlip(c)}
else if(state.page==="lineups"){renderLineupsPage(c)}
else if(state.page==="mystats"){renderMyStats(c)}
else if(state.page==="calculator"){renderCalculator(c)}
else if(state.page==="bankroll"){renderBankroll(c)}
else if(state.page==="oddsdrops"){renderOddsDrops(c)}
else if(state.page==="reliability"){renderReliability(c)}
else if(state.page==="chat"){if(!c.querySelector("#chatLog")){c.innerHTML='<div class="empty">Apro la chat…</div>';import("./mister/chat.mjs").then(m=>{if(state.page==="chat")m.mountChat(c)}).catch(e=>{c.innerHTML='<div class="notice warn">Chat non disponibile: '+esc(e.message)+'</div>'})}}
else if(state.page==="studio"){c.innerHTML='<div class="empty">Apro lo studio…</div>';import("./mister/studio.mjs").then(m=>{if(state.page==="studio")m.mountStudio(c)}).catch(e=>{c.innerHTML='<div class="notice warn">Studio non disponibile: '+esc(e.message)+'</div>'})}
if(state.page==="builder"){if((state.ticket||[]).length)c.insertAdjacentHTML("beforeend",'<div class="actions" style="margin:12px 0"><button class="secondary" id="ticketImg">📸 Scarica immagine della schedina</button></div>');const ti=c.querySelector("#ticketImg");if(ti)ti.addEventListener("click",()=>ticketImage());c.insertAdjacentHTML("beforeend",renderBookPlan(state.ticket||[]));const bl=c.querySelector("#bookPlanLoad");if(bl)bl.addEventListener("click",()=>loadOdds())}
bindMarketSheet();bindPlayerSheet();bindRefereePanel();bindLiveSimulator();updateSectionTabs();
}
function selectFixture(i){const r=matchOptions()[Number(i)];if(!r)return;state.selected=r;setPage("analysis")}
document.addEventListener("change",e=>{if(state.page==="intelligence"&&e.target.id==="intelMarket"){state.intelMarket=e.target.value;renderIntelligenceHub($("#content"));return}if(state.page==="intelligence"&&e.target.id==="intelMinSample"){state.intelMinSample=Number(e.target.value);renderIntelligenceHub($("#content"));return}if(state.page==="intelligence"&&e.target.id==="intelSearch"){state.intelSearch=e.target.value;renderIntelligenceHub($("#content"));return}if(e.target.id==="pitchMatchSelect"){state.pitchSelectedId=e.target.value||null;state.pitchMatch=null;state.pitchError=null;state.pitchSort={key:"Giocatore",dir:1};render();return}if(e.target.matches("[data-odd]")){const index=Number(e.target.dataset.odd);if(state.ticket[index]){state.ticket[index].odd=Number(e.target.value)||"";persistTicket()}}});
document.addEventListener("input",e=>{if(e.target.id==="trendLeagueSearch"){state.trendLeagueSearch=e.target.value;renderTrendLeagueOptions($("#trendLeagueMenu .trend-league-options"));return}if(e.target.id==="matchCenterSearch"&&state.page==="matchcenter"){state.matchCenterSearch=e.target.value;const v=e.target.value;renderMatchCenter($("#content"));const n=$("#matchCenterSearch");if(n){n.focus();n.value=v;n.setSelectionRange(v.length,v.length)}return}if(e.target.id==="trendSearch"&&["trends","fixturescout"].includes(state.page)){const value=e.target.value;state.trendSearch=value;renderTrendFinder($("#content")).then(()=>{const input=$("#trendSearch");if(input){input.focus();input.value=value;input.setSelectionRange(value.length,value.length)}});return}if(e.target.id==="pitchSearch"&&state.page==="playerarchive"&&!state.pitchSelectedId){const v=e.target.value;render();const n=document.querySelector("#pitchSearch");if(n){n.focus();n.value=v;n.setSelectionRange(v.length,v.length)}}if(e.target.id==="archiveSearch"&&state.page==="matcharchive"&&!state.selectedArchiveMatch){const v=e.target.value;render();const n=document.querySelector("#archiveSearch");if(n){n.focus();n.value=v;n.setSelectionRange(v.length,v.length)}}if(e.target.id==="playerSearch"&&state.page==="players"){state.playerPage=0;const v=e.target.value;render();const n=document.querySelector("#playerSearch");if(n){n.focus();n.value=v;n.setSelectionRange(v.length,v.length)}}});document.addEventListener("change",e=>{if(["playerTeam","playerRole","playerSort"].includes(e.target.id)&&state.page==="players"){state.playerPage=0;render()}if(e.target.matches("[data-auto-comp]")){const count=document.querySelectorAll("[data-auto-comp]:checked").length,total=document.querySelectorAll("[data-auto-comp]").length;const label=$("#autoCompCount");if(label)label.textContent=count+"/"+total+" selezionate"}if(e.target.id==="streakMarket"){state.streakMarket=e.target.value;render();return}if(e.target.id==="streakVenue"){state.streakVenue=e.target.value;render();return}if(e.target.id==="streakMin"){state.streakMin=Number(e.target.value);render();return}if(e.target.id==="compareA"){state.compareA=e.target.value;render()}if(e.target.id==="compareB"){state.compareB=e.target.value;render()}if(e.target.id==="compareLimit"){state.compareLimit=e.target.value==="all"?"all":Number(e.target.value);render()}if(e.target.id==="compareVenue"){state.compareVenue=e.target.value;render()}if(e.target.id==="trendCompetition"){state.trendCompetition=e.target.value;renderTrendFinder($("#content"));return}if(e.target.id==="playerPropsCompetition"){state.playerPropsCompetition=e.target.value;state.playerPropsRenderedHTML="";return}if(e.target.id==="playerPropsMarket"){state.playerPropsMarket=e.target.value;state.playerPropsRenderedHTML="";return}if(e.target.id==="trendVenueMode"){state.trendVenueMode=e.target.value;renderTrendFinder($("#content"));return}if(e.target.id==="trendHistory"){state.trendHistory=Number(e.target.value);renderTrendFinder($("#content"));return}if(e.target.id==="trendMinSample"){state.trendMinSample=Number(e.target.value);renderTrendFinder($("#content"));return}if(e.target.id==="trendThreshold"){state.trendThreshold=Number(e.target.value);renderTrendFinder($("#content"));return}if(e.target.id==="trendMarket"){state.trendMarket=e.target.value;renderTrendFinder($("#content"));return}if(e.target.id==="trendHorizon"){state.trendHorizon=Number(e.target.value);renderTrendFinder($("#content"));return}if(e.target.id==="teamDNASelect"&&state.page==="teamdna"){state.teamDNASelection=e.target.value;renderTeamDNA($("#content"));return}if(e.target.id==="analysisMarket"){state.analysisMarket=e.target.value;render()}if(e.target.id==="oddsMarket"){state.oddsMarket=e.target.value;render()}if(e.target.id==="oddsPeriod"){state.oddsPeriod=e.target.value;render()}});

document.addEventListener("click",e=>{
 const intelGo=e.target.closest("[data-intel-go]");if(intelGo&&state.page==="intelligence"){setPage(intelGo.dataset.intelGo);return}const intelOpen=e.target.closest("[data-intel-open]");if(intelOpen&&state.page==="intelligence"){const x=state.intelRows?.[Number(intelOpen.dataset.intelOpen)];if(x){state.selected={...x.fixture};if(x.fixture._competition&&x.fixture._competition!==state.competition){state.competition=x.fixture._competition;$("#competition").value=state.competition;loadCompetition().then(()=>setPage("analysis"))}else setPage("analysis")}return}const intelSave=e.target.closest("[data-intel-save]");if(intelSave&&state.page==="intelligence"){const x=state.intelRows?.[Number(intelSave.dataset.intelSave)];if(!x)return;const ok=savePrediction({competition:x.fixture._competition||state.competition,date:x.fixture.date,home:x.fixture.home,away:x.fixture.away,market:state.intelMarket,prob:x.prob,sample:x.sample});intelSave.textContent=ok?"Registrata ✓":"Già registrata";intelSave.disabled=true;return}const intelMetric=e.target.closest("[data-intel-metric]");if(intelMetric&&state.page==="playerintel"){state.playerIntelMetric=intelMetric.dataset.intelMetric;renderPlayerIntelligence($("#content"));return}
 if(e.target.id==="dataControlReload"&&state.page==="datacontrol"){renderDataControl($("#content"));return}const perfRange=e.target.closest("[data-perf-range]");if(perfRange&&state.page==="performance"){state.performanceRange=perfRange.dataset.perfRange;renderPerformanceTracker($("#content"));return}if(e.target.id==="matchCenterReload"&&(state.page==="dailyreport"||state.page==="matchcenter")){state.matchCenterRows=null;state.matchCenterHistoryByComp=null;state.matchCenterHistoryLoading=false;state.matchCenterError=null;state.matchCenterLoading=false;render();return}const dailyOpen=e.target.closest("[data-daily-open]");if(dailyOpen&&state.page==="dailyreport"){const f=reportFixtures()[Number(dailyOpen.dataset.dailyOpen)];if(f){state.selected={...f};if(f._competition&&f._competition!==state.competition){state.competition=f._competition;$("#competition").value=state.competition;$("#competitionCurrent").textContent=state.competition;loadCompetition().then(()=>setPage("analysis"))}else setPage("analysis")}return}if(e.target.id==="captureOddsSnapshot"&&state.page==="oddsmovement"){const ok=snapshotOdds();render();if(!ok)alert("Nessuna quota reale disponibile da registrare.");return}if(e.target.id==="saveCurrentAnalysis"){const ok=saveCurrentAnalysis();e.target.textContent=ok?"Salvata ✓":"Già salvata";e.target.disabled=true;return}
 const radarSave=e.target.closest("[data-radar-save]");if(radarSave){const x=state.radarRows?.[Number(radarSave.dataset.radarSave)],market=radarSave.dataset.radarMarket;if(!x)return;const ok=savePrediction({competition:state.competition,date:x.fixture.date,home:x.fixture.home,away:x.fixture.away,market,prob:Number(radarSave.dataset.radarProb),sample:x.model.marketSamples?.[market]??Math.min(...x.model.sample)});radarSave.textContent=ok?"Registrato ✓":"Già registrato";radarSave.disabled=true;return}
 const radarOpen=e.target.closest("[data-radar-open]");if(radarOpen){const x=state.radarRows?.[Number(radarOpen.dataset.radarOpen)];if(x){state.selected={...x.fixture};setPage("analysis")}return}
 const valueSave=e.target.closest("[data-value-save]");if(valueSave){const x=state.valueScannerRows?.[Number(valueSave.dataset.valueSave)];if(!x)return;const ok=savePrediction({competition:x.fixture._competition||state.competition,date:x.fixture.date,home:x.fixture.home,away:x.fixture.away,market:x.market,prob:x.probability,sample:x.sample,odd:x.quote.odd,bookmaker:x.quote.bookmaker,marketProbability:x.quote.marketProbability,expectedValue:x.ev});valueSave.textContent=ok?"Registrata ✓":"Già registrata";valueSave.disabled=true;return}
 const valueOpen=e.target.closest("[data-value-open]");if(valueOpen){const [home,away,date]=valueOpen.dataset.valueOpen.split("|");const fixture=matchOptions().find(x=>x.home===home&&x.away===away&&dateKey(x.date)===date);if(fixture){state.selected={...fixture};setPage("analysis")}return}
 const counterOpen=e.target.closest("[data-counter-open]");if(counterOpen){const x=state.counterRows?.[Number(counterOpen.dataset.counterOpen)];if(x){state.selected={...x.fixture};setPage("analysis")}return}
 const savedRemove=e.target.closest("[data-saved-remove]");if(savedRemove){const rows=readSavedAnalyses();rows.splice(Number(savedRemove.dataset.savedRemove),1);writeWpStore("winpulse-saved-analyses",rows);render();return}
 const predSet=e.target.closest("[data-pred-set]");if(predSet){const rows=readPredictionLog(),item=rows[Number(predSet.dataset.predIndex)];if(item){item.status=predSet.dataset.predSet;item.statusSource="manual";item.settledAt=new Date().toISOString();writeWpStore("winpulse-prediction-register",rows);renderPredictionRegister($("#content"))}return}const predRemove=e.target.closest("[data-pred-remove]");if(predRemove){const rows=readPredictionLog();rows.splice(Number(predRemove.dataset.predRemove),1);writeWpStore("winpulse-prediction-register",rows);render();return}
 if(e.target.id==="captureOddsSnapshot"){const ok=snapshotOdds();if(ok){e.target.textContent="Rilevazione salvata ✓";e.target.disabled=true}else alert("Nessuna quota reale disponibile da registrare.");return}
});
document.addEventListener("click",e=>{
if(e.target.id==="trendLeagueToggle"){const menu=$("#trendLeagueMenu");if(menu){menu.hidden=!menu.hidden;e.target.setAttribute("aria-expanded",String(!menu.hidden));if(!menu.hidden)$("#trendLeagueSearch")?.focus()}return}const leagueOption=e.target.closest("[data-trend-competition]");if(leagueOption&&["trends","fixturescout"].includes(state.page)){state.trendCompetition=leagueOption.dataset.trendCompetition;state.trendLeagueSearch="";renderTrendFinder($("#content"));return}
if(e.target.id==="playerPropsIndexReload"&&state.page==="playerprops"){state.playerPropsIndexError=null;render();return}if(e.target.id==="loadPlayerProps"&&state.page==="playerprops"){loadPlayerPropsFinder();return}if(e.target.id==="matchCenterDays"&&state.page==="matchcenter"){state.matchCenterDays=Number(e.target.value);render();return}if(e.target.id==="matchCenterLeague"&&state.page==="matchcenter"){state.matchCenterLeague=e.target.value;render();return}if(e.target.id==="matchCenterReload"&&state.page==="matchcenter"){state.matchCenterRows=null;state.matchCenterError=null;state.matchCenterLoading=false;render();return}const matchCenter=e.target.closest("[data-match-center]");if(matchCenter&&state.page==="matchcenter"){const fixture=state.matchCenterVisible[Number(matchCenter.dataset.matchCenter)];if(!fixture)return;state.selected={...fixture};if(fixture._competition!==state.competition){state.competition=fixture._competition;$("#competition").value=state.competition;$("#competitionCurrent").textContent=state.competition;loadCompetition().then(()=>setPage("analysis"))}else setPage("analysis");return}if(e.target.id==="addSmartAlert"&&state.page==="alerts"){const comp=$("#alertCompetition")?.value||"all",market=$("#alertMarket")?.value||"all",threshold=Number($("#alertThreshold")?.value||70),minSample=Number($("#alertSample")?.value||4),history=Number($("#alertHistory")?.value||10),venue=$("#alertVenue")?.value||"context",horizon=Number($("#alertHorizon")?.value||7);const markets=TREND_MARKETS;const rule={id:crypto.randomUUID?crypto.randomUUID():String(Date.now())+"-"+Math.random().toString(36).slice(2),competition:comp,competitionLabel:comp==="all"?"Tutti i campionati":comp==="active"?"Campionato attivo":comp,market,marketLabel:market==="all"?"Tutti i mercati":markets.find(x=>x.id===market)?.label||market,threshold,minSample,history,venue,venueLabel:venue==="context"?"Casa / trasferta":"Ogni sede",horizon};const rules=readSmartAlertRules();rules.push(rule);localStorage.setItem("winpulse-smart-alert-rules",JSON.stringify(rules.slice(-30)));render();return}if(e.target.id==="enableSmartNotifications"&&state.page==="alerts"){if(typeof Notification==="undefined"){alert("Questo browser non supporta le notifiche.");return}Notification.requestPermission().then(()=>renderSmartAlerts($("#content")));return}if(e.target.id==="checkSmartAlerts"&&state.page==="alerts"){const b=e.target;b.disabled=true;b.textContent="Controllo in corso…";checkSmartAlerts(false);return}const removeAlert=e.target.closest("[data-remove-alert]");if(removeAlert&&state.page==="alerts"){const rules=readSmartAlertRules();rules.splice(Number(removeAlert.dataset.removeAlert),1);localStorage.setItem("winpulse-smart-alert-rules",JSON.stringify(rules));render();return}if(e.target.id==="trendRefresh"&&["trends","fixturescout"].includes(state.page)){state.trendCache={};state.trendIndex=null;state.trendError=null;renderTrendFinder($("#content"));return}const trendOpen=e.target.closest("[data-trend-open]");if(trendOpen&&["trends","fixturescout"].includes(state.page)){const item=state.trendCandidates[Number(trendOpen.dataset.trendOpen)];if(!item)return;const fixture=item.fixture,comp=fixture._competition;state.selected={...fixture};if(comp!==state.competition){state.competition=comp;$("#competition").value=comp;$("#competitionCurrent").textContent=comp;loadCompetition().then(()=>setPage("analysis"))}else setPage("analysis");return}if(e.target.id==="playerPrev"&&state.page==="players"){state.playerPage=Math.max(0,state.playerPage-1);render();return}
if(e.target.id==="playerNext"&&state.page==="players"){state.playerPage++;render();return}
if(e.target.id==="archiveBack"){state.selectedArchiveMatch=null;render();return}
if(e.target.id==="pitchBack"){state.pitchSelectedId=null;state.pitchMatch=null;state.pitchError=null;render();return}
if(e.target.id==="pitchReload"){state.pitchIndex=null;state.pitchMatch=null;state.pitchSelectedId=null;state.pitchError=null;render();return}
if(e.target.id==="selectAllEvents"){document.querySelectorAll("[data-event]").forEach(x=>x.checked=true);return}
if(e.target.id==="evaluateEvents"){evaluateSelectedEvents();return}
if(["autoDateAll","autoDateToday","autoDateTomorrow"].includes(e.target.id)){const dates=[...document.querySelectorAll("[data-auto-date]")];dates.forEach(x=>x.checked=e.target.id==="autoDateAll"||(e.target.id==="autoDateToday"&&x.dataset.autoDate===dates[0]?.dataset.autoDate)||(e.target.id==="autoDateTomorrow"&&x.dataset.autoDate===dates[1]?.dataset.autoDate));return}if(["autoSelectAll","autoSelectNone","autoSelectSerieA"].includes(e.target.id)){document.querySelectorAll("[data-auto-comp]").forEach(x=>x.checked=e.target.id==="autoSelectAll"||(e.target.id==="autoSelectSerieA"&&x.dataset.autoComp==="Serie A"));const count=document.querySelectorAll("[data-auto-comp]:checked").length,total=document.querySelectorAll("[data-auto-comp]").length;const label=$("#autoCompCount");if(label)label.textContent=count+"/"+total+" selezionate";return}if(e.target.id==="saveAutoHistory"){saveAutoHistory();return}if(e.target.id==="downloadAutoPdf"){downloadAutoPdf();return}if(e.target.id==="shareAutoSlip"){shareAutoSlip();return}if(e.target.id==="clearAutoHistory"){if(confirm("Cancellare tutto lo storico salvato su questo dispositivo?")){localStorage.removeItem("winpulse-auto-history");render()}return}if(e.target.id==="refreshOdds"||e.target.id==="refreshOdds"){loadOdds();return}if(e.target.id==="runAuto"||e.target.id==="runAutoAgain"){runAuto();return}
const playerAdd=e.target.closest(".player-prop-add");if(playerAdd){const p=state.playerAutoCandidates?.[Number(playerAdd.dataset.playerAdd)];if(!p||!isFutureFixture(p.fixture)){playerAdd.textContent="Partita iniziata";playerAdd.disabled=true;return}const market=p.playerName+" · "+p.market+" · "+p.selection;const exists=state.ticket.some(t=>t.home===p.fixture.home&&t.away===p.fixture.away&&t.market===market);if(!exists){state.ticket.push({home:p.fixture.home,away:p.fixture.away,market,prob:p.prob,odd:p.odd,bookmaker:p.bookmaker,player:p.playerName});persistTicket();playerAdd.textContent="Aggiunto ✓";playerAdd.disabled=true}else{playerAdd.textContent="Già aggiunto ✓";playerAdd.disabled=true}return}const ai=e.target.closest(".auto-add, .auto-crazy-add");if(ai){const x=ai.classList.contains("auto-crazy-add")?state.autoCrazyCandidates?.[Number(ai.dataset.crazyIndex)]:state.autoCandidates?.[Number(ai.dataset.index)];if(!x||!isFutureFixture(x.r)){ai.textContent="Partita iniziata";ai.disabled=true;return}const exists=state.ticket.some(t=>t.home===x.r.home&&t.away===x.r.away&&t.market===x.market);if(!exists){state.ticket.push({home:x.r.home,away:x.r.away,market:x.market,prob:x.prob,odd:x.odd||"",bookmaker:x.bookmaker||""});persistTicket();ai.textContent="Aggiunto ✓";ai.disabled=true}else{ai.textContent="Già aggiunto ✓";ai.disabled=true}return}
const pitchMatch=e.target.closest("[data-pitch-match]");if(pitchMatch){state.pitchSelectedId=pitchMatch.dataset.pitchMatch;state.pitchMatch=null;state.pitchError=null;render();return}
const pitchSort=e.target.closest("[data-pitch-sort]");if(pitchSort){const key=pitchSort.dataset.pitchSort;state.pitchSort={key,dir:state.pitchSort?.key===key?-state.pitchSort.dir:1};render();return}
const archiveMatch=e.target.closest("[data-archive-match]");if(archiveMatch){state.selectedArchiveMatch=(state.matchArchive?.matches||[]).find(m=>String(m.id)===archiveMatch.dataset.archiveMatch)||null;render();return}
if(e.target.id==="countriesBack"){state.selectedCountry=null;render();return}const country=e.target.closest("[data-country]");if(country){state.selectedCountry=country.dataset.country;render();return}const nav=e.target.closest("[data-page]");if(nav){e.preventDefault();setPage(nav.dataset.page);return}const comp=e.target.closest("[data-comp]");if(comp){$("#competition").value=comp.dataset.comp;state.competition=comp.dataset.comp;state.selectedCountry=null;loadCompetition();setPage("standings");return}const fx=e.target.closest("[data-fixture]");if(fx){selectFixture(fx.dataset.fixture);return}const add=e.target.closest(".add-market");if(add&&state.selected){state.ticket.push({home:state.selected.home,away:state.selected.away,market:add.dataset.market,prob:Number(add.dataset.prob),odd:add.dataset.odd||""});persistTicket();setPage("builder");return}const rm=e.target.closest(".remove-ticket");if(rm){state.ticket.splice(Number(rm.dataset.remove),1);persistTicket();render();return}if(e.target.id==="createFullAutoTicket"){const picks=state.autoCandidates||[];if(!picks.length||picks.some(x=>!isFutureFixture(x.r))){alert("Una o più partite hanno raggiunto l'orario d'inizio. Genera nuovamente la proposta.");return}for(const x of picks){if(!state.ticket.some(t=>t.home===x.r.home&&t.away===x.r.away&&t.market===x.market))state.ticket.push({home:x.r.home,away:x.r.away,market:x.market,prob:x.prob,odd:x.odd||"",bookmaker:x.bookmaker||""})}persistTicket();setPage("builder");return}if(e.target.id==="saveTicketArchive"){if(saveCurrentTicket()){e.target.textContent="Salvata ✓";e.target.disabled=true}else alert("Aggiungi almeno una selezione.");return}const ss=e.target.closest("[data-slip-status]");if(ss){const rows=readSavedSlips(),x=rows.find(y=>y.id===ss.dataset.slipId);if(x){x.status=ss.dataset.slipStatus;x.statusSource="manual";writeWpStore("winpulse-saved-slips",rows);renderTicketArchive($("#content"))}return}if(e.target.id==="calcTicket"){let product=1,valid=true;document.querySelectorAll("[data-odd]").forEach(inp=>{const n=Number(inp.value);state.ticket[Number(inp.dataset.odd)].odd=n;if(!Number.isFinite(n)||n<=1)valid=false;else product*=n});persistTicket();const summary=$("#ticketSummary");summary.textContent=valid&&state.ticket.length?`Quota totale teorica: ${product.toFixed(2)} · Ritorno lordo su €10: €${(product*10).toFixed(2)}`:"Inserisci una quota valida (> 1.00) per ogni evento.";return}});

const competitionSelect=$("#competition");
competitionSelect.innerHTML=countryCompetitions().map(g=>'<optgroup label="'+esc(g.name)+'">'+g.items.map(x=>'<option value="'+esc(x.name)+'">'+esc(x.name)+'</option>').join("")+'</optgroup>').join("");
competitionSelect.value=state.competition;competitionSelect.classList.add("competition-native-select");
const competitionPicker=document.createElement("div");competitionPicker.className="competition-picker";
competitionPicker.innerHTML='<button type="button" class="competition-trigger" id="competitionTrigger" aria-expanded="false" aria-controls="competitionPanel"><span class="competition-trigger-main"><small>CAMPIONATO ATTIVO</small><strong id="competitionCurrent">'+esc(state.competition)+'</strong></span><span class="competition-trigger-action">Cambia <b>⌄</b></span></button><div class="competition-panel" id="competitionPanel" hidden><div class="competition-panel-head"><div><b>Scegli il campionato</b><small>Prima i principali tornei europei, poi tutte le altre competizioni.</small></div><button type="button" class="competition-close" aria-label="Chiudi">×</button></div><label class="competition-search-wrap"><span>⌕</span><input id="competitionSearch" type="search" placeholder="Cerca nazione o campionato…"></label><div class="competition-groups" id="competitionGroups"></div></div>';
competitionSelect.parentNode.insertBefore(competitionPicker,competitionSelect);
const competitionTrigger=$("#competitionTrigger"),competitionPanel=$("#competitionPanel"),competitionGroups=$("#competitionGroups"),competitionSearch=$("#competitionSearch");
const mainEurope=["ITA","ENG","ESP","GER","FRA","POR","NED","BEL","SCO","TUR","GRE"];
function renderCompetitionChoices(query=""){
 const groups=countryCompetitions(),q=query.trim().toLocaleLowerCase("it");
 const matches=g=>g.name.toLocaleLowerCase("it").includes(q)||g.items.some(x=>x.name.toLocaleLowerCase("it").includes(q));
 const main=groups.filter(g=>mainEurope.includes(g.code)&&matches(g)),other=groups.filter(g=>!mainEurope.includes(g.code)&&matches(g));
 const countryCard=g=>'<section class="competition-country-card"><div class="competition-country-heading"><span class="competition-country-flag">'+g.flag+'</span><span class="competition-country-name">'+esc(g.name)+'</span><span class="competition-country-count">'+g.items.length+' '+(g.items.length===1?"torneo":"tornei")+'</span></div><div class="competition-league-list">'+g.items.filter(x=>!q||g.name.toLocaleLowerCase("it").includes(q)||x.name.toLocaleLowerCase("it").includes(q)).map(x=>'<button type="button" class="competition-league-option '+(x.name===state.competition?"is-current":"")+'" data-choice-comp="'+esc(x.name)+'"><span>'+esc(x.name)+'</span><span>'+(x.name===state.competition?"✓":"→")+'</span></button>').join("")+'</div></section>';
 competitionGroups.innerHTML=(main.length?'<div class="competition-group-title">EUROPA · CAMPIONATI PRINCIPALI</div><div class="competition-country-grid">'+main.map(countryCard).join("")+'</div>':"")+(other.length?'<details class="competition-other" '+(q?'open':'')+'><summary>Altri campionati e coppe <span>'+other.reduce((n,g)=>n+g.items.length,0)+' competizioni</span></summary><div class="competition-other-list">'+other.map(countryCard).join("")+'</div></details>':"")+(main.length||other.length?"":'<div class="competition-no-results">Nessun campionato trovato. Prova con un altro nome.</div>');
}
const openCompetitionPicker=()=>{competitionPanel.hidden=false;competitionTrigger.setAttribute("aria-expanded","true");competitionSearch.value="";renderCompetitionChoices();setTimeout(()=>competitionSearch.focus(),30)};
const closeCompetitionPicker=()=>{competitionPanel.hidden=true;competitionTrigger.setAttribute("aria-expanded","false")};
competitionTrigger.addEventListener("click",()=>competitionPanel.hidden?openCompetitionPicker():closeCompetitionPicker());
competitionPicker.querySelector(".competition-close").addEventListener("click",closeCompetitionPicker);
competitionSearch.addEventListener("input",()=>renderCompetitionChoices(competitionSearch.value));
competitionGroups.addEventListener("click",e=>{const option=e.target.closest("[data-choice-comp]");if(!option)return;competitionSelect.value=option.dataset.choiceComp;competitionSelect.dispatchEvent(new Event("change",{bubbles:true}));$("#competitionCurrent").textContent=option.dataset.choiceComp;closeCompetitionPicker()});
document.addEventListener("click",e=>{if(!competitionPicker.contains(e.target))closeCompetitionPicker()});
document.addEventListener("keydown",e=>{if(e.key==="Escape")closeCompetitionPicker()});
competitionSelect.addEventListener("change",e=>{state.competition=e.target.value;state.selected=null;state.playerPage=0;$("#competitionCurrent").textContent=state.competition;loadCompetition()});
$("#matchSelect").addEventListener("change",e=>{if(e.target.value!=="")selectFixture(e.target.value)});$("#refresh").addEventListener("click",()=>{state.cache={};state.playerFeed=null;state.playerData=null;state.playerPage=0;state.playerFeedError=null;state.playerDataError=null;state.matchArchiveIndex=null;state.matchArchive=null;state.matchArchiveError=null;state.selectedArchiveMatch=null;state.pitchIndex=null;state.pitchIndexLoading=false;state.pitchLoadingMatch=false;state.pitchMatch=null;state.pitchSelectedId=null;state.pitchError=null;loadCompetition();if(["players","playerarchive","matcharchive"].includes(state.page))render()});const mobileMenu=$("#mobileMenu"),sidebar=$("#sidebar"),mobileOverlay=$("#mobileOverlay");const closeMobileMenu=()=>{sidebar.classList.remove("open");mobileOverlay.classList.remove("visible");document.body.classList.remove("menu-open");mobileMenu.setAttribute("aria-expanded","false")};mobileMenu.addEventListener("click",()=>{const open=sidebar.classList.toggle("open");mobileOverlay.classList.toggle("visible",open);document.body.classList.toggle("menu-open",open);mobileMenu.setAttribute("aria-expanded",String(open))});mobileOverlay.addEventListener("click",closeMobileMenu);document.addEventListener("keydown",e=>{if(e.key==="Escape")closeMobileMenu()});document.addEventListener("click",e=>{if(sidebar.classList.contains("open")&&!sidebar.contains(e.target)&&!mobileMenu.contains(e.target)&&!mobileOverlay.contains(e.target))closeMobileMenu()});$("#navigation").addEventListener("click",e=>{if(e.target.closest("[data-page]"))closeMobileMenu()});
const navSearch=$("#navSearch");
if(navSearch){navSearch.addEventListener("input",()=>{const q=navSearch.value.trim().toLocaleLowerCase("it");const home=$("#navigation [data-page=home]");if(home)home.hidden=!!q&&!home.textContent.toLocaleLowerCase("it").includes(q);let visible=0;document.querySelectorAll("#navigation .nav-group").forEach(group=>{const title=group.querySelector("summary")?.textContent.toLocaleLowerCase("it")||"",groupMatch=!!q&&title.includes(q);let count=0;group.querySelectorAll(".nav-item").forEach(item=>{const match=!q||groupMatch||item.textContent.toLocaleLowerCase("it").includes(q);item.hidden=!match;if(match)count++});group.hidden=!!q&&!count;group.open=!!q&&!!count});if(!q)document.querySelectorAll("#navigation .nav-group").forEach(group=>{group.querySelectorAll(".nav-item").forEach(item=>item.hidden=false)});});}
loadCompetition();
// Keep visible pre-match lists in sync with kickoff times (Europe/Rome).
setInterval(()=>{populateMatches();if(state.page==="auto"&&state.autoCandidates?.some(x=>!isFutureFixture(x.r))){state.autoCandidates=[];const box=$("#autoResults");if(box)box.innerHTML='<div class="notice warn">Una o più partite hanno raggiunto l’orario d’inizio. La proposta è stata disattivata: genera nuovamente per usare solo partite future.</div>'}if(["home","leagues"].includes(state.page))render();if(["odds","oddsoutliers","valuescanner"].includes(state.page)&&!state.oddsLoading&&Date.now()-state.marketOddsFetchedAt>21000000)loadOdds()},30000);
if("serviceWorker" in navigator && location.protocol.startsWith("http")){window.addEventListener("load",()=>navigator.serviceWorker.register("./sw.js?v=20261214-owner").catch(()=>{}))}

async function renderPublicPredictions(c){
 c.innerHTML='<div class="section-head"><div><h2>WINPULSE · Risultati verificati</h2><p>Archivio condiviso delle proposte registrate al momento della generazione.</p></div><button class="secondary" id="reloadPublicPredictions">Aggiorna</button></div><div class="empty">Caricamento archivio condiviso…</div>';
 try{const response=await fetch("./api/predictions",{cache:"no-store"});const data=await response.json();if(!response.ok)throw Error(data.error||"Archivio non disponibile");const rows=data.predictions||[];
 c.innerHTML='<div class="section-head"><div><h2>WINPULSE · Risultati verificati</h2><p>Ogni proposta conserva data e ora originali. Le quote del feed personale non vengono redistribuite.</p></div><button class="secondary" id="reloadPublicPredictions">Aggiorna</button></div><div class="grid"><div class="card"><div class="metric-label">BOLLE REGISTRATE</div><div class="metric-value">'+rows.length+'</div></div><div class="card"><div class="metric-label">VINCENTI</div><div class="metric-value">'+rows.filter(x=>x.status==="won").length+'</div></div><div class="card"><div class="metric-label">PERSE</div><div class="metric-value">'+rows.filter(x=>x.status==="lost").length+'</div></div><div class="card"><div class="metric-label">IN ATTESA</div><div class="metric-value">'+rows.filter(x=>x.status==="pending").length+'</div></div></div>'+(rows.length?rows.map(item=>'<div class="panel"><div class="section-head"><div><h3>'+new Date(item.savedAt).toLocaleString("it-IT")+'</h3><p>'+(item.competitions||[]).map(esc).join(" · ")+' · '+(item.picks||[]).length+' selezioni · Metodo WINPULSE</p></div><span class="tag '+(item.status==="won"?"tag-good":item.status==="lost"?"tag-warn":"gray")+'">'+(item.status==="won"?"VINCENTE":item.status==="lost"?"NON VINCENTE":item.status==="partial"?"PARZIALE":"IN ATTESA")+'</span></div><div class="fixture-list">'+(item.picks||[]).map(p=>'<div class="fixture"><div><b class="'+(p.result==="won"?"status-won-text":p.result==="lost"?"status-lost-text":"")+'">'+esc(p.home)+' – '+esc(p.away)+'</b><small>'+esc(p.competition)+' · '+fmtDate(p.date)+' · '+esc(p.market)+' · campione '+esc(p.sample)+'</small></div><div><b class="'+(p.result==="won"?"status-won-text":p.result==="lost"?"status-lost-text":"")+'">'+Number(p.prob).toFixed(1)+'%</b><small>'+(p.result==="won"?"Vinta":p.result==="lost"?"Persa":p.result==="void"?"Annullata (non ha giocato)":"In attesa")+'</small></div></div>').join("")+'</div></div>').join(""):'<div class="empty">Nessuna bolla è stata ancora registrata. Le nuove proposte salvate dal generatore compariranno qui.</div>')+'<p class="small-note">Lo storico completo resta visibile: non mostriamo soltanto le vincite. Le proposte non ancora valutabili restano in attesa; le percentuali sono stime e non garanzie.</p>';
 const refresh=$("#reloadPublicPredictions");if(refresh)refresh.addEventListener("click",()=>renderPublicPredictions(c));
 }catch(error){c.innerHTML='<div class="section-head"><div><h2>WINPULSE · Risultati verificati</h2></div></div><div class="notice warn">Archivio condiviso non ancora configurato: '+esc(error.message)+'. Occorre collegare il database D1 su Cloudflare.</div><p class="small-note">Le analisi continuano a essere salvate localmente finché il database condiviso non è attivo.</p>'}
}


// ===== Grafico rendimento quota del giorno (punto 6) =====
function dailyDoublesChart(rows){
 const done=rows.filter(x=>x.status==="won"||x.status==="lost").sort((a,b)=>String(a.published_at).localeCompare(String(b.published_at)));
 if(done.length<2)return '<section class="panel perf-chart"><div class="auto-kicker">📈 RENDIMENTO</div><h3>Andamento nel tempo</h3><p class="small-note">Il grafico compare dopo almeno 2 bolle chiuse (ora: '+done.length+'). Ogni bolla conta come 1 unità giocata.</p></section>';
 let bal=0,w=0;const pts=done.map((x,i)=>{if(x.status==="won"){bal+=Number(x.total_odds)-1;w++}else bal-=1;return {i,bal,rate:100*w/(i+1),x}});
 const W=640,H=220,P=28,min=Math.min(0,...pts.map(p=>p.bal)),max=Math.max(0.5,...pts.map(p=>p.bal)),sx=i=>P+(W-2*P)*(pts.length===1?0:i/(pts.length-1)),sy=v=>H-P-(H-2*P)*(v-min)/(max-min||1);
 const line=pts.map((p,i)=>(i?"L":"M")+sx(p.i).toFixed(1)+" "+sy(p.bal).toFixed(1)).join(" "),area=line+" L"+sx(pts.at(-1).i).toFixed(1)+" "+sy(min).toFixed(1)+" L"+sx(0).toFixed(1)+" "+sy(min).toFixed(1)+" Z";
 const last=pts.at(-1),roi=100*last.bal/pts.length;
 return '<section class="panel perf-chart"><div class="section-head"><div><div class="auto-kicker">📈 RENDIMENTO</div><h3>Andamento nel tempo</h3><p class="small-note">Bilancio cumulato giocando 1 unità su ogni bolla chiusa, alle quote bloccate alla pubblicazione.</p></div><span class="tag '+(last.bal>=0?"tag-good":"tag-warn")+'">'+(last.bal>=0?"+":"")+last.bal.toFixed(2)+' u · ROI '+(roi>=0?"+":"")+roi.toFixed(1)+'%</span></div>'+
 '<svg viewBox="0 0 '+W+' '+H+'" class="perf-svg" role="img" aria-label="Bilancio cumulato"><defs><linearGradient id="pfG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#C8FF3D"/><stop offset="1" stop-color="#22D3EE"/></linearGradient><linearGradient id="pfA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3DFFB0" stop-opacity=".25"/><stop offset="1" stop-color="#3DFFB0" stop-opacity="0"/></linearGradient></defs>'+
 '<line x1="'+P+'" x2="'+(W-P)+'" y1="'+sy(0).toFixed(1)+'" y2="'+sy(0).toFixed(1)+'" stroke="rgba(148,163,184,.35)" stroke-dasharray="4 4"/><text x="'+(W-P)+'" y="'+(sy(0)-6).toFixed(1)+'" fill="#8E9DB5" font-size="11" text-anchor="end">pareggio</text>'+
 '<path d="'+area+'" fill="url(#pfA)"/><path d="'+line+'" fill="none" stroke="url(#pfG)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'+
 pts.map(p=>'<circle cx="'+sx(p.i).toFixed(1)+'" cy="'+sy(p.bal).toFixed(1)+'" r="4" fill="'+(p.x.status==="won"?"#3DFFB0":"#FF5C7A")+'"><title>'+fmtDate(p.x.day)+' · '+(p.x.status==="won"?"vinta":"persa")+' · quota '+Number(p.x.total_odds).toFixed(2)+' · bilancio '+p.bal.toFixed(2)+'</title></circle>').join("")+
 '<text x="'+P+'" y="16" fill="#8E9DB5" font-size="11">'+max.toFixed(1)+' u</text><text x="'+P+'" y="'+(H-8)+'" fill="#8E9DB5" font-size="11">'+min.toFixed(1)+' u</text></svg>'+
 '<div class="perf-legend"><span><i style="background:#3DFFB0"></i>vinta</span><span><i style="background:#FF5C7A"></i>persa</span><span>% vinte: <b>'+last.rate.toFixed(0)+'%</b> su '+pts.length+' bolle</span></div></section>';
}
async function renderDailyDoubles(c){
 c.innerHTML='<div class="section-head"><div><h2>I Raddoppi di giornata</h2><p>Archivio completo delle schedine giornaliere, con quote bloccate e risultati verificati.</p></div><button class="secondary" id="reloadDailyDoubles">Aggiorna</button></div><div class="empty">Caricamento archivio…</div>';
 try{
  const response=await fetch("./api/daily-doubles",{cache:"no-store"}),data=await response.json();if(!response.ok)throw Error(data.error||"Archivio non disponibile");
  const rows=data.dailyDoubles||[];
  const won=rows.filter(x=>x.status==="won"),lost=rows.filter(x=>x.status==="lost"),pending=rows.filter(x=>x.status==="pending");
  const filter=state.dailyDoublesFilter||"all";
  const visible=filter==="won"?won:filter==="lost"?lost:filter==="pending"?pending:rows;
  const completed=won.length+lost.length,successRate=completed?((won.length/completed)*100).toFixed(1)+"%":"N/D";
  const cards='<div class="grid"><div class="card"><div class="metric-label">BOLLE PUBBLICATE</div><div class="metric-value">'+rows.length+'</div></div><div class="card"><div class="metric-label">VINTE</div><div class="metric-value">'+won.length+'</div></div><div class="card"><div class="metric-label">PERSE</div><div class="metric-value">'+lost.length+'</div></div><div class="card"><div class="metric-label">IN ATTESA</div><div class="metric-value">'+pending.length+'</div></div><div class="card"><div class="metric-label">SUCCESSO SU CONCLUSE</div><div class="metric-value">'+successRate+'</div><div class="metric-foot">'+completed+' schedine concluse</div></div></div>';
  const filters='<div class="actions" style="flex-wrap:wrap;margin:16px 0"><button class="'+(filter==="all"?"primary":"secondary")+'" data-daily-filter="all">Tutte ('+rows.length+')</button><button class="'+(filter==="pending"?"primary":"secondary")+'" data-daily-filter="pending">In attesa ('+pending.length+')</button><button class="'+(filter==="won"?"primary":"secondary")+'" data-daily-filter="won">Vinte ('+won.length+')</button><button class="'+(filter==="lost"?"primary":"secondary")+'" data-daily-filter="lost">Perse ('+lost.length+')</button></div>';
  const renderRow=item=>'<div class="panel" style="margin-bottom:13px"><div class="section-head"><div><h3>'+fmtDate(item.day)+' · '+(item.slot==="afternoon"?"RADDOPPIO 2":"RADDOPPIO 1")+'</h3><p>Pubblicata '+new Date(item.published_at).toLocaleString("it-IT")+' · Modello '+esc(item.model_version)+'</p></div><div><b class="auto-odd">'+Number(item.total_odds).toFixed(2)+'</b><small>Quota totale bloccata</small><span class="tag '+(item.status==="won"?"tag-good":item.status==="lost"?"tag-warn":"gray")+'">'+(item.status==="won"?"VINTA":item.status==="lost"?"PERSA":"IN ATTESA")+'</span><button class="linkish" data-dd-img="'+esc(String(item.id))+'" style="display:block;margin-top:6px">📸 Scarica immagine</button><button class="linkish" data-dd-video="'+esc(String(item.id))+'" style="display:block;margin-top:4px">🎬 Scarica video Short</button></div></div><div class="fixture-list">'+(item.selections||[]).map(p=>'<div class="fixture"><div><b>'+esc(p.home)+' – '+esc(p.away)+'</b><small>'+esc(p.competition)+' · '+fmtDate(p.date)+' ore '+esc(p.time||"N/D")+' · '+esc(p.market)+'</small><small>'+esc(bk(p.bookmaker))+' · quota '+Number(p.odd).toFixed(2)+' · '+Number(p.prob).toFixed(1)+'% stimata · campione '+esc(p.sample??"N/D")+'</small></div><div><b>'+(p.result==="won"?"Vinta":p.result==="lost"?"Persa":p.result==="void"?"Annullata (non ha giocato)":"In attesa")+'</b><small>'+(p.score?"Risultato "+esc(p.score):"Esito non ancora verificato")+'</small>'+(p.resultSourceUrl?'<small>Fonte: <a href="'+esc(p.resultSourceUrl)+'" target="_blank" rel="noopener">'+esc(p.resultSource||"risultato verificato")+'</a></small>':(p.resultSource?'<small>Fonte: '+esc(p.resultSource)+'</small>':""))+'</div></div>').join("")+'</div><p class="small-note">Controllo esiti: '+esc(item.settlement_source||"in attesa")+(item.settlement_checked_at?" · "+new Date(item.settlement_checked_at).toLocaleString("it-IT"):"")+'</p></div>';
  c.innerHTML='<div class="section-head"><div><h2>I Raddoppi giornalieri</h2><p>Ogni schedina viene conservata: nessuna vincita o perdita viene esclusa dallo storico.</p></div><div class="actions"><a class="secondary" href="/risultati" target="_blank" rel="noopener" style="text-decoration:none">Pagina pubblica ↗</a><button class="secondary" id="reloadDailyDoubles">Aggiorna</button></div></div>'+cards+dailyDoublesChart(rows)+filters+(visible.length?visible.map(renderRow).join(""):'<div class="empty">Nessuna schedina in questa categoria al momento.</div>')+'<p class="small-note">Le statistiche si riferiscono esclusivamente ai Raddoppi giornalieri. Le schedine ancora da completare restano in attesa; gli esiti non riconosciuti dalla fonte non vengono indovinati. Quote e selezioni restano quelle registrate al momento della pubblicazione.</p>';
  c.querySelectorAll("[data-daily-filter]").forEach(btn=>btn.addEventListener("click",()=>{state.dailyDoublesFilter=btn.dataset.dailyFilter;renderDailyDoubles(c)}));c.querySelectorAll("[data-dd-video]").forEach(btn=>btn.addEventListener("click",()=>{const it=rows.find(x=>String(x.id)===btn.dataset.ddVideo);if(it)dailyDoubleVideo(it,btn)}));c.querySelectorAll("[data-dd-img]").forEach(btn=>btn.addEventListener("click",()=>{const it=rows.find(x=>String(x.id)===btn.dataset.ddImg);if(it)dailyDoubleImage(it)}));
  const refresh=$("#reloadDailyDoubles");if(refresh)refresh.addEventListener("click",()=>renderDailyDoubles(c));
 }catch(error){c.innerHTML='<div class="section-head"><div><h2>I Raddoppi giornalieri</h2></div></div><div class="notice warn">Archivio non ancora operativo: '+esc(error.message)+'. Verifica il collegamento del database D1 (WINPULSE_DB) e la disponibilità del servizio.</div><p class="small-note">Nessuna schedina viene inventata o pubblicata se database e dati non sono disponibili.</p>'}
}

// Cloudflare Pages redeploy trigger: bounded odds feed is ready for production.

if(!state.alertTimerStarted){
 state.alertTimerStarted=true;
 setInterval(()=>{
  if(document.visibilityState!=="visible"||!readSmartAlertRules().length)return;
  const last=Number(state.smartAlertLastChecked||0);
  if(Date.now()-last>=10*60*1000)checkSmartAlerts(true);
 },60000);
}
// Team xG (PitchAPI) used by the model: loaded once, attached lazily to result rows.
fetch("./data/pitchapi/team-xg.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>{if(d?.matches?.length){state.teamXg=d.matches;if(["analysis","home","radar","auto"].includes(state.page))render()}}).catch(()=>{});
// Self-calibrated model parameters (scripts/tune_model.mjs, refreshed with the PitchAPI archive).
fetch("./data/pitchapi/model-params.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>{if(d?.params){Object.assign(MODEL_PARAMS,d.params);state.modelTuning=d;if(["analysis","modelaccuracy"].includes(state.page))render()}}).catch(()=>{});
// Upcoming matches: designated referees and predicted/confirmed line-ups (PitchAPI, refreshed by the archive job).
fetch("./data/pitchapi/upcoming.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>{state.upcoming=d?.matches||[];state.lineupsLoadedAt=Date.now();state.upcomingMeta={generatedAt:d?.generatedAt,lineupsCheckedAt:d?.lineupsCheckedAt};if(["analysis","lineups"].includes(state.page))render()}).catch(()=>{state.upcoming=[]});
// Deep links such as /#dailydoubles (used by notifications) open the right page.
// Numeri della pagina iniziale presi dai dati veri (partite usate per verificare il modello, competizioni disponibili).
;(()=>{const comps=document.getElementById("heroComps"),sel=document.getElementById("competition");const fill=()=>{const n=sel?[...sel.options].filter(o=>o.value).length:0;if(comps&&n>=10)comps.textContent=String(n)};if(sel){fill();new MutationObserver(fill).observe(sel,{childList:true,subtree:true})}
fetch("./data/pitchapi/model-params.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).then(d=>{const m=Number(d?.sample?.matches),el=document.getElementById("heroMatches");if(el&&m>=100)el.textContent=String(Math.floor(m/100)*100).replace(/\B(?=(\d{3})+(?!\d))/g,".")+"+"}).catch(()=>{})})();
const openHashPage=()=>{const id=(location.hash||"").slice(1);if(/^[a-z0-9]+$/.test(id)&&(PAGE_ALIAS[id]||document.querySelector('#navigation [data-page="'+id+'"]')))setTimeout(()=>setPage(id),0)};openHashPage();window.addEventListener("hashchange",openHashPage);
// Accesso per Mister (assistente vocale): stato e costanti del sito.
window.__wp={get state(){return state},get C(){return {COMPS,SMART_TOP_COMPS,TODAY_GROUPS,PITCH_COMP_ALIAS}}};

// Installa l'app (PWA): bottone che compare solo quando il telefono permette l'installazione
(()=>{
 const standalone=()=>matchMedia("(display-mode: standalone)").matches||navigator.standalone===true;
 if(standalone())return;
 let deferred=null;
 const dismissedAt=+(localStorage.getItem("winpulse-install-dismissed")||0);
 if(Date.now()-dismissedAt<3*864e5)return;
 const bar=document.createElement("div");bar.className="install-bar";bar.hidden=true;
 const isIOS=/iphone|ipad|ipod/i.test(navigator.userAgent)&&!window.MSStream;
 bar.innerHTML='<img src="./icons/icon-192.png" alt="" width="40" height="40"><div class="install-text"><strong>Installa WINPULSE</strong><span>'+(isIOS?'Tocca Condividi e poi “Aggiungi alla schermata Home”':'Aprila come un\'app dalla schermata Home')+'</span></div>'+(isIOS?'':'<button type="button" class="install-go">Installa</button>')+'<button type="button" class="install-close" aria-label="Chiudi">✕</button>';
 const show=()=>{if(!bar.isConnected)document.body.appendChild(bar);bar.hidden=false};
 bar.addEventListener("click",async e=>{
  if(e.target.closest(".install-close")){bar.hidden=true;try{localStorage.setItem("winpulse-install-dismissed",String(Date.now()))}catch{}return}
  if(e.target.closest(".install-go")&&deferred){deferred.prompt();try{await deferred.userChoice}catch{}deferred=null;bar.hidden=true}
 });
 window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();deferred=e;show()});
 window.addEventListener("appinstalled",()=>{bar.hidden=true;deferred=null});
 if(isIOS)setTimeout(show,4000);
})();

// ===== Calcolatore probabilità vera (scalata e multipla) =====
const CALC_KEY="winpulse-calc";
function calcState(){try{const s=JSON.parse(localStorage.getItem(CALC_KEY)||"null");if(s&&Array.isArray(s.rows))return s}catch{}return {mode:"multi",rows:[{name:"",odd:1.30,prob:""},{name:"",odd:1.30,prob:""},{name:"",odd:1.30,prob:""}],margin:5,bonus:true,stake:1,start:1,target:100,stepOdd:1.30}}
function saveCalc(s){try{localStorage.setItem(CALC_KEY,JSON.stringify(s))}catch{}}
const fmtPct=p=>p>=.1?(100*p).toFixed(1)+"%":p>=.001?(100*p).toFixed(2)+"%":(100*p).toFixed(4)+"%";
const oneIn=p=>p>0?"circa 1 volta su "+Math.round(1/p).toLocaleString("it-IT"):"—";
function renderCalculator(c){
 const s=calcState();
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / CALCOLATORE</div><h2>Probabilità vera</h2><p>Quante possibilità hai davvero di vincere una multipla o una scalata, togliendo il margine del bookmaker.</p></div></div>'+
 '<div class="actions" style="margin-bottom:12px"><button class="'+(s.mode==="multi"?"primary":"secondary")+'" data-calc-mode="multi">Multipla</button><button class="'+(s.mode==="ladder"?"primary":"secondary")+'" data-calc-mode="ladder">Scalata</button><button class="'+(s.mode==="cashout"?"primary":"secondary")+'" data-calc-mode="cashout">Cash out</button></div>'+
 '<div id="calcBody"></div>';
 c.querySelectorAll("[data-calc-mode]").forEach(b=>b.addEventListener("click",()=>{s.mode=b.dataset.calcMode;saveCalc(s);renderCalculator(c)}));
 const body=c.querySelector("#calcBody");
 if(s.mode==="cashout"){renderCashout(body,s);return}
 const settings='<div class="panel"><h3>Impostazioni</h3><div class="calc-grid"><label>Margine bookmaker %<input type="number" step="0.5" min="0" max="20" id="calcMargin" value="'+s.margin+'"></label>'+(s.mode==="multi"?'<label>Puntata €<input type="number" step="0.5" min="0.1" id="calcStake" value="'+s.stake+'"></label>':'')+'</div><small class="small-note">Il margine è la parte che il bookmaker si tiene su ogni quota: sulle partite principali di solito è tra il 4% e il 7%.</small></div>';
 if(s.mode==="multi"){
  body.innerHTML='<div class="panel"><h3>Eventi</h3><div id="calcRows"></div><div class="actions" style="flex-wrap:wrap;margin-top:10px"><button class="secondary" id="calcAdd">+ Aggiungi evento</button><button class="secondary" id="calcImport">Prendi dalla mia schedina</button><button class="secondary" id="calcClear">Svuota</button></div><small class="small-note">"Stima %" è facoltativa: se la conosci (per esempio dall\'analisi WINPULSE) il calcolo la usa al posto della quota.</small></div>'+settings+'<div id="calcOut"></div>';
  const rowsBox=body.querySelector("#calcRows");
  const drawRows=()=>{rowsBox.innerHTML=s.rows.map((r,i)=>'<div class="calc-row"><span class="calc-n">'+(i+1)+'</span><input type="text" placeholder="Partita / giocata" data-f="name" data-i="'+i+'" value="'+esc(r.name||"")+'"><input type="number" step="0.01" min="1.01" placeholder="Quota" data-f="odd" data-i="'+i+'" value="'+(r.odd||"")+'"><input type="number" step="1" min="1" max="99" placeholder="Stima %" data-f="prob" data-i="'+i+'" value="'+(r.prob||"")+'"><button class="linkish" data-del="'+i+'" aria-label="Togli">✕</button></div>').join("")};
  drawRows();
  rowsBox.addEventListener("input",e=>{const t=e.target,i=+t.dataset.i;if(!s.rows[i])return;s.rows[i][t.dataset.f]=t.dataset.f==="name"?t.value:(t.value===""?"":Number(t.value));saveCalc(s);out()});
  rowsBox.addEventListener("click",e=>{const d=e.target.closest("[data-del]");if(!d)return;s.rows.splice(+d.dataset.del,1);saveCalc(s);drawRows();out()});
  body.querySelector("#calcAdd").addEventListener("click",()=>{s.rows.push({name:"",odd:1.30,prob:""});saveCalc(s);drawRows();out()});
  body.querySelector("#calcClear").addEventListener("click",()=>{s.rows=[{name:"",odd:"",prob:""}];saveCalc(s);drawRows();out()});
  body.querySelector("#calcImport").addEventListener("click",()=>{const t=(state.ticket||[]).filter(x=>Number(x.odd)>1);if(!t.length){alertBox("La tua schedina è vuota o senza quote.");return}s.rows=t.map(x=>({name:x.home+" – "+x.away+" · "+x.market,odd:Number(x.odd),prob:x.prob?Math.round(Number(x.prob)):""}));saveCalc(s);drawRows();out()});
 }else{
  body.innerHTML='<div class="panel"><h3>La scalata</h3><div class="calc-grid"><label>Parti con €<input type="number" step="0.5" min="0.1" id="ladStart" value="'+s.start+'"></label><label>Vuoi arrivare a €<input type="number" step="1" min="1" id="ladTarget" value="'+s.target+'"></label><label>Quota a ogni passo<input type="number" step="0.01" min="1.05" id="ladOdd" value="'+s.stepOdd+'"></label></div><small class="small-note">Ogni volta rigiochi tutto quello che hai vinto.</small></div>'+settings+'<div id="calcOut"></div>';
  body.querySelectorAll("#ladStart,#ladTarget,#ladOdd").forEach(x=>x.addEventListener("input",()=>{s.start=+body.querySelector("#ladStart").value;s.target=+body.querySelector("#ladTarget").value;s.stepOdd=+body.querySelector("#ladOdd").value;saveCalc(s);out()}));
 }
 body.querySelector("#calcMargin").addEventListener("input",e=>{s.margin=+e.target.value||0;saveCalc(s);out()});
 const st=body.querySelector("#calcStake");if(st)st.addEventListener("input",e=>{s.stake=+e.target.value||0;saveCalc(s);out()});
 function alertBox(msg){const o=body.querySelector("#calcOut");o.insertAdjacentHTML("afterbegin",'<div class="notice warn">'+esc(msg)+'</div>')}
 const trueP=(odd,prob)=>prob>0&&prob<100?prob/100:(1/odd)/(1+(s.margin||0)/100);
 function out(){
  const o=body.querySelector("#calcOut");
  if(s.mode==="ladder"){
   const q=s.stepOdd,start=s.start,target=s.target;
   if(!(q>1&&start>0&&target>start)){o.innerHTML='<div class="notice">Inserisci una quota maggiore di 1 e un traguardo più alto della partenza.</div>';return}
   const n=Math.ceil(Math.log(target/start)/Math.log(q)-1e-9),end=start*Math.pow(q,n),p1=trueP(q),P=Math.pow(p1,n);
   const alt=[1.15,1.20,1.30,1.50,1.80,2.00,2.50].map(x=>{const k=Math.ceil(Math.log(target/start)/Math.log(x)-1e-9),pp=Math.pow(trueP(x),k);return '<tr'+(Math.abs(x-q)<.001?' class="calc-on"':'')+'><td>'+x.toFixed(2)+'</td><td>'+k+'</td><td>'+fmtPct(pp)+'</td></tr>'}).join("");
   o.innerHTML='<div class="grid"><div class="card"><div class="metric-label">VITTORIE DI FILA</div><div class="metric-value">'+n+'</div><div class="metric-foot">arrivi a €'+end.toFixed(2)+'</div></div><div class="card"><div class="metric-label">PROBABILITÀ VERA</div><div class="metric-value">'+fmtPct(P)+'</div><div class="metric-foot">'+oneIn(P)+'</div></div><div class="card"><div class="metric-label">OGNI PASSO</div><div class="metric-value">'+fmtPct(p1)+'</div><div class="metric-foot">quota '+q.toFixed(2)+' senza margine</div></div></div>'+
   '<section class="panel"><h3>E con altre quote?</h3><div class="table-wrap"><table class="ref-table"><thead><tr><th>Quota</th><th>Passi</th><th>Probabilità</th></tr></thead><tbody>'+alt+'</tbody></table></div><p class="small-note">A ogni passo il bookmaker trattiene il suo margine: più passi servono, più la matematica va contro di te. Su 100 persone che provano questa scalata, ne arrivano in fondo circa '+(100*P<1?"meno di 1":Math.round(100*P))+'.</p></section>';
   return;
  }
  const rows=s.rows.map((r,i)=>({...r,i,odd:Number(r.odd),prob:Number(r.prob)})).filter(r=>r.odd>1);
  if(!rows.length){o.innerHTML='<div class="notice">Aggiungi almeno un evento con la quota.</div>';return}
  const odds=rows.map(r=>r.odd),tot=odds.reduce((a,b)=>a*b,1),bonus=1;
  const ps=rows.map(r=>trueP(r.odd,r.prob)),P=ps.reduce((a,b)=>a*b,1),win=s.stake*tot*bonus,ev=P*win-s.stake;
  const weak=rows.map((r,k)=>({r,p:ps[k]})).sort((a,b)=>a.p-b.p).slice(0,Math.min(3,rows.length));
  const without=w=>P/w.p;
  const usedModel=rows.some(r=>r.prob>0&&r.prob<100);
  o.innerHTML='<div class="grid"><div class="card"><div class="metric-label">QUOTA TOTALE</div><div class="metric-value">'+(tot*bonus).toFixed(2)+'</div><div class="metric-foot">'+rows.length+' eventi</div></div><div class="card"><div class="metric-label">VINCITA POSSIBILE</div><div class="metric-value">€'+win.toFixed(2)+'</div><div class="metric-foot">puntando €'+(+s.stake).toFixed(2)+'</div></div><div class="card"><div class="metric-label">PROBABILITÀ VERA</div><div class="metric-value">'+fmtPct(P)+'</div><div class="metric-foot">'+oneIn(P)+'</div></div><div class="card"><div class="metric-label">VALORE ATTESO</div><div class="metric-value '+(ev>=0?"sheet-good":"sheet-low")+'">'+(ev>=0?"+":"−")+'€'+Math.abs(ev).toFixed(2)+'</div><div class="metric-foot">in media, per giocata</div></div></div>'+
  '<section class="panel"><h3>Gli eventi più a rischio</h3><div class="fixture-list">'+weak.map(w=>'<div class="fixture"><div><b>'+esc(w.r.name||("Evento "+(w.r.i+1)))+'</b><small>quota '+w.r.odd.toFixed(2)+' · entra '+fmtPct(w.p)+(w.r.prob>0?' (tua stima)':'')+'</small></div><div><small>Senza questo evento la schedina entra il <b>'+fmtPct(without(w))+'</b></small></div></div>').join("")+'</div>'+
  '<p class="small-note">'+(ev<0?'Il valore atteso è negativo: ripetendo tante volte questa schedina, in media si perde. ':'Il valore atteso è positivo solo se le tue stime % sono giuste. ')+(usedModel?'Per gli eventi con "Stima %" ho usato la tua stima; per gli altri la quota senza margine.':'Le probabilità vengono dalle quote, tolto il margine.')+' Le partite di una multipla sono trattate come indipendenti.</p></section>';
 }
 out();
}

// ===== Il mio saldo (soldi veri) e tetto di spesa =====
const BANK_KEY="winpulse-bankroll";
function bankState(){try{const s=JSON.parse(localStorage.getItem(BANK_KEY)||"null");if(s&&Array.isArray(s.entries))return s}catch{}return {limit:0,entries:[]}}
function saveBank(s){try{localStorage.setItem(BANK_KEY,JSON.stringify(s))}catch{}}
function bankMonth(s,ym){const e=s.entries.filter(x=>String(x.date).slice(0,7)===ym);const staked=e.reduce((a,x)=>a+(+x.stake||0),0),won=e.reduce((a,x)=>a+(+x.win||0),0);return {e,staked,won,net:won-staked}}
function renderBankroll(c){
 const s=bankState(),today=new Date().toLocaleDateString("en-CA",{timeZone:"Europe/Rome"}),ym=today.slice(0,7);
 const m=bankMonth(s,ym),lim=+s.limit||0,used=lim?m.staked/lim:0;
 const months=[...new Set(s.entries.map(x=>String(x.date).slice(0,7)))].sort().reverse();
 const monthName=k=>new Date(k+"-15").toLocaleDateString("it-IT",{month:"long",year:"numeric"});
 const warn=lim?(used>=1?'<div class="notice warn"><b>Hai superato il tetto di questo mese.</b> Hai giocato €'+m.staked.toFixed(2)+' su €'+lim.toFixed(2)+'. Il consiglio è fermarti fino al mese prossimo.</div>':used>=.8?'<div class="notice warn">Sei all\'80% del tetto del mese: restano €'+(lim-m.staked).toFixed(2)+'.</div>':''):'<div class="notice">Imposta un tetto di spesa mensile: il sito ti avvisa quando ti avvicini.</div>';
 c.innerHTML='<div class="section-head"><div><div class="auto-kicker">WINPULSE / PERSONALE</div><h2>Il mio saldo</h2><p>Quanto giochi e quanto vinci davvero, mese per mese. I dati restano solo su questo telefono.</p></div></div>'+warn+
 '<div class="grid"><div class="card"><div class="metric-label">GIOCATO A '+esc(monthName(ym).toUpperCase())+'</div><div class="metric-value">€'+m.staked.toFixed(2)+'</div><div class="metric-foot">'+m.e.length+' giocate</div></div><div class="card"><div class="metric-label">VINTO</div><div class="metric-value">€'+m.won.toFixed(2)+'</div></div><div class="card"><div class="metric-label">SALDO DEL MESE</div><div class="metric-value '+(m.net>=0?"sheet-good":"sheet-low")+'">'+(m.net>=0?"+":"−")+'€'+Math.abs(m.net).toFixed(2)+'</div></div><div class="card"><div class="metric-label">TETTO DEL MESE</div><div class="metric-value">'+(lim?'€'+lim.toFixed(0):'—')+'</div><div class="metric-foot">'+(lim?Math.round(100*used)+'% usato':'non impostato')+'</div>'+(lim?'<div class="bank-bar"><span style="width:'+Math.min(100,100*used).toFixed(0)+'%;background:'+(used>=1?'#ff5d6c':used>=.8?'#ffc53d':'#3dffb0')+'"></span></div>':'')+'</div></div>'+
 (()=>{const w=bankLastWeek(s);return w.e.length?'<div class="notice"><b>Settimana scorsa</b> ('+w.label+'): giocati €'+w.staked.toFixed(2)+', vinti €'+w.won.toFixed(2)+' → <b class="'+(w.net>=0?"sheet-good":"sheet-low")+'">'+(w.net>=0?"+":"−")+'€'+Math.abs(w.net).toFixed(2)+'</b></div>':""})()+'<section class="panel"><h3>Aggiungi una giocata</h3><div class="calc-grid"><label>Data<input type="date" id="bkDate" value="'+today+'"></label><label>Giocato €<input type="number" step="0.5" min="0" id="bkStake" placeholder="es. 5"></label><label>Vinto €<input type="number" step="0.01" min="0" id="bkWin" placeholder="0 se persa"></label><label>Nota<input type="text" id="bkNote" placeholder="es. multipla Serie A"></label></div><div class="actions" style="margin-top:10px"><button class="primary" id="bkAdd">Aggiungi</button></div><small class="small-note">Se la giocata è ancora in corso, lascia "Vinto" vuoto e aggiornalo dopo.</small></section>'+
 '<section class="panel"><h3>Tetto di spesa mensile</h3><div class="calc-grid"><label>Al massimo € al mese<input type="number" step="5" min="0" id="bkLimit" value="'+(lim||"")+'" placeholder="es. 50"></label></div><div class="actions" style="margin-top:10px"><button class="secondary" id="bkSaveLimit">Salva tetto</button></div></section>'+
 (months.length?'<section class="panel"><h3>Mese per mese</h3><div class="table-wrap"><table class="ref-table"><thead><tr><th>Mese</th><th>Giocato</th><th>Vinto</th><th>Saldo</th></tr></thead><tbody>'+months.map(k=>{const x=bankMonth(s,k);return '<tr><td>'+esc(monthName(k))+'</td><td>€'+x.staked.toFixed(2)+'</td><td>€'+x.won.toFixed(2)+'</td><td class="'+(x.net>=0?"sheet-good":"sheet-low")+'">'+(x.net>=0?"+":"−")+'€'+Math.abs(x.net).toFixed(2)+'</td></tr>'}).join("")+'</tbody></table></div>'+(()=>{const all=s.entries.reduce((a,x)=>a+(+x.win||0)-(+x.stake||0),0);return '<p class="small-note">Dall\'inizio: '+(all>=0?"+":"−")+'€'+Math.abs(all).toFixed(2)+'.</p>'})()+'</section>':'')+
 (s.entries.length?'<section class="panel"><h3>Giocate registrate</h3><div class="fixture-list">'+s.entries.slice().sort((a,b)=>String(b.date).localeCompare(String(a.date))).slice(0,60).map(x=>'<div class="fixture"><div><b>'+new Date(x.date+"T12:00").toLocaleDateString("it-IT")+(x.note?' · '+esc(x.note):'')+'</b><small>giocato €'+(+x.stake).toFixed(2)+' · '+(x.win===""||x.win==null?'in corso':'vinto €'+(+x.win).toFixed(2))+'</small></div><div class="actions"><button class="secondary" data-bk-win="'+x.id+'">Vinto?</button><button class="linkish" data-bk-del="'+x.id+'">Elimina</button></div></div>').join("")+'</div></section>':'')+
 '<p class="small-note">Il gioco è vietato ai minori e può causare dipendenza. Se senti di non avere più il controllo, chiama il Telefono Verde Nazionale per le problematiche legate al gioco d\'azzardo: 800 558822 (gratuito e anonimo).</p>';
 const val=id=>c.querySelector(id).value;
 c.querySelector("#bkAdd").addEventListener("click",()=>{const stake=+val("#bkStake");if(!(stake>0)){c.querySelector("#bkStake").focus();return}const w=val("#bkWin");const entry={id:Date.now().toString(36),date:val("#bkDate")||today,stake,win:w===""?"":+w,note:val("#bkNote").trim().slice(0,80)};s.entries.push(entry);saveBank(s);
  const mm=bankMonth(s,String(entry.date).slice(0,7));if(lim&&mm.staked>=lim*.8){const title=mm.staked>=lim?"Tetto superato":"Sei vicino al tetto";const bodyTxt="Questo mese hai giocato €"+mm.staked.toFixed(2)+" su €"+lim.toFixed(2)+".";try{if(typeof Notification!=="undefined"&&Notification.permission==="granted")navigator.serviceWorker?.ready.then(r=>r.showNotification("WINPULSE · "+title,{body:bodyTxt,icon:"./icons/icon-192.png",tag:"bankroll"}))}catch{}}
  renderBankroll(c)});
 c.querySelector("#bkSaveLimit").addEventListener("click",()=>{s.limit=Math.max(0,+val("#bkLimit")||0);saveBank(s);renderBankroll(c)});
 c.querySelectorAll("[data-bk-del]").forEach(b=>b.addEventListener("click",()=>{s.entries=s.entries.filter(x=>x.id!==b.dataset.bkDel);saveBank(s);renderBankroll(c)}));
 c.querySelectorAll("[data-bk-win]").forEach(b=>b.addEventListener("click",()=>{const x=s.entries.find(y=>y.id===b.dataset.bkWin);if(!x)return;const v=prompt("Quanto hai vinto? (0 se persa)",x.win===""?"":x.win);if(v===null)return;x.win=Math.max(0,+String(v).replace(",",".")||0);saveBank(s);renderBankroll(c)}));
}

// ===== Quote in calo (dal bot "quote") =====
async function renderOddsDrops(c){
 const head='<div class="section-head"><div><div class="auto-kicker">WINPULSE / MERCATO</div><h2>Quote in calo</h2><p>Quote principali scese del 12% o più dalla prima lettura. Un crollo spesso vuol dire notizie (infortuni, formazioni) o molti soldi giocati su quell\'esito.</p></div><button class="secondary" id="dropsReload">↻ Aggiorna</button></div>';
 c.innerHTML=head+'<div class="empty">Carico le quote in calo…</div>';
 let data;try{data=await fetch("./api/odds-drops",{cache:"no-store"}).then(r=>r.json())}catch{data={rows:[],error:"Collegamento non riuscito."}}
 if(state.page!=="oddsdrops")return;
 const rows=(data.rows||[]).filter(x=>Date.parse(x.start)>Date.now());
 const when=t=>new Date(t).toLocaleString("it-IT",{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"});
 c.innerHTML=head+(data.updatedAt?'<p class="small-note">Ultimo controllo: '+when(data.updatedAt)+'. Il controllo gira ogni ora; quando trova un calo nuovo ti arriva una notifica.</p>':'')+
 (rows.length?'<div class="fixture-list">'+rows.map(x=>'<div class="fixture"><div><b>'+esc(x.home)+' – '+esc(x.away)+'</b><small>'+esc(x.competition||"")+' · '+when(x.start)+'</small><small><b>'+esc(x.market)+'</b> · mediana di '+x.books+' bookmaker italiani</small></div><div style="text-align:right"><b class="sheet-low">'+Number(x.from).toFixed(2)+' → '+Number(x.to).toFixed(2)+'</b><small>−'+Number(x.drop).toFixed(0)+'% da '+when(x.since)+'</small></div></div>').join("")+'</div>':'<div class="empty">'+(data.error&&!data.updatedAt?esc(data.error)+' ':'')+'Nessun crollo di quota in questo momento. '+(data.updatedAt?'':'La lista si riempie dopo le prime ore di controllo del bot.')+'</div>')+
 '<p class="small-note">Una quota che scende non garantisce l\'esito: dice solo che il mercato ora lo ritiene più probabile, e il valore della quota è già più basso.</p>';
 const r=c.querySelector("#dropsReload");if(r)r.addEventListener("click",()=>renderOddsDrops(c));
}

// ===== Schedina come immagine (per WhatsApp, Instagram, YouTube) =====
async function slipImage({kicker="WINPULSE",title,subtitle="",picks=[],total=null,status="",footer=""}){
 const W=1080,rowH=118,H=Math.max(1080,420+picks.length*rowH+260);
 const cv=document.createElement("canvas");cv.width=W;cv.height=H;const g=cv.getContext("2d");
 const bg=g.createLinearGradient(0,0,W,H);bg.addColorStop(0,"#121a2e");bg.addColorStop(1,"#060912");g.fillStyle=bg;g.fillRect(0,0,W,H);
 const acc=g.createLinearGradient(0,0,W,0);acc.addColorStop(0,"#C8FF3D");acc.addColorStop(.55,"#3DFFB0");acc.addColorStop(1,"#22D3EE");
 g.fillStyle=acc;g.fillRect(0,0,W,10);
 const font=(w,s)=>w+" "+s+"px Sora, Inter, system-ui, sans-serif";
 const round=(x,y,w,h,r)=>{g.beginPath();g.moveTo(x+r,y);g.arcTo(x+w,y,x+w,y+h,r);g.arcTo(x+w,y+h,x,y+h,r);g.arcTo(x,y+h,x,y,r);g.arcTo(x,y,x+w,y,r);g.closePath()};
 const fit=(t,max,f)=>{g.font=f;t=String(t);if(g.measureText(t).width<=max)return t;while(t.length>3&&g.measureText(t+"…").width>max)t=t.slice(0,-1);return t+"…"};
 try{const img=new Image();img.src="./icons/icon-192.png";await img.decode();g.drawImage(img,70,70,96,96)}catch{}
 g.fillStyle="#e8eefc";g.font=font(800,52);g.fillText("WINPULSE",190,120);g.fillStyle="#8d9abb";g.font=font(600,24);g.fillText(kicker.toUpperCase(),192,158);
 g.fillStyle="#e8eefc";g.font=font(800,58);g.fillText(fit(title,W-140,font(800,58)),70,270);
 if(subtitle){g.fillStyle="#8d9abb";g.font=font(500,30);g.fillText(fit(subtitle,W-140,font(500,30)),70,318)}
 let y=370;
 for(const p of picks){
  round(70,y,W-140,rowH-16,22);g.fillStyle="rgba(255,255,255,.05)";g.fill();g.strokeStyle="rgba(61,255,176,.18)";g.lineWidth=2;g.stroke();
  const icon=p.result==="won"?"✅":p.result==="lost"?"❌":p.result==="void"?"↩️":"";
  g.fillStyle="#e8eefc";g.font=font(700,34);g.fillText(fit((icon?icon+" ":"")+p.match,W-380,font(700,34)),100,y+46);
  g.fillStyle="#3DFFB0";g.font=font(600,27);g.fillText(fit(p.market,W-380,font(600,27)),100,y+84);
  if(p.odd){g.textAlign="right";g.fillStyle="#C8FF3D";g.font=font(800,44);g.fillText(Number(p.odd).toFixed(2),W-100,y+66);g.textAlign="left"}
  y+=rowH;
 }
 y+=20;
 if(total){g.fillStyle="#8d9abb";g.font=font(600,28);g.fillText("QUOTA TOTALE",70,y+34);g.fillStyle=acc;g.font=font(800,84);g.fillText(Number(total).toFixed(2),70,y+120)}
 if(status){const col=status==="VINTA"?"#3DFFB0":status==="PERSA"?"#ff5d6c":"#ffc53d";g.font=font(800,40);const w=g.measureText(status).width+56;round(W-70-w,y+50,w,74,20);g.fillStyle=col+"26";g.fill();g.fillStyle=col;g.textAlign="right";g.fillText(status,W-98,y+101);g.textAlign="left"}
 g.fillStyle="#8d9abb";g.font=font(500,24);g.fillText(fit(footer||"winpulse.pages.dev",W-140,font(500,24)),70,H-60);
 const blob=await new Promise(r=>cv.toBlob(r,"image/png"));
 const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="winpulse-schedina.png";document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},60000);
}
function ticketImage(){
 const t=(state.ticket||[]);if(!t.length)return;
 const quoted=t.every(x=>Number(x.odd)>1),tot=quoted?t.reduce((a,x)=>a*Number(x.odd),1):null;
 return slipImage({kicker:"La mia schedina",title:t.length+(t.length===1?" evento":" eventi"),subtitle:new Date().toLocaleDateString("it-IT",{weekday:"long",day:"numeric",month:"long"}),picks:t.map(x=>({match:x.home+" – "+x.away,market:x.market+(x.player?" · "+x.player:""),odd:Number(x.odd)>1?Number(x.odd):null})),total:tot,footer:"Analisi WINPULSE · winpulse.pages.dev · gioca responsabilmente (18+)"});
}
function dailyDoubleImage(item){
 const st=item.status==="won"?"VINTA":item.status==="lost"?"PERSA":"IN ATTESA";
 return slipImage({kicker:"Quota del giorno · registrata prima delle partite",title:"Quota del giorno "+fmtDate(item.day),subtitle:"Pubblicata "+new Date(item.published_at).toLocaleString("it-IT",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}),picks:(item.selections||[]).map(p=>({match:p.home+" – "+p.away+(p.score?" ("+p.score+")":""),market:p.market,odd:p.odd,result:p.result})),total:item.total_odds,status:st,footer:"Tutti i risultati: winpulse.pages.dev/risultati · 18+"});
}

function bankLastWeek(s){
 const today=new Date().toLocaleDateString("en-CA",{timeZone:"Europe/Rome"}),d=new Date(today+"T12:00:00Z");while(d.getUTCDay()!==1)d.setUTCDate(d.getUTCDate()-1);
 const from=new Date(d.getTime()-7*864e5).toISOString().slice(0,10),to=new Date(d.getTime()-864e5).toISOString().slice(0,10);
 const e=(s.entries||[]).filter(x=>x.date>=from&&x.date<=to),staked=e.reduce((a,x)=>a+(+x.stake||0),0),won=e.reduce((a,x)=>a+(+x.win||0),0);
 const f=x=>new Date(x+"T12:00").toLocaleDateString("it-IT",{day:"numeric",month:"short"});
 return {from,e,staked,won,net:won-staked,label:f(from)+" – "+f(to)};
}
// Resoconto settimanale del saldo: una notifica alla prima apertura della settimana.
(()=>{try{
 const s=bankState(),w=bankLastWeek(s);if(!w.e.length||localStorage.getItem("winpulse-week-shown")===w.from)return;
 if(typeof Notification==="undefined"||Notification.permission!=="granted"||!("serviceWorker"in navigator))return;
 localStorage.setItem("winpulse-week-shown",w.from);
 navigator.serviceWorker.ready.then(r=>r.showNotification("WINPULSE · La tua settimana",{body:"Giocati €"+w.staked.toFixed(2)+", vinti €"+w.won.toFixed(2)+": saldo "+(w.net>=0?"+":"−")+"€"+Math.abs(w.net).toFixed(2)+".",icon:"./icons/icon-192.png",tag:"week",data:{url:"/#bankroll"}})).catch(()=>{});
}catch{}})();

// ===== Cash out: l'offerta del bookmaker è giusta? =====
function cashoutRows(){
 const live=state.liveAlertStatus||[],out=[];
 for(const p of followedPicks()){const l=live.find(x=>x.key===p.key);out.push({name:p.home+" – "+p.away+" · "+p.market,prob:l?Math.round(l.prob):"",live:!!l,where:l?(l.status==="finished"?"finale":l.minute+"'")+" "+l.h+"-"+l.a:""})}
 return out;
}
function renderCashout(body,s){
 s.co=s.co||{offer:"",win:"",rows:[]};
 if(!s.co.rows.length){s.co.rows=cashoutRows();if(!s.co.rows.length)s.co.rows=[{name:"",prob:""}]}
 body.innerHTML='<div class="panel"><h3>L\'offerta</h3><div class="calc-grid"><label>Il bookmaker ti offre €<input type="number" step="0.01" min="0" id="coOffer" value="'+(s.co.offer||"")+'" placeholder="es. 18"></label><label>Se vinci incassi €<input type="number" step="0.01" min="0" id="coWin" value="'+(s.co.win||"")+'" placeholder="es. 40"></label></div></div>'+
 '<div class="panel"><h3>Giocate ancora da decidere</h3><small class="small-note">Togli quelle già vinte. La % è la probabilità che la giocata entri da adesso alla fine'+(state.liveAlertStatus?.length?' (già compilata dai dati live dove disponibile)':' (accendi gli avvisi live in "Le mie statistiche" per averla compilata in automatico)')+'.</small><div id="coRows" style="margin-top:8px"></div><div class="actions" style="flex-wrap:wrap;margin-top:8px"><button class="secondary" id="coAdd">+ Aggiungi</button><button class="secondary" id="coReload">↻ Prendi dalle schedine di oggi</button></div></div><div id="coOut"></div>';
 const rowsBox=body.querySelector("#coRows");
 const draw=()=>{rowsBox.innerHTML=s.co.rows.map((r,i)=>'<div class="calc-row" style="grid-template-columns:1fr 84px 28px"><input type="text" data-co="name" data-i="'+i+'" value="'+esc(r.name||"")+'" placeholder="Giocata"><input type="number" min="1" max="100" step="1" data-co="prob" data-i="'+i+'" value="'+(r.prob||"")+'" placeholder="%"><button class="linkish" data-co-del="'+i+'">✕</button></div>'+(r.where?'<small class="small-note" style="margin:-4px 0 6px 4px;display:block">live: '+esc(r.where)+'</small>':'')).join("")};
 draw();
 rowsBox.addEventListener("input",e=>{const t=e.target,i=+t.dataset.i;if(!s.co.rows[i])return;s.co.rows[i][t.dataset.co]=t.dataset.co==="name"?t.value:(t.value===""?"":+t.value);saveCalc(s);out()});
 rowsBox.addEventListener("click",e=>{const d=e.target.closest("[data-co-del]");if(!d)return;s.co.rows.splice(+d.dataset.coDel,1);saveCalc(s);draw();out()});
 body.querySelector("#coAdd").addEventListener("click",()=>{s.co.rows.push({name:"",prob:""});saveCalc(s);draw();out()});
 body.querySelector("#coReload").addEventListener("click",async()=>{const cfg=liveAlertCfg();if(cfg.on)await liveAlertTick();s.co.rows=cashoutRows();if(!s.co.rows.length)s.co.rows=[{name:"",prob:""}];saveCalc(s);draw();out()});
 body.querySelectorAll("#coOffer,#coWin").forEach(x=>x.addEventListener("input",()=>{s.co.offer=+body.querySelector("#coOffer").value||"";s.co.win=+body.querySelector("#coWin").value||"";saveCalc(s);out()}));
 function out(){
  const o=body.querySelector("#coOut"),offer=+s.co.offer,win=+s.co.win,ps=s.co.rows.map(r=>+r.prob).filter(v=>v>0);
  if(!(offer>0&&win>0)||!ps.length){o.innerHTML='<div class="notice">Inserisci l\'offerta, la vincita possibile e la % di ogni giocata ancora aperta.</div>';return}
  const P=ps.reduce((a,v)=>a*Math.min(100,v)/100,1),fair=win*P,ratio=offer/fair;
  const verdict=ratio>=1.02?['sheet-good','L\'offerta è sopra il valore stimato della schedina.']:ratio>=.93?['sheet-good','L\'offerta è in linea con il valore stimato.']:ratio>=.8?['sheet-warn','Offerta sotto il valore stimato: l\'operatore trattiene '+(fair-offer).toFixed(2)+' € di margine rispetto al valore stimato.']:['sheet-low','Offerta molto sotto il valore stimato: circa '+fair.toFixed(2)+' € contro '+offer.toFixed(2)+' € offerti.'];
  o.innerHTML='<div class="grid"><div class="card"><div class="metric-label">PROBABILITÀ DI VINCERE</div><div class="metric-value">'+fmtPct(P)+'</div><div class="metric-foot">'+ps.length+' giocate ancora aperte</div></div><div class="card"><div class="metric-label">VALORE GIUSTO</div><div class="metric-value">€'+fair.toFixed(2)+'</div><div class="metric-foot">vincita × probabilità</div></div><div class="card"><div class="metric-label">OFFERTA</div><div class="metric-value '+verdict[0]+'">€'+offer.toFixed(2)+'</div><div class="metric-foot">'+Math.round(100*ratio)+'% del valore giusto</div></div></div><div class="notice"><b class="'+verdict[0]+'">'+verdict[1]+'</b></div><p class="small-note">Le probabilità live sono stime del modello WINPULSE dal minuto e dal risultato: non sanno di espulsioni recenti o infortuni in campo. Le giocate sono trattate come indipendenti.</p>';
 }
 out();
}

function renderReliability(c){
 const comp=state.competition,head='<div class="section-head"><div><div class="auto-kicker">WINPULSE / AFFIDABILITÀ</div><h2>Mercati affidabili · '+esc(comp)+'</h2><p>Il modello rifatto sulle ultime partite del campionato, usando ogni volta solo i dati di prima. Guarda le giocate date almeno al 60%: quante sono entrate davvero.</p></div></div>';
 state.relCache=state.relCache||{};const hit=state.relCache[comp];
 if(!(state.results||[]).length){c.innerHTML=head+'<div class="empty">Carico le partite del campionato…</div>';return}
 if(!hit){c.innerHTML=head+'<div class="empty">Rifaccio le previsioni sulle partite passate…</div>';setTimeout(()=>{try{state.relCache[comp]=marketReliability(state.results||[])}catch(e){state.relCache[comp]={error:e.message}}if(state.page==="reliability"&&state.competition===comp)renderReliability(c)},30);return}
 if(hit.error||!hit.matches){c.innerHTML=head+'<div class="empty">'+(hit.error?esc(hit.error):'Troppe poche partite giocate per una verifica in questo campionato.')+'</div>';return}
 const tag={buono:['tag-good','AFFIDABILE'],medio:['tag-warn','MEDIO'],debole:['tag-warn','DA EVITARE'],pochi:['gray','POCHI DATI']};
 const rows=Object.entries(hit.markets).sort((a,b)=>({buono:0,medio:1,pochi:2,debole:3}[a[1].verdict]-{buono:0,medio:1,pochi:2,debole:3}[b[1].verdict])||(b[1].gap??-1)-(a[1].gap??-1));
 c.innerHTML=head+'<div class="table-wrap"><table class="ref-table"><thead><tr><th>Mercato</th><th>Giocate ≥60%</th><th>Previsto</th><th>Entrate</th><th></th></tr></thead><tbody>'+rows.map(([k,s])=>'<tr><td><b>'+esc(k)+'</b></td><td>'+s.zn+'</td><td>'+(s.zn?Math.round(100*s.zp/s.zn)+'%':'—')+'</td><td class="'+(s.verdict==="debole"?"sheet-low":s.verdict==="buono"?"sheet-good":"")+'">'+(s.zn?Math.round(100*s.zw/s.zn)+'%':'—')+'</td><td><span class="tag '+tag[s.verdict][0]+'">'+tag[s.verdict][1]+'</span></td></tr>').join("")+'</tbody></table></div><p class="small-note">Verificate '+hit.matches+' partite. "Da evitare": le giocate entrano troppo meno del previsto per essere solo sfortuna. Con meno di 20 giocate il giudizio è sospeso. La Quota del giorno scarta in automatico i mercati da evitare di ogni campionato. Cambia campionato dal selettore in alto.</p>';
}

// ===== Video Short (9:16) della Quota del giorno, creato nel telefono: gratis, niente crediti =====
async function dailyDoubleVideo(item,btn){
 if(typeof MediaRecorder==="undefined"||!HTMLCanvasElement.prototype.captureStream){alert("Questo browser non può creare video. Usa Chrome aggiornato.");return}
 const old=btn?btn.textContent:"";if(btn){btn.disabled=true;btn.textContent="🎬 Creo il video…"}
 try{
 const W=1080,H=1920,cv=document.createElement("canvas");cv.width=W;cv.height=H;const g=cv.getContext("2d");
 const picks=item.selections||[],done=item.status==="won"||item.status==="lost",won=item.status==="won";
 const font=(w,s)=>w+" "+s+"px Sora, Inter, system-ui, sans-serif";
 let logo=null;try{logo=new Image();logo.src="./icons/icon-512.png";await logo.decode()}catch{logo=null}
 const ease=t=>t<0?0:t>1?1:1-Math.pow(1-t,3);
 const round=(x,y,w,h,r)=>{g.beginPath();g.moveTo(x+r,y);g.arcTo(x+w,y,x+w,y+h,r);g.arcTo(x+w,y+h,x,y+h,r);g.arcTo(x,y+h,x,y,r);g.arcTo(x,y,x+w,y,r);g.closePath()};
 const fit=(t,max,f)=>{g.font=f;t=String(t);while(t.length>3&&g.measureText(t).width>max)t=t.slice(0,-2)+"…";return t};
 const dur=4+picks.length*1.6+(done?3.2:2.2)+2.4;
 const draw=t=>{
  const bg=g.createLinearGradient(0,0,W,H);bg.addColorStop(0,"#14213f");bg.addColorStop(1,"#060912");g.fillStyle=bg;g.fillRect(0,0,W,H);
  // linea "battito" animata
  g.save();g.globalAlpha=.18;g.strokeStyle="#3DFFB0";g.lineWidth=6;g.beginPath();for(let x=0;x<=W;x+=12){const y=300+Math.sin(x/70+t*3)*18*(1+Math.sin(t*2))+(Math.abs((x+t*400)%360-180)<20?-60:0);x?g.lineTo(x,y):g.moveTo(x,y)}g.stroke();g.restore();
  const acc=g.createLinearGradient(0,0,W,0);acc.addColorStop(0,"#C8FF3D");acc.addColorStop(.55,"#3DFFB0");acc.addColorStop(1,"#22D3EE");
  const a0=ease(t/0.8);g.globalAlpha=a0;
  if(logo)g.drawImage(logo,W/2-90,120-40*(1-a0),180,180);
  g.textAlign="center";g.fillStyle="#e8eefc";g.font=font(800,64);g.fillText("WINPULSE",W/2,390);
  g.fillStyle=acc;g.font=font(800,92);g.fillText("QUOTA DEL GIORNO",W/2,540);
  g.fillStyle="#8d9abb";g.font=font(600,40);g.fillText(new Date(String(item.day).slice(0,10)+"T12:00").toLocaleDateString("it-IT",{weekday:"long",day:"numeric",month:"long"}),W/2,610);
  g.globalAlpha=1;g.textAlign="left";
  let y=700+Math.max(0,4-picks.length)*90;
  picks.forEach((p,i)=>{const k=ease((t-1.4-i*1.6)/0.7);if(k<=0){y+=210;return}g.save();g.globalAlpha=k;g.translate((1-k)*-120,0);
   round(60,y,W-120,180,30);g.fillStyle="rgba(255,255,255,.06)";g.fill();g.strokeStyle="rgba(61,255,176,.3)";g.lineWidth=3;g.stroke();
   g.fillStyle="#e8eefc";g.font=font(800,48);g.fillText(fit(p.home+" – "+p.away,W-400,font(800,48)),100,y+78);
   g.fillStyle="#3DFFB0";g.font=font(700,40);g.fillText(fit(p.market,W-420,font(700,40)),100,y+140);
   g.textAlign="right";g.fillStyle="#C8FF3D";g.font=font(800,66);g.fillText(Number(p.odd).toFixed(2),W-100,y+110);g.textAlign="left";
   if(done){const r=ease((t-(1.4+picks.length*1.6+0.4)-i*0.35)/0.3);if(r>0){g.globalAlpha=k*r;g.font=font(800,60);g.textAlign="right";g.fillText(p.result==="won"?"✅":p.result==="lost"?"❌":p.result==="void"?"↩️":"⏳",W-270,y+112+30*(1-r));g.textAlign="left"}}
   g.restore();y+=210});
  const tq=1.4+picks.length*1.6+(done?1.6:0.4),kq=ease((t-tq)/0.8);
  if(kq>0){g.globalAlpha=kq;g.textAlign="center";g.fillStyle="#8d9abb";g.font=font(700,44);g.fillText("QUOTA TOTALE",W/2,y+90);g.fillStyle=acc;g.font=font(800,190*(0.8+0.2*kq));g.fillText(Number(item.total_odds).toFixed(2),W/2,y+270);
   if(done){const col=won?"#3DFFB0":"#ff5d6c";g.font=font(800,96);g.fillStyle=col;g.fillText(won?"VINTA ✅":"PERSA ❌",W/2,y+420)}g.globalAlpha=1;g.textAlign="left"}
  const ke=ease((t-(dur-2.2))/0.6);if(ke>0){g.globalAlpha=ke;g.textAlign="center";g.fillStyle="#e8eefc";g.font=font(700,46);g.fillText(done?"Tutti i risultati, anche le perse:":"Registrata prima delle partite",W/2,H-250);g.fillStyle="#C8FF3D";g.font=font(800,54);g.fillText("winpulse.pages.dev/risultati",W/2,H-170);g.fillStyle="#8d9abb";g.font=font(500,30);g.fillText("Gioca responsabilmente · 18+",W/2,H-110);g.globalAlpha=1;g.textAlign="left"}
 };
 const types=["video/mp4;codecs=avc1","video/mp4","video/webm;codecs=vp9","video/webm"],type=types.find(x=>MediaRecorder.isTypeSupported(x))||"video/webm";
 const stream=cv.captureStream(30),rec=new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:6e6}),chunks=[];
 rec.ondataavailable=e=>e.data.size&&chunks.push(e.data);
 const stopped=new Promise(r=>rec.onstop=r);
 draw(0);rec.start(250);
 const t0=performance.now();
 await new Promise(res=>{const tick=()=>{const t=(performance.now()-t0)/1000;draw(Math.min(t,dur));if(t>=dur)return res();requestAnimationFrame(tick)};requestAnimationFrame(tick)});
 rec.stop();await stopped;stream.getTracks().forEach(x=>x.stop());
 const ext=type.includes("mp4")?"mp4":"webm",blob=new Blob(chunks,{type:type.split(";")[0]}),name="winpulse-quota-"+String(item.day).slice(0,10)+"."+ext;
 const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},60000);
 }finally{if(btn){btn.disabled=false;btn.textContent=old}}
}

// ===== Accesso riservato ai maggiorenni =====
(()=>{try{
 if(localStorage.getItem("winpulse-18")==="1"||typeof document==="undefined"||!document.body)return;
 const box=document.createElement("div");box.className="age-gate";box.setAttribute("role","dialog");box.setAttribute("aria-modal","true");
 box.innerHTML='<div class="age-card"><img src="./icons/icon-192.png" alt="" width="64" height="64"><h2>Sito riservato ai maggiorenni</h2><p>WINPULSE pubblica statistiche e quote sul calcio. Il gioco con vincita in denaro è vietato ai minori di 18 anni e può causare dipendenza.</p><div class="age-actions"><button class="primary" id="age-yes">Ho almeno 18 anni</button><button class="secondary" id="age-no">Non ho 18 anni</button></div><small>Entrando accetti i <a href="/legal/termini">Termini d\'uso</a> e l\'<a href="/legal/privacy">Informativa privacy</a>. Aiuto: Telefono Verde 800 558822.</small></div>';
 document.body.appendChild(box);
 box.querySelector("#age-yes").addEventListener("click",()=>{try{localStorage.setItem("winpulse-18","1")}catch{}box.remove()});
 box.querySelector("#age-no").addEventListener("click",()=>{box.querySelector(".age-card").innerHTML='<h2>Torna quando sarai maggiorenne</h2><p>WINPULSE non è disponibile per chi ha meno di 18 anni.</p>'});
}catch{}})();

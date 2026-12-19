// Dati di site/data/ letti da GitHub (versione più recente), con la copia del sito come riserva.
// Stessa logica di functions/_lib/site-data.js, scritta qui perché i test caricano questo file da solo.
const DATA_RAW="https://raw.githubusercontent.com/ciro988/analisi-quote-app/winpulse-web/site/data/";
async function fetchSiteData(path,request,init={}){const clean=String(path).replace(/^\.?\/?data\//,"").replace(/^\//,"");try{const remote=await fetch(DATA_RAW+clean,init);if(remote.ok)return remote}catch{}return fetch(new URL("/data/"+clean,request.url),init)}
const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{"content-type":"application/json; charset=utf-8","cache-control":"no-store","access-control-allow-origin":"same-origin"}});
const validText=(v,max=160)=>typeof v==="string"&&v.trim().length>0&&v.length<=max;
const optionalProbability=value=>{if(value===null||value===undefined||value==="")return null;const n=Number(value);return Number.isFinite(n)&&n>=0&&n<=100?n:null};
export async function onRequestOptions(){return new Response(null,{status:204,headers:{"access-control-allow-origin":"same-origin","access-control-allow-methods":"GET,POST,OPTIONS","access-control-allow-headers":"content-type"}})}
const COMP_SLUG={"Serie A":"ITA_1_serie-a","Serie B":"ITA_2_serie-b","Premier League":"ENG_1_premier-league","Championship":"ENG_2_championship","Bundesliga":"GER_1_bundesliga","2. Bundesliga":"GER_2_2-bundesliga","La Liga":"ESP_1_la-liga","Segunda División":"ESP_2_segunda-division","Ligue 1":"FRA_1_ligue-1","Ligue 2":"FRA_2_ligue-2","Eredivisie":"NED_1_eredivisie","Primeira Liga":"POR_1_primeira-liga","Belgian Pro League":"BEL_1_pro-league","Süper Lig":"TUR_1_super-lig","Brasileirão Série A":"BRA_1_serie-a","Liga Profesional Argentina":"ARG_1_liga-profesional","MLS":"USA_1_mls","Scottish Premiership":"SCO_1_premiership","Austrian Bundesliga":"AUT_1_bundesliga","Swiss Super League":"SUI_1_super-league","Greek Super League":"GRE_1_super-league","Saudi Pro League":"SAU_1_pro-league","J1 League":"JPN_1_j1-league","Champions League":"UEFA_1_champions-league","Europa League":"UEFA_1_europa-league","Conference League":"UEFA_1_conference-league","Argentina · Primera Nacional":"ARG_2_primera-nacional","Australia · A-League":"AUS_1_a-league","Belgium · Challenger Pro League":"BEL_2_challenger-pro-league","Bolivia · División Profesional":"BOL_1_division-profesional","Brazil · Série B":"BRA_2_serie-b","Bulgaria · Efbet Liga":"BUL_1_efbet-liga","Chile · Primera División":"CHI_1_primera-division","China · Super League":"CHN_1_super-league","Colombia · Primera A":"COL_1_primera-a","Croatia · HNL":"CRO_1_hnl","Cyprus · First Division":"CYP_1_first-division","Czechia · Chance Liga":"CZE_1_chance-liga","Denmark · Superliga":"DEN_1_superliga","Egypt · Premier League":"EGY_1_premier-league","England · League One":"ENG_3_league-one","England · League Two":"ENG_4_league-two","England · National League":"ENG_5_national-league","England · National League North":"ENG_6_national-league-north","England · National League South":"ENG_6_national-league-south","England · Northern Premier League":"ENG_7_northern-premier-league","Finland · Veikkausliiga":"FIN_1_veikkausliiga","Germany · 3. Liga":"GER_3_3-liga","Greece · Super League 2":"GRE_2_super-league-2","Hong Kong · Premier League":"HKG_1_premier-league","Hungary · NB I":"HUN_1_nb-i","Indonesia · Liga 1":"IDN_1_liga-1","India · Super League":"IND_1_super-league","Ireland · Premier Division":"IRE_1_premier-division","Ireland · First Division":"IRE_2_first-division","Ireland · National League":"IRE_3_national-league","Iceland · Besta deild":"ISL_1_besta-deild-karla","Israel · Premier League":"ISR_1_premier-league","Kazakhstan · Premier League":"KAZ_1_premier-league","South Korea · K League 1":"KOR_1_k-league-1","Morocco · Botola Pro":"MAR_1_botola-pro","Mexico · Liga MX":"MEX_1_liga-mx","Mexico · Liga de Expansión":"MEX_2_liga-expansion","North Macedonia · First League":"MKD_1_1-mfl","Netherlands · Eerste Divisie":"NED_2_eerste-divisie","Norway · Eliteserien":"NOR_1_eliteserien","Poland · Ekstraklasa":"POL_1_ekstraklasa","Poland · I Liga":"POL_2_division-1","Poland · II Liga":"POL_3_division-2","Portugal · Liga Portugal 2":"POR_2_liga-portugal-2","Romania · Liga I":"ROU_1_liga-1","South Africa · Premiership":"RSA_1_premiership","Russia · Premier League":"RUS_1_premier-liga","Scotland · Championship":"SCO_2_championship","Scotland · League One":"SCO_3_league-one","Scotland · League Two":"SCO_4_league-two","Slovakia · Nike Liga":"SVK_1_nike-liga","Slovenia · Prva Liga":"SVN_1_prva-liga","Sweden · Allsvenskan":"SWE_1_allsvenskan","Thailand · Thai League 1":"THA_1_thai-league-1","Turkey · 1. Lig":"TUR_2_1-lig","Ukraine · Premier League":"UKR_1_premier-league","USA · USL Championship":"USA_2_usl-championship","USA · USL League Two":"USA_3_usl-league-two","Wales · Cymru Premier":"WAL_1_cymru-premier","Wales · Cymru North":"WAL_2_cymru-north","Wales · Cymru South":"WAL_3_cymru-south"};
function csvRows(input){const rows=[];let row=[],value="",quoted=false;for(let i=0;i<input.length;i++){const ch=input[i];if(quoted){if(ch==='"'&&input[i+1]==='"'){value+='"';i++}else if(ch==='"')quoted=false;else value+=ch}else if(ch==='"')quoted=true;else if(ch===","){row.push(value);value=""}else if(ch==="\n"){row.push(value.replace(/\r$/,""));if(row.some(v=>v!==""))rows.push(row);row=[];value=""}else value+=ch}if(value||row.length){row.push(value);rows.push(row)}const heads=rows.shift()||[];return rows.map(r=>Object.fromEntries(heads.map((h,i)=>[h,(r[i]??"").trim()])))}
function scoreValue(value){if(value===null||value===undefined||String(value).trim()==="")return null;const n=Number(value);return Number.isFinite(n)&&n>=0?n:null}
function settle(m,p){
 const a=scoreValue(m.ft_home),b=scoreValue(m.ft_away);if(a===null||b===null)return "pending";
 let market=String(p.market||"");let home=a,away=b,total=a+b;
 if(market.startsWith("1T ")){home=scoreValue(m.ht_home);away=scoreValue(m.ht_away);if(home===null||away===null)return "pending";total=home+away;market=market.slice(3)}
 const result=home>away?"1":home===away?"X":"2";
 const tests={"1":result==="1","X":result==="X","2":result==="2","1X":result!=="2","X2":result!=="1","12":result!=="X","Goal":home>0&&away>0,"No Goal":home===0||away===0};
 if(Object.prototype.hasOwnProperty.call(tests,market))return tests[market]?"won":"lost";
 let match=market.match(/^(?:1T )?(Over|Under) (\d+(?:\.\d+)?)$/);
 if(match){const line=Number(match[2]),hit=match[1]==="Over"?total>line:total<line;return hit?"won":"lost"}
 match=market.match(/^Multigol (\d+)-(\d+)$/);
 if(match){const hit=total>=Number(match[1])&&total<=Number(match[2]);return hit?"won":"lost"}
 match=market.match(/^Risultato esatto (\d+)-(\d+)$/);
 if(match){const hit=a===Number(match[1])&&b===Number(match[2]);return hit?"won":"lost"}
 match=market.match(/^(Over|Under) (\d+(?:\.\d+)?) gol (casa|ospite)$/);
 if(match){const value=match[3]==="casa"?a:b,line=Number(match[2]),hit=match[1]==="Over"?value>line:value<line;return hit?"won":"lost"}
 if(market==="Handicap europeo casa -1")return (a-1)>b?"won":"lost";
 if(market==="Handicap europeo ospite +1")return (b+1)>=a?"won":"lost";
 return "pending";
}
const SPORT_SCORE_COMPETITIONS={
 "Serie A":"italian-serie-a","Premier League":"english-premier-league","Bundesliga":"bundesliga",
 "La Liga":"spanish-la-liga","Ligue 1":"french-ligue-1","Eredivisie":"dutch-eredivisie",
 "Primeira Liga":"portuguese-primeira-liga","Champions League":"uefa-champions-league",
 "Europa League":"uefa-europa-league","Conference League":"uefa-europa-conference-league",
 "England · League One":"english-football-league-one"
};
function predictionDate(value){return String(value||"").slice(0,10)}
function predictionTeam(value){return String(value||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]/g,"")}
function similarPredictionTeam(a,b){
 const x=predictionTeam(a),y=predictionTeam(b);
 return !!x&&!!y&&(x===y||(Math.min(x.length,y.length)>=5&&(x.includes(y)||y.includes(x))));
}
async function loadEspnConferenceResults(records){
 const groups=new Map();
 for(const record of records){
  let picks=[];try{picks=JSON.parse(record.picks_json||"[]")}catch{}
  for(const p of picks){
   if(p.result==="won"||p.result==="lost"||p.competition!=="Conference League")continue;
   const date=predictionDate(p.date);
   if(!/^\d{4}-\d{2}-\d{2}$/.test(date))continue;
   const list=groups.get(date)||[];list.push(p);groups.set(date,list);
  }
 }
 const found=new Map();
 await Promise.all([...groups.entries()].map(async([date,picks])=>{
  try{
   const compact=date.replace(/-/g,"");
   const response=await fetch("https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.europa.conference/scoreboard?dates="+compact+"&limit=500",{headers:{accept:"application/json"}});
   if(!response.ok)return;
   const payload=await response.json();
   for(const event of payload.events||[]){
    const competition=(event.competitions||[])[0],competitors=competition?.competitors||[];
    if(!competition||competitors.length<2)continue;
    const home=competitors.find(x=>x.homeAway==="home"),away=competitors.find(x=>x.homeAway==="away");
    const status=competition.status?.type||event.status?.type||{};
    if(!home||!away||status.completed!==true||String(status.state||"").toLowerCase()!=="post")continue;
    const h=scoreValue(home.score),a=scoreValue(away.score);
    if(h===null||a===null)continue;
    const eventDate=event.date?(()=>{const parts=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(event.date));const values=Object.fromEntries(parts.filter(x=>x.type!=="literal").map(x=>[x.type,x.value]));return values.year+"-"+values.month+"-"+values.day})():date;
    if(eventDate!==date)continue;
    const link=(event.links||[]).find(x=>x.href)?.href||"https://www.espn.com/soccer/";
    for(const pick of picks){
     if(!similarPredictionTeam(home.team?.displayName||home.team?.name,pick.home)||!similarPredictionTeam(away.team?.displayName||away.team?.name,pick.away))continue;
     const key=[date,predictionTeam(pick.home),predictionTeam(pick.away)].join("|");
     found.set(key,{ft_home:h,ft_away:a,source:"ESPN",sourceUrl:link});
    }
   }
  }catch{}
 }));
 return found;
}
async function loadSportScoreResults(records){
 const groups=new Map(),today=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
 for(const record of records){
  let picks=[];try{picks=JSON.parse(record.picks_json||"[]")}catch{}
  for(const p of picks){
   if(p.result==="won"||p.result==="lost")continue;
   const date=predictionDate(p.date);
   if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||date>today)continue;
   const competition=SPORT_SCORE_COMPETITIONS[p.competition]||"";
   const key=date+"|"+competition;
   const group=groups.get(key)||{date,competition,picks:[]};
   group.picks.push(p);groups.set(key,group);
  }
 }
 const found=new Map();
 const store=(group,match)=>{
  if(String(match.status||"").toLowerCase()!=="finished")return;
  const home=scoreValue(match.home_score),away=scoreValue(match.away_score);
  if(home===null||away===null||!match.home||!match.away)return;
  for(const p of group.picks){
   if(!similarPredictionTeam(match.home,p.home)||!similarPredictionTeam(match.away,p.away))continue;
   const key=[predictionDate(p.date),predictionTeam(p.home),predictionTeam(p.away)].join("|");
   const path=typeof match.url==="string"&&match.url.startsWith("/")?match.url:"/";
   found.set(key,{ft_home:home,ft_away:away,source:"SportScore",sourceUrl:"https://sportscore.com"+path});
  }
 };
 await Promise.all([...groups.values()].map(async group=>{
  try{
   const url="https://sportscore.com/api/v1/fixtures/?sport=football&date="+encodeURIComponent(group.date)+"&status=finished&limit=100"+(group.competition?"&competition="+encodeURIComponent(group.competition):"");
   const response=await fetch(url,{headers:{"accept":"application/json"}});
   if(!response.ok)return;
   const payload=await response.json();
   for(const match of Array.isArray(payload.matches)?payload.matches:[])store(group,match);
  }catch{}
 }));
 const byDate=new Map();
 for(const group of groups.values()){
  const missing=group.picks.filter(p=>!found.has([predictionDate(p.date),predictionTeam(p.home),predictionTeam(p.away)].join("|")));
  if(missing.length){const picks=byDate.get(group.date)||[];picks.push(...missing);byDate.set(group.date,picks);}
 }
 await Promise.all([...byDate.entries()].map(async([date,picks])=>{
  try{
   const url="https://sportscore.com/api/v1/fixtures/?sport=football&date="+encodeURIComponent(date)+"&status=finished&limit=100";
   const response=await fetch(url,{headers:{"accept":"application/json"}});
   if(!response.ok)return;
   const payload=await response.json(),group={picks};
   for(const match of Array.isArray(payload.matches)?payload.matches:[])store(group,match);
  }catch{}
 }));
 return found;
}
async function loadPredictionOverrides(request){
 try{
  const response=await fetchSiteData("/data/daily-doubles-result-overrides.json",request,{cache:"no-store"});
  if(!response.ok)return [];
  const data=await response.json();
  return Array.isArray(data.overrides)?data.overrides:[];
 }catch{return []}
}
async function refreshOutcomes(env,records,request){
 const comps=[...new Set(records.flatMap(r=>{
  let names=[];try{names=JSON.parse(r.competitions_json||"[]")}catch{}
  try{names.push(...JSON.parse(r.picks_json||"[]").map(p=>p.competition))}catch{}
  return names.filter(name=>COMP_SLUG[name]);
 }))],feeds={};
 await Promise.all(comps.map(async name=>{
  const slug=COMP_SLUG[name];if(!slug)return;
  try{
   const response=await fetch("https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/"+slug+"/results_2627.csv",{headers:{"cache-control":"no-cache"}});
   if(response.ok)feeds[name]=csvRows(await response.text());
  }catch{}
 }));
 const [sportScore,espnResults,overrides]=await Promise.all([loadSportScoreResults(records),loadEspnConferenceResults(records),loadPredictionOverrides(request)]);
 const checkedAt=new Date().toISOString();
 for(const record of records){
  let picks=[];try{picks=JSON.parse(record.picks_json||"[]")}catch{}
  const previousResults=picks.map(p=>p.result||"pending");
  let changed=false;
  picks=picks.map(p=>{
   if(p.result==="won"||p.result==="lost")return p;
   const date=predictionDate(p.date);
   const row=(feeds[p.competition]||[]).find(x=>predictionTeam(x.home)===predictionTeam(p.home)&&predictionTeam(x.away)===predictionTeam(p.away)&&predictionDate(x.date)===date);
   let match=row,resultSource="Open Matchday",resultSourceUrl="https://github.com/oladeeayo/open-matchday";
   const key=[date,predictionTeam(p.home),predictionTeam(p.away)].join("|");
   if(!match||scoreValue(match.ft_home)===null||scoreValue(match.ft_away)===null){
    const secondary=sportScore.get(key)||espnResults.get(key);
    if(secondary){match=secondary;resultSource=secondary.source;resultSourceUrl=secondary.sourceUrl;}
   }
   if(!match||scoreValue(match.ft_home)===null||scoreValue(match.ft_away)===null){
    const override=overrides.find(x=>predictionDate(x.date)===date&&predictionTeam(x.home)===predictionTeam(p.home)&&predictionTeam(x.away)===predictionTeam(p.away)&&scoreValue(x.ft_home)!==null&&scoreValue(x.ft_away)!==null&&validText(x.source,200)&&validText(x.sourceUrl,500)&&/^https?:\/\//i.test(x.sourceUrl));
    if(override){match=override;resultSource=override.source;resultSourceUrl=override.sourceUrl;}
   }
   if(!match||scoreValue(match.ft_home)===null||scoreValue(match.ft_away)===null)return p;
   const outcome=settle(match,p);
   return outcome!=="pending"?{...p,result:outcome,score:scoreValue(match.ft_home)+"-"+scoreValue(match.ft_away),resultSource,resultSourceUrl,resultVerifiedAt:checkedAt}:(p.result==="pending"?p:p);
  });
  const status=picks.some(p=>p.result==="lost")?"lost":picks.length>0&&picks.every(p=>p.result==="won")?"won":"pending";
  changed=picks.some((p,i)=>p.result!==previousResults[i]);
  if(changed||status!==record.status){
   await env.WINPULSE_DB.prepare("UPDATE predictions SET picks_json=?, status=? WHERE id=?").bind(JSON.stringify(picks),status,record.id).run();
   record.picks_json=JSON.stringify(picks);record.status=status;
  }
 }
}
export async function onRequestGet({request,env}){if(!env.WINPULSE_DB)return json({error:"Database WINPULSE_DB non collegato su Cloudflare Pages."},503);try{const {results=[]}=await env.WINPULSE_DB.prepare("SELECT id, created_at, stake, target, competitions_json, picks_json, status FROM predictions ORDER BY created_at DESC LIMIT 100").all();await refreshOutcomes(env,results,request);return json({predictions:results.map(r=>({id:r.id,savedAt:r.created_at,stake:r.stake,target:r.target,competitions:JSON.parse(r.competitions_json||"[]"),picks:JSON.parse(r.picks_json||"[]"),status:r.status||"pending"}))})}catch(e){return json({error:"Archivio non pronto: "+e.message},503)}}
export async function onRequestPost({request,env}){if(!env.WINPULSE_DB)return json({error:"Database WINPULSE_DB non collegato su Cloudflare Pages."},503);const origin=request.headers.get("origin");if(!origin||origin!==new URL(request.url).origin)return json({error:"Richiesta non autorizzata: origine non valida."},403);let x;try{x=await request.json()}catch{return json({error:"JSON non valido."},400)}if(!validText(x.id,100)||!Array.isArray(x.picks)||!x.picks.length||x.picks.length>30)return json({error:"Dati bolla non validi."},400);const picks=[];for(const p of x.picks){if(!validText(p.home)||!validText(p.away)||!validText(p.competition)||!validText(p.market)||!validText(p.date,40)||!Number.isFinite(Number(p.prob))||Number(p.prob)<0||Number(p.prob)>100)return json({error:"Una selezione contiene dati non validi."},400);picks.push({home:p.home.slice(0,100),away:p.away.slice(0,100),date:p.date.slice(0,40),competition:p.competition.slice(0,60),market:p.market.slice(0,80),prob:Number(p.prob),modelProb:optionalProbability(p.modelProb),marketProb:optionalProbability(p.marketProb),sample:Number.isFinite(Number(p.sample))?Number(p.sample):null,model:validText(p.model,80)?p.model:"N/D",odd:Number.isFinite(Number(p.odd))&&Number(p.odd)>1?Number(p.odd):null,bookmaker:validText(p.bookmaker,100)?p.bookmaker:"",quoteUpdated:validText(p.quoteUpdated,50)?p.quoteUpdated:null,result:"pending"})}const savedAt=validText(x.savedAt,50)&&!Number.isNaN(Date.parse(x.savedAt))?new Date(x.savedAt).toISOString():new Date().toISOString();try{await env.WINPULSE_DB.prepare("INSERT OR IGNORE INTO predictions (id,created_at,stake,target,competitions_json,picks_json,status) VALUES (?,?,?,?,?,?,?)").bind(x.id,savedAt,Math.max(0,Math.min(100000,Number(x.stake)||0)),Math.max(0,Math.min(1000000,Number(x.target)||0)),JSON.stringify([...new Set((x.competitions||[]).filter(v=>validText(v,60)).slice(0,8))]),JSON.stringify(picks),"pending").run();return json({ok:true,id:x.id})}catch(e){return json({error:"Salvataggio non riuscito: "+e.message},503)}}

import { fetchSiteData } from "../_lib/site-data.js";
import { pitchResults } from "../_lib/pitch-results.js";
const notify=async(env,msg)=>{try{if(!env.WINPULSE_DB||typeof env.WINPULSE_DB.batch!=="function")return;const {broadcast}=await import("../../lib/push.js");await broadcast(env.WINPULSE_DB,msg)}catch{}};
async function ensureSchema(env){
 const db=env.WINPULSE_DB;
 await db.prepare("CREATE TABLE IF NOT EXISTS daily_doubles (id TEXT PRIMARY KEY, day TEXT NOT NULL UNIQUE, published_at TEXT NOT NULL, total_odds REAL NOT NULL, selections_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', model_version TEXT NOT NULL, settlement_checked_at TEXT, settlement_source TEXT)").run();
 await db.prepare("CREATE TABLE IF NOT EXISTS daily_doubles_schema (version INTEGER NOT NULL)").run();
 await db.prepare("CREATE TABLE IF NOT EXISTS daily_doubles_schema_lock (id TEXT PRIMARY KEY, created_at TEXT NOT NULL)").run();
 const version=await db.prepare("SELECT version FROM daily_doubles_schema LIMIT 1").first();
 if(version?.version>=2)return;
 const columns=await db.prepare("PRAGMA table_info(daily_doubles)").all();
 if((columns.results||[]).some(c=>c.name==="slot")){
  await db.batch([db.prepare("DELETE FROM daily_doubles_schema"),db.prepare("INSERT INTO daily_doubles_schema(version) VALUES (2)")]);
  return;
 }
 await db.prepare("DELETE FROM daily_doubles_schema_lock WHERE id='migration' AND created_at < datetime('now','-2 minutes')").run();
 const lock=await db.prepare("INSERT OR IGNORE INTO daily_doubles_schema_lock(id,created_at) VALUES ('migration',datetime('now'))").run();
 if(lock.meta?.changes===0)throw new Error("Migrazione archivio già in corso; riprovare al prossimo controllo.");
 try{
  const recheck=await db.prepare("PRAGMA table_info(daily_doubles)").all();
  if((recheck.results||[]).some(c=>c.name==="slot")){
   await db.batch([db.prepare("DELETE FROM daily_doubles_schema"),db.prepare("INSERT INTO daily_doubles_schema(version) VALUES (2)"),db.prepare("DELETE FROM daily_doubles_schema_lock WHERE id='migration'")]);
   return;
  }
  await db.batch([
   db.prepare("CREATE TABLE IF NOT EXISTS daily_doubles_v2 (id TEXT PRIMARY KEY, day TEXT NOT NULL, slot TEXT NOT NULL DEFAULT 'morning', published_at TEXT NOT NULL, total_odds REAL NOT NULL, selections_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', model_version TEXT NOT NULL, settlement_checked_at TEXT, settlement_source TEXT)"),
   db.prepare("INSERT OR IGNORE INTO daily_doubles_v2 (id,day,slot,published_at,total_odds,selections_json,status,model_version,settlement_checked_at,settlement_source) SELECT id,day,'morning',published_at,total_odds,selections_json,status,model_version,settlement_checked_at,settlement_source FROM daily_doubles"),
   db.prepare("DROP TABLE daily_doubles"),
   db.prepare("ALTER TABLE daily_doubles_v2 RENAME TO daily_doubles"),
   db.prepare("CREATE INDEX IF NOT EXISTS idx_daily_doubles_published ON daily_doubles(published_at DESC)"),
   db.prepare("DELETE FROM daily_doubles_schema"),
   db.prepare("INSERT INTO daily_doubles_schema(version) VALUES (2)"),
   db.prepare("DELETE FROM daily_doubles_schema_lock WHERE id='migration'")
  ]);
 }catch(error){
  await db.prepare("DELETE FROM daily_doubles_schema_lock WHERE id='migration'").run().catch(()=>{});
  throw error;
 }
}
const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{"content-type":"application/json; charset=utf-8","cache-control":"no-store"}});
const valid=(v,n=160)=>typeof v==="string"&&v.trim().length>0&&v.length<=n;
const COMP_SLUG={"Serie A":"ITA_1_serie-a","Premier League":"ENG_1_premier-league","Bundesliga":"GER_1_bundesliga","La Liga":"ESP_1_la-liga","Ligue 1":"FRA_1_ligue-1","Champions League":"UEFA_1_champions-league","Europa League":"UEFA_1_europa-league","Conference League":"UEFA_1_conference-league"};
function csvRows(s){const rows=[];let row=[],v="",q=false;for(let i=0;i<s.length;i++){const c=s[i];if(q){if(c==='"'&&s[i+1]==='"'){v+='"';i++}else if(c==='"')q=false;else v+=c}else if(c==='"')q=true;else if(c===","){row.push(v);v=""}else if(c==="\n"){row.push(v.replace(/\r$/,""));if(row.some(x=>x))rows.push(row);row=[];v=""}else v+=c}if(v||row.length){row.push(v);rows.push(row)}const h=rows.shift()||[];return rows.map(r=>Object.fromEntries(h.map((k,i)=>[k,(r[i]||"").trim()]))) }
function scoreValue(value){if(value===null||value===undefined||String(value).trim()==="")return null;const n=Number(value);return Number.isFinite(n)&&n>=0?n:null}
function dateKey(value){const s=String(value??"").trim();if(/^\d{4}-\d{2}-\d{2}/.test(s))return s.slice(0,10);const m=s.match(/^(\d{1,2})[\/. -](\d{1,2})[\/. -](\d{4})$/);return m?m[3]+"-"+m[2].padStart(2,"0")+"-"+m[1].padStart(2,"0"):s.slice(0,10)}
function teamKey(value){return String(value??"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]/g,"")}
function romeKickoffTimestamp(date,time){
 const d=String(date||"").slice(0,10),m=String(time||"").match(/^(\d{1,2}):(\d{2})$/);
 if(!/^\d{4}-\d{2}-\d{2}$/.test(d)||!m)return null;
 const [y,mo,day]=d.split("-").map(Number),hour=Number(m[1]),minute=Number(m[2]);
 if(hour>23||minute>59)return null;
 const utcGuess=Date.UTC(y,mo-1,day,hour,minute);
 const zone=new Intl.DateTimeFormat("en-US",{timeZone:"Europe/Rome",timeZoneName:"longOffset"}).formatToParts(new Date(utcGuess)).find(x=>x.type==="timeZoneName")?.value||"GMT";
 const offset=zone.match(/GMT([+-])(\d{2}):(\d{2})/);
 const offsetMinutes=offset?(Number(offset[2])*60+Number(offset[3]))*(offset[1]==="-"?-1:1):0;
 return utcGuess-offsetMinutes*60000;
}
function romeToday(){return new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date())}
function settle(row,p){const a=scoreValue(row.ft_home),b=scoreValue(row.ft_away);if(a===null||b===null)return null;const t=a+b,res=a>b?"1":a===b?"X":"2";const checks={"1":res==="1","X":res==="X","2":res==="2","1X":res!=="2","X2":res!=="1","12":res!=="X","Over 1.5":t>=2,"Over 2.5":t>=3,"Over 3.5":t>=4,"Under 1.5":t<2,"Under 2.5":t<3,"Under 3.5":t<4,"Goal":a>0&&b>0,"No Goal":a===0||b===0,"Over 0.5":t>=1,"Under 0.5":t<1,"Under 4.5":t<5,"Over 4.5":t>=5};const tm=String(p.market).match(/^(Over|Under) ([\d.]+) gol (casa|ospite)$/);if(tm){const g=tm[3]==="casa"?a:b;return (tm[1]==="Over"?g>Number(tm[2]):g<Number(tm[2]))?"won":"lost"}return Object.hasOwn(checks,p.market)?(checks[p.market]?"won":"lost"):null}
const SPORT_SCORE_COMPETITIONS={
 "Serie A":"italian-serie-a","Premier League":"english-premier-league","Bundesliga":"bundesliga",
 "La Liga":"spanish-la-liga","Ligue 1":"french-ligue-1","Eredivisie":"dutch-eredivisie",
 "Primeira Liga":"portuguese-primeira-liga","Champions League":"uefa-champions-league",
 "Europa League":"uefa-europa-league","Conference League":"uefa-europa-conference-league",
 "England · League One":"english-football-league-one"
};
function similarTeam(a,b){
 const x=teamKey(a),y=teamKey(b);
 return !!x&&!!y&&(x===y||(Math.min(x.length,y.length)>=5&&(x.includes(y)||y.includes(x))));
}
async function loadSportScoreResults(rows){
 const groups=new Map(),today=romeToday();
 for(const row of rows)for(const p of row.selections||[]){
  if(p.result==="won"||p.result==="lost")continue;
  const kickoff=romeKickoffTimestamp(p.date,p.time);
  if(kickoff!==null&&Date.now()<kickoff+135*60*1000)continue;
  if(kickoff===null&&dateKey(p.date)>=today)continue;
  const utcDate=kickoff!==null?new Date(kickoff).toISOString().slice(0,10):dateKey(p.date);
  if(!/^\d{4}-\d{2}-\d{2}$/.test(utcDate))continue;
  const competition=SPORT_SCORE_COMPETITIONS[p.competition]||"";
  const key=utcDate+"|"+competition;
  const group=groups.get(key)||{utcDate,competition,picks:[]};
  group.picks.push(p);groups.set(key,group);
 }
 const found=new Map();
 const store=(group,m)=>{
  if(String(m.status||"").toLowerCase()!=="finished")return;
  const home=scoreValue(m.home_score),away=scoreValue(m.away_score);
  if(home===null||away===null||!m.home||!m.away)return;
  for(const p of group.picks){
   if(!similarTeam(m.home,p.home)||!similarTeam(m.away,p.away))continue;
   const key=[dateKey(p.date),teamKey(p.home),teamKey(p.away)].join("|");
   const path=typeof m.url==="string"&&m.url.startsWith("/")?m.url:"/";
   found.set(key,{ft_home:home,ft_away:away,source:"SportScore",sourceUrl:"https://sportscore.com"+path});
  }
 };
 await Promise.all([...groups.values()].map(async group=>{
  try{
   const url="https://sportscore.com/api/v1/fixtures/?sport=football&date="+encodeURIComponent(group.utcDate)+"&status=finished&limit=100"+(group.competition?"&competition="+encodeURIComponent(group.competition):"");
   const response=await fetch(url,{headers:{"accept":"application/json"}});
   if(!response.ok)return;
   const payload=await response.json();
   for(const match of Array.isArray(payload.matches)?payload.matches:[])store(group,match);
  }catch{}
 }));
 const byDate=new Map();
 for(const group of groups.values()){
  const missing=group.picks.filter(p=>!found.has([dateKey(p.date),teamKey(p.home),teamKey(p.away)].join("|")));
  if(missing.length){const list=byDate.get(group.utcDate)||[];list.push(...missing);byDate.set(group.utcDate,list);}
 }
 await Promise.all([...byDate.entries()].map(async([utcDate,picks])=>{
  try{
   const url="https://sportscore.com/api/v1/fixtures/?sport=football&date="+encodeURIComponent(utcDate)+"&status=finished&limit=100";
   const response=await fetch(url,{headers:{"accept":"application/json"}});
   if(!response.ok)return;
   const payload=await response.json(),group={picks};
   for(const match of Array.isArray(payload.matches)?payload.matches:[])store(group,match);
  }catch{}
 }));
 return found;
}
async function loadFootballDataResults(env,rows){
 const key=env.FOOTBALL_DATA_API_KEY;
 if(!key)return new Map();
 const codeBySlug={"ITA_1_serie-a":"SA","ENG_1_premier-league":"PL","GER_1_bundesliga":"BL1","ESP_1_la-liga":"PD","FRA_1_ligue-1":"FL1","NED_1_eredivisie":"DED","POR_1_primeira-liga":"PPL","UEFA_1_champions-league":"CL"};
 const groups=new Map();
 for(const row of rows)for(const p of row.selections||[]){
  if(p.result==="won"||p.result==="lost")continue;
  const slug=p.competitionSlug||COMP_SLUG[p.competition],code=codeBySlug[slug];
  if(!code||!/^\d{4}-\d{2}-\d{2}$/.test(dateKey(p.date)))continue;
  const g=groups.get(code)||{dates:[],slug};g.dates.push(dateKey(p.date));groups.set(code,g);
 }
 const found=new Map();
 await Promise.all([...groups.entries()].map(async([code,g])=>{
  const dates=g.dates.sort(),from=dates[0],to=dates[dates.length-1];
  try{
   const url="https://api.football-data.org/v4/matches?competitions="+encodeURIComponent(code)+"&dateFrom="+from+"&dateTo="+to;
   const response=await fetch(url,{headers:{"X-Auth-Token":key,"accept":"application/json"}});
   if(!response.ok)return;
   const payload=await response.json();
   for(const m of payload.matches||[]){
    if(m.status!=="FINISHED")continue;
    const h=scoreValue(m.score?.fullTime?.home),a=scoreValue(m.score?.fullTime?.away);
    if(h===null||a===null||!m.homeTeam?.name||!m.awayTeam?.name)continue;
    const date=m.utcDate?(()=>{const parts=new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(m.utcDate));const values=Object.fromEntries(parts.filter(x=>x.type!=="literal").map(x=>[x.type,x.value]));return values.year+"-"+values.month+"-"+values.day})():dateKey(m.utcDate);
    found.set([date,teamKey(m.homeTeam.name),teamKey(m.awayTeam.name)].join("|"),{ft_home:h,ft_away:a,source:"Data provided by football-data.org",sourceUrl:"https://www.football-data.org/"});
   }
  }catch{}
 }));
 return found;
}
// ===== Giocate sui giocatori: chiuse con le statistiche PitchAPI della partita (site/data/pitchapi/player-results.json) =====
const PLAYER_METRICS=["Gol","Tiri","Tiri in porta","Assist","Falli commessi","Cartellini"];
function playerFields(p){
 if(!valid(p.playerId,40)||!/^p_[A-Za-z0-9]+$/.test(p.playerId)||!PLAYER_METRICS.includes(p.metric)||!["over","under","yes","no"].includes(p.side))return {};
 const line=Number(p.line);
 return {playerId:p.playerId,player:valid(p.player,100)?p.player.slice(0,100):null,metric:p.metric,side:p.side,line:Number.isFinite(line)?line:0.5};
}
async function loadPlayerResults(request){
 try{const r=await fetchSiteData("/data/pitchapi/player-results.json",request,{cache:"no-store"});return r.ok?await r.json():null}catch{return null}
}
function settlePlayer(p,data){
 if(!data?.dates||!p.playerId)return null;
 const fields=data.fields||[],idx=fields.indexOf(p.metric);if(idx<0)return null;
 const d0=Date.parse(dateKey(p.date)+"T12:00:00Z");
 for(const off of [0,1,-1]){
  const day=new Date(d0+off*864e5).toISOString().slice(0,10),row=data.dates[day]?.[p.playerId];
  if(!row)continue;
  const v=row[idx];if(v===null||v===undefined)return null;
  const won=p.side==="over"||p.side==="yes"?Number(v)>Number(p.line):Number(v)<Number(p.line);
  return {result:won?"won":"lost",value:Number(v),minutes:Number(row[0])||0};
 }
 // Giocatore non sceso in campo: dopo 2 giorni, se la partita è nell'archivio, la giocata è annullata (quota 1.00).
 const day=dateKey(p.date);
 if(Date.now()>d0+2*864e5&&data.dates[day]&&Object.keys(data.dates[day]).length)return {result:"void",value:null,minutes:0};
 return null;
}
async function loadManualOverrides(request){
 try{
  const response=await fetchSiteData("/data/daily-doubles-result-overrides.json",request,{cache:"no-store"});
  if(!response.ok)return [];
  const data=await response.json();
  return Array.isArray(data.overrides)?data.overrides:[];
 }catch{return []}
}
async function updateResults(env,rows,request){
 const comps=[...new Set(rows.flatMap(r=>(r.selections||[]).map(p=>p.competitionSlug||COMP_SLUG[p.competition]).filter(Boolean)))],feeds={};
 await Promise.all(comps.map(async slug=>{
  try{const response=await fetch("https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/"+slug+"/results_2627.csv",{headers:{"cache-control":"no-cache"}});if(response.ok)feeds[slug]=csvRows(await response.text())}catch{}
 }));
 const openPicks=rows.filter(r=>r.status!=="won"&&r.status!=="lost").flatMap(r=>(r.selections||[]).filter(p=>p.result!=="won"&&p.result!=="lost"));
 const playerData=openPicks.some(p=>p.playerId)?await loadPlayerResults(request):null;
 const [pitch,sportScore,fallback,overrides]=await Promise.all([pitchResults(env,openPicks,p=>[dateKey(p.date),teamKey(p.home),teamKey(p.away)].join("|")).catch(()=>new Map()),loadSportScoreResults(rows),loadFootballDataResults(env,rows),loadManualOverrides(request)]);
 const checkedAt=new Date().toISOString();
 for(const row of rows){
  if(row.status==="won"||row.status==="lost")continue;
  const before=JSON.stringify(row.selections||[]);
  const selections=(row.selections||[]).map(p=>{
   if(p.result==="won"||p.result==="lost"||p.result==="void")return p;
   if(p.playerId){
    const kickoff=romeKickoffTimestamp(p.date,p.time);if(kickoff!==null&&Date.now()<kickoff+135*60*1000)return p;
    const x=settlePlayer(p,playerData);if(!x)return p;
    return {...p,result:x.result,score:x.value===null?"non sceso in campo":p.metric+": "+x.value+" ("+Math.round(x.minutes)+"′)",resultSource:"PitchAPI · statistiche giocatore",resultSourceUrl:"https://pitchapi.dev",resultVerifiedAt:checkedAt};
   }
   const slug=p.competitionSlug||COMP_SLUG[p.competition],feed=feeds[slug]||[];
   let match=feed.find(x=>teamKey(x.home)===teamKey(p.home)&&teamKey(x.away)===teamKey(p.away)&&dateKey(x.date)===dateKey(p.date));
   let resultSource="Open Matchday",resultSourceUrl="https://github.com/oladeeayo/open-matchday";
   const key=[dateKey(p.date),teamKey(p.home),teamKey(p.away)].join("|");
   if(!match||scoreValue(match.ft_home)===null||scoreValue(match.ft_away)===null){
    const fromPitch=pitch.get(key);
    if(fromPitch){match=fromPitch;resultSource="PitchAPI";resultSourceUrl="https://pitchapi.dev";}
   }
   if(!match||scoreValue(match.ft_home)===null||scoreValue(match.ft_away)===null){
    const secondary=sportScore.get(key);
    if(secondary){match=secondary;resultSource=secondary.source;resultSourceUrl=secondary.sourceUrl;}
   }
   if(!match||scoreValue(match.ft_home)===null||scoreValue(match.ft_away)===null){
    const tertiary=fallback.get(key);
    if(tertiary){match=tertiary;resultSource=tertiary.source;resultSourceUrl=tertiary.sourceUrl;}
   }
   if(!match||scoreValue(match.ft_home)===null||scoreValue(match.ft_away)===null){
    const override=overrides.find(x=>dateKey(x.date)===dateKey(p.date)&&teamKey(x.home)===teamKey(p.home)&&teamKey(x.away)===teamKey(p.away)&&scoreValue(x.ft_home)!==null&&scoreValue(x.ft_away)!==null&&valid(x.source)&&valid(x.sourceUrl));
    if(override){match=override;resultSource=override.source;resultSourceUrl=override.sourceUrl;}
   }
   if(!match)return p;
   const kickoff=romeKickoffTimestamp(p.date,p.time||match.time),today=romeToday();
   if(kickoff!==null&&Date.now()<kickoff+135*60*1000)return p;
   if(kickoff===null&&dateKey(p.date)>=today)return p;
   const outcome=settle(match,p);
   return outcome?{...p,result:outcome,score:scoreValue(match.ft_home)+"-"+scoreValue(match.ft_away),resultSource,resultSourceUrl,resultVerifiedAt:checkedAt}:p;
  });
  const status=selections.some(p=>p.result==="lost")?"lost":selections.length>0&&selections.every(p=>p.result==="won"||p.result==="void")&&selections.some(p=>p.result==="won")?"won":"pending";
  const settled=selections.filter(p=>p.result==="won"||p.result==="lost"||p.result==="void");
  const sourceNames=[...new Set(settled.map(p=>p.resultSource||"fonte non indicata"))];
  const missing=selections.length-settled.length;
  const source=settled.length
   ?"Risultati verificati "+settled.length+"/"+selections.length+" · "+sourceNames.join(" + ")+(missing?" · mancanti "+missing:"")
   :"Nessun risultato finale verificato · fonti controllate "+comps.length;
  if(JSON.stringify(selections)===before&&status===row.status&&source===row.settlement_source){row.settlement_checked_at=checkedAt;continue;}
  await env.WINPULSE_DB.prepare("UPDATE daily_doubles SET selections_json=?,status=?,settlement_checked_at=?,settlement_source=? WHERE id=?").bind(JSON.stringify(selections),status,checkedAt,source,row.id).run();
  if(status!==row.status&&(status==="won"||status==="lost"))await notify(env,{title:status==="won"?"✅ Quota del giorno VINTA":"❌ Quota del giorno persa",body:"Bolla del "+row.day+" a quota "+Number(row.total_odds).toFixed(2)+": "+(status==="won"?"tutte le selezioni sono andate a segno.":"almeno una selezione non è entrata."),url:"/#dailydoubles"});
  row.selections=selections;row.status=status;row.settlement_checked_at=checkedAt;row.settlement_source=source;
 }
}
export async function onRequestGet({request,env}){if(!env.WINPULSE_DB)return json({error:"Database WINPULSE_DB non collegato."},503);try{await ensureSchema(env);const {results=[]}=await env.WINPULSE_DB.prepare("SELECT id,day,slot,published_at,total_odds,selections_json,status,model_version,settlement_checked_at,settlement_source FROM daily_doubles ORDER BY day DESC,published_at DESC").all();const rows=results.map(r=>({...r,selections:JSON.parse(r.selections_json||"[]")}));await updateResults(env,rows,request);return json({dailyDoubles:rows})}catch(e){return json({error:"Archivio giornaliero non disponibile: "+e.message},503)}}
export async function onRequestPost({request,env}){if(!env.WINPULSE_DB)return json({error:"Database WINPULSE_DB non collegato."},503);try{await ensureSchema(env)}catch(e){return json({error:"Inizializzazione archivio non riuscita: "+e.message},503)}const secret=env.WINPULSE_AUTOMATION_TOKEN;if(!secret||request.headers.get("authorization")!=="Bearer "+secret)return json({error:"Automazione non autorizzata."},401);let x;try{x=await request.json()}catch{return json({error:"JSON non valido."},400)}if(!valid(x.day,10)||!/^\d{4}-\d{2}-\d{2}$/.test(x.day)||!["morning","afternoon"].includes(x.slot)||!Array.isArray(x.selections)||x.selections.length<2||x.selections.length>4||!valid(x.modelVersion,80))return json({error:"Dati bolla non validi."},400);const picks=[];let total=1;for(const p of x.selections){const odd=Number(p.odd);if(!valid(p.home)||!valid(p.away)||!valid(p.competition)||!valid(p.market)||!valid(p.date,40)||!valid(p.time,5)||!/^(?:[01]?\d|2[0-3]):[0-5]\d$/.test(p.time)||!valid(p.bookmaker)||!Number.isFinite(odd)||odd<=1||!Number.isFinite(Number(p.prob))||Number(p.prob)<=0||Number(p.prob)>100)return json({error:"Selezione non valida: servono evento, mercato, quota e stima."},400);total*=odd;picks.push({home:p.home.slice(0,100),away:p.away.slice(0,100),competition:p.competition.slice(0,80),competitionSlug:valid(p.competitionSlug,100)&&/^[A-Z]{3,4}_\d+_[a-z0-9-]+$/.test(p.competitionSlug)?p.competitionSlug:null,date:p.date.slice(0,40),time:p.time,market:p.market.slice(0,80),odd,bookmaker:p.bookmaker.slice(0,100),prob:Number(p.prob),sample:Number.isFinite(Number(p.sample))?Number(p.sample):null,quoteUpdated:valid(p.quoteUpdated,50)?p.quoteUpdated:null,...playerFields(p),result:"pending"})}if(total<2||total>3)return json({error:"La quota totale deve essere compresa tra 2.00 e 3.00."},400);const id="daily-"+x.day+"-"+x.slot;try{await env.WINPULSE_DB.prepare("INSERT OR IGNORE INTO daily_doubles (id,day,slot,published_at,total_odds,selections_json,status,model_version) VALUES (?,?,?,?,?,?,?,?)").bind(id,x.day,x.slot,new Date().toISOString(),Number(total.toFixed(3)),JSON.stringify(picks),"pending",x.modelVersion).run();const row=await env.WINPULSE_DB.prepare("SELECT id,day,slot,published_at,total_odds,status FROM daily_doubles WHERE id=?").bind(id).first();if(row&&row.published_at&&Date.now()-Date.parse(row.published_at)<120000)await notify(env,{title:"🎯 Quota del giorno pronta",body:picks.length+" selezioni · quota "+Number(total).toFixed(2)+" · "+(x.slot==="afternoon"?"raddoppio n.2":"raddoppio n.1"),url:"/#dailydoubles"});return json({ok:true,record:row})}catch(e){return json({error:"Pubblicazione non riuscita: "+e.message},503)}}
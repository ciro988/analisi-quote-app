async function ensureSchema(env){
 await env.WINPULSE_DB.prepare("CREATE TABLE IF NOT EXISTS daily_doubles (id TEXT PRIMARY KEY, day TEXT NOT NULL UNIQUE, published_at TEXT NOT NULL, total_odds REAL NOT NULL, selections_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', model_version TEXT NOT NULL, settlement_checked_at TEXT, settlement_source TEXT)").run();
 await env.WINPULSE_DB.prepare("CREATE TABLE IF NOT EXISTS daily_doubles_schema (version INTEGER NOT NULL)").run();
 const version=await env.WINPULSE_DB.prepare("SELECT version FROM daily_doubles_schema LIMIT 1").first();
 if(version?.version>=2)return;
 await env.WINPULSE_DB.batch([
  env.WINPULSE_DB.prepare("CREATE TABLE IF NOT EXISTS daily_doubles_v2 (id TEXT PRIMARY KEY, day TEXT NOT NULL, slot TEXT NOT NULL DEFAULT 'morning', published_at TEXT NOT NULL, total_odds REAL NOT NULL, selections_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', model_version TEXT NOT NULL, settlement_checked_at TEXT, settlement_source TEXT)"),
  env.WINPULSE_DB.prepare("INSERT OR IGNORE INTO daily_doubles_v2 (id,day,slot,published_at,total_odds,selections_json,status,model_version,settlement_checked_at,settlement_source) SELECT id,day,'morning',published_at,total_odds,selections_json,status,model_version,settlement_checked_at,settlement_source FROM daily_doubles"),
  env.WINPULSE_DB.prepare("DROP TABLE daily_doubles"),
  env.WINPULSE_DB.prepare("ALTER TABLE daily_doubles_v2 RENAME TO daily_doubles"),
  env.WINPULSE_DB.prepare("CREATE INDEX IF NOT EXISTS idx_daily_doubles_published ON daily_doubles(published_at DESC)"),
  env.WINPULSE_DB.prepare("DELETE FROM daily_doubles_schema"),
  env.WINPULSE_DB.prepare("INSERT INTO daily_doubles_schema(version) VALUES (2)")
 ]);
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
function settle(row,p){const a=scoreValue(row.ft_home),b=scoreValue(row.ft_away);if(a===null||b===null)return null;const t=a+b,res=a>b?"1":a===b?"X":"2";const checks={"1":res==="1","X":res==="X","2":res==="2","1X":res!=="2","X2":res!=="1","12":res!=="X","Over 1.5":t>=2,"Over 2.5":t>=3,"Over 3.5":t>=4,"Under 1.5":t<2,"Under 2.5":t<3,"Under 3.5":t<4,"Goal":a>0&&b>0,"No Goal":a===0||b===0};return Object.hasOwn(checks,p.market)?(checks[p.market]?"won":"lost"):null}
async function updateResults(env,rows){
 const comps=[...new Set(rows.flatMap(r=>(r.selections||[]).map(p=>p.competitionSlug||COMP_SLUG[p.competition]).filter(Boolean)))],feeds={};
 await Promise.all(comps.map(async slug=>{
  try{const response=await fetch("https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/"+slug+"/results_2627.csv",{headers:{"cache-control":"no-cache"}});if(response.ok)feeds[slug]=csvRows(await response.text())}catch{}
 }));
 const checkedAt=new Date().toISOString();
 for(const row of rows){
  const selections=(row.selections||[]).map(p=>{
   if(p.result==="won"||p.result==="lost")return p;
   const slug=p.competitionSlug||COMP_SLUG[p.competition],feed=feeds[slug]||[];
   const match=feed.find(x=>teamKey(x.home)===teamKey(p.home)&&teamKey(x.away)===teamKey(p.away)&&dateKey(x.date)===dateKey(p.date));
   if(!match)return p;
   const kickoff=romeKickoffTimestamp(p.date,p.time||match.time);
   const today=romeToday();
   if(kickoff!==null&&Date.now()<kickoff+215*60*1000)return p;
   if(kickoff===null&&dateKey(p.date)>=today)return p;
   const outcome=settle(match,p);
   return outcome?{...p,result:outcome,score:match.ft_home+"-"+match.ft_away}:p;
  });
  const status=selections.some(p=>p.result==="lost")?"lost":selections.length>0&&selections.every(p=>p.result==="won")?"won":"pending";
  const sourceSlugs=[...new Set(selections.map(p=>p.competitionSlug||COMP_SLUG[p.competition]).filter(Boolean))],available=sourceSlugs.filter(slug=>Array.isArray(feeds[slug]));
  const source=available.length===sourceSlugs.length&&sourceSlugs.length?"Open Matchday · risultati verificati ("+available.length+"/"+sourceSlugs.length+" campionati)":"Open Matchday · feed disponibili "+available.length+"/"+sourceSlugs.length;
  await env.WINPULSE_DB.prepare("UPDATE daily_doubles SET selections_json=?,status=?,settlement_checked_at=?,settlement_source=? WHERE id=?").bind(JSON.stringify(selections),status,checkedAt,source,row.id).run();
  row.selections=selections;row.status=status;row.settlement_checked_at=checkedAt;row.settlement_source=source;
 }
}
export async function onRequestGet({env}){if(!env.WINPULSE_DB)return json({error:"Database WINPULSE_DB non collegato."},503);try{await ensureSchema(env);const {results=[]}=await env.WINPULSE_DB.prepare("SELECT id,day,slot,published_at,total_odds,selections_json,status,model_version,settlement_checked_at,settlement_source FROM daily_doubles ORDER BY day DESC,published_at DESC").all();const rows=results.map(r=>({...r,selections:JSON.parse(r.selections_json||"[]")}));await updateResults(env,rows);return json({dailyDoubles:rows})}catch(e){return json({error:"Archivio giornaliero non disponibile: "+e.message},503)}}
export async function onRequestPost({request,env}){if(!env.WINPULSE_DB)return json({error:"Database WINPULSE_DB non collegato."},503);try{await ensureSchema(env)}catch(e){return json({error:"Inizializzazione archivio non riuscita: "+e.message},503)}const secret=env.WINPULSE_AUTOMATION_TOKEN;if(!secret||request.headers.get("authorization")!=="Bearer "+secret)return json({error:"Automazione non autorizzata."},401);let x;try{x=await request.json()}catch{return json({error:"JSON non valido."},400)}if(!valid(x.day,10)||!/^\d{4}-\d{2}-\d{2}$/.test(x.day)||!["morning","afternoon"].includes(x.slot)||!Array.isArray(x.selections)||x.selections.length<2||x.selections.length>3||!valid(x.modelVersion,80))return json({error:"Dati bolla non validi."},400);const picks=[];let total=1;for(const p of x.selections){const odd=Number(p.odd);if(!valid(p.home)||!valid(p.away)||!valid(p.competition)||!valid(p.market)||!valid(p.date,40)||!valid(p.time,5)||!/^([01]\\d|2[0-3]):[0-5]\\d$/.test(p.time)||!valid(p.bookmaker)||!Number.isFinite(odd)||odd<=1||!Number.isFinite(Number(p.prob))||Number(p.prob)<=0||Number(p.prob)>100)return json({error:"Selezione non valida: servono evento, mercato, quota e stima."},400);total*=odd;picks.push({home:p.home.slice(0,100),away:p.away.slice(0,100),competition:p.competition.slice(0,80),competitionSlug:valid(p.competitionSlug,100)&&/^[A-Z]{3,4}_\d+_[a-z0-9-]+$/.test(p.competitionSlug)?p.competitionSlug:null,date:p.date.slice(0,40),time:p.time,market:p.market.slice(0,80),odd,bookmaker:p.bookmaker.slice(0,100),prob:Number(p.prob),sample:Number.isFinite(Number(p.sample))?Number(p.sample):null,quoteUpdated:valid(p.quoteUpdated,50)?p.quoteUpdated:null,result:"pending"})}if(total<2||total>3)return json({error:"La quota totale deve essere compresa tra 2.00 e 3.00."},400);const id="daily-"+x.day+"-"+x.slot;try{await env.WINPULSE_DB.prepare("INSERT OR IGNORE INTO daily_doubles (id,day,slot,published_at,total_odds,selections_json,status,model_version) VALUES (?,?,?,?,?,?,?,?)").bind(id,x.day,x.slot,new Date().toISOString(),Number(total.toFixed(3)),JSON.stringify(picks),"pending",x.modelVersion).run();const row=await env.WINPULSE_DB.prepare("SELECT id,day,slot,published_at,total_odds,status FROM daily_doubles WHERE id=?").bind(id).first();return json({ok:true,record:row})}catch(e){return json({error:"Pubblicazione non riuscita: "+e.message},503)}}
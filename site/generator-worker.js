/* WINPULSE generator worker: calendar acquisition and CSV parsing run off the UI thread. */
const ROOT = "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data";
const nowRome = () => {
  const p = new Intl.DateTimeFormat("en-CA", {timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).formatToParts(new Date());
  const v = Object.fromEntries(p.filter(x=>x.type!=="literal").map(x=>[x.type,x.value]));
  return {day:v.year+"-"+v.month+"-"+v.day,minute:Number(v.hour)*60+Number(v.minute)};
};
const dateKey = value => {
  const raw=String(value??"").trim();
  if(/^\d{4}-\d{2}-\d{2}/.test(raw))return raw.slice(0,10);
  const it=raw.match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/);
  if(it)return it[3]+"-"+it[2].padStart(2,"0")+"-"+it[1].padStart(2,"0");
  const d=new Date(raw);return Number.isNaN(d.getTime())?raw.slice(0,10):d.toISOString().slice(0,10);
};
const played = r => r.ft_home!==""&&r.ft_home!=null&&r.ft_away!==""&&r.ft_away!=null&&Number.isFinite(Number(r.ft_home))&&Number.isFinite(Number(r.ft_away));
const kickoffPassed = (r,clock) => {
  const day=dateKey(r.date);if(day<clock.day)return true;if(day>clock.day)return false;
  const raw=String(r.time||r.kickoff||r.start_time||r.startTime||"").trim();
  const m=raw.match(/(?:^|T|\s)([01]?\d|2[0-3])[:.]([0-5]\d)/);
  if(!m)return true;
  return clock.minute>=Number(m[1])*60+Number(m[2]);
};
const isFuture = (r,clock) => !played(r)&&!kickoffPassed(r,clock);
function parseCSV(text){
 const rows=[];let row=[],value="",quoted=false;
 for(let i=0;i<text.length;i++){
  const c=text[i];
  if(quoted){if(c==='"'&&text[i+1]==='"'){value+='"';i++}else if(c==='"')quoted=false;else value+=c}
  else if(c==='"')quoted=true;
  else if(c===","){row.push(value);value=""}
  else if(c==="\n"){row.push(value.replace(/\r$/,""));if(row.some(x=>x!==""))rows.push(row);row=[];value=""}
  else value+=c;
 }
 if(value||row.length){row.push(value.replace(/\r$/,""));rows.push(row)}
 const headers=rows.shift()||[],out=[];
 for(const cells of rows){const item={};for(let i=0;i<headers.length;i++)item[headers[i]]=(cells[i]??"").trim();out.push(item)}
 return out;
}
async function fetchCSV(slug,kind,timeoutMs=12000){
 const controller=new AbortController();let timer;
 try{
  return await Promise.race([
   (async()=>{
    const response=await fetch(ROOT+"/"+slug+"/"+kind+"_2627.csv",{cache:"no-store",signal:controller.signal});
    if(response.status===404)return {rows:[],missing:true};
    if(!response.ok)throw new Error(kind+" HTTP "+response.status);
    const text=await response.text();
    if(text.length>20000000)throw new Error(kind+" CSV oltre 20 MB");
    return {rows:parseCSV(text),missing:false};
   })(),
   new Promise((_,reject)=>{timer=setTimeout(()=>{controller.abort();reject(new Error("timeout "+kind))},timeoutMs)})
  ]);
 }finally{clearTimeout(timer)}
}
async function loadCompetition(item,clock,horizon){
 let lastError=null;
 for(let attempt=1;attempt<=2;attempt++){
  try{
   const [resultsData,fixturesData]=await Promise.all([fetchCSV(item.slug,"results",attempt===1?12000:8000),fetchCSV(item.slug,"fixtures",attempt===1?12000:8000)]);
   const results=resultsData.rows.filter(played);
   const playedKeys=new Set(results.map(r=>[dateKey(r.date),String(r.home||"").trim().toLowerCase(),String(r.away||"").trim().toLowerCase()].join("|")));
   const fixtures=fixturesData.rows.filter(r=>{
    const d=dateKey(r.date),delta=(Date.parse(d+"T00:00:00Z")-Date.parse(clock.day+"T00:00:00Z"))/86400000;
    const key=[d,String(r.home||"").trim().toLowerCase(),String(r.away||"").trim().toLowerCase()].join("|");
    return delta>=0&&delta<=horizon&&!playedKeys.has(key)&&isFuture(r,clock);
   }).map(r=>({...r,_competition:item.name,_played:false}));
   return {name:item.name,fixtures,results,fixtureRows:fixturesData.rows.length,resultRows:resultsData.rows.length,attempt,status:fixtures.length?"ok":(fixturesData.missing?"missing":"empty"),missingFixtures:fixturesData.missing};
  }catch(error){lastError=error}
 }
 return {name:item.name,fixtures:[],results:[],attempt:2,status:"failed",error:lastError?.message||"errore sconosciuto"};
}
self.onmessage=async event=>{
 const data=event.data||{};
 if(data.type!=="start")return;
 const competitions=Array.isArray(data.competitions)?data.competitions:[];
 const horizon=Math.max(1,Math.min(14,Number(data.horizon)||7));
 const clock=nowRome(),resultsByCompetition={},fixtures=[],report={};
 let cursor=0,done=0;
 const workers=Array.from({length:Math.min(3,competitions.length)},async()=>{
  while(true){
   const index=cursor++;if(index>=competitions.length)return;
   const item=competitions[index];
   const result=await loadCompetition(item,clock,horizon);
   report[item.name]={status:result.status,fixtures:result.fixtures.length,fixtureRows:result.fixtureRows||0,resultRows:result.resultRows||0,attempt:result.attempt,error:result.error||null};
   if(result.results.length)resultsByCompetition[item.name]=result.results;
   if(result.fixtures.length)fixtures.push(...result.fixtures);
   done++;
   self.postMessage({type:"progress",done,total:competitions.length,current:item.name,status:result.status,fixtures:result.fixtures.length,attempt:result.attempt});
  }
 });
 await Promise.all(workers);
 const failed=Object.entries(report).filter(([,v])=>v.status==="failed").map(([name,v])=>name+" ("+v.error+")");
 const empty=Object.entries(report).filter(([,v])=>v.status==="empty"||v.status==="missing").map(([name])=>name);
 self.postMessage({type:"done",fixtures,resultsByCompetition,report,failed,empty,total:competitions.length,completed:done});
};
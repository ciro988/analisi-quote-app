import { fetchSiteData } from "../_lib/site-data.js";
import { pitchResults } from "../_lib/pitch-results.js";
const SPORT_SCORE_COMPETITIONS={
 "Serie A":"italian-serie-a","Premier League":"english-premier-league","Bundesliga":"bundesliga",
 "La Liga":"spanish-la-liga","Ligue 1":"french-ligue-1","Eredivisie":"dutch-eredivisie",
 "Primeira Liga":"portuguese-primeira-liga","Champions League":"uefa-champions-league",
 "Europa League":"uefa-europa-league","Conference League":"uefa-europa-conference-league",
 "England · League One":"english-football-league-one"
};
const scoreValue=value=>{
 if(value===null||value===undefined||value==="")return null;
 const n=Number(value);return Number.isFinite(n)?n:null;
};
const dateValue=value=>String(value||"").slice(0,10);
const teamValue=value=>String(value||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]/g,"");
const similarTeam=(a,b)=>{
 const x=teamValue(a),y=teamValue(b);
 return !!x&&!!y&&(x===y||(Math.min(x.length,y.length)>=5&&(x.includes(y)||y.includes(x))));
};
async function sportScoreResults(picks){
 const today=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
 const groups=new Map();
 for(const p of picks){
  const date=dateValue(p.date);if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||date>today)continue;
  const competition=SPORT_SCORE_COMPETITIONS[p.competition]||"";
  const key=date+"|"+competition;
  const group=groups.get(key)||{date,competition,picks:[]};group.picks.push(p);groups.set(key,group);
 }
 const found=new Map();
 const store=(group,match)=>{
  if(String(match.status||"").toLowerCase()!=="finished")return;
  const home=scoreValue(match.home_score),away=scoreValue(match.away_score);
  if(home===null||away===null||!match.home||!match.away)return;
  for(const p of group.picks){
   if(!similarTeam(match.home,p.home)||!similarTeam(match.away,p.away))continue;
   const key=[dateValue(p.date),teamValue(p.home),teamValue(p.away)].join("|");
   const path=typeof match.url==="string"&&match.url.startsWith("/")?match.url:"/";
   found.set(key,{ft_home:home,ft_away:away,source:"SportScore",sourceUrl:"https://sportscore.com"+path});
  }
 };
 await Promise.all([...groups.values()].map(async group=>{
  try{
   const url="https://sportscore.com/api/v1/fixtures/?sport=football&date="+encodeURIComponent(group.date)+"&status=finished&limit=100"+(group.competition?"&competition="+encodeURIComponent(group.competition):"");
   const response=await fetch(url,{headers:{accept:"application/json"}});
   if(!response.ok)return;
   const payload=await response.json();
   for(const match of Array.isArray(payload.matches)?payload.matches:[])store(group,match);
  }catch{}
 }));
 const byDate=new Map();
 for(const group of groups.values()){
  const missing=group.picks.filter(p=>!found.has([dateValue(p.date),teamValue(p.home),teamValue(p.away)].join("|")));
  if(missing.length){const picksForDate=byDate.get(group.date)||[];picksForDate.push(...missing);byDate.set(group.date,picksForDate);}
 }
 await Promise.all([...byDate.entries()].map(async([date,picksForDate])=>{
  try{
   const url="https://sportscore.com/api/v1/fixtures/?sport=football&date="+encodeURIComponent(date)+"&status=finished&limit=100";
   const response=await fetch(url,{headers:{accept:"application/json"}});
   if(!response.ok)return;
   const payload=await response.json(),group={picks:picksForDate};
   for(const match of Array.isArray(payload.matches)?payload.matches:[])store(group,match);
  }catch{}
 }));
 return found;
}
async function espnConferenceResults(picks){
 const groups=new Map();
 for(const p of picks){
  if(p.competition!=="Conference League")continue;
  const date=dateValue(p.date);if(!/^\d{4}-\d{2}-\d{2}$/.test(date))continue;
  const list=groups.get(date)||[];list.push(p);groups.set(date,list);
 }
 const found=new Map();
 await Promise.all([...groups.entries()].map(async([date,items])=>{
  try{
   const response=await fetch("https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.europa.conference/scoreboard?dates="+date.replace(/-/g,"")+"&limit=500",{headers:{accept:"application/json"}});
   if(!response.ok)return;
   const payload=await response.json();
   for(const event of payload.events||[]){
    const comp=(event.competitions||[])[0],teams=comp?.competitors||[];
    const home=teams.find(x=>x.homeAway==="home"),away=teams.find(x=>x.homeAway==="away"),status=comp?.status?.type||event.status?.type||{};
    if(!home||!away||status.completed!==true||String(status.state||"").toLowerCase()!=="post")continue;
    const h=scoreValue(home.score),a=scoreValue(away.score);if(h===null||a===null)continue;
    const parts=event.date?new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(event.date)):[];
    const values=Object.fromEntries(parts.filter(x=>x.type!=="literal").map(x=>[x.type,x.value]));
    const eventDate=parts.length?values.year+"-"+values.month+"-"+values.day:date;if(eventDate!==date)continue;
    const sourceUrl=(event.links||[]).find(x=>x.href)?.href||"https://www.espn.com/soccer/";
    for(const p of items)if(similarTeam(home.team?.displayName||home.team?.name,p.home)&&similarTeam(away.team?.displayName||away.team?.name,p.away)){
     found.set([dateValue(p.date),teamValue(p.home),teamValue(p.away)].join("|"),{ft_home:h,ft_away:a,source:"ESPN",sourceUrl});
    }
   }
  }catch{}
 }));
 return found;
}
async function manualOverrides(request){
 try{
  const response=await fetchSiteData("/data/daily-doubles-result-overrides.json",request,{cache:"no-store"});
  if(!response.ok)return [];
  const data=await response.json();return Array.isArray(data.overrides)?data.overrides:[];
 }catch{return []}
}
export async function onRequestPost({request,env}){
 try{
  const origin=request.headers.get("origin");
  if(origin&&origin!==new URL(request.url).origin)return new Response(JSON.stringify({ok:false,error:"Origin not allowed"}),{status:403,headers:{"content-type":"application/json","cache-control":"no-store"}});
  const body=await request.json(),input=Array.isArray(body.matches)?body.matches:[];
  if(!input.length||input.length>50)return new Response(JSON.stringify({ok:false,error:"Provide between 1 and 50 matches"}),{status:400,headers:{"content-type":"application/json","cache-control":"no-store"}});
  const matches=input.filter(p=>p&&/^\d{4}-\d{2}-\d{2}$/.test(dateValue(p.date))&&typeof p.home==="string"&&p.home.trim()&&typeof p.away==="string"&&p.away.trim()&&typeof p.competition==="string");
  if(matches.length!==input.length)return new Response(JSON.stringify({ok:false,error:"Invalid match entry"}),{status:400,headers:{"content-type":"application/json","cache-control":"no-store"}});
  const keyOf=p=>[dateValue(p.date),teamValue(p.home),teamValue(p.away)].join("|");
  const [pitch,sportScore,espnResults,overrides]=await Promise.all([pitchResults(env,matches,keyOf).catch(()=>new Map()),sportScoreResults(matches),espnConferenceResults(matches),manualOverrides(request)]);
  const results=[];
  for(const p of matches){
   const key=[dateValue(p.date),teamValue(p.home),teamValue(p.away)].join("|");
   let result=pitch.get(key)||sportScore.get(key)||espnResults.get(key);
   if(!result){
    const override=overrides.find(x=>dateValue(x.date)===dateValue(p.date)&&teamValue(x.home)===teamValue(p.home)&&teamValue(x.away)===teamValue(p.away)&&scoreValue(x.ft_home)!==null&&scoreValue(x.ft_away)!==null&&typeof x.source==="string"&&typeof x.sourceUrl==="string"&&/^https?:\/\//i.test(x.sourceUrl));
    if(override)result={ft_home:scoreValue(override.ft_home),ft_away:scoreValue(override.ft_away),source:override.source,sourceUrl:override.sourceUrl};
   }
   if(result)results.push({...p,...result});
  }
  return new Response(JSON.stringify({ok:true,results,checkedAt:new Date().toISOString()}),{headers:{"content-type":"application/json","cache-control":"no-store"}});
 }catch(error){
  return new Response(JSON.stringify({ok:false,error:String(error?.message||error)}),{status:500,headers:{"content-type":"application/json","cache-control":"no-store"}});
 }
}

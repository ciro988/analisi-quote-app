const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{"content-type":"application/json; charset=utf-8","cache-control":"public, max-age=45"}});
export async function onRequestGet(){
 try{
  const url="https://sportscore.com/api/widget/matches/?sport=football&limit=50&src=winpulse.pages.dev";
  const response=await fetch(url,{headers:{accept:"application/json"},cf:{cacheTtl:45,cacheEverything:true}});
  const payload=await response.json().catch(()=>({}));
  if(!response.ok)return json({error:"SportScore non disponibile",provider:"SportScore",upstreamStatus:response.status},502);
  const matches=Array.isArray(payload.matches)?payload.matches:[];
  return json({provider:"SportScore",matches,fetchedAt:new Date().toISOString(),count:matches.length});
 }catch(error){return json({error:"Errore nel recupero dei risultati live: "+(error?.message||"errore sconosciuto"),provider:"SportScore"},502)}
}

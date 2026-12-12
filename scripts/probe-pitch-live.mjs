// Diagnostica PitchAPI: elenco partite di oggi e una istantanea live (stampa solo la forma dei dati, mai la chiave).
const KEY = process.env.PITCHAPI_API_KEY; if (!KEY) { console.log("manca PITCHAPI_API_KEY"); process.exit(0); }
const get = async p => { const r = await fetch("https://api.pitchapi.dev" + p, { headers: { "X-API-KEY": KEY, accept: "application/json" } }); const t = await r.text(); let j = null; try { j = JSON.parse(t); } catch {} return { s: r.status, j, t }; };
const day = new Date().toISOString().slice(0, 10);
for (const q of ["/v1/date/" + day, "/v1/date/" + day + "?status=all", "/v1/date/" + day + "?status=live", "/v1/live"]) {
  const r = await get(q); console.log("\n==", q, "HTTP", r.s, "chiavi:", r.j ? Object.keys(r.j).join(",") : r.t.slice(0, 200));
  const list = r.j && (Array.isArray(r.j) ? r.j : r.j.data || r.j.matches || r.j.items || []);
  if (Array.isArray(list)) { console.log("partite:", list.length, "| stati:", [...new Set(list.map(x => x.status))].join("/")); console.log("esempio:", JSON.stringify(list.find(x => /live|start|play|half/i.test(String(x.status))) || list[0]).slice(0, 1200)); }
}
const r = await get("/v1/date/" + day + "?status=all"); const list = (r.j && (r.j.data || r.j.matches || r.j)) || [];
const started = Array.isArray(list) ? list.find(x => /live|start|play|half|progress/i.test(String(x.status))) : null;
if (started) { const id = started.id || started.match_id; const l = await get("/v1/matches/" + id + "/live"); console.log("\n== live", id, "HTTP", l.s, "chiavi:", l.j ? Object.keys(l.j).join(",") : ""); const c = { ...l.j }; for (const k of Object.keys(c)) if (typeof c[k] === "object" && c[k] && JSON.stringify(c[k]).length > 300) c[k] = "[" + (Array.isArray(c[k]) ? "array " + c[k].length : "oggetto: " + Object.keys(c[k]).slice(0, 15).join(",")) + "]"; console.log(JSON.stringify(c).slice(0, 2500)); }
else console.log("nessuna partita in corso trovata nell'elenco");

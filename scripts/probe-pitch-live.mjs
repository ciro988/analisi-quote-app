// Diagnostica PitchAPI: elenco partite di oggi e una istantanea live (stampa solo la forma dei dati, mai la chiave).
const KEY = process.env.PITCHAPI_API_KEY; if (!KEY) { console.log("manca PITCHAPI_API_KEY"); process.exit(0); }
const get = async p => { const r = await fetch("https://api.pitchapi.dev" + p, { headers: { "X-API-KEY": KEY, accept: "application/json" } }); const t = await r.text(); let j = null; try { j = JSON.parse(t); } catch {} return { s: r.status, j, t }; };
const day = new Date().toISOString().slice(0, 10);
const r = await get("/v1/date/" + day + "?status=all");
console.log("HTTP", r.s, "inizio:", JSON.stringify(r.j).slice(0, 1800));
const flat = []; const walk = x => { if (Array.isArray(x)) x.forEach(walk); else if (x && typeof x === "object") { if (x.id && /^m_/.test(String(x.id))) flat.push(x); else Object.values(x).forEach(walk); } }; walk(r.j);
console.log("\npartite trovate:", flat.length, "| stati:", [...new Set(flat.map(x => x.status))].join("/"), "| chiavi partita:", Object.keys(flat[0] || {}).join(","));
const started = flat.find(x => !/finish|upcoming|sched|not/i.test(String(x.status))) || flat.find(x => /start/i.test(String(x.status)));
console.log("esempio in corso:", JSON.stringify(started || null).slice(0, 900));
const now = Date.now(), cand = flat.filter(x => { const t = Date.parse(x.time_utc); return now - t > 0 && now - t < 120 * 60000; }).slice(0, 4);
console.log("candidate in corso per orario:", cand.length);
for (const m of cand) { const l = await get("/v1/matches/" + m.id + "/live"); const d = l.j?.data || {};
  console.log("\n== live", m.home_team.name, "-", m.away_team.name, m.time_utc, "HTTP", l.s, "| status:", JSON.stringify(d.status), "live:", d.live, "clock:", JSON.stringify(d.clock), "score:", d.score_home, d.score_away, "age:", d.age_seconds, "stale:", d.stale);
  console.log("   events[0..3]:", JSON.stringify((d.events || []).slice(0, 4)).slice(0, 700));
  console.log("   stats_halves:", JSON.stringify(d.stats_halves).slice(0, 500));
}

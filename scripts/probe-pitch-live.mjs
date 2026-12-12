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
if (started) { const l = await get("/v1/matches/" + started.id + "/live"); console.log("\n== live HTTP", l.s, "chiavi:", l.j ? Object.keys(l.j).join(",") : l.t.slice(0, 200)); const c = { ...(l.j || {}) }; for (const k of Object.keys(c)) if (c[k] && typeof c[k] === "object" && JSON.stringify(c[k]).length > 400) c[k] = "[" + (Array.isArray(c[k]) ? "array " + c[k].length : "oggetto: " + Object.keys(c[k]).slice(0, 20).join(",")) + "]"; console.log(JSON.stringify(c).slice(0, 2500)); }

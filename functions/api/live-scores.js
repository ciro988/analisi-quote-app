// Risultati live di WINPULSE.
// Fonte principale: PitchAPI (segreto PITCHAPI_API_KEY): elenco partite di oggi + istantanea live delle partite in corso.
// Riserva: SportScore (che però restituisce solo le prime 50 partite del giorno).
const json = (body, status = 200, maxAge = 45) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=" + maxAge } });
const API = "https://api.pitchapi.dev/v1";
const MAX_LIVE = 30;             // istantanee live per aggiornamento (limite PitchAPI: 60 al minuto)
const LIST_TTL = 600, LIVE_TTL = 90;
const EVENT_IT = { goal: "Gol", own_goal: "Autogol", penalty: "Rigore", yellow_card: "Ammonizione", red_card: "Espulsione", second_yellow: "Doppia ammonizione", substitution: "Cambio", var: "VAR" };

async function cached(key, ttl, load) {
  const cache = typeof caches !== "undefined" ? caches.default : null, req = new Request("https://winpulse-cache.local/" + key);
  if (cache) { const hit = await cache.match(req); if (hit) return hit.json(); }
  const data = await load();
  if (cache && data) await cache.put(req, new Response(JSON.stringify(data), { headers: { "cache-control": "public, max-age=" + ttl, "content-type": "application/json" } }));
  return data;
}
async function pitch(env, path) {
  const r = await fetch(API + path, { headers: { "X-API-KEY": env.PITCHAPI_API_KEY, accept: "application/json" } });
  if (!r.ok) throw Object.assign(Error("PitchAPI HTTP " + r.status), { status: r.status });
  return (await r.json())?.data;
}
// Risultato all'intervallo dagli eventi con il punteggio (gol, rigori, autogol) del 1° tempo.
function halfTime(events) {
  let h = 0, a = 0;
  for (const e of events || []) if (e && e.score_home != null && e.score_away != null && Number(e.minute) <= 45) { h = e.score_home; a = e.score_away; }
  return [h, a];
}
function row(m, live) {
  const d = live || {}, clock = d.clock || {}, period = String(clock.period || "");
  const finished = m.status === "finished" || d.status === "finished";
  const started = !finished && (d.live === true || d.status === "started");
  const status = finished ? "finished" : started ? "live" : "scheduled";
  const isHT = /^ht$|half/i.test(period) || /^ht$|intervallo/i.test(String(clock.display || ""));
  const out = {
    id: m.id, home: m.home_team?.name || "", away: m.away_team?.name || "", home_logo: m.home_team?.image_url || "", away_logo: m.away_team?.image_url || "",
    home_score: d.score_home ?? m.score_home ?? null, away_score: d.score_away ?? m.score_away ?? null,
    status, status_text: finished ? "Finished" : isHT ? "HT" : started ? period || "Live" : "Not started",
    live_minute: started ? (isHT ? "HT" : clock.display || (clock.minute != null ? clock.minute + "'" : "")) : null,
    period: started ? period : null, time: m.time_utc, competition: m.league?.name || "", is_live: started
  };
  if (live && (started || finished)) {
    const ev = Array.isArray(d.events) ? d.events : [];
    if (period === "2H" || isHT || finished || ev.some(e => Number(e.minute) > 45)) { const [h1, a1] = halfTime(ev); out.ht_home = h1; out.ht_away = a1; }
    out.events = ev.filter(e => e.type !== "substitution").slice(-12).map(e => ({ minute: e.minute + (e.added ? "+" + e.added : "") + "'", type: EVENT_IT[e.type] || e.type, player: e.player?.name || "", score: e.score_home != null ? e.score_home + "-" + e.score_away : "" }));
  }
  return out;
}
async function fromPitch(env) {
  const now = Date.now(), day = new Date(now).toISOString().slice(0, 10), prev = new Date(now - 86400000).toISOString().slice(0, 10);
  const lists = await Promise.all([day, prev].map(d => cached("pitch-date-" + d, LIST_TTL, () => pitch(env, "/date/" + d + "?status=all")).catch(() => null)));
  const all = lists.flatMap(l => l?.matches || []).filter(m => { const t = Date.parse(m.time_utc); return t > now - 30 * 3600000 && t < now + 18 * 3600000; });
  if (!all.length && !lists[0]) throw Error("Elenco partite PitchAPI non disponibile");
  // Partite iniziate da meno di 2 ore e un quarto e non ancora chiuse: chiedo l'istantanea live.
  const inPlay = all.filter(m => m.status !== "finished" && now - Date.parse(m.time_utc) > -2 * 60000 && now - Date.parse(m.time_utc) < 135 * 60000)
    .sort((a, b) => Date.parse(a.time_utc) - Date.parse(b.time_utc)).slice(-MAX_LIVE);
  const live = {};
  await Promise.all(inPlay.map(async m => { try { live[m.id] = await cached("pitch-live-" + m.id, LIVE_TTL, () => pitch(env, "/matches/" + m.id + "/live")); } catch { /* resta "programmata" */ } }));
  return all.map(m => row(m, live[m.id]));
}
async function fromSportScore() {
  const r = await fetch("https://sportscore.com/api/widget/matches/?sport=football&limit=50&src=winpulse.pages.dev", { headers: { accept: "application/json" }, cf: { cacheTtl: 45, cacheEverything: true } });
  const p = await r.json().catch(() => ({}));
  if (!r.ok) throw Error("SportScore non disponibile (" + r.status + ")");
  return Array.isArray(p.matches) ? p.matches : [];
}
export async function onRequestGet({ env }) {
  if (env.PITCHAPI_API_KEY) {
    try { const matches = await fromPitch(env); return json({ provider: "PitchAPI", matches, fetchedAt: new Date().toISOString(), count: matches.length, live: matches.filter(m => m.status === "live").length }); }
    catch (e) { /* passa alla riserva */ var pitchError = e.message; }
  }
  try { const matches = await fromSportScore(); return json({ provider: "SportScore", matches, fetchedAt: new Date().toISOString(), count: matches.length, note: pitchError ? "PitchAPI: " + pitchError : undefined }); }
  catch (e) { return json({ error: "Risultati live non disponibili: " + (pitchError ? "PitchAPI (" + pitchError + "), " : "") + e.message }, 502, 0); }
}

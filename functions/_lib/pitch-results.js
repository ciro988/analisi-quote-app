// Risultati finali da PitchAPI (segreto PITCHAPI_API_KEY): elenco partite del giorno + istantanea
// per le partite finite da poco che l'elenco non ha ancora chiuso. Usato per chiudere le giocate.
const API = "https://api.pitchapi.dev/v1";
const mem = globalThis.__wpPitchResults ||= new Map();
const STOP = new Set(["fc", "cf", "ac", "afc", "sc", "ssc", "as", "us", "calcio", "club", "de", "cd", "ud", "rc", "sv", "vfl", "vfb", "tsg", "fk", "sk", "nk", "bk", "if", "ik", "the", "1907", "1909", "1913", "1919"]);
const words = v => String(v || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9 ]/g, " ").split(/\s+/).filter(w => w && !STOP.has(w));
const flat = v => words(v).join("");
export function sameTeam(a, b) {
  const x = flat(a), y = flat(b);
  if (!x || !y) return false;
  if (x === y) return true;
  if (Math.min(x.length, y.length) >= 4 && (x.includes(y) || y.includes(x))) return true;
  const wa = words(a), wb = words(b);
  return wa.some(w => w.length >= 5 && wb.includes(w));
}
async function get(env, path, ttlMs) {
  const hit = mem.get(path);
  if (hit && hit.until > Date.now()) return hit.data;
  const r = await fetch(API + path, { headers: { "X-API-KEY": env.PITCHAPI_API_KEY, accept: "application/json" } });
  if (!r.ok) throw Error("PitchAPI " + r.status);
  const data = (await r.json())?.data;
  mem.set(path, { data, until: Date.now() + ttlMs });
  return data;
}
const utcDay = (d, shift) => new Date(Date.parse(d + "T12:00:00Z") + shift * 86400000).toISOString().slice(0, 10);
const romeDay = iso => new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date(iso));
function halfTime(events) { let h = 0, a = 0; for (const e of events || []) if (e && e.score_home != null && e.score_away != null && Number(e.minute) <= 45) { h = e.score_home; a = e.score_away; } return [h, a]; }
// picks: [{date:"YYYY-MM-DD" (giorno italiano), home, away}] → Map(chiave → risultato)
export async function pitchResults(env, picks, keyOf) {
  const found = new Map();
  if (!env?.PITCHAPI_API_KEY || !picks.length) return found;
  const days = [...new Set(picks.flatMap(p => [utcDay(p.date, 0), utcDay(p.date, -1)]))].slice(0, 12);
  const lists = await Promise.all(days.map(d => get(env, "/date/" + d + "?status=all", 10 * 60000).catch(() => null)));
  const all = lists.flatMap(l => l?.matches || []);
  let snapshots = 0;
  for (const p of picks) {
    // La stessa partita può comparire due volte (es. una "rinviata" e una "finita"): si preferisce quella finita.
    const cands = all.filter(x => romeDay(x.time_utc) === String(p.date).slice(0, 10) && sameTeam(x.home_team?.name, p.home) && sameTeam(x.away_team?.name, p.away));
    const m = cands.find(x => x.status === "finished" && x.score_home != null) || cands.find(x => !/postpon|cancel|abandon/i.test(String(x.status))) || cands[0];
    if (!m) continue;
    let h = m.score_home, a = m.score_away, finished = m.status === "finished", ht = null;
    const ago = Date.now() - Date.parse(m.time_utc);
    // L'elenco a volte resta "non iniziata": dopo 2 ore e mezza chiedo l'istantanea della partita.
    if ((!finished || p.needHalf) && ago > 150 * 60000 && snapshots < 15) {
      try { const d = await get(env, "/matches/" + m.id + "/live", 5 * 60000); snapshots++; if (d?.status === "finished") { finished = true; h = d.score_home; a = d.score_away; ht = halfTime(d.events); } } catch { /* */ }
    }
    if (!finished || h == null || a == null) continue;
    const res = { ft_home: Number(h), ft_away: Number(a), source: "PitchAPI", sourceUrl: "https://pitchapi.dev" };
    if (ht) { res.ht_home = ht[0]; res.ht_away = ht[1]; }
    found.set(keyOf(p), res);
  }
  return found;
}

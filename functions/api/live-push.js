// Notifiche in diretta per le schedine salvate: gol, giocate vinte o perse, stato della schedina.
// Viene chiamata ogni 2 minuti dall'"orologio" (Worker Cloudflare). Non serve un token: al massimo
// un controllo al minuto e ogni avviso parte una volta sola.
import { broadcast } from "../../lib/push.js";
import { onRequestGet as liveScores } from "./live-scores.js";
import { liveSettle } from "../_lib/live-settle.js";

const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const norm = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase()
  .replace(/\b(fc|cf|ac|as|ss|us|sc|afc|ssc|calcio|club|de|cd|ud|rc|sl|sv|vfb|vfl|tsg|1\.)\b/g, "").replace(/[^a-z0-9]/g, "");
const same = (a, b) => { const x = norm(a), y = norm(b); return !!x && !!y && (x === y || (Math.min(x.length, y.length) >= 4 && (x.includes(y) || y.includes(x)))); };
const romeDay = (d = new Date()) => d.toLocaleDateString("en-CA", { timeZone: "Europe/Rome" });
const mark = v => v === true ? "✅" : v === false ? "❌" : "⏳";

async function schema(db) {
  await db.prepare("CREATE TABLE IF NOT EXISTS live_push (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated INTEGER NOT NULL)").run();
}
async function get(db, key) { const r = await db.prepare("SELECT value FROM live_push WHERE key=?").bind(key).first(); return r ? r.value : null; }
async function put(db, key, value) { await db.prepare("INSERT OR REPLACE INTO live_push (key, value, updated) VALUES (?, ?, ?)").bind(key, String(value), Date.now()).run(); }

async function run(env) {
  const db = env.WINPULSE_DB;
  if (!db) return { error: "Database WINPULSE_DB non collegato." };
  await schema(db);
  const last = Number(await get(db, "last-run")) || 0;
  if (Date.now() - last < 50000) return { skipped: "controllo già fatto meno di un minuto fa" };
  await put(db, "last-run", Date.now());

  // Giocate di oggi dalle schedine salvate (sincronizzate dal sito).
  const today = romeDay();
  let slips = [];
  try {
    const { results = [] } = await db.prepare("SELECT code, slips_json FROM personal_slips").all();
    slips = results.flatMap(r => { try { return JSON.parse(r.slips_json).map(s => ({ ...s, code: r.code })); } catch { return []; } })
      .filter(s => (s.picks || []).some(p => String(p.date || "").slice(0, 10) === today));
  } catch { return { slips: 0 }; }
  if (!slips.length) return { slips: 0 };

  const res = await liveScores({ env });
  const feed = (await res.json().catch(() => ({}))).matches || [];
  const started = feed.filter(m => m.status === "live" || m.status === "finished");
  const matchOf = p => started.find(m => same(m.home, p.home) && same(m.away, p.away));

  // Stato attuale di ogni giocata.
  const info = new Map();
  for (const s of slips) for (const p of s.picks || []) {
    if (String(p.date || "").slice(0, 10) !== today) continue;
    const m = matchOf(p); if (!m) continue;
    const h = Number(m.home_score), a = Number(m.away_score);
    const second = /2H/i.test(String(m.period || "")) || /^HT$/i.test(String(m.live_minute || "")) || m.ht_home != null;
    const v = liveSettle(p.market, { h, a, h1: m.ht_home == null ? NaN : Number(m.ht_home), a1: m.ht_away == null ? NaN : Number(m.ht_away), finished: m.status === "finished", secondHalf: second });
    info.set(s.code + ":" + s.id + ":" + p.home + "|" + p.away + "|" + p.market, { m, v, h, a });
  }

  // Un solo messaggio per controllo: le notifiche senza contenuto leggono l'ultimo messaggio salvato.
  const lines = [], titles = [];
  const byMatch = new Map();
  for (const m of started) {
    const key = "score:" + m.id, now = m.home_score + "-" + m.away_score + (m.status === "finished" ? "F" : "");
    const before = await get(db, key);
    if (before === now) continue;
    const picks = [...info.entries()].filter(([, x]) => x.m.id === m.id);
    if (!picks.length) continue;
    await put(db, key, now);
    if (before === null && m.status !== "finished" && now === "0-0") continue; // calcio d'inizio: niente da dire
    byMatch.set(m.id, { m, before, picks });
  }
  for (const { m, before, picks } of byMatch.values()) {
    const fin = m.status === "finished";
    const goal = before !== null && before.replace("F", "") !== m.home_score + "-" + m.away_score;
    const where = fin ? "" : (m.live_minute || "");
    titles.push(fin ? "🏁 Finale" : goal ? "⚽ Gol!" : "📢");
    const uniq = [...new Map(picks.map(([k, x]) => [k.split(":").slice(2).join(":"), x])).entries()];
    lines.push(`${m.home} ${m.home_score}-${m.away_score} ${m.away}${where ? " (" + where + ")" : ""}: ` + uniq.map(([k, x]) => k.split("|")[2] + " " + mark(x.v)).join(", "));
  }
  if (!lines.length) return { slips: slips.length, changes: 0 };

  // Stato delle schedine toccate.
  const touched = new Set([...byMatch.values()].flatMap(x => x.picks.map(([k]) => k.split(":").slice(0, 2).join(":"))));
  for (const s of slips) {
    const id = s.code + ":" + s.id; if (!touched.has(id)) continue;
    const vals = (s.picks || []).map(p => { const x = info.get(id + ":" + p.home + "|" + p.away + "|" + p.market); return x ? x.v : null; });
    const won = vals.filter(v => v === true).length, lost = vals.filter(v => v === false).length, n = vals.length;
    const stateKey = "slip:" + id, label = lost ? "lost" : won === n ? "won" : "alive:" + won;
    if ((await get(db, stateKey)) === label) continue;
    await put(db, stateKey, label);
    lines.push(lost ? `Schedina persa (${won}/${n} prese)` : won === n ? `Schedina VINTA! ${n} su ${n} ✅` : `Schedina ancora viva: ${won} su ${n} prese, ${n - won} in corso`);
  }
  const title = titles.length === 1 ? titles[0] + " " + lines[0].split(":")[0] : "📢 Aggiornamento schedine";
  const body = titles.length === 1 ? lines.slice(0, 1).map(l => l.split(": ").slice(1).join(": ")).concat(lines.slice(1)).join(" · ") : lines.join(" · ");
  const out = await broadcast(db, { title, body, url: "/#mystats" });
  // Pulizia dei giorni passati.
  await db.prepare("DELETE FROM live_push WHERE updated < ?").bind(Date.now() - 3 * 86400000).run();
  return { slips: slips.length, changes: lines.length, title, body, ...out };
}

export async function onRequestPost({ env }) { try { return json(await run(env)); } catch (e) { return json({ error: e.message }, 500); } }
export async function onRequestGet({ env }) { try { return json(await run(env)); } catch (e) { return json({ error: e.message }, 500); } }

import { isOwner, ownerOnly } from "../../lib/owner.js";
// Personal sync of saved slips between devices, keyed by a private code (no account needed).
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const validCode = c => typeof c === "string" && /^WP-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(c);
async function schema(db) { await db.prepare("CREATE TABLE IF NOT EXISTS personal_slips (code TEXT PRIMARY KEY, slips_json TEXT NOT NULL, updated_at TEXT NOT NULL)").run(); }
function clean(list) {
  if (!Array.isArray(list)) return [];
  return list.filter(s => s && typeof s.id === "string" && s.id.length <= 40 && Array.isArray(s.picks) && s.picks.length <= 30).slice(-400).map(s => ({
    id: s.id, savedAt: String(s.savedAt || "").slice(0, 40), stake: Number(s.stake) || 0, odd: Number(s.odd) || 0, prob: Number(s.prob) || 0,
    picks: s.picks.map(p => ({ home: String(p.home || "").slice(0, 80), away: String(p.away || "").slice(0, 80), date: String(p.date || "").slice(0, 10), competition: String(p.competition || "").slice(0, 60), market: String(p.market || "").slice(0, 80), group: String(p.group || "").slice(0, 40), prob: Number(p.prob) || 0, odd: Number(p.odd) || 0, real: !!p.real }))
  }));
}
export async function onRequestGet({ request, env }) {
  if (!env.WINPULSE_DB) return json({ error: "Database WINPULSE_DB non collegato." }, 503);
  const code = new URL(request.url).searchParams.get("code");
  if (!validCode(code)) return json({ error: "Codice non valido." }, 400);
  await schema(env.WINPULSE_DB);
  const row = await env.WINPULSE_DB.prepare("SELECT slips_json, updated_at FROM personal_slips WHERE code=?").bind(code).first();
  return json({ slips: row ? JSON.parse(row.slips_json) : [], updatedAt: row?.updated_at || null });
}
export async function onRequestPut({ request, env }) {
  if (!(await isOwner(request))) return ownerOnly();
  return saveSlips({ request, env });
}
// Logica di salvataggio/unione, separata dal controllo proprietario così i test possono verificarla.
export async function saveSlips({ request, env }) {
  if (!env.WINPULSE_DB) return json({ error: "Database WINPULSE_DB non collegato." }, 503);
  const origin = request.headers.get("origin");
  if (origin && origin !== new URL(request.url).origin) return json({ error: "Origine non valida." }, 403);
  let x; try { x = await request.json(); } catch { return json({ error: "JSON non valido." }, 400); }
  if (!validCode(x.code)) return json({ error: "Codice non valido." }, 400);
  await schema(env.WINPULSE_DB);
  const row = await env.WINPULSE_DB.prepare("SELECT slips_json FROM personal_slips WHERE code=?").bind(x.code).first();
  const merged = new Map((row ? JSON.parse(row.slips_json) : []).map(s => [s.id, s]));
  for (const s of clean(x.slips)) merged.set(s.id, s);
  for (const id of Array.isArray(x.deleted) ? x.deleted.slice(0, 400) : []) merged.delete(String(id));
  const list = [...merged.values()].sort((a, b) => String(a.savedAt).localeCompare(String(b.savedAt))).slice(-400);
  const text = JSON.stringify(list);
  if (text.length > 900000) return json({ error: "Troppe schedine salvate." }, 413);
  await env.WINPULSE_DB.prepare("INSERT INTO personal_slips (code, slips_json, updated_at) VALUES (?, ?, ?) ON CONFLICT(code) DO UPDATE SET slips_json=excluded.slips_json, updated_at=excluded.updated_at").bind(x.code, text, new Date().toISOString()).run();
  return json({ ok: true, slips: list });
}

// Memoria dei bot WINPULSE (avvisi già inviati) e lettura delle schedine sincronizzate.
// Solo per le automazioni: richiede il token WINPULSE_AUTOMATION_TOKEN.
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const authorized = (request, env) => !!env.WINPULSE_AUTOMATION_TOKEN && request.headers.get("authorization") === "Bearer " + env.WINPULSE_AUTOMATION_TOKEN;
async function schema(db) {
  await db.prepare("CREATE TABLE IF NOT EXISTS bot_state (key TEXT PRIMARY KEY, state_json TEXT NOT NULL, updated_at TEXT NOT NULL)").run();
  await db.prepare("CREATE TABLE IF NOT EXISTS personal_slips (code TEXT PRIMARY KEY, slips_json TEXT NOT NULL, updated_at TEXT NOT NULL)").run();
}

export async function onRequestGet({ request, env }) {
  if (!env.WINPULSE_DB) return json({ error: "Database WINPULSE_DB non collegato." }, 503);
  if (!authorized(request, env)) return json({ error: "Non autorizzato." }, 401);
  const db = env.WINPULSE_DB;
  await schema(db);
  const row = await db.prepare("SELECT state_json, updated_at FROM bot_state WHERE key='main'").first();
  const { results = [] } = await db.prepare("SELECT code, slips_json, updated_at FROM personal_slips").all();
  return json({
    state: row ? JSON.parse(row.state_json) : {},
    stateUpdatedAt: row?.updated_at || null,
    slips: results.map(r => ({ code: r.code, updatedAt: r.updated_at, slips: JSON.parse(r.slips_json) }))
  });
}

export async function onRequestPut({ request, env }) {
  if (!env.WINPULSE_DB) return json({ error: "Database WINPULSE_DB non collegato." }, 503);
  if (!authorized(request, env)) return json({ error: "Non autorizzato." }, 401);
  let x; try { x = await request.json(); } catch { return json({ error: "JSON non valido." }, 400); }
  if (!x || typeof x.state !== "object" || Array.isArray(x.state)) return json({ error: "Stato non valido." }, 400);
  const text = JSON.stringify(x.state);
  if (text.length > 400000) return json({ error: "Stato troppo grande." }, 413);
  await schema(env.WINPULSE_DB);
  await env.WINPULSE_DB.prepare("INSERT INTO bot_state (key, state_json, updated_at) VALUES ('main', ?, ?) ON CONFLICT(key) DO UPDATE SET state_json=excluded.state_json, updated_at=excluded.updated_at").bind(text, new Date().toISOString()).run();
  return json({ ok: true });
}

// Quote in calo trovate dal bot "quote" (scripts/bots/run.mjs). Lettura pubblica: solo l'elenco dei cali,
// niente schedine né altri dati dei bot.
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=120" } });

export async function onRequestGet({ env }) {
  if (!env.WINPULSE_DB) return json({ error: "Database WINPULSE_DB non collegato." }, 503);
  try {
    const row = await env.WINPULSE_DB.prepare("SELECT state_json FROM bot_state WHERE key='main'").first();
    const drops = row ? JSON.parse(row.state_json).oddsDrops : null;
    return json(drops && Array.isArray(drops.rows) ? drops : { updatedAt: null, rows: [] });
  } catch (e) {
    return json({ updatedAt: null, rows: [], error: "Elenco non ancora disponibile." });
  }
}
